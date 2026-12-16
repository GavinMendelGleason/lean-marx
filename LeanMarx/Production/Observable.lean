import Mathlib
import LeanMarx.Production.Basic
import LeanMarx.Production.Leontief
import LeanMarx.Production.SharpExample

open Matrix

namespace LeanMarx
namespace Production

/-- The downward closure of a price set: nonnegative prices dominated by a price in `P`. -/
def downwardClosure {n : ℕ} (P : Set (Fin n → ℝ)) : Set (Fin n → ℝ) :=
  {q | 0 ≤ q ∧ ∃ p ∈ P, q ≤ p}

/-- The set of nonnegative prices satisfying every nonnegative demand inequality. -/
def observableSet {n : ℕ} (P : Set (Fin n → ℝ)) : Set (Fin n → ℝ) :=
  {q | 0 ≤ q ∧ ∀ d : Fin n → ℝ, 0 ≤ d → q ⬝ᵥ d ≤ LeanMarx.Leontief.support P d}

/-- The unit square `[0,1]^2` as a set of price vectors. -/
def unitSquare2 : Set (Fin 2 → ℝ) :=
  {p | ∀ i : Fin 2, 0 ≤ p i ∧ p i ≤ 1}

/-- The unit-labour Leontief model: net output `I`, labour `1` per activity. -/
def unitModel (n : ℕ) : ProductionModel n n where
  A := (0 : Matrix (Fin n) (Fin n) ℝ)
  B := (1 : Matrix (Fin n) (Fin n) ℝ)
  labour := fun _ : Fin n => (1 : ℝ)
  nonnegA := by
    intro i j
    simp
  nonnegB := by
    intro i j
    rw [Matrix.one_apply]
    split_ifs <;> norm_num
  nonnegLabour := by
    intro j
    norm_num

theorem convex_downwardClosure {n : ℕ} {P : Set (Fin n → ℝ)}
    (hconv : Convex ℝ P) :
    Convex ℝ (downwardClosure P) := by
  intro q₁ hq₁ q₂ hq₂ a b ha hb hab
  rcases hq₁ with ⟨hq₁0, p₁, hp₁, hq₁p₁⟩
  rcases hq₂ with ⟨hq₂0, p₂, hp₂, hq₂p₂⟩
  refine ⟨?_, a • p₁ + b • p₂, hconv hp₁ hp₂ ha hb hab, ?_⟩
  · intro i
    exact add_nonneg (mul_nonneg ha (hq₁0 i)) (mul_nonneg hb (hq₂0 i))
  · intro i
    exact add_le_add (mul_le_mul_of_nonneg_left (hq₁p₁ i) ha)
      (mul_le_mul_of_nonneg_left (hq₂p₂ i) hb)

theorem isCompact_downwardClosure {n : ℕ} {P : Set (Fin n → ℝ)}
    (hP : IsCompact P) (hnonneg : ∀ p ∈ P, 0 ≤ p) :
    IsCompact (downwardClosure P) := by
  let φ : (Fin n → ℝ) × (Fin n → ℝ) → (Fin n → ℝ) :=
    fun x i => x.1 i * x.2 i
  have hφ : Continuous φ := by
    apply continuous_pi
    intro i
    exact ((continuous_apply i).comp continuous_fst).mul
      ((continuous_apply i).comp continuous_snd)
  have hS : IsCompact (P ×ˢ Set.Icc (0 : Fin n → ℝ) 1) :=
    hP.prod isCompact_Icc
  have himg : IsCompact (φ '' (P ×ˢ Set.Icc (0 : Fin n → ℝ) 1)) :=
    hS.image hφ
  have heq : downwardClosure P = φ '' (P ×ˢ Set.Icc (0 : Fin n → ℝ) 1) := by
    ext q
    constructor
    · intro hq
      rcases hq with ⟨hq0, p, hpP, hqp⟩
      let t : Fin n → ℝ := fun i => if p i = 0 then 0 else q i / p i
      refine ⟨(p, t), ⟨hpP, ?_⟩, ?_⟩
      · rw [Set.mem_Icc]
        constructor
        · intro i
          change (0 : ℝ) ≤ t i
          by_cases hpi : p i = 0
          · simp [t, hpi]
          · have hppos : 0 < p i := lt_of_le_of_ne (hnonneg p hpP i) (Ne.symm hpi)
            have hti : t i = q i / p i := by simp [t, hpi]
            rw [hti]
            exact div_nonneg (hq0 i) (le_of_lt hppos)
        · intro i
          change t i ≤ (1 : ℝ)
          by_cases hpi : p i = 0
          · simp [t, hpi]
          · have hppos : 0 < p i := lt_of_le_of_ne (hnonneg p hpP i) (Ne.symm hpi)
            have hti : t i = q i / p i := by simp [t, hpi]
            rw [hti]
            exact (div_le_one hppos).mpr (hqp i)
      · funext i
        change p i * t i = q i
        by_cases hpi : p i = 0
        · have hti : t i = 0 := by simp [t, hpi]
          have hqi : q i = 0 :=
            le_antisymm (by simpa [hpi] using hqp i) (hq0 i)
          rw [hti, hqi]
          simp
        · have hti : t i = q i / p i := by simp [t, hpi]
          rw [hti, div_eq_mul_inv]
          calc
            p i * (q i * (p i)⁻¹) = (p i * (p i)⁻¹) * q i := by ring
            _ = q i := by rw [mul_inv_cancel₀ hpi, one_mul]
    · rintro ⟨⟨p, t⟩, ⟨hpP, ht⟩, hx⟩
      rw [Set.mem_Icc] at ht
      have hqi : ∀ i : Fin n, q i = p i * t i := fun i => by
        simpa [φ] using (congrFun hx i).symm
      refine ⟨?_, p, hpP, ?_⟩
      · intro i
        rw [hqi i]
        exact mul_nonneg (hnonneg p hpP i) (ht.1 i)
      · intro i
        rw [hqi i]
        calc
          p i * t i ≤ p i * 1 :=
            mul_le_mul_of_nonneg_left (ht.2 i) (hnonneg p hpP i)
          _ = p i := mul_one _
  rw [heq]
  exact himg

