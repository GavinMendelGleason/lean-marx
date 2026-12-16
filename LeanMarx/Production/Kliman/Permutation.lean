import Mathlib
import LeanMarx.Production.Kliman.Moments

/-!
# Permutation expectation and score equivalence

Over a finite nonempty index type `ι`, `permute σ x` reindexes a series by a
permutation `σ`, `pvar` and `pcov` are population variance and covariance
`S z / |ι|` and `B x y / |ι|`, and `sqLogDisp x y = pvar (y - x)` is the squared
log dispersion of `e = y - x`. `permSum` and `permAvg` sum and average over every
permutation of `ι`.

For fixed `x = log(V/C)` and `y = log(P/C)`, averaging over permutations gives
`E_σ D(P,V*)^2 = Var(x) + Var(y)` (`permAvg_sqLogDisp`) and
`E_σ D(P,V*)^2 - D(P,V)^2 = 2 Cov(x,y)` (`permAvg_sqLogDisp_sub`). When both
`pvar x` and `pvar y` are positive, `score_rank_iff` and `score_rank_weak_iff`
identify the order of squared log dispersion with the reverse order of the
adjusted correlation `corrScore`. The labelled four-observation sample `x4, y4`
on `Fin 4` has exact moments and exhaustive 24-permutation sums in
`four_observations_moments` and `four_observations_exhaustive`.

## Public definitions

- `permute`
- `pvar`
- `pcov`
- `sqLogDisp`
- `permSum`
- `permAvg`
- `corrScore`
- `x4`
- `y4`

## Public theorems

- `permute_apply`
- `mean_permute`
- `center_permute`
- `S_permute`
- `pvar_permute`
- `pvar_pos_iff_S_pos`
- `CorrDomain_permute_left`
- `CorrDomain_permute_left_of_pvar_pos`
- `permAvg_const`
- `permAvg_add`
- `permAvg_smul`
- `permAvg_eval`
- `permAvg_B_permute_left`
- `sqLogDisp_eq`
- `sqLogDisp_permute_eq`
- `permAvg_sqLogDisp`
- `permAvg_sqLogDisp_sub`
- `corrScore_eq`
- `score_rank_iff`
- `score_rank_weak_iff`
- `card_perm_four`
- `four_observations_moments`
- `four_observations_exhaustive`
-/

namespace LeanMarx.Production.Kliman

private lemma sum_perm_apply_eq {ι : Type*} [Fintype ι] [DecidableEq ι] (f : ι → ℝ) (i j : ι) :
    (∑ σ : Equiv.Perm ι, f (σ i)) = ∑ σ : Equiv.Perm ι, f (σ j) := by
  classical
  have h := Equiv.sum_comp (Equiv.mulRight (Equiv.swap i j))
    (fun σ : Equiv.Perm ι => f (σ j))
  simpa [Equiv.coe_mulRight, Equiv.Perm.mul_apply, Equiv.swap_apply_right] using h

