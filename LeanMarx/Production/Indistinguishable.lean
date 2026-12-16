import Mathlib
import LeanMarx.Production.Basic
import LeanMarx.Production.Leontief

open Matrix

namespace LeanMarx
namespace Production

/-- The square price set `P = [0, 1]^2`. -/
def squarePriceSet : Set (Fin 2 → ℝ) :=
  Set.Icc (0 : Fin 2 → ℝ) (fun _ : Fin 2 => (1 : ℝ))

/-- The triangle price set `P' = {0 ≤ p₁ ≤ p₂ ≤ 1}`. -/
def trianglePriceSet : Set (Fin 2 → ℝ) :=
  {p | 0 ≤ p ∧ p 0 ≤ p 1 ∧ p 1 ≤ 1}

/-- The three-activity model: unit-labour production of each good and the
zero-labour conversion of good 2 into good 1. -/
def conversionModel : ProductionModel 2 3 where
  A := fun i j => if j = 2 ∧ i = 1 then (1 : ℝ) else 0
  B := fun i j => if (j = 0 ∧ i = 0) ∨ (j = 1 ∧ i = 1) ∨ (j = 2 ∧ i = 0)
    then (1 : ℝ) else 0
  labour := fun j => if j = 2 then (0 : ℝ) else 1
  nonnegA := by intro i j; split_ifs <;> norm_num
  nonnegB := by intro i j; split_ifs <;> norm_num
  nonnegLabour := by intro j; split_ifs <;> norm_num

/-- The first bundle `(2, 0)`. -/
def bundleX : Fin 2 → ℝ := ![2, 0]

/-- The second bundle `(0, 1)`. -/
def bundleY : Fin 2 → ℝ := ![0, 1]

/-- The support function `C_P(d) = sup_{p ∈ P} pᵀ d`. -/
noncomputable def priceSupport {ι : Type*} [Fintype ι]
    (P : Set (ι → ℝ)) (d : ι → ℝ) : ℝ :=
  LeanMarx.Leontief.support P d

/-- The seminorm `z ↦ max_{p ∈ P} |pᵀ z|`. -/
noncomputable def bundleSeminorm {ι : Type*} [Fintype ι]
    (P : Set (ι → ℝ)) (z : ι → ℝ) : ℝ :=
  sSup ((fun p : ι → ℝ => |p ⬝ᵥ z|) '' P)

/-- The bundle distance `d_P(x, y) = max_{p ∈ P} |pᵀ (x - y)|`. -/
noncomputable def bundleDistance {ι : Type*} [Fintype ι]
    (P : Set (ι → ℝ)) (x y : ι → ℝ) : ℝ :=
  bundleSeminorm P (x - y)

/-- The orthogonal complement `(span P)⊥` of a set of prices. -/
def orthogonalComplement {ι : Type*} [Fintype ι]
    (P : Set (ι → ℝ)) : Set (ι → ℝ) :=
  {z | ∀ p ∈ Submodule.span ℝ P, p ⬝ᵥ z = 0}

theorem conversionModel_P_eq_trianglePriceSet : conversionModel.P = trianglePriceSet := by
  ext p
  constructor
  · intro hp
    rw [ProductionModel.mem_P] at hp
    obtain ⟨hp0, hle⟩ := hp
    have hle0 := hle 0
    have hle1 := hle 1
    have hle2 := hle 2
    unfold ProductionModel.M at hle0 hle1 hle2
    simp only [Matrix.transpose_apply, Matrix.mulVec, dotProduct,
      Fin.sum_univ_two, Matrix.sub_apply] at hle0 hle1 hle2
    simp [conversionModel] at hle0 hle1 hle2
    rw [trianglePriceSet]
    exact ⟨hp0, by linarith, by linarith⟩
  · intro hp
    rw [trianglePriceSet] at hp
    obtain ⟨hp0, hp01, hp1le⟩ := hp
    rw [ProductionModel.mem_P]
    refine ⟨hp0, ?_⟩
    intro j
    fin_cases j
    · unfold ProductionModel.M
      simp only [Matrix.transpose_apply, Matrix.mulVec, dotProduct,
        Fin.sum_univ_two, Matrix.sub_apply]
      simp [conversionModel]
      linarith
    · unfold ProductionModel.M
      simp only [Matrix.transpose_apply, Matrix.mulVec, dotProduct,
        Fin.sum_univ_two, Matrix.sub_apply]
      simp [conversionModel]
      linarith
    · unfold ProductionModel.M
      simp only [Matrix.transpose_apply, Matrix.mulVec, dotProduct,
        Fin.sum_univ_two, Matrix.sub_apply]
      simp [conversionModel]
      linarith

