import Mathlib

/-!
# Finite-sample moments

Over a finite nonempty index type `ι`, this module sets up the elementary
finite-sample moment vocabulary. For a real-valued series `z : ι → ℝ`, the
sample mean is `mean z = (∑ i, z i) / |ι|`, the centred series is
`center z i = z i - mean z`, the centred sum of squares is
`S z = ∑ i, (center z i)^2`, and the centred cross-product is
`B x y = ∑ i, center x i * center y i`. The constant series `const a` has
zero centred sum of squares, and the remaining algebraic laws record
additivity, homogeneity, symmetry, and invariance under adding constants.

Correlation is defined only on the nondegeneracy domain
`CorrDomain x y := 0 < S x * S y`: `corr x y h = B x y / √(S x * S y)`
for an explicit proof `h : CorrDomain x y`. A constant series never lies in
this domain, so correlation is never reported as a total function on
degenerate data.

## Public definitions

- `mean`
- `center`
- `S`
- `B`
- `const`
- `CorrDomain`
- `corr`

## Public theorems

- `mean_const`
- `center_apply`
- `center_const`
- `mean_center`
- `center_add`
- `center_smul`
- `center_add_const`
- `S_nonneg`
- `S_const`
- `S_eq_B_self`
- `S_eq_zero_iff`
- `B_add_left`
- `B_add_right`
- `B_smul_left`
- `B_smul_right`
- `B_symm`
- `B_add_const_left`
- `B_add_const_right`
- `S_add_const`
- `CorrDomain_iff`
- `not_corrDomain_const_left`
- `not_corrDomain_const_right`
- `corr_eq_zero_iff`
- `CorrDomain_comm`
- `corr_comm`
- `corr_self`
-/

namespace LeanMarx.Production.Kliman

noncomputable def mean {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) : ℝ :=
  (∑ i : ι, z i) / (Fintype.card ι : ℝ)

noncomputable def center {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) : ι → ℝ :=
  fun i => z i - mean z

noncomputable def S {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) : ℝ :=
  ∑ i : ι, (center z i) ^ 2

noncomputable def B {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) : ℝ :=
  ∑ i : ι, center x i * center y i

def const {ι : Type*} (a : ℝ) : ι → ℝ := fun (_ : ι) => a

def CorrDomain {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) : Prop :=
  0 < S x * S y

noncomputable def corr {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ)
    (h : CorrDomain x y) : ℝ :=
  B x y / Real.sqrt (S x * S y)

theorem mean_const {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) :
    mean (const (ι := ι) a) = a := by
  unfold mean const
  have hc : (Fintype.card ι : ℝ) ≠ 0 := by
    exact_mod_cast (Fintype.card_pos (α := ι)).ne'
  rw [Finset.sum_const, Finset.card_univ, nsmul_eq_mul]
  exact mul_div_cancel_left₀ a hc

theorem center_apply {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) (i : ι) :
    center z i = z i - mean z := by
  rfl

theorem center_const {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) :
    center (const (ι := ι) a) = 0 := by
  funext i
  simp [center, const, mean_const]

theorem mean_center {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) :
    mean (center z) = 0 := by
  have hc : (Fintype.card ι : ℝ) ≠ 0 := by
    exact_mod_cast (Fintype.card_pos (α := ι)).ne'
  simp only [mean, center]
  rw [Finset.sum_sub_distrib, Finset.sum_const, Finset.card_univ, nsmul_eq_mul]
  field_simp [hc]
  ring

theorem center_add {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) :
    center (x + y) = center x + center y := by
  funext i
  have hc : (Fintype.card ι : ℝ) ≠ 0 := by
    exact_mod_cast (Fintype.card_pos (α := ι)).ne'
  simp only [mean, center, Pi.add_apply]
  rw [Finset.sum_add_distrib, add_div]
  field_simp [hc]
  ring