private lemma sum_perm_eval {ι : Type*} [Fintype ι] [Nonempty ι] [DecidableEq ι]
    (f : ι → ℝ) (i : ι) :
    (∑ σ : Equiv.Perm ι, f (σ i)) =
      (Nat.factorial (Fintype.card ι) : ℝ) * mean f := by
  set n : ℕ := Fintype.card ι
  have hn : (n : ℝ) ≠ 0 := by
    exact_mod_cast (Fintype.card_pos (α := ι)).ne'
  have h_ind : ∀ j : ι,
      (∑ σ : Equiv.Perm ι, f (σ i)) = ∑ σ : Equiv.Perm ι, f (σ j) :=
    fun j => sum_perm_apply_eq f i j
  have hcalc :
      (n : ℝ) * (∑ σ : Equiv.Perm ι, f (σ i)) =
        (Nat.factorial n : ℝ) * (∑ j : ι, f j) := by
    calc
      (n : ℝ) * (∑ σ : Equiv.Perm ι, f (σ i))
          = ∑ j : ι, (∑ σ : Equiv.Perm ι, f (σ i)) := by
              rw [Finset.sum_const, Finset.card_univ, nsmul_eq_mul]
      _ = ∑ j : ι, ∑ σ : Equiv.Perm ι, f (σ j) := by
              apply Finset.sum_congr rfl
              intro j _
              exact h_ind j
      _ = ∑ σ : Equiv.Perm ι, ∑ j : ι, f (σ j) := Finset.sum_comm
      _ = ∑ σ : Equiv.Perm ι, ∑ j : ι, f j := by
              apply Finset.sum_congr rfl
              intro σ _
              exact Equiv.sum_comp σ f
      _ = (Fintype.card (Equiv.Perm ι) : ℝ) * (∑ j : ι, f j) := by
              rw [Finset.sum_const, Finset.card_univ, nsmul_eq_mul]
      _ = (Nat.factorial n : ℝ) * (∑ j : ι, f j) := by
              rw [show Fintype.card (Equiv.Perm ι) = Nat.factorial n from Fintype.card_perm]
  have hsum : (∑ σ : Equiv.Perm ι, f (σ i)) =
      (Nat.factorial n : ℝ) * (∑ j : ι, f j) / n := by
    rw [eq_div_iff hn]
    linarith [hcalc]
  unfold mean
  rw [hsum]
  ring

def permute {ι : Type*} (σ : Equiv.Perm ι) (x : ι → ℝ) : ι → ℝ :=
  fun i => x (σ i)

noncomputable def pvar {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) : ℝ :=
  S z / (Fintype.card ι : ℝ)

noncomputable def pcov {ι : Type*} [Fintype ι] [Nonempty ι] (x y : ι → ℝ) : ℝ :=
  B x y / (Fintype.card ι : ℝ)

noncomputable def sqLogDisp {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) : ℝ :=
  pvar (y - x)

noncomputable def permSum {ι : Type*} [Fintype ι]
    (f : Equiv.Perm ι → ℝ) : ℝ :=
  letI : DecidableEq ι := Classical.decEq ι
  ∑ σ : Equiv.Perm ι, f σ

noncomputable def permAvg {ι : Type*} [Fintype ι] [Nonempty ι]
    (f : Equiv.Perm ι → ℝ) : ℝ :=
  permSum f / (Nat.factorial (Fintype.card ι) : ℝ)

theorem permute_apply {ι : Type*} (σ : Equiv.Perm ι) (x : ι → ℝ) (i : ι) :
    (permute σ x) i = x (σ i) := by
  rfl

theorem mean_permute {ι : Type*} [Fintype ι] [Nonempty ι]
    (σ : Equiv.Perm ι) (x : ι → ℝ) :
    mean (permute σ x) = mean x := by
  unfold mean permute
  rw [Equiv.sum_comp σ x]

theorem center_permute {ι : Type*} [Fintype ι] [Nonempty ι]
    (σ : Equiv.Perm ι) (x : ι → ℝ) :
    center (permute σ x) = permute σ (center x) := by
  funext i
  simp [center, permute, mean_permute]

theorem S_permute {ι : Type*} [Fintype ι] [Nonempty ι]
    (σ : Equiv.Perm ι) (x : ι → ℝ) :
    S (permute σ x) = S x := by
  unfold S
  rw [center_permute]
  simpa [permute] using Equiv.sum_comp σ (fun i => (center x i) ^ 2)

theorem pvar_permute {ι : Type*} [Fintype ι] [Nonempty ι]
    (σ : Equiv.Perm ι) (x : ι → ℝ) :
    pvar (permute σ x) = pvar x := by
  unfold pvar
  rw [S_permute]

theorem pvar_pos_iff_S_pos {ι : Type*} [Fintype ι] [Nonempty ι] (z : ι → ℝ) :
    0 < pvar z ↔ 0 < S z := by
  have hc : (0 : ℝ) < (Fintype.card ι : ℝ) := by
    exact_mod_cast Fintype.card_pos (α := ι)
  unfold pvar
  exact div_pos_iff_of_pos_right hc

