# Pilot reproduction: 200 joint-production base draws (seed 20261220)

Original solver convention: `experiment.py` from `docs/sparse-von-neumann.zip`, using `shadow_original` at simple reproduction (`g = 1/g*`) and near maximal growth (`0.99`).

| k | draws | static win rate | near win rate | zero-cost goods | median static labour | median static rival |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 200 | 0.505 | 0.435 | 192 | 0.331820 | 0.340497 |
| 4 | 200 | 0.505 | 0.475 | 163 | 0.325367 | 0.326067 |
| 8 | 200 | 0.505 | 0.495 | 1 | 0.315390 | 0.321517 |
| 12 | 200 | 0.500 | 0.455 | 0 | 0.319630 | 0.326052 |

## Archived comparison

Compared 800 archived joint rows; maximum absolute difference in `alpha`, `static_labour`, `static_rival`, `near_labour`, `near_rival` was `1.110e-14`; all `static_zero` totals matched.