theorem center_smul {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) (x : ι → ℝ) :
    center (a • x) = a • center x := by
  funext i
  have hc : (Fintype.card ι : ℝ) ≠ 0 := by
    exact_mod_cast (Fintype.card_pos (α := ι)).ne'
  simp only [mean, center, Pi.smul_apply, smul_eq_mul]
  rw [← Finset.mul_sum]
  field_simp [hc]

theorem center_add_const {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) (a : ℝ) :
    center (z + const (ι := ι) a) = center z := by
  funext i
  have hc : (Fintype.card ι : ℝ) ≠ 0 := by
    exact_mod_cast (Fintype.card_pos (α := ι)).ne'
  simp only [mean, center, Pi.add_apply, const]
  rw [Finset.sum_add_distrib, Finset.sum_const, Finset.card_univ, nsmul_eq_mul, add_div]
  field_simp [hc]
  ring

theorem S_nonneg {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) :
    0 ≤ S z := by
  unfold S
  exact Finset.sum_nonneg (fun i _ => sq_nonneg (center z i))

theorem S_const {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) :
    S (const (ι := ι) a) = 0 := by
  unfold S
  simp [center_const]

theorem S_eq_B_self {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) :
    S z = B z z := by
  unfold S B
  apply Finset.sum_congr rfl
  intro i _
  ring

theorem S_eq_zero_iff {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) :
    S z = 0 ↔ ∃ a : ℝ, z = const (ι := ι) a := by
  constructor
  · intro h
    have hsum : (∑ i : ι, (center z i) ^ 2) = 0 := by
      simpa [S] using h
    have hzero := (Finset.sum_eq_zero_iff_of_nonneg
      (s := (Finset.univ : Finset ι))
      (f := fun i => (center z i) ^ 2)
      (fun i _ => sq_nonneg (center z i))).mp hsum
    refine ⟨mean z, ?_⟩
    funext i
    have hi : (center z i) ^ 2 = 0 := hzero i (Finset.mem_univ i)
    have hci : center z i = 0 := sq_eq_zero_iff.mp hi
    have hzi : z i - mean z = 0 := by simpa [center] using hci
    change z i = mean z
    linarith
  · rintro ⟨a, rfl⟩
    exact S_const a

theorem B_add_left {ι : Type*} [Fintype ι] [Nonempty ι] (x y z : ι → ℝ) :
    B (x + y) z = B x z + B y z := by
  unfold B
  rw [center_add x y]
  simp [Pi.add_apply, add_mul, Finset.sum_add_distrib]

theorem B_add_right {ι : Type*} [Fintype ι] [Nonempty ι] (x y z : ι → ℝ) :
    B x (y + z) = B x y + B x z := by
  unfold B
  rw [center_add y z]
  simp [Pi.add_apply, mul_add, Finset.sum_add_distrib]

theorem B_smul_left {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) (x y : ι → ℝ) :
    B (a • x) y = a * B x y := by
  unfold B
  rw [center_smul a x]
  simp only [Pi.smul_apply, smul_eq_mul]
  rw [Finset.mul_sum]
  apply Finset.sum_congr rfl
  intro i _
  ring

theorem B_smul_right {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) (x y : ι → ℝ) :
    B x (a • y) = a * B x y := by
  unfold B
  rw [center_smul a y]
  simp only [Pi.smul_apply, smul_eq_mul]
  rw [Finset.mul_sum]
  apply Finset.sum_congr rfl
  intro i _
  ring

theorem B_symm {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) :
    B x y = B y x := by
  unfold B
  apply Finset.sum_congr rfl
  intro i _
  ring

theorem B_add_const_left {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) (a : ℝ) :
    B (x + const (ι := ι) a) y = B x y := by
  unfold B
  rw [center_add_const x a]

theorem B_add_const_right {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) (a : ℝ) :
    B x (y + const (ι := ι) a) = B x y := by
  unfold B
  rw [center_add_const y a]

