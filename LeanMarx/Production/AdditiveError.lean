import Mathlib
import LeanMarx.Production.Leontief
import LeanMarx.Production.SharpExample

/-!
# Error bound for the additive labour valuation

For a price set `P`, the additive valuation error is
`Δ(P) = ∑ i C(e_i) - C(1)`, where `C` is the support function of `P`.
This module bounds `u ⬝ᵥ d - C(d)` by `‖d‖ * Δ(P)` for nonnegative demands,
shows the bound is sharp on the capped cube at the all-ones demand, and
characterises vanishing additive error via the one-valuation diagnostic.
-/

open Matrix

namespace LeanMarx.Production

/-- The additive valuation error `Δ(P) = ∑ i C(e_i) - C(1)` of the support
function `C = LeanMarx.Leontief.support P` of a price set `P`.

The reading of `C` as a minimum labour cost rests on linear-programming
duality, which is not proved here; this module uses only the support
function. -/
noncomputable def additiveError {ι : Type*} [Fintype ι] [DecidableEq ι]
    (P : Set (ι → ℝ)) : ℝ :=
  (∑ i : ι, LeanMarx.Leontief.supportVector P i)
    - LeanMarx.Leontief.support P (fun _ : ι => (1 : ℝ))

theorem additiveError_bound
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty)
    {d : ι → ℝ} (hd : LeanMarx.Leontief.VecNonneg d) :
    0 ≤ LeanMarx.Leontief.supportVector P ⬝ᵥ d
          - LeanMarx.Leontief.support P d ∧
    LeanMarx.Leontief.supportVector P ⬝ᵥ d
          - LeanMarx.Leontief.support P d
        ≤ ‖d‖ * additiveError P := by
  constructor
  · exact sub_nonneg.mpr
      (LeanMarx.Leontief.support_le_dot_supportVector hP hne hd)
  · let w : ι → ℝ := (fun _ : ι => ‖d‖) - d
    have hw : LeanMarx.Leontief.VecNonneg w := by
      intro i
      have hdi_abs : |d i| ≤ ‖d‖ := by
        simpa [Real.norm_eq_abs] using norm_le_pi_norm d i
      have hdi : d i ≤ ‖d‖ := le_trans (le_abs_self (d i)) hdi_abs
      change 0 ≤ ‖d‖ - d i
      linarith
    obtain ⟨p, hpP, hsup⟩ :=
      LeanMarx.Leontief.support_attained hP hne (fun _ : ι => (1 : ℝ))
    have dot_const : ∀ (v : ι → ℝ) (a : ℝ),
        v ⬝ᵥ (fun _ : ι => a) = a * ∑ i : ι, v i := by
      intro v a
      unfold dotProduct
      rw [Finset.mul_sum]
      exact Finset.sum_congr rfl (fun i _ => by
        change v i * a = a * v i
        exact mul_comm (v i) a)
    have hp1 : p ⬝ᵥ (fun _ : ι => (1 : ℝ)) =
        LeanMarx.Leontief.support P (fun _ : ι => (1 : ℝ)) := hsup.symm
    have hpconst : p ⬝ᵥ (fun _ : ι => ‖d‖) =
        ‖d‖ * LeanMarx.Leontief.support P (fun _ : ι => (1 : ℝ)) := by
      have hsum : (∑ i : ι, p i) =
          LeanMarx.Leontief.support P (fun _ : ι => (1 : ℝ)) := by
        rw [← hp1]
        simp [dotProduct]
      rw [dot_const p ‖d‖, hsum]
    have hsplit : p ⬝ᵥ (fun _ : ι => ‖d‖) = p ⬝ᵥ d + p ⬝ᵥ w := by
      have hdadd : (fun _ : ι => ‖d‖) = d + w := by
        funext i
        change ‖d‖ = d i + (‖d‖ - d i)
        ring
      rw [hdadd, dotProduct_add]
    have hsw : LeanMarx.Leontief.supportVector P ⬝ᵥ w =
        ‖d‖ * (∑ i : ι, LeanMarx.Leontief.supportVector P i)
          - LeanMarx.Leontief.supportVector P ⬝ᵥ d := by
      have hwdef : w = (fun _ : ι => ‖d‖) - d := rfl
      rw [hwdef, dotProduct_sub,
        dot_const (LeanMarx.Leontief.supportVector P) ‖d‖]
    have hle1 : p ⬝ᵥ d ≤ LeanMarx.Leontief.support P d :=
      LeanMarx.Leontief.le_support hP hpP d
    have hle2 : p ⬝ᵥ w ≤ LeanMarx.Leontief.supportVector P ⬝ᵥ w := by
      have hle_sup : p ⬝ᵥ w ≤ LeanMarx.Leontief.support P w :=
        LeanMarx.Leontief.le_support hP hpP w
      have hle_vec : LeanMarx.Leontief.support P w ≤
          LeanMarx.Leontief.supportVector P ⬝ᵥ w :=
        LeanMarx.Leontief.support_le_dot_supportVector hP hne hw
      linarith only [hle_sup, hle_vec]
    have hle : p ⬝ᵥ (fun _ : ι => ‖d‖) ≤
        LeanMarx.Leontief.support P d
          + LeanMarx.Leontief.supportVector P ⬝ᵥ w := by
      rw [hsplit]
      linarith only [hle1, hle2]
    rw [hpconst, hsw] at hle
    unfold additiveError
    rw [mul_sub]
    linarith only [hle]

