import Mathlib

open Matrix

/-!
# Production model and cost functions

This file fixes the finite production model and the cost-function interface used
by the production-geometry development.

The general technology is von Neumann's joint-production technology: `n` goods and
`m` activities with use matrix `A`, make matrix `B`, and net-output matrix
`M = B - A`, as used in the Koopmans-style labour cost-minimisation linear
programme. It is not the von Neumann growth model. The Leontief model is the
special case `B = I`, and the single-output choice-of-technique setting (the
non-substitution theorem) sits between them.

A demand is a vector `d : Fin n → ℝ`. The admissible-price set is
`P = {p : Fin n → ℝ | 0 ≤ p ∧ Mᵀ p ≤ ℓ}`. A cost function packages the four
properties of observed labour cost on nonnegative demands: nonnegativity,
monotonicity, subadditivity, and positive homogeneity.

The restriction `d_S = restrict d S` zeroes coordinates outside `S`, and
`support d` is the finite set of coordinates where `d` is nonzero.
-/

namespace LeanMarx
namespace Production

/-- A finite production model with `n` goods and `m` activities. -/
structure ProductionModel (n m : ℕ) where
  /-- Use matrix: commodity inputs per unit of activity. -/
  A : Matrix (Fin n) (Fin m) ℝ
  /-- Make matrix: commodity outputs per unit of activity. -/
  B : Matrix (Fin n) (Fin m) ℝ
  /-- Labour input per unit of activity. -/
  labour : Fin m → ℝ
  /-- Inputs are nonnegative. -/
  nonnegA : ∀ (i : Fin n) (j : Fin m), 0 ≤ A i j
  /-- Outputs are nonnegative. -/
  nonnegB : ∀ (i : Fin n) (j : Fin m), 0 ≤ B i j
  /-- Labour inputs are nonnegative. -/
  nonnegLabour : ∀ (j : Fin m), 0 ≤ labour j

namespace ProductionModel

/-- The net-output matrix `M = B - A`. -/
def M {n m : ℕ} (E : ProductionModel n m) : Matrix (Fin n) (Fin m) ℝ :=
  E.B - E.A

/-- A price vector is admissible when `p ≥ 0` and `Mᵀ p ≤ ℓ`. -/
def AdmissiblePrice {n m : ℕ} (E : ProductionModel n m) (p : Fin n → ℝ) : Prop :=
  0 ≤ p ∧ E.M.transpose *ᵥ p ≤ E.labour

/-- The set `P` of admissible prices. -/
def P {n m : ℕ} (E : ProductionModel n m) : Set (Fin n → ℝ) :=
  {p | E.AdmissiblePrice p}

@[simp] theorem mem_P {n m : ℕ} (E : ProductionModel n m) (p : Fin n → ℝ) :
    p ∈ E.P ↔ 0 ≤ p ∧ E.M.transpose *ᵥ p ≤ E.labour := Iff.rfl

/-- The zero price is admissible. -/
theorem zero_mem_P {n m : ℕ} (E : ProductionModel n m) :
    (0 : Fin n → ℝ) ∈ E.P := by
  rw [mem_P]
  refine ⟨le_rfl, ?_⟩
  rw [Matrix.mulVec_zero]
  intro j
  exact E.nonnegLabour j

end ProductionModel

/-- A cost function on demands `Fin n → ℝ`, with its four assumptions stated on
nonnegative demands. -/
structure CostFunction (n : ℕ) where
  /-- Observed labour cost of a demand. -/
  cost : (Fin n → ℝ) → ℝ
  /-- Cost is nonnegative on nonnegative demands. -/
  nonneg : ∀ {d : Fin n → ℝ}, 0 ≤ d → 0 ≤ cost d
  /-- Cost is monotone on nonnegative demands. -/
  mono : ∀ {d e : Fin n → ℝ}, 0 ≤ d → d ≤ e → cost d ≤ cost e
  /-- Cost is subadditive on nonnegative demands. -/
  subadd : ∀ {d e : Fin n → ℝ}, 0 ≤ d → 0 ≤ e →
    cost (d + e) ≤ cost d + cost e
  /-- Cost is positively homogeneous on nonnegative demands. -/
  homog : ∀ {d : Fin n → ℝ}, 0 ≤ d → ∀ (a : ℝ), 0 ≤ a →
    cost (a • d) = a * cost d

/-- A cost function is callable as a function on demands. -/
instance (n : ℕ) : CoeFun (CostFunction n) (fun _ => (Fin n → ℝ) → ℝ) where
  coe C := C.cost

namespace CostFunction

theorem cost_nonneg {n : ℕ} (C : CostFunction n) {d : Fin n → ℝ} (hd : 0 ≤ d) :
    0 ≤ C d :=
  C.nonneg hd

theorem cost_mono {n : ℕ} (C : CostFunction n) {d e : Fin n → ℝ} (hd : 0 ≤ d)
    (hde : d ≤ e) : C d ≤ C e :=
  C.mono hd hde

theorem cost_add_le {n : ℕ} (C : CostFunction n) {d e : Fin n → ℝ} (hd : 0 ≤ d)
    (he : 0 ≤ e) : C (d + e) ≤ C d + C e :=
  C.subadd hd he

theorem cost_smul {n : ℕ} (C : CostFunction n) {d : Fin n → ℝ} (hd : 0 ≤ d)
    {a : ℝ} (ha : 0 ≤ a) : C (a • d) = a * C d :=
  C.homog hd a ha

