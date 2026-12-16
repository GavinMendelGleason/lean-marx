import Mathlib
import LeanMarx.Production.Kliman.Moments

/-!
# Cost-deflated stability bound

Over a finite nonempty index type `ι`, this module develops the log-ratio
vocabulary and the cost-deflated stability bound for sector vectors. A vector
`u : ι → ℝ` is positive when `PosVec u := ∀ i, 0 < u i`, and the componentwise
log ratio is `logRatio u v i = log(u_i / v_i)`. For positive price, value and
cost vectors `P`, `V`, `C`, the log ratios `x = logRatio V C`, `y = logRatio P C`
and `e = logRatio P V` satisfy `y = x + e`, and the log error `e` is invariant
under multiplying `P` and `V` by any common positive sector-specific vector.

The dispersion summaries are `sd z = sqrt(S z / |ι|)`, the cost-deflated
dispersion `D(P,V) = sd(logRatio P V)`, and the separately reported maximum
relative deviation `maxRelDev(P,V) = max_i |P_i/V_i - 1|`. Both are deflator
invariant; `D = 0` holds exactly for proportional positive data, and
`maxRelDev = 0` holds exactly for equality.

Under `y = x + e` the polynomial identities

  2 B(x,y) = S(x) + S(y) - S(e)

and

  B(x,y)^2 - S(y)(S(x) - S(e)) = (S(y) - B(x,y))^2

hold. When `S(e) < S(x)`, `S(y) > 0`, the correlation domain `CorrDomain x y`
holds explicitly, and `corr x y h >= sqrt(1 - S(e)/S(x)) > 0`; equality holds
exactly when `B(y,e) = 0`. Sharpness for every `0 < t < 1` is realized in
dimension three by orthogonal centred unit vectors `orthU`, `orthZ` and the
exponentiated data `sharpC`, `sharpV`, `sharpP`. Exact zero correlation with
both series varying holds exactly when `S(e) = S(x) + S(y)`, which forces
`S(x) < S(e)` and is realized by an explicit dimension-three witness.

## Public definitions

- `PosVec`
- `logRatio`
- `sd`
- `D`
- `maxRelDev`
- `orthU`
- `orthZ`
- `sharpX`
- `sharpY`
- `sharpE`
- `sharpC`
- `sharpV`
- `sharpP`

## Public theorems

- `logRatio_add`
- `logRatio_deflator`
- `D_deflator`
- `maxRelDev_deflator`
- `D_eq_zero_iff_proportional`
- `maxRelDev_eq_zero_iff`
- `two_B_eq`
- `B_sq_sub_eq`
- `S_y_pos_of_S_e_lt_S_x`
- `corrDomain_of_S_e_lt_S_x`
- `corr_ge_sqrt`
- `sqrt_one_sub_div_pos`
- `corr_eq_sqrt_iff_B_y_e_eq_zero`
- `corr_eq_zero_iff_S`
- `S_e_gt_S_x_of_corr_eq_zero`
- `logRatio_corrDomain`
- `logRatio_corr_ge_sqrt`
- `logRatio_corr_eq_sqrt_iff`
- `logRatio_corr_eq_zero_iff`
- `orth_witness`
- `sharp_logRatio`
- `sharp_pos`
- `sharp_S_values`
- `sharp_S_lt`
- `sharp_corr`
- `zero_corr_witness`
-/

namespace LeanMarx.Production.Kliman

def PosVec {ι : Type*} (u : ι → ℝ) : Prop := ∀ i : ι, 0 < u i

noncomputable def logRatio {ι : Type*} (u v : ι → ℝ) : ι → ℝ := fun i => Real.log (u i / v i)

noncomputable def sd {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) : ℝ := Real.sqrt (S z / (Fintype.card ι : ℝ))

noncomputable def D {ι : Type*} [Fintype ι] [Nonempty ι] (P V : ι → ℝ) : ℝ := sd (logRatio P V)

noncomputable def maxRelDev {ι : Type*} [Fintype ι] [Nonempty ι] (P V : ι → ℝ) : ℝ := Finset.univ.sup' ⟨Classical.arbitrary ι, Finset.mem_univ _⟩ (fun i : ι => |P i / V i - 1|)

noncomputable def orthU : Fin 3 → ℝ := fun i => if i = 0 then 1 / Real.sqrt 2 else if i = 1 then -1 / Real.sqrt 2 else 0

noncomputable def orthZ : Fin 3 → ℝ := fun i => if i = 0 then 1 / Real.sqrt 6 else if i = 1 then 1 / Real.sqrt 6 else -2 / Real.sqrt 6

