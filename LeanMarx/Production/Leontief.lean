import Mathlib

/-!
# Open Leontief production: greatest price and the one-valuation diagnostic

For an open Leontief production table with use matrix `A`, net-output operator
`M = I - A`, and labour input `l`, the greatest feasible price is
`p* = (Mᵀ)⁻¹ l`. When a nonnegative two-sided inverse `G` of `Mᵀ` is supplied,
`p* = G *ᵥ l` is feasible and dominates every feasible price, and the labour
cost `C(d)` of meeting nonnegative demand `d` equals `p* ⬝ᵥ d`, attained by the
plan `x* = Gᵀ *ᵥ d`.

For a compact nonempty price set `P`, the support function `C(d) = support P d`
has coordinate values `uᵢ = C(eᵢ)` (`supportVector P`). The one-valuation
diagnostic identifies three conditions: `u ∈ P`, additivity of `C` on the unit
bundle `C(1) = ∑ᵢ C(eᵢ)`, and the single linear valuation `C(d) = u ⬝ᵥ d` for
all nonnegative demands.
-/

open Matrix

namespace LeanMarx.Leontief

def VecNonneg {ι : Type*} (v : ι → ℝ) : Prop := ∀ i, 0 ≤ v i

def MatrixNonneg {ι : Type*} (M : Matrix ι ι ℝ) : Prop := ∀ i j, 0 ≤ M i j

def leontiefNet {ι : Type*} [Fintype ι] [DecidableEq ι]
    (A : Matrix ι ι ℝ) : Matrix ι ι ℝ :=
  1 - A

def IsNonnegativeInverse {ι : Type*} [Fintype ι] [DecidableEq ι]
    (M G : Matrix ι ι ℝ) : Prop :=
  M * G = 1 ∧ G * M = 1 ∧ MatrixNonneg G

def feasiblePrice {ι : Type*} [Fintype ι] [DecidableEq ι]
    (A : Matrix ι ι ℝ) (l p : ι → ℝ) : Prop :=
  VecNonneg p ∧ (leontiefNet A)ᵀ *ᵥ p ≤ l

def greatestFeasiblePrice {ι : Type*} [Fintype ι] [DecidableEq ι]
    (A : Matrix ι ι ℝ) (l pstar : ι → ℝ) : Prop :=
  feasiblePrice A l pstar ∧ ∀ p, feasiblePrice A l p → p ≤ pstar

noncomputable def leontiefCost {ι : Type*} [Fintype ι] [DecidableEq ι]
    (A : Matrix ι ι ℝ) (l d : ι → ℝ) : ℝ :=
  sInf {t : ℝ | ∃ x : ι → ℝ,
    VecNonneg x ∧ d ≤ leontiefNet A *ᵥ x ∧ l ⬝ᵥ x = t}

noncomputable def support {ι : Type*} [Fintype ι]
    (P : Set (ι → ℝ)) (d : ι → ℝ) : ℝ :=
  sSup ((fun p => p ⬝ᵥ d) '' P)

noncomputable def supportVector {ι : Type*} [Fintype ι] [DecidableEq ι]
    (P : Set (ι → ℝ)) : ι → ℝ :=
  fun i => support P (Pi.single i (1 : ℝ))

private lemma mulVec_nonneg {ι : Type*} [Fintype ι] [DecidableEq ι]
    {M : Matrix ι ι ℝ} {x : ι → ℝ}
    (hM : MatrixNonneg M) (hx : VecNonneg x) : VecNonneg (M *ᵥ x) := by
  intro i
  simp only [Matrix.mulVec, dotProduct]
  exact Finset.sum_nonneg fun j _ => mul_nonneg (hM i j) (hx j)

private lemma mulVec_mono {ι : Type*} [Fintype ι] [DecidableEq ι]
    {M : Matrix ι ι ℝ} {x y : ι → ℝ}
    (hM : MatrixNonneg M) (hxy : x ≤ y) : M *ᵥ x ≤ M *ᵥ y := by
  intro i
  simp only [Matrix.mulVec, dotProduct]
  apply Finset.sum_le_sum
  intro j _
  exact mul_le_mul_of_nonneg_left (hxy j) (hM i j)

