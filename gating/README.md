# Gating and held-out rerun (step 5)

Rerun of the remaining `reanalysis/skillgate_checks.py` parts on the inputs released at
`rrrrr4788/skillsbench-lift-reanalysis` commit `f031f04`:

```bash
python -B reanalysis/skillgate_checks.py . outputs/reproduction base
python -B reanalysis/skillgate_checks.py . outputs/reproduction exact
python -B reanalysis/skillgate_checks.py . outputs/reproduction seeds 8
python -B reanalysis/skillgate_checks.py . outputs/reproduction null 60
python -B reanalysis/skillgate_checks.py . outputs/reproduction split 60
```

(`tasks 100000` is the separate permutation rerun in `verify_permutation.py`.)

Every output matches the released JSON (**only the `environment` and `seconds` fields
differ**). The rerun files are in this directory.

Gating claims, released -> rerun:

| Claim | Released | Rerun |
|---|---:|---:|
| Offline replay gain, three baseline-conditioned policies | 1.7–2.8 pp | 1.72–2.79 pp |
| Same policies after within-cell label permutation (`null`, 60) | 3.5–6.1 pp | 3.52–6.11 pp |
| Held-out upper bounds, all policies | < 1 pp | 0.78, 0.79, 0.22 pp |
| Baseline-only RF held-out | −1.43 pp | −1.43 pp (CI −2.68..−0.17) |
| Model-free Best-of-two held-out | −1.65 pp | −1.65 pp (CI −2.99..−0.29) |
| Apparent-loss cells, held-out | −6.9 pp [−12.9, −0.7] | −6.87 pp [−12.85, −0.69] |
| Task-grouped CV AUC, r0>0, 8 seeds (full vs prior) | 0.548 vs 0.570 | 0.548 vs 0.570 |

Runtime on this machine: base 58 s, exact 0.4 s, seeds 399 s, null 1714 s, split 1563 s.
