import Mathlib
import LeanMarx.Production.Kliman.FourIndustries
import LeanMarx.Production.Leontief

/-!
# Productive full-rank witness

For the four-industry observations of `LeanMarx.Production.Kliman.FourIndustries`,
the module extends the zero-correlation family to a productive, full-rank use
matrix. For `0 ≤ η ≤ 1/4` and `0 < t < 1/10`, with `w = 1/2`, `b = C - (1/2)V`,
`d = P - (1/2)V`, `U = (1/1320) • (1 (b - η d)ᵀ)`, `A = η I + U`, and
`ℓ = 2[(1 - η)(V - C) + η(P - C)]`, it proves:

- `b` and `d` have sums `880` and `1320`, `b_i > (7/20) C_i`,
  `0 < d_i < (3/4) C_i`, `U` is strictly positive, and `ℓ > 0`.
- `A` has row sums `A 1 = (2/3) 1`, the net operator `1 - A` has
  `(1 - A) 1 = (1/3) 1`, and every entry of `A` is strictly positive.
- `U² = (2/3 - η) U`; `L = (I + 3U)/(1 - η)` is the two-sided inverse of
  `1 - A`; `G = Lᵀ` satisfies the existing
  `LeanMarx.Leontief.IsNonnegativeInverse` interface for `(1 - A)ᵀ`; and for
  `η > 0`, `Ainv = (I - (3/2)U)/η` is a two-sided inverse of `A`.
- `Uᵀ V = 2(b - η d)`, `Aᵀ d = b`, `(1 - A)ᵀ V = ℓ`, `G ℓ = V`, and
  `Aᵀ P + w ℓ = C`.
- `P - C > 0` and `V - C > 0`; at `η = 0`, `Aᵀ P = Aᵀ V` and
  `V - C = (1 - w)ℓ`; for `η > 0`, `Aᵀ(P - V) = η(P - V)`.
- If `A` has a two-sided inverse `B` and `Aᵀ P = Aᵀ V`, then `P = V`.
- For every `δ > 0` there are `t` and `η` (with `η = 1/4` available) giving a
  fully connected productive economy with invertible `A`, equal aggregates,
  positive profits, maximum deviation below `δ`, and zero cost-adjusted
  correlation in both level and log representations.

## Public definitions

- `w`
- `b`
- `d`
- `U`
- `A`
- `ℓ`
- `L`
- `G`
- `Ainv`

## Public theorems

- `sum_b_d`
- `b_lower`
- `d_bounds`
- `U_pos`
- `ell_pos`
- `A_mulVec_one`
- `net_mulVec_one`
- `A_pos`
- `U_sq`
- `L_inverse`
- `G_nonneg`
- `G_isNonnegativeInverse`
- `A_inverse`
- `U_transpose_mulVec_V`
- `A_transpose_mulVec_d`
- `net_transpose_mulVec_V`
- `G_mulVec_ell`
- `A_transpose_mulVec_P_add`
- `surplus_positive`
- `eta_zero_identities`
- `eta_pos_difference`
- `eq_of_transpose_mulVec_eq`
- `exists_productive_witness`
-/

open Matrix

namespace LeanMarx.Production.Kliman

noncomputable def w : ℝ := 1 / 2

noncomputable def b (t : ℝ) : Fin 4 → ℝ :=
  fun i => C i - w * V t i

noncomputable def d (t : ℝ) : Fin 4 → ℝ :=
  fun i => P t i - w * V t i

noncomputable def U (η t : ℝ) : Matrix (Fin 4) (Fin 4) ℝ :=
  (1 / 1320 : ℝ) •
    Matrix.of (fun (_ : Fin 4) (j : Fin 4) => b t j - η * d t j)

noncomputable def A (η t : ℝ) : Matrix (Fin 4) (Fin 4) ℝ :=
  η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t

noncomputable def ℓ (η t : ℝ) : Fin 4 → ℝ :=
  fun i => 2 * ((1 - η) * (V t i - C i) + η * (P t i - C i))

noncomputable def L (η t : ℝ) : Matrix (Fin 4) (Fin 4) ℝ :=
  (1 / (1 - η)) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t)

noncomputable def G (η t : ℝ) : Matrix (Fin 4) (Fin 4) ℝ :=
  (L η t)ᵀ

noncomputable def Ainv (η t : ℝ) : Matrix (Fin 4) (Fin 4) ℝ :=
  (1 / η) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t)

theorem sum_b_d (t : ℝ) :
    (∑ i : Fin 4, b t i = 880) ∧ (∑ i : Fin 4, d t i = 1320) := by
  constructor
  · rw [Fin.sum_univ_four]
    simp [b, w, C, V, P, a]
    ring
  · rw [Fin.sum_univ_four]
    simp [d, w, C, V, P, a]
    ring

theorem b_lower (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10) :
    ∀ i : Fin 4, (7 / 20 : ℝ) * C i < b t i := by
  intro i
  fin_cases i <;> simp [b, w, V, C, a] <;> nlinarith [ht0, ht1]