noncomputable def corrScore {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) (hx : 0 < pvar x) (hy : 0 < pvar y)
    (σ : Equiv.Perm ι) : ℝ :=
  corr (permute σ x) y (by
    unfold CorrDomain
    rw [S_permute]
    exact mul_pos ((pvar_pos_iff_S_pos x).mp hx) ((pvar_pos_iff_S_pos y).mp hy))

theorem CorrDomain_permute_left {ι : Type*} [Fintype ι] [Nonempty ι]
    (σ : Equiv.Perm ι) (x y : ι → ℝ) :
    CorrDomain (permute σ x) y ↔ CorrDomain x y := by
  unfold CorrDomain
  rw [S_permute]

theorem CorrDomain_permute_left_of_pvar_pos {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) (hx : 0 < pvar x) (hy : 0 < pvar y)
    (σ : Equiv.Perm ι) :
    CorrDomain (permute σ x) y := by
  unfold CorrDomain
  rw [S_permute]
  exact mul_pos ((pvar_pos_iff_S_pos x).mp hx) ((pvar_pos_iff_S_pos y).mp hy)

theorem permAvg_const {ι : Type*} [Fintype ι] [Nonempty ι] (a : ℝ) :
    permAvg (fun _ : Equiv.Perm ι => a) = a := by
  classical
  unfold permAvg permSum
  have hfac : (Nat.factorial (Fintype.card ι) : ℝ) ≠ 0 := by
    exact_mod_cast Nat.factorial_ne_zero _
  rw [Finset.sum_const, Finset.card_univ, nsmul_eq_mul]
  rw [show (Fintype.card (Equiv.Perm ι) : ℝ) =
      (Nat.factorial (Fintype.card ι) : ℝ) by exact_mod_cast Fintype.card_perm]
  exact mul_div_cancel_left₀ a hfac

theorem permAvg_add {ι : Type*} [Fintype ι] [Nonempty ι]
    (f g : Equiv.Perm ι → ℝ) :
    permAvg (fun σ : Equiv.Perm ι => f σ + g σ) = permAvg f + permAvg g := by
  classical
  unfold permAvg permSum
  rw [Finset.sum_add_distrib, add_div]

theorem permAvg_smul {ι : Type*} [Fintype ι] [Nonempty ι]
    (a : ℝ) (f : Equiv.Perm ι → ℝ) :
    permAvg (fun σ : Equiv.Perm ι => a * f σ) = a * permAvg f := by
  classical
  unfold permAvg permSum
  rw [← Finset.mul_sum, mul_div_assoc]

theorem permAvg_eval {ι : Type*} [Fintype ι] [Nonempty ι]
    (f : ι → ℝ) (i : ι) :
    permAvg (fun σ : Equiv.Perm ι => f (σ i)) = mean f := by
  classical
  have h := sum_perm_eval f i
  unfold permAvg permSum
  rw [h]
  have hfac : (Nat.factorial (Fintype.card ι) : ℝ) ≠ 0 := by
    exact_mod_cast Nat.factorial_ne_zero _
  rw [mul_div_cancel_left₀ (mean f) hfac]

theorem permAvg_B_permute_left {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) :
    permAvg (fun σ : Equiv.Perm ι => B (permute σ x) y) = 0 := by
  classical
  have h1 : ∀ σ : Equiv.Perm ι, B (permute σ x) y =
      ∑ i : ι, center x (σ i) * center y i := by
    intro σ
    unfold B
    apply Finset.sum_congr rfl
    intro i _
    rw [center_permute]
    rfl
  unfold permAvg permSum
  simp only [h1]
  have hzero : (∑ σ : Equiv.Perm ι, ∑ i : ι, center x (σ i) * center y i) = 0 := by
    rw [Finset.sum_comm]
    have hsum : ∀ i : ι, (∑ σ : Equiv.Perm ι, center x (σ i) * center y i) =
        center y i * (∑ σ : Equiv.Perm ι, center x (σ i)) := by
      intro i
      rw [Finset.mul_sum]
      apply Finset.sum_congr rfl
      intro σ _
      ring
    simp only [hsum]
    have hz : ∀ i : ι, (∑ σ : Equiv.Perm ι, center x (σ i)) = 0 := by
      intro i
      have hev := sum_perm_eval (center x) i
      rw [mean_center, mul_zero] at hev
      exact hev
    simp [hz]
  rw [hzero, zero_div]

