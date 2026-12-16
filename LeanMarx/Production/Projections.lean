import Mathlib
import LeanMarx.Production.Basic
import LeanMarx.Production.Leontief
import LeanMarx.Production.SharpExample
import LeanMarx.Production.Observable
import LeanMarx.Production.AdditiveError

open Matrix

/-!
# Sparse-order closure via coordinate projections

For a price set `P` and an observation order `k`, the sparse-demand closure `K_k`
(`sparseOrderClosure P k`) consists of the nonnegative prices satisfying the
sparse-demand inequalities `q ⬝ᵥ d ≤ C(d)` for every nonnegative demand `d`
whose support has at most `k` coordinates, where `C = LeanMarx.Leontief.support P`
is the support function of `P`.

The main result identifies `K_k` with the prices whose restriction to every
coordinate set of size at most `k` lies in the coordinate projection of the
downward closure `K = downwardClosure P`: the two orders agree under
compactness, nonemptiness, convexity and nonnegativity of `P`. Convexity is
required; `projection_characterisation_needs_convexity` records the concrete
two-point counterexample when it is dropped. The capped cube with `k < n`
shows that sparse observations of order `k` do not recover `K`.
-/

namespace LeanMarx
namespace Production

/-- Prices satisfying all sparse-demand inequalities of observation order `k`. -/
def sparseOrderClosure {n : ℕ} (P : Set (Fin n → ℝ)) (k : ℕ) : Set (Fin n → ℝ) :=
  {q | 0 ≤ q ∧ ∀ d : Fin n → ℝ, 0 ≤ d → (support d).card ≤ k →
    q ⬝ᵥ d ≤ LeanMarx.Leontief.support P d}

/-- The coordinate projection of `K` onto a coordinate set `S`, represented as
ambient vectors supported in `S` that agree with a point of `K` on `S`. -/
def coordProj {n : ℕ} (K : Set (Fin n → ℝ)) (S : Finset (Fin n)) :
    Set (Fin n → ℝ) :=
  {x | support x ⊆ S ∧ ∃ p ∈ K, ∀ i ∈ S, x i = p i}

/-- Nonnegative prices whose restriction to every coordinate set of size at most
`k` lies in the coordinate projection of `K`. -/
def projOrderSet {n : ℕ} (K : Set (Fin n → ℝ)) (k : ℕ) : Set (Fin n → ℝ) :=
  {q | 0 ≤ q ∧ ∀ S : Finset (Fin n), S.card ≤ k →
    restrict q S ∈ coordProj K S}

/-- The two coordinate unit prices in `ℝ²`. -/
def axisPrices2 : Set (Fin 2 → ℝ) :=
  {p | p = Pi.single (0 : Fin 2) (1 : ℝ) ∨ p = Pi.single (1 : Fin 2) (1 : ℝ)}

/-- The midpoint `(1/2, 1/2)` in `ℝ²`. -/
noncomputable def halfPrice2 : Fin 2 → ℝ := fun _ => (1 : ℝ) / 2

/-- Membership of a restricted price in the coordinate projection of `K` onto
`S` is equivalent to agreement on `S` with a point of `K`. -/
theorem mem_coordProj_restrict_iff {n : ℕ} {K : Set (Fin n → ℝ)}
    {S : Finset (Fin n)} {q : Fin n → ℝ} :
    restrict q S ∈ coordProj K S ↔ ∃ p ∈ K, ∀ i ∈ S, q i = p i := by
  constructor
  · rintro ⟨_, p, hp, hpq⟩
    exact ⟨p, hp, fun i hi => by simpa [restrict_apply, hi] using hpq i hi⟩
  · rintro ⟨p, hp, hpq⟩
    exact ⟨support_restrict_subset q S, p, hp,
      fun i hi => by simpa [restrict_apply, hi] using hpq i hi⟩

