import Mathlib
import LeanMarx.Production.Basic
import LeanMarx.Production.Leontief
import LeanMarx.Production.SharpExample
import LeanMarx.Production.Observable
import LeanMarx.Production.AdditiveError
import LeanMarx.Production.Projections

open Matrix Set

namespace LeanMarx
namespace Production

/-- The nonnegative polyhedron cut out by upper inequalities `w i ⬝ᵥ q ≤ b i`. -/
def facetPolyhedron {n : ℕ} {ι : Type*} (w : ι → Fin n → ℝ) (b : ι → ℝ) :
    Set (Fin n → ℝ) :=
  {q | 0 ≤ q ∧ ∀ i : ι, w i ⬝ᵥ q ≤ b i}

/-- Every inequality has a nonnegative point satisfying all the others and
violating it. -/
def Irredundant {n : ℕ} {ι : Type*} (w : ι → Fin n → ℝ) (b : ι → ℝ) : Prop :=
  ∀ i : ι, ∃ q : Fin n → ℝ,
    0 ≤ q ∧ (∀ j : ι, j ≠ i → w j ⬝ᵥ q ≤ b j) ∧ b i < w i ⬝ᵥ q

/-- `facetPolyhedron w b` has nonempty interior. -/
def FullDimensional {n : ℕ} {ι : Type*} (w : ι → Fin n → ℝ) (b : ι → ℝ) : Prop :=
  (interior (facetPolyhedron w b)).Nonempty

/-- There is a strictly positive point satisfying every upper inequality strictly. -/
def HasStrictInterior {n : ℕ} {ι : Type*} (w : ι → Fin n → ℝ) (b : ι → ℝ) : Prop :=
  ∃ p : Fin n → ℝ, (∀ j, 0 < p j) ∧ ∀ i : ι, w i ⬝ᵥ p < b i

/-- Single-inequality capped-cube family: `∑ i, q i ≤ 1`. -/
def unitCapNormal (n : ℕ) : Unit → Fin n → ℝ :=
  fun _ _ => (1 : ℝ)

/-- Right-hand side for `unitCapNormal`. -/
def unitCapBound : Unit → ℝ :=
  fun _ => (1 : ℝ)

/-- Capped-cube upper normals: `none` is the sum inequality `∑ i, q i ≤ c`,
`some j` is `q j ≤ 1`. -/
def cubeFacetNormal {n : ℕ} : Option (Fin n) → Fin n → ℝ
  | none => fun _ => (1 : ℝ)
  | some j => Pi.single j (1 : ℝ)

/-- Right-hand sides for `cubeFacetNormal`. -/
def cubeFacetBound {n : ℕ} (c : ℕ) : Option (Fin n) → ℝ
  | none => (c : ℝ)
  | some _ => (1 : ℝ)

theorem support_const_one_eq_univ (n : ℕ) :
    support (fun _ : Fin n => (1 : ℝ)) = Finset.univ := by
  classical
  ext i
  simp [mem_support]

theorem convex_facetPolyhedron {n : ℕ} {ι : Type*} (w : ι → Fin n → ℝ)
    (b : ι → ℝ) : Convex ℝ (facetPolyhedron w b) := by
  intro q₁ hq₁ q₂ hq₂ a c ha hc hac
  rcases hq₁ with ⟨hq₁0, hq₁b⟩
  rcases hq₂ with ⟨hq₂0, hq₂b⟩
  refine ⟨?_, ?_⟩
  · intro j
    simp only [Pi.add_apply, Pi.smul_apply, smul_eq_mul]
    exact add_nonneg (mul_nonneg ha (hq₁0 j)) (mul_nonneg hc (hq₂0 j))
  · intro i
    have hdot : w i ⬝ᵥ (a • q₁ + c • q₂) =
        a * (w i ⬝ᵥ q₁) + c * (w i ⬝ᵥ q₂) := by
      simp only [dotProduct, Pi.add_apply, Pi.smul_apply, smul_eq_mul]
      calc
        (∑ j : Fin n, w i j * (a * q₁ j + c * q₂ j))
            = ∑ j : Fin n, (a * (w i j * q₁ j) + c * (w i j * q₂ j)) := by
              apply Finset.sum_congr rfl
              intro j _
              ring
        _ = a * (∑ j : Fin n, w i j * q₁ j) +
              c * (∑ j : Fin n, w i j * q₂ j) := by
              rw [Finset.sum_add_distrib, ← Finset.mul_sum, ← Finset.mul_sum]
    rw [hdot]
    calc
      a * (w i ⬝ᵥ q₁) + c * (w i ⬝ᵥ q₂)
          ≤ a * b i + c * b i :=
            add_le_add (mul_le_mul_of_nonneg_left (hq₁b i) ha)
              (mul_le_mul_of_nonneg_left (hq₂b i) hc)
      _ = b i := by rw [← add_mul, hac, one_mul]

theorem downwardClosure_facetPolyhedron {n : ℕ} {ι : Type*}
    (w : ι → Fin n → ℝ) (b : ι → ℝ) (hw : ∀ i j, 0 ≤ w i j) :
    downwardClosure (facetPolyhedron w b) = facetPolyhedron w b := by
  ext q
  constructor
  · rintro ⟨hq0, p, hp, hqp⟩
    refine ⟨hq0, ?_⟩
    intro i
    have hle : w i ⬝ᵥ q ≤ w i ⬝ᵥ p := by
      simp only [dotProduct]
      exact Finset.sum_le_sum fun j _ =>
        mul_le_mul_of_nonneg_left (hqp j) (hw i j)
    exact hle.trans (hp.2 i)
  · intro hq
    exact ⟨hq.1, q, hq, le_rfl⟩

