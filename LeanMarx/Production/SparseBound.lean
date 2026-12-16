import Mathlib
import LeanMarx.Production.Basic

/-!
# Sparse-order bound for cost functions

This file states the finite fractional-cover estimate, the `k`-subset
restriction counting identity, and the sparse-order bound comparing two cost
functions that agree on all nonnegative demands of small support.
-/

namespace LeanMarx
namespace Production

theorem cost_le_sum_of_le {n : ℕ} {ι : Type*} (C : CostFunction n)
    (s : Finset ι) (z : ι → Fin n → ℝ) (a : ι → ℝ) {d : Fin n → ℝ}
    (hd : 0 ≤ d) (hz : ∀ j ∈ s, 0 ≤ z j) (ha : ∀ j ∈ s, 0 ≤ a j)
    (hcover : d ≤ ∑ j ∈ s, a j • z j) :
    C d ≤ ∑ j ∈ s, a j * C (z j) := by
  calc C d ≤ C (∑ j ∈ s, a j • z j) := C.cost_mono hd hcover
    _ ≤ ∑ j ∈ s, a j * C (z j) := C.cost_sum_le s z a hz ha

theorem sum_restrict_powersetCard {n k : ℕ} (hk : 1 ≤ k) (hkn : k ≤ n)
    (d : Fin n → ℝ) :
    (∑ S ∈ Finset.powersetCard k (Finset.univ : Finset (Fin n)), restrict d S) =
      (Nat.choose (n - 1) (k - 1) : ℝ) • d := by
  classical
  funext i
  rw [Finset.sum_apply]
  have hfilter_eq :
      (Finset.powersetCard k (Finset.univ : Finset (Fin n))).filter
        (fun S => i ∈ S) =
      (Finset.powersetCard k (Finset.univ : Finset (Fin n))).filter
        (fun S => ({i} : Finset (Fin n)) ⊆ S) := by
    ext S
    simp
  have hcard :
      ((Finset.powersetCard k (Finset.univ : Finset (Fin n))).filter
        (fun S => ({i} : Finset (Fin n)) ⊆ S)).card =
        Nat.choose (n - 1) (k - 1) := by
    have h := Finset.card_filter_powersetCard_subset ({i} : Finset (Fin n))
      (Finset.univ : Finset (Fin n)) k (Finset.subset_univ _) (by simpa using hk)
    simpa using h
  have hsum :
      (∑ S ∈ Finset.powersetCard k (Finset.univ : Finset (Fin n)),
        restrict d S i) =
      ∑ S ∈ (Finset.powersetCard k (Finset.univ : Finset (Fin n))).filter
        (fun S => i ∈ S), d i := by
    simp only [restrict_apply]
    rw [← Finset.sum_filter]
  rw [hsum, hfilter_eq, Finset.sum_const, hcard]
  simp [nsmul_eq_mul]