theorem priceSupport_square_eq_conversion (d : Fin 2 → ℝ) (hd : 0 ≤ d) : priceSupport squarePriceSet d = priceSupport conversionModel.P d := by
  have hdot_one : ∀ p : Fin 2 → ℝ, p ⬝ᵥ d = p 0 * d 0 + p 1 * d 1 := by
    intro p
    simp [dotProduct, Fin.sum_univ_two]
  have hsq : LeanMarx.Leontief.support squarePriceSet d = d 0 + d 1 := by
    have hbound : ∀ p ∈ squarePriceSet, p ⬝ᵥ d ≤ d 0 + d 1 := by
      intro p hp
      rw [squarePriceSet, Set.mem_Icc] at hp
      obtain ⟨hp0, hp1⟩ := hp
      rw [hdot_one p]
      have h0 : p 0 * d 0 ≤ 1 * d 0 :=
        mul_le_mul_of_nonneg_right (hp1 0) (hd 0)
      have h1 : p 1 * d 1 ≤ 1 * d 1 :=
        mul_le_mul_of_nonneg_right (hp1 1) (hd 1)
      calc
        p 0 * d 0 + p 1 * d 1 ≤ 1 * d 0 + 1 * d 1 := add_le_add h0 h1
        _ = d 0 + d 1 := by ring
    have hmem : (![ (1 : ℝ), 1] : Fin 2 → ℝ) ∈ squarePriceSet := by
      rw [squarePriceSet, Set.mem_Icc]
      constructor
      · intro i; fin_cases i <;> simp
      · intro i; fin_cases i <;> simp
    have hval : (![ (1 : ℝ), 1] : Fin 2 → ℝ) ⬝ᵥ d = d 0 + d 1 := by
      rw [hdot_one]
      simp
    unfold LeanMarx.Leontief.support
    apply le_antisymm
    · apply Real.sSup_le
      · rintro _ ⟨p, hp, rfl⟩
        exact hbound p hp
      · exact add_nonneg (hd 0) (hd 1)
    · have hbd : BddAbove ((fun p : Fin 2 → ℝ => p ⬝ᵥ d) '' squarePriceSet) :=
        ⟨d 0 + d 1, by rintro _ ⟨p, hp, rfl⟩; exact hbound p hp⟩
      exact le_csSup hbd ⟨![ (1 : ℝ), 1], hmem, hval⟩
  have htri : LeanMarx.Leontief.support trianglePriceSet d = d 0 + d 1 := by
    have hbound : ∀ p ∈ trianglePriceSet, p ⬝ᵥ d ≤ d 0 + d 1 := by
      intro p hp
      rw [trianglePriceSet] at hp
      obtain ⟨hp0, hp01, hp1le⟩ := hp
      rw [hdot_one p]
      have h0 : p 0 * d 0 ≤ 1 * d 0 :=
        mul_le_mul_of_nonneg_right (le_trans hp01 hp1le) (hd 0)
      have h1 : p 1 * d 1 ≤ 1 * d 1 :=
        mul_le_mul_of_nonneg_right hp1le (hd 1)
      calc
        p 0 * d 0 + p 1 * d 1 ≤ 1 * d 0 + 1 * d 1 := add_le_add h0 h1
        _ = d 0 + d 1 := by ring
    have hmem : (![ (1 : ℝ), 1] : Fin 2 → ℝ) ∈ trianglePriceSet := by
      rw [trianglePriceSet]
      refine ⟨?_, ?_, ?_⟩
      · intro i; fin_cases i <;> simp
      · simp
      · simp
    have hval : (![ (1 : ℝ), 1] : Fin 2 → ℝ) ⬝ᵥ d = d 0 + d 1 := by
      rw [hdot_one]
      simp
    unfold LeanMarx.Leontief.support
    apply le_antisymm
    · apply Real.sSup_le
      · rintro _ ⟨p, hp, rfl⟩
        exact hbound p hp
      · exact add_nonneg (hd 0) (hd 1)
    · have hbd : BddAbove ((fun p : Fin 2 → ℝ => p ⬝ᵥ d) '' trianglePriceSet) :=
        ⟨d 0 + d 1, by rintro _ ⟨p, hp, rfl⟩; exact hbound p hp⟩
      exact le_csSup hbd ⟨![ (1 : ℝ), 1], hmem, hval⟩
  unfold priceSupport
  rw [conversionModel_P_eq_trianglePriceSet, hsq, htri]

