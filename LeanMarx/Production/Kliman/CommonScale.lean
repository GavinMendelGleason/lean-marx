import Mathlib
import LeanMarx.Production.Kliman.Moments

/-!
# Common scale creates correlation

Over a finite nonempty sample space `ι`, this module introduces the
finite-sample covariance vocabulary `E`, `Cov`, `Var`, and `cvSq` on real
series `z : ι → ℝ`, built on the moments from
`LeanMarx.Production.Kliman.Moments`. Covariance is
`Cov x y = B x y / |ι|`, variance is `Var z = Cov z z`, and `cvSq z` is the
squared coefficient of variation `Var z / (E z)^2`.

For a uniform finite product sample space `α × β × γ`, the coordinate
projections `qfun Q`, `xfun X`, and `yfun Y` lift factor series onto the
product, and the product-sum factorisation `E_prod_mul` yields the marginal
identities for `E` and `Var` and the four moment factorisations. From these,
`cov_product_mul` proves the common-scale identity
`Cov (QX) (QY) = Var Q * E X * E Y` without an independence hypothesis; the
general theorem `cov_mul_of_moment_factorisation` states the same identity
under explicit moment factorisations.

Under positive means, the normalised variances of `QX` and `QY` are
`cvSq Q + cvSq X + cvSq Q * cvSq X` and
`cvSq Q + cvSq Y + cvSq Q * cvSq Y`, whose positivity characterises the
explicit correlation domain. On that domain, `corr` obeys the
coefficient-of-variation formula and bound, with a concrete evaluation at
`a = 1`, `b = c = 1/100`. Constant `Q` makes covariance vanish, gives zero
correlation on the domain, and makes the domain equivalent to `qq ≠ 0`
under positive marginal variances. Correlation remains defined only on
`CorrDomain`.

## Public definitions

- `E`
- `Cov`
- `Var`
- `cvSq`
- `qfun`
- `xfun`
- `yfun`

## Public theorems

- `E_const`
- `Cov_add_left`
- `Cov_add_right`
- `Cov_smul_left`
- `Cov_smul_right`
- `Cov_symm`
- `Cov_eq_E_mul_sub_mul_E`
- `Var_eq_S_div_card`
- `Var_eq_E_mul_sub_mul_E`
- `Var_nonneg`
- `Var_const`
- `Var_smul`
- `CorrDomain_iff_var`
- `corr_eq_cov_div_sqrt_var`
- `cv_bound`
- `cv_example`
- `cov_mul_of_moment_factorisation`
- `E_prod_mul`
- `E_qfun`
- `E_xfun`
- `E_yfun`
- `Var_qfun`
- `Var_xfun`
- `Var_yfun`
- `prod_moment_factorisations`
- `cov_product_mul`
- `cvSq_prod_mul_eq`
- `cvSq_prod_pos_iff`
- `corr_prod_mul_eq_cv`
- `corr_prod_mul_le_cv`
- `cov_product_const_left`
- `corrDomain_prod_const_iff`
- `not_corrDomain_prod_const_zero`
- `corr_product_const_eq_zero`
- `cov_additive_decomposition`
-/

namespace LeanMarx.Production.Kliman

noncomputable def E {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) : ℝ :=
  mean z

noncomputable def Cov {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) : ℝ :=
  B x y / (Fintype.card ι : ℝ)

noncomputable def Var {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) : ℝ :=
  Cov z z

noncomputable def cvSq {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) : ℝ :=
  Var z / (E z) ^ 2

def qfun {α β γ : Type*} (Q : α → ℝ) : α × β × γ → ℝ :=
  fun p => Q p.1

def xfun {α β γ : Type*} (X : β → ℝ) : α × β × γ → ℝ :=
  fun p => X p.2.1

def yfun {α β γ : Type*} (Y : γ → ℝ) : α × β × γ → ℝ :=
  fun p => Y p.2.2

theorem E_const {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) :
    E (const (ι := ι) a) = a := by
  unfold E
  exact mean_const a

theorem Cov_add_left {ι : Type*} [Fintype ι] [Nonempty ι] (x y z : ι → ℝ) :
    Cov (x + y) z = Cov x z + Cov y z := by
  unfold Cov
  rw [B_add_left, add_div]

theorem Cov_add_right {ι : Type*} [Fintype ι] [Nonempty ι] (x y z : ι → ℝ) :
    Cov x (y + z) = Cov x y + Cov x z := by
  unfold Cov
  rw [B_add_right, add_div]

theorem Cov_smul_left {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) (x y : ι → ℝ) :
    Cov (a • x) y = a * Cov x y := by
  unfold Cov
  rw [B_smul_left, mul_div_assoc]

theorem Cov_smul_right {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) (x y : ι → ℝ) :
    Cov x (a • y) = a * Cov x y := by
  unfold Cov
  rw [B_smul_right, mul_div_assoc]

theorem Cov_symm {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) :
    Cov x y = Cov y x := by
  unfold Cov
  rw [B_symm]

theorem Cov_eq_E_mul_sub_mul_E {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) :
    Cov x y = E (x * y) - E x * E y := by
  have hc : (Fintype.card ι : ℝ) ≠ 0 := by
    exact_mod_cast (Fintype.card_pos (α := ι)).ne'
  have hterm : ∀ i : ι, (x i - mean x) * (y i - mean y) =
      x i * y i - mean x * y i - x i * mean y + mean x * mean y := by
    intro i
    ring
  have hB : B x y = (∑ i : ι, x i * y i) -
      (∑ i : ι, x i) * (∑ i : ι, y i) / (Fintype.card ι : ℝ) := by
    unfold B center
    simp_rw [hterm]
    rw [Finset.sum_add_distrib, Finset.sum_sub_distrib, Finset.sum_sub_distrib]
    rw [← Finset.mul_sum, ← Finset.sum_mul, Finset.sum_const,
      Finset.card_univ, nsmul_eq_mul]
    simp only [mean]
    field_simp [hc]
    ring
  unfold Cov E mean
  rw [hB]
  field_simp [hc]
  simp only [Pi.mul_apply]
  ring

theorem Var_eq_S_div_card {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) :
    Var z = S z / (Fintype.card ι : ℝ) := by
  unfold Var Cov
  rw [S_eq_B_self]

theorem Var_eq_E_mul_sub_mul_E {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) :
    Var z = E (z * z) - E z * E z := by
  unfold Var
  exact Cov_eq_E_mul_sub_mul_E z z

theorem Var_nonneg {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) :
    0 ≤ Var z := by
  have hc : (0 : ℝ) < (Fintype.card ι : ℝ) := by
    exact_mod_cast Fintype.card_pos
  rw [Var_eq_S_div_card]
  exact div_nonneg (S_nonneg z) hc.le

theorem Var_const {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) :
    Var (const (ι := ι) a) = 0 := by
  rw [Var_eq_S_div_card, S_const, zero_div]

