#!/usr/bin/env python3
"""Rerun the task-level within-cell label permutation test from the raw exports.

Dependencies: numpy (otherwise the same Python 3 standard library as the other scripts).

The null pool for each cell is its with-skill and no-skill trial rewards.  One
permutation allocates k rewards (k = the no-skill count) to no-skill and the rest to
with-skill, recomputes the per-cell difference, averages the differences by task, and
counts the draws at least as extreme as the observed task lift.  P-values are
(1 + count) / (B + 1); Benjamini-Hochberg at 0.10 is applied to the 83 two-sided p-values.

This script starts from raw/ and the 87-task roster, not from the released
normalized table or from the authors' permutation script.  The released task_tests.csv
is read only for comparison at the end.
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
DATA = ROOT / "data"

B = 100_000
SEED = 20261114
NEG_P_ENDPOINT = 1e-9


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def bh(ps, q=0.10):
    ps = np.asarray(ps)
    order = np.argsort(ps)
    m = len(ps)
    ok = ps[order] <= q * np.arange(1, m + 1) / m
    k = int(np.max(np.where(ok)[0]) + 1) if ok.any() else 0
    keep = np.zeros(m, dtype=bool)
    keep[order[:k]] = True
    return keep


def main() -> None:
    manifest = json.loads((RAW / "paper_v1_manifest.json").read_text())
    v10 = manifest["trials"]
    v11 = read_csv(RAW / "selected_trials.csv")
    roster = {r["task"] for r in read_csv(DATA / "task_partition_87.csv")}

    rows = []
    for t in v11:
        rows.append({
            "version": "v1.1", "harness": t["harness"], "model": t["model"],
            "task": t["task"], "mode": "with" if t["mode"] == "with-skills" else "without",
            "reward": None if t["reward"] in ("", "nan") else float(t["reward"]),
        })
    for t in v10:
        rows.append({
            "version": "v1.0", "harness": "v1-harness", "model": t["model"],
            "task": t["task"], "mode": t["condition"], "reward": float(t["reward"]),
        })
    for r in rows:
        r["cfg"] = f'{r["version"]}|{r["harness"]}|{r["model"]}'
        r["cell"] = r["cfg"] + "::" + r["task"]

    # Cell order: first appearance in the v1.1 stream, then the v1.0 stream
    # (the order the released code reconstructs from its normalized trial rows).
    seen: dict[tuple, bool] = {}
    for r in rows:
        key = (r["cfg"], r["task"], r["mode"])
        if key not in seen:
            seen[key] = r["task"] in roster
    order = [
        f"{cfg}::{task}"
        for (cfg, task, mode), in_repo in seen.items()
        if in_repo and mode == "with" and (cfg, task, "without") in seen
    ]
    assert len(order) == 1531

    modes_in_cell: dict[str, set] = defaultdict(set)
    for r in rows:
        if r["task"] in roster:
            modes_in_cell[r["cell"]].add(r["mode"])
    included = [
        r for r in rows if r["task"] in roster and len(modes_in_cell[r["cell"]]) == 2
    ]
    assert len(included) == 8769

    by_cell = defaultdict(lambda: {"with": [], "without": []})
    for r in included:
        by_cell[r["cell"]][r["mode"]].append(0.0 if r["reward"] is None else r["reward"])
    wo_tr = [np.asarray(by_cell[c]["without"], dtype=float) for c in order]
    w_tr = [np.asarray(by_cell[c]["with"], dtype=float) for c in order]

    tasks = [c.split("::", 1)[1] for c in order]
    uniq = sorted(set(tasks))
    ti = {t: i for i, t in enumerate(uniq)}
    ti_arr = np.asarray([ti[t] for t in tasks])

    WO = np.array([a.mean() for a in wo_tr])
    W = np.array([a.mean() for a in w_tr])
    obs_cell = W - WO
    cnt_all = np.bincount(ti_arr, minlength=len(uniq)).astype(float)

    rng = np.random.default_rng(SEED)
    sum_null = np.zeros((len(uniq), B))
    for i in range(len(order)):
        p = np.concatenate([wo_tr[i], w_tr[i]])
        k = len(wo_tr[i])
        v = p[np.argsort(rng.random((B, len(p))), axis=1)]
        d = v[:, k:].mean(axis=1) - v[:, :k].mean(axis=1)
        sum_null[ti_arr[i]] += d

    rows_out = []
    for j, task in enumerate(uniq):
        m = ti_arr == j
        obs = float(obs_cell[m].mean())
        nul = sum_null[j] / cnt_all[j]
        rows_out.append({
            "task": task,
            "cells": int(m.sum()),
            "lift_pp": obs * 100.0,
            "p_two_sided": float((1 + (np.abs(nul) >= abs(obs) - NEG_P_ENDPOINT).sum()) / (B + 1)),
            "p_lower": float((1 + (nul <= obs + NEG_P_ENDPOINT).sum()) / (B + 1)),
            "p_upper": float((1 + (nul >= obs - NEG_P_ENDPOINT).sum()) / (B + 1)),
        })

    for key, flag in (("p_two_sided", "sig_two_sided_fdr10"),
                      ("p_lower", "sig_lower_fdr10"),
                      ("p_upper", "sig_upper_fdr10")):
        keep = bh([r[key] for r in rows_out], 0.10)
        for r, k in zip(rows_out, keep):
            r[flag] = bool(k)

    # Compare with the released task_tests.csv (read after the re-derivation).
    released = {r["task"]: r for r in read_csv(DATA / "task_tests.csv")}
    assert set(released) == set(uniq)

    max_p_diff = {"p_two_sided": 0.0, "p_lower": 0.0, "p_upper": 0.0}
    max_lift_diff = 0.0
    max_cells_diff = 0
    flags_equal = True
    for r in rows_out:
        q = released[r["task"]]
        for k in max_p_diff:
            max_p_diff[k] = max(max_p_diff[k], abs(r[k] - float(q[k])))
        max_lift_diff = max(max_lift_diff, abs(r["lift_pp"] - float(q["lift_pp"])))
        max_cells_diff = max(max_cells_diff, abs(r["cells"] - int(q["cells"])))
        flags_equal &= r["sig_two_sided_fdr10"] == (q["sig_two_sided_fdr10"] == "True")

    sig_pos = sum(r["sig_two_sided_fdr10"] and r["lift_pp"] > 0 for r in rows_out)
    sig_neg = sum(r["sig_two_sided_fdr10"] and r["lift_pp"] < 0 for r in rows_out)

    out = {
        "method": "within-cell label permutation; task lift = mean of per-cell differences",
        "permutations": B,
        "seed": SEED,
        "tasks": len(rows_out),
        "p_value_definition": "(1 + number of permutations at least as extreme) / (B + 1)",
        "significant_two_sided_fdr10": int(sum(r["sig_two_sided_fdr10"] for r in rows_out)),
        "significant_two_sided_fdr10_positive": sig_pos,
        "significant_two_sided_fdr10_negative": sig_neg,
        "min_p_two_sided": min(r["p_two_sided"] for r in rows_out),
        "comparison_with_released_task_tests": {
            "max_abs_p_diff_two_sided": max_p_diff["p_two_sided"],
            "max_abs_p_diff_lower": max_p_diff["p_lower"],
            "max_abs_p_diff_upper": max_p_diff["p_upper"],
            "max_abs_lift_pp_diff": max_lift_diff,
            "max_abs_cells_diff": max_cells_diff,
            "two_sided_flags_equal": flags_equal,
        },
    }

    assert out["significant_two_sided_fdr10"] == 30
    assert sig_pos == 30 and sig_neg == 0
    assert max_p_diff["p_two_sided"] == 0.0
    assert max_p_diff["p_lower"] == 0.0
    assert max_p_diff["p_upper"] == 0.0
    assert max_lift_diff < 1e-12
    assert max_cells_diff == 0
    assert flags_equal

    (ROOT / "permutation-rebuild-output.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