theorem sqLogDisp_eq {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) :
    sqLogDisp x y = pvar x + pvar y - 2 * pcov x y := by
  have hn : (Fintype.card ι : ℝ) ≠ 0 := by
    exact_mod_cast (Fintype.card_pos (α := ι)).ne'
  have hS : S (y - x) = S y + S x - 2 * B x y := by
    have hsub : y - x = y + (-1 : ℝ) • x := by
      funext i
      simp only [Pi.sub_apply, Pi.add_apply, Pi.smul_apply, smul_eq_mul, neg_mul]
      ring
    rw [S_eq_B_self, hsub]
    simp only [B_add_left, B_add_right, B_smul_left, B_smul_right]
    rw [← S_eq_B_self y, ← S_eq_B_self x, ← B_symm x y]
    ring
  unfold sqLogDisp pvar pcov
  rw [hS]
  field_simp [hn]
  ring

theorem sqLogDisp_permute_eq {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) (σ : Equiv.Perm ι) :
    sqLogDisp (permute σ x) y =
      pvar x + pvar y - 2 * pcov (permute σ x) y := by
  rw [sqLogDisp_eq, pvar_permute]

theorem permAvg_sqLogDisp {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) :
    permAvg (fun σ : Equiv.Perm ι => sqLogDisp (permute σ x) y) =
      pvar x + pvar y := by
  have hpc : permAvg (fun σ : Equiv.Perm ι => pcov (permute σ x) y) = 0 := by
    have hfun : (fun σ : Equiv.Perm ι => pcov (permute σ x) y) =
        fun σ : Equiv.Perm ι => (1 / (Fintype.card ι : ℝ)) * B (permute σ x) y := by
      funext σ
      unfold pcov
      ring
    rw [hfun, permAvg_smul, permAvg_B_permute_left, mul_zero]
  calc
    permAvg (fun σ : Equiv.Perm ι => sqLogDisp (permute σ x) y)
        = permAvg (fun σ : Equiv.Perm ι =>
            (pvar x + pvar y) + (-2) * pcov (permute σ x) y) := by
          apply congrArg permAvg
          funext σ
          rw [sqLogDisp_permute_eq]
          ring
    _ = permAvg (fun _ : Equiv.Perm ι => pvar x + pvar y) +
          permAvg (fun σ : Equiv.Perm ι => (-2) * pcov (permute σ x) y) := by
          rw [permAvg_add]
    _ = pvar x + pvar y + (-2) *
          permAvg (fun σ : Equiv.Perm ι => pcov (permute σ x) y) := by
          rw [permAvg_const, permAvg_smul]
    _ = pvar x + pvar y := by
          rw [hpc]
          ring

theorem permAvg_sqLogDisp_sub {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) :
    permAvg (fun σ : Equiv.Perm ι => sqLogDisp (permute σ x) y) -
        sqLogDisp x y =
      2 * pcov x y := by
  rw [permAvg_sqLogDisp, sqLogDisp_eq]
  ring

