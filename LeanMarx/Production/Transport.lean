import Mathlib

namespace LeanMarx
namespace Production

/-- A finite directed conversion network with nonnegative conversion costs. -/
structure TransportNetwork (V : Type*) where
  /-- Directed conversion edges. -/
  edge : V → V → Prop
  /-- Cost of converting one unit of `i` into one unit of `j`. -/
  cost : V → V → ℝ
  /-- Every conversion edge has nonnegative cost. -/
  cost_nonneg : ∀ {i j : V}, edge i j → 0 ≤ cost i j

universe u

/-- Directed walks in a conversion network. -/
inductive Walk {V : Type u} (E : V → V → Prop) : V → V → Type u where
  | nil (i : V) : Walk E i i
  | snoc {i j k : V} (w : Walk E i j) (h : E j k) : Walk E i k

/-- Total conversion cost of a directed walk. -/
def Walk.cost {V : Type*} {E : V → V → Prop} (c : V → V → ℝ) :
    {i j : V} → Walk E i j → ℝ
  | _, _, .nil _ => 0
  | _, _, @Walk.snoc _ _ _ j k w h => Walk.cost c w + c j k

/-- Every ordered pair of vertices is joined by a directed walk. -/
def StronglyConnected {V : Type*} (N : TransportNetwork V) : Prop :=
  ∀ i j : V, Nonempty (Walk N.edge i j)

/-- A price vector satisfies every conversion constraint `p_j - p_i ≤ c i j`. -/
def FeasiblePrice {V : Type*} (N : TransportNetwork V) (p : V → ℝ) : Prop :=
  ∀ {i j : V}, N.edge i j → p j - p i ≤ N.cost i j

/-- The set of feasible price spreads `p t - p s`. -/
def spreadSet {V : Type*} (N : TransportNetwork V) (s t : V) : Set ℝ :=
  {r | ∃ p : V → ℝ, FeasiblePrice N p ∧ r = p t - p s}

/-- The set of costs of directed walks from `s` to `t`. -/
def walkCostSet {V : Type*} (N : TransportNetwork V) (s t : V) : Set ℝ :=
  {r | ∃ w : Walk N.edge s t, r = Walk.cost N.cost w}

/-- Shortest directed distance from `s` to `t`: the infimum of walk costs. -/
noncomputable def distance {V : Type*} (N : TransportNetwork V) (s t : V) : ℝ :=
  sInf (walkCostSet N s t)

/-- The price potential given by shortest directed distances from `s`. -/
noncomputable def distanceFrom {V : Type*} (N : TransportNetwork V) (s : V) : V → ℝ :=
  fun v => distance N s v

/-- Edge costs around the directed three-cycle `0 → 1 → 2 → 0`. -/
def threeNodeCycleCost (i : Fin 3) : ℝ :=
  if i = 0 then 1 else if i = 1 then 2 else 4

/-- The directed three-node cycle `0 → 1 → 2 → 0` with distinct costs `1, 2, 4`. -/
def threeNodeCycle : TransportNetwork (Fin 3) where
  edge i j := j = i + 1
  cost i _ := threeNodeCycleCost i
  cost_nonneg := by
    intro i j _
    unfold threeNodeCycleCost
    split_ifs <;> norm_num

theorem zero_feasiblePrice {V : Type*} (N : TransportNetwork V) :
    FeasiblePrice N (0 : V → ℝ) := by
  intro i j h
  simpa using N.cost_nonneg h

theorem walkCost_nonneg {V : Type*} (N : TransportNetwork V)
    {i j : V} (w : Walk N.edge i j) :
    0 ≤ Walk.cost N.cost w := by
  induction w with
  | nil i => simp [Walk.cost]
  | snoc w h ih =>
      simp only [Walk.cost]
      exact add_nonneg ih (N.cost_nonneg h)

theorem spread_le_walkCost {V : Type*} (N : TransportNetwork V)
    {p : V → ℝ} (hp : FeasiblePrice N p) {i j : V}
    (w : Walk N.edge i j) :
    p j - p i ≤ Walk.cost N.cost w := by
  induction w with
  | nil i => simp [Walk.cost]
  | snoc w h ih =>
      have hh := hp h
      simp only [Walk.cost]
      linarith