theorem fullDimensional_of_hasStrictInterior {n : ℕ} {ι : Type*} [Fintype ι]
    (w : ι → Fin n → ℝ) (b : ι → ℝ) (h : HasStrictInterior w b) :
    FullDimensional w b := by
  obtain ⟨p, hp_pos, hp_ineq⟩ := h
  let U : Set (Fin n → ℝ) :=
    {q | (∀ j, 0 < q j) ∧ ∀ i : ι, w i ⬝ᵥ q < b i}
  have hUopen : IsOpen U := by
    have h1 : IsOpen {q : Fin n → ℝ | ∀ j, 0 < q j} := by
      have heq : {q : Fin n → ℝ | ∀ j, 0 < q j} =
          ⋂ j : Fin n, {q : Fin n → ℝ | 0 < q j} := by
        ext q
        simp
      rw [heq]
      exact isOpen_iInter_of_finite fun j =>
        isOpen_lt continuous_const (continuous_apply j)
    have h2 : IsOpen {q : Fin n → ℝ | ∀ i : ι, w i ⬝ᵥ q < b i} := by
      have heq : {q : Fin n → ℝ | ∀ i : ι, w i ⬝ᵥ q < b i} =
          ⋂ i : ι, {q : Fin n → ℝ | w i ⬝ᵥ q < b i} := by
        ext q
        simp
      rw [heq]
      exact isOpen_iInter_of_finite fun i => by
        apply isOpen_lt _ continuous_const
        unfold dotProduct
        fun_prop
    have heq : U = {q : Fin n → ℝ | ∀ j, 0 < q j} ∩
        {q : Fin n → ℝ | ∀ i : ι, w i ⬝ᵥ q < b i} := by
      ext q
      simp [U]
    rw [heq]
    exact h1.inter h2
  have hUK : U ⊆ facetPolyhedron w b := by
    intro q hq
    exact ⟨fun j => le_of_lt (hq.1 j), fun i => le_of_lt (hq.2 i)⟩
  have hpU : p ∈ U := ⟨hp_pos, hp_ineq⟩
  exact ⟨p, interior_maximal hUK hUopen hpU⟩

theorem hasStrictInterior_of_fullDimensional {n : ℕ} {ι : Type*}
    (w : ι → Fin n → ℝ) (b : ι → ℝ)
    (hirr : Irredundant w b) (hfull : FullDimensional w b) :
    HasStrictInterior w b := by
  rcases hfull with ⟨x, hx⟩
  have hxK : x ∈ facetPolyhedron w b := interior_subset hx
  have hx0 : 0 ≤ x := hxK.1
  have hxle : ∀ i, w i ⬝ᵥ x ≤ b i := hxK.2
  obtain ⟨ε, hεpos, hball⟩ := Metric.isOpen_iff.mp isOpen_interior x hx
  have hpos : ∀ j, 0 < x j := by
    intro j
    have hj0 : 0 ≤ x j := hx0 j
    by_contra hnot
    have hxj : x j = 0 := le_antisymm (le_of_not_gt hnot) hj0
    let y : Fin n → ℝ := x - (ε / 2) • Pi.single j (1 : ℝ)
    have hy_ball : y ∈ Metric.ball x ε := by
      rw [Metric.mem_ball, dist_eq_norm]
      have hdiff : y - x = (-(ε / 2)) • (Pi.single j (1 : ℝ) : Fin n → ℝ) := by
        ext k
        simp [y]
      rw [hdiff, norm_smul, Real.norm_eq_abs, abs_neg,
        abs_of_pos (half_pos hεpos), Pi.norm_single]
      norm_num
      linarith
    have hyK : y ∈ facetPolyhedron w b := interior_subset (hball hy_ball)
    have hyj : y j = -(ε / 2) := by simp [y, hxj]
    have hyj0 : (0 : ℝ) ≤ -(ε / 2) := by
      simpa [hyj] using hyK.1 j
    linarith
  have hstrict : ∀ i, w i ⬝ᵥ x < b i := by
    intro i
    have hle := hxle i
    by_contra hnot
    have heq : w i ⬝ᵥ x = b i := le_antisymm hle (le_of_not_gt hnot)
    obtain ⟨q, hq0, hq_others, hqviol⟩ := hirr i
    let d : ℝ := ‖q - x‖ + 1
    have hdpos : 0 < d := by positivity
    let t : ℝ := ε / (2 * d)
    have htpos : 0 < t := by positivity
    let y : Fin n → ℝ := x + t • (q - x)
    have hy_ball : y ∈ Metric.ball x ε := by
      rw [Metric.mem_ball, dist_eq_norm]
      have hdiff : y - x = t • (q - x) := by
        ext k
        simp [y]
      rw [hdiff, norm_smul, Real.norm_eq_abs, abs_of_pos htpos]
      have hnorm : ‖q - x‖ ≤ d := by simp [d]
      calc
        t * ‖q - x‖ ≤ t * d := mul_le_mul_of_nonneg_left hnorm htpos.le
        _ = ε / 2 := by
          simp only [t]
          field_simp [ne_of_gt hdpos]
        _ < ε := half_lt_self hεpos
    have hyK : y ∈ facetPolyhedron w b := interior_subset (hball hy_ball)
    have hyineq := hyK.2 i
    have hdot : w i ⬝ᵥ y = w i ⬝ᵥ x + t * (w i ⬝ᵥ q - w i ⬝ᵥ x) := by
      simp [y, dotProduct_add, dotProduct_smul, smul_eq_mul, dotProduct_sub]
    have hgt : b i < w i ⬝ᵥ y := by
      rw [hdot, heq]
      nlinarith
    exact not_lt_of_ge hyineq hgt
  exact ⟨x, hpos, hstrict⟩

theorem fullDimensional_iff_hasStrictInterior {n : ℕ} {ι : Type*} [Fintype ι]
    (w : ι → Fin n → ℝ) (b : ι → ℝ) (hirr : Irredundant w b) :
    FullDimensional w b ↔ HasStrictInterior w b := by
  constructor
  · intro hfull
    exact hasStrictInterior_of_fullDimensional w b hirr hfull
  · intro hstrict
    exact fullDimensional_of_hasStrictInterior w b hstrict

theorem facetPolyhedron_unitCap (n : ℕ) :
    facetPolyhedron (unitCapNormal n) unitCapBound = cappedCube n 1 := by
  ext q
  constructor
  · intro hq
    rcases hq with ⟨hq0, hqb⟩
    refine ⟨fun j => hq0 j, fun j => ?_, ?_⟩
    · have hsum : ∑ i : Fin n, q i ≤ (1 : ℝ) := by
        have := hqb ()
        simpa [unitCapNormal, unitCapBound, dotProduct] using this
      exact le_trans (Finset.single_le_sum (fun i _ => hq0 i) (Finset.mem_univ j)) hsum
    · have := hqb ()
      simpa [unitCapNormal, unitCapBound, dotProduct] using this
  · intro hq
    rcases hq with ⟨hq0, hq1, hqsum⟩
    refine ⟨fun j => hq0 j, ?_⟩
    intro i
    cases i
    simpa [unitCapNormal, unitCapBound, dotProduct] using hqsum