theorem d_bounds (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10) :
    ∀ i : Fin 4, 0 < d t i ∧ d t i < (3 / 4 : ℝ) * C i := by
  intro i
  fin_cases i <;> simp [d, w, P, V, C, a] <;> constructor <;> nlinarith [ht0, ht1]

theorem U_pos (t η : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10)
    (hη0 : 0 ≤ η) (hη1 : η ≤ 1 / 4) :
    ∀ i j : Fin 4, 0 < U η t i j := by
  intro i j
  have hb : (7 / 20 : ℝ) * C j < b t j := b_lower t ht0 ht1 j
  have hd0 : 0 < d t j := (d_bounds t ht0 ht1 j).1
  have hdlt : d t j < (3 / 4 : ℝ) * C j := (d_bounds t ht0 ht1 j).2
  have hCj : 0 < C j := by fin_cases j <;> norm_num [C]
  have hηd_le : η * d t j ≤ (1 / 4) * d t j :=
    mul_le_mul_of_nonneg_right hη1 hd0.le
  have hq : (1 / 4) * d t j < (3 / 16) * C j := by linarith
  have hpos : 0 < b t j - η * d t j := by
    have hlt : (7 / 20 : ℝ) * C j - (3 / 16) * C j < b t j - η * d t j := by
      linarith
    have hconst : 0 < (7 / 20 : ℝ) * C j - (3 / 16) * C j := by linarith
    linarith
  unfold U
  rw [Matrix.smul_apply, Matrix.of_apply, smul_eq_mul]
  exact mul_pos (by norm_num) hpos

theorem ell_pos (t η : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10)
    (hη0 : 0 ≤ η) (hη1 : η ≤ 1 / 4) :
    ∀ i : Fin 4, 0 < ℓ η t i := by
  intro i
  obtain ⟨hv, hp⟩ := componentwise_dominance t ht0 ht1
  have hVd : 0 < V t i - C i := by linarith [hv i]
  have hPd : 0 < P t i - C i := by linarith [hp i]
  have hterm1 : 0 < (1 - η) * (V t i - C i) :=
    mul_pos (by linarith) hVd
  have hterm2 : 0 ≤ η * (P t i - C i) := mul_nonneg hη0 hPd.le
  have hsum : 0 < (1 - η) * (V t i - C i) + η * (P t i - C i) := by
    linarith
  unfold ℓ
  exact mul_pos (by norm_num) hsum

theorem A_mulVec_one (t η : ℝ) :
    A η t *ᵥ (1 : Fin 4 → ℝ) = (2 / 3 : ℝ) • (1 : Fin 4 → ℝ) := by
  obtain ⟨hb, hd⟩ := sum_b_d t
  have hU : U η t *ᵥ (1 : Fin 4 → ℝ) = (2 / 3 - η) • (1 : Fin 4 → ℝ) := by
    ext k
    simp only [Matrix.mulVec, dotProduct]
    simp only [Pi.smul_apply, Pi.one_apply, smul_eq_mul, mul_one]
    calc
      (∑ j : Fin 4, U η t k j)
          = ∑ j : Fin 4, (1 / 1320 : ℝ) * (b t j - η * d t j) := by
              apply Finset.sum_congr rfl
              intro j _
              simp only [U, Matrix.smul_apply, Matrix.of_apply, smul_eq_mul]
      _ = (1 / 1320 : ℝ) * ∑ j : Fin 4, (b t j - η * d t j) := by
              rw [Finset.mul_sum]
      _ = (1 / 1320 : ℝ) * (∑ j : Fin 4, b t j - η * ∑ j : Fin 4, d t j) := by
              rw [Finset.sum_sub_distrib, ← Finset.mul_sum]
      _ = 2 / 3 - η := by
              rw [hb, hd]
              ring
  calc
    A η t *ᵥ (1 : Fin 4 → ℝ)
        = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t) *ᵥ (1 : Fin 4 → ℝ) := rfl
    _ = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ)) *ᵥ (1 : Fin 4 → ℝ) +
          U η t *ᵥ (1 : Fin 4 → ℝ) := by
          rw [Matrix.add_mulVec]
    _ = η • ((1 : Matrix (Fin 4) (Fin 4) ℝ) *ᵥ (1 : Fin 4 → ℝ)) +
          U η t *ᵥ (1 : Fin 4 → ℝ) := by
          rw [Matrix.smul_mulVec]
    _ = η • (1 : Fin 4 → ℝ) + (2 / 3 - η) • (1 : Fin 4 → ℝ) := by
          rw [Matrix.one_mulVec, hU]
    _ = (2 / 3 : ℝ) • (1 : Fin 4 → ℝ) := by
          rw [← add_smul]
          congr 1
          ring

