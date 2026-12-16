import Mathlib
import LeanMarx.Production.Basic

open Matrix

namespace LeanMarx
namespace Production

/-- Economy II's price set: prices in `[0, 1]^n` whose coordinates sum to at most `k`. -/
def cappedCube (n k : ℕ) : Set (Fin n → ℝ) :=
  {p | (∀ i : Fin n, 0 ≤ p i) ∧ (∀ i : Fin n, p i ≤ 1) ∧
    ∑ i : Fin n, p i ≤ (k : ℝ)}

/-- The finite linear pairing `pᵀ d`. -/
def priceValue (n : ℕ) (p d : Fin n → ℝ) : ℝ :=
  ∑ i : Fin n, p i * d i

/-- The support function of the capped cube at demand `d`. -/
noncomputable def cappedCubeCost (n k : ℕ) (d : Fin n → ℝ) : ℝ :=
  sSup ((fun p : Fin n → ℝ => priceValue n p d) '' cappedCube n k)

/-- The zero price lies in the capped cube. -/
lemma zero_mem_cappedCube (n k : ℕ) :
    (0 : Fin n → ℝ) ∈ cappedCube n k := by
  refine ⟨?_, ?_, ?_⟩ <;> simp

/-- The zero price pays zero at every demand. -/
lemma priceValue_zero_price (n : ℕ) (d : Fin n → ℝ) :
    priceValue n (0 : Fin n → ℝ) d = 0 := by
  simp [priceValue]

/-- Every price pays zero at zero demand. -/
lemma priceValue_zero_demand (n : ℕ) (p : Fin n → ℝ) :
    priceValue n p (0 : Fin n → ℝ) = 0 := by
  simp [priceValue]

/-- The pairing is additive in demand. -/
lemma priceValue_add (n : ℕ) (p d e : Fin n → ℝ) :
    priceValue n p (d + e) = priceValue n p d + priceValue n p e := by
  simp [priceValue, Pi.add_apply, mul_add, Finset.sum_add_distrib]

/-- The pairing is positively homogeneous in demand. -/
lemma priceValue_smul (n : ℕ) (p d : Fin n → ℝ) (a : ℝ) :
    priceValue n p (a • d) = a * priceValue n p d := by
  unfold priceValue
  rw [Finset.mul_sum]
  refine Finset.sum_congr rfl ?_
  intro i _
  simp [Pi.smul_apply, smul_eq_mul]
  ring

/-- A nonnegative price pays more at a larger demand. -/
lemma priceValue_mono {n : ℕ} {p d e : Fin n → ℝ}
    (hp : ∀ i : Fin n, 0 ≤ p i) (hde : d ≤ e) :
    priceValue n p d ≤ priceValue n p e := by
  unfold priceValue
  exact Finset.sum_le_sum fun i _ => mul_le_mul_of_nonneg_left (hde i) (hp i)

/-- A feasible price pays at most the sum of positive demand coordinates. -/
lemma priceValue_le_sum_max {n k : ℕ} {p : Fin n → ℝ}
    (hp : p ∈ cappedCube n k) (d : Fin n → ℝ) :
    priceValue n p d ≤ ∑ i : Fin n, max (d i) 0 := by
  unfold priceValue
  refine Finset.sum_le_sum ?_
  intro i _
  rcases le_total 0 (d i) with h | h
  · have hle : p i * d i ≤ 1 * d i :=
      mul_le_mul_of_nonneg_right (hp.2.1 i) h
    simpa [max_eq_left h] using hle
  · have hle : p i * d i ≤ 0 := mul_nonpos_of_nonneg_of_nonpos (hp.1 i) h
    rw [max_eq_right h]
    exact hle

/-- The support-function value set is nonempty. -/
lemma cappedCubeCost_set_nonempty (n k : ℕ) (d : Fin n → ℝ) :
    ((fun p : Fin n → ℝ => priceValue n p d) '' cappedCube n k).Nonempty := by
  exact ⟨priceValue n 0 d, 0, zero_mem_cappedCube n k, rfl⟩

/-- The support-function value set is bounded above. -/
lemma cappedCubeCost_bddAbove (n k : ℕ) (d : Fin n → ℝ) :
    BddAbove ((fun p : Fin n → ℝ => priceValue n p d) '' cappedCube n k) := by
  refine ⟨∑ i : Fin n, max (d i) 0, ?_⟩
  rintro _ ⟨p, hp, rfl⟩
  exact priceValue_le_sum_max hp d