theorem corrScore_eq {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) (hx : 0 < pvar x) (hy : 0 < pvar y)
    (σ : Equiv.Perm ι) :
    corrScore x y hx hy σ =
      pcov (permute σ x) y / Real.sqrt (pvar x * pvar y) := by
  have hnpos : (0 : ℝ) < (Fintype.card ι : ℝ) := by
    exact_mod_cast Fintype.card_pos (α := ι)
  have hn : (Fintype.card ι : ℝ) ≠ 0 := hnpos.ne'
  have hSx : S x = (Fintype.card ι : ℝ) * pvar x := by
    unfold pvar
    field_simp [hn]
  have hSy : S y = (Fintype.card ι : ℝ) * pvar y := by
    unfold pvar
    field_simp [hn]
  unfold corrScore corr pcov
  rw [S_permute, hSx, hSy]
  have hsqrt : Real.sqrt
      (((Fintype.card ι : ℝ) * pvar x) * ((Fintype.card ι : ℝ) * pvar y)) =
      (Fintype.card ι : ℝ) * Real.sqrt (pvar x * pvar y) := by
    rw [show ((Fintype.card ι : ℝ) * pvar x) * ((Fintype.card ι : ℝ) * pvar y) =
        ((Fintype.card ι : ℝ) * (Fintype.card ι : ℝ)) * (pvar x * pvar y) by ring,
      Real.sqrt_mul (by positivity : (0 : ℝ) ≤
        (Fintype.card ι : ℝ) * (Fintype.card ι : ℝ))]
    rw [show Real.sqrt ((Fintype.card ι : ℝ) * (Fintype.card ι : ℝ)) =
        (Fintype.card ι : ℝ) by
      rw [← sq, Real.sqrt_sq (le_of_lt hnpos)]]
  rw [hsqrt]
  have hs : Real.sqrt (pvar x * pvar y) ≠ 0 :=
    (Real.sqrt_pos.mpr (mul_pos hx hy)).ne'
  field_simp [hn, hs]

theorem score_rank_iff {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) (hx : 0 < pvar x) (hy : 0 < pvar y)
    (σ τ : Equiv.Perm ι) :
    sqLogDisp (permute σ x) y < sqLogDisp (permute τ x) y ↔
      corrScore x y hx hy τ < corrScore x y hx hy σ := by
  have hd : 0 < Real.sqrt (pvar x * pvar y) :=
    Real.sqrt_pos.mpr (mul_pos hx hy)
  rw [sqLogDisp_permute_eq x y σ, sqLogDisp_permute_eq x y τ,
    corrScore_eq x y hx hy σ, corrScore_eq x y hx hy τ]
  constructor
  · intro h
    have hp : pcov (permute τ x) y < pcov (permute σ x) y := by linarith
    exact (div_lt_div_iff_of_pos_right hd).mpr hp
  · intro h
    have hp : pcov (permute τ x) y < pcov (permute σ x) y :=
      (div_lt_div_iff_of_pos_right hd).mp h
    linarith

theorem score_rank_weak_iff {ι : Type*} [Fintype ι] [Nonempty ι]
    (x y : ι → ℝ) (hx : 0 < pvar x) (hy : 0 < pvar y)
    (σ τ : Equiv.Perm ι) :
    sqLogDisp (permute σ x) y ≤ sqLogDisp (permute τ x) y ↔
      corrScore x y hx hy τ ≤ corrScore x y hx hy σ := by
  have hd : 0 < Real.sqrt (pvar x * pvar y) :=
    Real.sqrt_pos.mpr (mul_pos hx hy)
  rw [sqLogDisp_permute_eq x y σ, sqLogDisp_permute_eq x y τ,
    corrScore_eq x y hx hy σ, corrScore_eq x y hx hy τ]
  constructor
  · intro h
    have hp : pcov (permute τ x) y ≤ pcov (permute σ x) y := by linarith
    exact (div_le_div_iff_of_pos_right hd).mpr hp
  · intro h
    have hp : pcov (permute τ x) y ≤ pcov (permute σ x) y :=
      (div_le_div_iff_of_pos_right hd).mp h
    linarith

noncomputable def x4 : Fin 4 → ℝ := ![0, 1, 2, 3]

noncomputable def y4 : Fin 4 → ℝ := ![0, 2, 1, 3]


private def x4Z : Fin 4 → ℤ
  | 0 => 0
  | 1 => 1
  | 2 => 2
  | 3 => 3

private def y4Z : Fin 4 → ℤ
  | 0 => 0
  | 1 => 2
  | 2 => 1
  | 3 => 3