theorem net_mulVec_one (t η : ℝ) :
    LeanMarx.Leontief.leontiefNet (A η t) *ᵥ (1 : Fin 4 → ℝ) =
      (1 / 3 : ℝ) • (1 : Fin 4 → ℝ) := by
  calc
    LeanMarx.Leontief.leontiefNet (A η t) *ᵥ (1 : Fin 4 → ℝ)
        = ((1 : Matrix (Fin 4) (Fin 4) ℝ) - A η t) *ᵥ (1 : Fin 4 → ℝ) := rfl
    _ = (1 : Matrix (Fin 4) (Fin 4) ℝ) *ᵥ (1 : Fin 4 → ℝ) -
          A η t *ᵥ (1 : Fin 4 → ℝ) := by
          rw [Matrix.sub_mulVec]
    _ = (1 : Fin 4 → ℝ) - (2 / 3 : ℝ) • (1 : Fin 4 → ℝ) := by
          rw [Matrix.one_mulVec, A_mulVec_one]
    _ = (1 / 3 : ℝ) • (1 : Fin 4 → ℝ) := by
          funext i
          simp only [Pi.sub_apply, Pi.smul_apply, Pi.one_apply, smul_eq_mul, mul_one]
          norm_num

theorem A_pos (t η : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10)
    (hη0 : 0 ≤ η) (hη1 : η ≤ 1 / 4) :
    ∀ i j : Fin 4, 0 < A η t i j := by
  intro i j
  have hU : 0 < U η t i j := U_pos t η ht0 ht1 hη0 hη1 i j
  have hI : 0 ≤ (1 : Matrix (Fin 4) (Fin 4) ℝ) i j := by
    rw [Matrix.one_apply]
    split_ifs <;> norm_num
  have hdiag : 0 ≤ η * (1 : Matrix (Fin 4) (Fin 4) ℝ) i j :=
    mul_nonneg hη0 hI
  unfold A
  rw [Matrix.add_apply, Matrix.smul_apply, smul_eq_mul]
  linarith

theorem U_sq (t η : ℝ) :
    U η t * U η t = (2 / 3 - η) • U η t := by
  obtain ⟨hb, hd⟩ := sum_b_d t
  have hsum : ∑ k : Fin 4, (b t k - η * d t k) = 1320 * (2 / 3 - η) := by
    rw [Finset.sum_sub_distrib, ← Finset.mul_sum, hb, hd]
    ring
  ext i j
  rw [Matrix.mul_apply, Matrix.smul_apply, smul_eq_mul]
  calc
    (∑ k : Fin 4, U η t i k * U η t k j)
        = ∑ k : Fin 4, ((1 / 1320 : ℝ) * (b t k - η * d t k)) *
            ((1 / 1320 : ℝ) * (b t j - η * d t j)) := by
            apply Finset.sum_congr rfl
            intro k _
            simp only [U, Matrix.smul_apply, Matrix.of_apply, smul_eq_mul]
    _ = (1 / 1320 : ℝ) ^ 2 * (b t j - η * d t j) *
          ∑ k : Fin 4, (b t k - η * d t k) := by
            rw [Finset.mul_sum]
            apply Finset.sum_congr rfl
            intro k _
            ring
    _ = (2 / 3 - η) * ((1 / 1320 : ℝ) * (b t j - η * d t j)) := by
            rw [hsum]
            ring
    _ = (2 / 3 - η) * U η t i j := by
            have hUij : U η t i j = (1 / 1320 : ℝ) * (b t j - η * d t j) := by
              simp only [U, Matrix.smul_apply, Matrix.of_apply, smul_eq_mul]
            rw [hUij]