theorem zero_mem_downwardClosure {n : ℕ} {P : Set (Fin n → ℝ)}
    (hne : P.Nonempty) (hnonneg : ∀ p ∈ P, 0 ≤ p) :
    (0 : Fin n → ℝ) ∈ downwardClosure P := by
  obtain ⟨p, hp⟩ := hne
  exact ⟨le_rfl, p, hp, hnonneg p hp⟩

theorem exists_separating_normal {n : ℕ} {P : Set (Fin n → ℝ)}
    (hP : IsCompact P) (hne : P.Nonempty) (hconv : Convex ℝ P)
    (hnonneg : ∀ p ∈ P, 0 ≤ p) {q : Fin n → ℝ}
    (hq0 : 0 ≤ q) (hq : q ∉ downwardClosure P) :
    ∃ d : Fin n → ℝ, 0 ≤ d ∧
      LeanMarx.Leontief.support P d < q ⬝ᵥ d := by
  have hKconv : Convex ℝ (downwardClosure P) := convex_downwardClosure hconv
  have hKcompact : IsCompact (downwardClosure P) :=
    isCompact_downwardClosure hP hnonneg
  have hKclosed : IsClosed (downwardClosure P) := hKcompact.isClosed
  obtain ⟨f, u, hKf, hfq⟩ :=
    geometric_hahn_banach_closed_point hKconv hKclosed hq
  let d : Fin n → ℝ := fun i => f (Pi.single i (1 : ℝ))
  have hrepr : ∀ p : Fin n → ℝ,
      p = ∑ i : Fin n, p i • (Pi.single i (1 : ℝ) : Fin n → ℝ) := by
    intro p
    ext j
    symm
    rw [Finset.sum_apply]
    trans (∑ i : Fin n, if j = i then p i else 0)
    · apply Finset.sum_congr rfl
      intro i _
      rw [Pi.smul_apply, Pi.single_apply, smul_eq_mul]
      split_ifs <;> simp
    · rw [Finset.sum_ite_eq]
      simp
  have hdot : ∀ p : Fin n → ℝ, f p = p ⬝ᵥ d := by
    intro p
    calc
      f p = f (∑ i : Fin n, p i • (Pi.single i (1 : ℝ) : Fin n → ℝ)) :=
        congrArg f (hrepr p)
      _ = ∑ i : Fin n, f (p i • (Pi.single i (1 : ℝ) : Fin n → ℝ)) :=
        map_sum f (fun i : Fin n => p i • (Pi.single i (1 : ℝ) : Fin n → ℝ))
          Finset.univ
      _ = ∑ i : Fin n, p i * f (Pi.single i (1 : ℝ)) := by
        apply Finset.sum_congr rfl
        intro i _
        simp only [ContinuousLinearMap.map_smul, smul_eq_mul]
      _ = p ⬝ᵥ d := by
        simp [dotProduct, d]
  have hKle : ∀ k ∈ downwardClosure P, k ⬝ᵥ d < q ⬝ᵥ d := by
    intro k hk
    rw [← hdot k, ← hdot q]
    exact (hKf k hk).trans hfq
  let d' : Fin n → ℝ := fun i => max (d i) 0
  have hd'0 : 0 ≤ d' := fun i => le_max_right (d i) 0
  have hzero : ∀ k ∈ downwardClosure P, k ⬝ᵥ d' < q ⬝ᵥ d' := by
    intro k hk
    rcases hk with ⟨hk0, p, hpP, hkp⟩
    let z : Fin n → ℝ := fun i => if d i < 0 then 0 else k i
    have hz0 : 0 ≤ z := by
      intro i
      by_cases hneg : d i < 0
      · have hzi : z i = 0 := by simp [z, hneg]
        rw [hzi]
        exact le_rfl
      · have hzi : z i = k i := by simp [z, hneg]
        rw [hzi]
        exact hk0 i
    have hzp : z ≤ p := by
      intro i
      by_cases hneg : d i < 0
      · have hzi : z i = 0 := by simp [z, hneg]
        rw [hzi]
        exact hnonneg p hpP i
      · have hzi : z i = k i := by simp [z, hneg]
        rw [hzi]
        exact hkp i
    have hzK : z ∈ downwardClosure P := ⟨hz0, p, hpP, hzp⟩
    have hzd : k ⬝ᵥ d' = z ⬝ᵥ d := by
      simp only [dotProduct]
      apply Finset.sum_congr rfl
      intro i _
      by_cases hneg : d i < 0
      · have hle : d i ≤ 0 := le_of_lt hneg
        have hmax : d' i = 0 := max_eq_right hle
        have hzi : z i = 0 := by simp [z, hneg]
        simp [hmax, hzi]
      · have hle : 0 ≤ d i := le_of_not_gt hneg
        have hmax : d' i = d i := max_eq_left hle
        have hzi : z i = k i := by simp [z, hneg]
        simp [hmax, hzi]
    have h1 : k ⬝ᵥ d' < q ⬝ᵥ d := by
      rw [hzd]
      exact hKle z hzK
    have h2 : q ⬝ᵥ d ≤ q ⬝ᵥ d' := by
      simp only [dotProduct]
      apply Finset.sum_le_sum
      intro i _
      exact mul_le_mul_of_nonneg_left (le_max_left (d i) 0) (hq0 i)
    exact lt_of_lt_of_le h1 h2
  obtain ⟨pstar, hppstar, hsupport⟩ :=
    LeanMarx.Leontief.support_attained hP hne d'
  have hpstarK : pstar ∈ downwardClosure P :=
    ⟨hnonneg pstar hppstar, pstar, hppstar, le_rfl⟩
  refine ⟨d', hd'0, ?_⟩
  rw [hsupport]
  exact hzero pstar hpstarK

