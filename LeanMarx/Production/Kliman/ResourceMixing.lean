import Mathlib

/-!
# Resource mixing contraction

For a nonnegative matrix `G` with no zero rows and positive resource vectors
`b, c > 0`, the row weights `W_{ij} = G_{ij} c_j / (G c)_i` are row-stochastic
and express the propagated ratio `(Gb)_i / (Gc)_i` as a weighted average of the
direct ratios `b_j / c_j`. The finite Dobrushin coefficient
`tau(W) = 1 - min_{i,k} ∑_j min(W_{ij}, W_{kj})` bounds the oscillation of the
propagated ratio, is sharp when `tau(W) > 0`, and yields a logarithmic range
corollary. Explicit `Fin 2` test instances cover the identity matrix, identical
rows, disjoint rows, and the rank-one-plus-diagonal matrix `[[2,1],[1,2]]`.

Public theorems:
- `mulVec_pos`
- `rowWeights_nonneg`
- `rowWeights_sum_eq_one`
- `outputRatio_eq_sum_rowWeights`
- `outputRatio_between_extrema`
- `osc_outputRatio_le_tau_mul_osc_ratio`
- `exists_sharp_positive_b`
- `tau_eq_zero_of_rows_coincide`
- `osc_outputRatio_eq_zero_of_tau_eq_zero`
- `logRange_outputRatio_le`
- `identity_instance`
- `identical_rows_instance`
- `disjoint_rows_instance`
- `rank_one_diagonal_instance`
-/

open Matrix

namespace LeanMarx.Production.Kliman

/-- Every entry of `G` is nonnegative. -/
def MatrixNonnegative {ι : Type*} (G : Matrix ι ι ℝ) : Prop :=
  ∀ i j : ι, 0 ≤ G i j

/-- No row of `G` is identically zero. -/
def NoZeroRows {ι : Type*} (G : Matrix ι ι ℝ) : Prop :=
  ∀ i : ι, ∃ j : ι, G i j ≠ 0

/-- Every coordinate of `v` is strictly positive. -/
def VecPositive {ι : Type*} (v : ι → ℝ) : Prop :=
  ∀ i : ι, 0 < v i

/-- The coordinate ratio vector `r_j = b_j / c_j`. -/
noncomputable def ratio {ι : Type*} (b c : ι → ℝ) : ι → ℝ :=
  fun j => b j / c j

/-- The propagated output ratio `(Gb)_i / (Gc)_i`. -/
noncomputable def outputRatio {ι : Type*} [Fintype ι]
    (G : Matrix ι ι ℝ) (b c : ι → ℝ) : ι → ℝ :=
  fun i => (G *ᵥ b) i / (G *ᵥ c) i

/-- The row-stochastic mixing matrix `W_{ij} = G_{ij} c_j / (G c)_i`. -/
noncomputable def rowWeights {ι : Type*} [Fintype ι]
    (G : Matrix ι ι ℝ) (c : ι → ℝ) : Matrix ι ι ℝ :=
  fun i j => G i j * c j / (G *ᵥ c) i

/-- The finite maximum of a vector over a nonempty finite index type. -/
noncomputable def vecMax {ι : Type*} [Fintype ι] [Nonempty ι] (r : ι → ℝ) : ℝ :=
  Finset.univ.sup' ⟨Classical.arbitrary ι, Finset.mem_univ _⟩ r

/-- The finite minimum of a vector over a nonempty finite index type. -/
noncomputable def vecMin {ι : Type*} [Fintype ι] [Nonempty ι] (r : ι → ℝ) : ℝ :=
  Finset.univ.inf' ⟨Classical.arbitrary ι, Finset.mem_univ _⟩ r

/-- The oscillation `max r - min r`. -/
noncomputable def osc {ι : Type*} [Fintype ι] [Nonempty ι] (r : ι → ℝ) : ℝ :=
  vecMax r - vecMin r

/-- The overlap `∑_j min(W_{ij}, W_{kj})` of two rows. -/
noncomputable def rowOverlap {ι : Type*} [Fintype ι]
    (W : Matrix ι ι ℝ) (i k : ι) : ℝ :=
  ∑ j : ι, min (W i j) (W k j)

/-- The minimum row overlap over ordered pairs of rows. -/
noncomputable def minRowOverlap {ι : Type*} [Fintype ι] [Nonempty ι]
    (W : Matrix ι ι ℝ) : ℝ :=
  Finset.univ.inf' ⟨Classical.arbitrary (ι × ι), Finset.mem_univ _⟩
    (fun p : ι × ι => rowOverlap W p.1 p.2)

/-- The finite Dobrushin contraction coefficient. -/
noncomputable def tau {ι : Type*} [Fintype ι] [Nonempty ι]
    (W : Matrix ι ι ℝ) : ℝ :=
  1 - minRowOverlap W

/-- The log range `log (max r / min r)` of the ratio vector. -/
noncomputable def logRange {ι : Type*} [Fintype ι] [Nonempty ι]
    (b c : ι → ℝ) : ℝ :=
  Real.log (vecMax (ratio b c) / vecMin (ratio b c))

/-- Reference vector `c = (1, 1)` on `Fin 2`. -/
noncomputable def unitPair : Fin 2 → ℝ := ![1, 1]

/-- Identity matrix on `Fin 2`. -/
noncomputable def matIdentity : Matrix (Fin 2) (Fin 2) ℝ :=
  !![1, 0; 0, 1]

/-- Matrix with identical rows on `Fin 2`. -/
noncomputable def matIdentical : Matrix (Fin 2) (Fin 2) ℝ :=
  !![1, 1; 1, 1]

/-- Matrix with disjoint supports of rows, `diag(2, 1)`. -/
noncomputable def matDisjoint : Matrix (Fin 2) (Fin 2) ℝ :=
  !![2, 0; 0, 1]

/-- Rank-one-plus-diagonal matrix `[[2,1],[1,2]]` on `Fin 2`. -/
noncomputable def matRankOneDiagonal : Matrix (Fin 2) (Fin 2) ℝ :=
  !![2, 1; 1, 2]