theorem L_inverse (t η : ℝ) (hη : η ≠ 1) :
    LeanMarx.Leontief.leontiefNet (A η t) * L η t = 1 ∧
    L η t * LeanMarx.Leontief.leontiefNet (A η t) = 1 := by
  have hη' : (1 : ℝ) - η ≠ 0 := by
    intro h
    apply hη
    linarith
  have hnet : LeanMarx.Leontief.leontiefNet (A η t) =
      (1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) - U η t := by
    ext i j
    simp only [LeanMarx.Leontief.leontiefNet, A, Matrix.sub_apply,
      Matrix.add_apply, Matrix.smul_apply, smul_eq_mul]
    ring
  have hinner : ((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) - U η t) *
      ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) =
      (1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) := by
    calc
      ((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) - U η t) *
          ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t)
          = ((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ)) *
              ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) -
            U η t * ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) := by
              rw [Matrix.sub_mul]
      _ = (1 - η) •
            ((1 : Matrix (Fin 4) (Fin 4) ℝ) *
              ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t)) -
            U η t * ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) := by
              rw [Matrix.smul_mul]
      _ = (1 - η) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) -
            U η t * ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) := by
              rw [Matrix.one_mul]
      _ = (1 - η) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) -
            (U η t * (1 : Matrix (Fin 4) (Fin 4) ℝ) +
              U η t * ((3 : ℝ) • U η t)) := by
              rw [Matrix.mul_add]
      _ = (1 - η) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) -
            (U η t + (3 : ℝ) • (U η t * U η t)) := by
              rw [Matrix.mul_one, Matrix.mul_smul]
      _ = (1 - η) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) -
            (U η t + (3 : ℝ) • ((2 / 3 - η) • U η t)) := by
              rw [U_sq]
      _ = (1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) := by
              ext i j
              simp only [Matrix.smul_apply, Matrix.add_apply, Matrix.sub_apply,
                smul_eq_mul]
              ring
  have hinner2 : ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) *
      ((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) - U η t) =
      (1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) := by
    calc
      ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) *
          ((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) - U η t)
          = ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) *
              ((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ)) -
            ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) * U η t := by
              rw [Matrix.mul_sub]
      _ = (1 - η) •
            (((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) *
              (1 : Matrix (Fin 4) (Fin 4) ℝ)) -
            ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) * U η t := by
              rw [Matrix.mul_smul]
      _ = (1 - η) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) -
            ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) * U η t := by
              rw [Matrix.mul_one]
      _ = (1 - η) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) -
            ((1 : Matrix (Fin 4) (Fin 4) ℝ) * U η t +
              ((3 : ℝ) • U η t) * U η t) := by
              rw [Matrix.add_mul]
      _ = (1 - η) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) -
            (U η t + (3 : ℝ) • (U η t * U η t)) := by
              rw [Matrix.one_mul, Matrix.smul_mul]
      _ = (1 - η) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) -
            (U η t + (3 : ℝ) • ((2 / 3 - η) • U η t)) := by
              rw [U_sq]
      _ = (1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) := by
              ext i j
              simp only [Matrix.smul_apply, Matrix.add_apply, Matrix.sub_apply,
                smul_eq_mul]
              ring
  constructor
  · calc
      LeanMarx.Leontief.leontiefNet (A η t) * L η t
          = ((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) - U η t) *
              ((1 / (1 - η)) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) +
                (3 : ℝ) • U η t)) := by
              simp only [hnet, L]
      _ = (1 / (1 - η)) •
            (((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) - U η t) *
              ((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t)) := by
              rw [Matrix.mul_smul]
      _ = (1 / (1 - η)) • ((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ)) := by
              rw [hinner]
      _ = 1 := by
              have hc : (1 / (1 - η)) * (1 - η) = 1 := by field_simp [hη']
              ext i j
              simp only [Matrix.smul_apply, smul_eq_mul]
              rw [← mul_assoc, hc, one_mul]
  · calc
      L η t * LeanMarx.Leontief.leontiefNet (A η t)
          = ((1 / (1 - η)) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) +
                (3 : ℝ) • U η t)) *
              ((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) - U η t) := by
              simp only [hnet, L]
      _ = (1 / (1 - η)) •
            (((1 : Matrix (Fin 4) (Fin 4) ℝ) + (3 : ℝ) • U η t) *
              ((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ) - U η t)) := by
              rw [Matrix.smul_mul]
      _ = (1 / (1 - η)) • ((1 - η) • (1 : Matrix (Fin 4) (Fin 4) ℝ)) := by
              rw [hinner2]
      _ = 1 := by
              have hc : (1 / (1 - η)) * (1 - η) = 1 := by field_simp [hη']
              ext i j
              simp only [Matrix.smul_apply, smul_eq_mul]
              rw [← mul_assoc, hc, one_mul]

theorem G_nonneg (t η : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10)
    (hη0 : 0 ≤ η) (hη1 : η ≤ 1 / 4) :
    LeanMarx.Leontief.MatrixNonneg (G η t) := by
  intro i j
  have hcpos : 0 < (1 / (1 - η)) := div_pos zero_lt_one (by linarith)
  have hU : 0 < U η t j i := U_pos t η ht0 ht1 hη0 hη1 j i
  have hI : 0 ≤ (1 : Matrix (Fin 4) (Fin 4) ℝ) j i := by
    rw [Matrix.one_apply]
    split_ifs <;> norm_num
  simp only [G, L, Matrix.transpose_apply, Matrix.smul_apply, Matrix.add_apply,
    smul_eq_mul]
  exact mul_nonneg hcpos.le (by nlinarith [hI, hU])

theorem G_isNonnegativeInverse (t η : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10)
    (hη0 : 0 ≤ η) (hη1 : η ≤ 1 / 4) :
    LeanMarx.Leontief.IsNonnegativeInverse
      (LeanMarx.Leontief.leontiefNet (A η t))ᵀ (G η t) := by
  have hη : η ≠ 1 := by
    intro h
    linarith
  obtain ⟨h1, h2⟩ := L_inverse t η hη
  refine ⟨?_, ?_, G_nonneg t η ht0 ht1 hη0 hη1⟩
  · have ht := congrArg Matrix.transpose h2
    simpa [G, Matrix.transpose_mul, Matrix.transpose_one] using ht
  · have ht := congrArg Matrix.transpose h1
    simpa [G, Matrix.transpose_mul, Matrix.transpose_one] using ht

theorem A_inverse (t η : ℝ) (hη : 0 < η) :
    A η t * Ainv η t = 1 ∧ Ainv η t * A η t = 1 := by
  have hinner : (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t) *
      ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) =
      η • (1 : Matrix (Fin 4) (Fin 4) ℝ) := by
    calc
      (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t) *
          ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t)
          = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ)) *
              ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) +
            U η t * ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) := by
              rw [Matrix.add_mul]
      _ = η • ((1 : Matrix (Fin 4) (Fin 4) ℝ) *
              ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t)) +
            U η t * ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) := by
              rw [Matrix.smul_mul]
      _ = η • ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) +
            U η t * ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) := by
              rw [Matrix.one_mul]
      _ = η • ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) +
            (U η t * (1 : Matrix (Fin 4) (Fin 4) ℝ) -
              U η t * ((3 / 2 : ℝ) • U η t)) := by
              rw [Matrix.mul_sub]
      _ = η • ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) +
            (U η t - (3 / 2 : ℝ) • (U η t * U η t)) := by
              rw [Matrix.mul_one, Matrix.mul_smul]
      _ = η • ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) +
            (U η t - (3 / 2 : ℝ) • ((2 / 3 - η) • U η t)) := by
              rw [U_sq]
      _ = η • (1 : Matrix (Fin 4) (Fin 4) ℝ) := by
              ext i j
              simp only [Matrix.smul_apply, Matrix.add_apply, Matrix.sub_apply,
                smul_eq_mul]
              ring
  have hinner2 : ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) *
      (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t) =
      η • (1 : Matrix (Fin 4) (Fin 4) ℝ) := by
    calc
      ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) *
          (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t)
          = ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) *
              (η • (1 : Matrix (Fin 4) (Fin 4) ℝ)) +
            ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) * U η t := by
              rw [Matrix.mul_add]
      _ = η • (((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) *
              (1 : Matrix (Fin 4) (Fin 4) ℝ)) +
            ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) * U η t := by
              rw [Matrix.mul_smul]
      _ = η • ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) +
            ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) * U η t := by
              rw [Matrix.mul_one]
      _ = η • ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) +
            (((1 : Matrix (Fin 4) (Fin 4) ℝ) * U η t) -
              (((3 / 2 : ℝ) • U η t) * U η t)) := by
              rw [Matrix.sub_mul]
      _ = η • ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) +
            (U η t - (3 / 2 : ℝ) • (U η t * U η t)) := by
              rw [Matrix.one_mul, Matrix.smul_mul]
      _ = η • ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t) +
            (U η t - (3 / 2 : ℝ) • ((2 / 3 - η) • U η t)) := by
              rw [U_sq]
      _ = η • (1 : Matrix (Fin 4) (Fin 4) ℝ) := by
              ext i j
              simp only [Matrix.smul_apply, Matrix.add_apply, Matrix.sub_apply,
                smul_eq_mul]
              ring
  constructor
  · calc
      A η t * Ainv η t
          = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t) *
              ((1 / η) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) -
                (3 / 2 : ℝ) • U η t)) := rfl
      _ = (1 / η) • ((η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t) *
              ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (3 / 2 : ℝ) • U η t)) := by
              rw [Matrix.mul_smul]
      _ = (1 / η) • (η • (1 : Matrix (Fin 4) (Fin 4) ℝ)) := by
              rw [hinner]
      _ = 1 := by
              have hc : (1 / η) * η = 1 := by field_simp [hη.ne']
              ext i j
              simp only [Matrix.smul_apply, smul_eq_mul]
              rw [← mul_assoc, hc, one_mul]
  · calc
      Ainv η t * A η t
          = ((1 / η) • ((1 : Matrix (Fin 4) (Fin 4) ℝ) -
                (3 / 2 : ℝ) • U η t)) *
              (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t) := rfl
      _ = (1 / η) • (((1 : Matrix (Fin 4) (Fin 4) ℝ) -
                (3 / 2 : ℝ) • U η t) *
              (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t)) := by
              rw [Matrix.smul_mul]
      _ = (1 / η) • (η • (1 : Matrix (Fin 4) (Fin 4) ℝ)) := by
              rw [hinner2]
      _ = 1 := by
              have hc : (1 / η) * η = 1 := by field_simp [hη.ne']
              ext i j
              simp only [Matrix.smul_apply, smul_eq_mul]
              rw [← mul_assoc, hc, one_mul]

theorem U_transpose_mulVec_V (t η : ℝ) :
    (U η t)ᵀ *ᵥ V t = (2 : ℝ) • (b t - η • d t) := by
  ext i
  simp only [Matrix.mulVec, dotProduct]
  simp only [Matrix.transpose_apply, Pi.smul_apply, Pi.sub_apply, smul_eq_mul]
  calc
    (∑ j : Fin 4, U η t j i * V t j)
        = ∑ j : Fin 4, ((1 / 1320 : ℝ) * (b t i - η * d t i)) * V t j := by
            apply Finset.sum_congr rfl
            intro j _
            simp only [U, Matrix.smul_apply, Matrix.of_apply, smul_eq_mul]
    _ = ((1 / 1320 : ℝ) * (b t i - η * d t i)) * ∑ j : Fin 4, V t j := by
            rw [Finset.mul_sum]
    _ = 2 * (b t i - η * d t i) := by
            rw [(sum_V_P t).1]
            ring

theorem A_transpose_mulVec_d (t η : ℝ) :
    (A η t)ᵀ *ᵥ d t = b t := by
  obtain ⟨_, hd⟩ := sum_b_d t
  have hUd : (U η t)ᵀ *ᵥ d t = b t - η • d t := by
    ext i
    simp only [Matrix.mulVec, dotProduct]
    simp only [Matrix.transpose_apply, Pi.sub_apply, Pi.smul_apply, smul_eq_mul]
    calc
      (∑ j : Fin 4, U η t j i * d t j)
          = ∑ j : Fin 4, ((1 / 1320 : ℝ) * (b t i - η * d t i)) * d t j := by
              apply Finset.sum_congr rfl
              intro j _
              simp only [U, Matrix.smul_apply, Matrix.of_apply, smul_eq_mul]
      _ = ((1 / 1320 : ℝ) * (b t i - η * d t i)) * ∑ j : Fin 4, d t j := by
              rw [Finset.mul_sum]
      _ = b t i - η * d t i := by
              rw [hd]
              ring
  calc
    (A η t)ᵀ *ᵥ d t
        = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t)ᵀ *ᵥ d t := rfl
    _ = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + (U η t)ᵀ) *ᵥ d t := by
          rw [Matrix.transpose_add, Matrix.transpose_smul, Matrix.transpose_one]
    _ = η • d t + (U η t)ᵀ *ᵥ d t := by
          rw [Matrix.add_mulVec, Matrix.smul_mulVec, Matrix.one_mulVec]
    _ = η • d t + (b t - η • d t) := by rw [hUd]
    _ = b t := by
          funext i
          simp only [Pi.add_apply, Pi.sub_apply, Pi.smul_apply, smul_eq_mul]
          ring

