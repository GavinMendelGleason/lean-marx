import Mathlib
import LeanMarx.Production.Kliman.Moments

/-!
# Four-industry family

For `a = 6/5` and `0 < t < 1/10`, with cost vector
`C = (100, 100, 1000, 1000)`, value totals
`V = C ⊙ (a + t, a - t, a + t, a - t)` and price totals
`P = C ⊙ (a + t, a - t, a - t, a + t)`, the module proves:

- `P` and `V` both sum to `2640` and both exceed `C` componentwise.
- The cost-adjusted level series `V / C` and `P / C` have correlation
  exactly zero on `CorrDomain`, and so do the cost-adjusted log series
  `log (V / C)` and `log (P / C)`; both domains are proved nondegenerate.
- The maximum relative price–value deviation
  `max_i |P_i / V_i - 1|` is `2t / (a - t)`.
- The raw log correlation of `log P` and `log V` is
  `m^2 / (m^2 + h^2)` with `m = (1/2) log 10` and
  `h = (1/2) log ((a + t) / (a - t))`, and tends to `1` as `t ↓ 0`.
- For every `δ > 0` there is an admissible `t` with all of these properties
  and maximum deviation below `δ`; the explicit choice
  `min (1/20) (δ/4)` is proved to work.
- At `t = 1/100` the table is
  `V = (121, 119, 1210, 1190)`, `P = (121, 119, 1190, 1210)`,
  with adjusted level and log correlations zero and maximum deviation
  `2/119`.

## Public definitions

- `a`
- `C`
- `V`
- `P`
- `levelV`
- `levelP`
- `logLevelV`
- `logLevelP`
- `logV`
- `logP`
- `m`
- `h`
- `maxDeviation`
- `toleranceWitness`
- `rawLogCorr`

## Public theorems

- `V_P_pos`
- `sum_V_P`
- `componentwise_dominance`
- `corrDomain_level`
- `corr_level_eq_zero`
- `corrDomain_logLevel`
- `corr_logLevel_eq_zero`
- `max_deviation`
- `corrDomain_logP_logV`
- `corr_logP_logV`
- `rawLogCorr_eq`
- `rawLogCorr_tendsto_one`
- `toleranceWitness_spec`
- `exists_family_with_tolerance`
- `V_one_hundredth`
- `P_one_hundredth`
- `levelV_one_hundredth`
- `levelP_one_hundredth`
- `sums_one_hundredth`
- `dominance_one_hundredth`
- `corrDomain_one_hundredth`
- `corr_level_one_hundredth`
- `corr_logLevel_one_hundredth`
- `max_deviation_one_hundredth`
- `h_one_hundredth`
- `corr_logP_logV_one_hundredth`
- `rawLogCorr_one_hundredth`
-/

open Matrix

namespace LeanMarx.Production.Kliman

noncomputable def a : ℝ := 6 / 5

noncomputable def C : Fin 4 → ℝ := ![100, 100, 1000, 1000]

noncomputable def V (t : ℝ) : Fin 4 → ℝ :=
  fun i => C i * ![(a + t), (a - t), (a + t), (a - t)] i

noncomputable def P (t : ℝ) : Fin 4 → ℝ :=
  fun i => C i * ![(a + t), (a - t), (a - t), (a + t)] i

noncomputable def levelV (t : ℝ) : Fin 4 → ℝ := fun i => V t i / C i

noncomputable def levelP (t : ℝ) : Fin 4 → ℝ := fun i => P t i / C i

noncomputable def logLevelV (t : ℝ) : Fin 4 → ℝ := fun i => Real.log (levelV t i)

noncomputable def logLevelP (t : ℝ) : Fin 4 → ℝ := fun i => Real.log (levelP t i)

noncomputable def logV (t : ℝ) : Fin 4 → ℝ := fun i => Real.log (V t i)

noncomputable def logP (t : ℝ) : Fin 4 → ℝ := fun i => Real.log (P t i)

noncomputable def m : ℝ := (1 / 2 : ℝ) * Real.log 10

noncomputable def h (t : ℝ) : ℝ :=
  (1 / 2 : ℝ) * Real.log ((a + t) / (a - t))

noncomputable def maxDeviation (t : ℝ) : ℝ :=
  (Finset.univ : Finset (Fin 4)).sup' ⟨(0 : Fin 4), Finset.mem_univ _⟩
    (fun i : Fin 4 => |P t i / V t i - 1|)

