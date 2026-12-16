# Production notation

The general model fixes von Neumann's joint-production technology: `n` goods and `m`
activities, use matrix `A`, make matrix `B`, net-output matrix `M = B - A`, and labour
input `ℓ ≥ 0`. This is the joint-production technology used in the Koopmans-style
labour cost-minimisation linear programme, not the von Neumann growth model. The
Leontief model is the special case `B = I`; the single-output choice-of-technique
setting (the non-substitution theorem) lies between the general model and Leontief.

The production-geometry Lean modules are `LeanMarx.Production.Basic` (model and
cost functions), `LeanMarx.Production.SparseBound` (sparse-order bound),
`LeanMarx.Production.SharpExample` (capped-cube example),
`LeanMarx.Production.Observable` (observable price set),
`LeanMarx.Production.Projections` (sparse-order closures),
`LeanMarx.Production.Facets` (facet criterion),
`LeanMarx.Production.Indistinguishable` (indistinguishable economies and bundle
distances), `LeanMarx.Production.HiddenIntermediates` (binary splitting trees),
`LeanMarx.Production.Transport` (transport spreads),
`LeanMarx.Production.AdditiveError` (error of the additive valuation) and
`LeanMarx.Production.NormalizedRow` (normalized inverse row), all in
namespace `LeanMarx.Production`, and `LeanMarx.Production.Leontief` (Leontief
baseline) in namespace `LeanMarx.Leontief`. The Kliman price–labour correlation
modules are `LeanMarx.Production.Kliman.Moments` (finite-sample moments and
correlation domain), `LeanMarx.Production.Kliman.CommonScale` (common-scale
covariance and coefficient-of-variation bound),
`LeanMarx.Production.Kliman.Stability` (deflator invariance and stability
bound), `LeanMarx.Production.Kliman.FourIndustries` (four-industry
zero-correlation family), `LeanMarx.Production.Kliman.ProductiveWitness`
(productive full-rank witness and boundary),
`LeanMarx.Production.Kliman.ResourceMixing` (finite Dobrushin contraction for
resource ratios) and `LeanMarx.Production.Kliman.Permutation` (permutation
expectation and score equivalence), all in namespace
`LeanMarx.Production.Kliman`.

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
- `LeanMarx.Production.Observable` (`downwardClosure_eq_observableSet`, `P_downwardClosure_eq_observableSet`): for a nonempty compact convex `P ⊆ ℝⁿ≥0` with support function `C = support P`, the downward closure `K = downwardClosure P = {q ≥ 0 : ∃ p ∈ P, q ≤ p}` equals `observableSet P = {q ≥ 0 : ∀ d ≥ 0, qᵀd ≤ C(d)}`. Convexity is necessary: `P = {(1,0),(0,1)}` and `q = (1/2,1/2)` violate the equality. The `ProductionModel` instance assumes a bounded admissible set.
- `LeanMarx.Production.Projections` (`sparseOrderClosure_eq_projOrderSet`, `sparseOrderClosure_eq_projOrderSet_card`, `sparseOrderClosure_eq_downwardClosure`, `projection_characterisation_needs_convexity`): `K_k = sparseOrderClosure P k = {q ≥ 0 : qᵀd ≤ C(d) for all d ≥ 0 with |supp d| ≤ k}`. For nonempty compact convex nonnegative `P`, `K_k` is the set of `q ≥ 0` whose restriction to every coordinate set of size at most `k` lies in that coordinate projection of `K` (`coordProj`), of size exactly `k` when `k ≤ n`; `K_k = K` for `k ≥ n`. Convexity is necessary.
- `LeanMarx.Production.Facets` (`facetCriterion`, `facetCriterion_needs_compact`, `cappedCube_needs_observation_order_n`): `facetPolyhedron w b = {q ≥ 0 : wᵢᵀq ≤ bᵢ}` for a finite family with `wᵢ ≥ 0`; `Irredundant` means each inequality has a point `q ≥ 0` satisfying all the others and violating it; `FullDimensional` means nonempty interior. For an irredundant, full-dimensional, compact family, `K_k = K` iff every `wᵢ` has support of size at most `k`. Compactness is necessary. For the capped cube with `1 ≤ c < n`, `K_n = K` and `K_k ≠ K` for every `k < n`.
- `LeanMarx.Production.Indistinguishable` (`conversionModel_P_eq_trianglePriceSet`, `priceSupport_square_eq_conversion`, `bundleDistance_square`, `bundleDistance_conversion`, `bundleKernel_eq_orthogonalComplement`): `P = [0,1]²` and the triangle `P' = {0 ≤ p₁ ≤ p₂ ≤ 1}`, the admissible set of `conversionModel` (zero-labour conversion of good 2 into good 1), have equal support functions on `d ≥ 0`. `bundleDistance P x y = max_{p∈P} |pᵀ(x − y)|` is a seminorm distance whose kernel is the orthogonal complement of `span P`; it is `2` for `P` and `1` for `P'` at `x = (2,0)`, `y = (0,1)`.
- `LeanMarx.Production.HiddenIntermediates` (`tree_projection_eq_cappedCube`, `treeModel_atMostTwoOutputs`, `balanced4_witness`): for a binary tree `t : BTree` with `n = t.leafCount` leaves, `treeModel t k` has a root activity making the root intermediate for `k` labour, a zero-labour split of each internal node into its two children, and a labour-1 technique for each leaf. `leafProjection` of its admissible set onto the leaves is `cappedCube n k`, while every activity has at most two outputs.
- `LeanMarx.Production.Transport` (`transport_spread_eq_distance`, `threeNodeCycle_witness`): a `TransportNetwork` with costs `c_ij ≥ 0`, `FeasiblePrice` meaning `p_j − p_i ≤ c_ij`, `distance` the infimum of `Walk.cost`; on a strongly connected network `sSup (spreadSet N s t) = distance N s t`, attained by `distanceFrom N s`.
- `LeanMarx.Production.NormalizedRow` (`normalizedRow_recurrence`, `normalizedRow_matrix`, `example3_witness`): for a square real matrix `A` with two-sided inverse `L` of `1 − A` and an index `e` with `L_ee ≠ 0`, the normalized row `h_j = L_ej / L_ee` on `j ≠ e` satisfies `h_j = A_ej + Σ_{i≠e} A_ij h_i`, i.e. `(1 − Bᵀ)h = d` with `B` the matrix with row and column `e` deleted and `d_j = A_ej`; a 3×3 strictly lower triangular instance witnesses the hypotheses. Used for the cost sensitivities of the Austria energy-stress pilot (`experiments/austria_stress/`).
- `LeanMarx.Production.AdditiveError` (`additiveError_bound`, `additiveError_cappedCube`, `cappedCube_sharp_eq`, `additiveError_eq_zero_iff_forall`): for nonempty compact `P` with `u = supportVector P` and `Δ = additiveError P = Σ uᵢ − C(1)`, `0 ≤ uᵀd − C(d) ≤ ‖d‖ · Δ` for `d ≥ 0` (`‖·‖` is the sup norm); equality `n − k` for the capped cube at `d = 1`; `Δ = 0` exactly when `C` is additive on `d ≥ 0`. `C` is the support function; reading it as a minimum labour cost rests on LP duality, checked numerically but not proved in Lean.
- F5 (LP experiment): the concrete matrix `[I_n | 1]` and labour vector `(1,…,1,k)` for Economy II, used in the Python driver; its objective values agree with the Economy I/Economy II costs `C_I`, `C_II` above, including the `n = 3, k = 2` table context.