private def qDispNum (σ : Equiv.Perm (Fin 4)) : ℤ :=
  let z0 : ℤ := y4Z 0 - x4Z (σ 0)
  let z1 : ℤ := y4Z 1 - x4Z (σ 1)
  let z2 : ℤ := y4Z 2 - x4Z (σ 2)
  let z3 : ℤ := y4Z 3 - x4Z (σ 3)
  let s : ℤ := z0 + z1 + z2 + z3
  4 * (z0 ^ 2 + z1 ^ 2 + z2 ^ 2 + z3 ^ 2) - s ^ 2

private def permList4 : List (Equiv.Perm (Fin 4)) :=
  @permsOfList (Fin 4) (inferInstance : DecidableEq (Fin 4)) [0, 1, 2, 3]

private lemma permList4_nodup : permList4.Nodup :=
  @nodup_permsOfList (Fin 4) (inferInstance : DecidableEq (Fin 4))
    [0, 1, 2, 3] (by decide)

private lemma mem_permList4_iff (f : Equiv.Perm (Fin 4)) :
    f ∈ permList4 ↔
      ∀ x : Fin 4, f x ≠ x → x ∈ ([0, 1, 2, 3] : List (Fin 4)) := by
  unfold permList4
  exact @mem_permsOfList_iff (Fin 4) (inferInstance : DecidableEq (Fin 4))
    [0, 1, 2, 3] f

private lemma univ_eq_permList4_toFinset (inst : Fintype (Equiv.Perm (Fin 4)))
    [DecidableEq (Equiv.Perm (Fin 4))] :
    (@Finset.univ (Equiv.Perm (Fin 4)) inst) = permList4.toFinset := by
  apply Finset.ext
  intro f
  simp only [Finset.mem_univ, List.mem_toFinset, true_iff]
  rw [mem_permList4_iff]
  intro x _
  fin_cases x <;> simp

private lemma list_sum_toFinset {α : Type*} [DecidableEq α] (l : List α)
    (hl : l.Nodup) (f : α → ℝ) :
    (l.toFinset).sum f = (l.map f).sum := by
  induction l with
  | nil => simp
  | cons a t ih =>
      have ha : a ∉ t := (List.nodup_cons.mp hl).1
      have ht : t.Nodup := (List.nodup_cons.mp hl).2
      rw [List.toFinset_cons, Finset.sum_insert (by simpa using ha), ih ht]
      simp

private lemma permSum_eq_list_sum (f : Equiv.Perm (Fin 4) → ℝ) :
    permSum f = (permList4.map f).sum := by
  classical
  unfold permSum
  rw [univ_eq_permList4_toFinset _]
  exact list_sum_toFinset permList4 permList4_nodup f

private lemma sqLogDisp_perm_x4_eq (σ : Equiv.Perm (Fin 4)) :
    sqLogDisp (permute σ x4) y4 = (((qDispNum σ : ℤ) : ℝ) / 16) := by
  have hx : ∀ i : Fin 4, x4 i = ((x4Z i : ℤ) : ℝ) := by
    intro i
    fin_cases i <;> norm_num [x4, x4Z]
  have hy : ∀ i : Fin 4, y4 i = ((y4Z i : ℤ) : ℝ) := by
    intro i
    fin_cases i <;> norm_num [y4, y4Z]
  unfold sqLogDisp pvar S center mean permute qDispNum
  simp only [Fin.sum_univ_four, Fintype.card_fin, Nat.cast_ofNat,
    Pi.sub_apply, hx, hy]
  push_cast
  ring_nf

private lemma list_sum_map_int_div16 {l : List (Equiv.Perm (Fin 4))}
    (q : Equiv.Perm (Fin 4) → ℤ) :
    (l.map (fun σ => ((q σ : ℤ) : ℝ) / 16)).sum =
      (((l.map q).sum : ℤ) : ℝ) / 16 := by
  induction l with
  | nil => simp
  | cons a t ih =>
      simp [ih]
      ring

private lemma permList4_qDispNum_sum :
    (permList4.map qDispNum).sum = 960 := by
  decide

private lemma permList4_qDispNum_sub_sum :
    (permList4.map (fun σ : Equiv.Perm (Fin 4) => qDispNum σ - 8)).sum = 768 := by
  decide