theorem bundleSeminorm_attained {ι : Type*} [Fintype ι] {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) (z : ι → ℝ) : ∃ p ∈ P, bundleSeminorm P z = |p ⬝ᵥ z| := by
  obtain ⟨p, hpP, hmax⟩ := hP.exists_isMaxOn hne
    (by fun_prop : ContinuousOn (fun p : ι → ℝ => |p ⬝ᵥ z|) P)
  refine ⟨p, hpP, ?_⟩
  unfold bundleSeminorm
  apply le_antisymm
  · apply csSup_le
    · exact ⟨|p ⬝ᵥ z|, ⟨p, hpP, rfl⟩⟩
    · rintro _ ⟨q, hq, rfl⟩
      exact hmax hq
  · apply le_csSup
    · exact ⟨|p ⬝ᵥ z|, by
        rintro _ ⟨q, hq, rfl⟩
        exact hmax hq⟩
    · exact ⟨p, hpP, rfl⟩

theorem bundleSeminorm_nonneg {ι : Type*} [Fintype ι] {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) (z : ι → ℝ) : 0 ≤ bundleSeminorm P z := by
  obtain ⟨p, _, hp⟩ := bundleSeminorm_attained hP hne z
  rw [hp]
  exact abs_nonneg _

theorem bundleSeminorm_zero {ι : Type*} [Fintype ι] (P : Set (ι → ℝ)) : bundleSeminorm P (0 : ι → ℝ) = 0 := by
  have hzero : ∀ x ∈ (fun p : ι → ℝ => |p ⬝ᵥ (0 : ι → ℝ)|) '' P, x ≤ 0 := by
    rintro _ ⟨p, _, rfl⟩
    simp
  unfold bundleSeminorm
  have hle : sSup ((fun p : ι → ℝ => |p ⬝ᵥ (0 : ι → ℝ)|) '' P) ≤ 0 :=
    Real.sSup_le hzero (le_refl 0)
  apply le_antisymm hle
  by_cases hne : P.Nonempty
  · obtain ⟨p, hp⟩ := hne
    have hmem : (0 : ℝ) ∈ (fun p : ι → ℝ => |p ⬝ᵥ (0 : ι → ℝ)|) '' P :=
      ⟨p, hp, by simp⟩
    exact le_csSup ⟨0, hzero⟩ hmem
  · have hPempty : P = ∅ := by
      ext x
      exact ⟨fun hx => hne ⟨x, hx⟩, fun h => h.elim⟩
    rw [hPempty]
    simp