theorem distance_le_snoc_cost {V : Type*} (N : TransportNetwork V)
    {s i j : V} (h : N.edge i j) (w : Walk N.edge s i) :
    distance N s j ≤ Walk.cost N.cost w + N.cost i j := by
  have hbdd : BddBelow (walkCostSet N s j) := by
    refine ⟨0, ?_⟩
    rintro r ⟨w', rfl⟩
    exact walkCost_nonneg N w'
  have hmem : Walk.cost N.cost w + N.cost i j ∈ walkCostSet N s j :=
    ⟨Walk.snoc w h, rfl⟩
  unfold distance
  exact csInf_le hbdd hmem

theorem distance_edge_le {V : Type*} (N : TransportNetwork V)
    (hconn : StronglyConnected N) {s i j : V} (h : N.edge i j) :
    distance N s j ≤ distance N s i + N.cost i j := by
  have hbdd : BddBelow (walkCostSet N s j) := by
    refine ⟨0, ?_⟩
    rintro r ⟨w', rfl⟩
    exact walkCost_nonneg N w'
  have hle : ∀ a ∈ walkCostSet N s i, distance N s j - N.cost i j ≤ a := by
    rintro a ⟨w, rfl⟩
    have hmem : Walk.cost N.cost w + N.cost i j ∈ walkCostSet N s j :=
      ⟨Walk.snoc w h, rfl⟩
    have h1 : distance N s j ≤ Walk.cost N.cost w + N.cost i j := by
      unfold distance
      exact csInf_le hbdd hmem
    linarith
  have hne : (walkCostSet N s i).Nonempty := by
    rcases hconn s i with ⟨w⟩
    exact ⟨Walk.cost N.cost w, w, rfl⟩
  have h2 : distance N s j - N.cost i j ≤ distance N s i := by
    unfold distance
    exact le_csInf hne hle
  linarith

theorem distance_self {V : Type*} (N : TransportNetwork V) (s : V) :
    distance N s s = 0 := by
  have hbdd : BddBelow (walkCostSet N s s) := by
    refine ⟨0, ?_⟩
    rintro r ⟨w, rfl⟩
    exact walkCost_nonneg N w
  have hmem : (0 : ℝ) ∈ walkCostSet N s s := ⟨Walk.nil s, rfl⟩
  have hne : (walkCostSet N s s).Nonempty := ⟨0, hmem⟩
  unfold distance
  apply le_antisymm
  · exact csInf_le hbdd hmem
  · exact le_csInf hne (by
      rintro r ⟨w, rfl⟩
      exact walkCost_nonneg N w)

theorem spread_le_distance {V : Type*} (N : TransportNetwork V)
    (hconn : StronglyConnected N) {s t : V} {p : V → ℝ}
    (hp : FeasiblePrice N p) :
    p t - p s ≤ distance N s t := by
  rcases hconn s t with ⟨w0⟩
  have hne : (walkCostSet N s t).Nonempty := ⟨Walk.cost N.cost w0, w0, rfl⟩
  unfold distance
  exact le_csInf hne (by
    rintro r ⟨w, rfl⟩
    exact spread_le_walkCost N hp w)

theorem distanceFrom_feasible {V : Type*} (N : TransportNetwork V)
    (hconn : StronglyConnected N) (s : V) :
    FeasiblePrice N (distanceFrom N s) := by
  intro i j h
  have hd := distance_edge_le N hconn (s := s) h
  unfold distanceFrom
  linarith

theorem distanceFrom_spread {V : Type*} (N : TransportNetwork V) (s t : V) :
    distanceFrom N s t - distanceFrom N s s = distance N s t := by
  unfold distanceFrom
  rw [distance_self N s]
  ring

