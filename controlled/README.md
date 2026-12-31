# Controlled grader rerun (step 3)

Rerun of `scripts/run_controlled_task_verification.py` from
`rrrrr4788/skillsbench-lift-reanalysis` (commit `f031f04`) against the SkillsBench task
files at commit `f860ecf02ef53412a030f8661c83d644b739ff01`
(`benchflow-ai/skillsbench`).

## Task inputs

```bash
git clone --filter=blob:none --no-checkout https://github.com/benchflow-ai/skillsbench.git sbtasks
cd sbtasks
git sparse-checkout init --cone
git sparse-checkout set tasks/protein-expression-analysis tasks/earthquake-plate-calculation \
  tasks/mars-clouds-clustering tasks/exam-block-sequencing
git checkout f860ecf02ef53412a030f8661c83d644b739ff01
```

Key hashes (all in `task_inputs.sha256`):

| File | SHA-256 |
|---|---|
| `tasks/protein-expression-analysis/environment/data/protein_expression.xlsx` | `95d5d1d9ed1920b2e22143866ca932c88aa14eafe7dd0ad998594868961faf21` |
| `tasks/protein-expression-analysis/verifier/test_outputs.py` | `810fec4eec42c34e9b8faaa14786182a63c32dd753fe11e6af0d1db8c2e23712` |
| `tasks/earthquake-plate-calculation/environment/earthquakes_2024.json` | `55580cfc907cb4fada9e0ca57de17d36399a04936cfe736b81b5f128b0f246ec` |
| `tasks/earthquake-plate-calculation/environment/PB2002_boundaries.json` | `42b3e0876a7e40f133e958ba7ab85f8851b5c693a046fbc3b138e7751863d92a` |
| `tasks/earthquake-plate-calculation/environment/PB2002_plates.json` | `922918f970baf7e645821a4a728b945dbb5eeac1337d71d087fba021bcc79e21` |
| `tasks/earthquake-plate-calculation/verifier/test_outputs.py` | `d5ddbf850e17561cc7074bda9d0c5457fd7b263e62179ecdff620337ae3efb14` |

We made a directory `DATA_DIR/skillsbench_repo/tasks` pointing at the checked-out `tasks/`
and called `run_controlled_verification(data_dir=DATA_DIR, out_dir=..., work_dir=...,
run_id="recheck", mars_trials=7, task_audit_csv=...)`.

The script also reads `artifacts/skillsbench_87_tasks_forensic_audit.csv`, which is **not
in the release**. We supplied a CSV rebuilt from `data/paired_cells.csv` (mean
`wo_mean_pct`, `w_mean_pct`, `delta_pp` per task, and the v1.1 mean delta). This only
changes the contextual `historical_benchmark` block — see the note below.

## Result

The deterministic outcomes match `controlled_mechanism_verification.released.json`:

- **protein-expression-analysis:** 143 formula cells verified, 83 populated step-1 cells;
  condition A (uncached formulas) 3/6 tests pass, reward 0.0; condition B (cached) 6/6,
  reward 1.0; formulas identical across conditions; cache roundtrip and independent
  formula evaluation differences 0.0.
- **earthquake-plate-calculation:** 1,504 global → 107 Pacific-plate earthquakes × 1,392
  PA segments; farthest id `hv74103036`; EPSG:4087 3,878.27 km (8/8, reward 1.0);
  spherical great-circle 3,552.98 km (7/8, reward 0.0); EPSG:3857 4,152.56 km (7/8,
  reward 0.0).
- **mars-clouds-clustering:** 369 images, 25,856 annotations, max numerical difference
  9.09e-13; timings differ by machine (79.3× released vs 56.9× here).
- **exam-block-sequencing:** all count fields match (24 blocks, 24 slots, 22 windows,
  548 pairs, 12,415 triplets, 11,130 distinct-block triplets; 245,436 vars / 979,440
  constraints; 273,706 / 1,092,520).

`citsci_bytes` differs only through line endings (46,247,360 B CRLF in the snapshot vs
46,221,503 B LF in the Linux checkout). Machine-dependent timings differ.

## Two environment notes

- **lxml is needed but is not in `requirements.txt`.** Without lxml, openpyxl's
  pure-Python XML writer gives `<v />` and self-closing `<c ... />` tags. The script's
  cache-injection regex expects `<v></v>` and `</c>`, so it stops at
  `AssertionError: Missing numeric cache in E12: None`. After installing lxml (6.2.1) the
  *unchanged* script passes and reproduces the artifact.
- **The artifact's `historical_benchmark` blocks are pre-v3.** They match the previous
  snapshot at commit `af2b4ed` (protein 9.26 / 85.19 / 75.93; earthquake 4.86 / 77.08 /
  72.22), not the v3 snapshot used by the paper (protein 9.26 / 79.63 / 70.37;
  earthquake 3.85 / 71.15 / 67.31). The paper's Table 2 also uses the v3 values. Treat the
  historical block as context from the missing audit CSV, not as a reproduced claim.

## Files

- `controlled_mechanism_verification.released.json` — the authors' artifact (unchanged copy).
- `controlled_mechanism_verification.recheck.json` — our rerun.
- `run_metadata.json`, `mars_live_timing_trials.csv` — rerun environment and timing rows.
- `task_inputs.sha256` — checksums of the key task files.