theorem net_transpose_mulVec_V (t η : ℝ) :
    (LeanMarx.Leontief.leontiefNet (A η t))ᵀ *ᵥ V t = ℓ η t := by
  have hAV : (A η t)ᵀ *ᵥ V t = η • V t + (2 : ℝ) • (b t - η • d t) := by
    calc
      (A η t)ᵀ *ᵥ V t
          = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t)ᵀ *ᵥ V t := rfl
      _ = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + (U η t)ᵀ) *ᵥ V t := by
            rw [Matrix.transpose_add, Matrix.transpose_smul, Matrix.transpose_one]
      _ = η • V t + (U η t)ᵀ *ᵥ V t := by
            rw [Matrix.add_mulVec, Matrix.smul_mulVec, Matrix.one_mulVec]
      _ = η • V t + (2 : ℝ) • (b t - η • d t) := by
            rw [U_transpose_mulVec_V]
  have hnetT : (LeanMarx.Leontief.leontiefNet (A η t))ᵀ =
      (1 : Matrix (Fin 4) (Fin 4) ℝ) - (A η t)ᵀ := by
    unfold LeanMarx.Leontief.leontiefNet
    rw [Matrix.transpose_sub, Matrix.transpose_one]
  calc
    (LeanMarx.Leontief.leontiefNet (A η t))ᵀ *ᵥ V t
        = ((1 : Matrix (Fin 4) (Fin 4) ℝ) - (A η t)ᵀ) *ᵥ V t := by
            rw [hnetT]
    _ = (1 : Matrix (Fin 4) (Fin 4) ℝ) *ᵥ V t - (A η t)ᵀ *ᵥ V t := by
            rw [Matrix.sub_mulVec]
    _ = V t - (η • V t + (2 : ℝ) • (b t - η • d t)) := by
            rw [Matrix.one_mulVec, hAV]
    _ = ℓ η t := by
            funext i
            simp [ℓ, b, d, w, Pi.sub_apply, Pi.add_apply, Pi.smul_apply, smul_eq_mul]
            ring

