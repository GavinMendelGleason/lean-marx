# Austria production-network timing panel: frozen design

## Scope and materials

This document specifies the timing panel, the three nested price models, the scoring rules, the supplier-weight shuffle, and the decision rule. It contains no observed values, no raw data extract, and no post-2023 observation. The panel reads 2019 Statistics Austria table 32 through the common IOTAB loader used in this repository, read-only.

## 1. Data and timing

Use the monthly Austrian domestic producer price index series `sts_inppd_m`, with filters `PRC_PRR_DOM`, `NSA`, and `I21`, for periods 2016-01 through 2025-12 inclusive. The cross-section covers the 21 matched manufacturing divisions and the utility division D35:

- `MANUFACTURING_DIVISIONS` in fixed order: C10, C13, C14, C15, C16, C17, C18, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C30, C31, C32, C33.
- `D35` is the utility division.

Let \(P_{j,t}\) be the index value for division \(j\) at calendar month \(t\). Missing months are not filled. This is a historical timing test using stored latest-vintage observations, not a real-time release-aligned test; predictor availability is determined by observation month, not by publication date.

## 2. Target and valid rows

For customer division \(j\) and forecast origin month \(t\), the target is three-month log price growth in percentage points:

\[
y_{j,t} = 100 \ln\!\left(\frac{P_{j,t+3}}{P_{j,t}}\right).
\]

Predictors at origin \(t\) use only prices dated at or before \(t\). Every supplied term below is a function of prices in months \(\le t\).

A row \((j,t)\) is valid only when all of the following observations are finite:

- \(P_{j,t-3}\), \(P_{j,t}\), and \(P_{j,t+3}\);
- \(P_{i,t-3}\) and \(P_{i,t}\) for every supplier \(i \in S_j\);
- \(P_{D35,t-3}\) and \(P_{D35,t}\).

There is no interpolation. Every model and every shuffled draw uses the same valid rows for a given fit or evaluation window; no model or draw adds or drops rows. Report valid-row counts for each fit sample and evaluation window, including counts by origin month. All origin and target month arithmetic is calendar-month arithmetic: \(t-3\) and \(t+3\) are obtained by shifting the calendar month, not by counting days.

## 3. Supplier terms

For every manufacturing division \(i\) and the utility division, define three-month log price growth in percentage points:

\[
g_{i,t} = 100 \ln\!\left(\frac{P_{i,t}}{P_{i,t-3}}\right),
\qquad
g_{D35,t} = 100 \ln\!\left(\frac{P_{D35,t}}{P_{D35,t-3}}\right).
\]

For customer division \(j\), the supplier set is the 20 other matched manufacturing divisions:

\[
S_j = \text{MANUFACTURING\_DIVISIONS} \setminus \{j\}.
\]

The customer's own row is excluded from its supplier set. Let \(A_{ij}\) be the domestic product \(i\) input per euro of output product \(j\), from 2019 Statistics Austria table 32 using the common IOTAB crosswalk. Define:

\[
m_j = \sum_{i \in S_j} A_{ij},
\qquad
\bar g_{-j,t} = \frac{1}{20}\sum_{i \in S_j} g_{i,t},
\qquad
z_{j,t} = \sum_{i \in S_j} A_{ij}\left(g_{i,t}-\bar g_{-j,t}\right).
\]

Here \(\bar g_{-j,t}\) is the equal-weight leave-customer-out mean supplier growth, \(m_j \bar g_{-j,t}\) is the pooled supplier term, and \(z_{j,t}\) is the network term. Division D35 is a separate common driver and is never included in \(S_j\), \(m_j\), or \(z_{j,t}\). Define the direct domestic utility input share of customer division \(j\) as

\[
d_j = A_{35,j}.
\]

## 4. Three nested models

Each model is estimated by pooled ordinary least squares with no regularization, one intercept per customer division \(j\) (division fixed effects), and one common slope for each non-intercept term. For row \((j,t)\), the models are:

\[
\begin{aligned}
\text{Model 0:}\quad
y_{j,t}
&= \alpha_j
+ \beta_{\text{own}} g_{j,t}
+ \beta_{\text{mean}} \bar g_{-j,t}
+ \beta_{\text{util}} g_{D35,t}
+ \beta_{\text{util}\times d} \left(d_j g_{D35,t}\right)
+ \varepsilon_{j,t},
\\[1ex]
\text{Model 1:}\quad
y_{j,t}
&= \text{Model 0}
+ \beta_{\text{pooled}} \left(m_j \bar g_{-j,t}\right)
+ \varepsilon_{j,t},
\\[1ex]
\text{Model 2:}\quad
y_{j,t}
&= \text{Model 1}
+ \beta_z z_{j,t}
+ \varepsilon_{j,t}.
\end{aligned}
\]

The own three-month growth term is the customer's own \(g_{j,t}\). Utility growth is \(g_{D35,t}\), using the same three-month log-growth definition. The coefficient \(\beta_z\) on \(z_{j,t}\) is one common coefficient across all customer divisions. There is no lag selection on evaluation data and there are no additional lags.

## 5. Fit and evaluation splits

Fit the models on all valid rows whose target month \(t+3\) is on or before December 2021.

The already-explored 2022–23 episode is reported separately. For that episode, fit on all valid rows with target month \(t+3\) on or before December 2021, and score valid rows whose target month is January 2022 through December 2023 inclusive, corresponding to origins October 2021 through September 2023 inclusive. This episode is separate and is not part of the decision rule.

