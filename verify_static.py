#!/usr/bin/env python3
"""Recompute the static-audit counts from the released audit tables.

Dependencies: Python 3, standard library only.

These are counts over the authors' released derived audit tables (provenance tables S08
and S14 of skillsbench-lift-reanalysis), not a re-extraction from raw trajectories.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
DATA = ROOT / "data"


def rows(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main() -> None:
    dirs = rows(STATIC / "stub_and_license_directories.csv")
    oh = rows(STATIC / "openhands_190_trajectories.csv")
    pc = rows(DATA / "paired_cells.csv")

    stub = [r for r in dirs if r["subcategory"] == "senior_stub_dir"]
    licence = [r for r in dirs if r["subcategory"] == "license_dir"]
    marked = [r for r in stub if int(r["n_literal_marker_files"]) > 0]

    stub_tasks = sorted(r["task"] for r in stub)
    licence_tasks = sorted(r["task"] for r in licence)

    def task_lift(task: str) -> float:
        return round(mean(float(r["delta_pp"]) for r in pc if r["task"] == task), 2)

    with_ = [r for r in oh if r["mode"] == "with"]
    without = [r for r in oh if r["mode"] == "without"]
    with48 = [r for r in with_ if int(r["builtin_skills"]) == 48]
    without48 = [r for r in without if int(r["builtin_skills"]) == 48]

    v11 = [r for r in pc if r["version"] == "v1.1"]
    v11_configs = {r["config_id"] for r in v11}
    v11_openhands = {r["config_id"] for r in v11 if r["harness"] == "openhands"}

    out = {
        "placeholder_directories": {
            "stub_directories": len(stub),
            "files": sum(int(r["n_files"]) for r in stub),
            "bytes": sum(int(r["total_bytes"]) for r in stub),
            "kib": round(sum(int(r["total_bytes"]) for r in stub) / 1024, 2),
            "files_with_literal_marker": sum(int(r["n_literal_marker_files"]) for r in stub),
            "directories_with_marker": len(marked),
            "tasks": stub_tasks,
            "task_lifts_pp": {t: task_lift(t) for t in stub_tasks},
        },
        "license_directories": {
            "directories": len(licence),
            "files": sum(int(r["n_files"]) for r in licence),
            "tasks": licence_tasks,
            "task_lifts_pp": {t: task_lift(t) for t in licence_tasks},
        },
        "openhands": {
            "audited_trajectories": len(oh),
            "with_skill": len(with_),
            "with_skill_48_builtin": len(with48),
            "no_skill": len(without),
            "no_skill_48_builtin": len(without48),
            "builtin_skills": 48,
            "with_skill_total_skills_min": min(int(r["total_skills"]) for r in with48),
            "with_skill_total_skills_max": max(int(r["total_skills"]) for r in with48),
            "with_skill_task_skills_min": min(int(r["task_skills"]) for r in with48),
            "with_skill_task_skills_max": max(int(r["task_skills"]) for r in with48),
            "with_skill_task_share_pct_min": round(min(float(r["task_skill_count_share_pct"]) for r in with48), 2),
            "with_skill_task_share_pct_max": round(max(float(r["task_skill_count_share_pct"]) for r in with48), 2),
            "catalog_chars_builtin_only": int(without48[0]["catalog_text_chars"]),
        },
        "v1_1_paired_configurations": {
            "total": len(v11_configs),
            "openhands": len(v11_openhands),
        },
    }

    assert out["placeholder_directories"]["stub_directories"] == 4
    assert out["placeholder_directories"]["files"] == 53
    assert out["placeholder_directories"]["bytes"] == 597567
    assert out["placeholder_directories"]["kib"] == 583.56
    assert out["placeholder_directories"]["files_with_literal_marker"] == 9
    assert out["placeholder_directories"]["directories_with_marker"] == 2
    assert out["placeholder_directories"]["task_lifts_pp"] == {
        "fix-druid-loophole-cve": 12.12,
        "fix-erlang-ssh-cve": 6.82,
        "flink-query": 0.0,
        "powerlifting-coef-calc": 0.0,
    }
    assert out["license_directories"]["task_lifts_pp"] == {
        "earthquake-phase-association": 10.0,
        "seismic-phase-picking": 17.95,
    }
    assert out["openhands"]["audited_trajectories"] == 190
    assert out["openhands"]["with_skill"] == 184
    assert out["openhands"]["with_skill_48_builtin"] == 155
    assert out["openhands"]["no_skill"] == 6
    assert out["openhands"]["no_skill_48_builtin"] == 4
    assert out["openhands"]["with_skill_total_skills_min"] == 49
    assert out["openhands"]["with_skill_total_skills_max"] == 55
    assert out["openhands"]["with_skill_task_skills_min"] == 1
    assert out["openhands"]["with_skill_task_skills_max"] == 7
    assert out["openhands"]["with_skill_task_share_pct_min"] == 2.04
    assert out["openhands"]["with_skill_task_share_pct_max"] == 12.73
    assert out["openhands"]["catalog_chars_builtin_only"] == 15449
    assert out["v1_1_paired_configurations"] == {"total": 21, "openhands": 18}

    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