private lemma dotProduct_mono_right {ι : Type*} [Fintype ι]
    {v x y : ι → ℝ} (hv : VecNonneg v) (hxy : x ≤ y) :
    v ⬝ᵥ x ≤ v ⬝ᵥ y := by
  simp only [dotProduct]
  apply Finset.sum_le_sum
  intro i _
  exact mul_le_mul_of_nonneg_left (hxy i) (hv i)

private lemma transpose_mul_eq_one {ι : Type*} [Fintype ι] [DecidableEq ι]
    {A B : Matrix ι ι ℝ} (h : A * B = 1) : Bᵀ * Aᵀ = 1 := by
  have := congrArg Matrix.transpose h
  simpa [Matrix.transpose_mul] using this

private lemma exists_max_dot
    {ι : Type*} [Fintype ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty)
    (d : ι → ℝ) :
    ∃ p ∈ P, (∀ q ∈ P, q ⬝ᵥ d ≤ p ⬝ᵥ d) ∧ support P d = p ⬝ᵥ d := by
  obtain ⟨p, hpP, hmax⟩ := hP.exists_isMaxOn hne
    (by fun_prop : ContinuousOn (fun p : ι → ℝ => p ⬝ᵥ d) P)
  have hmax' : ∀ q ∈ P, q ⬝ᵥ d ≤ p ⬝ᵥ d := fun q hq => hmax hq
  refine ⟨p, hpP, hmax', ?_⟩
  unfold support
  apply le_antisymm
  · apply csSup_le
    · exact ⟨p ⬝ᵥ d, ⟨p, hpP, rfl⟩⟩
    · rintro _ ⟨q, hq, rfl⟩
      exact hmax' q hq
  · apply le_csSup
    · exact ⟨p ⬝ᵥ d, by
        rintro _ ⟨q, hq, rfl⟩
        exact hmax' q hq⟩
    · exact ⟨p, hpP, rfl⟩

private lemma support_singleton
    {ι : Type*} [Fintype ι]
    (p0 d : ι → ℝ) :
    support ({p0} : Set (ι → ℝ)) d = p0 ⬝ᵥ d := by
  unfold support
  rw [Set.image_singleton]
  exact csSup_singleton _

theorem isNonnegativeInverse_unique
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {M G₁ G₂ : Matrix ι ι ℝ}
    (h₁ : IsNonnegativeInverse M G₁) (h₂ : IsNonnegativeInverse M G₂) :
    G₁ = G₂ := by
  rcases h₁ with ⟨_, h1GM, _⟩
  rcases h₂ with ⟨h2MG, _, _⟩
  calc
    G₁ = G₁ * 1 := by simp
    _ = G₁ * (M * G₂) := by rw [h2MG]
    _ = (G₁ * M) * G₂ := (Matrix.mul_assoc G₁ M G₂).symm
    _ = 1 * G₂ := by rw [h1GM]
    _ = G₂ := by simp

theorem leontief_price_star_feasible
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {A : Matrix ι ι ℝ} {l : ι → ℝ} {G : Matrix ι ι ℝ}
    (hA : MatrixNonneg A) (hl : VecNonneg l)
    (hG : IsNonnegativeInverse (leontiefNet A)ᵀ G) :
    feasiblePrice A l (G *ᵥ l) := by
  have _ := hA
  refine ⟨mulVec_nonneg hG.2.2 hl, ?_⟩
  have hval : (leontiefNet A)ᵀ *ᵥ (G *ᵥ l) = l := by
    rw [Matrix.mulVec_mulVec, hG.1, Matrix.one_mulVec]
  exact le_of_eq hval