theorem card_perm_four : Fintype.card (Equiv.Perm (Fin 4)) = 24 := by
  rw [Fintype.card_perm]
  norm_num

theorem four_observations_moments :
    pvar x4 = 5 / 4 ∧
    pvar y4 = 5 / 4 ∧
    pcov x4 y4 = 1 ∧
    sqLogDisp x4 y4 = 1 / 2 := by
  norm_num [pvar, pcov, sqLogDisp, S, B, center, mean, x4, y4,
    Fin.sum_univ_four, Fintype.card_fin]

theorem four_observations_exhaustive :
    Fintype.card (Equiv.Perm (Fin 4)) = 24 ∧
    permAvg (fun σ : Equiv.Perm (Fin 4) =>
        sqLogDisp (permute σ x4) y4) = 5 / 2 ∧
    permAvg (fun σ : Equiv.Perm (Fin 4) =>
        sqLogDisp (permute σ x4) y4 - sqLogDisp x4 y4) = 2 ∧
    permSum (fun σ : Equiv.Perm (Fin 4) =>
        sqLogDisp (permute σ x4) y4) = 60 ∧
    permSum (fun σ : Equiv.Perm (Fin 4) =>
        sqLogDisp (permute σ x4) y4 - sqLogDisp x4 y4) = 48 := by
  rcases four_observations_moments with ⟨hpx, hpy, hpcxy, hsqxy⟩
  have hfac : (Nat.factorial (Fintype.card (Fin 4)) : ℝ) = 24 := by
    norm_num
  have hsum1 : permSum (fun σ : Equiv.Perm (Fin 4) =>
      sqLogDisp (permute σ x4) y4) = 60 := by
    rw [permSum_eq_list_sum]
    calc
      (permList4.map (fun σ : Equiv.Perm (Fin 4) =>
          sqLogDisp (permute σ x4) y4)).sum
          = (permList4.map (fun σ : Equiv.Perm (Fin 4) =>
              ((qDispNum σ : ℤ) : ℝ) / 16)).sum := by
              apply congrArg List.sum
              apply List.map_congr_left
              intro σ _
              exact sqLogDisp_perm_x4_eq σ
      _ = (((permList4.map qDispNum).sum : ℤ) : ℝ) / 16 :=
            list_sum_map_int_div16 qDispNum
      _ = 60 := by rw [permList4_qDispNum_sum]; norm_num
  have hsum2 : permSum (fun σ : Equiv.Perm (Fin 4) =>
      sqLogDisp (permute σ x4) y4 - sqLogDisp x4 y4) = 48 := by
    rw [permSum_eq_list_sum]
    calc
      (permList4.map (fun σ : Equiv.Perm (Fin 4) =>
          sqLogDisp (permute σ x4) y4 - sqLogDisp x4 y4)).sum
          = (permList4.map (fun σ : Equiv.Perm (Fin 4) =>
              ((qDispNum σ - 8 : ℤ) : ℝ) / 16)).sum := by
              apply congrArg List.sum
              apply List.map_congr_left
              intro σ _
              rw [sqLogDisp_perm_x4_eq σ, hsqxy]
              push_cast
              ring
      _ = (((permList4.map (fun σ : Equiv.Perm (Fin 4) => qDispNum σ - 8)).sum : ℤ) : ℝ) / 16 :=
            list_sum_map_int_div16 (fun σ : Equiv.Perm (Fin 4) => qDispNum σ - 8)
      _ = 48 := by rw [permList4_qDispNum_sub_sum]; norm_num
  have havg1 : permAvg (fun σ : Equiv.Perm (Fin 4) =>
      sqLogDisp (permute σ x4) y4) = 5 / 2 := by
    unfold permAvg
    rw [hsum1, hfac]
    norm_num
  have havg2 : permAvg (fun σ : Equiv.Perm (Fin 4) =>
      sqLogDisp (permute σ x4) y4 - sqLogDisp x4 y4) = 2 := by
    unfold permAvg
    rw [hsum2, hfac]
    norm_num
  exact ⟨card_perm_four, havg1, havg2, hsum1, hsum2⟩
