# Recheck: What Does Skill Lift Actually Measure? (SkillsBench reanalysis)

**SG Brotherhood Labs — public verification note**  
Published 2026-12-31 · recheck of arXiv:2611.33943v3

This is a recheck of the data-accounting and descriptive claims of Zhang and Long's SkillsBench skill-lift audit. It starts from the tables the paper releases and recomputes its numbers with independent code (Python standard library only). The headline claims reproduce; one sentence still quotes a count from the pre-v3 snapshot.

**How close — and why.** The result table is an arithmetic consistency check on the paper's own frozen normalized tables. We then rebuilt the same sample from the two raw public exports, without using the normalized tables as input: the same 8,769 trials, 1,531 cells, 83 tasks and per-cell means follow (see "Raw-export rebuild" below). We also reran the 100,000-draw task-level permutation null from the raw-built sample: all 83 p-values reproduce exactly (see "Permutation null rerun" below). We also reran the controlled grader checks on the pinned SkillsBench task files: the deterministic outcomes match (see "Controlled grader rerun" below). The static-audit counts and the gating/held-out analyses also reproduce (see below). The only abstract-level number not re-derived is the analytic 24–30 pp power calculation.

## Target and claim

- **Paper:** Haozhe Zhang and Zhen Long, *What Does Skill Lift Actually Measure? A Source-Code-Level Audit and Noise-Aware Reanalysis of SkillsBench*, arXiv:2611.33943v3 (22 Dec 2026); accepted at AGENT 2027 (ICSE Workshop).
- **Data and code:** `rrrrr4788/skillsbench-lift-reanalysis` at commit `f031f04ed50d089d99473d6ead0d1c6fa19157ec` (MIT).
- **Claim set rechecked:** the paper's abstract and Table 2 / Section 3 numbers — 8,769 paired trials, 1,531 paired cells, 83 tasks; the three instruction–evaluation-gap tasks at 68.4 pp accounting for 17% of summed lift; 30 tasks significantly positive at 10% FDR and none negative; 60% of cells with zero no-skill baseline.

## Result

| Check | Paper | Recheck | Verdict |
|---|---:|---:|---|
| Raw rows; included paired trials | 9,420; 8,769 | 9,420; 8,769 | confirmed |
| Excluded rows: unpaired mode / task not in repo | 574 / 77 | 574 / 77 | confirmed |
| Paired cells (first / second export) | 1,531 (471 / 1,060) | 1,531 (471 / 1,060) | confirmed |
| Paired configurations (first / second) | 28 (7 / 21) | 28 (7 / 21) | confirmed |
| Tasks with paired cells / repository tasks | 83 / 87 | 83 / 87 | confirmed |
| Cells with three runs under both conditions | 1,272 | 1,272 | confirmed |
| Cells with one run on at least one side | 83 | 83 | confirmed |
| Mean score, no skill / with skill | 26.48% / 44.07% | 26.4778% / 44.0708% | confirmed |
| Cell sign counts Δ>0 / Δ=0 / Δ<0 | 598 / 727 / 206 | 598 / 727 / 206 | confirmed |
| Included runs scoring exactly 0 / 1 / partial | 5,474 / 2,914 / 381 | 5,474 / 2,914 / 381 | confirmed |
| Unscored timeouts in repo / in paired cells | 1,029 / 1,013 | 1,029 / 1,013 | confirmed |
| Second-export timeout rates, with / without | 23.6% / 24.1% | 23.6143% / 24.1216% | confirmed |
| Three-task cells, share of all cells | 66 (4%) | 66 (4.3109%) | confirmed |
| Three-task mean no skill / with skill / lift | 4.5 / 73.0 / 68.4 pp | 4.5455 / 72.9798 / 68.4344 pp | confirmed |
| Three-task share of summed lift | 17% | 16.7689% | confirmed |
| Mean lift, all cells → excluding the three | 17.6 → 15.3 pp | 17.5930 → 15.3025 pp | confirmed |
| Significantly positive tasks at 10% FDR | 30 | 30 | confirmed |
| Significantly negative tasks at 10% FDR | 0 | 0 | confirmed |
| Cells with zero no-skill baseline | 60% | 921 / 1,531 = 60.1568% | confirmed |
| Loss cells / cells with positive baseline | 206 / 610 = 34% | 206 / 610 = 33.7705% | confirmed |
| "385 of 387 scored paired timeouts scored 0" | 385 / 387 | **419 / 421** on v3 tables | **not reproduced — see below** |

