# Production notation

The general model fixes von Neumann's joint-production technology: `n` goods and `m`
activities, use matrix `A`, make matrix `B`, net-output matrix `M = B - A`, and labour
input `ℓ ≥ 0`. This is the joint-production technology used in the Koopmans-style
labour cost-minimisation linear programme, not the von Neumann growth model. The
Leontief model is the special case `B = I`; the single-output choice-of-technique
setting (the non-substitution theorem) lies between the general model and Leontief.

The production-geometry Lean modules are `LeanMarx.Production.Basic` (model and
cost functions), `LeanMarx.Production.SparseBound` (sparse-order bound) and
`LeanMarx.Production.SharpExample` (capped-cube example), all in namespace
`LeanMarx.Production`, and `LeanMarx.Production.Leontief` (Leontief baseline) in
namespace `LeanMarx.Leontief`.

## Symbols

| Symbol | Lean name | Meaning |
| --- | --- | --- |
| `n` | `n : ℕ` | number of goods |
| `m` | `m : ℕ` | number of activities |
| `A` | `ProductionModel.A` | use matrix: inputs per unit of activity |
| `B` | `ProductionModel.B` | make matrix: outputs per unit of activity |
| `M` | `ProductionModel.M` | net-output matrix `M = B - A` |
| `ℓ` | `ProductionModel.labour` | labour input per unit of activity, `ℓ ≥ 0` |
| `x` | `x : Fin m → ℝ` | activity plan |
| `d`, `e` | `d e : Fin n → ℝ` | demand vectors |
| `p` | `p : Fin n → ℝ` | price vector |
| `P` | `ProductionModel.P` | admissible prices `{p : Fin n → ℝ \mid 0 ≤ p ∧ Mᵀ p ≤ ℓ}` |
| `P_I` | `[0,1]^n` | Economy I admissible price set, used in F4 |
| `P_II` | `cappedCube n k` | Economy II admissible price set `{p ∈ [0,1]^n : Σ_i p_i ≤ k}`, used in F4 and F5 |
| `Economy I` | `economyOneCost n` | sum-of-quantities economy, used in F4 and F5 |
| `Economy II` | `economyTwoCost n k` | capped-cube economy, used in F4 and F5 |
| `C_I` | `economyOneCost n` | Economy I cost, the sum of quantities |
| `C_II` | `cappedCubeCost n k` | Economy II cost, the capped-cube support function |
| `0 ≤ p` | pointwise order on `Fin n → ℝ` | nonnegative price coordinates |
| `Mᵀ p` | `E.M.transpose *ᵥ p` | activity-wise net labour requirement at price `p` |
| `C`, `D` | `C D : CostFunction n` | cost functions; `C d` is the cost of demand `d` |
| `supp d` | `support d` | `Finset` of coordinates `i` with `d i ≠ 0` |
| `d_S` | `restrict d S` | demand with coordinates outside `S` set to zero |
| `S` | `S : Finset (Fin n)` | set of goods |
| `k` | `k : ℕ`, `1 ≤ k ≤ n` | sparsity cutoff for F3 and F4 |
| `r` | `Nat.choose (n - 1) (k - 1)` | number of `k`-subsets containing a fixed coordinate |
| `1` | `fun _ : Fin n => (1 : ℝ)` | all-ones demand |
| `e_i` | `fun j : Fin n => if j = i then (1 : ℝ) else 0` | unit demand at good `i` |
| `u_i` | `C (e_i)` | coordinate marginal value at unit demand, used in F2 |
| `p*` | `(I - Aᵀ)⁻¹ ℓ` | greatest Leontief price in F2 |
| `α_j` | `a j : ℝ`, `a j ≥ 0` | fractional-cover weights in F3 |
| `z_j` | `z j : Fin n → ℝ`, `z j ≥ 0` | fractional-cover demands in F3 |
| `Σ` | `Finset.sum` | finite sum over a `Finset` |
| `C(n,k)` | `Nat.choose n k` | binomial coefficient |
| `\lvert supp z \rvert` | `(support z).card` | support size |

## Which model each later theorem uses

- `LeanMarx.Production.Basic` (F1): the general `ProductionModel n m` with `n` goods and `m` activities, and the abstract `CostFunction n` on demands `Fin n → ℝ`; the admissible price set is `P = {p : Fin n → ℝ | 0 ≤ p ∧ Mᵀ p ≤ ℓ}`. PCOST supplies `CostFunction`, `restrict`, `support`, `cost_sum_le`, and `economyOneCost`.
- `LeanMarx.Leontief` (F2, Leontief baseline and one-valuation diagnostic): the `B = I` special case of `ProductionModel`, with `A ≥ 0`, `(I - Aᵀ)` invertible and inverse nonnegative; `p* = (I - Aᵀ)⁻¹ℓ` is the greatest price (`leontief_greatest_price`) and `C(d) = p*ᵀ d` for `d ≥ 0` (`leontiefCost_eq_dot`). The compact-price diagnostic (`one_valuation_diagnostic`) uses the support function of a compact price set; witnesses are `twoGood_witness` and `one_valuation_witness`.
- `LeanMarx.Production.SparseBound` (F3, sparse bound; `cost_le_sum_of_le`, `sum_restrict_powersetCard`, `sparse_bound`, `sparse_bound_symm`, witness `sparse_bound_economyOne`): general `CostFunction n` pairs `C, D` (not necessarily derived from a price set), agreeing on every nonnegative demand with `(support z).card ≤ k`; uses `restrict d S` and Finset sums over `k`-subsets. The public statement is `k * C d ≤ n * D d` (and the symmetric `k * D d ≤ n * C d`) for every nonnegative `d`, with explicit casts between integer and real arithmetic.
- `LeanMarx.Production.SharpExample` (F4, sharp example; `economyTwoCost_eq_economyOneCost`, `economyTwoCost_one`, `sharp_example`, `table_n3_k2`): Economy I is `economyOneCost n` with admissible price set `P_I = [0,1]^n` and cost `C_I` equal to the sum of quantities; Economy II is the support function of `P_II = {p ∈ [0,1]^n : Σ_i p_i ≤ k}` with cost `C_II`. Both are `CostFunction n` values (PCOST), agree on demands with support size at most `k`, and have `C_I(1) = n`, `C_II(1) = k`. The `n = 3, k = 2` table in handoff section 2 is F4/F5 context: F4 proves the sharpness values and the table rows (`table_n3_k2`, with `vec3`) and F5 reproduces the table numerically.
- F5 (LP experiment): the concrete matrix `[I_n | 1]` and labour vector `(1,…,1,k)` for Economy II, used in the Python driver; its objective values agree with the Economy I/Economy II costs `C_I`, `C_II` above, including the `n = 3, k = 2` table context.

## Restrictions and support identities

`restrict d S i = if i ∈ S then d i else 0`; `support d = {i | d i ≠ 0}` as a `Finset`; `support (restrict d S) ⊆ S`; `support d ⊆ S` implies `restrict d S = d`; for `d ≥ 0`, `restrict d S ≥ 0` and `restrict d S ≤ d`; and `CostFunction.cost_sum_le` combines subadditivity and positive homogeneity for Finset-indexed weighted sums.