theorem additiveError_nonneg
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) :
    0 ≤ additiveError P := by
  have hd : LeanMarx.Leontief.VecNonneg (fun _ : ι => (1 : ℝ)) := by
    intro i
    norm_num
  have hle := LeanMarx.Leontief.support_le_dot_supportVector hP hne hd
  have hdot : LeanMarx.Leontief.supportVector P ⬝ᵥ (fun _ : ι => (1 : ℝ)) =
      ∑ i : ι, LeanMarx.Leontief.supportVector P i := by
    simp [dotProduct]
  rw [hdot] at hle
  unfold additiveError
  linarith only [hle]

theorem cappedCube_isCompact (n k : ℕ) :
    IsCompact (cappedCube n k) := by
  have hbox : IsCompact
      (Set.univ.pi (fun _ : Fin n => Set.Icc (0 : ℝ) 1)) :=
    isCompact_univ_pi fun _ => isCompact_Icc
  have hclosed : IsClosed
      {p : Fin n → ℝ | ∑ i : Fin n, p i ≤ (k : ℝ)} :=
    isClosed_le (by fun_prop) continuous_const
  have heq : cappedCube n k =
      Set.univ.pi (fun _ : Fin n => Set.Icc (0 : ℝ) 1) ∩
        {p : Fin n → ℝ | ∑ i : Fin n, p i ≤ (k : ℝ)} := by
    ext p
    simp only [cappedCube, Set.mem_ofPred_eq, Set.mem_inter_iff,
      Set.mem_univ_pi, Set.mem_Icc]
    constructor
    · rintro ⟨h0, h1, hsum⟩
      exact ⟨fun i => ⟨h0 i, h1 i⟩, hsum⟩
    · rintro ⟨h, hsum⟩
      exact ⟨fun i => (h i).1, fun i => (h i).2, hsum⟩
  rw [heq]
  exact hbox.inter_right hclosed

theorem cappedCube_nonempty (n k : ℕ) :
    (cappedCube n k).Nonempty := by
  exact ⟨0, zero_mem_cappedCube n k⟩

theorem support_cappedCube (n k : ℕ) (d : Fin n → ℝ) :
    LeanMarx.Leontief.support (cappedCube n k) d =
      cappedCubeCost n k d := by
  have hfun : (fun p : Fin n → ℝ => p ⬝ᵥ d) =
      (fun p : Fin n → ℝ => priceValue n p d) := by
    funext p
    simp [dotProduct, priceValue]
  unfold LeanMarx.Leontief.support cappedCubeCost
  rw [hfun]