theorem S_add_const {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) (a : ℝ) :
    S (z + const (ι := ι) a) = S z := by
  unfold S
  rw [center_add_const z a]

theorem CorrDomain_iff {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) :
    CorrDomain x y ↔ 0 < S x ∧ 0 < S y := by
  constructor
  · intro h
    have hx : 0 < S x := by
      by_contra hx
      have hx0 : S x = 0 := le_antisymm (le_of_not_gt hx) (S_nonneg x)
      have hmul : 0 < S x * S y := h
      rw [hx0, zero_mul] at hmul
      exact lt_irrefl (0 : ℝ) hmul
    have hy : 0 < S y := by
      by_contra hy
      have hy0 : S y = 0 := le_antisymm (le_of_not_gt hy) (S_nonneg y)
      have hmul : 0 < S x * S y := h
      rw [hy0, mul_zero] at hmul
      exact lt_irrefl (0 : ℝ) hmul
    exact ⟨hx, hy⟩
  · rintro ⟨hx, hy⟩
    exact mul_pos hx hy

theorem not_corrDomain_const_left {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ)
    (y : ι → ℝ) : ¬ CorrDomain (const (ι := ι) a) y := by
  unfold CorrDomain
  simp [S_const]

theorem not_corrDomain_const_right {ι : Type*} [Fintype ι] [Nonempty ι] (x : ι → ℝ)
    (a : ℝ) : ¬ CorrDomain x (const (ι := ι) a) := by
  unfold CorrDomain
  simp [S_const]

theorem corr_eq_zero_iff {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ)
    (h : CorrDomain x y) : corr x y h = 0 ↔ B x y = 0 := by
  unfold corr
  have hpos : 0 < S x * S y := h
  have hden : Real.sqrt (S x * S y) ≠ 0 := (Real.sqrt_pos.mpr hpos).ne'
  rw [div_eq_zero_iff]
  simp [hden]

theorem CorrDomain_comm {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) :
    CorrDomain x y ↔ CorrDomain y x := by
  unfold CorrDomain
  rw [mul_comm]

theorem corr_comm {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ)
    (h : CorrDomain x y) : corr x y h = corr y x ((CorrDomain_comm x y).mp h) := by
  unfold corr
  rw [B_symm x y, mul_comm (S y) (S x)]

theorem corr_self {ι : Type*} [Fintype ι] [Nonempty ι] (x : ι → ℝ)
    (h : CorrDomain x x) : corr x x h = 1 := by
  unfold corr
  have hS : 0 < S x := ((CorrDomain_iff x x).mp h).1
  rw [← S_eq_B_self x]
  have hsqrt : Real.sqrt (S x * S x) = S x := by
    rw [← sq, Real.sqrt_sq hS.le]
  rw [hsqrt]
  exact div_self hS.ne'

example : mean (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0) = 1 / 2 := by
  norm_num [mean, Fin.sum_univ_two]

example : center (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0) =
    fun i : Fin 2 => if i = 0 then (1 / 2 : ℝ) else -1 / 2 := by
  funext i
  fin_cases i <;> norm_num [center, mean, Fin.sum_univ_two]

example : S (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0) = 1 / 2 := by
  norm_num [S, center, mean, Fin.sum_univ_two]

example : S (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 5) = 9 / 2 := by
  norm_num [S, center, mean, Fin.sum_univ_two]