theorem transport_spread_eq_distance
    {V : Type*} [Fintype V] (N : TransportNetwork V)
    (hconn : StronglyConnected N) (s t : V) :
    sSup (spreadSet N s t) = distance N s t ∧
    FeasiblePrice N (distanceFrom N s) ∧
    distanceFrom N s t - distanceFrom N s s = distance N s t := by
  have hne : (spreadSet N s t).Nonempty := by
    refine ⟨0, ?_⟩
    refine ⟨0, zero_feasiblePrice N, ?_⟩
    simp
  have hbdd : BddAbove (spreadSet N s t) := by
    refine ⟨distance N s t, ?_⟩
    rintro r ⟨p, hp, rfl⟩
    exact spread_le_distance N hconn hp
  have hle : sSup (spreadSet N s t) ≤ distance N s t :=
    csSup_le hne (by
      rintro r ⟨p, hp, rfl⟩
      exact spread_le_distance N hconn hp)
  have hmem : distance N s t ∈ spreadSet N s t := by
    refine ⟨distanceFrom N s, distanceFrom_feasible N hconn s, ?_⟩
    exact (distanceFrom_spread N s t).symm
  have hge : distance N s t ≤ sSup (spreadSet N s t) :=
    le_csSup hbdd hmem
  exact ⟨le_antisymm hle hge, distanceFrom_feasible N hconn s, distanceFrom_spread N s t⟩