theorem bundleSeminorm_smul {ι : Type*} [Fintype ι] {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) (a : ℝ) (z : ι → ℝ) : bundleSeminorm P (a • z) = |a| * bundleSeminorm P z := by
  have hbdd_z : BddAbove ((fun p : ι → ℝ => |p ⬝ᵥ z|) '' P) :=
    hP.bddAbove_image (by fun_prop : ContinuousOn (fun p : ι → ℝ => |p ⬝ᵥ z|) P)
  have hbdd_az : BddAbove ((fun p : ι → ℝ => |p ⬝ᵥ (a • z)|) '' P) :=
    hP.bddAbove_image (by fun_prop : ContinuousOn (fun p : ι → ℝ => |p ⬝ᵥ (a • z)|) P)
  have hscale : ∀ p : ι → ℝ, |p ⬝ᵥ (a • z)| = |a| * |p ⬝ᵥ z| := by
    intro p
    rw [dotProduct_smul, smul_eq_mul, abs_mul]
  have hznonneg : 0 ≤ sSup ((fun p : ι → ℝ => |p ⬝ᵥ z|) '' P) := by
    simpa [bundleSeminorm] using bundleSeminorm_nonneg hP hne z
  unfold bundleSeminorm
  apply le_antisymm
  · apply Real.sSup_le
    · rintro _ ⟨p, hp, rfl⟩
      dsimp only
      rw [hscale p]
      exact mul_le_mul_of_nonneg_left (le_csSup hbdd_z ⟨p, hp, rfl⟩) (abs_nonneg a)
    · exact mul_nonneg (abs_nonneg a) hznonneg
  · obtain ⟨p, hpP, hpat⟩ := bundleSeminorm_attained hP hne z
    have hpat' : sSup ((fun p : ι → ℝ => |p ⬝ᵥ z|) '' P) = |p ⬝ᵥ z| := by
      simpa [bundleSeminorm] using hpat
    have hmem : |a| * sSup ((fun p : ι → ℝ => |p ⬝ᵥ z|) '' P) ∈
        (fun p : ι → ℝ => |p ⬝ᵥ (a • z)|) '' P := by
      refine ⟨p, hpP, ?_⟩
      dsimp only
      rw [hscale p, hpat']
    exact le_csSup hbdd_az hmem

theorem bundleSeminorm_add_le {ι : Type*} [Fintype ι] {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) (z w : ι → ℝ) : bundleSeminorm P (z + w) ≤ bundleSeminorm P z + bundleSeminorm P w := by
  have hbdd_z : BddAbove ((fun p : ι → ℝ => |p ⬝ᵥ z|) '' P) :=
    hP.bddAbove_image (by fun_prop : ContinuousOn (fun p : ι → ℝ => |p ⬝ᵥ z|) P)
  have hbdd_w : BddAbove ((fun p : ι → ℝ => |p ⬝ᵥ w|) '' P) :=
    hP.bddAbove_image (by fun_prop : ContinuousOn (fun p : ι → ℝ => |p ⬝ᵥ w|) P)
  have hznonneg : 0 ≤ sSup ((fun p : ι → ℝ => |p ⬝ᵥ z|) '' P) := by
    simpa [bundleSeminorm] using bundleSeminorm_nonneg hP hne z
  have hwnonneg : 0 ≤ sSup ((fun p : ι → ℝ => |p ⬝ᵥ w|) '' P) := by
    simpa [bundleSeminorm] using bundleSeminorm_nonneg hP hne w
  unfold bundleSeminorm
  apply Real.sSup_le
  · rintro _ ⟨p, hp, rfl⟩
    dsimp only
    rw [dotProduct_add]
    calc
      |p ⬝ᵥ z + p ⬝ᵥ w| ≤ |p ⬝ᵥ z| + |p ⬝ᵥ w| := abs_add_le _ _
      _ ≤ sSup ((fun p : ι → ℝ => |p ⬝ᵥ z|) '' P) +
          sSup ((fun p : ι → ℝ => |p ⬝ᵥ w|) '' P) :=
        add_le_add (le_csSup hbdd_z ⟨p, hp, rfl⟩) (le_csSup hbdd_w ⟨p, hp, rfl⟩)
  · exact add_nonneg hznonneg hwnonneg

theorem bundleDistance_self {ι : Type*} [Fintype ι] (P : Set (ι → ℝ)) (x : ι → ℝ) : bundleDistance P x x = 0 := by
  unfold bundleDistance
  rw [sub_self]
  exact bundleSeminorm_zero P

theorem bundleDistance_symm {ι : Type*} [Fintype ι] (P : Set (ι → ℝ)) (x y : ι → ℝ) : bundleDistance P x y = bundleDistance P y x := by
  unfold bundleDistance bundleSeminorm
  have hfun : (fun p : ι → ℝ => |p ⬝ᵥ (y - x)|) =
      (fun p : ι → ℝ => |p ⬝ᵥ (x - y)|) := by
    funext p
    rw [← neg_sub x y, dotProduct_neg, abs_neg]
  rw [hfun]

theorem bundleDistance_triangle {ι : Type*} [Fintype ι] {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) (x y z : ι → ℝ) : bundleDistance P x z ≤ bundleDistance P x y + bundleDistance P y z := by
  unfold bundleDistance
  have hdecomp : x - z = (x - y) + (y - z) := by abel
  rw [hdecomp]
  exact bundleSeminorm_add_le hP hne (x - y) (y - z)

theorem bundleDistance_smul {ι : Type*} [Fintype ι] {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) (a : ℝ) (x y : ι → ℝ) : bundleDistance P (a • x) (a • y) = |a| * bundleDistance P x y := by
  unfold bundleDistance
  rw [← smul_sub]
  exact bundleSeminorm_smul hP hne a (x - y)

theorem bundleKernel_eq_orthogonalComplement {ι : Type*} [Fintype ι] {P : Set (ι → ℝ)} (hP : IsCompact P) (hne : P.Nonempty) : {z : ι → ℝ | bundleSeminorm P z = 0} = orthogonalComplement P := by
  ext z
  constructor
  · intro hz
    change bundleSeminorm P z = 0 at hz
    unfold orthogonalComplement
    change ∀ p ∈ Submodule.span ℝ P, p ⬝ᵥ z = 0
    intro p hp
    refine Submodule.span_induction (p := fun q _ => q ⬝ᵥ z = 0) ?_ ?_ ?_ ?_ hp
    · intro q hq
      have hbdd : BddAbove ((fun r : ι → ℝ => |r ⬝ᵥ z|) '' P) :=
        hP.bddAbove_image (by fun_prop : ContinuousOn (fun r : ι → ℝ => |r ⬝ᵥ z|) P)
      have hq_le : |q ⬝ᵥ z| ≤ bundleSeminorm P z := by
        unfold bundleSeminorm
        exact le_csSup hbdd ⟨q, hq, rfl⟩
      have habs : |q ⬝ᵥ z| = 0 :=
        le_antisymm (hq_le.trans (le_of_eq hz)) (abs_nonneg _)
      exact abs_eq_zero.mp habs
    · simp
    · intro q r hq hr hqz hrz
      rw [add_dotProduct, hqz, hrz, add_zero]
    · intro a q hq hqz
      rw [smul_dotProduct, hqz, smul_zero]
  · intro hz
    unfold orthogonalComplement at hz
    change ∀ p ∈ Submodule.span ℝ P, p ⬝ᵥ z = 0 at hz
    change bundleSeminorm P z = 0
    unfold bundleSeminorm
    apply le_antisymm
    · apply Real.sSup_le
      · rintro _ ⟨q, hq, rfl⟩
        have hqz : q ⬝ᵥ z = 0 := hz q (Submodule.subset_span hq)
        simp [hqz]
      · exact le_refl 0
    · obtain ⟨p, hp⟩ := hne
      have hbdd : BddAbove ((fun q : ι → ℝ => |q ⬝ᵥ z|) '' P) := by
        refine ⟨0, ?_⟩
        rintro _ ⟨q, hq, rfl⟩
        have hqz : q ⬝ᵥ z = 0 := hz q (Submodule.subset_span hq)
        simp [hqz]
      have hmem : (0 : ℝ) ∈ (fun q : ι → ℝ => |q ⬝ᵥ z|) '' P := by
        refine ⟨p, hp, ?_⟩
        have hpz : p ⬝ᵥ z = 0 := hz p (Submodule.subset_span hp)
        simp [hpz]
      exact le_csSup hbdd hmem

theorem bundleDistance_square : bundleDistance squarePriceSet bundleX bundleY = 2 := by
  have hdot : ∀ p : Fin 2 → ℝ,
      p ⬝ᵥ (bundleX - bundleY) = 2 * p 0 - p 1 := by
    intro p
    simp [bundleX, bundleY, dotProduct, Fin.sum_univ_two]
    ring
  have hbound : ∀ p ∈ squarePriceSet,
      |p ⬝ᵥ (bundleX - bundleY)| ≤ 2 := by
    intro p hp
    rw [squarePriceSet, Set.mem_Icc] at hp
    obtain ⟨hp0, hp1⟩ := hp
    rw [hdot p, abs_le]
    constructor
    · have hp0_0 : 0 ≤ p 0 := by simpa using hp0 0
      have hp1_1 : p 1 ≤ 1 := by simpa using hp1 1
      linarith
    · have hp0_1 : 0 ≤ p 1 := by simpa using hp0 1
      have hp1_0 : p 0 ≤ 1 := by simpa using hp1 0
      linarith
  have hp10_mem : (![ (1 : ℝ), 0] : Fin 2 → ℝ) ∈ squarePriceSet := by
    rw [squarePriceSet, Set.mem_Icc]
    constructor
    · intro i; fin_cases i <;> simp
    · intro i; fin_cases i <;> simp
  have hp10_val : |(![ (1 : ℝ), 0] : Fin 2 → ℝ) ⬝ᵥ (bundleX - bundleY)| = 2 := by
    rw [hdot]
    simp only [Matrix.cons_val_zero, Matrix.cons_val_one]
    norm_num
  unfold bundleDistance bundleSeminorm
  apply le_antisymm
  · apply Real.sSup_le
    · rintro _ ⟨p, hp, rfl⟩
      exact hbound p hp
    · norm_num
  · have hbdd : BddAbove ((fun p : Fin 2 → ℝ =>
        |p ⬝ᵥ (bundleX - bundleY)|) '' squarePriceSet) :=
      ⟨2, by rintro _ ⟨p, hp, rfl⟩; exact hbound p hp⟩
    exact le_csSup hbdd ⟨![ (1 : ℝ), 0], hp10_mem, hp10_val⟩

theorem bundleDistance_conversion : bundleDistance conversionModel.P bundleX bundleY = 1 := by
  rw [conversionModel_P_eq_trianglePriceSet]
  have hdot : ∀ p : Fin 2 → ℝ,
      p ⬝ᵥ (bundleX - bundleY) = 2 * p 0 - p 1 := by
    intro p
    simp [bundleX, bundleY, dotProduct, Fin.sum_univ_two]
    ring
  have hbound : ∀ p ∈ trianglePriceSet,
      |p ⬝ᵥ (bundleX - bundleY)| ≤ 1 := by
    intro p hp
    rw [trianglePriceSet] at hp
    obtain ⟨hp0, hp01, hp1le⟩ := hp
    have hp0_0 : 0 ≤ p 0 := by simpa using hp0 0
    rw [hdot p, abs_le]
    constructor <;> linarith
  have hmem : bundleY ∈ trianglePriceSet := by
    rw [trianglePriceSet]
    refine ⟨?_, ?_, ?_⟩
    · intro i; fin_cases i <;> simp [bundleY]
    · simp [bundleY]
    · simp [bundleY]
  have hval : |bundleY ⬝ᵥ (bundleX - bundleY)| = 1 := by
    rw [hdot]
    norm_num [bundleY]
  unfold bundleDistance bundleSeminorm
  apply le_antisymm
  · apply Real.sSup_le
    · rintro _ ⟨p, hp, rfl⟩
      exact hbound p hp
    · norm_num
  · have hbdd : BddAbove ((fun p : Fin 2 → ℝ =>
        |p ⬝ᵥ (bundleX - bundleY)|) '' trianglePriceSet) :=
      ⟨1, by rintro _ ⟨p, hp, rfl⟩; exact hbound p hp⟩
    exact le_csSup hbdd ⟨bundleY, hmem, hval⟩

end Production
end LeanMarx
