# Production through time: labour-price closeness

Finite-horizon dynamic counterpart of the resource-centrality comparison.

## Model and metric

$s_{t+1}=s_t-Ax_t+Bx_t$, $Ax_t\le s_t$, $s_0$ given, terminal
$s_T\ge s_0+d$; direct requirement $a$ is paid over the horizon.
For each economy we solve the static LP and the dynamic LP under labour
hours $h$ and independent reference claims $c$, and compare terminal
shadow prices $\pi_h,\pi_c$ with the static feasible prices $p_h,p_c$.
The closeness statistic is $D=\tfrac12\sum_i|p_i/\sum p-q_i/\sum q|$.

The initial stock is $\theta\max(Ax_h,Ax_c)$ from the two static optimal
plans; $\theta=1,T=1$ is the exact static control. For $\theta<1$ and
short horizons, timing feasibility binds and creates a dynamic shadow-price
wedge.

## Workshop example

The document's 7-good/4-process model, demand 60 bread, initial stock
$(60,0,0,0,1,1,3)$. Static-with-initial-stock minimum labour is 11.2500 with bread shadow price 0.1875.

| horizon T | feasible | dynamic cost | cost/static | bread shadow |
|---:|---|---:|---:|---:|
| 1 | False | NA | NA | NA |
| 2 | False | NA | NA | NA |
| 3 | False | NA | NA | NA |
| 4 | False | NA | NA | NA |
| 5 | True | 11.75 | 1.0444444444444445 | 0.2125 |
| 6 | True | 11.45 | 1.0177777777777777 | 0.20750000000000002 |
| 7 | True | 11.25 | 1.0 | 0.1875 |
| 8 | True | 11.25 | 1.0 | 0.1875 |
| 9 | True | 11.25 | 1.0 | 0.1875 |
| 10 | True | 11.25 | 1.0 | 0.1875 |
| 11 | True | 11.25 | 1.0 | 0.1875 |

The timing premium disappears once the horizon allows the static plan;
before then the shadow price of bread exceeds the static feasible price.

## Random sparse economies

| config | theta | T | n | both feasible | H infeasible | C infeasible | median D_static | median D_dynamic | closer / farther / tie | median shift pi_h | median pi_c to static h |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| control | 1.0 | 1 | 800 | 800 | 0 | 0 | 0.3232 | 0.3228 | 43 / 28 / 729 | 0.0000 | 0.3228 |
| matched_three_day | 0.25 | 3 | 800 | 800 | 0 | 0 | 0.3232 | 0.3232 | 0 / 1 / 799 | 0.0000 | 0.3232 |
| tight_three_day | 0.1 | 3 | 800 | 795 | 5 | 5 | 0.3246 | 0.2582 | 732 / 57 / 6 | 0.0633 | 0.2921 |
| tight_two_day | 0.25 | 2 | 800 | 696 | 104 | 104 | 0.3276 | 0.2021 | 657 / 39 / 0 | 0.1362 | 0.2761 |

| config | median cost ratio h | median cost ratio c | static violation rate h | static violation rate c | median static violation h |
|---|---:|---:|---:|---:|---:|
| control | 1.0000 | 1.0000 | 0.035 | 0.062 | 0.0000 |
| matched_three_day | 1.0000 | 1.0000 | 0.000 | 0.001 | 0.0000 |
| tight_three_day | 1.0302 | 1.0273 | 0.909 | 0.886 | 0.3792 |
| tight_two_day | 1.1141 | 1.1073 | 0.987 | 0.966 | 1.5854 |

| config | k | n | both feasible | median D_static | median D_dynamic | median difference |
|---|---:|---:|---:|---:|---:|---:|
| control | 2 | 200 | 200 | 0.3318 | 0.3309 | 0.0000 |
| control | 4 | 200 | 200 | 0.3254 | 0.3254 | 0.0000 |
| control | 8 | 200 | 200 | 0.3154 | 0.3154 | -0.0000 |
| control | 12 | 200 | 200 | 0.3196 | 0.3196 | 0.0000 |
| matched_three_day | 2 | 200 | 200 | 0.3318 | 0.3318 | 0.0000 |
| matched_three_day | 4 | 200 | 200 | 0.3254 | 0.3254 | 0.0000 |
| matched_three_day | 8 | 200 | 200 | 0.3154 | 0.3154 | 0.0000 |
| matched_three_day | 12 | 200 | 200 | 0.3196 | 0.3196 | 0.0000 |
| tight_three_day | 2 | 200 | 200 | 0.3318 | 0.2778 | -0.0489 |
| tight_three_day | 4 | 200 | 200 | 0.3254 | 0.2703 | -0.0485 |
| tight_three_day | 8 | 200 | 199 | 0.3169 | 0.2440 | -0.0581 |
| tight_three_day | 12 | 200 | 196 | 0.3200 | 0.2325 | -0.0736 |
| tight_two_day | 2 | 200 | 195 | 0.3325 | 0.2369 | -0.0859 |
| tight_two_day | 4 | 200 | 186 | 0.3353 | 0.2099 | -0.1054 |
| tight_two_day | 8 | 200 | 166 | 0.3154 | 0.1544 | -0.1520 |
| tight_two_day | 12 | 200 | 149 | 0.3246 | 0.1550 | -0.1523 |

## Reading

- Stationary feasible prices are unchanged by the lag: a constant price
  satisfies $B^T p \le A^T p + a$, the static condition. In the
  `matched_three_day` control, 799/800 economies have equal dynamic and
  static distances to numerical tolerance and median cost ratios equal
  to 1; one economy has a small cost premium.
- In the one-day control all 800 costs match the static optimum, but on
  71/800 draws the solver selects a different optimal dual representative
  because the static and dynamic optimal faces are nonunique; the cost
  support is unchanged while the chosen representative differs.
- The tight cases show the timing mechanism: cost ratios above 1, high
  rates of static feasible-price violation, and shifts of both price
  vectors. Shared timing rents often shrink the distance between labour
  and reference prices even as the prices leave the static feasible set.
- When initial working stock is scarce for the horizon, timing constraints
  raise dynamic minimum cost or make the demand infeasible, and the
  terminal shadow price can violate the static feasible-price inequalities.
  The closeness statistic can therefore fall or rise relative to the
  static value; that movement is shared timing rent, not a new labour
  theory. The dynamic distance must be read with the cost ratios and
  static-price violations.
- The finite-horizon initial-stock model is not a stationary price
  theory. A periodic steady-state model with adequate working stock
  recovers the static LP exactly; scarcity rents appear at the boundary.

Files: `dynamic_comparison.csv` (one row per draw, k and configuration),
`dynamic_detail.csv` (per objective), `workshop.csv`, and `summary.json`.