noncomputable def sharpX (t : ℝ) : Fin 3 → ℝ := fun i => Real.sqrt (1 - t ^ 2) * orthU i - t * orthZ i

noncomputable def sharpY (t : ℝ) : Fin 3 → ℝ := fun i => Real.sqrt (1 - t ^ 2) * orthU i

noncomputable def sharpE (t : ℝ) : Fin 3 → ℝ := fun i => t * orthZ i

def sharpC : Fin 3 → ℝ := const (ι := Fin 3) 1

noncomputable def sharpV (t : ℝ) : Fin 3 → ℝ := fun i => Real.exp (sharpX t i)

noncomputable def sharpP (t : ℝ) : Fin 3 → ℝ := fun i => Real.exp (sharpY t i)

theorem logRatio_add {ι : Type*} (P V C : ι → ℝ) (hP : PosVec P) (hV : PosVec V) (hC : PosVec C) : logRatio P C = logRatio V C + logRatio P V := by
  funext i
  unfold logRatio
  simp only [Pi.add_apply]
  rw [Real.log_div (hP i).ne' (hC i).ne',
      Real.log_div (hV i).ne' (hC i).ne',
      Real.log_div (hP i).ne' (hV i).ne']
  ring

theorem logRatio_deflator {ι : Type*} (P V a : ι → ℝ) (hP : PosVec P) (hV : PosVec V) (ha : PosVec a) : logRatio (fun i => a i * P i) (fun i => a i * V i) = logRatio P V := by
  funext i
  unfold logRatio
  rw [mul_div_mul_left _ _ (ha i).ne']

theorem D_deflator {ι : Type*} [Fintype ι] [Nonempty ι] (P V a : ι → ℝ) (hP : PosVec P) (hV : PosVec V) (ha : PosVec a) : D (fun i => a i * P i) (fun i => a i * V i) = D P V := by
  unfold D
  rw [logRatio_deflator P V a hP hV ha]

theorem maxRelDev_deflator {ι : Type*} [Fintype ι] [Nonempty ι] (P V a : ι → ℝ) (hP : PosVec P) (hV : PosVec V) (ha : PosVec a) : maxRelDev (fun i => a i * P i) (fun i => a i * V i) = maxRelDev P V := by
  have hfun : (fun i : ι => |(a i * P i) / (a i * V i) - 1|) = fun i : ι => |P i / V i - 1| := by
    funext i
    rw [mul_div_mul_left _ _ (ha i).ne']
  unfold maxRelDev
  rw [hfun]

theorem D_eq_zero_iff_proportional {ι : Type*} [Fintype ι] [Nonempty ι] (P V : ι → ℝ) (hP : PosVec P) (hV : PosVec V) : D P V = 0 ↔ ∃ a : ℝ, 0 < a ∧ P = a • V := by
  constructor
  · intro hD
    have hcard : (0 : ℝ) < (Fintype.card ι : ℝ) := by
      exact_mod_cast Fintype.card_pos (α := ι)
    have hS0 : S (logRatio P V) = 0 := by
      have hsqrt : Real.sqrt (S (logRatio P V) / (Fintype.card ι : ℝ)) = 0 := by
        simpa [D, sd] using hD
      have hsq : (Real.sqrt (S (logRatio P V) / (Fintype.card ι : ℝ))) ^ 2 = 0 := by
        rw [hsqrt]
        ring
      rw [Real.sq_sqrt (div_nonneg (S_nonneg (logRatio P V)) hcard.le)] at hsq
      have hsplit : S (logRatio P V) / (Fintype.card ι : ℝ) = 0 := hsq
      exact ((div_eq_zero_iff).mp hsplit).resolve_right hcard.ne'
    obtain ⟨r, hr⟩ := (S_eq_zero_iff (logRatio P V)).mp hS0
    refine ⟨Real.exp r, Real.exp_pos r, ?_⟩
    funext i
    have hi : Real.log (P i / V i) = r := by
      have hri := congrFun hr i
      simpa [logRatio, const] using hri
    have hpos : 0 < P i / V i := div_pos (hP i) (hV i)
    have hexp : Real.exp r = P i / V i := by
      rw [← hi]
      exact Real.exp_log hpos
    rw [Pi.smul_apply, smul_eq_mul]
    rw [eq_div_iff (hV i).ne'] at hexp
    linarith
  · rintro ⟨a, ha, rfl⟩
    unfold D sd
    have hz : logRatio (a • V) V = const (ι := ι) (Real.log a) := by
      funext i
      simp only [logRatio, const, Pi.smul_apply, smul_eq_mul]
      rw [mul_div_cancel_right₀ a (hV i).ne']
    rw [hz]
    simp [S_const]

theorem maxRelDev_eq_zero_iff {ι : Type*} [Fintype ι] [Nonempty ι] (P V : ι → ℝ) (hV : PosVec V) : maxRelDev P V = 0 ↔ P = V := by
  constructor
  · intro h
    funext i
    have hb : |P i / V i - 1| ≤ 0 := by
      rw [← h]
      unfold maxRelDev
      exact Finset.le_sup' (s := (Finset.univ : Finset ι))
        (f := fun i : ι => |P i / V i - 1|) (Finset.mem_univ i)
    have h0 : |P i / V i - 1| = 0 := le_antisymm hb (abs_nonneg _)
    have h1 : P i / V i - 1 = 0 := abs_eq_zero.mp h0
    have h2 : P i / V i = 1 := sub_eq_zero.mp h1
    exact (div_eq_one_iff_eq (hV i).ne').mp h2
  · intro h
    rw [h]
    unfold maxRelDev
    refine le_antisymm ?_ ?_
    · refine Finset.sup'_le (s := (Finset.univ : Finset ι))
        (H := ⟨Classical.arbitrary ι, Finset.mem_univ _⟩)
        (f := fun i : ι => |V i / V i - 1|) ?_
      intro i _
      simp [div_self (hV i).ne']
    · have hle := Finset.le_sup' (s := (Finset.univ : Finset ι))
          (f := fun i : ι => |V i / V i - 1|) (Finset.mem_univ (Classical.arbitrary ι))
      have hzero : |V (Classical.arbitrary ι) / V (Classical.arbitrary ι) - 1| = 0 := by
        simp [div_self (hV (Classical.arbitrary ι)).ne']
      rwa [hzero] at hle

theorem two_B_eq {ι : Type*} [Fintype ι] [Nonempty ι] (x y e : ι → ℝ) (hy : y = x + e) : 2 * B x y = S x + S y - S e := by
  rw [hy]
  have hS : S (x + e) = S x + 2 * B x e + S e := by
    rw [S_eq_B_self (x + e), B_add_left, B_add_right, B_add_right,
        ← S_eq_B_self x, ← S_eq_B_self e, ← B_symm e x]
    ring
  have hB : B x (x + e) = S x + B x e := by
    rw [B_add_right, ← S_eq_B_self x]
  rw [hB, hS]
  ring

theorem B_sq_sub_eq {ι : Type*} [Fintype ι] [Nonempty ι] (x y e : ι → ℝ) (hy : y = x + e) : B x y ^ 2 - S y * (S x - S e) = (S y - B x y) ^ 2 := by
  have h2 := two_B_eq x y e hy
  rw [hy] at h2 ⊢
  have hB : B x (x + e) = (S x + S (x + e) - S e) / 2 := by linarith
  rw [hB]
  ring

theorem S_y_pos_of_S_e_lt_S_x {ι : Type*} [Fintype ι] [Nonempty ι] (x y e : ι → ℝ) (hy : y = x + e) (h : S e < S x) : 0 < S y := by
  by_contra hneg
  push Not at hneg
  have hSy0 : S y = 0 := le_antisymm hneg (S_nonneg y)
  obtain ⟨a, ha⟩ := (S_eq_zero_iff y).mp hSy0
  have hzero : B x y = 0 := by
    simp [B, ha, center_const]
  have h2 := two_B_eq x y e hy
  rw [hSy0, hzero] at h2
  linarith

theorem corrDomain_of_S_e_lt_S_x {ι : Type*} [Fintype ι] [Nonempty ι] (x y e : ι → ℝ) (hy : y = x + e) (h : S e < S x) : CorrDomain x y := by
  unfold CorrDomain
  have hSxpos : 0 < S x := by linarith [S_nonneg e]
  have hSypos : 0 < S y := S_y_pos_of_S_e_lt_S_x x y e hy h
  exact mul_pos hSxpos hSypos

theorem corr_ge_sqrt {ι : Type*} [Fintype ι] [Nonempty ι] (x y e : ι → ℝ) (hy : y = x + e) (h : S e < S x) (hdom : CorrDomain x y) : Real.sqrt (1 - S e / S x) ≤ corr x y hdom := by
  have hSxpos : 0 < S x := by linarith [S_nonneg e]
  have hSypos : 0 < S y := S_y_pos_of_S_e_lt_S_x x y e hy h
  have hBpos : 0 < B x y := by
    have h2 := two_B_eq x y e hy
    linarith
  have hB2 : S y * (S x - S e) ≤ B x y ^ 2 := by
    have hsq := B_sq_sub_eq x y e hy
    have hnonneg : 0 ≤ (S y - B x y) ^ 2 := sq_nonneg _
    linarith
  have hcorr_nonneg : 0 ≤ corr x y hdom := by
    unfold corr
    exact div_nonneg hBpos.le (Real.sqrt_nonneg _)
  have hcorr_sq : (corr x y hdom) ^ 2 = B x y ^ 2 / (S x * S y) := by
    unfold corr
    rw [div_pow, Real.sq_sqrt (mul_pos hSxpos hSypos).le]
  have hle_sq : 1 - S e / S x ≤ (corr x y hdom) ^ 2 := by
    rw [hcorr_sq, show 1 - S e / S x = (S x - S e) / S x by
      field_simp [hSxpos.ne']]
    rw [div_le_div_iff₀ hSxpos (mul_pos hSxpos hSypos)]
    nlinarith [hB2, hSxpos]
  calc
    Real.sqrt (1 - S e / S x) ≤ Real.sqrt ((corr x y hdom) ^ 2) := Real.sqrt_le_sqrt hle_sq
    _ = corr x y hdom := Real.sqrt_sq hcorr_nonneg

theorem sqrt_one_sub_div_pos {ι : Type*} [Fintype ι] [Nonempty ι] (x e : ι → ℝ) (h : S e < S x) : 0 < Real.sqrt (1 - S e / S x) := by
  have hSxpos : 0 < S x := by linarith [S_nonneg e]
  have hratio : S e / S x < 1 := by
    rw [div_lt_one hSxpos]
    exact h
  exact Real.sqrt_pos.mpr (by linarith)

theorem corr_eq_sqrt_iff_B_y_e_eq_zero {ι : Type*} [Fintype ι] [Nonempty ι] (x y e : ι → ℝ) (hy : y = x + e) (h : S e < S x) (hdom : CorrDomain x y) : corr x y hdom = Real.sqrt (1 - S e / S x) ↔ B y e = 0 := by
  have hSxpos : 0 < S x := by linarith [S_nonneg e]
  have hSypos : 0 < S y := S_y_pos_of_S_e_lt_S_x x y e hy h
  have hBpos : 0 < B x y := by
    have h2 := two_B_eq x y e hy
    linarith
  have hcorr_nonneg : 0 ≤ corr x y hdom := by
    unfold corr
    exact div_nonneg hBpos.le (Real.sqrt_nonneg _)
  have hdiff : S y - B x y = B y e := by
    rw [hy, S_eq_B_self, B_add_left, B_add_right, B_add_right,
        B_add_left, B_symm e x]
    ring
  have hSscaled : B x y ^ 2 = S y * (S x - S e) ↔ B y e = 0 := by
    have hsq := B_sq_sub_eq x y e hy
    constructor
    · intro hEq
      have hz2 : (S y - B x y) ^ 2 = 0 := by linarith
      have hz : S y - B x y = 0 := sq_eq_zero_iff.mp hz2
      rw [← hdiff, hz]
    · intro hz
      have hz' : S y - B x y = 0 := by
        rw [hdiff]
        exact hz
      have hz2 : (S y - B x y) ^ 2 = 0 := by rw [hz']; ring
      linarith
  have hb_nonneg : 0 ≤ 1 - S e / S x := by
    rw [show 1 - S e / S x = (S x - S e) / S x by
      field_simp [hSxpos.ne']]
    exact div_nonneg (by linarith) hSxpos.le
  have hcorr_sq_eq : (corr x y hdom) ^ 2 = B x y ^ 2 / (S x * S y) := by
    unfold corr
    rw [div_pow, Real.sq_sqrt (mul_pos hSxpos hSypos).le]
  constructor
  · intro heq
    apply hSscaled.mp
    have hsqeq : (corr x y hdom) ^ 2 = 1 - S e / S x := by
      rw [heq, Real.sq_sqrt hb_nonneg]
    rw [hcorr_sq_eq] at hsqeq
    rw [show 1 - S e / S x = (S x - S e) / S x by
      field_simp [hSxpos.ne']] at hsqeq
    have hmul : B x y ^ 2 / (S x * S y) * (S x * S y) =
        ((S x - S e) / S x) * (S x * S y) := by rw [hsqeq]
    rw [div_mul_cancel₀ _ (mul_pos hSxpos hSypos).ne'] at hmul
    field_simp [hSxpos.ne'] at hmul
    simpa [mul_comm, mul_left_comm, mul_assoc] using hmul
  · intro hBye
    have hb2 : B x y ^ 2 = S y * (S x - S e) := hSscaled.mpr hBye
    have hsqeq : (corr x y hdom) ^ 2 = 1 - S e / S x := by
      rw [hcorr_sq_eq, hb2]
      rw [show 1 - S e / S x = (S x - S e) / S x by
        field_simp [hSxpos.ne']]
      field_simp [hSxpos.ne', hSypos.ne']
    calc
      corr x y hdom = Real.sqrt ((corr x y hdom) ^ 2) := (Real.sqrt_sq hcorr_nonneg).symm
      _ = Real.sqrt (1 - S e / S x) := by rw [hsqeq]

theorem corr_eq_zero_iff_S {ι : Type*} [Fintype ι] [Nonempty ι] (x y e : ι → ℝ) (hy : y = x + e) (hdom : CorrDomain x y) : corr x y hdom = 0 ↔ S e = S x + S y := by
  rw [corr_eq_zero_iff x y hdom]
  have h2 := two_B_eq x y e hy
  constructor <;> intro h <;> linarith

theorem S_e_gt_S_x_of_corr_eq_zero {ι : Type*} [Fintype ι] [Nonempty ι] (x y e : ι → ℝ) (hy : y = x + e) (hdom : CorrDomain x y) (h0 : corr x y hdom = 0) : S x < S e := by
  have hSe : S e = S x + S y := (corr_eq_zero_iff_S x y e hy hdom).mp h0
  have hSy : 0 < S y := ((CorrDomain_iff x y).mp hdom).2
  linarith

theorem logRatio_corrDomain {ι : Type*} [Fintype ι] [Nonempty ι] (P V C : ι → ℝ) (hP : PosVec P) (hV : PosVec V) (hC : PosVec C) (h : S (logRatio P V) < S (logRatio V C)) : CorrDomain (logRatio V C) (logRatio P C) := by
  exact corrDomain_of_S_e_lt_S_x (logRatio V C) (logRatio P C) (logRatio P V)
    (logRatio_add P V C hP hV hC) h

theorem logRatio_corr_ge_sqrt {ι : Type*} [Fintype ι] [Nonempty ι] (P V C : ι → ℝ) (hP : PosVec P) (hV : PosVec V) (hC : PosVec C) (h : S (logRatio P V) < S (logRatio V C)) (hdom : CorrDomain (logRatio V C) (logRatio P C)) : Real.sqrt (1 - S (logRatio P V) / S (logRatio V C)) ≤ corr (logRatio V C) (logRatio P C) hdom := by
  exact corr_ge_sqrt (logRatio V C) (logRatio P C) (logRatio P V)
    (logRatio_add P V C hP hV hC) h hdom

theorem logRatio_corr_eq_sqrt_iff {ι : Type*} [Fintype ι] [Nonempty ι] (P V C : ι → ℝ) (hP : PosVec P) (hV : PosVec V) (hC : PosVec C) (h : S (logRatio P V) < S (logRatio V C)) (hdom : CorrDomain (logRatio V C) (logRatio P C)) : corr (logRatio V C) (logRatio P C) hdom = Real.sqrt (1 - S (logRatio P V) / S (logRatio V C)) ↔ B (logRatio P C) (logRatio P V) = 0 := by
  exact corr_eq_sqrt_iff_B_y_e_eq_zero (logRatio V C) (logRatio P C) (logRatio P V)
    (logRatio_add P V C hP hV hC) h hdom

theorem logRatio_corr_eq_zero_iff {ι : Type*} [Fintype ι] [Nonempty ι] (P V C : ι → ℝ) (hP : PosVec P) (hV : PosVec V) (hC : PosVec C) (hdom : CorrDomain (logRatio V C) (logRatio P C)) : corr (logRatio V C) (logRatio P C) hdom = 0 ↔ S (logRatio P V) = S (logRatio V C) + S (logRatio P C) := by
  exact corr_eq_zero_iff_S (logRatio V C) (logRatio P C) (logRatio P V)
    (logRatio_add P V C hP hV hC) hdom

theorem orth_witness : mean orthU = 0 ∧ mean orthZ = 0 ∧ S orthU = 1 ∧ S orthZ = 1 ∧ B orthU orthZ = 0 := by
  have h2 : (Real.sqrt 2) ^ 2 = 2 := Real.sq_sqrt (by norm_num)
  have h6 : (Real.sqrt 6) ^ 2 = 6 := Real.sq_sqrt (by norm_num)
  have hmeanU : mean orthU = 0 := by
    simp [mean, orthU, Fin.sum_univ_three]
    ring
  have hmeanZ : mean orthZ = 0 := by
    simp [mean, orthZ, Fin.sum_univ_three]
    ring
  have hcenterU : center orthU = orthU := by
    funext i
    rw [center_apply, hmeanU, sub_zero]
  have hcenterZ : center orthZ = orthZ := by
    funext i
    rw [center_apply, hmeanZ, sub_zero]
  have hSU : S orthU = 1 := by
    unfold S
    rw [hcenterU, Fin.sum_univ_three]
    simp [orthU, div_pow, h2]
    norm_num
  have hSZ : S orthZ = 1 := by
    unfold S
    rw [hcenterZ, Fin.sum_univ_three]
    simp [orthZ, div_pow, h6]
    norm_num
  have hB : B orthU orthZ = 0 := by
    unfold B
    rw [hcenterU, hcenterZ, Fin.sum_univ_three]
    simp [orthU, orthZ]
    ring
  exact ⟨hmeanU, hmeanZ, hSU, hSZ, hB⟩

theorem sharp_logRatio (t : ℝ) : logRatio (sharpV t) sharpC = sharpX t ∧ logRatio (sharpP t) sharpC = sharpY t ∧ logRatio (sharpP t) (sharpV t) = sharpE t := by
  constructor
  · funext i
    simp [logRatio, sharpV, sharpC, const, Real.log_exp]
  · constructor
    · funext i
      simp [logRatio, sharpP, sharpC, const, Real.log_exp]
    · funext i
      unfold logRatio sharpP sharpV sharpX sharpY sharpE
      rw [Real.log_div (Real.exp_pos _).ne' (Real.exp_pos _).ne', Real.log_exp, Real.log_exp]
      ring

theorem sharp_pos (t : ℝ) : PosVec sharpC ∧ PosVec (sharpV t) ∧ PosVec (sharpP t) := by
  constructor
  · intro i
    simp [sharpC, const]
  · constructor
    · intro i
      unfold sharpV
      exact Real.exp_pos _
    · intro i
      unfold sharpP
      exact Real.exp_pos _

theorem sharp_S_values (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1) : S (sharpY t) = 1 - t ^ 2 ∧ S (sharpE t) = t ^ 2 ∧ S (sharpX t) = 1 ∧ B (sharpY t) (sharpE t) = 0 := by
  have ht2 : t ^ 2 < 1 := by nlinarith
  have hs2 : (Real.sqrt (1 - t ^ 2)) ^ 2 = 1 - t ^ 2 := Real.sq_sqrt (by linarith)
  obtain ⟨-, -, hSU, hSZ, hB⟩ := orth_witness
  have hSsmul : ∀ (a : ℝ) (z : Fin 3 → ℝ), S (a • z) = a ^ 2 * S z := by
    intro a z
    rw [S_eq_B_self, B_smul_left, B_smul_right, ← S_eq_B_self]
    ring
  have hY : sharpY t = Real.sqrt (1 - t ^ 2) • orthU := by
    funext i
    simp [sharpY, Pi.smul_apply, smul_eq_mul]
  have hE : sharpE t = t • orthZ := by
    funext i
    simp [sharpE, Pi.smul_apply, smul_eq_mul]
  have hSy : S (sharpY t) = 1 - t ^ 2 := by
    rw [hY, hSsmul, hs2, hSU]
    ring
  have hSe : S (sharpE t) = t ^ 2 := by
    rw [hE, hSsmul, hSZ]
    ring
  have hBye : B (sharpY t) (sharpE t) = 0 := by
    rw [hY, hE, B_smul_left, B_smul_right, hB]
    ring
  have hadd : sharpY t = sharpX t + sharpE t := by
    funext i
    simp [sharpX, sharpY, sharpE]
  have hXeq : sharpX t = sharpY t + (-1 : ℝ) • sharpE t := by
    funext i
    simp only [sharpX, sharpY, sharpE, Pi.add_apply, Pi.smul_apply, smul_eq_mul]
    ring
  have hBxy : B (sharpX t) (sharpY t) = S (sharpY t) := by
    rw [hXeq, B_add_left, B_smul_left, B_symm (sharpE t) (sharpY t), hBye,
        ← S_eq_B_self (sharpY t)]
    ring
  have h2 := two_B_eq (sharpX t) (sharpY t) (sharpE t) hadd
  rw [hBxy, hSy, hSe] at h2
  have hSx : S (sharpX t) = 1 := by linarith
  exact ⟨hSy, hSe, hSx, hBye⟩

theorem sharp_S_lt (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1) : S (sharpE t) < S (sharpX t) := by
  obtain ⟨-, hSe, hSx, -⟩ := sharp_S_values t ht0 ht1
  rw [hSe, hSx]
  nlinarith

theorem sharp_corr (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1) : ∃ hdom : CorrDomain (logRatio (sharpV t) sharpC) (logRatio (sharpP t) sharpC), corr (logRatio (sharpV t) sharpC) (logRatio (sharpP t) sharpC) hdom = Real.sqrt (1 - t ^ 2) := by
  obtain ⟨hlV, hlP, hlE⟩ := sharp_logRatio t
  obtain ⟨hCpos, hVpos, hPpos⟩ := sharp_pos t
  obtain ⟨-, hSe, hSx, hBye⟩ := sharp_S_values t ht0 ht1
  have hlt : S (logRatio (sharpP t) (sharpV t)) < S (logRatio (sharpV t) sharpC) := by
    rw [hlE, hlV, hSe, hSx]
    nlinarith
  have hdom : CorrDomain (logRatio (sharpV t) sharpC) (logRatio (sharpP t) sharpC) :=
    logRatio_corrDomain (sharpP t) (sharpV t) sharpC hPpos hVpos hCpos hlt
  refine ⟨hdom, ?_⟩
  have hy : logRatio (sharpP t) sharpC =
      logRatio (sharpV t) sharpC + logRatio (sharpP t) (sharpV t) :=
    logRatio_add (sharpP t) (sharpV t) sharpC hPpos hVpos hCpos
  have hBye' : B (logRatio (sharpP t) sharpC) (logRatio (sharpP t) (sharpV t)) = 0 := by
    rw [hlP, hlE]
    exact hBye
  have heq := (corr_eq_sqrt_iff_B_y_e_eq_zero (logRatio (sharpV t) sharpC)
    (logRatio (sharpP t) sharpC) (logRatio (sharpP t) (sharpV t)) hy hlt hdom).mpr hBye'
  rw [heq, hlE, hlV, hSe, hSx]
  simp

theorem zero_corr_witness : ∃ hdom : CorrDomain orthU orthZ, orthZ = orthU + (orthZ - orthU) ∧ corr orthU orthZ hdom = 0 ∧ S (orthZ - orthU) = S orthU + S orthZ := by
  obtain ⟨-, -, hSU, hSZ, hB⟩ := orth_witness
  have hdom : CorrDomain orthU orthZ := by
    unfold CorrDomain
    rw [hSU, hSZ]
    norm_num
  have hy : orthZ = orthU + (orthZ - orthU) := by
    funext i
    change orthZ i = orthU i + (orthZ i - orthU i)
    ring
  have hcorr : corr orthU orthZ hdom = 0 := by
    rw [corr_eq_zero_iff orthU orthZ hdom]
    exact hB
  have hSsub : S (orthZ - orthU) = S orthU + S orthZ :=
    (corr_eq_zero_iff_S orthU orthZ (orthZ - orthU) hy hdom).mp hcorr
  exact ⟨hdom, hy, hcorr, hSsub⟩

-- Concrete finite-sample checks.

example : PosVec (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 2) := by
  intro i
  fin_cases i <;> norm_num

example : ¬ PosVec (fun i : Fin 2 => if i = 0 then (1 : ℝ) else -2) := by
  intro h
  have h1 := h 1
  norm_num at h1

example : mean (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0) = 1 / 2 := by
  norm_num [mean, Fin.sum_univ_two]

example : S (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0) = 1 / 2 := by
  norm_num [S, center, mean, Fin.sum_univ_two]

example : B (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
    (fun i : Fin 2 => if i = 0 then (0 : ℝ) else 1) = -1 / 2 := by
  norm_num [B, center, mean, Fin.sum_univ_two]

example : sd (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0) = 1 / 2 := by
  norm_num [sd, S, center, mean, Fin.sum_univ_two]

example : D (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 4)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 2) = 0 := by
  have hP : PosVec (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 4) := by
    intro i; fin_cases i <;> norm_num
  have hV : PosVec (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 2) := by
    intro i; fin_cases i <;> norm_num
  refine (D_eq_zero_iff_proportional _ _ hP hV).mpr ?_
  refine ⟨2, by norm_num, ?_⟩
  funext i
  fin_cases i <;> norm_num [Pi.smul_apply, smul_eq_mul]

example : maxRelDev (fun i : Fin 2 => if i = 0 then (3 : ℝ) else 4)
    (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 1) = 3 := by
  unfold maxRelDev
  refine le_antisymm ?_ ?_
  · refine Finset.sup'_le (s := (Finset.univ : Finset (Fin 2)))
      (H := ⟨Classical.arbitrary (Fin 2), Finset.mem_univ _⟩)
      (f := fun i : Fin 2 => |(if i = 0 then (3 : ℝ) else 4) /
        (if i = 0 then (2 : ℝ) else 1) - 1|) ?_
    intro i _
    fin_cases i <;> norm_num
  · have hle := Finset.le_sup' (s := (Finset.univ : Finset (Fin 2)))
        (f := fun i : Fin 2 => |(if i = 0 then (3 : ℝ) else 4) /
          (if i = 0 then (2 : ℝ) else 1) - 1|) (Finset.mem_univ (1 : Fin 2))
    norm_num at hle
    exact hle

example : CorrDomain (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 1 / 2) := by
  unfold CorrDomain
  norm_num [S, center, mean, Fin.sum_univ_two]

example : corr (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 1 / 2)
    (by
      unfold CorrDomain
      norm_num [S, center, mean, Fin.sum_univ_two]) = 1 := by
  unfold corr
  norm_num [B, S, center, mean, Fin.sum_univ_two]

example : corr (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 0)
    (by
      unfold CorrDomain
      norm_num [S, center, mean, Fin.sum_univ_two]) = 1 := by
  apply corr_self

example : logRatio (fun i : Fin 2 => if i = 0 then (3 : ℝ) else 4)
    (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 2) =
    logRatio (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 3)
      (fun i : Fin 2 => if i = 0 then (1 : ℝ) else 2) +
    logRatio (fun i : Fin 2 => if i = 0 then (3 : ℝ) else 4)
      (fun i : Fin 2 => if i = 0 then (2 : ℝ) else 3) := by
  exact logRatio_add _ _ _
    (by intro i; fin_cases i <;> norm_num)
    (by intro i; fin_cases i <;> norm_num)
    (by intro i; fin_cases i <;> norm_num)

example : S (sharpY (3 / 5)) = 16 / 25 ∧ S (sharpE (3 / 5)) = 9 / 25 ∧
    S (sharpX (3 / 5)) = 1 ∧ B (sharpY (3 / 5)) (sharpE (3 / 5)) = 0 := by
  have h := sharp_S_values (3 / 5 : ℝ) (by norm_num) (by norm_num)
  simpa only [show (1 - (3 / 5 : ℝ) ^ 2) = 16 / 25 by norm_num,
    show (3 / 5 : ℝ) ^ 2 = 9 / 25 by norm_num,
    show (1 - (9 : ℝ) / 25) = 16 / 25 by norm_num] using h

example : S (sharpY (1 / 2)) = 3 / 4 ∧ S (sharpE (1 / 2)) = 1 / 4 ∧
    S (sharpX (1 / 2)) = 1 ∧ B (sharpY (1 / 2)) (sharpE (1 / 2)) = 0 := by
  have h := sharp_S_values (1 / 2 : ℝ) (by norm_num) (by norm_num)
  simpa only [show (1 - (1 / 2 : ℝ) ^ 2) = 3 / 4 by norm_num,
    show (1 / 2 : ℝ) ^ 2 = 1 / 4 by norm_num,
    show (1 - (1 : ℝ) / 4) = 3 / 4 by norm_num] using h

example : ∃ hdom : CorrDomain (logRatio (sharpV (3 / 5)) sharpC)
      (logRatio (sharpP (3 / 5)) sharpC),
    corr (logRatio (sharpV (3 / 5)) sharpC) (logRatio (sharpP (3 / 5)) sharpC) hdom = 4 / 5 := by
  obtain ⟨hdom, hc⟩ := sharp_corr (3 / 5 : ℝ) (by norm_num) (by norm_num)
  refine ⟨hdom, ?_⟩
  rw [hc]
  rw [show (1 - (3 / 5 : ℝ) ^ 2) = (4 / 5) ^ 2 by norm_num, Real.sqrt_sq (by norm_num)]

example : ∃ hdom : CorrDomain (logRatio (sharpV (1 / 2)) sharpC)
      (logRatio (sharpP (1 / 2)) sharpC),
    corr (logRatio (sharpV (1 / 2)) sharpC) (logRatio (sharpP (1 / 2)) sharpC) hdom =
      Real.sqrt 3 / 2 := by
  obtain ⟨hdom, hc⟩ := sharp_corr (1 / 2 : ℝ) (by norm_num) (by norm_num)
  refine ⟨hdom, ?_⟩
  rw [hc, show (1 - (1 / 2 : ℝ) ^ 2) = 3 / 4 by norm_num]
  have hsquare : (Real.sqrt 3 / 2) ^ 2 = 3 / 4 := by
    rw [div_pow, Real.sq_sqrt (by norm_num : (0 : ℝ) ≤ 3)]
    norm_num
  rw [← hsquare, Real.sqrt_sq (by positivity)]

example : ∃ hdom : CorrDomain orthU orthZ,
    corr orthU orthZ hdom = 0 ∧ S (orthZ - orthU) = 2 := by
  obtain ⟨hdom, -, hc, hS⟩ := zero_corr_witness
  refine ⟨hdom, hc, ?_⟩
  rw [hS]
  obtain ⟨-, -, hSU, hSZ, -⟩ := orth_witness
  rw [hSU, hSZ]
  norm_num