/-- The support function of a compact nonempty price set is monotone. -/
theorem support_mono {n : ℕ} {P : Set (Fin n → ℝ)}
    (hP : IsCompact P) (hne : P.Nonempty)
    (hnonneg : ∀ p ∈ P, 0 ≤ p) {d e : Fin n → ℝ} (hde : d ≤ e) :
    LeanMarx.Leontief.support P d ≤ LeanMarx.Leontief.support P e := by
  obtain ⟨p, hpP, hsup⟩ := LeanMarx.Leontief.support_attained hP hne d
  rw [hsup]
  calc p ⬝ᵥ d ≤ p ⬝ᵥ e := by
        simp only [dotProduct]
        exact Finset.sum_le_sum fun i _ =>
          mul_le_mul_of_nonneg_left (hde i) (hnonneg p hpP i)
    _ ≤ LeanMarx.Leontief.support P e := LeanMarx.Leontief.le_support hP hpP e

/-- Pairing a restricted price with a demand equals pairing the price with the
restricted demand. -/
theorem dotProduct_restrict {n : ℕ} (q d : Fin n → ℝ) (S : Finset (Fin n)) :
    restrict q S ⬝ᵥ d = q ⬝ᵥ restrict d S := by
  simp only [dotProduct]
  apply Finset.sum_congr rfl
  intro i _
  by_cases hi : i ∈ S <;> simp [restrict_apply, hi]

/-- Any coordinate set of size at most `k` extends to a coordinate set of size
exactly `k` when `k ≤ n`. -/
theorem exists_superset_card_eq {n : ℕ} {S : Finset (Fin n)} {k : ℕ}
    (hSk : S.card ≤ k) (hkn : k ≤ n) :
    ∃ S' : Finset (Fin n), S ⊆ S' ∧ S'.card = k := by
  classical
  have hle : k - S.card ≤ (Finset.univ \ S).card := by
    have hcard := Finset.card_sdiff_of_subset (s := S) (t := Finset.univ)
      (Finset.subset_univ S)
    simp only [Finset.card_univ, Fintype.card_fin] at hcard
    omega
  obtain ⟨T, hTsub, hTcard⟩ :=
    Finset.exists_subset_card_eq (s := Finset.univ \ S) (n := k - S.card) hle
  refine ⟨S ∪ T, ?_, ?_⟩
  · intro x hx
    exact Finset.mem_union.mpr (Or.inl hx)
  · have hdisj : Disjoint S T := by
      refine Finset.disjoint_left.mpr ?_
      intro x hxS hxT
      exact (Finset.mem_sdiff.mp (hTsub hxT)).2 hxS
    rw [Finset.card_union_of_disjoint hdisj, hTcard]
    omega

/-- Every price in the downward closure of `P` satisfies all sparse-demand
inequalities of order `k`. -/
theorem downwardClosure_subset_sparseOrderClosure {n : ℕ} {P : Set (Fin n → ℝ)}
    (hP : IsCompact P) (k : ℕ) :
    downwardClosure P ⊆ sparseOrderClosure P k := by
  rintro q ⟨hq0, p, hpP, hqp⟩
  refine ⟨hq0, ?_⟩
  intro d hd _
  have hdot : q ⬝ᵥ d ≤ p ⬝ᵥ d := by
    simp only [dotProduct]
    exact Finset.sum_le_sum fun i _ =>
      mul_le_mul_of_nonneg_right (hqp i) (hd i)
  exact hdot.trans (LeanMarx.Leontief.le_support hP hpP d)

/-- The sparse-order closure is antitone in the observation order. -/
theorem sparseOrderClosure_antitone {n : ℕ} (P : Set (Fin n → ℝ)) :
    Antitone (sparseOrderClosure P) := by
  intro a b hab q hq
  exact ⟨hq.1, fun d hd hcard => hq.2 d hd (le_trans hcard hab)⟩