theorem supportVector_cappedCube {n k : ℕ} (hk : 1 ≤ k) :
    LeanMarx.Leontief.supportVector (cappedCube n k) =
      (fun _ : Fin n => (1 : ℝ)) := by
  funext i
  change LeanMarx.Leontief.support (cappedCube n k)
    (Pi.single i (1 : ℝ)) = 1
  rw [support_cappedCube]
  have hval : ∀ p : Fin n → ℝ,
      priceValue n p (Pi.single i (1 : ℝ)) = p i := by
    intro p
    unfold priceValue
    rw [Finset.sum_eq_single i]
    · simp [Pi.single_eq_same]
    · intro j _ hji
      simp [Pi.single_eq_of_ne hji]
    · intro hi
      exact absurd (Finset.mem_univ i) hi
  apply le_antisymm
  · refine cappedCubeCost_le ?_
    intro p hp
    rw [hval p]
    exact hp.2.1 i
  · let p0 : Fin n → ℝ := Pi.single i (1 : ℝ)
    have hp0 : p0 ∈ cappedCube n k := by
      refine ⟨?_, ?_, ?_⟩
      · intro j
        by_cases hj : j = i
        · subst hj
          simp [p0, Pi.single_eq_same]
        · simp [p0, Pi.single_eq_of_ne hj]
      · intro j
        by_cases hj : j = i
        · subst hj
          simp [p0, Pi.single_eq_same]
        · simp [p0, Pi.single_eq_of_ne hj]
      · have hsum : (∑ j : Fin n, p0 j) = (1 : ℝ) := by
          dsimp [p0]
          rw [Finset.sum_eq_single i]
          · simp [Pi.single_eq_same]
          · intro j _ hji
            simp [Pi.single_eq_of_ne hji]
          · intro hi
            exact absurd (Finset.mem_univ i) hi
        rw [hsum]
        exact_mod_cast hk
    have hle := le_cappedCubeCost (n := n) (k := k)
      (d := Pi.single i (1 : ℝ)) hp0
    have hpval : priceValue n p0 (Pi.single i (1 : ℝ)) = (1 : ℝ) := by
      rw [hval p0]
      simp [p0, Pi.single_eq_same]
    rw [hpval] at hle
    exact hle

theorem additiveError_cappedCube {n k : ℕ} (hk : 1 ≤ k) (hkn : k ≤ n) :
    additiveError (cappedCube n k) = (n : ℝ) - (k : ℝ) := by
  unfold additiveError
  rw [supportVector_cappedCube hk, support_cappedCube]
  have hcost : cappedCubeCost n k (fun _ : Fin n => (1 : ℝ)) = (k : ℝ) := by
    rw [← economyTwoCost_apply]
    exact economyTwoCost_one hk hkn
  rw [hcost]
  have hsum : (∑ i : Fin n, (fun _ : Fin n => (1 : ℝ)) i) = (n : ℝ) := by
    have h : (∑ i : Fin n, (fun _ : Fin n => (1 : ℝ)) i) =
        ∑ _ : Fin n, (1 : ℝ) :=
      Finset.sum_congr rfl (fun i _ => by norm_num)
    rw [h]
    rw [Finset.sum_const, Finset.card_univ, Fintype.card_fin,
      nsmul_eq_mul, mul_one]
  rw [hsum]

theorem cappedCube_sharp_eq {n k : ℕ} (hk : 1 ≤ k) (hkn : k ≤ n) :
    LeanMarx.Leontief.supportVector (cappedCube n k) ⬝ᵥ
        (fun _ : Fin n => (1 : ℝ))
      - LeanMarx.Leontief.support (cappedCube n k)
        (fun _ : Fin n => (1 : ℝ))
      = ‖(fun _ : Fin n => (1 : ℝ))‖ *
          additiveError (cappedCube n k) := by
  have hn : 0 < n := by omega
  have hnorm : ‖(fun _ : Fin n => (1 : ℝ))‖ = 1 := by
    apply le_antisymm
    · rw [pi_norm_le_iff_of_nonneg (by norm_num : (0 : ℝ) ≤ 1)]
      intro i
      simp
    · have h := norm_le_pi_norm (fun _ : Fin n => (1 : ℝ)) (⟨0, hn⟩ : Fin n)
      simpa using h
  have hdot : (fun _ : Fin n => (1 : ℝ)) ⬝ᵥ
      (fun _ : Fin n => (1 : ℝ)) = (n : ℝ) := by
    have h : (fun _ : Fin n => (1 : ℝ)) ⬝ᵥ
        (fun _ : Fin n => (1 : ℝ)) = ∑ _ : Fin n, (1 : ℝ) := by
      simp only [dotProduct]
      exact Finset.sum_congr rfl (fun i _ => by norm_num)
    rw [h]
    rw [Finset.sum_const, Finset.card_univ, Fintype.card_fin,
      nsmul_eq_mul, mul_one]
  have hcost : cappedCubeCost n k (fun _ : Fin n => (1 : ℝ)) = (k : ℝ) := by
    rw [← economyTwoCost_apply]
    exact economyTwoCost_one hk hkn
  rw [supportVector_cappedCube hk, support_cappedCube, hdot, hcost,
    additiveError_cappedCube hk hkn, hnorm]
  ring