/-- Every feasible price's payment is a lower bound on the support function. -/
lemma le_cappedCubeCost {n k : ℕ} {d p : Fin n → ℝ}
    (hp : p ∈ cappedCube n k) :
    priceValue n p d ≤ cappedCubeCost n k d := by
  exact le_csSup (cappedCubeCost_bddAbove n k d) ⟨p, hp, rfl⟩

/-- A uniform upper bound on feasible payments bounds the support function. -/
lemma cappedCubeCost_le {n k : ℕ} {d : Fin n → ℝ} {B : ℝ}
    (hB : ∀ p ∈ cappedCube n k, priceValue n p d ≤ B) :
    cappedCubeCost n k d ≤ B := by
  apply csSup_le (cappedCubeCost_set_nonempty n k d)
  rintro _ ⟨p, hp, rfl⟩
  exact hB p hp

/-- The support function is nonnegative on nonnegative demands. -/
lemma cappedCubeCost_nonneg {n k : ℕ} {d : Fin n → ℝ} (hd : 0 ≤ d) :
    0 ≤ cappedCubeCost n k d := by
  have h0 : priceValue n (0 : Fin n → ℝ) d = 0 := priceValue_zero_price n d
  rw [← h0]
  exact le_cappedCubeCost (zero_mem_cappedCube n k)

/-- The support function is monotone on nonnegative demands. -/
lemma cappedCubeCost_mono {n k : ℕ} {d e : Fin n → ℝ} (hd : 0 ≤ d) (hde : d ≤ e) :
    cappedCubeCost n k d ≤ cappedCubeCost n k e := by
  refine cappedCubeCost_le ?_
  intro p hp
  calc priceValue n p d ≤ priceValue n p e := priceValue_mono hp.1 hde
    _ ≤ cappedCubeCost n k e := le_cappedCubeCost hp

/-- The support function is subadditive on nonnegative demands. -/
lemma cappedCubeCost_subadd {n k : ℕ} {d e : Fin n → ℝ} (hd : 0 ≤ d) (he : 0 ≤ e) :
    cappedCubeCost n k (d + e) ≤ cappedCubeCost n k d + cappedCubeCost n k e := by
  refine cappedCubeCost_le ?_
  intro p hp
  rw [priceValue_add]
  exact add_le_add (le_cappedCubeCost hp) (le_cappedCubeCost hp)

/-- The support function is positively homogeneous on nonnegative demands. -/
lemma cappedCubeCost_homog {n k : ℕ} {d : Fin n → ℝ} (hd : 0 ≤ d)
    (a : ℝ) (ha : 0 ≤ a) :
    cappedCubeCost n k (a • d) = a * cappedCubeCost n k d := by
  by_cases ha0 : a = 0
  · subst ha0
    rw [zero_smul, zero_mul]
    refine le_antisymm ?_ ?_
    · refine cappedCubeCost_le ?_
      intro p hp
      rw [priceValue_zero_demand]
    · exact cappedCubeCost_nonneg (le_refl (0 : Fin n → ℝ))
  · apply le_antisymm
    · refine cappedCubeCost_le ?_
      intro p hp
      rw [priceValue_smul]
      exact mul_le_mul_of_nonneg_left (le_cappedCubeCost hp) ha
    · have hbound : ∀ p ∈ cappedCube n k,
          priceValue n p d ≤ a⁻¹ * cappedCubeCost n k (a • d) := by
        intro p hp
        have h := le_cappedCubeCost (n := n) (k := k) (d := a • d) hp
        have hsym : priceValue n p (a • d) = a * priceValue n p d :=
          priceValue_smul n p d a
        have hpd : priceValue n p d = a⁻¹ * priceValue n p (a • d) := by
          rw [hsym, ← mul_assoc, inv_mul_cancel₀ ha0, one_mul]
        rw [hpd]
        exact mul_le_mul_of_nonneg_left h (inv_nonneg.mpr ha)
      have hc := cappedCubeCost_le (n := n) (k := k) (d := d)
        (B := a⁻¹ * cappedCubeCost n k (a • d)) hbound
      calc a * cappedCubeCost n k d
          ≤ a * (a⁻¹ * cappedCubeCost n k (a • d)) :=
            mul_le_mul_of_nonneg_left hc ha
        _ = cappedCubeCost n k (a • d) := by
            rw [← mul_assoc, mul_inv_cancel₀ ha0, one_mul]