The first-export / second-export comparison also reproduces: mean lift 22.0 vs 15.6 pp, no-skill baseline 26.7% vs 26.4%, all-pass no-skill cells 13.6% vs 13.8%, loss cells 10.0% vs 15.0%.

## Raw-export rebuild

The two raw exports the paper names were located in the public Hugging Face dataset
`benchflow/skillsbench-leaderboard` at revision `f104580363a9642563593c475620196ecd36687d` (Apache-2.0).

| Raw file | Dataset path | SHA-256 |
|---|---|---|
| `raw/paper_v1_manifest.json` | `analysis/paper_v1_xiangyi_completed_archive/manifest.json` | `a15d94ecdcfa63c6079cfd59f83228ec292213abb321b9ab4b25d9a0e7692808` |
| `raw/selected_trials.csv` | `analysis/pr8_pr2_pr3_selected/selected_trials.csv` | `ff3a879270d01d74a14d2fcbe021557b6639d5dd8f1f5b5d0edd7aaf783442ef` |

Both hashes equal the values recorded in the paper's source manifest, and the byte sizes match
(1,773,606 and 3,264,310 bytes). `verify_from_raw.py` reads only the raw run fields and the
87-task roster, rebuilds the sample, and only then compares it with the released normalized tables:

- 2,830 + 6,590 raw rows; 77 task-not-in-roster rows removed → 9,343; cells with only one
  condition present (574 rows) removed → **8,769 included trials**, **1,531 cells**
  (471 / 1,060), **83 tasks**.
- Per-cell trial counts and means match `data/paired_cells.csv` (means within 1e-12; Δ within
  3.3e-5 pp, the 4-decimal rounding of `delta_pp`).
- Rebuilt means: no skill 26.4778%, with skill 44.0708%, mean lift 17.5930 pp; three-task cells
  66, lift 68.4343 pp (68.4344 from the rounded `delta_pp`).

So the sample is not an artifact of the authors' normalized table: it follows from the raw
exports under the stated inclusion rule (both conditions present in a cell, task in the 87-task
roster). The p-values are rebuilt from these trials in the next section.

## Permutation null rerun

`verify_permutation.py` (numpy) reruns the task-level within-cell label permutation test from
the raw-built sample: B = 100,000, seed 20261114, 83 tasks; the null pool for each cell is its
with-skill and no-skill trial rewards, one permutation assigns k rewards (k = the no-skill count)
to no-skill and the rest to with-skill, recomputes the per-cell difference, averages by task, and
p = (1 + number of draws at least as extreme) / (B + 1). Benjamini-Hochberg at 0.10 is applied
over the 83 two-sided p-values.

- All 83 two-sided p-values reproduce exactly (max absolute difference 0.0), as do the lower
  and upper one-sided p-values; task lift and cell counts match exactly.
- The BH flags match the released column: **30 significant two-sided tasks, all positive, 0
  negative**. The smallest two-sided p is 0.0000099999 (= 1/100001, the floor of this run).
- As a second check, the authors' own reanalysis script run with 100000 permutations on its
  released inputs also reproduced `task_tests.csv` byte-identically (SHA-256 `be8fac3c…`); its
  `tasks.json` differed only in the `environment` and `seconds` fields (Python 3.11.15 /
  numpy 2.4.6 on macOS here against Python 3.10.8 / numpy 1.24.3 on Windows in the release).

So the reported p-values follow from the raw-trial sample, the stated permutation rule and the
stated seed; they are not carried over from a stored result file.

## Controlled grader rerun

We reran `scripts/run_controlled_task_verification.py` against the SkillsBench task files at
commit `f860ecf02ef53412a030f8661c83d644b739ff01` (`benchflow-ai/skillsbench`). The
deterministic outcomes match `artifacts/controlled_mechanism_verification.json`:

- **protein-expression-analysis:** condition A (uncached formulas) 3/6 tests → reward 0;
  condition B (cached) 6/6 → reward 1; 143 formula cells identical across the two conditions;
  cache roundtrip and independent formula-evaluation differences 0.0.