theorem downwardClosure_eq_observableSet {n : ℕ} {P : Set (Fin n → ℝ)}
    (hP : IsCompact P) (hne : P.Nonempty) (hconv : Convex ℝ P)
    (hnonneg : ∀ p ∈ P, 0 ≤ p) :
    downwardClosure P = observableSet P := by
  ext q
  constructor
  · intro hq
    rcases hq with ⟨hq0, p, hpP, hqp⟩
    refine ⟨hq0, ?_⟩
    intro d hd
    have htail := LeanMarx.Leontief.le_support hP hpP d
    have hdot : q ⬝ᵥ d ≤ p ⬝ᵥ d := by
      simp only [dotProduct]
      exact Finset.sum_le_sum fun i _ =>
        mul_le_mul_of_nonneg_right (hqp i) (hd i)
    exact hdot.trans htail
  · intro hq
    by_contra hqnot
    obtain ⟨d, hd0, hlt⟩ :=
      exists_separating_normal hP hne hconv hnonneg hq.1 hqnot
    exact not_lt_of_ge (hq.2 d hd0) hlt

theorem convex_P {n m : ℕ} (E : ProductionModel n m) :
    Convex ℝ E.P := by
  intro p hp q hq a b ha hb hab
  rw [ProductionModel.mem_P] at hp hq ⊢
  refine ⟨?_, ?_⟩
  · intro i
    have hp0 : 0 ≤ p i := hp.1 i
    have hq0 : 0 ≤ q i := hq.1 i
    have hcoord : (a • p + b • q) i = a * p i + b * q i := by
      simp [Pi.add_apply, Pi.smul_apply, smul_eq_mul]
    rw [hcoord]
    exact add_nonneg (mul_nonneg ha hp0) (mul_nonneg hb hq0)
  · have hmul : E.M.transpose *ᵥ (a • p + b • q) =
        a • (E.M.transpose *ᵥ p) + b • (E.M.transpose *ᵥ q) := by
      rw [Matrix.mulVec_add, Matrix.mulVec_smul, Matrix.mulVec_smul]
    rw [hmul]
    intro j
    have hpsum : (a • (E.M.transpose *ᵥ p) + b • (E.M.transpose *ᵥ q)) j =
        a * (E.M.transpose *ᵥ p) j + b * (E.M.transpose *ᵥ q) j := by
      simp [Pi.add_apply, Pi.smul_apply, smul_eq_mul]
    rw [hpsum]
    calc
      a * (E.M.transpose *ᵥ p) j + b * (E.M.transpose *ᵥ q) j
          ≤ a * E.labour j + b * E.labour j :=
        add_le_add (mul_le_mul_of_nonneg_left (hp.2 j) ha)
          (mul_le_mul_of_nonneg_left (hq.2 j) hb)
      _ = E.labour j := by rw [← add_mul, hab, one_mul]