theorem irredundant_unitCap {n : ℕ} (hn : 1 ≤ n) :
    Irredundant (unitCapNormal n) unitCapBound := by
  intro i
  refine ⟨fun _ : Fin n => (2 : ℝ), ?_, ?_, ?_⟩
  · intro j
    norm_num
  · intro j hj
    cases i
    cases j
    exact (hj rfl).elim
  · cases i
    have hsum : (fun _ : Fin n => (1 : ℝ)) ⬝ᵥ (fun _ : Fin n => (2 : ℝ)) =
        (2 : ℝ) * n := by
      simp only [dotProduct, Finset.sum_const, Finset.card_univ, Fintype.card_fin,
        nsmul_eq_mul]
      ring
    change (1 : ℝ) < (fun _ : Fin n => (1 : ℝ)) ⬝ᵥ (fun _ : Fin n => (2 : ℝ))
    rw [hsum]
    have hnR : (1 : ℝ) ≤ (n : ℝ) := by exact_mod_cast hn
    nlinarith

theorem hasStrictInterior_unitCap {n : ℕ} (hn : 1 ≤ n) :
    HasStrictInterior (unitCapNormal n) unitCapBound := by
  have hnpos_nat : 0 < n := lt_of_lt_of_le Nat.zero_lt_one hn
  have hnpos : (0 : ℝ) < (n : ℝ) := by exact_mod_cast hnpos_nat
  let p : Fin n → ℝ := fun _ => (1 : ℝ) / (2 * (n : ℝ))
  refine ⟨p, ?_, ?_⟩
  · intro j
    simp only [p]
    positivity
  · intro i
    have hsum : unitCapNormal n i ⬝ᵥ p = (n : ℝ) * ((1 : ℝ) / (2 * (n : ℝ))) := by
      simp only [unitCapNormal, dotProduct, p]
      rw [Finset.sum_const, Finset.card_univ, Fintype.card_fin, nsmul_eq_mul]
      ring
    change unitCapNormal n i ⬝ᵥ p < unitCapBound i
    rw [hsum]
    change (n : ℝ) * ((1 : ℝ) / (2 * (n : ℝ))) < (1 : ℝ)
    have hnne : (n : ℝ) ≠ 0 := ne_of_gt hnpos
    field_simp [hnne]
    norm_num

theorem unitCap_family_witness {n : ℕ} (hn : 1 ≤ n) :
    (∀ i : Unit, ∀ j : Fin n, 0 ≤ unitCapNormal n i j) ∧
    Irredundant (unitCapNormal n) unitCapBound ∧
    FullDimensional (unitCapNormal n) unitCapBound ∧
    IsCompact (facetPolyhedron (unitCapNormal n) unitCapBound) ∧
    facetPolyhedron (unitCapNormal n) unitCapBound = cappedCube n 1 := by
  have hfull : FullDimensional (unitCapNormal n) unitCapBound :=
    fullDimensional_of_hasStrictInterior _ _ (hasStrictInterior_unitCap hn)
  have heq := facetPolyhedron_unitCap n
  have hcompact : IsCompact (facetPolyhedron (unitCapNormal n) unitCapBound) := by
    rw [heq]
    exact cappedCube_isCompact n 1
  refine ⟨?_, irredundant_unitCap hn, hfull, hcompact, heq⟩
  intro i j
  cases i
  simp [unitCapNormal]

theorem facetPolyhedron_cubeFacet (n c : ℕ) :
    facetPolyhedron (cubeFacetNormal (n := n)) (cubeFacetBound (n := n) c) =
      cappedCube n c := by
  ext q
  constructor
  · intro hq
    rcases hq with ⟨hq0, hqb⟩
    refine ⟨fun j => hq0 j, fun j => ?_, ?_⟩
    · have h := hqb (some j)
      have hdot : cubeFacetNormal (n := n) (some j) ⬝ᵥ q = q j := by
        simp [cubeFacetNormal, dotProduct, Pi.single_apply]
      change cubeFacetNormal (n := n) (some j) ⬝ᵥ q ≤
        cubeFacetBound (n := n) c (some j) at h
      simp only [cubeFacetBound] at h
      rwa [hdot] at h
    · have h := hqb none
      have hdot : cubeFacetNormal (n := n) none ⬝ᵥ q = ∑ i : Fin n, q i := by
        simp [cubeFacetNormal, dotProduct]
      change cubeFacetNormal (n := n) none ⬝ᵥ q ≤
        cubeFacetBound (n := n) c none at h
      simp only [cubeFacetBound] at h
      rwa [hdot] at h
  · intro hq
    rcases hq with ⟨hq0, hq1, hqsum⟩
    refine ⟨fun j => hq0 j, ?_⟩
    intro i
    cases i with
    | none =>
      have hdot : cubeFacetNormal (n := n) none ⬝ᵥ q = ∑ j : Fin n, q j := by
        simp [cubeFacetNormal, dotProduct]
      change cubeFacetNormal (n := n) none ⬝ᵥ q ≤
        cubeFacetBound (n := n) c none
      rw [hdot]
      simp only [cubeFacetBound]
      exact hqsum
    | some j =>
      have hdot : cubeFacetNormal (n := n) (some j) ⬝ᵥ q = q j := by
        simp [cubeFacetNormal, dotProduct, Pi.single_apply]
      change cubeFacetNormal (n := n) (some j) ⬝ᵥ q ≤
        cubeFacetBound (n := n) c (some j)
      rw [hdot]
      simp only [cubeFacetBound]
      exact hq1 j