/-- The sparse-order closure equals the coordinate-projection order set for
compact, nonempty, convex, nonnegative price sets. -/
theorem sparseOrderClosure_eq_projOrderSet {n : ℕ} {P : Set (Fin n → ℝ)}
    (hP : IsCompact P) (hne : P.Nonempty) (hconv : Convex ℝ P)
    (hnonneg : ∀ p ∈ P, 0 ≤ p) (k : ℕ) :
    sparseOrderClosure P k = projOrderSet (downwardClosure P) k := by
  ext q
  constructor
  · intro hq
    have hq0 : 0 ≤ q := hq.1
    refine ⟨hq0, ?_⟩
    intro S hS
    rw [mem_coordProj_restrict_iff]
    refine ⟨restrict q S, ?_, ?_⟩
    · rw [downwardClosure_eq_observableSet hP hne hconv hnonneg]
      refine ⟨restrict_nonneg hq0 S, ?_⟩
      intro d hd
      rw [dotProduct_restrict]
      have hcardS : (support (restrict d S)).card ≤ k := by
        calc (support (restrict d S)).card
            ≤ S.card := Finset.card_le_card (support_restrict_subset d S)
          _ ≤ k := hS
      have h1 : q ⬝ᵥ restrict d S ≤
          LeanMarx.Leontief.support P (restrict d S) :=
        hq.2 (restrict d S) (restrict_nonneg hd S) hcardS
      have h2 : LeanMarx.Leontief.support P (restrict d S) ≤
          LeanMarx.Leontief.support P d :=
        support_mono hP hne hnonneg (restrict_le_self hd S)
      exact h1.trans h2
    · intro i hi
      simp [restrict_apply, hi]
  · rintro ⟨hq0, hq⟩
    refine ⟨hq0, ?_⟩
    intro d hd hcard
    have hmem := hq (support d) hcard
    rw [mem_coordProj_restrict_iff] at hmem
    obtain ⟨p, hpK, hpq⟩ := hmem
    rcases hpK with ⟨_, p0, hp0P, hpp0⟩
    have hdot_eq : q ⬝ᵥ d = p ⬝ᵥ d := by
      simp only [dotProduct]
      apply Finset.sum_congr rfl
      intro i _
      by_cases hi : i ∈ support d
      · rw [hpq i hi]
      · have hzero : d i = 0 := by
          by_contra hne0
          exact hi ((mem_support d i).mpr hne0)
        simp [hzero]
    have hmono : p ⬝ᵥ d ≤ p0 ⬝ᵥ d := by
      simp only [dotProduct]
      exact Finset.sum_le_sum fun i _ =>
        mul_le_mul_of_nonneg_right (hpp0 i) (hd i)
    have hle := LeanMarx.Leontief.le_support hP hp0P d
    calc q ⬝ᵥ d = p ⬝ᵥ d := hdot_eq
      _ ≤ p0 ⬝ᵥ d := hmono
      _ ≤ LeanMarx.Leontief.support P d := hle