/-- Economy II's cost function, the support function of the capped cube. -/
noncomputable def economyTwoCost (n k : ℕ) : CostFunction n where
  cost := cappedCubeCost n k
  nonneg := by
    intro d hd
    exact cappedCubeCost_nonneg hd
  mono := by
    intro d e hd hde
    exact cappedCubeCost_mono hd hde
  subadd := by
    intro d e hd he
    exact cappedCubeCost_subadd hd he
  homog := by
    intro d hd a ha
    exact cappedCubeCost_homog hd a ha

@[simp] theorem economyTwoCost_apply (n k : ℕ) (d : Fin n → ℝ) :
    economyTwoCost n k d = cappedCubeCost n k d := rfl

/-- On nonnegative demands, Economy II costs at most Economy I's sum of quantities. -/
lemma cappedCubeCost_le_sum {n k : ℕ} {d : Fin n → ℝ} (hd : 0 ≤ d) :
    cappedCubeCost n k d ≤ ∑ i : Fin n, d i := by
  refine cappedCubeCost_le ?_
  intro p hp
  unfold priceValue
  refine Finset.sum_le_sum ?_
  intro i _
  have hle : p i * d i ≤ 1 * d i :=
    mul_le_mul_of_nonneg_right (hp.2.1 i) (hd i)
  simpa using hle

/-- The indicator price of a set of at most `k` coordinates lies in the capped cube. -/
lemma restrict_one_mem_cappedCube {n k : ℕ} {S : Finset (Fin n)}
    (hcard : S.card ≤ k) :
    restrict (fun _ : Fin n => (1 : ℝ)) S ∈ cappedCube n k := by
  refine ⟨?_, ?_, ?_⟩
  · intro i
    by_cases hi : i ∈ S <;> simp [restrict_apply, hi]
  · intro i
    by_cases hi : i ∈ S <;> simp [restrict_apply, hi]
  · have hsum : (∑ i : Fin n, restrict (fun _ : Fin n => (1 : ℝ)) S i)
        = (S.card : ℝ) := by
      have h : ∀ i : Fin n, restrict (fun _ : Fin n => (1 : ℝ)) S i
          = (if i ∈ S then (1 : ℝ) else 0) := fun i => rfl
      simp_rw [h]
      rw [← Finset.sum_filter]
      have hfilter : (Finset.univ : Finset (Fin n)).filter (fun i => i ∈ S) = S := by
        ext i
        simp
      rw [hfilter]
      simp
    rw [hsum]
    exact_mod_cast hcard

/-- The support indicator price reproduces the sum of all demand coordinates. -/
lemma priceValue_restrict_one_eq_sum (n : ℕ) (d : Fin n → ℝ) :
    priceValue n (restrict (fun _ : Fin n => (1 : ℝ)) (support d)) d =
      ∑ i : Fin n, d i := by
  unfold priceValue
  refine Finset.sum_congr rfl ?_
  intro i _
  by_cases hi : i ∈ support d
  · simp [restrict_apply, hi]
  · have hzero : d i = 0 := by
      by_contra hd
      exact hi ((mem_support d i).mpr hd)
    simp [restrict_apply, hi, hzero]

/-- On sparse nonnegative demands, Economy II's cost equals the sum of quantities. -/
theorem cappedCubeCost_eq_sum_of_support_card_le {n k : ℕ} {d : Fin n → ℝ}
    (hd : 0 ≤ d) (hcard : (support d).card ≤ k) :
    cappedCubeCost n k d = ∑ i : Fin n, d i := by
  refine le_antisymm (cappedCubeCost_le_sum hd) ?_
  have hp : restrict (fun _ : Fin n => (1 : ℝ)) (support d) ∈ cappedCube n k :=
    restrict_one_mem_cappedCube hcard
  calc (∑ i : Fin n, d i)
      = priceValue n (restrict (fun _ : Fin n => (1 : ℝ)) (support d)) d := by
        rw [priceValue_restrict_one_eq_sum]
    _ ≤ cappedCubeCost n k d := le_cappedCubeCost hp

/-- Economies I and II agree on nonnegative demands supported on at most `k` coordinates. -/
theorem economyTwoCost_eq_economyOneCost
    {n k : ℕ} (hk : 1 ≤ k) (hkn : k ≤ n)
    {d : Fin n → ℝ} (hd : 0 ≤ d) (hcard : (support d).card ≤ k) :
    economyTwoCost n k d = economyOneCost n d := by
  rw [economyTwoCost_apply, economyOneCost_apply]
  exact cappedCubeCost_eq_sum_of_support_card_le hd hcard