- **earthquake-plate-calculation:** 1,504 global → 107 Pacific earthquakes × 1,392 PA
  segments; farthest id `hv74103036`; EPSG:4087 3,878.27 km (8/8, reward 1.0), spherical
  great-circle 3,552.98 km (7/8), EPSG:3857 4,152.56 km (7/8).
- **mars-clouds-clustering** counts and max numerical difference (9.09e-13), and the
  **exam-block-sequencing** count table, match; timings differ by machine.

Two caveats: the released script needs `lxml`, which is not in its `requirements.txt`
(without it, the cache-injection regex does not match openpyxl's self-closing XML tags and
the script stops at `AssertionError: Missing numeric cache in E12: None`); and the artifact's
`historical_benchmark` blocks are pre-v3 values matching commit `af2b4ed` (e.g. protein
9.26 / 85.19 / 75.93 vs the v3 9.26 / 79.63 / 70.37). The
`skillsbench_87_tasks_forensic_audit.csv` the script reads is not in the release. See
`controlled/README.md` for the input hashes, commands and full comparison.

## Static audit counts

`verify_static.py` recomputes these counts from the authors' released audit tables
(`static/*.csv`, provenance tables S08 and S14). They are counts over derived audit
tables, not a fresh extraction from raw trajectory files.

- Placeholder directories: **4 tasks, 53 files, 597,567 bytes = 583.6 KiB**, with **9
  literal-marker files in 2 directories**. Their task lifts: 12.12, 6.82, 0.0, 0.0 pp.
- License directories: 2 tasks, 4 files; lifts 10.0 and 17.95 pp.
- OpenHands: 190 audited trajectories; 184 with skill, 155 of them list **48 built-in
  skills**; 6 no-skill, 4 of them list 48 built-in skills. With the built-ins, total skills
  49–55, task-specific skills 1–7, task share 2.04%–12.73%; the built-in-only catalog
  text is 15,449 characters.
- **18 of the 21** v1.1 paired configurations use OpenHands.

## Gating and held-out rerun

The remaining `reanalysis/skillgate_checks.py` parts were rerun on the released inputs:
`base`, `exact`, `seeds 8`, `null 60` and `split 60` (alongside `tasks 100000` earlier).
Each output matches the released JSON exactly except for the `environment` and `seconds`
fields. `gating/` holds the rerun outputs.

- Offline replay gains of the three baseline-conditioned policies: **1.72–2.79 pp** (paper 1.7–2.8).
- After within-cell label permutation (`null`, 60 draws): **3.52–6.11 pp** (paper 3.5–6.1).
- Held-out: all policy upper bounds below 1 pp (0.78, 0.79, 0.22); baseline-only RF
  **−1.43 pp** (CI −2.68..−0.17); model-free Best-of-two **−1.65 pp** (−2.99..−0.29).
- Apparent-loss cells on held-out trials: **−6.87 pp** (CI −12.85..−0.69; paper −6.9,
  [−12.9, −0.7]).
- Task-grouped CV AUC on r0>0 (8 seeds): **0.548 vs 0.570** (full vs prior).

## The one unreproduced sentence

Section 3 says: *"in the second export, 1,029 timeout runs without grader scores are scored as 0 (failure), matching the 385 of 387 scored paired timeouts that scored 0"*.

On the v3 tables the paper itself releases (`data/normalized_trials.csv`), the included timeout trials that have a finite raw score are **421**, of which **419** score 0 (99.5%). The exact pair 385 / 387 occurs in the **previous snapshot** (commit `af2b4ed`: 7,554 included trials, 387 timeout trials with a score, 385 of them 0). The sentence therefore appears to carry a pre-v3 count into the v3 text. The substantive statement — scored timeouts almost always score 0 — holds in both snapshots (99.5% here). We found no definition in the released v3 columns under which "scored paired timeouts" gives 387.

## Checks that go beyond the headline numbers

- `task_tests.csv` `lift_pp` equals the mean cell Δ recomputed from `paired_cells.csv` for all 83 tasks (maximum difference 1.3e-5 pp, CSV rounding).
- The released `sig_two_sided_fdr10` column equals a Benjamini-Hochberg calculation at q = 0.10 on the released two-sided p-values for all 83 tasks.
- The sample arithmetic is cross-checked two ways: included normalized rows = 8,769 = the sum of `n_total_trials` over the 1,531 paired cells; and the 1,029 / 1,013 unscored-timeout counts come from the trial flags.