For the fresh check, fit once on all valid rows whose target month \(t+3\) is on or before December 2023, then score forecast origins January 2024 through September 2025 inclusive with no refitting. The evaluation origin range is January 2024 through September 2025; the corresponding target months are April 2024 through December 2025 inclusive. Origins October 2023 through December 2023 are not scored because they are not in the frozen evaluation origin range; consequently target months January 2024 through March 2024 are not evaluated. Every evaluated target ends by December 2025.

## 6. Scoring

For model \(k \in \{0,1,2\}\), let \(\hat y^{(k)}_{j,t}\) be its prediction at origin \(t\). The absolute error in percentage points is

\[
e^{(k)}_{j,t} = \left|\hat y^{(k)}_{j,t} - y_{j,t}\right|.
\]

For an origin set \(O\), the primary MAE of model \(k\) is computed by averaging absolute errors equally across divisions within each origin month, then averaging those origin means equally across origins:

\[
\operatorname{MAE}^{(k)}(O)
= \frac{1}{|O|}\sum_{t \in O} \frac{1}{|J_t|}\sum_{j \in J_t} e^{(k)}_{j,t},
\]

where \(J_t\) is the set of customer divisions with a valid row at forecast origin \(t\) (all 21 when complete). No weighting by sector size or by origin count is used.

The paired pooled-minus-network error for each division-origin pair is

\[
D_{j,t} = e^{(1)}_{j,t} - e^{(2)}_{j,t}
= \left|\hat y^{(1)}_{j,t} - y_{j,t}\right| - \left|\hat y^{(2)}_{j,t} - y_{j,t}\right|.
\]

A positive value favors the network model. Report the mean of \(D_{j,t}\) by origin month and by sector (customer division \(j\)).

For the fresh evaluation, report two sensitivity checks without reweighting:

- Drop one sector at a time and recompute the same equal-division-then-origin MAE over the remaining 20 customer divisions.
- Drop one calendar quarter at a time, where the quarter is the calendar quarter of the forecast origin \(t\), and recompute the same MAE over the remaining origins. For fresh origins the dropped quarters are 2024Q1, 2024Q2, 2024Q3, 2024Q4, 2025Q1, 2025Q2, and 2025Q3.

Overlapping three-month outcomes share information, and the short evaluation period limits inference.

## 7. Supplier-weight shuffle

The shuffle is a diagnostic only; no exact significance interpretation is attached to it. Use seed 3519 and 1,000 draws.

Create one Python random generator, `rng = random.Random(3519)`, before any draw. For each draw \(b = 1,\ldots,1000\), start from the original manufacturing weight table and, for each customer \(j\) in the fixed `MANUFACTURING_DIVISIONS` order, perform a separate permutation as follows:

1. Form the list of the 20 off-diagonal weights \(A_{ij}\) for \(i \in S_j\), with the suppliers \(S_j\) in fixed `MANUFACTURING_DIVISIONS` order.
2. Call `rng.shuffle` on that 20-element list.
3. Assign the permuted weights to the 20 non-self supplier positions \(i \in S_j\) in that fixed order, producing the draw's weights \(A^{(b)}_{ij}\).

The calls to `rng.shuffle` use this single generator sequentially across customers and draws, in fixed division order. No other random calls are made.

For each customer \(j\), the permutation preserves the column total and the multiset of its 20 supplier weights, but destroys supplier identities and does not preserve supplier (row) totals. Each shuffled table is fixed across all origins and months for that draw. The diagonal weights, utility coefficients \(d_j = A_{35,j}\), and all non-network terms are unchanged; because column totals are preserved, \(m_j\) is also unchanged.

For each draw, refit Model 2—with all terms and all division intercepts, using the shuffled weights in \(z_{j,t}\)—on the same fresh fit rows (target month on or before December 2023) and score it on the same fresh evaluation rows (origins January 2024 through September 2025). Record the 1,000 shuffled primary MAE values and the real Model 2 primary MAE. Compare the real Model 2 MAE against the shuffled distribution using the decision rule below.

## 8. Decision rule

Apply the decision rule only to the fresh evaluation origins, January 2024 through September 2025. Advance to the deeper price model (Model 2) only if all three conditions hold:

1. **Relative improvement:** real Model 2 reduces primary MAE by at least 5% relative to real Model 1:

   \[
   \frac{\operatorname{MAE}^{(1)} - \operatorname{MAE}^{(2)}}{\operatorname{MAE}^{(1)}} \ge 0.05.
   \]

2. **Shuffle benchmark:** real Model 2 beats at least 95% of the 1,000 shuffled alternatives. At least 950 of the 1,000 draws must have a shuffled MAE strictly greater than the real Model 2 MAE; ties do not count as beaten:

   \[
   \#\left\{b \in \{1,\ldots,1000\} : \operatorname{MAE}^{(2,b)}_{\text{shuffled}} > \operatorname{MAE}^{(2)}_{\text{real}}\right\} \ge 950.
   \]

3. **Both evaluation years:** real Model 2 primary MAE is strictly less than real Model 1 primary MAE separately within 2024 forecast origins (January through December 2024) and within 2025 forecast origins (January through September 2025):

   \[
   \operatorname{MAE}^{(2)}_{2024} < \operatorname{MAE}^{(1)}_{2024}
   \quad\text{and}\quad
   \operatorname{MAE}^{(2)}_{2025} < \operatorname{MAE}^{(1)}_{2025},
   \]

   where each year-specific MAE uses the same equal-division-then-origin primary MAE definition restricted to that year's forecast origins.

If any condition fails, keep the simpler price model (Model 1) and publish the counterexamples. A quiet evaluation period may limit crisis claims.