/-- A feasible price whose coordinates sum to `k` exists when `1 ≤ k ≤ n`. -/
lemma exists_cappedCube_sum_eq {n k : ℕ} (hk : 1 ≤ k) (hkn : k ≤ n) :
    ∃ p ∈ cappedCube n k, ∑ i : Fin n, p i = (k : ℝ) := by
  have hn : 0 < n := by omega
  have hnR : (0 : ℝ) < (n : ℝ) := by exact_mod_cast hn
  have hkR : (0 : ℝ) ≤ (k : ℝ) := by exact_mod_cast (Nat.zero_le k)
  have hknR : (k : ℝ) ≤ (n : ℝ) := by exact_mod_cast hkn
  refine ⟨fun _ : Fin n => (k : ℝ) / (n : ℝ), ?_, ?_⟩
  · refine ⟨?_, ?_, ?_⟩
    · intro i
      exact div_nonneg hkR (le_of_lt hnR)
    · intro i
      exact (div_le_one hnR).mpr hknR
    · simp only [Finset.sum_const, Finset.card_univ, Fintype.card_fin, nsmul_eq_mul]
      field_simp [hnR.ne']
      norm_num
  · simp only [Finset.sum_const, Finset.card_univ, Fintype.card_fin, nsmul_eq_mul]
    field_simp [hnR.ne']

/-- Economy II costs `k` at the all-ones demand when `1 ≤ k ≤ n`. -/
theorem economyTwoCost_one {n k : ℕ} (hk : 1 ≤ k) (hkn : k ≤ n) :
    economyTwoCost n k (fun _ : Fin n => (1 : ℝ)) = (k : ℝ) := by
  rw [economyTwoCost_apply]
  refine le_antisymm ?_ ?_
  · refine cappedCubeCost_le ?_
    intro p hp
    have h : priceValue n p (fun _ : Fin n => (1 : ℝ)) = ∑ i : Fin n, p i := by
      unfold priceValue
      refine Finset.sum_congr rfl ?_
      intro i _
      simp
    rw [h]
    exact hp.2.2
  · obtain ⟨p, hp, hsum⟩ := exists_cappedCube_sum_eq hk hkn
    have h : priceValue n p (fun _ : Fin n => (1 : ℝ)) = (k : ℝ) := by
      have h1 : priceValue n p (fun _ : Fin n => (1 : ℝ)) = ∑ i : Fin n, p i := by
        unfold priceValue
        refine Finset.sum_congr rfl ?_
        intro i _
        simp
      rw [h1, hsum]
    rw [← h]
    exact le_cappedCubeCost hp

/-- Sharpness at unit demand: `C_I(1) = n`, `C_II(1) = k`, and the ratio is `n / k`. -/
theorem sharp_example {n k : ℕ} (hk : 1 ≤ k) (hkn : k ≤ n) :
    economyOneCost n (fun _ : Fin n => (1 : ℝ)) = (n : ℝ) ∧
    economyTwoCost n k (fun _ : Fin n => (1 : ℝ)) = (k : ℝ) ∧
    economyOneCost n (fun _ : Fin n => (1 : ℝ)) /
        economyTwoCost n k (fun _ : Fin n => (1 : ℝ)) = (n : ℝ) / (k : ℝ) := by
  refine ⟨economyOneCost_one n, economyTwoCost_one hk hkn, ?_⟩
  rw [economyOneCost_one, economyTwoCost_one hk hkn]

/-- Three-coordinate demand vector notation. -/
def vec3 (a b c : ℝ) : Fin 3 → ℝ :=
  ![a, b, c]

/-- The `n = 3, k = 2` table values for both economies. -/
theorem table_n3_k2 :
    economyOneCost 3 (vec3 1 0 0) = 1 ∧
    economyTwoCost 3 2 (vec3 1 0 0) = 1 ∧
    economyOneCost 3 (vec3 2 5 0) = 7 ∧
    economyTwoCost 3 2 (vec3 2 5 0) = 7 ∧
    economyOneCost 3 (vec3 1 1 1) = 3 ∧
    economyTwoCost 3 2 (vec3 1 1 1) = 2 ∧
    economyOneCost 3 (vec3 2 5 1) = 8 ∧
    economyTwoCost 3 2 (vec3 2 5 1) = 7 := by
  have hone : ∀ a b c : ℝ,
      economyOneCost 3 (vec3 a b c) = a + b + c := by
    intro a b c
    simp [economyOneCost_apply, vec3, Fin.sum_univ_three]
  have hmem100 : vec3 (1 : ℝ) 0 0 ∈ cappedCube 3 2 := by
    refine ⟨?_, ?_, ?_⟩
    · intro i; fin_cases i <;> simp [vec3]
    · intro i; fin_cases i <;> simp [vec3]
    · simp [vec3, Fin.sum_univ_three]
  have hmem110 : vec3 (1 : ℝ) 1 0 ∈ cappedCube 3 2 := by
    refine ⟨?_, ?_, ?_⟩
    · intro i; fin_cases i <;> simp [vec3]
    · intro i; fin_cases i <;> simp [vec3]
    · simp [vec3, Fin.sum_univ_three]; norm_num
  have hpv100 : ∀ p : Fin 3 → ℝ,
      priceValue 3 p (vec3 1 0 0) = p 0 := by
    intro p
    simp [priceValue, vec3, Fin.sum_univ_three]
  have hpv110 : ∀ p : Fin 3 → ℝ,
      priceValue 3 p (vec3 2 5 0) = 2 * p 0 + 5 * p 1 := by
    intro p
    simp [priceValue, vec3, Fin.sum_univ_three]
    ring
  have hpv251 : ∀ p : Fin 3 → ℝ,
      priceValue 3 p (vec3 2 5 1) = 2 * p 0 + 5 * p 1 + p 2 := by
    intro p
    simp [priceValue, vec3, Fin.sum_univ_three]
    ring
  have hsum3 : ∀ p : Fin 3 → ℝ,
      (∑ i : Fin 3, p i) = p 0 + p 1 + p 2 := by
    intro p
    simp [Fin.sum_univ_three]
  have h100 : economyTwoCost 3 2 (vec3 1 0 0) = 1 := by
    rw [economyTwoCost_apply]
    refine le_antisymm ?_ ?_
    · refine cappedCubeCost_le ?_
      intro p hp
      rw [hpv100 p]
      have h := hp.2.1 0
      linarith
    · have hval : priceValue 3 (vec3 (1 : ℝ) 0 0) (vec3 1 0 0) = 1 := by
        rw [hpv100]
        norm_num [vec3]
      calc (1 : ℝ)
          = priceValue 3 (vec3 (1 : ℝ) 0 0) (vec3 1 0 0) := hval.symm
        _ ≤ cappedCubeCost 3 2 (vec3 1 0 0) := le_cappedCubeCost hmem100
  have h250 : economyTwoCost 3 2 (vec3 2 5 0) = 7 := by
    rw [economyTwoCost_apply]
    refine le_antisymm ?_ ?_
    · refine cappedCubeCost_le ?_
      intro p hp
      rw [hpv110 p]
      have hle1 := hp.2.1 1
      have hsum : p 0 + p 1 + p 2 ≤ 2 := by
        have := hp.2.2
        rwa [hsum3] at this
      have hnon2 := hp.1 2
      linarith
    · have hval : priceValue 3 (vec3 (1 : ℝ) 1 0) (vec3 2 5 0) = 7 := by
        rw [hpv110]
        norm_num [vec3]
      rw [← hval]
      exact le_cappedCubeCost hmem110
  have h111 : economyTwoCost 3 2 (vec3 1 1 1) = 2 := by
    have hvec : vec3 (1 : ℝ) 1 1 = (fun _ : Fin 3 => (1 : ℝ)) := by
      funext i
      fin_cases i <;> simp [vec3]
    rw [hvec]
    exact economyTwoCost_one (by norm_num) (by norm_num)
  have h251 : economyTwoCost 3 2 (vec3 2 5 1) = 7 := by
    rw [economyTwoCost_apply]
    refine le_antisymm ?_ ?_
    · refine cappedCubeCost_le ?_
      intro p hp
      rw [hpv251 p]
      have hle1 := hp.2.1 1
      have hsum : p 0 + p 1 + p 2 ≤ 2 := by
        have := hp.2.2
        rwa [hsum3] at this
      have hnon2 := hp.1 2
      nlinarith
    · have hval : priceValue 3 (vec3 (1 : ℝ) 1 0) (vec3 2 5 1) = 7 := by
        rw [hpv251]
        norm_num [vec3]
      rw [← hval]
      exact le_cappedCubeCost hmem110
  refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · rw [hone]; norm_num
  · exact h100
  · rw [hone]; norm_num
  · exact h250
  · rw [hone]; norm_num
  · exact h111
  · rw [hone]; norm_num
  · exact h251

end Production
end LeanMarx