theorem leontief_price_le_star
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {A : Matrix ι ι ℝ} {l : ι → ℝ} {G : Matrix ι ι ℝ}
    (hA : MatrixNonneg A) (hl : VecNonneg l)
    (hG : IsNonnegativeInverse (leontiefNet A)ᵀ G)
    {p : ι → ℝ} (hp : feasiblePrice A l p) :
    p ≤ G *ᵥ l := by
  have _ := hA
  have _ := hl
  have hleft : G *ᵥ ((leontiefNet A)ᵀ *ᵥ p) = p := by
    rw [Matrix.mulVec_mulVec, hG.2.1, Matrix.one_mulVec]
  have hmono := mulVec_mono hG.2.2 hp.2
  simpa [hleft] using hmono

theorem leontief_greatest_price
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {A : Matrix ι ι ℝ} {l : ι → ℝ} {G : Matrix ι ι ℝ}
    (hA : MatrixNonneg A) (hl : VecNonneg l)
    (hG : IsNonnegativeInverse (leontiefNet A)ᵀ G) :
    greatestFeasiblePrice A l (G *ᵥ l) := by
  exact ⟨leontief_price_star_feasible hA hl hG,
    fun p hp => leontief_price_le_star hA hl hG hp⟩

theorem leontief_plan_feasible
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {A : Matrix ι ι ℝ} {G : Matrix ι ι ℝ}
    (hG : IsNonnegativeInverse (leontiefNet A)ᵀ G)
    {d : ι → ℝ} (hd : VecNonneg d) :
    VecNonneg (Gᵀ *ᵥ d) ∧ d ≤ leontiefNet A *ᵥ (Gᵀ *ᵥ d) := by
  have hGt : MatrixNonneg Gᵀ := by
    intro i j
    exact hG.2.2 j i
  have hMG : leontiefNet A * Gᵀ = 1 := transpose_mul_eq_one hG.2.1
  refine ⟨mulVec_nonneg hGt hd, ?_⟩
  have hval : leontiefNet A *ᵥ (Gᵀ *ᵥ d) = d := by
    rw [Matrix.mulVec_mulVec, hMG, Matrix.one_mulVec]
  exact le_of_eq hval.symm

theorem leontief_plan_cost
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {l : ι → ℝ} {G : Matrix ι ι ℝ} {d : ι → ℝ} :
    l ⬝ᵥ (Gᵀ *ᵥ d) = (G *ᵥ l) ⬝ᵥ d := by
  rw [Matrix.dotProduct_mulVec, Matrix.vecMul_transpose]

theorem leontief_cost_lower_bound
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {A : Matrix ι ι ℝ} {l : ι → ℝ} {G : Matrix ι ι ℝ}
    (hA : MatrixNonneg A) (hl : VecNonneg l)
    (hG : IsNonnegativeInverse (leontiefNet A)ᵀ G)
    {d x : ι → ℝ} (hx : VecNonneg x)
    (hMx : d ≤ leontiefNet A *ᵥ x) :
    (G *ᵥ l) ⬝ᵥ d ≤ l ⬝ᵥ x := by
  have _ := hA
  have _ := hx
  have hv : VecNonneg (G *ᵥ l) := mulVec_nonneg hG.2.2 hl
  have hdot : (G *ᵥ l) ⬝ᵥ d ≤ (G *ᵥ l) ⬝ᵥ (leontiefNet A *ᵥ x) :=
    dotProduct_mono_right hv hMx
  have hvec : (G *ᵥ l) ᵥ* leontiefNet A = (leontiefNet A)ᵀ *ᵥ (G *ᵥ l) :=
    (Matrix.mulVec_transpose (leontiefNet A) (G *ᵥ l)).symm
  have heq : (G *ᵥ l) ⬝ᵥ (leontiefNet A *ᵥ x) = l ⬝ᵥ x := by
    rw [Matrix.dotProduct_mulVec, hvec, Matrix.mulVec_mulVec, hG.1, Matrix.one_mulVec]
  exact le_trans hdot (le_of_eq heq)