noncomputable def toleranceWitness (δ : ℝ) : ℝ := min (1 / 20) (δ / 4)

noncomputable def rawLogCorr (t : ℝ) : ℝ := by
  classical
  exact
    if hdom : CorrDomain (logP t) (logV t) then
      corr (logP t) (logV t) hdom
    else
      0

theorem V_P_pos (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10) :
    (∀ i : Fin 4, 0 < V t i) ∧ (∀ i : Fin 4, 0 < P t i) := by
  constructor
  · intro i
    fin_cases i <;> simp [V, C, a] <;> nlinarith [ht0, ht1]
  · intro i
    fin_cases i <;> simp [P, C, a] <;> nlinarith [ht0, ht1]

theorem sum_V_P (t : ℝ) :
    (∑ i : Fin 4, V t i = 2640) ∧ (∑ i : Fin 4, P t i = 2640) := by
  constructor
  · rw [Fin.sum_univ_four]
    simp [V, C, a]
    ring
  · rw [Fin.sum_univ_four]
    simp [P, C, a]
    ring

theorem componentwise_dominance (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10) :
    (∀ i : Fin 4, C i < V t i) ∧ (∀ i : Fin 4, C i < P t i) := by
  constructor
  · intro i
    fin_cases i <;> simp [V, C, a] <;> nlinarith [ht0, ht1]
  · intro i
    fin_cases i <;> simp [P, C, a] <;> nlinarith [ht0, ht1]