theorem threeNodeCycle_witness :
    StronglyConnected threeNodeCycle ∧
    threeNodeCycle.cost 0 1 = 1 ∧
    threeNodeCycle.cost 1 2 = 2 ∧
    threeNodeCycle.cost 2 0 = 4 ∧
    IsGreatest (spreadSet threeNodeCycle 0 2) 3 ∧
    distance threeNodeCycle 0 2 = 3 := by
  have h10 : (1 : Fin 3) ≠ 0 := by decide
  have h20 : (2 : Fin 3) ≠ 0 := by decide
  have h21 : (2 : Fin 3) ≠ 1 := by decide
  have hc01 : threeNodeCycle.cost 0 1 = 1 := by
    have h : threeNodeCycle.cost 0 1 =
        (if (0 : Fin 3) = 0 then (1 : ℝ) else
          if (0 : Fin 3) = 1 then 2 else 4) := rfl
    rw [h]
    exact if_pos rfl
  have hc12 : threeNodeCycle.cost 1 2 = 2 := by
    have h : threeNodeCycle.cost 1 2 =
        (if (1 : Fin 3) = 0 then (1 : ℝ) else
          if (1 : Fin 3) = 1 then 2 else 4) := rfl
    rw [h, if_neg h10]
    exact if_pos rfl
  have hc20 : threeNodeCycle.cost 2 0 = 4 := by
    have h : threeNodeCycle.cost 2 0 =
        (if (2 : Fin 3) = 0 then (1 : ℝ) else
          if (2 : Fin 3) = 1 then 2 else 4) := rfl
    rw [h, if_neg h20]
    exact if_neg h21
  let p : Fin 3 → ℝ := fun i => if i = 0 then 0 else if i = 1 then 1 else 3
  have hp0 : p 0 = 0 := by
    have h : p 0 = (if (0 : Fin 3) = 0 then (0 : ℝ) else
        if (0 : Fin 3) = 1 then 1 else 3) := rfl
    rw [h]
    exact if_pos rfl
  have hp1 : p 1 = 1 := by
    have h : p 1 = (if (1 : Fin 3) = 0 then (0 : ℝ) else
        if (1 : Fin 3) = 1 then 1 else 3) := rfl
    rw [h, if_neg h10]
    exact if_pos rfl
  have hp2 : p 2 = 3 := by
    have h : p 2 = (if (2 : Fin 3) = 0 then (0 : ℝ) else
        if (2 : Fin 3) = 1 then 1 else 3) := rfl
    rw [h, if_neg h20]
    exact if_neg h21
  have hp_spread : p 2 - p 0 = 3 := by
    rw [hp2, hp0]
    norm_num
  have hp : FeasiblePrice threeNodeCycle p := by
    intro i j hij
    have hij' : j = i + 1 := hij
    fin_cases i
    · have h : (0 : Fin 3) + 1 = 1 := by decide
      rw [h] at hij'
      subst j
      rw [hp1, hp0, hc01]
      norm_num
    · have h : (1 : Fin 3) + 1 = 2 := by decide
      rw [h] at hij'
      subst j
      rw [hp2, hp1, hc12]
      norm_num
    · have h : (2 : Fin 3) + 1 = 0 := by decide
      rw [h] at hij'
      subst j
      rw [hp0, hp2, hc20]
      norm_num
  have e01 : threeNodeCycle.edge 0 1 := by
    show (1 : Fin 3) = (0 : Fin 3) + 1
    decide
  have e12 : threeNodeCycle.edge 1 2 := by
    show (2 : Fin 3) = (1 : Fin 3) + 1
    decide
  have e20 : threeNodeCycle.edge 2 0 := by
    show (0 : Fin 3) = (2 : Fin 3) + 1
    decide
  let w01 : Walk threeNodeCycle.edge 0 1 := Walk.snoc (Walk.nil 0) e01
  let w12 : Walk threeNodeCycle.edge 1 2 := Walk.snoc (Walk.nil 1) e12
  let w20 : Walk threeNodeCycle.edge 2 0 := Walk.snoc (Walk.nil 2) e20
  let w02 : Walk threeNodeCycle.edge 0 2 := Walk.snoc w01 e12
  let w10 : Walk threeNodeCycle.edge 1 0 := Walk.snoc w12 e20
  let w21 : Walk threeNodeCycle.edge 2 1 := Walk.snoc w20 e01
  have hconn : StronglyConnected threeNodeCycle := by
    intro i j
    fin_cases i
    all_goals fin_cases j
    all_goals
      first
      | exact ⟨w01⟩
      | exact ⟨w02⟩
      | exact ⟨w10⟩
      | exact ⟨w12⟩
      | exact ⟨w20⟩
      | exact ⟨w21⟩
      | exact ⟨Walk.nil _⟩
  have hcost02 : Walk.cost threeNodeCycle.cost w02 = 3 := by
    have hnil : Walk.cost threeNodeCycle.cost (Walk.nil 0) = 0 := rfl
    have h1 : Walk.cost threeNodeCycle.cost w01 =
        Walk.cost threeNodeCycle.cost (Walk.nil 0) + threeNodeCycle.cost 0 1 := rfl
    have h1' : Walk.cost threeNodeCycle.cost w01 = 1 := by
      rw [h1, hnil, hc01]
      norm_num
    have h2 : Walk.cost threeNodeCycle.cost w02 =
        Walk.cost threeNodeCycle.cost w01 + threeNodeCycle.cost 1 2 := rfl
    rw [h2, h1', hc12]
    norm_num
  have h3mem : (3 : ℝ) ∈ spreadSet threeNodeCycle 0 2 := by
    refine ⟨p, hp, ?_⟩
    exact hp_spread.symm
  have h3max : ∀ r ∈ spreadSet threeNodeCycle 0 2, r ≤ 3 := by
    rintro r ⟨q, hq, rfl⟩
    have h := spread_le_walkCost threeNodeCycle hq w02
    rwa [hcost02] at h
  have hgreat : IsGreatest (spreadSet threeNodeCycle 0 2) 3 :=
    ⟨h3mem, h3max⟩
  have hdist : distance threeNodeCycle 0 2 = 3 := by
    have hbdd : BddBelow (walkCostSet threeNodeCycle 0 2) := by
      refine ⟨0, ?_⟩
      rintro r ⟨w, rfl⟩
      exact walkCost_nonneg threeNodeCycle w
    have hne : (walkCostSet threeNodeCycle 0 2).Nonempty :=
      ⟨Walk.cost threeNodeCycle.cost w02, w02, rfl⟩
    have hmem : Walk.cost threeNodeCycle.cost w02 ∈ walkCostSet threeNodeCycle 0 2 :=
      ⟨w02, rfl⟩
    unfold distance
    apply le_antisymm
    · calc sInf (walkCostSet threeNodeCycle 0 2)
          ≤ Walk.cost threeNodeCycle.cost w02 := csInf_le hbdd hmem
        _ = 3 := hcost02
    · refine le_csInf hne ?_
      rintro r ⟨w, rfl⟩
      have hw := spread_le_walkCost threeNodeCycle hp w
      rwa [hp_spread] at hw
  exact ⟨hconn, hc01, hc12, hc20, hgreat, hdist⟩

end Production
end LeanMarx