theorem leontief_optimal_plan
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {A : Matrix ι ι ℝ} {l : ι → ℝ} {G : Matrix ι ι ℝ}
    (hA : MatrixNonneg A) (hl : VecNonneg l)
    (hG : IsNonnegativeInverse (leontiefNet A)ᵀ G)
    {d : ι → ℝ} (hd : VecNonneg d) :
    VecNonneg (Gᵀ *ᵥ d) ∧
    d ≤ leontiefNet A *ᵥ (Gᵀ *ᵥ d) ∧
    l ⬝ᵥ (Gᵀ *ᵥ d) = (G *ᵥ l) ⬝ᵥ d ∧
    ∀ x : ι → ℝ, VecNonneg x → d ≤ leontiefNet A *ᵥ x →
      (G *ᵥ l) ⬝ᵥ d ≤ l ⬝ᵥ x := by
  obtain ⟨hx0, hdMx⟩ := leontief_plan_feasible hG hd
  refine ⟨hx0, hdMx, leontief_plan_cost, ?_⟩
  intro x hx hMx
  exact leontief_cost_lower_bound hA hl hG hx hMx

theorem leontiefCost_eq_dot
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {A : Matrix ι ι ℝ} {l : ι → ℝ} {G : Matrix ι ι ℝ}
    (hA : MatrixNonneg A) (hl : VecNonneg l)
    (hG : IsNonnegativeInverse (leontiefNet A)ᵀ G)
    {d : ι → ℝ} (hd : VecNonneg d) :
    leontiefCost A l d = (G *ᵥ l) ⬝ᵥ d := by
  obtain ⟨hx0, hdMx, hcost, hlower⟩ := leontief_optimal_plan hA hl hG hd
  unfold leontiefCost
  have hmem : (G *ᵥ l) ⬝ᵥ d ∈ {t : ℝ | ∃ x : ι → ℝ,
      VecNonneg x ∧ d ≤ leontiefNet A *ᵥ x ∧ l ⬝ᵥ x = t} :=
    ⟨Gᵀ *ᵥ d, hx0, hdMx, hcost⟩
  have hne : ({t : ℝ | ∃ x : ι → ℝ,
      VecNonneg x ∧ d ≤ leontiefNet A *ᵥ x ∧ l ⬝ᵥ x = t} : Set ℝ).Nonempty :=
    ⟨_, hmem⟩
  have hbdd : BddBelow {t : ℝ | ∃ x : ι → ℝ,
      VecNonneg x ∧ d ≤ leontiefNet A *ᵥ x ∧ l ⬝ᵥ x = t} := by
    refine ⟨(G *ᵥ l) ⬝ᵥ d, ?_⟩
    rintro t ⟨x, hx, hMx, rfl⟩
    exact hlower x hx hMx
  apply le_antisymm
  · exact csInf_le hbdd hmem
  · exact le_csInf hne fun t ht => by
      rcases ht with ⟨x, hx, hMx, hlx⟩
      rw [← hlx]
      exact hlower x hx hMx

theorem support_attained
    {ι : Type*} [Fintype ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty)
    (d : ι → ℝ) :
    ∃ p ∈ P, support P d = p ⬝ᵥ d := by
  obtain ⟨p, hp, _, hEq⟩ := exists_max_dot hP hne d
  exact ⟨p, hp, hEq⟩

theorem le_support
    {ι : Type*} [Fintype ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P)
    {p : ι → ℝ} (hp : p ∈ P) (d : ι → ℝ) :
    p ⬝ᵥ d ≤ support P d := by
  have hne : P.Nonempty := ⟨p, hp⟩
  obtain ⟨q, _, hmax, hEq⟩ := exists_max_dot hP hne d
  calc
    p ⬝ᵥ d ≤ q ⬝ᵥ d := hmax p hp
    _ = support P d := hEq.symm