theorem corrDomain_level (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10) :
    CorrDomain (levelV t) (levelP t) := by
  have hV : levelV t = ![a + t, a - t, a + t, a - t] := by
    funext i
    fin_cases i <;> simp [levelV, V, C]
  have hP : levelP t = ![a + t, a - t, a - t, a + t] := by
    funext i
    fin_cases i <;> simp [levelP, P, C]
  have hS : S (levelV t) = 4 * t ^ 2 := by
    rw [hV]
    simp [S, center, mean, Fin.sum_univ_four]
    ring
  have hS' : S (levelP t) = 4 * t ^ 2 := by
    rw [hP]
    simp [S, center, mean, Fin.sum_univ_four]
    ring
  rw [CorrDomain_iff]
  constructor
  · rw [hS]
    nlinarith [ht0]
  · rw [hS']
    nlinarith [ht0]

theorem corr_level_eq_zero (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10)
    (hdom : CorrDomain (levelV t) (levelP t)) :
    corr (levelV t) (levelP t) hdom = 0 := by
  have hV : levelV t = ![a + t, a - t, a + t, a - t] := by
    funext i
    fin_cases i <;> simp [levelV, V, C]
  have hP : levelP t = ![a + t, a - t, a - t, a + t] := by
    funext i
    fin_cases i <;> simp [levelP, P, C]
  have hB : B (levelV t) (levelP t) = 0 := by
    rw [hV, hP]
    simp [B, center, mean, Fin.sum_univ_four]
    ring
  exact (corr_eq_zero_iff _ _ hdom).mpr hB

theorem corrDomain_logLevel (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10) :
    CorrDomain (logLevelV t) (logLevelP t) := by
  have hV : levelV t = ![a + t, a - t, a + t, a - t] := by
    funext i
    fin_cases i <;> simp [levelV, V, C]
  have hP : levelP t = ![a + t, a - t, a - t, a + t] := by
    funext i
    fin_cases i <;> simp [levelP, P, C]
  have hap : 0 < a + t := by unfold a; linarith
  have ham : 0 < a - t := by unfold a; linarith
  have hh_eq : h t = (Real.log (a + t) - Real.log (a - t)) / 2 := by
    unfold h
    rw [Real.log_div hap.ne' ham.ne']
    ring
  have hlogV : logLevelV t =
      ![Real.log (a + t), Real.log (a - t), Real.log (a + t), Real.log (a - t)] := by
    funext i
    fin_cases i <;> simp [logLevelV, hV]
  have hlogP : logLevelP t =
      ![Real.log (a + t), Real.log (a - t), Real.log (a - t), Real.log (a + t)] := by
    funext i
    fin_cases i <;> simp [logLevelP, hP]
  have hcV : center (logLevelV t) = ![h t, -h t, h t, -h t] := by
    funext i
    fin_cases i <;>
      simp [center, mean, hlogV, hh_eq, Fin.sum_univ_four] <;> ring
  have hcP : center (logLevelP t) = ![h t, -h t, -h t, h t] := by
    funext i
    fin_cases i <;>
      simp [center, mean, hlogP, hh_eq, Fin.sum_univ_four] <;> ring
  have hS : S (logLevelV t) = 4 * (h t) ^ 2 := by
    simp [S, hcV, Fin.sum_univ_four]
    ring
  have hS' : S (logLevelP t) = 4 * (h t) ^ 2 := by
    simp [S, hcP, Fin.sum_univ_four]
    ring
  have hhpos : 0 < h t := by
    unfold h
    have hrat : 1 < (a + t) / (a - t) := by
      rw [one_lt_div ham]
      linarith
    have hl : 0 < Real.log ((a + t) / (a - t)) := Real.log_pos hrat
    linarith
  rw [CorrDomain_iff]
  constructor
  · rw [hS]
    nlinarith [hhpos]
  · rw [hS']
    nlinarith [hhpos]

theorem corr_logLevel_eq_zero (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10)
    (hdom : CorrDomain (logLevelV t) (logLevelP t)) :
    corr (logLevelV t) (logLevelP t) hdom = 0 := by
  have hV : levelV t = ![a + t, a - t, a + t, a - t] := by
    funext i
    fin_cases i <;> simp [levelV, V, C]
  have hP : levelP t = ![a + t, a - t, a - t, a + t] := by
    funext i
    fin_cases i <;> simp [levelP, P, C]
  have hap : 0 < a + t := by unfold a; linarith
  have ham : 0 < a - t := by unfold a; linarith
  have hh_eq : h t = (Real.log (a + t) - Real.log (a - t)) / 2 := by
    unfold h
    rw [Real.log_div hap.ne' ham.ne']
    ring
  have hlogV : logLevelV t =
      ![Real.log (a + t), Real.log (a - t), Real.log (a + t), Real.log (a - t)] := by
    funext i
    fin_cases i <;> simp [logLevelV, hV]
  have hlogP : logLevelP t =
      ![Real.log (a + t), Real.log (a - t), Real.log (a - t), Real.log (a + t)] := by
    funext i
    fin_cases i <;> simp [logLevelP, hP]
  have hcV : center (logLevelV t) = ![h t, -h t, h t, -h t] := by
    funext i
    fin_cases i <;>
      simp [center, mean, hlogV, hh_eq, Fin.sum_univ_four] <;> ring
  have hcP : center (logLevelP t) = ![h t, -h t, -h t, h t] := by
    funext i
    fin_cases i <;>
      simp [center, mean, hlogP, hh_eq, Fin.sum_univ_four] <;> ring
  have hB : B (logLevelV t) (logLevelP t) = 0 := by
    simp [B, hcV, hcP, Fin.sum_univ_four]
  exact (corr_eq_zero_iff _ _ hdom).mpr hB

theorem max_deviation (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10) :
    maxDeviation t = 2 * t / (a - t) := by
  have hap : 0 < a + t := by unfold a; linarith
  have ham : 0 < a - t := by unfold a; linarith
  have hdev0 : |P t 0 / V t 0 - 1| = 0 := by
    have hV0 : V t 0 = 100 * (a + t) := by simp [V, C]
    have hP0 : P t 0 = 100 * (a + t) := by simp [P, C]
    rw [hV0, hP0, div_self (mul_pos (by norm_num) hap).ne', sub_self, abs_zero]
  have hdev1 : |P t 1 / V t 1 - 1| = 0 := by
    have hV1 : V t 1 = 100 * (a - t) := by simp [V, C]
    have hP1 : P t 1 = 100 * (a - t) := by simp [P, C]
    rw [hV1, hP1, div_self (mul_pos (by norm_num) ham).ne', sub_self, abs_zero]
  have hdev2 : |P t 2 / V t 2 - 1| = 2 * t / (a + t) := by
    have hV2 : V t 2 = 1000 * (a + t) := by simp [V, C]
    have hP2 : P t 2 = 1000 * (a - t) := by simp [P, C]
    have hratio : P t 2 / V t 2 = (a - t) / (a + t) := by
      rw [hV2, hP2, mul_div_mul_left _ _ (by norm_num : (1000 : ℝ) ≠ 0)]
    rw [hratio]
    have hval : (a - t) / (a + t) - 1 = -(2 * t / (a + t)) := by
      field_simp [hap.ne']
      ring
    rw [hval, abs_neg, abs_of_pos (div_pos (by linarith) hap)]
  have hdev3 : |P t 3 / V t 3 - 1| = 2 * t / (a - t) := by
    have hV3 : V t 3 = 1000 * (a - t) := by simp [V, C]
    have hP3 : P t 3 = 1000 * (a + t) := by simp [P, C]
    have hratio : P t 3 / V t 3 = (a + t) / (a - t) := by
      rw [hV3, hP3, mul_div_mul_left _ _ (by norm_num : (1000 : ℝ) ≠ 0)]
    rw [hratio]
    have hval : (a + t) / (a - t) - 1 = 2 * t / (a - t) := by
      field_simp [ham.ne']
      ring
    rw [hval, abs_of_pos (div_pos (by linarith) ham)]
  have hle : ∀ i : Fin 4, |P t i / V t i - 1| ≤ 2 * t / (a - t) := by
    intro i
    fin_cases i
    · dsimp
      rw [hdev0]
      exact (div_pos (by linarith) ham).le
    · dsimp
      rw [hdev1]
      exact (div_pos (by linarith) ham).le
    · dsimp
      rw [hdev2]
      rw [div_le_div_iff₀ hap ham]
      nlinarith [ht0]
    · dsimp
      rw [hdev3]
  unfold maxDeviation
  apply le_antisymm
  · apply Finset.sup'_le
    intro i _
    exact hle i
  · rw [← hdev3]
    exact Finset.le_sup' (f := fun i : Fin 4 => |P t i / V t i - 1|)
      (Finset.mem_univ (3 : Fin 4))

theorem corrDomain_logP_logV (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10) :
    CorrDomain (logP t) (logV t) := by
  have hap : 0 < a + t := by unfold a; linarith
  have ham : 0 < a - t := by unfold a; linarith
  have hmpos : 0 < m := by
    unfold m
    have hl : 0 < Real.log 10 := Real.log_pos (by norm_num)
    linarith
  have hlog100 : Real.log 100 = 4 * m := by
    have h : (100 : ℝ) = 10 ^ 2 := by norm_num
    rw [h, Real.log_pow, m]
    push_cast
    ring
  have hlog1000 : Real.log 1000 = 6 * m := by
    have h : (1000 : ℝ) = 10 ^ 3 := by norm_num
    rw [h, Real.log_pow, m]
    push_cast
    ring
  have hh_eq : h t = (Real.log (a + t) - Real.log (a - t)) / 2 := by
    unfold h
    rw [Real.log_div hap.ne' ham.ne']
    ring
  have hlogV : logV t =
      ![4 * m + Real.log (a + t), 4 * m + Real.log (a - t),
        6 * m + Real.log (a + t), 6 * m + Real.log (a - t)] := by
    funext i
    fin_cases i
    · simp [logV, V, C]
      rw [Real.log_mul (by norm_num : (100 : ℝ) ≠ 0) hap.ne', hlog100]
    · simp [logV, V, C]
      rw [Real.log_mul (by norm_num : (100 : ℝ) ≠ 0) ham.ne', hlog100]
    · simp [logV, V, C]
      rw [Real.log_mul (by norm_num : (1000 : ℝ) ≠ 0) hap.ne', hlog1000]
    · simp [logV, V, C]
      rw [Real.log_mul (by norm_num : (1000 : ℝ) ≠ 0) ham.ne', hlog1000]
  have hlogP : logP t =
      ![4 * m + Real.log (a + t), 4 * m + Real.log (a - t),
        6 * m + Real.log (a - t), 6 * m + Real.log (a + t)] := by
    funext i
    fin_cases i
    · simp [logP, P, C]
      rw [Real.log_mul (by norm_num : (100 : ℝ) ≠ 0) hap.ne', hlog100]
    · simp [logP, P, C]
      rw [Real.log_mul (by norm_num : (100 : ℝ) ≠ 0) ham.ne', hlog100]
    · simp [logP, P, C]
      rw [Real.log_mul (by norm_num : (1000 : ℝ) ≠ 0) ham.ne', hlog1000]
    · simp [logP, P, C]
      rw [Real.log_mul (by norm_num : (1000 : ℝ) ≠ 0) hap.ne', hlog1000]
  have hcV : center (logV t) = ![-m + h t, -m - h t, m + h t, m - h t] := by
    funext i
    fin_cases i <;>
      simp [center, mean, hlogV, hh_eq, Fin.sum_univ_four] <;> ring
  have hcP : center (logP t) = ![-m + h t, -m - h t, m - h t, m + h t] := by
    funext i
    fin_cases i <;>
      simp [center, mean, hlogP, hh_eq, Fin.sum_univ_four] <;> ring
  have hS : S (logV t) = 4 * (m ^ 2 + (h t) ^ 2) := by
    simp [S, hcV, Fin.sum_univ_four]
    ring
  have hS' : S (logP t) = 4 * (m ^ 2 + (h t) ^ 2) := by
    simp [S, hcP, Fin.sum_univ_four]
    ring
  have hpos : 0 < m ^ 2 + (h t) ^ 2 := by
    have hm2 : 0 < m ^ 2 := pow_pos hmpos 2
    have hh2 : 0 ≤ (h t) ^ 2 := sq_nonneg _
    linarith
  rw [CorrDomain_iff]
  constructor
  · rw [hS']
    nlinarith [hpos]
  · rw [hS]
    nlinarith [hpos]

theorem corr_logP_logV (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10)
    (hdom : CorrDomain (logP t) (logV t)) :
    corr (logP t) (logV t) hdom = m ^ 2 / (m ^ 2 + h t ^ 2) := by
  have hap : 0 < a + t := by unfold a; linarith
  have ham : 0 < a - t := by unfold a; linarith
  have hmpos : 0 < m := by
    unfold m
    have hl : 0 < Real.log 10 := Real.log_pos (by norm_num)
    linarith
  have hlog100 : Real.log 100 = 4 * m := by
    have h : (100 : ℝ) = 10 ^ 2 := by norm_num
    rw [h, Real.log_pow, m]
    push_cast
    ring
  have hlog1000 : Real.log 1000 = 6 * m := by
    have h : (1000 : ℝ) = 10 ^ 3 := by norm_num
    rw [h, Real.log_pow, m]
    push_cast
    ring
  have hh_eq : h t = (Real.log (a + t) - Real.log (a - t)) / 2 := by
    unfold h
    rw [Real.log_div hap.ne' ham.ne']
    ring
  have hlogV : logV t =
      ![4 * m + Real.log (a + t), 4 * m + Real.log (a - t),
        6 * m + Real.log (a + t), 6 * m + Real.log (a - t)] := by
    funext i
    fin_cases i
    · simp [logV, V, C]
      rw [Real.log_mul (by norm_num : (100 : ℝ) ≠ 0) hap.ne', hlog100]
    · simp [logV, V, C]
      rw [Real.log_mul (by norm_num : (100 : ℝ) ≠ 0) ham.ne', hlog100]
    · simp [logV, V, C]
      rw [Real.log_mul (by norm_num : (1000 : ℝ) ≠ 0) hap.ne', hlog1000]
    · simp [logV, V, C]
      rw [Real.log_mul (by norm_num : (1000 : ℝ) ≠ 0) ham.ne', hlog1000]
  have hlogP : logP t =
      ![4 * m + Real.log (a + t), 4 * m + Real.log (a - t),
        6 * m + Real.log (a - t), 6 * m + Real.log (a + t)] := by
    funext i
    fin_cases i
    · simp [logP, P, C]
      rw [Real.log_mul (by norm_num : (100 : ℝ) ≠ 0) hap.ne', hlog100]
    · simp [logP, P, C]
      rw [Real.log_mul (by norm_num : (100 : ℝ) ≠ 0) ham.ne', hlog100]
    · simp [logP, P, C]
      rw [Real.log_mul (by norm_num : (1000 : ℝ) ≠ 0) ham.ne', hlog1000]
    · simp [logP, P, C]
      rw [Real.log_mul (by norm_num : (1000 : ℝ) ≠ 0) hap.ne', hlog1000]
  have hcV : center (logV t) = ![-m + h t, -m - h t, m + h t, m - h t] := by
    funext i
    fin_cases i <;>
      simp [center, mean, hlogV, hh_eq, Fin.sum_univ_four] <;> ring
  have hcP : center (logP t) = ![-m + h t, -m - h t, m - h t, m + h t] := by
    funext i
    fin_cases i <;>
      simp [center, mean, hlogP, hh_eq, Fin.sum_univ_four] <;> ring
  have hS : S (logV t) = 4 * (m ^ 2 + (h t) ^ 2) := by
    simp [S, hcV, Fin.sum_univ_four]
    ring
  have hS' : S (logP t) = 4 * (m ^ 2 + (h t) ^ 2) := by
    simp [S, hcP, Fin.sum_univ_four]
    ring
  have hB : B (logP t) (logV t) = 4 * m ^ 2 := by
    simp [B, hcP, hcV, Fin.sum_univ_four]
    ring
  have hpos : 0 < m ^ 2 + (h t) ^ 2 := by
    have hm2 : 0 < m ^ 2 := pow_pos hmpos 2
    have hh2 : 0 ≤ (h t) ^ 2 := sq_nonneg _
    linarith
  unfold corr
  rw [hB, hS', hS]
  have hsqrt : Real.sqrt ((4 * (m ^ 2 + (h t) ^ 2)) * (4 * (m ^ 2 + (h t) ^ 2))) =
      4 * (m ^ 2 + (h t) ^ 2) := by
    rw [← sq]
    exact Real.sqrt_sq (by nlinarith [hpos])
  rw [hsqrt]
  field_simp [hpos.ne']

theorem rawLogCorr_eq (t : ℝ) (ht0 : 0 < t) (ht1 : t < 1 / 10) :
    rawLogCorr t = m ^ 2 / (m ^ 2 + h t ^ 2) := by
  classical
  unfold rawLogCorr
  split_ifs with hdom
  · exact corr_logP_logV t ht0 ht1 hdom
  · exfalso
    exact hdom (corrDomain_logP_logV t ht0 ht1)

theorem rawLogCorr_tendsto_one :
    Filter.Tendsto rawLogCorr (nhdsWithin (0 : ℝ) (Set.Ioi 0)) (nhds (1 : ℝ)) := by
  classical
  have hmpos : 0 < m := by
    unfold m
    have hl : 0 < Real.log 10 := Real.log_pos (by norm_num)
    linarith
  have hh : Filter.Tendsto h (nhds (0 : ℝ)) (nhds (0 : ℝ)) := by
    have hcont : ContinuousAt h 0 := by
      unfold h
      have hnum : ContinuousAt (fun t : ℝ => a + t) 0 :=
        continuousAt_const.add continuousAt_id
      have hden : ContinuousAt (fun t : ℝ => a - t) 0 :=
        continuousAt_const.sub continuousAt_id
      have hquot : ContinuousAt (fun t : ℝ => (a + t) / (a - t)) 0 :=
        hnum.div hden (by norm_num [a])
      have hlog : ContinuousAt (fun t : ℝ => Real.log ((a + t) / (a - t))) 0 :=
        hquot.log (by norm_num [a])
      exact continuousAt_const.mul hlog
    have h0 : h 0 = 0 := by
      unfold h
      norm_num [a]
    simpa [h0] using hcont.tendsto
  have hh' : Filter.Tendsto h (nhdsWithin (0 : ℝ) (Set.Ioi 0)) (nhds (0 : ℝ)) :=
    hh.mono_left nhdsWithin_le_nhds
  have hden0 : m ^ 2 + (0 : ℝ) ^ 2 ≠ 0 := by
    have : 0 < m ^ 2 := pow_pos hmpos 2
    nlinarith
  have hg : ContinuousAt (fun y : ℝ => m ^ 2 / (m ^ 2 + y ^ 2)) 0 := by
    have hsq : ContinuousAt (fun y : ℝ => y ^ 2) 0 := continuousAt_id.pow 2
    have hden : ContinuousAt (fun y : ℝ => m ^ 2 + y ^ 2) 0 :=
      continuousAt_const.add hsq
    exact continuousAt_const.div hden hden0
  have hg0 : (fun y : ℝ => m ^ 2 / (m ^ 2 + y ^ 2)) 0 = 1 := by
    show m ^ 2 / (m ^ 2 + (0 : ℝ) ^ 2) = 1
    rw [zero_pow (by norm_num), add_zero]
    exact div_self (pow_pos hmpos 2).ne'
  have hcomp : Filter.Tendsto (fun y : ℝ => m ^ 2 / (m ^ 2 + y ^ 2))
      (nhds (0 : ℝ)) (nhds (1 : ℝ)) := by
    have h := hg.tendsto
    have hg0' : m ^ 2 / (m ^ 2 + (0 : ℝ) ^ 2) = 1 := hg0
    rw [hg0'] at h
    exact h
  have hlim : Filter.Tendsto (fun t : ℝ => m ^ 2 / (m ^ 2 + h t ^ 2))
      (nhdsWithin (0 : ℝ) (Set.Ioi 0)) (nhds (1 : ℝ)) :=
    hcomp.comp hh'
  have hev : ∀ᶠ t in nhdsWithin (0 : ℝ) (Set.Ioi 0), t < 1 / 10 := by
    have hmem : Set.Iio (1 / 10 : ℝ) ∈ nhds (0 : ℝ) := Iio_mem_nhds (by norm_num)
    exact mem_nhdsWithin_of_mem_nhds hmem
  have heq : (fun t : ℝ => m ^ 2 / (m ^ 2 + h t ^ 2)) =ᶠ[nhdsWithin (0 : ℝ) (Set.Ioi 0)]
      rawLogCorr := by
    filter_upwards [self_mem_nhdsWithin, hev] with t ht0 ht1
    exact (rawLogCorr_eq t ht0 ht1).symm
  exact Filter.Tendsto.congr' heq hlim

theorem toleranceWitness_spec (δ : ℝ) (hδ : 0 < δ) :
    0 < toleranceWitness δ ∧
    toleranceWitness δ < 1 / 10 ∧
    maxDeviation (toleranceWitness δ) < δ := by
  unfold toleranceWitness
  have ht0 : 0 < min (1 / 20 : ℝ) (δ / 4) :=
    lt_min (by norm_num) (by nlinarith)
  have ht1 : min (1 / 20 : ℝ) (δ / 4) < 1 / 10 := by
    have h := min_le_left (1 / 20 : ℝ) (δ / 4)
    linarith
  have htle : min (1 / 20 : ℝ) (δ / 4) ≤ δ / 4 := min_le_right _ _
  have hden : 1 < a - min (1 / 20 : ℝ) (δ / 4) := by
    have h := min_le_left (1 / 20 : ℝ) (δ / 4)
    unfold a
    linarith
  refine ⟨ht0, ht1, ?_⟩
  rw [max_deviation _ ht0 ht1]
  have h2tpos : 0 < 2 * min (1 / 20 : ℝ) (δ / 4) := by linarith
  have h1 : 2 * min (1 / 20 : ℝ) (δ / 4) / (a - min (1 / 20 : ℝ) (δ / 4)) <
      2 * min (1 / 20 : ℝ) (δ / 4) := div_lt_self h2tpos hden
  have h2 : 2 * min (1 / 20 : ℝ) (δ / 4) ≤ 2 * (δ / 4) := by linarith
  linarith

theorem exists_family_with_tolerance (δ : ℝ) (hδ : 0 < δ) :
    ∃ t : ℝ, ∃ (ht0 : 0 < t) (ht1 : t < 1 / 10),
      (∑ i : Fin 4, V t i = 2640) ∧
      (∑ i : Fin 4, P t i = 2640) ∧
      (∀ i : Fin 4, C i < V t i) ∧
      (∀ i : Fin 4, C i < P t i) ∧
      CorrDomain (levelV t) (levelP t) ∧
      CorrDomain (logLevelV t) (logLevelP t) ∧
      CorrDomain (logP t) (logV t) ∧
      corr (levelV t) (levelP t) (corrDomain_level t ht0 ht1) = 0 ∧
      corr (logLevelV t) (logLevelP t)
        (corrDomain_logLevel t ht0 ht1) = 0 ∧
      corr (logP t) (logV t) (corrDomain_logP_logV t ht0 ht1) =
        m ^ 2 / (m ^ 2 + h t ^ 2) ∧
      maxDeviation t = 2 * t / (a - t) ∧
      maxDeviation t < δ := by
  obtain ⟨ht0, ht1, hdev⟩ := toleranceWitness_spec δ hδ
  refine ⟨toleranceWitness δ, ht0, ht1, ?_⟩
  exact ⟨(sum_V_P (toleranceWitness δ)).1,
    (sum_V_P (toleranceWitness δ)).2,
    (componentwise_dominance (toleranceWitness δ) ht0 ht1).1,
    (componentwise_dominance (toleranceWitness δ) ht0 ht1).2,
    corrDomain_level (toleranceWitness δ) ht0 ht1,
    corrDomain_logLevel (toleranceWitness δ) ht0 ht1,
    corrDomain_logP_logV (toleranceWitness δ) ht0 ht1,
    corr_level_eq_zero (toleranceWitness δ) ht0 ht1
      (corrDomain_level (toleranceWitness δ) ht0 ht1),
    corr_logLevel_eq_zero (toleranceWitness δ) ht0 ht1
      (corrDomain_logLevel (toleranceWitness δ) ht0 ht1),
    corr_logP_logV (toleranceWitness δ) ht0 ht1
      (corrDomain_logP_logV (toleranceWitness δ) ht0 ht1),
    max_deviation (toleranceWitness δ) ht0 ht1,
    hdev⟩

theorem V_one_hundredth :
    V (1 / 100) = ![121, 119, 1210, 1190] := by
  funext i
  fin_cases i <;> norm_num [V, C, a]

theorem P_one_hundredth :
    P (1 / 100) = ![121, 119, 1190, 1210] := by
  funext i
  fin_cases i <;> norm_num [P, C, a]

theorem levelV_one_hundredth :
    levelV (1 / 100) = ![121 / 100, 119 / 100, 121 / 100, 119 / 100] := by
  funext i
  fin_cases i <;> norm_num [levelV, V, C, a]

theorem levelP_one_hundredth :
    levelP (1 / 100) = ![121 / 100, 119 / 100, 119 / 100, 121 / 100] := by
  funext i
  fin_cases i <;> norm_num [levelP, P, C, a]

theorem sums_one_hundredth :
    (∑ i : Fin 4, V (1 / 100) i = 2640) ∧
    (∑ i : Fin 4, P (1 / 100) i = 2640) := by
  exact sum_V_P (1 / 100)

theorem dominance_one_hundredth :
    (∀ i : Fin 4, C i < V (1 / 100) i) ∧
    (∀ i : Fin 4, C i < P (1 / 100) i) := by
  exact componentwise_dominance (1 / 100) (by norm_num) (by norm_num)

theorem corrDomain_one_hundredth :
    CorrDomain (levelV (1 / 100)) (levelP (1 / 100)) ∧
    CorrDomain (logLevelV (1 / 100)) (logLevelP (1 / 100)) ∧
    CorrDomain (logP (1 / 100)) (logV (1 / 100)) := by
  exact ⟨corrDomain_level (1 / 100) (by norm_num) (by norm_num),
    corrDomain_logLevel (1 / 100) (by norm_num) (by norm_num),
    corrDomain_logP_logV (1 / 100) (by norm_num) (by norm_num)⟩

theorem corr_level_one_hundredth
    (hdom : CorrDomain (levelV (1 / 100)) (levelP (1 / 100))) :
    corr (levelV (1 / 100)) (levelP (1 / 100)) hdom = 0 := by
  exact corr_level_eq_zero (1 / 100) (by norm_num) (by norm_num) hdom

theorem corr_logLevel_one_hundredth
    (hdom : CorrDomain (logLevelV (1 / 100)) (logLevelP (1 / 100))) :
    corr (logLevelV (1 / 100)) (logLevelP (1 / 100)) hdom = 0 := by
  exact corr_logLevel_eq_zero (1 / 100) (by norm_num) (by norm_num) hdom

theorem max_deviation_one_hundredth :
    maxDeviation (1 / 100) = 2 / 119 := by
  rw [max_deviation (1 / 100) (by norm_num) (by norm_num)]
  norm_num [a]

theorem h_one_hundredth :
    h (1 / 100) = (1 / 2 : ℝ) * Real.log (121 / 119) := by
  unfold h
  have harg : (a + 1 / 100) / (a - 1 / 100) = 121 / 119 := by
    unfold a
    norm_num
  rw [harg]

theorem corr_logP_logV_one_hundredth
    (hdom : CorrDomain (logP (1 / 100)) (logV (1 / 100))) :
    corr (logP (1 / 100)) (logV (1 / 100)) hdom =
      ((1 / 2 : ℝ) * Real.log 10) ^ 2 /
        (((1 / 2 : ℝ) * Real.log 10) ^ 2 +
          ((1 / 2 : ℝ) * Real.log (121 / 119)) ^ 2) := by
  rw [corr_logP_logV (1 / 100) (by norm_num) (by norm_num) hdom, h_one_hundredth]
  unfold m
  rfl

theorem rawLogCorr_one_hundredth :
    rawLogCorr (1 / 100) =
      ((1 / 2 : ℝ) * Real.log 10) ^ 2 /
        (((1 / 2 : ℝ) * Real.log 10) ^ 2 +
          ((1 / 2 : ℝ) * Real.log (121 / 119)) ^ 2) := by
  rw [rawLogCorr_eq (1 / 100) (by norm_num) (by norm_num), h_one_hundredth]
  unfold m
  rfl