example : B (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
    (fun i : Fin 2 => if i = 0 then (0 : ℝ) else 1) = -1 / 2 := by
  norm_num [B, center, mean, Fin.sum_univ_two]

example : B (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
    (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 5) = -3 / 2 := by
  norm_num [B, center, mean, Fin.sum_univ_two]

example : B (fun i : Fin 2 => if i = 0 then (0 : ℝ) else 1)
    (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 5) = 3 / 2 := by
  norm_num [B, center, mean, Fin.sum_univ_two]

example : CorrDomain (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
    (fun i : Fin 2 => if i = 0 then (0 : ℝ) else 1) := by
  unfold CorrDomain
  norm_num [S, center, mean, Fin.sum_univ_two]

example :
    corr (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
      (fun i : Fin 2 => if i = 0 then (0 : ℝ) else 1)
      (by
        unfold CorrDomain
        norm_num [S, center, mean, Fin.sum_univ_two]) = -1 := by
  unfold corr
  have hu : S (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0) = 1 / 2 := by
    norm_num [S, center, mean, Fin.sum_univ_two]
  have hv : S (fun i : Fin 2 => if i = 0 then (0 : ℝ) else 1) = 1 / 2 := by
    norm_num [S, center, mean, Fin.sum_univ_two]
  have hB : B (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
      (fun i : Fin 2 => if i = 0 then (0 : ℝ) else 1) = -1 / 2 := by
    norm_num [B, center, mean, Fin.sum_univ_two]
  rw [hu, hv, hB]
  have hs : Real.sqrt ((1 / 2 : ℝ) * (1 / 2)) = 1 / 2 := by
    rw [show (1 / 2 : ℝ) * (1 / 2) = (1 / 2) ^ 2 by norm_num,
      Real.sqrt_sq (by norm_num)]
  rw [hs]
  norm_num

example : mean (const (ι := Fin 2) 3) = 3 := by
  norm_num [mean, const, Fin.sum_univ_two]

example : center (const (ι := Fin 2) 3) = (0 : Fin 2 → ℝ) := by
  funext i
  norm_num [center, mean, const, Fin.sum_univ_two]

example : S (const (ι := Fin 2) 3) = 0 := by
  norm_num [S, center, mean, const, Fin.sum_univ_two]

example : ¬ CorrDomain (const (ι := Fin 2) 3)
    (fun i : Fin 2 => if i = 0 then (0 : ℝ) else 1) := by
  unfold CorrDomain
  norm_num [S, center, mean, const, Fin.sum_univ_two]

example : ¬ CorrDomain (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
    (const (ι := Fin 2) 3) := by
  unfold CorrDomain
  norm_num [S, center, mean, const, Fin.sum_univ_two]

example : S (fun i : Fin 3 => if i = 0 then (1 : ℝ) else 0) = 2 / 3 := by
  norm_num [S, center, mean, Fin.sum_univ_three]

example :
    S (fun i : Fin 3 => if i = 0 then (0 : ℝ) else if i = 1 then 1 else -1) = 2 := by
  norm_num [S, center, mean, Fin.sum_univ_three]

example : B (fun i : Fin 3 => if i = 0 then (1 : ℝ) else 0)
    (fun i : Fin 3 => if i = 0 then (0 : ℝ) else if i = 1 then 1 else -1) = 0 := by
  norm_num [B, center, mean, Fin.sum_univ_three]

example : CorrDomain (fun i : Fin 3 => if i = 0 then (1 : ℝ) else 0)
    (fun i : Fin 3 => if i = 0 then (0 : ℝ) else if i = 1 then 1 else -1) := by
  unfold CorrDomain
  norm_num [S, center, mean, Fin.sum_univ_three]

example :
    corr (fun i : Fin 3 => if i = 0 then (1 : ℝ) else 0)
      (fun i : Fin 3 => if i = 0 then (0 : ℝ) else if i = 1 then 1 else -1)
      (by
        unfold CorrDomain
        norm_num [S, center, mean, Fin.sum_univ_three]) = 0 := by
  unfold corr
  have hB : B (fun i : Fin 3 => if i = 0 then (1 : ℝ) else 0)
      (fun i : Fin 3 => if i = 0 then (0 : ℝ) else if i = 1 then 1 else -1) = 0 := by
    norm_num [B, center, mean, Fin.sum_univ_three]
  rw [hB]
  simp

end LeanMarx.Production.Kliman