theorem irredundant_cubeFacet {n c : ℕ} (hc : 2 ≤ c) (hcn : c < n) :
    Irredundant (cubeFacetNormal (n := n)) (cubeFacetBound (n := n) c) := by
  intro i
  cases i with
  | none =>
    refine ⟨fun _ : Fin n => (1 : ℝ), ?_, ?_, ?_⟩
    · intro j
      norm_num
    · intro j hj
      cases j with
      | none => exact (hj rfl).elim
      | some k =>
        have hdot : cubeFacetNormal (n := n) (some k) ⬝ᵥ (fun _ : Fin n => (1 : ℝ)) =
            (1 : ℝ) := by
          simp [cubeFacetNormal, dotProduct, Pi.single_apply]
        have hbound : cubeFacetBound (n := n) c (some k) = (1 : ℝ) := by
          simp [cubeFacetBound]
        rw [hdot, hbound]
    · have hdot : cubeFacetNormal (n := n) none ⬝ᵥ (fun _ : Fin n => (1 : ℝ)) =
          (n : ℝ) := by
        simp only [cubeFacetNormal, dotProduct]
        rw [Finset.sum_const, Finset.card_univ, Fintype.card_fin, nsmul_eq_mul]
        ring
      change cubeFacetBound (n := n) c none <
        cubeFacetNormal (n := n) none ⬝ᵥ (fun _ : Fin n => (1 : ℝ))
      rw [hdot]
      simp only [cubeFacetBound]
      have hcnR : (c : ℝ) < (n : ℝ) := by exact_mod_cast hcn
      exact hcnR
  | some j =>
    let q : Fin n → ℝ := fun k => if k = j then (2 : ℝ) else 0
    refine ⟨q, ?_, ?_, ?_⟩
    · intro k
      by_cases hkj : k = j <;> simp [q, hkj]
    · intro l hl
      cases l with
      | none =>
        have hsum : ∑ k : Fin n, q k = (2 : ℝ) := by
          simp [q]
        have hdot : cubeFacetNormal (n := n) none ⬝ᵥ q = (2 : ℝ) := by
          simp only [cubeFacetNormal, dotProduct]
          simpa using hsum
        change cubeFacetNormal (n := n) none ⬝ᵥ q ≤
          cubeFacetBound (n := n) c none
        rw [hdot]
        simp only [cubeFacetBound]
        have hcR : (2 : ℝ) ≤ (c : ℝ) := by exact_mod_cast hc
        exact hcR
      | some k =>
        have hkj : k ≠ j := by
          intro h
          exact hl (by simp [h])
        have hdot : cubeFacetNormal (n := n) (some k) ⬝ᵥ q = (0 : ℝ) := by
          calc
            cubeFacetNormal (n := n) (some k) ⬝ᵥ q = q k := by
              simp [cubeFacetNormal, dotProduct, Pi.single_apply]
            _ = (0 : ℝ) := by simp [q, hkj]
        change cubeFacetNormal (n := n) (some k) ⬝ᵥ q ≤
          cubeFacetBound (n := n) c (some k)
        rw [hdot]
        simp only [cubeFacetBound]
        norm_num
    · have hdot : cubeFacetNormal (n := n) (some j) ⬝ᵥ q = (2 : ℝ) := by
        have hqj : q j = (2 : ℝ) := by simp [q]
        calc
          cubeFacetNormal (n := n) (some j) ⬝ᵥ q = q j := by
            simp [cubeFacetNormal, dotProduct, Pi.single_apply]
          _ = (2 : ℝ) := hqj
      change cubeFacetBound (n := n) c (some j) <
        cubeFacetNormal (n := n) (some j) ⬝ᵥ q
      rw [hdot]
      simp only [cubeFacetBound]
      norm_num

theorem hasStrictInterior_cubeFacet {n c : ℕ} (hc : 1 ≤ c) (hcn : c < n) :
    HasStrictInterior (cubeFacetNormal (n := n)) (cubeFacetBound (n := n) c) := by
  have hcpos_nat : 0 < c := lt_of_lt_of_le Nat.zero_lt_one hc
  have hnpos_nat : 0 < n := lt_trans hcpos_nat hcn
  have hcpos : (0 : ℝ) < (c : ℝ) := by exact_mod_cast hcpos_nat
  have hnpos : (0 : ℝ) < (n : ℝ) := by exact_mod_cast hnpos_nat
  have hcnR : (c : ℝ) < (n : ℝ) := by exact_mod_cast hcn
  let p : Fin n → ℝ := fun _ => (c : ℝ) / (2 * (n : ℝ))
  refine ⟨p, ?_, ?_⟩
  · intro j
    simp only [p]
    positivity
  · intro i
    cases i with
    | none =>
      have hsum : cubeFacetNormal (n := n) none ⬝ᵥ p =
          (n : ℝ) * ((c : ℝ) / (2 * (n : ℝ))) := by
        simp only [cubeFacetNormal, dotProduct, p]
        rw [Finset.sum_const, Finset.card_univ, Fintype.card_fin, nsmul_eq_mul]
        ring
      have hbound : cubeFacetBound (n := n) c none = (c : ℝ) := by
        simp [cubeFacetBound]
      change cubeFacetNormal (n := n) none ⬝ᵥ p < cubeFacetBound (n := n) c none
      rw [hsum, hbound]
      have hnne : (n : ℝ) ≠ 0 := ne_of_gt hnpos
      field_simp [hnne]
      linarith
    | some j =>
      have hpj : p j = (c : ℝ) / (2 * (n : ℝ)) := rfl
      have hdot : cubeFacetNormal (n := n) (some j) ⬝ᵥ p = p j := by
        simp [cubeFacetNormal, dotProduct, Pi.single_apply]
      have hbound : cubeFacetBound (n := n) c (some j) = (1 : ℝ) := by
        simp [cubeFacetBound]
      change cubeFacetNormal (n := n) (some j) ⬝ᵥ p <
        cubeFacetBound (n := n) c (some j)
      rw [hdot, hpj, hbound]
      have hnne : (n : ℝ) ≠ 0 := ne_of_gt hnpos
      rw [div_lt_one (by positivity : (0 : ℝ) < 2 * (n : ℝ))]
      linarith

theorem cubeFacet_family_witness {n c : ℕ} (hc : 2 ≤ c) (hcn : c < n) :
    (∀ i : Option (Fin n), ∀ j : Fin n, 0 ≤ cubeFacetNormal (n := n) i j) ∧
    Irredundant (cubeFacetNormal (n := n)) (cubeFacetBound (n := n) c) ∧
    FullDimensional (cubeFacetNormal (n := n)) (cubeFacetBound (n := n) c) ∧
    IsCompact (facetPolyhedron (cubeFacetNormal (n := n)) (cubeFacetBound (n := n) c)) ∧
    facetPolyhedron (cubeFacetNormal (n := n)) (cubeFacetBound (n := n) c) =
      cappedCube n c := by
  have hfull : FullDimensional (cubeFacetNormal (n := n)) (cubeFacetBound (n := n) c) :=
    fullDimensional_of_hasStrictInterior _ _
      (hasStrictInterior_cubeFacet (by omega) hcn)
  have heq := facetPolyhedron_cubeFacet (n := n) c
  have hcompact : IsCompact
      (facetPolyhedron (cubeFacetNormal (n := n)) (cubeFacetBound (n := n) c)) := by
    rw [heq]
    exact cappedCube_isCompact n c
  refine ⟨?_, irredundant_cubeFacet hc hcn, hfull, hcompact, heq⟩
  intro i j
  cases i with
  | none =>
    simp [cubeFacetNormal]
  | some k =>
    simp only [cubeFacetNormal, Pi.single_apply]
    split_ifs <;> norm_num