theorem compact_P_of_bounded {n m : ℕ} (E : ProductionModel n m)
    (hbdd : Bornology.IsBounded E.P) :
    IsCompact E.P := by
  have hclosed0 : IsClosed {p : Fin n → ℝ | 0 ≤ p} := by
    have h : IsClosed (⋂ i : Fin n, {p : Fin n → ℝ | 0 ≤ p i}) :=
      isClosed_iInter fun i =>
        isClosed_le (f := fun _ : Fin n → ℝ => (0 : ℝ))
          (g := fun p : Fin n → ℝ => p i) continuous_const (continuous_apply i)
    convert h using 1
    ext p
    simp [Pi.le_def]
  have hclosed1 : IsClosed {p : Fin n → ℝ | E.M.transpose *ᵥ p ≤ E.labour} := by
    have hmul : Continuous fun p : Fin n → ℝ => E.M.transpose *ᵥ p := by
      exact LinearMap.continuous_of_finiteDimensional (Matrix.mulVecLin E.M.transpose)
    have h : IsClosed
        (⋂ j : Fin m, {p : Fin n → ℝ | (E.M.transpose *ᵥ p) j ≤ E.labour j}) :=
      isClosed_iInter fun j =>
        isClosed_le (f := fun p : Fin n → ℝ => (E.M.transpose *ᵥ p) j)
          (g := fun _ : Fin n → ℝ => E.labour j)
          ((continuous_apply j).comp hmul) continuous_const
    convert h using 1
    ext p
    simp [Pi.le_def]
  have hclosed : IsClosed E.P := by
    have hset : E.P = {p : Fin n → ℝ | 0 ≤ p} ∩
        {p : Fin n → ℝ | E.M.transpose *ᵥ p ≤ E.labour} := by
      ext p
      simp [ProductionModel.P, ProductionModel.AdmissiblePrice]
    rw [hset]
    exact hclosed0.inter hclosed1
  exact Metric.isCompact_of_isClosed_isBounded hclosed hbdd

theorem P_downwardClosure_eq_observableSet {n m : ℕ}
    (E : ProductionModel n m) (hbdd : Bornology.IsBounded E.P) :
    downwardClosure E.P = observableSet E.P := by
  exact downwardClosure_eq_observableSet (P := E.P)
    (compact_P_of_bounded E hbdd)
    ⟨0, ProductionModel.zero_mem_P E⟩
    (convex_P E)
    (fun p hp => ((ProductionModel.mem_P E p).mp hp).1)