theorem support_le_dot_supportVector
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty)
    {d : ι → ℝ} (hd : VecNonneg d) :
    support P d ≤ supportVector P ⬝ᵥ d := by
  obtain ⟨p, hpP, _, hsup⟩ := exists_max_dot hP hne d
  have hcoord : ∀ i, p i ≤ supportVector P i := by
    intro i
    have hle := le_support hP hpP (Pi.single i (1 : ℝ))
    simpa [supportVector, dotProduct_single_one] using hle
  calc
    support P d = p ⬝ᵥ d := hsup
    _ = ∑ i, p i * d i := by simp [dotProduct]
    _ ≤ ∑ i, supportVector P i * d i := by
      apply Finset.sum_le_sum
      intro i _
      exact mul_le_mul_of_nonneg_right (hcoord i) (hd i)
    _ = supportVector P ⬝ᵥ d := by simp [dotProduct]

theorem support_eq_dot_of_mem
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty)
    (hmem : supportVector P ∈ P) {d : ι → ℝ} (hd : VecNonneg d) :
    support P d = supportVector P ⬝ᵥ d := by
  exact le_antisymm (support_le_dot_supportVector hP hne hd)
    (le_support hP hmem d)

theorem supportVector_mem_of_support_sum_eq
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty)
    (hsum : support P (fun _ : ι => (1 : ℝ)) =
        ∑ i, support P (Pi.single i (1 : ℝ))) :
    supportVector P ∈ P := by
  obtain ⟨p, hpP, _, hsup⟩ :=
    exists_max_dot hP hne (fun _ : ι => (1 : ℝ))
  have hcoord : ∀ i, p i ≤ supportVector P i := by
    intro i
    have hle := le_support hP hpP (Pi.single i (1 : ℝ))
    simpa [supportVector, dotProduct_single_one] using hle
  have hsum1 : ∑ i, p i = ∑ i, supportVector P i := by
    calc
      ∑ i, p i = p ⬝ᵥ (fun _ : ι => (1 : ℝ)) := by simp [dotProduct]
      _ = support P (fun _ : ι => (1 : ℝ)) := hsup.symm
      _ = ∑ i, supportVector P i := by simpa [supportVector] using hsum
  have hsum_univ :
      ∑ i ∈ (Finset.univ : Finset ι), p i =
        ∑ i ∈ (Finset.univ : Finset ι), supportVector P i := by
    simpa using hsum1
  have hpeq : p = supportVector P := by
    funext i
    have hall := (Finset.sum_eq_sum_iff_of_le (s := Finset.univ)
      (f := fun i => p i) (g := fun i => supportVector P i)
      (fun i _ => hcoord i)).mp hsum_univ
    exact hall i (Finset.mem_univ i)
  rw [← hpeq]
  exact hpP

theorem supportVector_mem_iff_support_sum_eq
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) :
    supportVector P ∈ P ↔
      support P (fun _ : ι => (1 : ℝ)) =
        ∑ i, support P (Pi.single i (1 : ℝ)) := by
  constructor
  · intro hmem
    have h := support_eq_dot_of_mem hP hne hmem
      (d := fun _ : ι => (1 : ℝ)) (by intro i; norm_num)
    simpa [supportVector, dotProduct] using h
  · exact supportVector_mem_of_support_sum_eq hP hne

theorem support_sum_eq_iff_forall_support_eq_dot
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) :
    (support P (fun _ : ι => (1 : ℝ)) =
        ∑ i, support P (Pi.single i (1 : ℝ))) ↔
      ∀ d : ι → ℝ, VecNonneg d →
        support P d = supportVector P ⬝ᵥ d := by
  constructor
  · intro hsum d hd
    have hmem := supportVector_mem_of_support_sum_eq hP hne hsum
    exact support_eq_dot_of_mem hP hne hmem hd
  · intro hall
    have h := hall (fun _ : ι => (1 : ℝ)) (by intro i; norm_num)
    simpa [supportVector, dotProduct] using h

theorem one_valuation_diagnostic
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) :
    (supportVector P ∈ P ↔
      support P (fun _ : ι => (1 : ℝ)) =
        ∑ i, support P (Pi.single i (1 : ℝ))) ∧
    (support P (fun _ : ι => (1 : ℝ)) =
        ∑ i, support P (Pi.single i (1 : ℝ)) ↔
      ∀ d : ι → ℝ, VecNonneg d →
        support P d = supportVector P ⬝ᵥ d) := by
  exact ⟨supportVector_mem_iff_support_sum_eq hP hne,
    support_sum_eq_iff_forall_support_eq_dot hP hne⟩