theorem G_mulVec_ell (t η : ℝ) (hη : η ≠ 1) :
    G η t *ᵥ ℓ η t = V t := by
  obtain ⟨h1, _⟩ := L_inverse t η hη
  have hGnet : G η t * (LeanMarx.Leontief.leontiefNet (A η t))ᵀ = 1 := by
    have ht := congrArg Matrix.transpose h1
    simpa [G, Matrix.transpose_mul, Matrix.transpose_one] using ht
  calc
    G η t *ᵥ ℓ η t
        = G η t *ᵥ ((LeanMarx.Leontief.leontiefNet (A η t))ᵀ *ᵥ V t) := by
            rw [net_transpose_mulVec_V]
    _ = (G η t * (LeanMarx.Leontief.leontiefNet (A η t))ᵀ) *ᵥ V t := by
            rw [Matrix.mulVec_mulVec]
    _ = (1 : Matrix (Fin 4) (Fin 4) ℝ) *ᵥ V t := by rw [hGnet]
    _ = V t := by rw [Matrix.one_mulVec]

theorem A_transpose_mulVec_P_add (t η : ℝ) :
    (A η t)ᵀ *ᵥ P t + w • ℓ η t = C := by
  have hUP : (U η t)ᵀ *ᵥ P t = (2 : ℝ) • (b t - η • d t) := by
    ext i
    simp only [Matrix.mulVec, dotProduct]
    simp only [Matrix.transpose_apply, Pi.smul_apply, Pi.sub_apply, smul_eq_mul]
    calc
      (∑ j : Fin 4, U η t j i * P t j)
          = ∑ j : Fin 4, ((1 / 1320 : ℝ) * (b t i - η * d t i)) * P t j := by
              apply Finset.sum_congr rfl
              intro j _
              simp only [U, Matrix.smul_apply, Matrix.of_apply, smul_eq_mul]
      _ = ((1 / 1320 : ℝ) * (b t i - η * d t i)) * ∑ j : Fin 4, P t j := by
              rw [Finset.mul_sum]
      _ = 2 * (b t i - η * d t i) := by
              rw [(sum_V_P t).2]
              ring
  have hAP : (A η t)ᵀ *ᵥ P t = η • P t + (2 : ℝ) • (b t - η • d t) := by
    calc
      (A η t)ᵀ *ᵥ P t
          = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t)ᵀ *ᵥ P t := rfl
      _ = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + (U η t)ᵀ) *ᵥ P t := by
            rw [Matrix.transpose_add, Matrix.transpose_smul, Matrix.transpose_one]
      _ = η • P t + (U η t)ᵀ *ᵥ P t := by
            rw [Matrix.add_mulVec, Matrix.smul_mulVec, Matrix.one_mulVec]
      _ = η • P t + (2 : ℝ) • (b t - η • d t) := by rw [hUP]
  calc
    (A η t)ᵀ *ᵥ P t + w • ℓ η t
        = (η • P t + (2 : ℝ) • (b t - η • d t)) + w • ℓ η t := by rw [hAP]
    _ = C := by
          funext i
          simp [b, d, ℓ, w, Pi.add_apply, Pi.sub_apply, Pi.smul_apply, smul_eq_mul]
          ring

