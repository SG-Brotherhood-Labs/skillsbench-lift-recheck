#!/usr/bin/env python3
"""Rebuild the paired analysis sample from the two raw SkillsBench exports.

Inputs: raw/paper_v1_manifest.json (2,830 trials), raw/selected_trials.csv (6,590 rows),
and the 87-task roster in data/task_partition_87.csv.  The rebuild uses only the raw
run fields and the roster; the authors' normalized tables are loaded afterwards for
comparison, not as an input to the rebuild.

Dependencies: Python 3, standard library only.  No network access is needed.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
DATA = ROOT / "data"

RAW_SHA256 = {
    "raw/paper_v1_manifest.json": "a15d94ecdcfa63c6079cfd59f83228ec292213abb321b9ab4b25d9a0e7692808",
    "raw/selected_trials.csv": "ff3a879270d01d74a14d2fcbe021557b6639d5dd8f1f5b5d0edd7aaf783442ef",
}
SOURCE = {
    "dataset": "benchflow/skillsbench-leaderboard",
    "dataset_revision": "f104580363a9642563593c475620196ecd36687d",
    "paths": {
        "raw/paper_v1_manifest.json": "analysis/paper_v1_xiangyi_completed_archive/manifest.json",
        "raw/selected_trials.csv": "analysis/pr8_pr2_pr3_selected/selected_trials.csv",
    },
}

MODE = {"with": "with", "without": "without", "with-skills": "with", "without-skills": "without"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main() -> None:
    for rel, expected in RAW_SHA256.items():
        assert sha256(ROOT / rel) == expected, f"raw export hash mismatch: {rel}"

    manifest = json.loads((RAW / "paper_v1_manifest.json").read_text())
    raw_v10 = manifest["trials"]
    raw_v11 = read_csv(RAW / "selected_trials.csv")
    roster = {row["task"] for row in read_csv(DATA / "task_partition_87.csv")}

    assert len(raw_v10) == 2830 and len(raw_v11) == 6590

    # Normalise only the fields needed to identify a cell and a reward.
    rows = []
    for t in raw_v10:
        rows.append({
            "version": "v1.0",
            "harness": "v1-harness",
            "model": t["model"],
            "task": t["task"],
            "raw_mode": t["condition"],
            "mode": MODE[t["condition"]],
            "reward": float(t["reward"]),
            "is_timeout": False,
        })
    for t in raw_v11:
        reward = None if t["reward"] in ("", "nan") else float(t["reward"])
        rows.append({
            "version": "v1.1",
            "harness": t["harness"],
            "model": t["model"],
            "task": t["task"],
            "raw_mode": t["mode"],
            "mode": MODE[t["mode"]],
            "reward": reward,
            "is_timeout": t["pass_fail_timeout"] == "timeout",
        })
    for r in rows:
        r["cell_id"] = f'{r["version"]}|{r["harness"]}|{r["model"]}::{r["task"]}'

    after_roster = [r for r in rows if r["task"] in roster]
    not_in_repo = len(rows) - len(after_roster)

    modes_in_cell: dict[str, set[str]] = defaultdict(set)
    for r in after_roster:
        modes_in_cell[r["cell_id"]].add(r["mode"])
    unpaired = {c for c, modes in modes_in_cell.items() if len(modes) < 2}
    included = [r for r in after_roster if r["cell_id"] not in unpaired]

    # Recompute the paired-cell means and counts; timeouts without a score are 0.
    by_cell_mode: dict[tuple[str, str], list[float]] = defaultdict(list)
    for r in included:
        by_cell_mode[(r["cell_id"], r["mode"])].append(0.0 if r["reward"] is None else r["reward"])
    rebuilt = {}
    for cell in sorted({r["cell_id"] for r in included}):
        w = by_cell_mode.get((cell, "with"), [])
        wo = by_cell_mode.get((cell, "without"), [])
        rebuilt[cell] = {
            "n_w": len(w),
            "n_wo": len(wo),
            "w": mean(w),
            "wo": mean(wo),
        }

    # Compare against the authors' paired_cells.csv (read only after the rebuild).
    released = read_csv(DATA / "paired_cells.csv")
    assert len(released) == len(rebuilt) == 1531
    assert {r["cell_id"] for r in released} == set(rebuilt)
    max_diff = 0.0
    for r in released:
        b = rebuilt[r["cell_id"]]
        assert b["n_w"] == int(r["n_w_trials"]) and b["n_wo"] == int(r["n_wo_trials"])
        assert abs(b["w"] - float(r["w_mean_unrounded"])) < 1e-12
        assert abs(b["wo"] - float(r["wo_mean_unrounded"])) < 1e-12
        max_diff = max(
            max_diff,
            abs((b["w"] - b["wo"]) * 100.0 - float(r["delta_pp"])),
        )

    deltas = [(b["w"] - b["wo"]) * 100.0 for b in rebuilt.values()]
    by_version = defaultdict(int)
    for cell in rebuilt:
        by_version[cell.split("|", 1)[0]] += 1

    three = {"earthquake-plate-calculation", "protein-expression-analysis", "flood-risk-analysis"}
    three_cells = [c for c in rebuilt if c.split("::", 1)[1] in three]
    three_lifts = [(rebuilt[c]["w"] - rebuilt[c]["wo"]) * 100.0 for c in three_cells]

    out = {
        "raw_inputs": {
            "paper_v1_manifest_trials": len(raw_v10),
            "selected_trials_rows": len(raw_v11),
            **RAW_SHA256,
            **SOURCE,
        },
        "rebuild": {
            "raw_rows": len(rows),
            "excluded_task_not_in_repo": not_in_repo,
            "excluded_unpaired_mode_in_cell": len(after_roster) - len(included),
            "included_trials": len(included),
            "paired_cells": len(rebuilt),
            "cells_by_version": dict(by_version),
            "tasks_with_cells": len({c.split("::", 1)[1] for c in rebuilt}),
            "mean_no_skill_pct": round(mean(b["wo"] for b in rebuilt.values()) * 100.0, 4),
            "mean_with_skill_pct": round(mean(b["w"] for b in rebuilt.values()) * 100.0, 4),
            "mean_lift_pp": round(mean(deltas), 4),
            "three_task_cells": len(three_cells),
            "three_task_lift_pp": round(mean(three_lifts), 4),
            "max_abs_delta_diff_vs_paired_cells_pp": max_diff,
        },
        "matches_released_tables": {
            "cell_ids": True,
            "trial_counts_per_cell": True,
            "cell_means_within_1e-12": True,
            "delta_within_1e-4_pp": max_diff < 1e-4,
        },
    }

    assert out["rebuild"]["raw_rows"] == 9420
    assert out["rebuild"]["excluded_task_not_in_repo"] == 77
    assert out["rebuild"]["excluded_unpaired_mode_in_cell"] == 574
    assert out["rebuild"]["included_trials"] == 8769
    assert out["rebuild"]["paired_cells"] == 1531
    assert out["rebuild"]["cells_by_version"] == {"v1.0": 471, "v1.1": 1060}
    assert out["rebuild"]["tasks_with_cells"] == 83
    assert out["rebuild"]["mean_no_skill_pct"] == 26.4778
    assert out["rebuild"]["mean_with_skill_pct"] == 44.0708
    assert out["rebuild"]["mean_lift_pp"] == 17.593
    assert out["rebuild"]["three_task_cells"] == 66
    assert out["rebuild"]["max_abs_delta_diff_vs_paired_cells_pp"] < 1e-4

    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