theorem facetCriterion {n : ℕ} {ι : Type*} [Fintype ι]
    (w : ι → Fin n → ℝ) (b : ι → ℝ)
    (hw : ∀ i j, 0 ≤ w i j) (hirr : Irredundant w b)
    (hfull : FullDimensional w b)
    (hcompact : IsCompact (facetPolyhedron w b)) (k : ℕ) :
    sparseOrderClosure (facetPolyhedron w b) k = facetPolyhedron w b ↔
      ∀ i : ι, (support (w i)).card ≤ k := by
  let K : Set (Fin n → ℝ) := facetPolyhedron w b
  have hconv : Convex ℝ K := convex_facetPolyhedron w b
  have hne : K.Nonempty := by
    rcases hfull with ⟨x, hx⟩
    exact ⟨x, interior_subset hx⟩
  have hnonneg : ∀ p ∈ K, 0 ≤ p := fun p hp => hp.1
  have hKdown : downwardClosure K = K := by
    exact downwardClosure_facetPolyhedron w b hw
  constructor
  · intro hK i₀
    by_contra hle
    have hk_lt : k < (support (w i₀)).card := lt_of_not_ge hle
    obtain ⟨p, hp_pos, hp_ineq⟩ :=
      hasStrictInterior_of_fullDimensional w b hirr hfull
    obtain ⟨q₀, hq₀_nonneg, hq₀_others, hq₀_viol⟩ := hirr i₀
    let dp : ℝ := w i₀ ⬝ᵥ p
    let dq : ℝ := w i₀ ⬝ᵥ q₀
    have hdp_lt : dp < b i₀ := hp_ineq i₀
    have hb_lt_dq : b i₀ < dq := hq₀_viol
    have hden_pos : 0 < dq - dp := by linarith
    have ht_pos : 0 < (b i₀ - dp) / (dq - dp) :=
      div_pos (by linarith) hden_pos
    have ht_lt_one : (b i₀ - dp) / (dq - dp) < 1 := by
      rw [div_lt_one hden_pos]
      linarith
    let t : ℝ := (b i₀ - dp) / (dq - dp)
    have ht_pos' : 0 < t := ht_pos
    have ht_lt_one' : t < 1 := ht_lt_one
    have h1t_pos : 0 < 1 - t := by linarith
    let pf : Fin n → ℝ := (1 - t) • p + t • q₀
    have hpf_pos : ∀ j, 0 < pf j := by
      intro j
      have hpj := hp_pos j
      have hqj : (0 : ℝ) ≤ q₀ j := by simpa using hq₀_nonneg j
      simp only [pf, Pi.add_apply, Pi.smul_apply, smul_eq_mul]
      nlinarith
    have hdot_pf : ∀ i : ι, w i ⬝ᵥ pf =
        (1 - t) * (w i ⬝ᵥ p) + t * (w i ⬝ᵥ q₀) := by
      intro i
      simp only [pf, dotProduct_add, dotProduct_smul, smul_eq_mul]
    have hpf_i₀ : w i₀ ⬝ᵥ pf = b i₀ := by
      rw [hdot_pf i₀]
      have ht_mul : t * (dq - dp) = b i₀ - dp := by
        simp only [t]
        field_simp [ne_of_gt hden_pos]
      calc
        (1 - t) * (w i₀ ⬝ᵥ p) + t * (w i₀ ⬝ᵥ q₀)
            = dp + t * (dq - dp) := by
              change (1 - t) * dp + t * dq = dp + t * (dq - dp)
              ring
        _ = dp + (b i₀ - dp) := by rw [ht_mul]
        _ = b i₀ := by ring
    have hpf_other : ∀ i : ι, i ≠ i₀ → w i ⬝ᵥ pf < b i := by
      intro i hi
      rw [hdot_pf i]
      have hp_i := hp_ineq i
      have hq_i := hq₀_others i hi
      have hterm1 : (1 - t) * (w i ⬝ᵥ p) < (1 - t) * b i :=
        mul_lt_mul_of_pos_left hp_i h1t_pos
      have hterm2 : t * (w i ⬝ᵥ q₀) ≤ t * b i :=
        mul_le_mul_of_nonneg_left hq_i ht_pos'.le
      linarith
    have hpf_memK : pf ∈ K := by
      refine ⟨fun j => le_of_lt (hpf_pos j), fun i => ?_⟩
      by_cases hi : i = i₀
      · subst hi
        rw [hpf_i₀]
      · exact le_of_lt (hpf_other i hi)
    have hcard_pos : 0 < (support (w i₀)).card := by omega
    obtain ⟨j, hj_supp⟩ := Finset.card_pos.mp hcard_pos
    have hwj_ne : w i₀ j ≠ 0 := (mem_support (w i₀) j).mp hj_supp
    have hs_pos : 0 < w i₀ j := lt_of_le_of_ne (hw i₀ j) (Ne.symm hwj_ne)
    classical
    let s : ℝ := w i₀ j
    let T1 : Finset ℝ :=
      {1} ∪ ((support (w i₀)).image fun h => pf h * w i₀ h / s)
    let T2 : Finset ℝ :=
      ((Finset.univ.erase i₀).product (support (w i₀))).image fun z =>
        (b z.1 - w z.1 ⬝ᵥ pf) /
          (|w z.1 j - (s / w i₀ z.2) * w z.1 z.2| + 1)
    let T : Finset ℝ := T1 ∪ T2
    have hmemT : ∀ x : ℝ, x ∈ T ↔
        x = 1 ∨ (∃ h ∈ support (w i₀), pf h * w i₀ h / s = x) ∨
          (∃ i ∈ Finset.univ.erase i₀, ∃ h ∈ support (w i₀),
            (b i - w i ⬝ᵥ pf) /
              (|w i j - (s / w i₀ h) * w i h| + 1) = x) := by
      intro x
      have hT1 : x ∈ T1 ↔ x = 1 ∨
          ∃ h ∈ support (w i₀), pf h * w i₀ h / s = x := by
        simp only [T1, Finset.mem_union, Finset.mem_singleton, Finset.mem_image]
      have hT2 : x ∈ T2 ↔
          ∃ i ∈ Finset.univ.erase i₀, ∃ h ∈ support (w i₀),
            (b i - w i ⬝ᵥ pf) /
              (|w i j - (s / w i₀ h) * w i h| + 1) = x := by
        simp only [T2, Finset.mem_image]
        constructor
        · rintro ⟨z, hz, hx⟩
          rcases z with ⟨i, h⟩
          have hzprod := Finset.mem_product.mp hz
          exact ⟨i, hzprod.1, h, hzprod.2, hx⟩
        · rintro ⟨i, hi, h, hh, hx⟩
          exact ⟨(i, h), Finset.mem_product.mpr ⟨hi, hh⟩, hx⟩
      change x ∈ T1 ∪ T2 ↔ _
      rw [Finset.mem_union, hT1, hT2]
      constructor
      · rintro ((h1 | h2) | h3)
        · exact Or.inl h1
        · exact Or.inr (Or.inl h2)
        · exact Or.inr (Or.inr h3)
      · rintro (h1 | (h2 | h3))
        · exact Or.inl (Or.inl h1)
        · exact Or.inl (Or.inr h2)
        · exact Or.inr h3
    have hTne : T.Nonempty := ⟨1, (hmemT 1).mpr (Or.inl rfl)⟩
    have hTpos : ∀ x ∈ T, 0 < x := by
      intro x hx
      rcases (hmemT x).mp hx with hx1 | ⟨h, hh, hx⟩ | ⟨i, hi, h, hh, hx⟩
      · rw [hx1]
        norm_num
      · rw [← hx]
        have hhsupp := (mem_support (w i₀) h).mp hh
        have ha : 0 < w i₀ h := lt_of_le_of_ne (hw i₀ h) (Ne.symm hhsupp)
        exact div_pos (mul_pos (hpf_pos h) ha) hs_pos
      · rw [← hx]
        have hine : i ≠ i₀ := (Finset.mem_erase.mp hi).1
        have hslack : 0 < b i - w i ⬝ᵥ pf := sub_pos.mpr (hpf_other i hine)
        have hden : 0 < |w i j - (s / w i₀ h) * w i h| + 1 := by positivity
        exact div_pos hslack hden
    let ε : ℝ := T.min' hTne
    have hε_mem : ε ∈ T := Finset.min'_mem T hTne
    have hε_pos : 0 < ε := hTpos ε hε_mem
    have hε_le : ∀ x ∈ T, ε ≤ x := fun x hx => Finset.min'_le T x hx
    let q : Fin n → ℝ := pf + ε • Pi.single j (1 : ℝ)
    have hq_nonneg : 0 ≤ q := by
      intro m
      change (0 : ℝ) ≤ q m
      have hpm : 0 < pf m := hpf_pos m
      by_cases hmj : m = j
      · subst hmj
        have hqm : q m = pf m + ε := by
          simp [q]
        rw [hqm]
        linarith
      · have hqm : q m = pf m := by
          simp [q, hmj]
        rw [hqm]
        exact le_of_lt hpm
    have hq_i₀_gt : b i₀ < w i₀ ⬝ᵥ q := by
      have hdotq : w i₀ ⬝ᵥ q = w i₀ ⬝ᵥ pf + ε * w i₀ j := by
        simp only [q, dotProduct_add, dotProduct_smul, smul_eq_mul, dotProduct_single,
          mul_one]
      rw [hdotq, hpf_i₀]
      have := mul_pos hε_pos hs_pos
      linarith
    have hq_not_K : q ∉ K := by
      intro hqK
      have hle := hqK.2 i₀
      linarith
    have hq_proj : q ∈ projOrderSet K k := by
      refine ⟨hq_nonneg, ?_⟩
      intro S hS
      rw [mem_coordProj_restrict_iff]
      by_cases hjS : j ∈ S
      · have hcard_lt : S.card < (support (w i₀)).card := lt_of_le_of_lt hS hk_lt
        have hex : ∃ h ∈ support (w i₀), h ∉ S := by
          by_contra hno
          have hsub : support (w i₀) ⊆ S := by
            intro h hh
            by_contra hhS
            exact hno ⟨h, hh, hhS⟩
          exact not_lt_of_ge (Finset.card_le_card hsub) hcard_lt
        obtain ⟨h, hh_supp, hh_notS⟩ := hex
        have hhj : h ≠ j := by
          intro heq
          subst h
          exact hh_notS hjS
        have ha_pos : 0 < w i₀ h := by
          have hhne := (mem_support (w i₀) h).mp hh_supp
          exact lt_of_le_of_ne (hw i₀ h) (Ne.symm hhne)
        let coeff : ℝ := w i₀ j / w i₀ h
        let c : ℝ := ε * w i₀ j / w i₀ h
        let pS : Fin n → ℝ := q - c • Pi.single h (1 : ℝ)
        have hc_eq : c = ε * coeff := by
          simp only [c, coeff]
          ring
        have hc_mul : c * w i₀ h = ε * w i₀ j := by
          simp only [c]
          field_simp [ne_of_gt ha_pos]
        have hpS_nonneg : 0 ≤ pS := by
          intro m
          change (0 : ℝ) ≤ pS m
          by_cases hmh : m = h
          · subst hmh
            have hpSm : pS m = q m - c := by
              simp [pS]
            rw [hpSm]
            have hqm : q m = pf m := by
              simp [q, hhj]
            have hc_le : c ≤ pf m := by
              have hεle := hε_le (pf m * w i₀ m / s)
                ((hmemT _).mpr (Or.inr (Or.inl ⟨m, hh_supp, rfl⟩)))
              have hs_ne : s ≠ 0 := by
                dsimp [s]
                exact ne_of_gt hs_pos
              have hεs : ε * s ≤ pf m * w i₀ m := by
                calc
                  ε * s ≤ (pf m * w i₀ m / s) * s :=
                    mul_le_mul_of_nonneg_right hεle hs_pos.le
                  _ = pf m * w i₀ m := by field_simp [hs_ne]
              have hcval : c = ε * w i₀ j / w i₀ m := by rfl
              have hc_eq' : c = ε * s / w i₀ m := by
                simp only [c, s]
              rw [hc_eq']
              exact (div_le_iff₀ ha_pos).mpr hεs
            rw [hqm]
            linarith
          · have hpSm : pS m = q m := by
              simp [pS, hmh]
            rw [hpSm]
            exact hq_nonneg m
        have hpS_i₀ : w i₀ ⬝ᵥ pS = b i₀ := by
          have hdotpS : w i₀ ⬝ᵥ pS = w i₀ ⬝ᵥ q - c * w i₀ h := by
            simp only [pS, dotProduct_sub, dotProduct_smul, smul_eq_mul,
              dotProduct_single, mul_one]
          have hdotq : w i₀ ⬝ᵥ q = b i₀ + ε * w i₀ j := by
            have h1 : w i₀ ⬝ᵥ q = w i₀ ⬝ᵥ pf + ε * w i₀ j := by
              simp only [q, dotProduct_add, dotProduct_smul, smul_eq_mul,
                dotProduct_single, mul_one]
            rw [h1, hpf_i₀]
          rw [hdotpS, hdotq, hc_mul]
          ring
        have hpS_other : ∀ i : ι, i ≠ i₀ → w i ⬝ᵥ pS ≤ b i := by
          intro i hi
          have hdotpS : w i ⬝ᵥ pS = w i ⬝ᵥ pf + ε * (w i j - coeff * w i h) := by
            have hdotq : w i ⬝ᵥ q = w i ⬝ᵥ pf + ε * w i j := by
              simp only [q, dotProduct_add, dotProduct_smul, smul_eq_mul,
                dotProduct_single, mul_one]
            have hcm : c * w i h = ε * (coeff * w i h) := by
              rw [hc_eq]
              ring
            calc
              w i ⬝ᵥ pS = w i ⬝ᵥ q - c * w i h := by
                simp only [pS, dotProduct_sub, dotProduct_smul, smul_eq_mul,
                  dotProduct_single, mul_one]
              _ = w i ⬝ᵥ pf + ε * w i j - ε * (coeff * w i h) := by
                rw [hdotq, hcm]
              _ = w i ⬝ᵥ pf + ε * (w i j - coeff * w i h) := by ring
          let cf : ℝ := w i j - coeff * w i h
          have hcf_def : coeff = s / w i₀ h := by
            simp only [coeff, s]
          have hbound := hε_le
            ((b i - w i ⬝ᵥ pf) / (|w i j - (s / w i₀ h) * w i h| + 1))
            ((hmemT _).mpr (Or.inr (Or.inr
              ⟨i, Finset.mem_erase.mpr ⟨hi, Finset.mem_univ i⟩, h, hh_supp, rfl⟩)))
          have hden_pos : 0 < |w i j - (s / w i₀ h) * w i h| + 1 := by positivity
          have hslack : 0 < b i - w i ⬝ᵥ pf := sub_pos.mpr (hpf_other i hi)
          have hcf_same : cf = w i j - (s / w i₀ h) * w i h := by
            simp only [cf, hcf_def]
          have hεden : ε * (|cf| + 1) ≤ b i - w i ⬝ᵥ pf := by
            have hmul := mul_le_mul_of_nonneg_right hbound hden_pos.le
            have hcfabs : |w i j - (s / w i₀ h) * w i h| = |cf| := by
              rw [← hcf_same]
            rw [hcfabs] at hmul
            have hden_cf : 0 < |cf| + 1 := by positivity
            calc
              ε * (|cf| + 1) ≤
                  ((b i - w i ⬝ᵥ pf) / (|cf| + 1)) * (|cf| + 1) := hmul
              _ = b i - w i ⬝ᵥ pf := by field_simp [ne_of_gt hden_cf]
          have hεabs : ε * |cf| ≤ b i - w i ⬝ᵥ pf := by
            have hle' : ε * |cf| ≤ ε * (|cf| + 1) := by
              nlinarith [hε_pos, abs_nonneg cf]
            linarith
          have hprod : ε * cf ≤ ε * |cf| :=
            mul_le_mul_of_nonneg_left (le_abs_self cf) hε_pos.le
          have hle' : ε * cf ≤ b i - w i ⬝ᵥ pf := le_trans hprod hεabs
          calc
            w i ⬝ᵥ pS = w i ⬝ᵥ pf + ε * cf := hdotpS
            _ ≤ b i := by linarith
        have hpS_memK : pS ∈ K := by
          refine ⟨hpS_nonneg, fun i => ?_⟩
          by_cases hi : i = i₀
          · subst hi
            rw [hpS_i₀]
          · exact hpS_other i hi
        have hpS_eq : ∀ i ∈ S, q i = pS i := by
          intro i hiS
          have hih : i ≠ h := by
            intro heq
            subst i
            exact hh_notS hiS
          have : pS i = q i := by
            simp [pS, hih]
          exact this.symm
        exact ⟨pS, hpS_memK, hpS_eq⟩
      · have hq_eq_pf : ∀ i ∈ S, q i = pf i := by
          intro i hi
          have hij : i ≠ j := by
            intro heq
            subst i
            exact hjS hi
          simp [q, hij]
        exact ⟨pf, hpf_memK, hq_eq_pf⟩
    have hq_sparse : q ∈ sparseOrderClosure K k := by
      rw [sparseOrderClosure_eq_projOrderSet hcompact hne hconv hnonneg k, hKdown]
      exact hq_proj
    have hqK : q ∈ K := by
      change q ∈ facetPolyhedron w b
      rw [← hK]
      exact hq_sparse
    exact hq_not_K hqK
  · intro hsupp
    ext q
    constructor
    · intro hq
      refine ⟨hq.1, fun i => ?_⟩
      have hdi : 0 ≤ w i := hw i
      have hcard : (support (w i)).card ≤ k := hsupp i
      have hineq := hq.2 (w i) hdi hcard
      have hcomm : q ⬝ᵥ w i = w i ⬝ᵥ q := dotProduct_comm q (w i)
      have hsupp_le : LeanMarx.Leontief.support K (w i) ≤ b i := by
        unfold LeanMarx.Leontief.support
        apply csSup_le
        · rcases hne with ⟨p, hp⟩
          exact ⟨p ⬝ᵥ w i, p, hp, rfl⟩
        · rintro _ ⟨p, hp, rfl⟩
          calc
            p ⬝ᵥ w i = w i ⬝ᵥ p := dotProduct_comm p (w i)
            _ ≤ b i := hp.2 i
      rw [← hcomm]
      exact hineq.trans hsupp_le
    · intro hq
      have hqdown : q ∈ downwardClosure K := by
        rw [hKdown]
        exact hq
      exact downwardClosure_subset_sparseOrderClosure hcompact k hqdown

theorem facetCriterion_needs_compact :
    let w : Fin 0 → Fin 1 → ℝ := fun i => Fin.elim0 i
    let b : Fin 0 → ℝ := fun i => Fin.elim0 i
    (∀ i j, 0 ≤ w i j) ∧ Irredundant w b ∧ FullDimensional w b ∧
      (∀ i, (support (w i)).card ≤ 1) ∧
      sparseOrderClosure (facetPolyhedron w b) 1 ≠ facetPolyhedron w b := by
  dsimp only
  let w : Fin 0 → Fin 1 → ℝ := fun i => Fin.elim0 i
  let b : Fin 0 → ℝ := fun i => Fin.elim0 i
  have hw : ∀ i j, 0 ≤ w i j := fun i => Fin.elim0 i
  have hirr : Irredundant w b := fun i => Fin.elim0 i
  have hstrict : HasStrictInterior w b := by
    refine ⟨fun _ : Fin 1 => (1 : ℝ), ?_, ?_⟩
    · intro j
      norm_num
    · intro i
      exact Fin.elim0 i
  have hfull : FullDimensional w b :=
    fullDimensional_of_hasStrictInterior w b hstrict
  have hsupp : ∀ i, (support (w i)).card ≤ 1 := fun i => Fin.elim0 i
  refine ⟨hw, hirr, hfull, hsupp, ?_⟩
  let K : Set (Fin 1 → ℝ) := facetPolyhedron w b
  let r : ℝ := LeanMarx.Leontief.support K (fun _ : Fin 1 => (1 : ℝ))
  let q : Fin 1 → ℝ := fun _ => |r| + 1
  have hqK : q ∈ K := by
    refine ⟨?_, ?_⟩
    · intro j
      simp only [q]
      positivity
    · intro i
      exact Fin.elim0 i
  have hq_not : q ∉ sparseOrderClosure K 1 := by
    intro hq
    have hd_nonneg : 0 ≤ (fun _ : Fin 1 => (1 : ℝ)) := by
      intro j
      norm_num
    have hcard : (support (fun _ : Fin 1 => (1 : ℝ))).card ≤ 1 := by
      rw [support_const_one_eq_univ 1]
      simp
    have hineq := hq.2 (fun _ : Fin 1 => (1 : ℝ)) hd_nonneg hcard
    have hdot : q ⬝ᵥ (fun _ : Fin 1 => (1 : ℝ)) = |r| + 1 := by
      simp [dotProduct, q]
    have hle : |r| + 1 ≤ r := by
      calc
        |r| + 1 = q ⬝ᵥ (fun _ : Fin 1 => (1 : ℝ)) := hdot.symm
        _ ≤ LeanMarx.Leontief.support K (fun _ : Fin 1 => (1 : ℝ)) := hineq
        _ = r := rfl
    have hrabs : r ≤ |r| := le_abs_self r
    linarith
  intro heq
  apply hq_not
  rw [heq]
  exact hqK

theorem cappedCube_needs_observation_order_n
    {n c : ℕ} (hc : 1 ≤ c) (hcn : c < n) :
    (sparseOrderClosure (cappedCube n c) n = downwardClosure (cappedCube n c)) ∧
    ∀ k : ℕ, k < n →
      sparseOrderClosure (cappedCube n c) k ≠ downwardClosure (cappedCube n c) := by
  obtain ⟨hcompact, hne, hconv, hnonneg, _⟩ := cappedCube_witness n c
  refine ⟨?_, ?_⟩
  · exact sparseOrderClosure_eq_downwardClosure hcompact hne hconv hnonneg (le_refl n)
  · intro k hk
    by_cases hc1 : c = 1
    · subst c
      have hn : 1 ≤ n := by omega
      obtain ⟨hu_nonneg, hu_irr, hu_full, hu_compact, hu_eq⟩ :=
        unitCap_family_witness hn
      have hcrit := facetCriterion (unitCapNormal n) unitCapBound
        hu_nonneg hu_irr hu_full hu_compact k
      have hnot : ¬ ∀ i : Unit, (support (unitCapNormal n i)).card ≤ k := by
        intro hsupp
        have hcard := hsupp ()
        have hval : support (unitCapNormal n ()) = (Finset.univ : Finset (Fin n)) := by
          change support (fun _ : Fin n => (1 : ℝ)) = Finset.univ
          exact support_const_one_eq_univ n
        rw [hval] at hcard
        have hcardn : (Finset.univ : Finset (Fin n)).card = n := by simp
        rw [hcardn] at hcard
        omega
      have hnot_eq : sparseOrderClosure
          (facetPolyhedron (unitCapNormal n) unitCapBound) k ≠
          facetPolyhedron (unitCapNormal n) unitCapBound := by
        intro heq
        exact hnot (hcrit.mp heq)
      have hdown : downwardClosure (cappedCube n 1) = cappedCube n 1 := by
        have h := downwardClosure_facetPolyhedron (unitCapNormal n) unitCapBound hu_nonneg
        rw [hu_eq] at h
        exact h
      rw [hdown, ← hu_eq]
      exact hnot_eq
    · have hc2 : 2 ≤ c := by omega
      obtain ⟨hv_nonneg, hv_irr, hv_full, hv_compact, hv_eq⟩ :=
        cubeFacet_family_witness (n := n) (c := c) hc2 hcn
      have hcrit := facetCriterion (cubeFacetNormal (n := n))
        (cubeFacetBound (n := n) c) hv_nonneg hv_irr hv_full hv_compact k
      have hnot : ¬ ∀ i : Option (Fin n),
          (support (cubeFacetNormal (n := n) i)).card ≤ k := by
        intro hsupp
        have hcard := hsupp none
        have hval : support (cubeFacetNormal (n := n) none) =
            (Finset.univ : Finset (Fin n)) := by
          change support (fun _ : Fin n => (1 : ℝ)) = Finset.univ
          exact support_const_one_eq_univ n
        rw [hval] at hcard
        have hcardn : (Finset.univ : Finset (Fin n)).card = n := by simp
        rw [hcardn] at hcard
        omega
      have hnot_eq : sparseOrderClosure
          (facetPolyhedron (cubeFacetNormal (n := n)) (cubeFacetBound (n := n) c)) k ≠
          facetPolyhedron (cubeFacetNormal (n := n)) (cubeFacetBound (n := n) c) := by
        intro heq
        exact hnot (hcrit.mp heq)
      have hdown : downwardClosure (cappedCube n c) = cappedCube n c := by
        have h := downwardClosure_facetPolyhedron (cubeFacetNormal (n := n))
          (cubeFacetBound (n := n) c) hv_nonneg
        rw [hv_eq] at h
        exact h
      rw [hdown, ← hv_eq]
      exact hnot_eq

end Production
end LeanMarx