theorem Var_smul {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) (z : ι → ℝ) :
    Var (a • z) = a ^ 2 * Var z := by
  unfold Var
  rw [Cov_smul_left, Cov_smul_right]
  ring

theorem CorrDomain_iff_var {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) :
    CorrDomain x y ↔ 0 < Var x ∧ 0 < Var y := by
  have hpos : (0 : ℝ) < (Fintype.card ι : ℝ) := by
    exact_mod_cast Fintype.card_pos
  have hiff : ∀ z : ι → ℝ, 0 < Var z ↔ 0 < S z := by
    intro z
    constructor
    · intro h
      by_contra hS
      have hS0 : S z = 0 := le_antisymm (le_of_not_gt hS) (S_nonneg z)
      rw [Var_eq_S_div_card, hS0, zero_div] at h
      exact lt_irrefl 0 h
    · intro h
      rw [Var_eq_S_div_card]
      exact div_pos h hpos
  rw [CorrDomain_iff, hiff x, hiff y]

theorem corr_eq_cov_div_sqrt_var {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ)
    (h : CorrDomain x y) :
    corr x y h = Cov x y / Real.sqrt (Var x * Var y) := by
  unfold corr Cov
  rw [Var_eq_S_div_card x, Var_eq_S_div_card y]
  have hcpos : (0 : ℝ) < (Fintype.card ι : ℝ) := by
    exact_mod_cast Fintype.card_pos
  have hc : (Fintype.card ι : ℝ) ≠ 0 := hcpos.ne'
  have hpos : 0 < S x * S y := h
  have hs : Real.sqrt (S x * S y) ≠ 0 := (Real.sqrt_pos.mpr hpos).ne'
  have hsqrt : Real.sqrt ((S x / (Fintype.card ι : ℝ)) * (S y / (Fintype.card ι : ℝ))) =
      Real.sqrt (S x * S y) / (Fintype.card ι : ℝ) := by
    have heq : (S x / (Fintype.card ι : ℝ)) * (S y / (Fintype.card ι : ℝ)) =
        (S x * S y) / (Fintype.card ι : ℝ) ^ 2 := by
      field_simp [hc]
    rw [heq, Real.sqrt_div' _ (sq_nonneg _), Real.sqrt_sq hcpos.le]
  rw [hsqrt]
  field_simp [hc, hs]

private lemma Var_eq_cvSq_mul_sq {ι : Type*} [Fintype ι] [Nonempty ι]
    (z : ι → ℝ) (hz : E z ≠ 0) :
    Var z = cvSq z * (E z) ^ 2 := by
  unfold cvSq
  have h2 : (E z) ^ 2 ≠ 0 := pow_ne_zero 2 hz
  field_simp [h2]

private lemma Var_pos_iff_cvSq_pos {ι : Type*} [Fintype ι] [Nonempty ι]
    (z : ι → ℝ) (hz : 0 < E z) :
    0 < Var z ↔ 0 < cvSq z := by
  have h2 : 0 < (E z) ^ 2 := pow_pos hz 2
  have hmul : Var z = cvSq z * (E z) ^ 2 := Var_eq_cvSq_mul_sq z hz.ne'
  rw [hmul]
  constructor
  · intro h
    by_contra hc
    have hc' : cvSq z ≤ 0 := le_of_not_gt hc
    have hle : cvSq z * (E z) ^ 2 ≤ 0 := mul_nonpos_of_nonpos_of_nonneg hc' h2.le
    linarith
  · intro h
    exact mul_pos h h2

private lemma cvSq_mul_eq_of_factor {ι : Type*} [Fintype ι] [Nonempty ι]
    (u v : ι → ℝ)
    (hu : 0 < E u) (hv : 0 < E v)
    (hE : E (fun i => u i * v i) = E u * E v)
    (hE2 : E (fun i => (u i) ^ 2 * (v i) ^ 2) =
      E (fun i => (u i) ^ 2) * E (fun i => (v i) ^ 2)) :
    cvSq (fun i => u i * v i) = cvSq u + cvSq v + cvSq u * cvSq v := by
  have hu0 : E u ≠ 0 := hu.ne'
  have hv0 : E v ≠ 0 := hv.ne'
  have hu2 : E (fun i => (u i) ^ 2) = E (u * u) := by
    congr 1
    funext i
    simp only [Pi.mul_apply]
    ring
  have hv2 : E (fun i => (v i) ^ 2) = E (v * v) := by
    congr 1
    funext i
    simp only [Pi.mul_apply]
    ring
  have hVaru : Var u = E (fun i => (u i) ^ 2) - (E u) ^ 2 := by
    rw [Var_eq_E_mul_sub_mul_E, ← hu2]
    ring
  have hVarv : Var v = E (fun i => (v i) ^ 2) - (E v) ^ 2 := by
    rw [Var_eq_E_mul_sub_mul_E, ← hv2]
    ring
  have hVaruv : Var (fun i => u i * v i) =
      E (fun i => (u i) ^ 2 * (v i) ^ 2) - (E u * E v) ^ 2 := by
    rw [Var_eq_E_mul_sub_mul_E]
    have hsq : E ((fun i => u i * v i) * (fun i => u i * v i)) =
        E (fun i => (u i) ^ 2 * (v i) ^ 2) := by
      congr 1
      funext i
      simp only [Pi.mul_apply]
      ring
    rw [hsq, hE]
    ring
  unfold cvSq
  rw [hVaruv, hVaru, hVarv, hE2, hE]
  have hu2ne : (E u) ^ 2 ≠ 0 := pow_ne_zero 2 hu0
  have hv2ne : (E v) ^ 2 ≠ 0 := pow_ne_zero 2 hv0
  have huv2ne : (E u * E v) ^ 2 ≠ 0 := pow_ne_zero 2 (mul_ne_zero hu0 hv0)
  field_simp [hu2ne, hv2ne, huv2ne]
  ring

theorem cv_bound (a b c : ℝ) (ha : 0 ≤ a) (hb : 0 ≤ b) (hc : 0 ≤ c)
    (hab : 0 < a + b + a * b) (hac : 0 < a + c + a * c) :
    a / Real.sqrt ((a + b + a * b) * (a + c + a * c)) ≤
      1 / Real.sqrt ((1 + b) * (1 + c)) := by
  have hD1 : 0 < (a + b + a * b) * (a + c + a * c) := mul_pos hab hac
  have hD2 : 0 < (1 + b) * (1 + c) := mul_pos (by linarith) (by linarith)
  have hLnonneg : 0 ≤ a / Real.sqrt ((a + b + a * b) * (a + c + a * c)) :=
    div_nonneg ha (le_of_lt (Real.sqrt_pos.mpr hD1))
  have hRnonneg : 0 ≤ 1 / Real.sqrt ((1 + b) * (1 + c)) :=
    div_nonneg zero_le_one (le_of_lt (Real.sqrt_pos.mpr hD2))
  have hsq : (a / Real.sqrt ((a + b + a * b) * (a + c + a * c))) ^ 2 ≤
      (1 / Real.sqrt ((1 + b) * (1 + c))) ^ 2 := by
    rw [div_pow, div_pow, Real.sq_sqrt (le_of_lt hD1), Real.sq_sqrt (le_of_lt hD2)]
    rw [div_le_div_iff₀ hD1 hD2]
    nlinarith [mul_nonneg ha hb, mul_nonneg ha hc, mul_nonneg hb hc,
      mul_nonneg (mul_nonneg ha hb) hc]
  calc
    a / Real.sqrt ((a + b + a * b) * (a + c + a * c)) =
        Real.sqrt ((a / Real.sqrt ((a + b + a * b) * (a + c + a * c))) ^ 2) :=
      (Real.sqrt_sq hLnonneg).symm
    _ ≤ Real.sqrt ((1 / Real.sqrt ((1 + b) * (1 + c))) ^ 2) := Real.sqrt_le_sqrt hsq
    _ = 1 / Real.sqrt ((1 + b) * (1 + c)) := Real.sqrt_sq hRnonneg

theorem cv_example :
    (1 : ℝ) /
        Real.sqrt ((1 + (1 : ℝ) / 100 + (1 : ℝ) * ((1 : ℝ) / 100)) *
                   (1 + (1 : ℝ) / 100 + (1 : ℝ) * ((1 : ℝ) / 100))) =
      (1 : ℝ) / (1 + (2 : ℝ) / 100) ∧
    (1 : ℝ) / (1 + (2 : ℝ) / 100) ≤
      (1 : ℝ) / Real.sqrt ((1 + (1 : ℝ) / 100) * (1 + (1 : ℝ) / 100)) := by
  constructor
  · have hf : (1 : ℝ) + (1 : ℝ) / 100 + (1 : ℝ) * ((1 : ℝ) / 100) = 51 / 50 := by
      norm_num
    rw [hf]
    have hsq : (51 / 50 : ℝ) * (51 / 50) = (51 / 50) ^ 2 := by ring
    rw [hsq, Real.sqrt_sq (by norm_num : (0 : ℝ) ≤ 51 / 50)]
    norm_num
  · have h1 : (1 : ℝ) + (1 : ℝ) / 100 = 101 / 100 := by norm_num
    have h2 : (1 : ℝ) + (2 : ℝ) / 100 = 51 / 50 := by norm_num
    rw [h1, h2]
    have hsq : (101 / 100 : ℝ) * (101 / 100) = (101 / 100) ^ 2 := by ring
    rw [hsq, Real.sqrt_sq (by norm_num : (0 : ℝ) ≤ 101 / 100)]
    norm_num

theorem cov_mul_of_moment_factorisation {ι : Type*} [Fintype ι] [Nonempty ι]
    (Q X Y : ι → ℝ)
    (hQXY : E (fun i : ι => (Q i) ^ 2 * X i * Y i) =
      E (fun i : ι => (Q i) ^ 2) * E X * E Y)
    (hQX : E (fun i : ι => Q i * X i) = E Q * E X)
    (hQY : E (fun i : ι => Q i * Y i) = E Q * E Y)
    (hQ2 : E (fun i : ι => (Q i) ^ 2) = (E Q) ^ 2 + Var Q) :
    Cov (fun i : ι => Q i * X i) (fun i : ι => Q i * Y i) =
      Var Q * E X * E Y := by
  rw [Cov_eq_E_mul_sub_mul_E]
  have hprod : (fun i : ι => Q i * X i) * (fun i : ι => Q i * Y i) =
      (fun i : ι => (Q i) ^ 2 * X i * Y i) := by
    funext i
    simp only [Pi.mul_apply]
    ring
  rw [hprod, hQXY, hQX, hQY, hQ2]
  ring

theorem E_prod_mul {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (f : α → ℝ) (g : β → ℝ) (h : γ → ℝ) :
    E (fun p : α × β × γ => f p.1 * g p.2.1 * h p.2.2) =
      E f * E g * E h := by
  unfold E mean
  have hcard : (Fintype.card (α × β × γ) : ℝ) =
      (Fintype.card α : ℝ) * (Fintype.card β : ℝ) * (Fintype.card γ : ℝ) := by
    simp [Fintype.card_prod, Nat.cast_mul, mul_assoc]
  have hsum : (∑ p : α × β × γ, f p.1 * g p.2.1 * h p.2.2) =
      (∑ a : α, f a) * (∑ b : β, g b) * (∑ c : γ, h c) := by
    calc
      (∑ p : α × β × γ, f p.1 * g p.2.1 * h p.2.2)
          = ∑ a : α, ∑ q : β × γ, f a * g q.1 * h q.2 := by
            rw [Fintype.sum_prod_type]
      _ = ∑ a : α, ∑ b : β, ∑ c : γ, f a * g b * h c := by
            simp_rw [Fintype.sum_prod_type]
      _ = ∑ a : α, (f a * (∑ b : β, g b)) * (∑ c : γ, h c) := by
            apply Finset.sum_congr rfl
            intro a _
            calc
              ∑ b : β, ∑ c : γ, f a * g b * h c
                  = ∑ b : β, (f a * g b) * (∑ c : γ, h c) := by
                    apply Finset.sum_congr rfl
                    intro b _
                    rw [Finset.mul_sum]
              _ = (∑ b : β, f a * g b) * (∑ c : γ, h c) := by
                    rw [Finset.sum_mul]
              _ = (f a * (∑ b : β, g b)) * (∑ c : γ, h c) := by
                    rw [← Finset.mul_sum]
      _ = (∑ a : α, f a) * (∑ b : β, g b) * (∑ c : γ, h c) := by
            calc
              ∑ a : α, (f a * (∑ b : β, g b)) * (∑ c : γ, h c)
                  = (∑ a : α, f a * (∑ b : β, g b)) * (∑ c : γ, h c) := by
                    rw [Finset.sum_mul]
              _ = ((∑ a : α, f a) * (∑ b : β, g b)) * (∑ c : γ, h c) := by
                    rw [← Finset.sum_mul]
  rw [hsum, hcard]
  have hcα : (Fintype.card α : ℝ) ≠ 0 := by
    exact_mod_cast (Fintype.card_pos (α := α)).ne'
  have hcβ : (Fintype.card β : ℝ) ≠ 0 := by
    exact_mod_cast (Fintype.card_pos (α := β)).ne'
  have hcγ : (Fintype.card γ : ℝ) ≠ 0 := by
    exact_mod_cast (Fintype.card_pos (α := γ)).ne'
  field_simp [hcα, hcβ, hcγ]

theorem E_qfun {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Q : α → ℝ) :
    E (qfun (α := α) (β := β) (γ := γ) Q) = E Q := by
  change E (fun p : α × β × γ => Q p.1) = E Q
  have h := E_prod_mul (α := α) (β := β) (γ := γ) Q
    (const (ι := β) (1 : ℝ)) (const (ι := γ) (1 : ℝ))
  simpa only [const, E_const, mul_one, one_mul] using h

theorem E_xfun {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (X : β → ℝ) :
    E (xfun (α := α) (β := β) (γ := γ) X) = E X := by
  change E (fun p : α × β × γ => X p.2.1) = E X
  have h := E_prod_mul (α := α) (β := β) (γ := γ)
    (const (ι := α) (1 : ℝ)) X (const (ι := γ) (1 : ℝ))
  simpa only [const, E_const, mul_one, one_mul] using h

theorem E_yfun {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Y : γ → ℝ) :
    E (yfun (α := α) (β := β) (γ := γ) Y) = E Y := by
  change E (fun p : α × β × γ => Y p.2.2) = E Y
  have h := E_prod_mul (α := α) (β := β) (γ := γ)
    (const (ι := α) (1 : ℝ)) (const (ι := β) (1 : ℝ)) Y
  simpa only [const, E_const, mul_one, one_mul] using h

private lemma E_qfun_sq {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Q : α → ℝ) :
    E (fun p : α × β × γ => (qfun (α := α) (β := β) (γ := γ) Q p) ^ 2) =
      E (fun a : α => (Q a) ^ 2) := by
  change E (fun p : α × β × γ => (Q p.1) ^ 2) = E (fun a : α => (Q a) ^ 2)
  have h := E_prod_mul (α := α) (β := β) (γ := γ) (fun a : α => (Q a) ^ 2)
    (const (ι := β) (1 : ℝ)) (const (ι := γ) (1 : ℝ))
  simpa only [const, E_const, mul_one, one_mul] using h

private lemma E_xfun_sq {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (X : β → ℝ) :
    E (fun p : α × β × γ => (xfun (α := α) (β := β) (γ := γ) X p) ^ 2) =
      E (fun b : β => (X b) ^ 2) := by
  change E (fun p : α × β × γ => (X p.2.1) ^ 2) = E (fun b : β => (X b) ^ 2)
  have h2 := E_prod_mul (α := α) (β := β) (γ := γ)
    (const (ι := α) (1 : ℝ)) (fun b : β => (X b) ^ 2) (const (ι := γ) (1 : ℝ))
  simpa only [const, E_const, mul_one, one_mul] using h2

private lemma E_yfun_sq {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Y : γ → ℝ) :
    E (fun p : α × β × γ => (yfun (α := α) (β := β) (γ := γ) Y p) ^ 2) =
      E (fun c : γ => (Y c) ^ 2) := by
  change E (fun p : α × β × γ => (Y p.2.2) ^ 2) = E (fun c : γ => (Y c) ^ 2)
  have h2 := E_prod_mul (α := α) (β := β) (γ := γ)
    (const (ι := α) (1 : ℝ)) (const (ι := β) (1 : ℝ)) (fun c : γ => (Y c) ^ 2)
  simpa only [const, E_const, mul_one, one_mul] using h2

private lemma E_sq_mul_sq_x {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Q : α → ℝ) (X : β → ℝ) :
    E (fun p : α × β × γ =>
        (qfun (α := α) (β := β) (γ := γ) Q p) ^ 2 *
          (xfun (α := α) (β := β) (γ := γ) X p) ^ 2) =
      E (fun a : α => (Q a) ^ 2) * E (fun b : β => (X b) ^ 2) := by
  have h := E_prod_mul (α := α) (β := β) (γ := γ)
    (fun a : α => (Q a) ^ 2) (fun b : β => (X b) ^ 2) (const (ι := γ) (1 : ℝ))
  simpa [qfun, xfun, const, E_const] using h

private lemma E_sq_mul_sq_y {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Q : α → ℝ) (Y : γ → ℝ) :
    E (fun p : α × β × γ =>
        (qfun (α := α) (β := β) (γ := γ) Q p) ^ 2 *
          (yfun (α := α) (β := β) (γ := γ) Y p) ^ 2) =
      E (fun a : α => (Q a) ^ 2) * E (fun c : γ => (Y c) ^ 2) := by
  have h := E_prod_mul (α := α) (β := β) (γ := γ)
    (fun a : α => (Q a) ^ 2) (const (ι := β) (1 : ℝ)) (fun c : γ => (Y c) ^ 2)
  simpa [qfun, yfun, const, E_const] using h

theorem Var_qfun {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Q : α → ℝ) :
    Var (qfun (α := α) (β := β) (γ := γ) Q) = Var Q := by
  rw [Var_eq_E_mul_sub_mul_E, Var_eq_E_mul_sub_mul_E]
  have hsq : E (qfun (α := α) (β := β) (γ := γ) Q *
      qfun (α := α) (β := β) (γ := γ) Q) = E (Q * Q) := by
    change E (fun p : α × β × γ => qfun (α := α) (β := β) (γ := γ) Q p *
      qfun (α := α) (β := β) (γ := γ) Q p) = E (Q * Q)
    have h := E_qfun (α := α) (β := β) (γ := γ) (Q * Q)
    have hfun : (fun p : α × β × γ => qfun (α := α) (β := β) (γ := γ) Q p *
        qfun (α := α) (β := β) (γ := γ) Q p) =
        qfun (α := α) (β := β) (γ := γ) (Q * Q) := by
      funext p
      simp [qfun]
    rw [hfun]
    exact h
  rw [hsq, E_qfun]

theorem Var_xfun {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (X : β → ℝ) :
    Var (xfun (α := α) (β := β) (γ := γ) X) = Var X := by
  rw [Var_eq_E_mul_sub_mul_E, Var_eq_E_mul_sub_mul_E]
  have hsq : E (xfun (α := α) (β := β) (γ := γ) X *
      xfun (α := α) (β := β) (γ := γ) X) = E (X * X) := by
    change E (fun p : α × β × γ => xfun (α := α) (β := β) (γ := γ) X p *
      xfun (α := α) (β := β) (γ := γ) X p) = E (X * X)
    have h := E_xfun (α := α) (β := β) (γ := γ) (X * X)
    have hfun : (fun p : α × β × γ => xfun (α := α) (β := β) (γ := γ) X p *
        xfun (α := α) (β := β) (γ := γ) X p) =
        xfun (α := α) (β := β) (γ := γ) (X * X) := by
      funext p
      simp [xfun]
    rw [hfun]
    exact h
  rw [hsq, E_xfun]

theorem Var_yfun {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Y : γ → ℝ) :
    Var (yfun (α := α) (β := β) (γ := γ) Y) = Var Y := by
  rw [Var_eq_E_mul_sub_mul_E, Var_eq_E_mul_sub_mul_E]
  have hsq : E (yfun (α := α) (β := β) (γ := γ) Y *
      yfun (α := α) (β := β) (γ := γ) Y) = E (Y * Y) := by
    change E (fun p : α × β × γ => yfun (α := α) (β := β) (γ := γ) Y p *
      yfun (α := α) (β := β) (γ := γ) Y p) = E (Y * Y)
    have h := E_yfun (α := α) (β := β) (γ := γ) (Y * Y)
    have hfun : (fun p : α × β × γ => yfun (α := α) (β := β) (γ := γ) Y p *
        yfun (α := α) (β := β) (γ := γ) Y p) =
        yfun (α := α) (β := β) (γ := γ) (Y * Y) := by
      funext p
      simp [yfun]
    rw [hfun]
    exact h
  rw [hsq, E_yfun]

theorem prod_moment_factorisations {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Q : α → ℝ) (X : β → ℝ) (Y : γ → ℝ) :
    E (fun p : α × β × γ =>
        (qfun (α := α) (β := β) (γ := γ) Q p) ^ 2 *
          xfun (α := α) (β := β) (γ := γ) X p *
          yfun (α := α) (β := β) (γ := γ) Y p) =
      E (fun a : α => (Q a) ^ 2) * E X * E Y ∧
    E (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          xfun (α := α) (β := β) (γ := γ) X p) =
      E Q * E X ∧
    E (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          yfun (α := α) (β := β) (γ := γ) Y p) =
      E Q * E Y ∧
    E (fun p : α × β × γ =>
        (qfun (α := α) (β := β) (γ := γ) Q p) ^ 2) =
      (E Q) ^ 2 + Var Q := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · have h := E_prod_mul (α := α) (β := β) (γ := γ) (fun a : α => (Q a) ^ 2) X Y
    simpa [qfun, xfun, yfun] using h
  · have h := E_prod_mul (α := α) (β := β) (γ := γ) Q X
      (const (ι := γ) (1 : ℝ))
    simpa [qfun, xfun, const, E_const] using h
  · have h := E_prod_mul (α := α) (β := β) (γ := γ) Q
      (const (ι := β) (1 : ℝ)) Y
    simpa [qfun, yfun, const, E_const] using h
  · have h := E_prod_mul (α := α) (β := β) (γ := γ) (fun a : α => (Q a) ^ 2)
      (const (ι := β) (1 : ℝ)) (const (ι := γ) (1 : ℝ))
    have h2 : E (fun a : α => (Q a) ^ 2) = (E Q) ^ 2 + Var Q := by
      have he : E (fun a : α => (Q a) ^ 2) = E (Q * Q) := by
        congr 1
        funext a
        simp only [Pi.mul_apply]
        ring
      rw [he, Var_eq_E_mul_sub_mul_E Q]
      ring
    simpa [qfun, const, E_const, h2] using h

theorem cov_product_mul {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Q : α → ℝ) (X : β → ℝ) (Y : γ → ℝ) :
    Cov (fun p : α × β × γ =>
          qfun (α := α) (β := β) (γ := γ) Q p *
            xfun (α := α) (β := β) (γ := γ) X p)
        (fun p : α × β × γ =>
          qfun (α := α) (β := β) (γ := γ) Q p *
            yfun (α := α) (β := β) (γ := γ) Y p) =
      Var Q * E X * E Y := by
  have hQXY : E (fun p : α × β × γ =>
      (qfun (α := α) (β := β) (γ := γ) Q p) ^ 2 *
        xfun (α := α) (β := β) (γ := γ) X p *
        yfun (α := α) (β := β) (γ := γ) Y p) =
      E (fun p : α × β × γ =>
        (qfun (α := α) (β := β) (γ := γ) Q p) ^ 2) *
        E (xfun (α := α) (β := β) (γ := γ) X) *
        E (yfun (α := α) (β := β) (γ := γ) Y) := by
    have h1 := (prod_moment_factorisations Q X Y).1
    rw [E_qfun_sq Q, E_xfun X, E_yfun Y]
    exact h1
  have hQX : E (fun p : α × β × γ =>
      qfun (α := α) (β := β) (γ := γ) Q p *
        xfun (α := α) (β := β) (γ := γ) X p) =
      E (qfun (α := α) (β := β) (γ := γ) Q) *
        E (xfun (α := α) (β := β) (γ := γ) X) := by
    have h2 := (prod_moment_factorisations Q X Y).2.1
    rw [E_qfun Q, E_xfun X]
    exact h2
  have hQY : E (fun p : α × β × γ =>
      qfun (α := α) (β := β) (γ := γ) Q p *
        yfun (α := α) (β := β) (γ := γ) Y p) =
      E (qfun (α := α) (β := β) (γ := γ) Q) *
        E (yfun (α := α) (β := β) (γ := γ) Y) := by
    have h3 := (prod_moment_factorisations Q X Y).2.2.1
    rw [E_qfun Q, E_yfun Y]
    exact h3
  have hQ2 : E (fun p : α × β × γ =>
        (qfun (α := α) (β := β) (γ := γ) Q p) ^ 2) =
      (E (qfun (α := α) (β := β) (γ := γ) Q)) ^ 2 +
        Var (qfun (α := α) (β := β) (γ := γ) Q) := by
    have h4 := (prod_moment_factorisations Q X Y).2.2.2
    rw [E_qfun Q, Var_qfun Q]
    exact h4
  have h := cov_mul_of_moment_factorisation
    (qfun (α := α) (β := β) (γ := γ) Q)
    (xfun (α := α) (β := β) (γ := γ) X)
    (yfun (α := α) (β := β) (γ := γ) Y)
    hQXY hQX hQY hQ2
  simpa [Var_qfun Q, E_xfun X, E_yfun Y] using h

theorem cvSq_prod_mul_eq {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Q : α → ℝ) (X : β → ℝ) (Y : γ → ℝ)
    (hQ : 0 < E Q) (hX : 0 < E X) (hY : 0 < E Y) :
    cvSq (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          xfun (α := α) (β := β) (γ := γ) X p) =
      cvSq Q + cvSq X + cvSq Q * cvSq X ∧
    cvSq (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          yfun (α := α) (β := β) (γ := γ) Y p) =
      cvSq Q + cvSq Y + cvSq Q * cvSq Y := by
  constructor
  · have hE : E (fun i : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q i *
          xfun (α := α) (β := β) (γ := γ) X i) =
        E (qfun (α := α) (β := β) (γ := γ) Q) *
          E (xfun (α := α) (β := β) (γ := γ) X) := by
      rw [E_qfun (α := α) (β := β) (γ := γ) Q,
        E_xfun (α := α) (β := β) (γ := γ) X]
      exact (prod_moment_factorisations Q X Y).2.1
    have hE2 : E (fun i : α × β × γ =>
          (qfun (α := α) (β := β) (γ := γ) Q i) ^ 2 *
            (xfun (α := α) (β := β) (γ := γ) X i) ^ 2) =
        E (fun i : α × β × γ =>
          (qfun (α := α) (β := β) (γ := γ) Q i) ^ 2) *
          E (fun i : α × β × γ =>
            (xfun (α := α) (β := β) (γ := γ) X i) ^ 2) := by
      rw [E_sq_mul_sq_x Q X, E_qfun_sq Q, E_xfun_sq X]
    have hu : 0 < E (qfun (α := α) (β := β) (γ := γ) Q) := by
      rwa [E_qfun]
    have hv : 0 < E (xfun (α := α) (β := β) (γ := γ) X) := by
      rwa [E_xfun]
    have hres := cvSq_mul_eq_of_factor
      (qfun (α := α) (β := β) (γ := γ) Q)
      (xfun (α := α) (β := β) (γ := γ) X)
      hu hv hE hE2
    have hcq : cvSq (qfun (α := α) (β := β) (γ := γ) Q) = cvSq Q := by
      unfold cvSq
      rw [E_qfun, Var_qfun]
    have hcx : cvSq (xfun (α := α) (β := β) (γ := γ) X) = cvSq X := by
      unfold cvSq
      rw [E_xfun, Var_xfun]
    simpa [hcq, hcx] using hres
  · have hE : E (fun i : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q i *
          yfun (α := α) (β := β) (γ := γ) Y i) =
        E (qfun (α := α) (β := β) (γ := γ) Q) *
          E (yfun (α := α) (β := β) (γ := γ) Y) := by
      rw [E_qfun (α := α) (β := β) (γ := γ) Q,
        E_yfun (α := α) (β := β) (γ := γ) Y]
      exact (prod_moment_factorisations Q X Y).2.2.1
    have hE2 : E (fun i : α × β × γ =>
          (qfun (α := α) (β := β) (γ := γ) Q i) ^ 2 *
            (yfun (α := α) (β := β) (γ := γ) Y i) ^ 2) =
        E (fun i : α × β × γ =>
          (qfun (α := α) (β := β) (γ := γ) Q i) ^ 2) *
          E (fun i : α × β × γ =>
            (yfun (α := α) (β := β) (γ := γ) Y i) ^ 2) := by
      rw [E_sq_mul_sq_y Q Y, E_qfun_sq Q, E_yfun_sq Y]
    have hu : 0 < E (qfun (α := α) (β := β) (γ := γ) Q) := by
      rwa [E_qfun]
    have hv : 0 < E (yfun (α := α) (β := β) (γ := γ) Y) := by
      rwa [E_yfun]
    have hres := cvSq_mul_eq_of_factor
      (qfun (α := α) (β := β) (γ := γ) Q)
      (yfun (α := α) (β := β) (γ := γ) Y)
      hu hv hE hE2
    have hcq : cvSq (qfun (α := α) (β := β) (γ := γ) Q) = cvSq Q := by
      unfold cvSq
      rw [E_qfun, Var_qfun]
    have hcy : cvSq (yfun (α := α) (β := β) (γ := γ) Y) = cvSq Y := by
      unfold cvSq
      rw [E_yfun, Var_yfun]
    simpa [hcq, hcy] using hres

theorem cvSq_prod_pos_iff {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Q : α → ℝ) (X : β → ℝ) (Y : γ → ℝ)
    (hQ : 0 < E Q) (hX : 0 < E X) (hY : 0 < E Y) :
    CorrDomain (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          xfun (α := α) (β := β) (γ := γ) X p)
      (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          yfun (α := α) (β := β) (γ := γ) Y p) ↔
      0 < cvSq Q + cvSq X + cvSq Q * cvSq X ∧
      0 < cvSq Q + cvSq Y + cvSq Q * cvSq Y := by
  have hQXpos : 0 < E (fun p : α × β × γ =>
      qfun (α := α) (β := β) (γ := γ) Q p *
        xfun (α := α) (β := β) (γ := γ) X p) := by
    rw [(prod_moment_factorisations Q X Y).2.1]
    exact mul_pos hQ hX
  have hQYpos : 0 < E (fun p : α × β × γ =>
      qfun (α := α) (β := β) (γ := γ) Q p *
        yfun (α := α) (β := β) (γ := γ) Y p) := by
    rw [(prod_moment_factorisations Q X Y).2.2.1]
    exact mul_pos hQ hY
  rw [CorrDomain_iff_var,
    Var_pos_iff_cvSq_pos _ hQXpos, Var_pos_iff_cvSq_pos _ hQYpos,
    (cvSq_prod_mul_eq Q X Y hQ hX hY).1,
    (cvSq_prod_mul_eq Q X Y hQ hX hY).2]

theorem corr_prod_mul_eq_cv {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Q : α → ℝ) (X : β → ℝ) (Y : γ → ℝ)
    (hQ : 0 < E Q) (hX : 0 < E X) (hY : 0 < E Y)
    (hdom : CorrDomain (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          xfun (α := α) (β := β) (γ := γ) X p)
      (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          yfun (α := α) (β := β) (γ := γ) Y p)) :
    corr (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          xfun (α := α) (β := β) (γ := γ) X p)
      (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          yfun (α := α) (β := β) (γ := γ) Y p) hdom =
      cvSq Q /
        Real.sqrt ((cvSq Q + cvSq X + cvSq Q * cvSq X) *
          (cvSq Q + cvSq Y + cvSq Q * cvSq Y)) := by
  let QX : α × β × γ → ℝ := fun p =>
    qfun (α := α) (β := β) (γ := γ) Q p *
      xfun (α := α) (β := β) (γ := γ) X p
  let QY : α × β × γ → ℝ := fun p =>
    qfun (α := α) (β := β) (γ := γ) Q p *
      yfun (α := α) (β := β) (γ := γ) Y p
  change corr QX QY hdom =
    cvSq Q /
      Real.sqrt ((cvSq Q + cvSq X + cvSq Q * cvSq X) *
        (cvSq Q + cvSq Y + cvSq Q * cvSq Y))
  have hE1 : E QX = E Q * E X := (prod_moment_factorisations Q X Y).2.1
  have hE2 : E QY = E Q * E Y := (prod_moment_factorisations Q X Y).2.2.1
  have hE1ne : E QX ≠ 0 := by
    rw [hE1]
    exact mul_ne_zero hQ.ne' hX.ne'
  have hE2ne : E QY ≠ 0 := by
    rw [hE2]
    exact mul_ne_zero hQ.ne' hY.ne'
  have hpos1 : 0 < E QX := by
    rw [hE1]
    exact mul_pos hQ hX
  have hpos2 : 0 < E QY := by
    rw [hE2]
    exact mul_pos hQ hY
  have hA : cvSq QX = cvSq Q + cvSq X + cvSq Q * cvSq X :=
    (cvSq_prod_mul_eq Q X Y hQ hX hY).1
  have hB : cvSq QY = cvSq Q + cvSq Y + cvSq Q * cvSq Y :=
    (cvSq_prod_mul_eq Q X Y hQ hX hY).2
  have hVar1 : Var QX = cvSq QX * (E Q * E X) ^ 2 := by
    rw [Var_eq_cvSq_mul_sq QX hE1ne, hE1]
  have hVar2 : Var QY = cvSq QY * (E Q * E Y) ^ 2 := by
    rw [Var_eq_cvSq_mul_sq QY hE2ne, hE2]
  have hdomVars := (CorrDomain_iff_var QX QY).mp hdom
  have hApos : 0 < cvSq Q + cvSq X + cvSq Q * cvSq X := by
    rw [← hA]
    exact (Var_pos_iff_cvSq_pos QX hpos1).mp hdomVars.1
  have hBpos : 0 < cvSq Q + cvSq Y + cvSq Q * cvSq Y := by
    rw [← hB]
    exact (Var_pos_iff_cvSq_pos QY hpos2).mp hdomVars.2
  have hKpos : 0 < (E Q) ^ 2 * E X * E Y :=
    mul_pos (mul_pos (pow_pos hQ 2) hX) hY
  have hn : Var Q * E X * E Y = cvSq Q * ((E Q) ^ 2 * E X * E Y) := by
    rw [Var_eq_cvSq_mul_sq Q hQ.ne']
    ring
  have hd : Real.sqrt ((cvSq QX * (E Q * E X) ^ 2) * (cvSq QY * (E Q * E Y) ^ 2)) =
      Real.sqrt ((cvSq Q + cvSq X + cvSq Q * cvSq X) *
        (cvSq Q + cvSq Y + cvSq Q * cvSq Y)) * ((E Q) ^ 2 * E X * E Y) := by
    have hfac : (cvSq QX * (E Q * E X) ^ 2) * (cvSq QY * (E Q * E Y) ^ 2) =
        ((cvSq Q + cvSq X + cvSq Q * cvSq X) *
          (cvSq Q + cvSq Y + cvSq Q * cvSq Y)) * ((E Q) ^ 2 * E X * E Y) ^ 2 := by
      rw [hA, hB]
      ring
    rw [hfac]
    rw [Real.sqrt_mul (le_of_lt (mul_pos hApos hBpos))]
    rw [Real.sqrt_sq (le_of_lt hKpos)]
  have hcorr := corr_eq_cov_div_sqrt_var QX QY hdom
  have hcov : Cov QX QY = Var Q * E X * E Y := cov_product_mul Q X Y
  rw [hcorr, hcov, hVar1, hVar2, hn, hd]
  have hsqrtne : Real.sqrt ((cvSq Q + cvSq X + cvSq Q * cvSq X) *
      (cvSq Q + cvSq Y + cvSq Q * cvSq Y)) ≠ 0 :=
    (Real.sqrt_pos.mpr (mul_pos hApos hBpos)).ne'
  rw [mul_div_mul_right _ _ hKpos.ne']

theorem corr_prod_mul_le_cv {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (Q : α → ℝ) (X : β → ℝ) (Y : γ → ℝ)
    (hQ : 0 < E Q) (hX : 0 < E X) (hY : 0 < E Y)
    (hdom : CorrDomain (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          xfun (α := α) (β := β) (γ := γ) X p)
      (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          yfun (α := α) (β := β) (γ := γ) Y p)) :
    corr (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          xfun (α := α) (β := β) (γ := γ) X p)
      (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) Q p *
          yfun (α := α) (β := β) (γ := γ) Y p) hdom ≤
      1 / Real.sqrt ((1 + cvSq X) * (1 + cvSq Y)) := by
  rw [corr_prod_mul_eq_cv Q X Y hQ hX hY hdom]
  have hnonnegQ : 0 ≤ cvSq Q := by
    unfold cvSq
    exact div_nonneg (Var_nonneg Q) (sq_nonneg _)
  have hnonnegX : 0 ≤ cvSq X := by
    unfold cvSq
    exact div_nonneg (Var_nonneg X) (sq_nonneg _)
  have hnonnegY : 0 ≤ cvSq Y := by
    unfold cvSq
    exact div_nonneg (Var_nonneg Y) (sq_nonneg _)
  have hpos := (cvSq_prod_pos_iff Q X Y hQ hX hY).mp hdom
  exact cv_bound (cvSq Q) (cvSq X) (cvSq Y) hnonnegQ hnonnegX hnonnegY hpos.1 hpos.2

theorem cov_product_const_left {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (qq : ℝ) (X : β → ℝ) (Y : γ → ℝ) :
    Cov (fun p : α × β × γ =>
          qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
            xfun (α := α) (β := β) (γ := γ) X p)
        (fun p : α × β × γ =>
          qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
            yfun (α := α) (β := β) (γ := γ) Y p) = 0 := by
  rw [cov_product_mul (α := α) (β := β) (γ := γ) (const (ι := α) qq) X Y]
  rw [Var_const, zero_mul, zero_mul]

theorem corrDomain_prod_const_iff {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (qq : ℝ) (X : β → ℝ) (Y : γ → ℝ)
    (hX : 0 < Var X) (hY : 0 < Var Y) :
    CorrDomain (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
          xfun (α := α) (β := β) (γ := γ) X p)
      (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
          yfun (α := α) (β := β) (γ := γ) Y p) ↔
      qq ≠ 0 := by
  have hfunX : (fun p : α × β × γ =>
      qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
        xfun (α := α) (β := β) (γ := γ) X p) =
      qq • (xfun (α := α) (β := β) (γ := γ) X) := by
    funext p
    simp [qfun, xfun, const, Pi.smul_apply, smul_eq_mul]
  have hfunY : (fun p : α × β × γ =>
      qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
        yfun (α := α) (β := β) (γ := γ) Y p) =
      qq • (yfun (α := α) (β := β) (γ := γ) Y) := by
    funext p
    simp [qfun, yfun, const, Pi.smul_apply, smul_eq_mul]
  have hVarQX : Var (fun p : α × β × γ =>
      qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
        xfun (α := α) (β := β) (γ := γ) X p) = qq ^ 2 * Var X := by
    rw [hfunX, Var_smul, Var_xfun]
  have hVarQY : Var (fun p : α × β × γ =>
      qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
        yfun (α := α) (β := β) (γ := γ) Y p) = qq ^ 2 * Var Y := by
    rw [hfunY, Var_smul, Var_yfun]
  rw [CorrDomain_iff_var, hVarQX, hVarQY]
  constructor
  · rintro ⟨hx, _⟩ hq
    have hzero : qq ^ 2 = 0 := by rw [hq]; norm_num
    rw [hzero, zero_mul] at hx
    exact lt_irrefl 0 hx
  · intro hqq
    have hq2 : 0 < qq ^ 2 := sq_pos_of_ne_zero hqq
    exact ⟨mul_pos hq2 hX, mul_pos hq2 hY⟩

theorem not_corrDomain_prod_const_zero {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (X : β → ℝ) (Y : γ → ℝ) :
    ¬ CorrDomain (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) (const (ι := α) (0 : ℝ)) p *
          xfun (α := α) (β := β) (γ := γ) X p)
      (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) (const (ι := α) (0 : ℝ)) p *
          yfun (α := α) (β := β) (γ := γ) Y p) := by
  have hX0 : (fun p : α × β × γ =>
      qfun (α := α) (β := β) (γ := γ) (const (ι := α) (0 : ℝ)) p *
        xfun (α := α) (β := β) (γ := γ) X p) =
      const (ι := α × β × γ) (0 : ℝ) := by
    funext p
    simp [qfun, const]
  rw [hX0]
  exact not_corrDomain_const_left (0 : ℝ) _

theorem corr_product_const_eq_zero {α β γ : Type*}
    [Fintype α] [Nonempty α] [Fintype β] [Nonempty β] [Fintype γ] [Nonempty γ]
    (qq : ℝ) (X : β → ℝ) (Y : γ → ℝ)
    (hdom : CorrDomain (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
          xfun (α := α) (β := β) (γ := γ) X p)
      (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
          yfun (α := α) (β := β) (γ := γ) Y p)) :
    corr (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
          xfun (α := α) (β := β) (γ := γ) X p)
      (fun p : α × β × γ =>
        qfun (α := α) (β := β) (γ := γ) (const (ι := α) qq) p *
          yfun (α := α) (β := β) (γ := γ) Y p) hdom = 0 := by
  rw [corr_eq_cov_div_sqrt_var _ _ hdom]
  rw [cov_product_const_left (α := α) (β := β) (γ := γ) qq X Y, zero_div]

theorem cov_additive_decomposition {ι : Type*} [Fintype ι] [Nonempty ι]
    (C s pi : ι → ℝ) :
    Cov (C + pi) (C + s) =
      Var C + Cov C s + Cov C pi + Cov pi s := by
  rw [Cov_add_left, Cov_add_right, Cov_add_right, Cov_symm pi C]
  unfold Var
  ring

example : E (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0) = 1 / 2 := by
  norm_num [E, mean, Fin.sum_univ_two]

example : E (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 5) = 7 / 2 := by
  norm_num [E, mean, Fin.sum_univ_two]

example : Var (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3) = 1 ∧
    Var (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 4) = 1 ∧
    Var (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 5) = 4 := by
  constructor
  · norm_num [Var, Cov, B, center, mean, Fin.sum_univ_two]
  constructor
  · norm_num [Var, Cov, B, center, mean, Fin.sum_univ_two]
  · norm_num [Var, Cov, B, center, mean, Fin.sum_univ_two]

example :
    Cov (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
      (fun i : Fin 2 => if i = 0 then (0 : ℝ) else 1) = -1 / 4 := by
  norm_num [Cov, B, center, mean, Fin.sum_univ_two]

example :
    cvSq (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3) = 1 / 4 ∧
    cvSq (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 4) = 1 / 9 ∧
    cvSq (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 5) = 4 / 9 := by
  constructor
  · norm_num [cvSq, Var, E, Cov, B, center, mean, Fin.sum_univ_two]
  constructor
  · norm_num [cvSq, Var, E, Cov, B, center, mean, Fin.sum_univ_two]
  · norm_num [cvSq, Var, E, Cov, B, center, mean, Fin.sum_univ_two]

example :
    Var (2 • (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 5)) = 9 := by
  norm_num [Var, Cov, B, center, mean, Fin.sum_univ_two]

example :
    Cov (fun p : Fin 2 × Fin 2 × Fin 2 =>
          qfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
            (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3) p *
          xfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
            (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 4) p)
      (fun p : Fin 2 × Fin 2 × Fin 2 =>
          qfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
            (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3) p *
          yfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
            (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 5) p) = 9 := by
  rw [cov_product_mul (α := Fin 2) (β := Fin 2) (γ := Fin 2)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3)
    (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 4)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 5)]
  norm_num [E, Var, Cov, B, center, mean, Fin.sum_univ_two]

example :
    CorrDomain
      (fun p : Fin 2 × Fin 2 × Fin 2 =>
        qfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
          (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3) p *
          xfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
            (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 4) p)
      (fun p : Fin 2 × Fin 2 × Fin 2 =>
        qfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
          (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3) p *
          yfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
            (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 5) p) := by
  rw [cvSq_prod_pos_iff (α := Fin 2) (β := Fin 2) (γ := Fin 2)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3)
    (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 4)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 5)]
  · constructor <;> norm_num [cvSq, Var, E, Cov, B, center, mean, Fin.sum_univ_two]
  · norm_num [E, mean, Fin.sum_univ_two]
  · norm_num [E, mean, Fin.sum_univ_two]
  · norm_num [E, mean, Fin.sum_univ_two]

example :
    CorrDomain
      (fun p : Fin 2 × Fin 2 × Fin 2 =>
        qfun (α := Fin 2) (β := Fin 2) (γ := Fin 2) (const (ι := Fin 2) (3 : ℝ)) p *
          xfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
            (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3) p)
      (fun p : Fin 2 × Fin 2 × Fin 2 =>
        qfun (α := Fin 2) (β := Fin 2) (γ := Fin 2) (const (ι := Fin 2) (3 : ℝ)) p *
          yfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
            (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 5) p) := by
  rw [corrDomain_prod_const_iff (α := Fin 2) (β := Fin 2) (γ := Fin 2) (3 : ℝ)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 5)
    (by norm_num [Var, Cov, B, center, mean, Fin.sum_univ_two])
    (by norm_num [Var, Cov, B, center, mean, Fin.sum_univ_two])]
  norm_num

example :
    ¬ CorrDomain
      (fun p : Fin 2 × Fin 2 × Fin 2 =>
        qfun (α := Fin 2) (β := Fin 2) (γ := Fin 2) (const (ι := Fin 2) (0 : ℝ)) p *
          xfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
            (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3) p)
      (fun p : Fin 2 × Fin 2 × Fin 2 =>
        qfun (α := Fin 2) (β := Fin 2) (γ := Fin 2) (const (ι := Fin 2) (0 : ℝ)) p *
          yfun (α := Fin 2) (β := Fin 2) (γ := Fin 2)
            (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 5) p) := by
  exact not_corrDomain_prod_const_zero (α := Fin 2) (β := Fin 2) (γ := Fin 2)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 3)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 5)

example :
    Cov (fun i : Fin 2 =>
          (if i = 0 then (1 : ℝ) else 0) + (if i = 0 then (0 : ℝ) else 1))
        (fun i : Fin 2 =>
          (if i = 0 then (1 : ℝ) else 0) + (if i = 0 then (2 : ℝ) else 5)) = 0 := by
  change Cov
    ((fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0) +
      (fun i : Fin 2 => if i = 0 then (0 : ℝ) else 1))
    ((fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0) +
      (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 5)) = 0
  rw [cov_additive_decomposition]
  norm_num [Var, Cov, B, center, mean, Fin.sum_univ_two]

example :
    (1 : ℝ) /
        Real.sqrt ((1 + (1 : ℝ) / 100 + (1 : ℝ) * ((1 : ℝ) / 100)) *
                   (1 + (1 : ℝ) / 100 + (1 : ℝ) * ((1 : ℝ) / 100))) =
      (1 : ℝ) / (1 + (2 : ℝ) / 100) ∧
    (1 : ℝ) / (1 + (2 : ℝ) / 100) ≤
      (1 : ℝ) / Real.sqrt ((1 + (1 : ℝ) / 100) * (1 + (1 : ℝ) / 100)) :=
  cv_example

end LeanMarx.Production.Kliman