## What this does and does not check

**Checked here:** input SHA-256 hashes; the run-accounting counts of Table 2; the sample rebuilt from the two raw exports; the three-task arithmetic; the 100,000-draw task-level permutation null rerun from the raw-built sample (all 83 p-values and the BH flags); baseline and export comparisons; the timeout counts; the task-lift cross-check; the source of the 385/387 sentence; the controlled grader reruns for protein-expression-analysis and earthquake-plate-calculation, the mars/exam counts, the static-audit counts (placeholder directories, OpenHands built-ins, 18/21 OpenHands configs), and the gating/held-out reruns (base, exact, seeds 8, null 60, split 60).

**Not checked:** the analytic power calculation (about 24 pp; 28–39 pp under FDR) and the qualitative source-code interpretation. The static counts come from the authors' released derived audit tables, not from a fresh extraction of the raw trajectory files.

## Reproduce

Requirements: Python 3. `verify.py` and `verify_from_raw.py` use the standard library only; `verify_permutation.py` additionally needs numpy (tested with 2.4.6). No network, no model weights.

```bash
python3 -m pip install -r requirements.txt   # numpy, for verify_permutation.py only
python3 verify.py
python3 verify_from_raw.py
python3 verify_permutation.py
python3 verify_static.py
shasum -a 256 -c SHA256SUMS     # macOS
sha256sum -c SHA256SUMS         # Linux
```

`python3 verify.py` prints `verify-output.json` and asserts every number in the table above except the one flagged sentence, whose mismatch is asserted too. `python3 verify_from_raw.py` prints `raw-rebuild-output.json` and rebuilds the sample from `raw/`. `python3 verify_permutation.py` prints `permutation-rebuild-output.json` and reruns the 100,000-draw permutation null from `raw/` (needs numpy; about 22 s on this machine). `python3 verify_static.py` prints `static-rebuild-output.json` and recomputes the static-audit counts from `static/`. The controlled-task rerun uses external SkillsBench task files at commit `f860ecf`; the commands and hashes are in `controlled/README.md`. The gating reruns are in `gating/` with commands in `gating/README.md`.

## Inputs and hashes

From `rrrrr4788/skillsbench-lift-reanalysis` at commit `f031f04ed50d089d99473d6ead0d1c6fa19157ec`:

| File | SHA-256 |
|---|---|
| `data/normalized_trials.csv` | `a59e586ed0676c19f71bbe8b1470105d4329d54f6a3d5cd35e15f5a630fe7e1f` |
| `data/paired_cells.csv` | `37e5aa4ffee78fe003ec9dcbc21c26ce9b296ed87d83bba166f680e674fe5fb5` |
| `data/task_tests.csv` | `be8fac3c2c990bb5764be42769a575573613af2a886aa4fde834c29e84247fd6` |
| `data/task_partition_87.csv` | `41ec94a4214fd2de04ca83f5429027dae3b95ebf43b0fc3a99c0d1259f3a6a31` |

From the same repository at commit `af2b4ed`, used only for the sentence above:

| File | SHA-256 |
|---|---|
| `data/pre_v3_normalized_trials.csv` | `5cf36d4be0bac79d81a51becfa7e1cf4b13d371149f648c08d5a15cfeaf6d55f` |

Raw exports (Apache-2.0), from `benchflow/skillsbench-leaderboard` at revision `f104580363a9642563593c475620196ecd36687d`:

| File | SHA-256 |
|---|---|
| `raw/paper_v1_manifest.json` | `a15d94ecdcfa63c6079cfd59f83228ec292213abb321b9ab4b25d9a0e7692808` |
| `raw/selected_trials.csv` | `ff3a879270d01d74a14d2fcbe021557b6639d5dd8f1f5b5d0edd7aaf783442ef` |

Source: [arXiv:2611.33943v3](https://arxiv.org/abs/2611.33943v3) · [data repository](https://github.com/rrrrr4788/skillsbench-lift-reanalysis) · [leaderboard dataset](https://huggingface.co/datasets/benchflow/skillsbench-leaderboard).

## License

The text is released under CC BY 4.0. The code is released under the MIT License. The copied data tables remain under the authors' MIT license and upstream SkillsBench terms; see `LICENSE.md`, `UPSTREAM_LICENSE`.
