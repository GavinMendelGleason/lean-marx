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
  sorry

/-- The matrix equation `(1 - Bᵀ) *ᵥ h = d` on the indices other than `e`. -/
theorem normalizedRow_matrix {ι : Type*} [Fintype ι] [DecidableEq ι]
    (A : Matrix ι ι ℝ) (L : Matrix ι ι ℝ) (e : ι)
    (hL : L * (1 - A) = 1) (hR : (1 - A) * L = 1)
    (hee : L e e ≠ 0) :
    (1 - (normalizedRowB A e)ᵀ) *ᵥ normalizedRow L e =
      normalizedRowD A e := by
  sorry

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
  sorry

end Production
end LeanMarx