/-- Sharpness ratio witness `b = (2, 1)` on `Fin 2`. -/
noncomputable def vecSharp : Fin 2 → ℝ := ![2, 1]

private lemma vecMin_le {ι : Type*} [Fintype ι] [Nonempty ι] (r : ι → ℝ) (j : ι) :
    vecMin r ≤ r j := by
  unfold vecMin
  let H : (Finset.univ : Finset ι).Nonempty := ⟨Classical.arbitrary ι, Finset.mem_univ _⟩
  change Finset.univ.inf' H r ≤ r j
  rw [Finset.inf'_le_iff]
  exact ⟨j, Finset.mem_univ j, le_rfl⟩

private lemma le_vecMax {ι : Type*} [Fintype ι] [Nonempty ι] (r : ι → ℝ) (j : ι) :
    r j ≤ vecMax r := by
  unfold vecMax
  let H : (Finset.univ : Finset ι).Nonempty := ⟨Classical.arbitrary ι, Finset.mem_univ _⟩
  change r j ≤ Finset.univ.sup' H r
  rw [Finset.le_sup'_iff]
  exact ⟨j, Finset.mem_univ j, le_rfl⟩

private lemma vecMax_le {ι : Type*} [Fintype ι] [Nonempty ι] (r : ι → ℝ) {a : ℝ}
    (h : ∀ j, r j ≤ a) : vecMax r ≤ a := by
  unfold vecMax
  let H : (Finset.univ : Finset ι).Nonempty := ⟨Classical.arbitrary ι, Finset.mem_univ _⟩
  change Finset.univ.sup' H r ≤ a
  rw [Finset.sup'_le_iff]
  intro j _
  exact h j

private lemma le_vecMin {ι : Type*} [Fintype ι] [Nonempty ι] (r : ι → ℝ) {a : ℝ}
    (h : ∀ j, a ≤ r j) : a ≤ vecMin r := by
  unfold vecMin
  let H : (Finset.univ : Finset ι).Nonempty := ⟨Classical.arbitrary ι, Finset.mem_univ _⟩
  change a ≤ Finset.univ.inf' H r
  rw [Finset.le_inf'_iff]
  intro j _
  exact h j

private lemma vecMin_le_vecMax {ι : Type*} [Fintype ι] [Nonempty ι] (r : ι → ℝ) :
    vecMin r ≤ vecMax r := by
  let j : ι := Classical.arbitrary ι
  exact le_trans (vecMin_le r j) (le_vecMax r j)

private lemma minRowOverlap_le {ι : Type*} [Fintype ι] [Nonempty ι]
    (W : Matrix ι ι ℝ) (i k : ι) :
    minRowOverlap W ≤ rowOverlap W i k := by
  unfold minRowOverlap
  let H : (Finset.univ : Finset (ι × ι)).Nonempty :=
    ⟨Classical.arbitrary (ι × ι), Finset.mem_univ _⟩
  change Finset.univ.inf' H (fun p : ι × ι => rowOverlap W p.1 p.2) ≤
    rowOverlap W i k
  rw [Finset.inf'_le_iff]
  exact ⟨(i, k), Finset.mem_univ _, le_rfl⟩

private lemma le_minRowOverlap {ι : Type*} [Fintype ι] [Nonempty ι]
    (W : Matrix ι ι ℝ) {a : ℝ}
    (h : ∀ i k : ι, a ≤ rowOverlap W i k) :
    a ≤ minRowOverlap W := by
  unfold minRowOverlap
  let H : (Finset.univ : Finset (ι × ι)).Nonempty :=
    ⟨Classical.arbitrary (ι × ι), Finset.mem_univ _⟩
  change a ≤ Finset.univ.inf' H (fun p : ι × ι => rowOverlap W p.1 p.2)
  rw [Finset.le_inf'_iff]
  intro p _
  exact h p.1 p.2

private lemma rowOverlap_le_rowSum {ι : Type*} [Fintype ι]
    (W : Matrix ι ι ℝ) (i k : ι) :
    rowOverlap W i k ≤ ∑ j : ι, W i j := by
  unfold rowOverlap
  exact Finset.sum_le_sum (fun j _ => min_le_left _ _)

private lemma tau_nonneg {ι : Type*} [Fintype ι] [Nonempty ι]
    {W : Matrix ι ι ℝ} (hW1 : ∀ i, ∑ j : ι, W i j = 1) :
    0 ≤ tau W := by
  unfold tau
  have hle : minRowOverlap W ≤ 1 := by
    let i : ι := Classical.arbitrary ι
    calc
      minRowOverlap W ≤ rowOverlap W i i := minRowOverlap_le W i i
      _ ≤ ∑ j : ι, W i j := rowOverlap_le_rowSum W i i
      _ = 1 := hW1 i
  linarith

private lemma weighted_diff_le_overlap {ι : Type*} [Fintype ι]
    {W : Matrix ι ι ℝ} (hW0 : MatrixNonnegative W)
    (hW1 : ∀ i, ∑ j : ι, W i j = 1) (r : ι → ℝ)
    {M m : ℝ} (hM : ∀ j, r j ≤ M) (hm : ∀ j, m ≤ r j) (i k : ι) :
    (∑ j : ι, W i j * r j) - (∑ j : ι, W k j * r j)
      ≤ (M - m) * (1 - rowOverlap W i k) := by
  let a : ι → ℝ := fun j => min (W i j) (W k j)
  let p : ι → ℝ := fun j => W i j - a j
  let q : ι → ℝ := fun j => W k j - a j
  have hp0 : ∀ j, 0 ≤ p j := fun j => sub_nonneg.mpr (min_le_left _ _)
  have hq0 : ∀ j, 0 ≤ q j := fun j => sub_nonneg.mpr (min_le_right _ _)
  have hsum_p : ∑ j : ι, p j = 1 - rowOverlap W i k := by
    have hsub : ∑ j : ι, p j = (∑ j : ι, W i j) - ∑ j : ι, a j := by
      simp [p, Finset.sum_sub_distrib]
    rw [hsub, hW1 i]
    rfl
  have hsum_q : ∑ j : ι, q j = 1 - rowOverlap W i k := by
    have hsub : ∑ j : ι, q j = (∑ j : ι, W k j) - ∑ j : ι, a j := by
      simp [q, Finset.sum_sub_distrib]
    rw [hsub, hW1 k]
    rfl

  have hdiff : (∑ j : ι, W i j * r j) - (∑ j : ι, W k j * r j)
      = ∑ j : ι, (p j - q j) * r j := by
    rw [← Finset.sum_sub_distrib]
    apply Finset.sum_congr rfl
    intro j _
    have hpj : p j - q j = W i j - W k j := by
      dsimp [p, q]
      ring
    rw [hpj]
    ring
  have hp_bound : ∑ j : ι, p j * r j ≤ M * ∑ j : ι, p j := by
    calc
      ∑ j : ι, p j * r j ≤ ∑ j : ι, p j * M := by
        apply Finset.sum_le_sum
        intro j _
        exact mul_le_mul_of_nonneg_left (hM j) (hp0 j)
      _ = (∑ j : ι, p j) * M := by rw [Finset.sum_mul]
      _ = M * ∑ j : ι, p j := by ring
  have hq_bound : m * ∑ j : ι, q j ≤ ∑ j : ι, q j * r j := by
    calc
      m * ∑ j : ι, q j = ∑ j : ι, m * q j := by rw [Finset.mul_sum]
      _ = ∑ j : ι, q j * m := by
        apply Finset.sum_congr rfl
        intro j _
        ring
      _ ≤ ∑ j : ι, q j * r j := by
        apply Finset.sum_le_sum
        intro j _
        exact mul_le_mul_of_nonneg_left (hm j) (hq0 j)
  have hsplit : ∑ j : ι, (p j - q j) * r j
      = ∑ j : ι, p j * r j - ∑ j : ι, q j * r j := by
    rw [← Finset.sum_sub_distrib]
    apply Finset.sum_congr rfl
    intro j _
    ring
  rw [hdiff, hsplit]
  have hpq : ∑ j : ι, p j = ∑ j : ι, q j := by rw [hsum_p, hsum_q]
  have hr : M * (∑ j : ι, p j) - m * (∑ j : ι, q j)
      = (M - m) * (1 - rowOverlap W i k) := by
    rw [hsum_p, hsum_q]
    ring
  linarith

private lemma mulVec_fin2 (G : Matrix (Fin 2) (Fin 2) ℝ) (v : Fin 2 → ℝ) (i : Fin 2) :
    (G *ᵥ v) i = G i 0 * v 0 + G i 1 * v 1 := by
  rw [Matrix.mulVec_apply_eq_sum, Fin.sum_univ_two]

private lemma vecMax_fin2 (r : Fin 2 → ℝ) : vecMax r = max (r 0) (r 1) := by
  apply le_antisymm
  · apply vecMax_le
    intro j
    fin_cases j
    · exact le_max_left _ _
    · exact le_max_right _ _
  · exact max_le (le_vecMax r 0) (le_vecMax r 1)

private lemma vecMin_fin2 (r : Fin 2 → ℝ) : vecMin r = min (r 0) (r 1) := by
  apply le_antisymm
  · exact le_min (vecMin_le r 0) (vecMin_le r 1)
  · apply le_vecMin
    intro j
    fin_cases j
    · exact min_le_left _ _
    · exact min_le_right _ _


private lemma minRowOverlap_one_fin2 :
    minRowOverlap (1 : Matrix (Fin 2) (Fin 2) ℝ) = 0 := by
  apply le_antisymm
  · calc
      minRowOverlap (1 : Matrix (Fin 2) (Fin 2) ℝ)
          ≤ rowOverlap (1 : Matrix (Fin 2) (Fin 2) ℝ) 0 1 := minRowOverlap_le _ 0 1
      _ = 0 := by
        unfold rowOverlap
        simp [Fin.sum_univ_two, Matrix.one_apply]
  · apply le_minRowOverlap
    intro i k
    fin_cases i <;> fin_cases k <;>
      simp [rowOverlap, Fin.sum_univ_two, Matrix.one_apply]

theorem mulVec_pos {ι : Type*} [Fintype ι] [DecidableEq ι] [Nonempty ι]
    {G : Matrix ι ι ℝ} {c : ι → ℝ}
    (hG : MatrixNonnegative G) (hrows : NoZeroRows G) (hc : VecPositive c)
    (i : ι) :
    0 < (G *ᵥ c) i := by
  obtain ⟨j0, hj0⟩ := hrows i
  have hpos : 0 < G i j0 := lt_of_le_of_ne (hG i j0) (Ne.symm hj0)
  rw [Matrix.mulVec_apply_eq_sum]
  exact Finset.sum_pos'
    (fun j _ => mul_nonneg (hG i j) (le_of_lt (hc j)))
    ⟨j0, Finset.mem_univ _, mul_pos hpos (hc j0)⟩

theorem rowWeights_nonneg {ι : Type*} [Fintype ι] [DecidableEq ι] [Nonempty ι]
    {G : Matrix ι ι ℝ} {c : ι → ℝ}
    (hG : MatrixNonnegative G) (hrows : NoZeroRows G) (hc : VecPositive c) :
    MatrixNonnegative (rowWeights G c) := by
  intro i j
  unfold rowWeights
  exact div_nonneg (mul_nonneg (hG i j) (le_of_lt (hc j)))
    (le_of_lt (mulVec_pos hG hrows hc i))

theorem rowWeights_sum_eq_one {ι : Type*} [Fintype ι] [DecidableEq ι] [Nonempty ι]
    {G : Matrix ι ι ℝ} {c : ι → ℝ}
    (hG : MatrixNonnegative G) (hrows : NoZeroRows G) (hc : VecPositive c)
    (i : ι) :
    ∑ j : ι, rowWeights G c i j = 1 := by
  unfold rowWeights
  rw [← Finset.sum_div]
  have hsum : (∑ j : ι, G i j * c j) = (G *ᵥ c) i :=

    (Matrix.mulVec_apply_eq_sum G c i).symm
  rw [hsum]
  exact div_self (ne_of_gt (mulVec_pos hG hrows hc i))

theorem outputRatio_eq_sum_rowWeights {ι : Type*} [Fintype ι] [DecidableEq ι] [Nonempty ι]
    {G : Matrix ι ι ℝ} {b c : ι → ℝ}
    (hG : MatrixNonnegative G) (hrows : NoZeroRows G)
    (hb : VecPositive b) (hc : VecPositive c) (i : ι) :
    outputRatio G b c i = ∑ j : ι, rowWeights G c i j * ratio b c j := by
  have hterm : ∀ j : ι,
      rowWeights G c i j * ratio b c j
        = G i j * b j / (G *ᵥ c) i := by
    intro j
    unfold rowWeights ratio
    have hcj : c j ≠ 0 := ne_of_gt (hc j)
    field_simp [hcj]
  calc
    outputRatio G b c i = (G *ᵥ b) i / (G *ᵥ c) i := rfl
    _ = (∑ j : ι, G i j * b j) / (G *ᵥ c) i := by
      rw [Matrix.mulVec_apply_eq_sum]
    _ = ∑ j : ι, G i j * b j / (G *ᵥ c) i := by
      rw [Finset.sum_div]
    _ = ∑ j : ι, rowWeights G c i j * ratio b c j := by
      apply Finset.sum_congr rfl
      intro j _
      rw [hterm j]

theorem outputRatio_between_extrema {ι : Type*} [Fintype ι] [DecidableEq ι] [Nonempty ι]
    {G : Matrix ι ι ℝ} {b c : ι → ℝ}
    (hG : MatrixNonnegative G) (hrows : NoZeroRows G)
    (hb : VecPositive b) (hc : VecPositive c) (i : ι) :
    vecMin (ratio b c) ≤ outputRatio G b c i ∧
    outputRatio G b c i ≤ vecMax (ratio b c) := by
  have hW0 : MatrixNonnegative (rowWeights G c) := rowWeights_nonneg hG hrows hc
  have hW1 : ∀ i : ι, ∑ j : ι, rowWeights G c i j = 1 :=
    rowWeights_sum_eq_one hG hrows hc
  constructor
  · rw [outputRatio_eq_sum_rowWeights hG hrows hb hc i]
    calc
      vecMin (ratio b c)
          = vecMin (ratio b c) * 1 := by ring
      _ = vecMin (ratio b c) * (∑ j : ι, rowWeights G c i j) := by rw [hW1 i]
      _ = ∑ j : ι, vecMin (ratio b c) * rowWeights G c i j := by rw [Finset.mul_sum]
      _ = ∑ j : ι, rowWeights G c i j * vecMin (ratio b c) := by
        apply Finset.sum_congr rfl
        intro j _
        ring
      _ ≤ ∑ j : ι, rowWeights G c i j * ratio b c j := by
        apply Finset.sum_le_sum
        intro j _
        exact mul_le_mul_of_nonneg_left (vecMin_le (ratio b c) j) (hW0 i j)
  · rw [outputRatio_eq_sum_rowWeights hG hrows hb hc i]
    calc
      ∑ j : ι, rowWeights G c i j * ratio b c j
          ≤ ∑ j : ι, rowWeights G c i j * vecMax (ratio b c) := by
        apply Finset.sum_le_sum
        intro j _
        exact mul_le_mul_of_nonneg_left (le_vecMax (ratio b c) j) (hW0 i j)
      _ = (∑ j : ι, rowWeights G c i j) * vecMax (ratio b c) := by rw [Finset.sum_mul]
      _ = 1 * vecMax (ratio b c) := by rw [hW1 i]
      _ = vecMax (ratio b c) := by ring

theorem osc_outputRatio_le_tau_mul_osc_ratio {ι : Type*}
    [Fintype ι] [DecidableEq ι] [Nonempty ι]
    {G : Matrix ι ι ℝ} {b c : ι → ℝ}
    (hG : MatrixNonnegative G) (hrows : NoZeroRows G)
    (hb : VecPositive b) (hc : VecPositive c) :
    osc (outputRatio G b c) ≤ tau (rowWeights G c) * osc (ratio b c) := by
  have hW0 : MatrixNonnegative (rowWeights G c) := rowWeights_nonneg hG hrows hc
  have hW1 : ∀ i : ι, ∑ j : ι, rowWeights G c i j = 1 :=
    rowWeights_sum_eq_one hG hrows hc
  have hf : ∀ i : ι, outputRatio G b c i =
      ∑ j : ι, rowWeights G c i j * ratio b c j := fun i =>
    outputRatio_eq_sum_rowWeights hG hrows hb hc i
  let Hne : (Finset.univ : Finset ι).Nonempty :=
    ⟨Classical.arbitrary ι, Finset.mem_univ _⟩
  obtain ⟨k, -, hk⟩ := Finset.exists_mem_eq_inf' Hne (outputRatio G b c)
  have hfi : ∀ i : ι, outputRatio G b c i ≤
      vecMin (outputRatio G b c) +
        (vecMax (ratio b c) - vecMin (ratio b c)) * tau (rowWeights G c) := by
    intro i
    have hdiff := weighted_diff_le_overlap hW0 hW1 (ratio b c)
      (fun j => le_vecMax (ratio b c) j) (fun j => vecMin_le (ratio b c) j) i k
    rw [← hf i, ← hf k] at hdiff
    have h1 : 1 - rowOverlap (rowWeights G c) i k ≤ tau (rowWeights G c) := by
      unfold tau
      have hminle := minRowOverlap_le (rowWeights G c) i k
      linarith
    have hnonneg : 0 ≤ vecMax (ratio b c) - vecMin (ratio b c) :=
      sub_nonneg.mpr (vecMin_le_vecMax (ratio b c))
    have h2 := mul_le_mul_of_nonneg_left h1 hnonneg
    have h3 : (vecMax (ratio b c) - vecMin (ratio b c)) * tau (rowWeights G c)
        = tau (rowWeights G c) * (vecMax (ratio b c) - vecMin (ratio b c)) := by ring
    have hk' : outputRatio G b c k = vecMin (outputRatio G b c) := hk.symm
    rw [hk'] at hdiff
    rw [h3] at h2
    linarith
  have hmaxle : vecMax (outputRatio G b c) ≤
      vecMin (outputRatio G b c) +
        (vecMax (ratio b c) - vecMin (ratio b c)) * tau (rowWeights G c) :=
    vecMax_le (outputRatio G b c) hfi

  calc
    osc (outputRatio G b c)
        = vecMax (outputRatio G b c) - vecMin (outputRatio G b c) := rfl
    _ ≤ (vecMax (ratio b c) - vecMin (ratio b c)) * tau (rowWeights G c) := by
      linarith
    _ = tau (rowWeights G c) * osc (ratio b c) := by
      unfold osc
      ring

theorem exists_sharp_positive_b {ι : Type*} [Fintype ι] [DecidableEq ι] [Nonempty ι]
    {G : Matrix ι ι ℝ} {c : ι → ℝ}
    (hG : MatrixNonnegative G) (hrows : NoZeroRows G) (hc : VecPositive c)
    (htau : 0 < tau (rowWeights G c)) :
    ∃ b : ι → ℝ, VecPositive b ∧
      osc (outputRatio G b c) = tau (rowWeights G c) * osc (ratio b c) := by
  classical
  have hW0 : MatrixNonnegative (rowWeights G c) := rowWeights_nonneg hG hrows hc
  have hW1 : ∀ i : ι, ∑ j : ι, rowWeights G c i j = 1 :=
    rowWeights_sum_eq_one hG hrows hc
  have hminlt : minRowOverlap (rowWeights G c) < 1 := by
    unfold tau at htau
    linarith
  let Hne : (Finset.univ : Finset (ι × ι)).Nonempty :=
    ⟨Classical.arbitrary (ι × ι), Finset.mem_univ _⟩
  obtain ⟨⟨i, k⟩, -, hp⟩ := Finset.exists_mem_eq_inf' Hne
    (fun p : ι × ι => rowOverlap (rowWeights G c) p.1 p.2)
  have hpeq : minRowOverlap (rowWeights G c) = rowOverlap (rowWeights G c) i k := hp
  have hrowlt : rowOverlap (rowWeights G c) i k < 1 := by
    rw [← hpeq]
    exact hminlt
  have hnot : ¬ ∀ j : ι, rowWeights G c i j ≤ rowWeights G c k j := by
    intro hle
    have h1 : rowOverlap (rowWeights G c) i k = 1 := by
      unfold rowOverlap
      have hmin : ∀ j : ι,
          min (rowWeights G c i j) (rowWeights G c k j) = rowWeights G c i j := fun j =>
        min_eq_left (hle j)
      simp [hmin, hW1 i]
    linarith
  push_neg at hnot
  obtain ⟨j1, hj1⟩ : ∃ j : ι, rowWeights G c k j < rowWeights G c i j := hnot
  have hexists_le : ∃ j0 : ι, rowWeights G c i j0 ≤ rowWeights G c k j0 := by
    by_contra hcon
    push_neg at hcon
    have hlt_sum : (∑ j : ι, rowWeights G c k j) < ∑ j : ι, rowWeights G c i j := by
      apply Finset.sum_lt_sum
      · intro j _
        exact le_of_lt (hcon j)
      · exact ⟨j1, Finset.mem_univ _, hj1⟩
    rw [hW1 k, hW1 i] at hlt_sum
    linarith
  obtain ⟨j0, hj0⟩ := hexists_le
  let b : ι → ℝ := fun j => c j * (if rowWeights G c i j > rowWeights G c k j then 2 else 1)
  have hb : VecPositive b := by
    intro j
    unfold b
    have hfac : (0 : ℝ) < (if rowWeights G c i j > rowWeights G c k j then 2 else 1) := by
      split_ifs <;> norm_num
    exact mul_pos (hc j) hfac
  have hratio : ∀ j : ι, ratio b c j =
      if rowWeights G c i j > rowWeights G c k j then 2 else 1 := by
    intro j
    unfold ratio b
    have hcj : c j ≠ 0 := ne_of_gt (hc j)
    field_simp [hcj]
  have hmaxr : vecMax (ratio b c) = 2 := by
    apply le_antisymm
    · apply vecMax_le
      intro j
      rw [hratio j]
      split_ifs <;> norm_num
    · have h := le_vecMax (ratio b c) j1

      rw [hratio j1] at h
      have hcond : rowWeights G c i j1 > rowWeights G c k j1 := hj1
      rw [if_pos hcond] at h
      exact h
  have hminr : vecMin (ratio b c) = 1 := by
    apply le_antisymm
    · have hcond : ¬ (rowWeights G c i j0 > rowWeights G c k j0) := by linarith
      have h := vecMin_le (ratio b c) j0
      rw [hratio j0] at h
      rw [if_neg hcond] at h
      exact h
    · apply le_vecMin
      intro j
      rw [hratio j]
      split_ifs <;> norm_num

  have hoscr : osc (ratio b c) = 1 := by
    unfold osc
    rw [hmaxr, hminr]
    norm_num
  have hf_eq : ∀ l : ι, outputRatio G b c l =
      1 + ∑ j : ι, (if rowWeights G c i j > rowWeights G c k j
        then rowWeights G c l j else 0) := by
    intro l
    rw [outputRatio_eq_sum_rowWeights hG hrows hb hc l]
    have hsum : ∑ j : ι, rowWeights G c l j * ratio b c j
        = ∑ j : ι, (rowWeights G c l j +
            (if rowWeights G c i j > rowWeights G c k j
              then rowWeights G c l j else 0)) := by
      apply Finset.sum_congr rfl
      intro j _
      rw [hratio j]
      split_ifs <;> ring
    rw [hsum, Finset.sum_add_distrib, hW1 l]
  have hdiff_val : outputRatio G b c i - outputRatio G b c k =
      1 - rowOverlap (rowWeights G c) i k := by
    rw [hf_eq i, hf_eq k]
    have hlin : (1 + (∑ j : ι, (if rowWeights G c i j > rowWeights G c k j
          then rowWeights G c i j else 0))) -
        (1 + (∑ j : ι, (if rowWeights G c i j > rowWeights G c k j
          then rowWeights G c k j else 0)))
        = (∑ j : ι, (if rowWeights G c i j > rowWeights G c k j
          then rowWeights G c i j else 0)) -
        (∑ j : ι, (if rowWeights G c i j > rowWeights G c k j
          then rowWeights G c k j else 0)) := by
      ring
    rw [hlin]
    have hsub : (∑ j : ι, (if rowWeights G c i j > rowWeights G c k j
          then rowWeights G c i j else 0)) -
        (∑ j : ι, (if rowWeights G c i j > rowWeights G c k j
          then rowWeights G c k j else 0))
        = ∑ j : ι, (rowWeights G c i j - min (rowWeights G c i j) (rowWeights G c k j)) := by
      rw [← Finset.sum_sub_distrib]
      apply Finset.sum_congr rfl
      intro j _
      split_ifs with h
      · have hmin : min (rowWeights G c i j) (rowWeights G c k j) =
            rowWeights G c k j := min_eq_right (le_of_lt h)
        rw [hmin]
      · have hle : rowWeights G c i j ≤ rowWeights G c k j := le_of_not_gt h
        have hmin : min (rowWeights G c i j) (rowWeights G c k j) =
            rowWeights G c i j := min_eq_left hle
        rw [hmin]
        ring
    rw [hsub]
    have hsub2 : ∑ j : ι, (rowWeights G c i j - min (rowWeights G c i j) (rowWeights G c k j))
        = (∑ j : ι, rowWeights G c i j) -
          ∑ j : ι, min (rowWeights G c i j) (rowWeights G c k j) := by
      rw [Finset.sum_sub_distrib]
    rw [hsub2, hW1 i]
    rfl

  have hdiff_tau : outputRatio G b c i - outputRatio G b c k =
      tau (rowWeights G c) := by
    rw [hdiff_val]
    unfold tau
    rw [hpeq]
  have hosc_ge : tau (rowWeights G c) ≤ osc (outputRatio G b c) := by
    have h1 := le_vecMax (outputRatio G b c) i
    have h2 := vecMin_le (outputRatio G b c) k
    calc
      tau (rowWeights G c) = outputRatio G b c i - outputRatio G b c k := hdiff_tau.symm
      _ ≤ vecMax (outputRatio G b c) - vecMin (outputRatio G b c) := by linarith
      _ = osc (outputRatio G b c) := rfl
  have hosc_le : osc (outputRatio G b c) ≤ tau (rowWeights G c) := by
    have h := osc_outputRatio_le_tau_mul_osc_ratio hG hrows hb hc
    rw [hoscr, mul_one] at h
    exact h
  have heq : osc (outputRatio G b c) = tau (rowWeights G c) :=
    le_antisymm hosc_le hosc_ge
  refine ⟨b, hb, ?_⟩
  rw [heq, hoscr, mul_one]

theorem tau_eq_zero_of_rows_coincide {ι : Type*}
    [Fintype ι] [DecidableEq ι] [Nonempty ι]
    {G : Matrix ι ι ℝ} {c : ι → ℝ}
    (hG : MatrixNonnegative G) (hrows : NoZeroRows G) (hc : VecPositive c)
    (hcoincide : ∀ i k j : ι, rowWeights G c i j = rowWeights G c k j) :
    tau (rowWeights G c) = 0 := by
  have hW1 : ∀ i : ι, ∑ j : ι, rowWeights G c i j = 1 :=
    rowWeights_sum_eq_one hG hrows hc
  have hrow : ∀ i k : ι, rowOverlap (rowWeights G c) i k = 1 := by
    intro i k
    unfold rowOverlap
    have hmin : ∀ j : ι,
        min (rowWeights G c i j) (rowWeights G c k j) = rowWeights G c i j := by
      intro j
      rw [← hcoincide i k j]
      exact min_self _
    simp [hmin, hW1 i]
  have hmin : minRowOverlap (rowWeights G c) = 1 := by
    apply le_antisymm
    · let i : ι := Classical.arbitrary ι
      calc
        minRowOverlap (rowWeights G c) ≤ rowOverlap (rowWeights G c) i i :=
          minRowOverlap_le _ i i
        _ = 1 := hrow i i
    · apply le_minRowOverlap
      intro i k
      rw [hrow i k]
  unfold tau
  rw [hmin]
  norm_num

theorem osc_outputRatio_eq_zero_of_tau_eq_zero {ι : Type*}
    [Fintype ι] [DecidableEq ι] [Nonempty ι]
    {G : Matrix ι ι ℝ} {b c : ι → ℝ}
    (hG : MatrixNonnegative G) (hrows : NoZeroRows G)
    (hb : VecPositive b) (hc : VecPositive c)
    (htau : tau (rowWeights G c) = 0) :
    osc (outputRatio G b c) = 0 := by
  have hle := osc_outputRatio_le_tau_mul_osc_ratio hG hrows hb hc
  rw [htau, zero_mul] at hle
  have hnonneg : 0 ≤ osc (outputRatio G b c) := by
    unfold osc
    exact sub_nonneg.mpr (vecMin_le_vecMax (outputRatio G b c))
  linarith

theorem logRange_outputRatio_le {ι : Type*}
    [Fintype ι] [DecidableEq ι] [Nonempty ι]
    {G : Matrix ι ι ℝ} {b c : ι → ℝ}
    (hG : MatrixNonnegative G) (hrows : NoZeroRows G)
    (hb : VecPositive b) (hc : VecPositive c) :
    logRange (G *ᵥ b) (G *ᵥ c) ≤
      Real.log (1 + tau (rowWeights G c) * (Real.exp (logRange b c) - 1)) := by
  classical
  have hW1 : ∀ i : ι, ∑ j : ι, rowWeights G c i j = 1 :=
    rowWeights_sum_eq_one hG hrows hc
  have htau0 : 0 ≤ tau (rowWeights G c) := tau_nonneg hW1
  let Hne : (Finset.univ : Finset ι).Nonempty :=
    ⟨Classical.arbitrary ι, Finset.mem_univ _⟩
  obtain ⟨j0, -, hj0⟩ := Finset.exists_mem_eq_inf' Hne (ratio b c)
  have hminpos : 0 < vecMin (ratio b c) := by
    have hrel : vecMin (ratio b c) = ratio b c j0 := hj0
    rw [hrel]
    exact div_pos (hb j0) (hc j0)
  have hminmax : vecMin (ratio b c) ≤ vecMax (ratio b c) :=
    vecMin_le_vecMax (ratio b c)
  have hmaxpos : 0 < vecMax (ratio b c) :=
    lt_of_lt_of_le hminpos hminmax
  obtain ⟨i0, -, hi0⟩ := Finset.exists_mem_eq_inf' Hne (outputRatio G b c)
  have hmoutpos : 0 < vecMin (outputRatio G b c) := by
    have hrel : vecMin (outputRatio G b c) = outputRatio G b c i0 := hi0
    rw [hrel]
    exact div_pos (mulVec_pos hG hrows hb i0) (mulVec_pos hG hrows hc i0)
  have hmoutmax : vecMin (outputRatio G b c) ≤ vecMax (outputRatio G b c) :=
    vecMin_le_vecMax (outputRatio G b c)
  have hMoutpos : 0 < vecMax (outputRatio G b c) :=
    lt_of_lt_of_le hmoutpos hmoutmax
  have hm_le_mout : vecMin (ratio b c) ≤ vecMin (outputRatio G b c) :=
    le_vecMin (outputRatio G b c) (fun i => (outputRatio_between_extrema hG hrows hb hc i).1)

  have hosc_bound : vecMax (outputRatio G b c) - vecMin (outputRatio G b c)
      ≤ tau (rowWeights G c) *
          (vecMax (ratio b c) - vecMin (ratio b c)) :=
    osc_outputRatio_le_tau_mul_osc_ratio hG hrows hb hc
  have hmM_nonneg : 0 ≤ vecMax (ratio b c) - vecMin (ratio b c) :=
    sub_nonneg.mpr hminmax
  have hfrac : vecMax (outputRatio G b c) / vecMin (outputRatio G b c) - 1
      ≤ tau (rowWeights G c) * (vecMax (ratio b c) / vecMin (ratio b c) - 1) := by
    have h1 : (vecMax (outputRatio G b c) - vecMin (outputRatio G b c)) /
        vecMin (outputRatio G b c)
        ≤ (tau (rowWeights G c) *
            (vecMax (ratio b c) - vecMin (ratio b c))) /
          vecMin (outputRatio G b c) :=
      div_le_div_of_nonneg_right hosc_bound (le_of_lt hmoutpos)
    have h2 : (tau (rowWeights G c) *
            (vecMax (ratio b c) - vecMin (ratio b c))) /
          vecMin (outputRatio G b c)
        ≤ (tau (rowWeights G c) *
            (vecMax (ratio b c) - vecMin (ratio b c))) /
          vecMin (ratio b c) :=
      div_le_div_of_nonneg_left (mul_nonneg htau0 hmM_nonneg) hminpos hm_le_mout
    have h3 : (vecMax (outputRatio G b c) - vecMin (outputRatio G b c)) /
        vecMin (outputRatio G b c)
        = vecMax (outputRatio G b c) / vecMin (outputRatio G b c) - 1 := by
      field_simp [ne_of_gt hmoutpos]
    have h4 : (tau (rowWeights G c) *
            (vecMax (ratio b c) - vecMin (ratio b c))) /
          vecMin (ratio b c)
        = tau (rowWeights G c) * (vecMax (ratio b c) / vecMin (ratio b c) - 1) := by
      field_simp [ne_of_gt hminpos]

    linarith
  have hratio_bound : vecMax (outputRatio G b c) / vecMin (outputRatio G b c)
      ≤ 1 + tau (rowWeights G c) * (vecMax (ratio b c) / vecMin (ratio b c) - 1) := by
    linarith
  have hdivpos : 0 < vecMax (ratio b c) / vecMin (ratio b c) :=
    div_pos hmaxpos hminpos
  have hexp : Real.exp (logRange b c) = vecMax (ratio b c) / vecMin (ratio b c) := by
    unfold logRange
    exact Real.exp_log hdivpos
  have hrhs : 1 + tau (rowWeights G c) * (Real.exp (logRange b c) - 1)
      = 1 + tau (rowWeights G c) * (vecMax (ratio b c) / vecMin (ratio b c) - 1) := by
    rw [hexp]
  have hlogL : logRange (G *ᵥ b) (G *ᵥ c)
      = Real.log (vecMax (outputRatio G b c) / vecMin (outputRatio G b c)) := rfl
  rw [hlogL, hrhs]
  exact Real.log_le_log
    (div_pos hMoutpos hmoutpos) hratio_bound

theorem identity_instance :
    rowWeights matIdentity unitPair = (1 : Matrix (Fin 2) (Fin 2) ℝ) ∧
    tau (rowWeights matIdentity unitPair) = 1 ∧
    ∀ b : Fin 2 → ℝ, VecPositive b →
      outputRatio matIdentity b unitPair = ratio b unitPair := by
  have hW : rowWeights matIdentity unitPair = (1 : Matrix (Fin 2) (Fin 2) ℝ) := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [rowWeights, mulVec_fin2, matIdentity, unitPair, Matrix.one_apply] <;>
      norm_num
  have hmin : minRowOverlap (rowWeights matIdentity unitPair) = 0 := by
    rw [hW]
    exact minRowOverlap_one_fin2
  have htau : tau (rowWeights matIdentity unitPair) = 1 := by
    unfold tau
    rw [hmin]
    norm_num
  refine ⟨hW, htau, ?_⟩
  intro b _
  ext i
  fin_cases i <;>
    simp [outputRatio, ratio, mulVec_fin2, matIdentity, unitPair]

theorem identical_rows_instance :
    rowWeights matIdentical unitPair =
        !![(1 / 2 : ℝ), 1 / 2; 1 / 2, 1 / 2] ∧
    tau (rowWeights matIdentical unitPair) = 0 ∧
    ∀ b : Fin 2 → ℝ, VecPositive b →
      osc (outputRatio matIdentical b unitPair) = 0 := by
  have hW : rowWeights matIdentical unitPair =
      !![(1 / 2 : ℝ), 1 / 2; 1 / 2, 1 / 2] := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [rowWeights, mulVec_fin2, matIdentical, unitPair] <;> norm_num
  have hrow : ∀ i k : Fin 2,
      rowOverlap (rowWeights matIdentical unitPair) i k = 1 := by
    intro i k
    rw [hW]
    fin_cases i <;> fin_cases k <;>
      simp [rowOverlap, Fin.sum_univ_two] <;> norm_num
  have hmin : minRowOverlap (rowWeights matIdentical unitPair) = 1 := by
    apply le_antisymm
    · calc
        minRowOverlap (rowWeights matIdentical unitPair)
            ≤ rowOverlap (rowWeights matIdentical unitPair) 0 0 :=
          minRowOverlap_le _ 0 0
        _ = 1 := hrow 0 0
    · apply le_minRowOverlap
      intro i k
      rw [hrow i k]
  have htau : tau (rowWeights matIdentical unitPair) = 0 := by
    unfold tau
    rw [hmin]
    norm_num
  have hG : MatrixNonnegative matIdentical := by
    intro i j
    fin_cases i <;> fin_cases j <;> simp [matIdentical]
  have hrows : NoZeroRows matIdentical := by
    intro i
    fin_cases i
    · exact ⟨0, by simp [matIdentical]⟩
    · exact ⟨0, by simp [matIdentical]⟩
  have hc : VecPositive unitPair := by
    intro i
    fin_cases i <;> simp [unitPair]
  refine ⟨hW, htau, ?_⟩
  intro b hb
  exact osc_outputRatio_eq_zero_of_tau_eq_zero hG hrows hb hc htau

theorem disjoint_rows_instance :
    rowWeights matDisjoint unitPair = (1 : Matrix (Fin 2) (Fin 2) ℝ) ∧
    tau (rowWeights matDisjoint unitPair) = 1 ∧
    ∀ b : Fin 2 → ℝ, VecPositive b →
      outputRatio matDisjoint b unitPair = ratio b unitPair := by
  have hW : rowWeights matDisjoint unitPair = (1 : Matrix (Fin 2) (Fin 2) ℝ) := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [rowWeights, mulVec_fin2, matDisjoint, unitPair, Matrix.one_apply] <;>
      norm_num
  have hmin : minRowOverlap (rowWeights matDisjoint unitPair) = 0 := by
    rw [hW]
    exact minRowOverlap_one_fin2
  have htau : tau (rowWeights matDisjoint unitPair) = 1 := by
    unfold tau
    rw [hmin]
    norm_num
  refine ⟨hW, htau, ?_⟩
  intro b _
  ext i
  fin_cases i <;>
    simp [outputRatio, ratio, mulVec_fin2, matDisjoint, unitPair] <;> norm_num

theorem rank_one_diagonal_instance :
    matRankOneDiagonal = (1 : Matrix (Fin 2) (Fin 2) ℝ) + matIdentical ∧
    rowWeights matRankOneDiagonal unitPair =
        !![(2 / 3 : ℝ), 1 / 3; 1 / 3, 2 / 3] ∧
    tau (rowWeights matRankOneDiagonal unitPair) = 1 / 3 ∧
    osc (outputRatio matRankOneDiagonal vecSharp unitPair) = 1 / 3 ∧
    osc (ratio vecSharp unitPair) = 1 ∧
    osc (outputRatio matRankOneDiagonal vecSharp unitPair) =
      tau (rowWeights matRankOneDiagonal unitPair) *
        osc (ratio vecSharp unitPair) := by
  have hsum : matRankOneDiagonal = (1 : Matrix (Fin 2) (Fin 2) ℝ) + matIdentical := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [matRankOneDiagonal, matIdentical, Matrix.one_apply] <;> norm_num
  have hW : rowWeights matRankOneDiagonal unitPair =
      !![(2 / 3 : ℝ), 1 / 3; 1 / 3, 2 / 3] := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp [rowWeights, mulVec_fin2, matRankOneDiagonal, unitPair] <;> norm_num
  have hmin : minRowOverlap (rowWeights matRankOneDiagonal unitPair) = 2 / 3 := by
    apply le_antisymm
    · calc
        minRowOverlap (rowWeights matRankOneDiagonal unitPair)
            ≤ rowOverlap (rowWeights matRankOneDiagonal unitPair) 0 1 :=
          minRowOverlap_le _ 0 1
        _ = 2 / 3 := by
          rw [hW]
          simp [rowOverlap, Fin.sum_univ_two]
          norm_num
    · apply le_minRowOverlap
      intro i k
      rw [hW]
      fin_cases i <;> fin_cases k <;>
        simp [rowOverlap, Fin.sum_univ_two] <;> norm_num
  have htau : tau (rowWeights matRankOneDiagonal unitPair) = 1 / 3 := by
    unfold tau
    rw [hmin]
    norm_num
  have hout : outputRatio matRankOneDiagonal vecSharp unitPair =
      ![(5 / 3 : ℝ), 4 / 3] := by

    ext i
    fin_cases i <;>
      simp [outputRatio, mulVec_fin2, matRankOneDiagonal, vecSharp, unitPair] <;>
      norm_num
  have hosc_out : osc (outputRatio matRankOneDiagonal vecSharp unitPair) = 1 / 3 := by
    rw [hout]
    simp [osc, vecMax_fin2, vecMin_fin2]
    norm_num
  have hrat : ratio vecSharp unitPair = ![(2 : ℝ), 1] := by
    ext i
    fin_cases i <;> simp [ratio, vecSharp, unitPair]
  have hosc_rat : osc (ratio vecSharp unitPair) = 1 := by
    rw [hrat]
    simp [osc, vecMax_fin2, vecMin_fin2]
    norm_num
  refine ⟨hsum, hW, htau, hosc_out, hosc_rat, ?_⟩
  rw [hosc_out, htau, hosc_rat]
  norm_num

end LeanMarx.Production.Kliman
