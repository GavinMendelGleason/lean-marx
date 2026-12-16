import Mathlib

open Matrix

namespace LeanMarx
namespace Production

/-- The submatrix of `A` obtained by deleting row and column `e`. -/
def normalizedRowB {ι : Type*} [Fintype ι] [DecidableEq ι]
    (A : Matrix ι ι ℝ) (e : ι) : Matrix {j : ι // j ≠ e} {j : ι // j ≠ e} ℝ :=
  fun j k => A j.1 k.1

/-- The direct-shock vector `d_j = A_{e j}` on the indices other than `e`. -/
def normalizedRowD {ι : Type*} [Fintype ι] [DecidableEq ι]
    (A : Matrix ι ι ℝ) (e : ι) : {j : ι // j ≠ e} → ℝ :=
  fun j => A e j.1

/-- The normalized row `h_j = L_{e j} / L_{e e}` on the indices other than `e`. -/
noncomputable def normalizedRow {ι : Type*} [Fintype ι] [DecidableEq ι]
    (L : Matrix ι ι ℝ) (e : ι) : {j : ι // j ≠ e} → ℝ :=
  fun j => L e j.1 / L e e

/-- The pointwise scalar recurrence for the normalized row. -/
theorem normalizedRow_recurrence {ι : Type*} [Fintype ι] [DecidableEq ι]
    (A : Matrix ι ι ℝ) (L : Matrix ι ι ℝ) (e : ι)
    (hL : L * (1 - A) = 1) (hR : (1 - A) * L = 1)
    (hee : L e e ≠ 0) {j : ι} (hj : j ≠ e) :
    normalizedRow L e ⟨j, hj⟩ =
      A e j + ∑ i : {i : ι // i ≠ e}, A i.1 j * normalizedRow L e i := by
  have _ := hR
  have hsub : L - L * A = 1 := by
    rw [Matrix.mul_sub, Matrix.mul_one] at hL
    exact hL
  have hentry : L e j = ∑ k : ι, L e k * A k j := by
    have h := congr_fun (congr_fun hsub e) j
    simp only [Matrix.sub_apply, Matrix.mul_apply,
      Matrix.one_apply, ite_eq_right (Ne.symm hj)] at h
    exact sub_eq_zero.mp h
  have hsplit :
      (∑ k : ι, L e k * A k j)
        = L e e * A e j + ∑ k ∈ Finset.univ.erase e, L e k * A k j := by
    rw [← Finset.add_sum_erase Finset.univ (fun k => L e k * A k j)
      (Finset.mem_univ e)]
  have hrow : L e j =
      L e e * A e j + ∑ k ∈ Finset.univ.erase e, L e k * A k j := by
    rw [hentry]
    exact hsplit
  have hquot :
      (∑ k ∈ Finset.univ.erase e, L e k * A k j) / L e e
        = ∑ k ∈ Finset.univ.erase e, A k j * (L e k / L e e) := by
    rw [Finset.sum_div]
    apply Finset.sum_congr rfl
    intro k _
    simp only [div_eq_mul_inv]
    ring
  have hsum_subtype :
      (∑ i : {i : ι // i ≠ e}, A i.1 j * normalizedRow L e i)
        = ∑ i ∈ Finset.univ.erase e, A i j * (L e i / L e e) := by
    simp only [normalizedRow]
    rw [← Finset.sum_subtype (s := Finset.univ.erase e)
      (h := by intro x; simp)
      (f := fun i => A i j * (L e i / L e e))]
  calc
    normalizedRow L e ⟨j, hj⟩ = L e j / L e e := rfl
    _ = (L e e * A e j + ∑ k ∈ Finset.univ.erase e, L e k * A k j) / L e e := by
          rw [hrow]
    _ = (L e e * A e j) / L e e +
          (∑ k ∈ Finset.univ.erase e, L e k * A k j) / L e e := by
          rw [add_div]
    _ = A e j + (∑ k ∈ Finset.univ.erase e, L e k * A k j) / L e e := by
          rw [mul_div_cancel_left₀ (A e j) hee]
    _ = A e j + ∑ k ∈ Finset.univ.erase e, A k j * (L e k / L e e) := by
          rw [hquot]
    _ = A e j + ∑ i : {i : ι // i ≠ e}, A i.1 j * normalizedRow L e i := by
          rw [← hsum_subtype]

/-- The matrix equation `(1 - Bᵀ) *ᵥ h = d` on the indices other than `e`. -/
theorem normalizedRow_matrix {ι : Type*} [Fintype ι] [DecidableEq ι]
    (A : Matrix ι ι ℝ) (L : Matrix ι ι ℝ) (e : ι)
    (hL : L * (1 - A) = 1) (hR : (1 - A) * L = 1)
    (hee : L e e ≠ 0) :
    (1 - (normalizedRowB A e)ᵀ) *ᵥ normalizedRow L e =
      normalizedRowD A e := by
  ext j
  have hrec :
      normalizedRow L e j =
        A e j.1 + ∑ i : {i : ι // i ≠ e}, A i.1 j.1 * normalizedRow L e i := by
    simpa using normalizedRow_recurrence (A := A) (L := L) (e := e)
      hL hR hee (j := j.1) (hj := j.2)
  have hcalc :
      ((1 - (normalizedRowB A e)ᵀ) *ᵥ normalizedRow L e) j
        = normalizedRow L e j -
            ∑ k : {k : ι // k ≠ e}, A k.1 j.1 * normalizedRow L e k := by
    rw [Matrix.mulVec_apply_eq_sum]
    simp only [Matrix.sub_apply, Matrix.transpose_apply,
      normalizedRowB, Matrix.one_apply]
    have hdiag :
        (∑ k : {k : ι // k ≠ e},
            (if j = k then (1 : ℝ) else 0) * normalizedRow L e k)
          = normalizedRow L e j := by
      rw [Finset.sum_eq_single j]
      · simp
      · intro k _ hk
        rw [ite_eq_right (Ne.symm hk), zero_mul]
      · intro hnot
        exact absurd (Finset.mem_univ j) hnot
    simp_rw [sub_mul]
    rw [Finset.sum_sub_distrib, hdiag]
  rw [hcalc, hrec]
  simp [normalizedRowD]

/-- Concrete non-trivial 3×3 instance: `A` is strictly lower triangular with
rational entries, `L = 1 + A + A²` is its inverse, `e = 1`, and `h = (1/2, 0)`. -/
noncomputable def exampleA : Matrix (Fin 3) (Fin 3) ℝ :=
  !![0, 0, 0; 1 / 2, 0, 0; 1 / 4, 1 / 2, 0]

noncomputable def exampleL : Matrix (Fin 3) (Fin 3) ℝ :=
  !![1, 0, 0; 1 / 2, 1, 0; 1 / 2, 1 / 2, 1]

def exampleE : Fin 3 := 1

theorem example3_witness :
    exampleL * (1 - exampleA) = 1 ∧
    (1 - exampleA) * exampleL = 1 ∧
    exampleL exampleE exampleE ≠ 0 ∧
    (1 - (normalizedRowB exampleA exampleE)ᵀ) *ᵥ
        normalizedRow exampleL exampleE =
      normalizedRowD exampleA exampleE ∧
    normalizedRow exampleL exampleE ≠ 0 := by
  have h₁ : exampleL * (1 - exampleA) = 1 := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp only [Matrix.mul_apply, Matrix.sub_apply, Matrix.one_apply,
        Fin.sum_univ_three]
    all_goals simp [exampleA, exampleL, Matrix.of_apply]
    all_goals norm_num
  have h₂ : (1 - exampleA) * exampleL = 1 := by
    ext i j
    fin_cases i <;> fin_cases j <;>
      simp only [Matrix.mul_apply, Matrix.sub_apply, Matrix.one_apply,
        Fin.sum_univ_three]
    all_goals simp [exampleA, exampleL, Matrix.of_apply]
    all_goals norm_num
  have h₃ : exampleL exampleE exampleE ≠ 0 := by
    simp [exampleL, exampleE, Matrix.of_apply]
  have h₄ := normalizedRow_matrix exampleA exampleL exampleE h₁ h₂ h₃
  have h₅ : normalizedRow exampleL exampleE ≠ 0 := by
    intro hzero
    have hval : normalizedRow exampleL exampleE ⟨0, by decide⟩ = 0 := by
      simpa using congr_fun hzero
        (⟨0, by decide⟩ : {j : Fin 3 // j ≠ exampleE})
    simp [normalizedRow, exampleL, exampleE, Matrix.of_apply] at hval
  exact ⟨h₁, h₂, h₃, h₄, h₅⟩

end Production
end LeanMarx