@[simp] theorem cost_zero {n : ℕ} (C : CostFunction n) :
    C (0 : Fin n → ℝ) = 0 := by
  have h := C.homog (d := (0 : Fin n → ℝ)) le_rfl 0 le_rfl
  simpa using h

/-- Subadditivity and positive homogeneity in Finset form: the cost of a
nonnegative weighted sum of nonnegative demands is at most the weighted sum of
costs. -/
theorem cost_sum_le {n : ℕ} {ι : Type*} (C : CostFunction n) (s : Finset ι)
    (z : ι → Fin n → ℝ) (a : ι → ℝ)
    (hz : ∀ j ∈ s, 0 ≤ z j) (ha : ∀ j ∈ s, 0 ≤ a j) :
    C (∑ j ∈ s, a j • z j) ≤ ∑ j ∈ s, a j * C (z j) := by
  classical
  induction s using Finset.induction_on with
  | empty =>
      simp [cost_zero]
  | insert x s hx ih =>
      have hzx : 0 ≤ z x := hz x (Finset.mem_insert_self x s)
      have haz : 0 ≤ a x := ha x (Finset.mem_insert_self x s)
      have hz' : ∀ j ∈ s, 0 ≤ z j := fun j hj =>
        hz j (Finset.mem_insert_of_mem hj)
      have ha' : ∀ j ∈ s, 0 ≤ a j := fun j hj =>
        ha j (Finset.mem_insert_of_mem hj)
      have hsum_nonneg : 0 ≤ ∑ j ∈ s, a j • z j :=
        Finset.sum_nonneg fun j hj =>
          smul_nonneg (ha' j hj) (hz' j hj)
      have hterm_nonneg : 0 ≤ a x • z x := smul_nonneg haz hzx
      rw [Finset.sum_insert hx, Finset.sum_insert hx]
      calc
        C (a x • z x + ∑ j ∈ s, a j • z j)
            ≤ C (a x • z x) + C (∑ j ∈ s, a j • z j) :=
              C.cost_add_le hterm_nonneg hsum_nonneg
        _ = a x * C (z x) + C (∑ j ∈ s, a j • z j) := by
              rw [C.cost_smul hzx haz]
        _ ≤ a x * C (z x) + ∑ j ∈ s, a j * C (z j) :=
              add_le_add (le_refl _) (ih hz' ha')

end CostFunction

/-- Restriction `d_S`: keep the coordinates of `d` in `S` and zero the rest. -/
def restrict {n : ℕ} (d : Fin n → ℝ) (S : Finset (Fin n)) : Fin n → ℝ :=
  fun i => if i ∈ S then d i else 0

/-- The support of a demand: the coordinates where it is nonzero. -/
noncomputable def support {n : ℕ} (d : Fin n → ℝ) : Finset (Fin n) := by
  classical
  exact Finset.univ.filter fun i => d i ≠ 0

@[simp] theorem restrict_apply {n : ℕ} (d : Fin n → ℝ) (S : Finset (Fin n))
    (i : Fin n) : restrict d S i = if i ∈ S then d i else 0 := rfl

@[simp] theorem mem_support {n : ℕ} (d : Fin n → ℝ) (i : Fin n) :
    i ∈ support d ↔ d i ≠ 0 := by
  classical
  simp [support]

theorem support_restrict_subset {n : ℕ} (d : Fin n → ℝ) (S : Finset (Fin n)) :
    support (restrict d S) ⊆ S := by
  classical
  intro i hi
  by_contra hnot
  exact (mem_support (restrict d S) i).mp hi (by simp [restrict, hnot])

theorem restrict_eq_self {n : ℕ} (d : Fin n → ℝ) (S : Finset (Fin n))
    (h : support d ⊆ S) : restrict d S = d := by
  classical
  funext i
  by_cases hi : i ∈ S
  · simp [restrict, hi]
  · have hzero : d i = 0 := by
      by_contra hd
      exact hi (h ((mem_support d i).mpr hd))
    simp [restrict, hi, hzero]

theorem restrict_nonneg {n : ℕ} {d : Fin n → ℝ} (hd : 0 ≤ d)
    (S : Finset (Fin n)) : 0 ≤ restrict d S := by
  intro i
  by_cases hi : i ∈ S
  · simpa [restrict, hi] using hd i
  · simp [restrict, hi]

theorem restrict_le_self {n : ℕ} {d : Fin n → ℝ} (hd : 0 ≤ d)
    (S : Finset (Fin n)) : restrict d S ≤ d := by
  intro i
  by_cases hi : i ∈ S
  · simp [restrict, hi]
  · simpa [restrict, hi] using hd i

/-- Economy I cost: the sum of the demanded quantities. -/
noncomputable def economyOneCost (n : ℕ) : CostFunction n where
  cost d := ∑ i : Fin n, d i
  nonneg := by
    intro d hd
    exact Finset.sum_nonneg fun i _ => hd i
  mono := by
    intro d e _ hde
    exact Finset.sum_le_sum fun i _ => hde i
  subadd := by
    intro d e _ _
    simp [Pi.add_apply, Finset.sum_add_distrib]
  homog := by
    intro d _ a _
    simp [Pi.smul_apply, smul_eq_mul, Finset.mul_sum]

@[simp] theorem economyOneCost_apply (n : ℕ) (d : Fin n → ℝ) :
    economyOneCost n d = ∑ i : Fin n, d i := rfl

/-- Economy I costs the unit demand of `n` goods at `n`. -/
@[simp] theorem economyOneCost_one (n : ℕ) :
    economyOneCost n (fun _ : Fin n => (1 : ℝ)) = (n : ℝ) := by
  simp [economyOneCost_apply]

end Production
end LeanMarx