## Kliman price–labour correlation modules

The seven modules `Moments`, `CommonScale`, `Stability`, `FourIndustries`,
`ProductiveWitness`, `ResourceMixing` and `Permutation` live in namespace
`LeanMarx.Production.Kliman` and study price–labour correlations, their
adjustment for cost and common scale, and the productive-witness family. The
namespace has distinct symbols `S`, `B`, `C`, `P`, `V`, `D`, `E`, `a`, `ℓ`,
`A`, `L`, `G` and `U` that must be qualified; in particular Kliman `S` is the
centred sum of squares, not the goods set, `B` is the centred cross-product,
not the make matrix, `C`, `P` and `V` are cost, price-total and value-total
vectors, `D` is log dispersion, `E` is mean, `a = 6/5`, `A` is the
productive-witness use matrix, `L` and `G` its Leontief inverse and transpose,
and `ℓ` its direct-labour vector rather than `ProductionModel.labour`. The
existing symbols table and production-geometry sections above are unchanged;
every Kliman symbol is documented here with its namespace qualification.

| Module | Qualified symbols | Model or setting |
| --- | --- | --- |
| `LeanMarx.Production.Kliman.Moments` | `mean`, `center`, `S`, `B`, `const`, `CorrDomain`, `corr` | finite nonempty `ι`, `CorrDomain x y := 0 < S x * S y` |
| `LeanMarx.Production.Kliman.CommonScale` | `E`, `Cov`, `Var`, `cvSq`, `qfun`, `xfun`, `yfun` | finite sample/product space, `Cov(QX,QY)=Var Q * E X * E Y`, coefficient-of-variation bound |
| `LeanMarx.Production.Kliman.Stability` | `PosVec`, `logRatio`, `sd`, `D`, `maxRelDev`, plus sharpness witnesses | positive vectors, `x = log(V/C)`, `y = log(P/C)`, `e = log(P/V)`, `y = x + e` |
| `LeanMarx.Production.Kliman.FourIndustries` | `a`, `C`, `V`, `P`, `levelV`, `levelP`, `logLevelV`, `logLevelP`, `logV`, `logP`, `m`, `h`, `maxDeviation`, `toleranceWitness`, `rawLogCorr` | `Fin 4`, `a = 6/5`, `0 < t < 1/10`, `C = (100,100,1000,1000)` |
| `LeanMarx.Production.Kliman.ProductiveWitness` | `w`, `b`, `d`, `U`, `A`, `ℓ`, `L`, `G`, `Ainv` | `Fin 4`, `w = 1/2`, `0 ≤ η ≤ 1/4`, `A = ηI + U`, `L = (I+3U)/(1−η)`, `G = Lᵀ` |
| `LeanMarx.Production.Kliman.ResourceMixing` | `MatrixNonnegative`, `NoZeroRows`, `VecPositive`, `ratio`, `outputRatio`, `rowWeights`, `vecMax`, `vecMin`, `osc`, `rowOverlap`, `minRowOverlap`, `tau`, `logRange`, and the `Fin 2` instance names | `G ≥ 0` with no zero rows and `b, c > 0` |
| `LeanMarx.Production.Kliman.Permutation` | `permute`, `pvar`, `pcov`, `sqLogDisp`, `permSum`, `permAvg`, `corrScore`, `x4`, `y4` | finite `ι`, average over `Equiv.Perm ι`, population variance/covariance |

## Restrictions and support identities

`restrict d S i = if i ∈ S then d i else 0`; `support d = {i | d i ≠ 0}` as a `Finset`; `support (restrict d S) ⊆ S`; `support d ⊆ S` implies `restrict d S = d`; for `d ≥ 0`, `restrict d S ≥ 0` and `restrict d S ≤ d`; and `CostFunction.cost_sum_le` combines subadditivity and positive homogeneity for Finset-indexed weighted sums.