theorem cappedCube_witness (n k : ℕ) :
    IsCompact (cappedCube n k) ∧
    (cappedCube n k).Nonempty ∧
    Convex ℝ (cappedCube n k) ∧
    (∀ p ∈ cappedCube n k, 0 ≤ p) ∧
    downwardClosure (cappedCube n k) = observableSet (cappedCube n k) := by
  have hsub : cappedCube n k ⊆ Set.Icc (0 : Fin n → ℝ) 1 := by
    intro p hp
    rw [Set.mem_Icc]
    exact ⟨hp.1, hp.2.1⟩
  have hclosed0 : IsClosed {p : Fin n → ℝ | ∀ i : Fin n, 0 ≤ p i} := by
    have h : IsClosed (⋂ i : Fin n, {p : Fin n → ℝ | 0 ≤ p i}) :=
      isClosed_iInter fun i =>
        isClosed_le (f := fun _ : Fin n → ℝ => (0 : ℝ))
          (g := fun p : Fin n → ℝ => p i) continuous_const (continuous_apply i)
    convert h using 1
    ext p
    simp
  have hclosed1 : IsClosed {p : Fin n → ℝ | ∀ i : Fin n, p i ≤ (1 : ℝ)} := by
    have h : IsClosed (⋂ i : Fin n, {p : Fin n → ℝ | p i ≤ (1 : ℝ)}) :=
      isClosed_iInter fun i =>
        isClosed_le (f := fun p : Fin n → ℝ => p i)
          (g := fun _ : Fin n → ℝ => (1 : ℝ))
          (continuous_apply i) continuous_const
    convert h using 1
    ext p
    simp
  have hclosed2 : IsClosed {p : Fin n → ℝ | ∑ i : Fin n, p i ≤ (k : ℝ)} := by
    let L : (Fin n → ℝ) →ₗ[ℝ] ℝ :=
      { toFun := fun p => ∑ i : Fin n, p i
        map_add' := by
          intro p q
          simp [Finset.sum_add_distrib]
        map_smul' := by
          intro c p
          simp [Finset.mul_sum, smul_eq_mul] }
    have hL : Continuous L := LinearMap.continuous_of_finiteDimensional L
    simpa [L] using
      isClosed_le (f := L) (g := fun _ : Fin n → ℝ => (k : ℝ))
        hL continuous_const
  have hclosed : IsClosed (cappedCube n k) := by
    have hset : cappedCube n k =
        {p : Fin n → ℝ | ∀ i : Fin n, 0 ≤ p i} ∩
          ({p : Fin n → ℝ | ∀ i : Fin n, p i ≤ (1 : ℝ)} ∩
            {p : Fin n → ℝ | ∑ i : Fin n, p i ≤ (k : ℝ)}) := by
      ext p
      simp [cappedCube]
    rw [hset]
    exact hclosed0.inter (hclosed1.inter hclosed2)
  have hcompact : IsCompact (cappedCube n k) :=
    isCompact_Icc.of_isClosed_subset hclosed hsub
  have hnonempty : (cappedCube n k).Nonempty :=
    ⟨0, zero_mem_cappedCube n k⟩
  have hnonneg : ∀ p ∈ cappedCube n k, 0 ≤ p :=
    fun p hp => hp.1
  have hconvex : Convex ℝ (cappedCube n k) := by
    intro p hp q hq a b ha hb hab
    refine ⟨?_, ?_, ?_⟩
    · intro i
      have hp0 : 0 ≤ p i := hp.1 i
      have hq0 : 0 ≤ q i := hq.1 i
      have hcoord : (a • p + b • q) i = a * p i + b * q i := by
        simp [Pi.add_apply, Pi.smul_apply, smul_eq_mul]
      rw [hcoord]
      exact add_nonneg (mul_nonneg ha hp0) (mul_nonneg hb hq0)
    · intro i
      have hp1 : p i ≤ 1 := hp.2.1 i
      have hq1 : q i ≤ 1 := hq.2.1 i
      have hcoord : (a • p + b • q) i = a * p i + b * q i := by
        simp [Pi.add_apply, Pi.smul_apply, smul_eq_mul]
      rw [hcoord]
      calc
        a * p i + b * q i ≤ a * 1 + b * 1 :=
          add_le_add (mul_le_mul_of_nonneg_left hp1 ha)
            (mul_le_mul_of_nonneg_left hq1 hb)
        _ = 1 := by rw [mul_one, mul_one, hab]
    · have hsum : ∑ i : Fin n, (a • p + b • q) i =
          a * (∑ i : Fin n, p i) + b * (∑ i : Fin n, q i) := by
        rw [Finset.mul_sum, Finset.mul_sum, ← Finset.sum_add_distrib]
        apply Finset.sum_congr rfl
        intro i _
        simp [Pi.add_apply, Pi.smul_apply, smul_eq_mul]
      rw [hsum]
      calc
        a * (∑ i : Fin n, p i) + b * (∑ i : Fin n, q i)
            ≤ a * (k : ℝ) + b * (k : ℝ) :=
          add_le_add (mul_le_mul_of_nonneg_left hp.2.2 ha)
            (mul_le_mul_of_nonneg_left hq.2.2 hb)
        _ = (k : ℝ) := by rw [← add_mul, hab, one_mul]
  have heq : downwardClosure (cappedCube n k) = observableSet (cappedCube n k) :=
    downwardClosure_eq_observableSet (P := cappedCube n k)
      hcompact hnonempty hconvex hnonneg
  exact ⟨hcompact, hnonempty, hconvex, hnonneg, heq⟩