theorem surplus_positive (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10) :
    (∀ i : Fin 4, 0 < P t i - C i) ∧ (∀ i : Fin 4, 0 < V t i - C i) := by
  obtain ⟨hV, hP⟩ := componentwise_dominance t ht0 ht1
  constructor
  · intro i
    linarith [hP i]
  · intro i
    linarith [hV i]

theorem eta_zero_identities (t : ℝ) :
    (A 0 t)ᵀ *ᵥ P t = (A 0 t)ᵀ *ᵥ V t ∧
    V t - C = (1 - w) • ℓ 0 t := by
  have hA0 : A 0 t = U 0 t := by simp [A]
  have hUP0 : (U 0 t)ᵀ *ᵥ P t = (2 : ℝ) • b t := by
    ext i
    simp only [Matrix.mulVec, dotProduct]
    simp only [Matrix.transpose_apply, Pi.smul_apply, smul_eq_mul]
    calc
      (∑ j : Fin 4, U 0 t j i * P t j)
          = ∑ j : Fin 4, ((1 / 1320 : ℝ) * (b t i - 0 * d t i)) * P t j := by
              apply Finset.sum_congr rfl
              intro j _
              simp only [U, Matrix.smul_apply, Matrix.of_apply, smul_eq_mul]
      _ = ((1 / 1320 : ℝ) * (b t i - 0 * d t i)) * ∑ j : Fin 4, P t j := by
              rw [Finset.mul_sum]
      _ = 2 * b t i := by
              rw [(sum_V_P t).2]
              ring
  have hUV0 : (U 0 t)ᵀ *ᵥ V t = (2 : ℝ) • b t := by
    have h := U_transpose_mulVec_V t 0
    simpa using h
  constructor
  · rw [hA0, hUP0, hUV0]
  · funext i
    simp [ℓ, w, Pi.sub_apply, Pi.smul_apply, smul_eq_mul]
    ring

theorem eta_pos_difference (t η : ℝ) (hη : 0 < η) :
    (A η t)ᵀ *ᵥ (P t - V t) = η • (P t - V t) := by
  have hUdiff : (U η t)ᵀ *ᵥ (P t - V t) = 0 := by
    ext i
    simp only [Matrix.mulVec, dotProduct]
    simp only [Matrix.transpose_apply, Pi.sub_apply, Pi.zero_apply]
    calc
      (∑ j : Fin 4, U η t j i * (P t j - V t j))
          = ∑ j : Fin 4, ((1 / 1320 : ℝ) * (b t i - η * d t i)) *
              (P t j - V t j) := by
              apply Finset.sum_congr rfl
              intro j _
              simp only [U, Matrix.smul_apply, Matrix.of_apply, smul_eq_mul]
      _ = ((1 / 1320 : ℝ) * (b t i - η * d t i)) *
            ∑ j : Fin 4, (P t j - V t j) := by
              rw [Finset.mul_sum]
      _ = 0 := by
              rw [Finset.sum_sub_distrib, (sum_V_P t).2, (sum_V_P t).1]
              ring
  calc
    (A η t)ᵀ *ᵥ (P t - V t)
        = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + U η t)ᵀ *ᵥ (P t - V t) := rfl
    _ = (η • (1 : Matrix (Fin 4) (Fin 4) ℝ) + (U η t)ᵀ) *ᵥ (P t - V t) := by
          rw [Matrix.transpose_add, Matrix.transpose_smul, Matrix.transpose_one]
    _ = η • (P t - V t) + (U η t)ᵀ *ᵥ (P t - V t) := by
          rw [Matrix.add_mulVec, Matrix.smul_mulVec, Matrix.one_mulVec]
    _ = η • (P t - V t) + 0 := by rw [hUdiff]
    _ = η • (P t - V t) := by simp

