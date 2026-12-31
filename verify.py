#!/usr/bin/env python3
"""Recheck the data-accounting and descriptive claims of arXiv:2611.33943v3.

Dependencies: Python 3, standard library only.  No network access is needed.

The recheck starts from the four pinned tables the paper releases and recomputes the
numbers with code independent of the authors' reanalysis scripts.  It does not rerun
the 100,000-draw permutation null: it checks the Benjamini-Hochberg flags against the
stored p-values (see README, "What this does and does not check").
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

PAPER = "arXiv:2611.33943v3"
SOURCE_REPO = "https://github.com/rrrrr4788/skillsbench-lift-reanalysis"
SOURCE_COMMIT = "f031f04ed50d089d99473d6ead0d1c6fa19157ec"
OLD_COMMIT = "af2b4ed"
THREE_TASKS = (
    "earthquake-plate-calculation",
    "protein-expression-analysis",
    "flood-risk-analysis",
)
INPUT_SHA256 = {
    "data/normalized_trials.csv": "a59e586ed0676c19f71bbe8b1470105d4329d54f6a3d5cd35e15f5a630fe7e1f",
    "data/paired_cells.csv": "37e5aa4ffee78fe003ec9dcbc21c26ce9b296ed87d83bba166f680e674fe5fb5",
    "data/task_tests.csv": "be8fac3c2c990bb5764be42769a575573613af2a886aa4fde834c29e84247fd6",
    "data/task_partition_87.csv": "41ec94a4214fd2de04ca83f5429027dae3b95ebf43b0fc3a99c0d1259f3a6a31",
    "data/pre_v3_normalized_trials.csv": "5cf36d4be0bac79d81a51becfa7e1cf4b13d371149f648c08d5a15cfeaf6d55f",
}


def rows(name: str) -> list[dict]:
    with open(DATA / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def flag(value: str) -> bool:
    return value == "True"


def pct(x: float) -> float:
    return round(100.0 * x, 4)


def main() -> None:
    for rel, expected in INPUT_SHA256.items():
        assert sha256(ROOT / rel) == expected, f"input hash mismatch: {rel}"

    tr = rows("normalized_trials.csv")
    old = rows("pre_v3_normalized_trials.csv")
    pc = rows("paired_cells.csv")
    tt = rows("task_tests.csv")
    tp = rows("task_partition_87.csv")

    inc = [r for r in tr if flag(r["included_in_standard"])]
    verdict = lambda r: r["exclusion_reason"]  # noqa: E731 - tiny local accessor

    sample = {
        "raw_rows": len(tr),
        "raw_rows_by_export": dict(Counter(r["version"] for r in tr)),
        "excluded_unpaired_mode_in_cell": sum(verdict(r) == "UNPAIRED_MODE_IN_CELL" for r in tr),
        "excluded_task_not_in_repo": sum(verdict(r) == "TASK_NOT_IN_REPO" for r in tr),
        "included_rows": len(inc),
        "paired_cells": len(pc),
        "cells_by_export": dict(Counter(r["version"] for r in pc)),
        "paired_configurations": len({r["config_id"] for r in pc}),
        "paired_configurations_by_export": {
            v: len({r["config_id"] for r in pc if r["version"] == v}) for v in ("v1.0", "v1.1")
        },
        "tasks_with_paired_cells": len({r["task"] for r in pc}),
        "repository_tasks": len(tp),
        "trials_in_cells": sum(int(r["n_total_trials"]) for r in pc),
        "cells_three_runs_both": sum(
            r["n_wo_trials"] == "3" and r["n_w_trials"] == "3" for r in pc
        ),
        "cells_one_run_at_least_one_side": sum(
            r["n_wo_trials"] == "1" or r["n_w_trials"] == "1" for r in pc
        ),
        "max_trials_per_condition": max(
            max(int(r["n_wo_trials"]), int(r["n_w_trials"])) for r in pc
        ),
        "mean_no_skill_pct": round(mean(float(r["wo_mean_pct"]) for r in pc), 4),
        "mean_with_skill_pct": round(mean(float(r["w_mean_pct"]) for r in pc), 4),
        "sign_counts": {
            "positive": sum(float(r["delta_pp"]) > 0 for r in pc),
            "zero": sum(float(r["delta_pp"]) == 0 for r in pc),
            "negative": sum(float(r["delta_pp"]) < 0 for r in pc),
        },
        "score_classes": {
            "exactly_0": sum(float(r["reward_float"]) == 0.0 for r in inc),
            "exactly_1": sum(float(r["reward_float"]) == 1.0 for r in inc),
            "partial": sum(0.0 < float(r["reward_float"]) < 1.0 for r in inc),
            "pct_zero_or_one": pct(
                sum(float(r["reward_float"]) in (0.0, 1.0) for r in inc) / len(inc)
            ),
        },
        "raw_rows_without_finite_score": sum(r["raw_reward"] == "" for r in tr),
        "raw_pct_without_finite_score": pct(
            sum(r["raw_reward"] == "" for r in tr) / len(tr)
        ),
    }

    # timeout accounting, second export (v1.1 is the only export with timeouts)
    v11 = [r for r in inc if r["version"] == "v1.1"]
    toast = sample.setdefault("timeouts", {})
    toast["included_timeout_rows"] = sum(flag(r["is_timeout"]) for r in inc)
    toast["v1_1_with_trials"] = sum(r["normalized_mode"] == "with" for r in v11)
    toast["v1_1_with_timeouts"] = sum(
        r["normalized_mode"] == "with" and flag(r["is_timeout"]) for r in v11
    )
    toast["v1_1_without_trials"] = sum(r["normalized_mode"] == "without" for r in v11)
    toast["v1_1_without_timeouts"] = sum(
        r["normalized_mode"] == "without" and flag(r["is_timeout"]) for r in v11
    )
    toast["v1_1_with_timeout_rate_pct"] = pct(
        toast["v1_1_with_timeouts"] / toast["v1_1_with_trials"]
    )
    toast["v1_1_without_timeout_rate_pct"] = pct(
        toast["v1_1_without_timeouts"] / toast["v1_1_without_trials"]
    )
    toast["v1_1_without_over_with_rate_ratio"] = round(
        toast["v1_1_with_timeout_rate_pct"] / toast["v1_1_without_timeout_rate_pct"], 4
    )
    toast["unscored_timeouts_in_repo"] = sum(
        flag(r["is_timeout"]) and r["raw_reward"] == "" and flag(r["flag_task_in_repo"])
        for r in tr
    )
    toast["unscored_timeouts_in_paired_cells"] = sum(
        flag(r["is_timeout"]) and r["raw_reward"] == "" for r in inc
    )
    scored_v3 = [r for r in inc if flag(r["is_timeout"]) and r["raw_reward"] != ""]
    toast["v3_scored_timeout_rows"] = len(scored_v3)
    toast["v3_scored_timeout_rows_zero"] = sum(float(r["reward_float"]) == 0.0 for r in scored_v3)

    # three-task instruction-evaluation gap claim
    three = [r for r in pc if r["task"] in THREE_TASKS]
    per_task = {}
    for task in THREE_TASKS:
        group = [r for r in pc if r["task"] == task]
        per_task[task] = {
            "cells": len(group),
            "mean_no_skill_pct": round(mean(float(r["wo_mean_pct"]) for r in group), 4),
            "mean_with_skill_pct": round(mean(float(r["w_mean_pct"]) for r in group), 4),
            "lift_pp": round(mean(float(r["delta_pp"]) for r in group), 4),
        }
    all_lift = sum(float(r["delta_pp"]) for r in pc)
    three_lift = sum(float(r["delta_pp"]) for r in three)
    three_claim = {
        "per_task": per_task,
        "cells": len(three),
        "share_of_cells_pct": pct(len(three) / len(pc)),
        "mean_no_skill_pct": round(mean(float(r["wo_mean_pct"]) for r in three), 4),
        "mean_with_skill_pct": round(mean(float(r["w_mean_pct"]) for r in three), 4),
        "lift_pp": round(mean(float(r["delta_pp"]) for r in three), 4),
        "loss_cells": sum(float(r["delta_pp"]) < 0 for r in three),
        "share_of_summed_lift_pct": round(100.0 * three_lift / all_lift, 4),
        "mean_lift_all_cells_pp": round(mean(float(r["delta_pp"]) for r in pc), 4),
        "mean_lift_excluding_three_pp": round(
            mean(float(r["delta_pp"]) for r in pc if r["task"] not in THREE_TASKS), 4
        ),
    }

    # Benjamini-Hochberg flags recomputed from the stored two-sided p-values (q=0.10).
    pvals = sorted(((float(r["p_two_sided"]), i) for i, r in enumerate(tt)))
    m = len(tt)
    significant = [False] * m
    kmax = -1
    for rank, (p, i) in enumerate(pvals, start=1):
        if p <= 0.10 * rank / m:
            kmax = rank
    for rank in range(kmax):
        significant[pvals[rank][1]] = True
    stored = [flag(r["sig_two_sided_fdr10"]) for r in tt]
    signs = [float(r["lift_pp"]) for r in tt]
    bh = {
        "tasks": m,
        "bh_significant_at_fdr_10": sum(significant),
        "bh_significant_positive": sum(s and x > 0 for s, x in zip(significant, signs)),
        "bh_significant_negative": sum(s and x < 0 for s, x in zip(significant, signs)),
        "flags_match_released_column": significant == stored,
    }

    zero_baseline = sum(float(r["wo_mean_pct"]) == 0.0 for r in pc)
    allpass_baseline = sum(float(r["wo_mean_pct"]) == 100.0 for r in pc)
    baseline = {
        "zero_baseline_cells": zero_baseline,
        "zero_baseline_pct": pct(zero_baseline / len(pc)),
        "all_pass_baseline_cells": allpass_baseline,
        "positive_baseline_cells": len(pc) - zero_baseline,
        "loss_cells": sample["sign_counts"]["negative"],
        "loss_cells_pct_of_positive_baseline": pct(
            sample["sign_counts"]["negative"] / (len(pc) - zero_baseline)
        ),
    }

    # export comparison quoted in the paper (first export v1.0, second v1.1)
    exp = {}
    for v in ("v1.0", "v1.1"):
        group = [r for r in pc if r["version"] == v]
        exp[v] = {
            "cells": len(group),
            "mean_lift_pp": round(mean(float(r["delta_pp"]) for r in group), 4),
            "mean_no_skill_pct": round(mean(float(r["wo_mean_pct"]) for r in group), 4),
            "all_pass_no_skill_cell_pct": pct(
                sum(float(r["wo_mean_pct"]) == 100.0 for r in group) / len(group)
            ),
            "loss_cell_pct": pct(sum(float(r["delta_pp"]) < 0 for r in group) / len(group)),
        }

    # cross-check task_tests.lift_pp against the mean of cell delta_pp per task
    by_task: dict[str, list[float]] = {}
    for r in pc:
        by_task.setdefault(r["task"], []).append(float(r["delta_pp"]))
    lift_diff = max(
        abs(float(r["lift_pp"]) - mean(by_task[r["task"]])) for r in tt
    )

    # The sentence the released v3 tables do not reproduce.
    old_inc = [r for r in old if flag(r["included_in_standard"])]
    old_timeouts = [r for r in old_inc if flag(r["is_timeout"])]
    old_zero = sum(float(r["reward_float"]) == 0.0 for r in old_timeouts)
    discrepancy = {
        "quote": "matching the 385 of 387 scored paired timeouts that scored 0",
        "paper_says": {"zero": 385, "scored": 387},
        "v3_tables": {
            "scored_timeout_rows": toast["v3_scored_timeout_rows"],
            "scored_zero": toast["v3_scored_timeout_rows_zero"],
        },
        "pre_v3_tables_commit": OLD_COMMIT,
        "pre_v3_tables": {
            "included_rows": len(old_inc),
            "scored_timeout_rows": len(old_timeouts),
            "scored_zero": old_zero,
        },
        "verdict": (
            "385/387 is exactly the pre-v3 snapshot count (commit "
            + OLD_COMMIT
            + "). Under the v3 tables used throughout the paper the same count is "
            "419/421. The substantive statement still holds (99.5% of scored timeouts score 0)."
        ),
    }

    out = {
        "target": {
            "paper": PAPER,
            "source_repo": SOURCE_REPO,
            "source_commit": SOURCE_COMMIT,
            "input_sha256": INPUT_SHA256,
        },
        "sample": sample,
        "three_task_claim": three_claim,
        "task_significance": bh,
        "baseline": baseline,
        "export_comparison": exp,
        "task_lift_crosscheck": {"max_abs_diff_pp": lift_diff},
        "unreproduced_sentence": discrepancy,
    }

    # Expectations: the paper's quoted values, recomputed.
    assert sample["raw_rows"] == 9420 and sample["included_rows"] == 8769
    assert sample["raw_rows_by_export"] == {"v1.0": 2830, "v1.1": 6590}
    assert sample["excluded_unpaired_mode_in_cell"] == 574
    assert sample["excluded_task_not_in_repo"] == 77
    assert sample["paired_cells"] == 1531
    assert sample["cells_by_export"] == {"v1.0": 471, "v1.1": 1060}
    assert sample["paired_configurations"] == 28
    assert sample["paired_configurations_by_export"] == {"v1.0": 7, "v1.1": 21}
    assert sample["tasks_with_paired_cells"] == 83 and sample["repository_tasks"] == 87
    assert sample["trials_in_cells"] == 8769
    assert sample["cells_three_runs_both"] == 1272
    assert sample["cells_one_run_at_least_one_side"] == 83
    assert sample["max_trials_per_condition"] == 3
    assert sample["mean_no_skill_pct"] == 26.4778
    assert sample["mean_with_skill_pct"] == 44.0708
    assert sample["sign_counts"] == {"positive": 598, "zero": 727, "negative": 206}
    assert sample["score_classes"] == {
        "exactly_0": 5474,
        "exactly_1": 2914,
        "partial": 381,
        "pct_zero_or_one": 95.6551,
    }
    assert sample["raw_rows_without_finite_score"] == 1036
    assert sample["raw_pct_without_finite_score"] == 10.9979
    assert toast["included_timeout_rows"] == 1434
    assert toast["v1_1_with_trials"] == 3049 and toast["v1_1_with_timeouts"] == 720
    assert toast["v1_1_without_trials"] == 2960 and toast["v1_1_without_timeouts"] == 714
    assert toast["v1_1_with_timeout_rate_pct"] == 23.6143
    assert toast["v1_1_without_timeout_rate_pct"] == 24.1216
    assert toast["v1_1_without_over_with_rate_ratio"] == 0.979
    assert toast["unscored_timeouts_in_repo"] == 1029
    assert toast["unscored_timeouts_in_paired_cells"] == 1013
    assert toast["v3_scored_timeout_rows"] == 421
    assert toast["v3_scored_timeout_rows_zero"] == 419

    assert three_claim["cells"] == 66
    assert three_claim["share_of_cells_pct"] == 4.3109
    assert three_claim["mean_no_skill_pct"] == 4.5455
    assert three_claim["mean_with_skill_pct"] == 72.9798
    assert three_claim["lift_pp"] == 68.4344
    assert three_claim["loss_cells"] == 0
    assert three_claim["share_of_summed_lift_pct"] == 16.7689
    assert three_claim["mean_lift_all_cells_pp"] == 17.593
    assert three_claim["mean_lift_excluding_three_pp"] == 15.3025
    assert three_claim["per_task"] == {
        "earthquake-plate-calculation": {
            "cells": 26, "mean_no_skill_pct": 3.8462, "mean_with_skill_pct": 71.1539, "lift_pp": 67.3077
        },
        "protein-expression-analysis": {
            "cells": 18, "mean_no_skill_pct": 9.2593, "mean_with_skill_pct": 79.6296, "lift_pp": 70.3704
        },
        "flood-risk-analysis": {
            "cells": 22, "mean_no_skill_pct": 1.5151, "mean_with_skill_pct": 69.697, "lift_pp": 68.1818
        },
    }

    assert bh == {
        "tasks": 83,
        "bh_significant_at_fdr_10": 30,
        "bh_significant_positive": 30,
        "bh_significant_negative": 0,
        "flags_match_released_column": True,
    }
    assert baseline["zero_baseline_cells"] == 921
    assert baseline["zero_baseline_pct"] == 60.1568
    assert baseline["all_pass_baseline_cells"] == 210
    assert baseline["positive_baseline_cells"] == 610
    assert baseline["loss_cells_pct_of_positive_baseline"] == 33.7705

    assert exp["v1.0"]["mean_lift_pp"] == 22.0035
    assert exp["v1.1"]["mean_lift_pp"] == 15.6332
    assert exp["v1.0"]["mean_no_skill_pct"] == 26.7289
    assert exp["v1.1"]["mean_no_skill_pct"] == 26.3662
    assert exp["v1.0"]["all_pass_no_skill_cell_pct"] == 13.5881
    assert exp["v1.1"]["all_pass_no_skill_cell_pct"] == 13.7736
    assert exp["v1.0"]["loss_cell_pct"] == 9.9788
    assert exp["v1.1"]["loss_cell_pct"] == 15.0

    assert lift_diff < 1.4e-5

    assert discrepancy["pre_v3_tables"] == {
        "included_rows": 7554, "scored_timeout_rows": 387, "scored_zero": 385
    }

    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