theorem unitSquare2_witness :
    IsCompact unitSquare2 ∧
    unitSquare2.Nonempty ∧
    Convex ℝ unitSquare2 ∧
    (∀ p ∈ unitSquare2, 0 ≤ p) ∧
    unitSquare2 = (unitModel 2).P ∧
    downwardClosure unitSquare2 = observableSet unitSquare2 := by
  have hIcc : unitSquare2 = Set.Icc (0 : Fin 2 → ℝ) 1 := by
    ext p
    simp [unitSquare2, Set.mem_Icc, Pi.le_def, forall_and]
  have hcompact : IsCompact unitSquare2 := by
    rw [hIcc]
    exact isCompact_Icc
  have hnonempty : unitSquare2.Nonempty := by
    refine ⟨0, ?_⟩
    intro i
    constructor <;> norm_num
  have hconvex : Convex ℝ unitSquare2 := by
    intro p hp q hq a b ha hb hab i
    constructor
    · have hp0 : 0 ≤ p i := (hp i).1
      have hq0 : 0 ≤ q i := (hq i).1
      have hcoord : (a • p + b • q) i = a * p i + b * q i := by
        simp [Pi.add_apply, Pi.smul_apply, smul_eq_mul]
      rw [hcoord]
      exact add_nonneg (mul_nonneg ha hp0) (mul_nonneg hb hq0)
    · have hp1 : p i ≤ 1 := (hp i).2
      have hq1 : q i ≤ 1 := (hq i).2
      have hcoord : (a • p + b • q) i = a * p i + b * q i := by
        simp [Pi.add_apply, Pi.smul_apply, smul_eq_mul]
      rw [hcoord]
      calc
        a * p i + b * q i ≤ a * 1 + b * 1 :=
          add_le_add (mul_le_mul_of_nonneg_left hp1 ha)
            (mul_le_mul_of_nonneg_left hq1 hb)
        _ = 1 := by rw [mul_one, mul_one, hab]
  have hnonneg : ∀ p ∈ unitSquare2, 0 ≤ p := by
    intro p hp i
    exact (hp i).1
  have hP : unitSquare2 = (unitModel 2).P := by
    ext p
    simp [unitSquare2, ProductionModel.P, ProductionModel.AdmissiblePrice,
      ProductionModel.M, unitModel, Matrix.transpose_one, Matrix.one_mulVec,
      Pi.le_def, forall_and]
  have heq : downwardClosure unitSquare2 = observableSet unitSquare2 :=
    downwardClosure_eq_observableSet (P := unitSquare2)
      hcompact hnonempty hconvex hnonneg
  exact ⟨hcompact, hnonempty, hconvex, hnonneg, hP, heq⟩

theorem unitModel_witness (n : ℕ) :
    Bornology.IsBounded (unitModel n).P ∧
    (unitModel n).P = {p : Fin n → ℝ | ∀ i : Fin n, 0 ≤ p i ∧ p i ≤ 1} ∧
    downwardClosure (unitModel n).P = observableSet (unitModel n).P := by
  have hP : (unitModel n).P =
      {p : Fin n → ℝ | ∀ i : Fin n, 0 ≤ p i ∧ p i ≤ 1} := by
    ext p
    simp [ProductionModel.P, ProductionModel.AdmissiblePrice,
      ProductionModel.M, unitModel, Matrix.transpose_one, Matrix.one_mulVec,
      Pi.le_def, forall_and]
  have hIcc : {p : Fin n → ℝ | ∀ i : Fin n, 0 ≤ p i ∧ p i ≤ 1} =
      Set.Icc (0 : Fin n → ℝ) 1 := by
    ext p
    simp [Set.mem_Icc, Pi.le_def, forall_and]
  have hbdd : Bornology.IsBounded (unitModel n).P := by
    rw [hP, hIcc]
    exact isCompact_Icc.isBounded
  have heq : downwardClosure (unitModel n).P = observableSet (unitModel n).P :=
    P_downwardClosure_eq_observableSet (unitModel n) hbdd
  exact ⟨hbdd, hP, heq⟩

end Production
end LeanMarx