theorem cappedCube_3_2_sharp :
    IsCompact (cappedCube 3 2) ∧
    (cappedCube 3 2).Nonempty ∧
    LeanMarx.Leontief.VecNonneg (fun _ : Fin 3 => (1 : ℝ)) ∧
    additiveError (cappedCube 3 2) = 1 ∧
    LeanMarx.Leontief.supportVector (cappedCube 3 2) ⬝ᵥ
        (fun _ : Fin 3 => (1 : ℝ))
      - LeanMarx.Leontief.support (cappedCube 3 2)
        (fun _ : Fin 3 => (1 : ℝ))
      = ‖(fun _ : Fin 3 => (1 : ℝ))‖ *
          additiveError (cappedCube 3 2) := by
  refine ⟨cappedCube_isCompact 3 2, cappedCube_nonempty 3 2, ?_, ?_, ?_⟩
  · intro i
    norm_num
  · have h := additiveError_cappedCube (n := 3) (k := 2)
      (by norm_num) (by norm_num)
    norm_num at h
    exact h
  · exact cappedCube_sharp_eq (n := 3) (k := 2)
      (by norm_num) (by norm_num)

theorem support_eq_dot_of_additiveError_eq_zero
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty)
    (hΔ : additiveError P = 0) {d : ι → ℝ}
    (hd : LeanMarx.Leontief.VecNonneg d) :
    LeanMarx.Leontief.support P d =
      LeanMarx.Leontief.supportVector P ⬝ᵥ d := by
  have hbound := additiveError_bound hP hne hd
  have hle0 : LeanMarx.Leontief.supportVector P ⬝ᵥ d
      - LeanMarx.Leontief.support P d ≤ 0 := by
    have h := hbound.2
    rw [hΔ, mul_zero] at h
    exact h
  have hge0 : 0 ≤ LeanMarx.Leontief.supportVector P ⬝ᵥ d
      - LeanMarx.Leontief.support P d := hbound.1
  have heq : LeanMarx.Leontief.supportVector P ⬝ᵥ d
      - LeanMarx.Leontief.support P d = 0 := le_antisymm hle0 hge0
  exact (sub_eq_zero.mp heq).symm

theorem additiveError_eq_zero_iff
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} :
    additiveError P = 0 ↔
      LeanMarx.Leontief.support P (fun _ : ι => (1 : ℝ)) =
        ∑ i : ι,
          LeanMarx.Leontief.support P (Pi.single i (1 : ℝ)) := by
  unfold additiveError
  simp only [LeanMarx.Leontief.supportVector]
  constructor
  · intro h
    exact (sub_eq_zero.mp h).symm
  · intro h
    exact sub_eq_zero.mpr h.symm

theorem additiveError_eq_zero_iff_forall
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) :
    additiveError P = 0 ↔
      ∀ d : ι → ℝ, LeanMarx.Leontief.VecNonneg d →
        LeanMarx.Leontief.support P d =
          LeanMarx.Leontief.supportVector P ⬝ᵥ d := by
  constructor
  · intro hΔ d hd
    exact support_eq_dot_of_additiveError_eq_zero hP hne hΔ hd
  · intro hall
    rw [additiveError_eq_zero_iff]
    have hones : LeanMarx.Leontief.VecNonneg (fun _ : ι => (1 : ℝ)) := by
      intro i
      norm_num
    have h := hall (fun _ : ι => (1 : ℝ)) hones
    have hdot : LeanMarx.Leontief.supportVector P ⬝ᵥ (fun _ : ι => (1 : ℝ)) =
        ∑ i : ι, LeanMarx.Leontief.support P (Pi.single i (1 : ℝ)) := by
      simp [dotProduct, LeanMarx.Leontief.supportVector]
    rw [h, hdot]

theorem additiveError_eq_zero_iff_supportVector_mem
    {ι : Type*} [Fintype ι] [DecidableEq ι]
    {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) :
    additiveError P = 0 ↔ LeanMarx.Leontief.supportVector P ∈ P := by
  have h1 := additiveError_eq_zero_iff (P := P)
  have h2 := LeanMarx.Leontief.supportVector_mem_iff_support_sum_eq hP hne
  exact h1.trans h2.symm