/-- When `k ≤ n`, testing every coordinate set of size at most `k` is
equivalent to testing the `k`-element coordinate sets. -/
theorem sparseOrderClosure_eq_projOrderSet_card {n : ℕ} {P : Set (Fin n → ℝ)}
    (hP : IsCompact P) (hne : P.Nonempty) (hconv : Convex ℝ P)
    (hnonneg : ∀ p ∈ P, 0 ≤ p) {k : ℕ} (hk : k ≤ n) :
    sparseOrderClosure P k =
      {q : Fin n → ℝ | 0 ≤ q ∧ ∀ S : Finset (Fin n), S.card = k →
        restrict q S ∈ coordProj (downwardClosure P) S} := by
  rw [sparseOrderClosure_eq_projOrderSet hP hne hconv hnonneg k]
  ext q
  constructor
  · intro hq
    refine ⟨hq.1, ?_⟩
    intro S hS
    exact hq.2 S (le_of_eq hS)
  · rintro ⟨hq0, hq⟩
    refine ⟨hq0, ?_⟩
    intro S hS
    obtain ⟨S', hSS', hS'card⟩ := exists_superset_card_eq hS hk
    have hmem := hq S' hS'card
    rw [mem_coordProj_restrict_iff] at hmem
    obtain ⟨p, hpK, hpq⟩ := hmem
    rw [mem_coordProj_restrict_iff]
    exact ⟨p, hpK, fun i hi => hpq i (hSS' hi)⟩

/-- Once the observation order is at least `n`, the sparse-order closure is the
downward closure itself. -/
theorem sparseOrderClosure_eq_downwardClosure {n : ℕ} {P : Set (Fin n → ℝ)}
    (hP : IsCompact P) (hne : P.Nonempty) (hconv : Convex ℝ P)
    (hnonneg : ∀ p ∈ P, 0 ≤ p) {k : ℕ} (hn : n ≤ k) :
    sparseOrderClosure P k = downwardClosure P := by
  ext q
  constructor
  · intro hq
    rw [downwardClosure_eq_observableSet hP hne hconv hnonneg]
    refine ⟨hq.1, ?_⟩
    intro d hd
    have hcard : (support d).card ≤ k := by
      calc (support d).card ≤ (Finset.univ : Finset (Fin n)).card :=
            Finset.card_le_card (Finset.subset_univ (support d))
        _ = n := by simp
        _ ≤ k := hn
    exact hq.2 d hd hcard
  · intro hq
    exact downwardClosure_subset_sparseOrderClosure hP k hq

/-- For a bounded production model, the sparse-order closure of its admissible
price set equals the coordinate-projection order set of its downward closure. -/
theorem P_sparseOrderClosure_eq_projOrderSet {n m : ℕ}
    (E : ProductionModel n m) (hbdd : Bornology.IsBounded E.P) (k : ℕ) :
    sparseOrderClosure E.P k = projOrderSet (downwardClosure E.P) k := by
  exact sparseOrderClosure_eq_projOrderSet (compact_P_of_bounded E hbdd)
    ⟨0, ProductionModel.zero_mem_P E⟩ (convex_P E)
    (fun p hp => ((ProductionModel.mem_P E p).mp hp).1) k

/-- For the capped cube with `k < n`, the all-ones price satisfies every
sparse-demand inequality of order `k` but is not in the downward closure. -/
theorem cappedCube_allOnes_mem_sparseOrderClosure {n k : ℕ} (hkn : k < n) :
    (fun _ : Fin n => (1 : ℝ)) ∈ sparseOrderClosure (cappedCube n k) k ∧
    (fun _ : Fin n => (1 : ℝ)) ∉ downwardClosure (cappedCube n k) := by
  constructor
  · refine ⟨?_, ?_⟩
    · intro i
      norm_num
    · intro d hd hcard
      have hdot : (fun _ : Fin n => (1 : ℝ)) ⬝ᵥ d = ∑ i : Fin n, d i := by
        simp [dotProduct]
      rw [hdot, support_cappedCube,
        cappedCubeCost_eq_sum_of_support_card_le (n := n) (k := k) hd hcard]
  · intro hmem
    rcases hmem with ⟨_, p, hpP, hle⟩
    rcases hpP with ⟨_, _, hpsum⟩
    have hsum_ones : (∑ i : Fin n, (fun _ : Fin n => (1 : ℝ)) i) = (n : ℝ) := by
      rw [Finset.sum_const, Finset.card_univ, Fintype.card_fin,
        nsmul_eq_mul, mul_one]
    have hle_sum : (n : ℝ) ≤ ∑ i : Fin n, p i := by
      calc (n : ℝ) = ∑ i : Fin n, (fun _ : Fin n => (1 : ℝ)) i := hsum_ones.symm
        _ ≤ ∑ i : Fin n, p i := Finset.sum_le_sum fun i _ => hle i
    have hkR : (k : ℝ) < (n : ℝ) := by exact_mod_cast hkn
    linarith

/-- The projection characterisation fails without convexity: the two coordinate
unit prices in `ℝ²` are compact, nonempty and nonnegative, and the midpoint
`(1/2, 1/2)` lies in `K_2` but not in the projection order set of `K`. -/
theorem projection_characterisation_needs_convexity :
    IsCompact axisPrices2 ∧ axisPrices2.Nonempty ∧
    (∀ p ∈ axisPrices2, 0 ≤ p) ∧
    halfPrice2 ∈ sparseOrderClosure axisPrices2 2 ∧
    halfPrice2 ∉ projOrderSet (downwardClosure axisPrices2) 2 := by
  have hcompact : IsCompact axisPrices2 := by
    have hfin : axisPrices2.Finite := by
      rw [show axisPrices2 = ({Pi.single (0 : Fin 2) (1 : ℝ)} ∪
          {Pi.single (1 : Fin 2) (1 : ℝ)} : Set (Fin 2 → ℝ)) by
        ext p
        simp only [axisPrices2, Set.mem_ofPred_eq, Set.mem_union,
          Set.mem_singleton_iff]]
      exact (Set.finite_singleton _).union (Set.finite_singleton _)
    exact hfin.isCompact
  have hne : axisPrices2.Nonempty :=
    ⟨Pi.single (0 : Fin 2) (1 : ℝ), Or.inl rfl⟩
  have hnonneg : ∀ p ∈ axisPrices2, 0 ≤ p := by
    rintro p (rfl | rfl) i
    · by_cases h : i = (0 : Fin 2) <;> simp [h]
    · by_cases h : i = (1 : Fin 2) <;> simp [h]
  have hdot_e0 : ∀ d : Fin 2 → ℝ,
      (Pi.single (0 : Fin 2) (1 : ℝ)) ⬝ᵥ d = d 0 := by
    intro d
    simp [dotProduct, Pi.single_apply]
  have hdot_e1 : ∀ d : Fin 2 → ℝ,
      (Pi.single (1 : Fin 2) (1 : ℝ)) ⬝ᵥ d = d 1 := by
    intro d
    simp [dotProduct, Pi.single_apply]
  have hsupport_axis : ∀ d : Fin 2 → ℝ,
      LeanMarx.Leontief.support axisPrices2 d = max (d 0) (d 1) := by
    intro d
    apply le_antisymm
    · obtain ⟨p, hpP, hEq⟩ :=
        LeanMarx.Leontief.support_attained hcompact hne d
      rw [hEq]
      rcases hpP with rfl | rfl
      · rw [hdot_e0]; exact le_max_left _ _
      · rw [hdot_e1]; exact le_max_right _ _
    · apply max_le
      · have h := LeanMarx.Leontief.le_support hcompact
          (p := Pi.single (0 : Fin 2) (1 : ℝ)) (Or.inl rfl) d
        rwa [hdot_e0] at h
      · have h := LeanMarx.Leontief.le_support hcompact
          (p := Pi.single (1 : Fin 2) (1 : ℝ)) (Or.inr rfl) d
        rwa [hdot_e1] at h
  have hhalf_dot : ∀ d : Fin 2 → ℝ,
      halfPrice2 ⬝ᵥ d = (d 0 + d 1) / 2 := by
    intro d
    simp [dotProduct, halfPrice2, Fin.sum_univ_two]
    ring
  refine ⟨hcompact, hne, hnonneg, ?_, ?_⟩
  · refine ⟨?_, ?_⟩
    · intro i
      norm_num [halfPrice2]
    · intro d _ _
      rw [hhalf_dot d, hsupport_axis d]
      linarith [le_max_left (d 0) (d 1), le_max_right (d 0) (d 1)]
  · intro hq
    have hmemS := hq.2 (Finset.univ : Finset (Fin 2)) (by simp)
    rw [mem_coordProj_restrict_iff] at hmemS
    obtain ⟨p, hpK, hpq⟩ := hmemS
    rcases hpK with ⟨_, p0, hp0P, hpp0⟩
    have hp_eq : p = halfPrice2 := by
      funext i
      exact (hpq i (Finset.mem_univ i)).symm
    rcases hp0P with h01 | h01
    · have h := hpp0 (1 : Fin 2)
      rw [hp_eq] at h
      have h' : (1 : ℝ) / 2 ≤ 0 := by
        simpa [halfPrice2, h01, Pi.single_apply] using h
      norm_num at h'
    · have h := hpp0 (0 : Fin 2)
      rw [hp_eq] at h
      have h' : (1 : ℝ) / 2 ≤ 0 := by
        simpa [halfPrice2, h01, Pi.single_apply] using h
      norm_num at h'

end Production
end LeanMarx