theorem sparse_bound {n k : ℕ} (C D : CostFunction n)
    (hk : 1 ≤ k) (hkn : k ≤ n)
    (hagree : ∀ z : Fin n → ℝ, 0 ≤ z → (support z).card ≤ k → C z = D z)
    {d : Fin n → ℝ} (hd : 0 ≤ d) :
    (k : ℝ) * C d ≤ (n : ℝ) * D d := by
  classical
  let s := Finset.powersetCard k (Finset.univ : Finset (Fin n))
  let r : ℝ := (Nat.choose (n - 1) (k - 1) : ℝ)
  have hr_nat : 0 < Nat.choose (n - 1) (k - 1) :=
    Nat.choose_pos (by omega : k - 1 ≤ n - 1)
  have hr : 0 < r := by
    dsimp [r]
    exact_mod_cast hr_nat
  have hsumd : r • d = ∑ S ∈ s, restrict d S := by
    simpa [s, r] using (sum_restrict_powersetCard hk hkn d).symm
  have hz : ∀ S ∈ s, 0 ≤ restrict d S := fun S _ => restrict_nonneg hd S
  have h1 : C (∑ S ∈ s, restrict d S) ≤
      ∑ S ∈ s, (1 : ℝ) * C (restrict d S) := by
    simpa using C.cost_sum_le s (fun S => restrict d S) (fun _ => 1) hz (fun _ _ => zero_le_one)
  have hcardS : ∀ S ∈ s, (support (restrict d S)).card ≤ k := by
    intro S hS
    have hScard : S.card = k := (Finset.mem_powersetCard.mp hS).2
    calc (support (restrict d S)).card ≤ S.card :=
          Finset.card_le_card (support_restrict_subset d S)
      _ = k := hScard
  have h2 : ∑ S ∈ s, (1 : ℝ) * C (restrict d S) ≤
      ∑ S ∈ s, (1 : ℝ) * D (restrict d S) := by
    refine Finset.sum_le_sum fun S hS => ?_
    rw [one_mul, one_mul]
    exact le_of_eq (hagree (restrict d S) (restrict_nonneg hd S) (hcardS S hS))
  have h3 : ∑ S ∈ s, (1 : ℝ) * D (restrict d S) ≤
      ∑ S ∈ s, (1 : ℝ) * D d := by
    refine Finset.sum_le_sum fun S _ => ?_
    rw [one_mul, one_mul]
    exact D.cost_mono (restrict_nonneg hd S) (restrict_le_self hd S)
  have h4 : ∑ S ∈ s, (1 : ℝ) * D d = (Nat.choose n k : ℝ) * D d := by
    rw [Finset.sum_const]
    simp only [one_mul]
    have hcard : s.card = Nat.choose n k := by
      simp [s, Finset.card_powersetCard]
    rw [hcard, nsmul_eq_mul]
  have hbase : r * C d ≤ (Nat.choose n k : ℝ) * D d := by
    calc r * C d = C (r • d) := (C.cost_smul hd (le_of_lt hr)).symm
      _ = C (∑ S ∈ s, restrict d S) := by rw [hsumd]
      _ ≤ ∑ S ∈ s, (1 : ℝ) * C (restrict d S) := h1
      _ ≤ ∑ S ∈ s, (1 : ℝ) * D (restrict d S) := h2
      _ ≤ ∑ S ∈ s, (1 : ℝ) * D d := h3
      _ = (Nat.choose n k : ℝ) * D d := h4
  have hchoose : (k : ℝ) * (Nat.choose n k : ℝ) = (n : ℝ) * r := by
    have hn : n - 1 + 1 = n := Nat.sub_add_cancel (le_trans hk hkn)
    have hk' : k - 1 + 1 = k := Nat.sub_add_cancel hk
    have hnat := Nat.add_one_mul_choose_eq (n - 1) (k - 1)
    rw [hn, hk'] at hnat
    have hreal : (n : ℝ) * (Nat.choose (n - 1) (k - 1) : ℝ) =
        (Nat.choose n k : ℝ) * (k : ℝ) := by
      exact_mod_cast hnat
    dsimp [r]
    linarith
  have hmul : r * ((k : ℝ) * C d) ≤ r * ((n : ℝ) * D d) := by
    calc r * ((k : ℝ) * C d) = (k : ℝ) * (r * C d) := by ring
      _ ≤ (k : ℝ) * ((Nat.choose n k : ℝ) * D d) :=
            mul_le_mul_of_nonneg_left hbase (by positivity)
      _ = ((k : ℝ) * (Nat.choose n k : ℝ)) * D d := by ring
      _ = ((n : ℝ) * r) * D d := by rw [hchoose]
      _ = r * ((n : ℝ) * D d) := by ring
  exact (mul_le_mul_iff_of_pos_left hr).mp hmul

theorem sparse_bound_symm {n k : ℕ} (C D : CostFunction n)
    (hk : 1 ≤ k) (hkn : k ≤ n)
    (hagree : ∀ z : Fin n → ℝ, 0 ≤ z → (support z).card ≤ k → C z = D z)
    {d : Fin n → ℝ} (hd : 0 ≤ d) :
    (k : ℝ) * D d ≤ (n : ℝ) * C d := by
  exact sparse_bound D C hk hkn (fun z hz hsup => (hagree z hz hsup).symm) hd

theorem sparse_bound_economyOne (n k : ℕ) (hk : 1 ≤ k) (hkn : k ≤ n)
    (d : Fin n → ℝ) (hd : 0 ≤ d) :
    (k : ℝ) * economyOneCost n d ≤ (n : ℝ) * economyOneCost n d := by
  exact sparse_bound (economyOneCost n) (economyOneCost n) hk hkn (fun _ _ _ => rfl) hd

end Production
end LeanMarx