theorem eq_of_transpose_mulVec_eq
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {A B : Matrix ι ι ℝ} {P V : ι → ℝ}
    (hAB : A * B = 1) (hBA : B * A = 1)
    (h : Aᵀ *ᵥ P = Aᵀ *ᵥ V) :
    P = V := by
  have hBA' : Bᵀ * Aᵀ = 1 := by
    have ht := congrArg Matrix.transpose hAB
    simpa [Matrix.transpose_mul, Matrix.transpose_one] using ht
  calc
    P = (1 : Matrix ι ι ℝ) *ᵥ P := (Matrix.one_mulVec P).symm
    _ = (Bᵀ * Aᵀ) *ᵥ P := by rw [hBA']
    _ = Bᵀ *ᵥ (Aᵀ *ᵥ P) := by rw [Matrix.mulVec_mulVec]
    _ = Bᵀ *ᵥ (Aᵀ *ᵥ V) := by rw [h]
    _ = (Bᵀ * Aᵀ) *ᵥ V := by rw [Matrix.mulVec_mulVec]
    _ = (1 : Matrix ι ι ℝ) *ᵥ V := by rw [hBA']
    _ = V := Matrix.one_mulVec V

theorem exists_productive_witness (δ : ℝ) (hδ : 0 < δ) :
    ∃ t : ℝ, ∃ η : ℝ, ∃ (ht0 : 0 < t) (ht1 : t < 1 / 10),
      η = 1 / 4 ∧
      (∀ i j : Fin 4, 0 < A η t i j) ∧
      LeanMarx.Leontief.IsNonnegativeInverse
        (LeanMarx.Leontief.leontiefNet (A η t))ᵀ (G η t) ∧
      A η t * Ainv η t = 1 ∧ Ainv η t * A η t = 1 ∧
      A η t *ᵥ (1 : Fin 4 → ℝ) = (2 / 3 : ℝ) • (1 : Fin 4 → ℝ) ∧
      LeanMarx.Leontief.leontiefNet (A η t) *ᵥ (1 : Fin 4 → ℝ) =
        (1 / 3 : ℝ) • (1 : Fin 4 → ℝ) ∧
      (LeanMarx.Leontief.leontiefNet (A η t))ᵀ *ᵥ V t = ℓ η t ∧
      G η t *ᵥ ℓ η t = V t ∧
      (A η t)ᵀ *ᵥ P t + w • ℓ η t = C ∧
      (∑ i : Fin 4, V t i = 2640) ∧
      (∑ i : Fin 4, P t i = 2640) ∧
      (∀ i : Fin 4, C i < P t i) ∧
      (∀ i : Fin 4, C i < V t i) ∧
      maxDeviation t < δ ∧
      CorrDomain (levelV t) (levelP t) ∧
      CorrDomain (logLevelV t) (logLevelP t) ∧
      corr (levelV t) (levelP t) (corrDomain_level t ht0 ht1) = 0 ∧
      corr (logLevelV t) (logLevelP t)
        (corrDomain_logLevel t ht0 ht1) = 0 := by
  obtain ⟨ht0, ht1, hdev⟩ := toleranceWitness_spec δ hδ
  refine ⟨toleranceWitness δ, 1 / 4, ht0, ht1, by norm_num, ?_, ?_, ?_, ?_, ?_,
    ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · exact A_pos (toleranceWitness δ) (1 / 4) ht0 ht1 (by norm_num) (by norm_num)
  · exact G_isNonnegativeInverse (toleranceWitness δ) (1 / 4) ht0 ht1
      (by norm_num) (by norm_num)
  · exact (A_inverse (toleranceWitness δ) (1 / 4) (by norm_num)).1
  · exact (A_inverse (toleranceWitness δ) (1 / 4) (by norm_num)).2
  · exact A_mulVec_one (toleranceWitness δ) (1 / 4)
  · exact net_mulVec_one (toleranceWitness δ) (1 / 4)
  · exact net_transpose_mulVec_V (toleranceWitness δ) (1 / 4)
  · exact G_mulVec_ell (toleranceWitness δ) (1 / 4) (by norm_num)
  · exact A_transpose_mulVec_P_add (toleranceWitness δ) (1 / 4)
  · exact (sum_V_P (toleranceWitness δ)).1
  · exact (sum_V_P (toleranceWitness δ)).2
  · exact (componentwise_dominance (toleranceWitness δ) ht0 ht1).2
  · exact (componentwise_dominance (toleranceWitness δ) ht0 ht1).1
  · exact hdev
  · exact corrDomain_level (toleranceWitness δ) ht0 ht1
  · exact corrDomain_logLevel (toleranceWitness δ) ht0 ht1
  · exact corr_level_eq_zero (toleranceWitness δ) ht0 ht1
      (corrDomain_level (toleranceWitness δ) ht0 ht1)
  · exact corr_logLevel_eq_zero (toleranceWitness δ) ht0 ht1
      (corrDomain_logLevel (toleranceWitness δ) ht0 ht1)