theorem twoGood_witness :
    ∃ (A : Matrix (Fin 2) (Fin 2) ℝ) (l : Fin 2 → ℝ)
      (G : Matrix (Fin 2) (Fin 2) ℝ),
      MatrixNonneg A ∧ VecNonneg l ∧
      IsNonnegativeInverse (leontiefNet A)ᵀ G ∧
      greatestFeasiblePrice A l (G *ᵥ l) ∧
      G *ᵥ l = (fun _ : Fin 2 => (2 : ℝ)) := by
  let A : Matrix (Fin 2) (Fin 2) ℝ := fun _ _ => (1 / 4 : ℝ)
  let l : Fin 2 → ℝ := fun _ => (1 : ℝ)
  let G : Matrix (Fin 2) (Fin 2) ℝ :=
    fun i j => if i = j then (3 / 2 : ℝ) else (1 / 2 : ℝ)
  have hA : MatrixNonneg A := by
    intro i j
    dsimp [A]
    norm_num
  have hl : VecNonneg l := by
    intro i
    dsimp [l]
    norm_num
  have hG : IsNonnegativeInverse (leontiefNet A)ᵀ G := by
    refine ⟨?_, ?_, ?_⟩
    · ext i j
      fin_cases i <;> fin_cases j <;>
        simp only [Matrix.mul_apply, Matrix.transpose_apply, leontiefNet,
          Matrix.sub_apply, Matrix.one_apply, Fin.sum_univ_two]
      all_goals (simp [A, G]; norm_num)
    · ext i j
      fin_cases i <;> fin_cases j <;>
        simp only [Matrix.mul_apply, Matrix.transpose_apply, leontiefNet,
          Matrix.sub_apply, Matrix.one_apply, Fin.sum_univ_two]
      all_goals (simp [A, G]; norm_num)
    · intro i j
      dsimp [G]
      split_ifs <;> norm_num
  have hGstar : G *ᵥ l = (fun _ : Fin 2 => (2 : ℝ)) := by
    ext i
    fin_cases i <;>
      simp [G, l, Matrix.mulVec, dotProduct, Fin.sum_univ_two] <;> norm_num
  refine ⟨A, l, G, hA, hl, hG, leontief_greatest_price hA hl hG, hGstar⟩

theorem one_valuation_witness :
    ∃ P : Set (Fin 2 → ℝ),
      IsCompact P ∧ P.Nonempty ∧
      supportVector P = (fun _ : Fin 2 => (1 : ℝ)) ∧
      (supportVector P ∈ P ↔
        support P (fun _ : Fin 2 => (1 : ℝ)) =
          ∑ i, support P (Pi.single i (1 : ℝ))) ∧
      (support P (fun _ : Fin 2 => (1 : ℝ)) =
          ∑ i, support P (Pi.single i (1 : ℝ)) ↔
        ∀ d : Fin 2 → ℝ, VecNonneg d →
          support P d = supportVector P ⬝ᵥ d) := by
  let P : Set (Fin 2 → ℝ) := {fun _ : Fin 2 => (1 : ℝ)}
  have hP : IsCompact P := by
    dsimp [P]
    exact isCompact_singleton
  have hne : P.Nonempty := by
    dsimp [P]
    exact ⟨fun _ : Fin 2 => (1 : ℝ), rfl⟩
  have hsv : supportVector P = (fun _ : Fin 2 => (1 : ℝ)) := by
    funext i
    change support ({fun _ : Fin 2 => (1 : ℝ)} : Set (Fin 2 → ℝ))
      (Pi.single i (1 : ℝ)) = (1 : ℝ)
    rw [support_singleton, dotProduct_single_one]
  exact ⟨P, hP, hne, hsv, one_valuation_diagnostic hP hne⟩

end LeanMarx.Leontief
