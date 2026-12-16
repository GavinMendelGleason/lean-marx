import Mathlib
import LeanMarx.Production.Basic
import LeanMarx.Production.SharpExample

open Matrix

namespace LeanMarx
namespace Production

inductive BTree : Type
  | leaf : BTree
  | node (l r : BTree) : BTree
  deriving DecidableEq, Repr

namespace BTree

def leafCount : BTree → ℕ
  | .leaf => 1
  | .node l r => leafCount l + leafCount r

def internalCount : BTree → ℕ
  | .leaf => 0
  | .node l r => internalCount l + internalCount r + 1

def nodeCount (t : BTree) : ℕ := leafCount t + internalCount t

def activityCount (t : BTree) : ℕ := 1 + internalCount t + leafCount t

inductive Leaf : BTree → Type
  | here : Leaf .leaf
  | left {l r : BTree} : Leaf l → Leaf (.node l r)
  | right {l r : BTree} : Leaf r → Leaf (.node l r)

inductive Internal : BTree → Type
  | root {l r : BTree} : Internal (.node l r)
  | left {l r : BTree} : Internal l → Internal (.node l r)
  | right {l r : BTree} : Internal r → Internal (.node l r)

abbrev Node (t : BTree) : Type := Leaf t ⊕ Internal t

inductive Activity (t : BTree) : Type
  | root : Activity t
  | split : Internal t → Activity t
  | technique : Leaf t → Activity t

def Leaf.leafEquiv : PUnit.{1} ≃ Leaf .leaf where
  toFun _ := .here
  invFun _ := PUnit.unit
  left_inv _ := rfl
  right_inv x := by cases x; rfl

def Leaf.nodeEquivSum {l r : BTree} : Leaf (.node l r) ≃ Leaf l ⊕ Leaf r where
  toFun
    | .left x => Sum.inl x
    | .right x => Sum.inr x
  invFun
    | Sum.inl x => .left x
    | Sum.inr x => .right x
  left_inv x := by cases x <;> rfl
  right_inv x := by rcases x with y | y <;> rfl

def Leaf.fintype : (t : BTree) → Fintype (Leaf t)
  | .leaf => Fintype.ofEquiv PUnit.{1} Leaf.leafEquiv
  | .node l r =>
      haveI := Leaf.fintype l
      haveI := Leaf.fintype r
      Fintype.ofEquiv (Leaf l ⊕ Leaf r) Leaf.nodeEquivSum.symm

def Internal.rootEquivSum {l r : BTree} :
    Internal (.node l r) ≃ PUnit.{1} ⊕ (Internal l ⊕ Internal r) where
  toFun
    | .root => Sum.inl PUnit.unit
    | .left x => Sum.inr (Sum.inl x)
    | .right x => Sum.inr (Sum.inr x)
  invFun
    | Sum.inl _ => .root
    | Sum.inr (Sum.inl x) => .left x
    | Sum.inr (Sum.inr x) => .right x
  left_inv x := by cases x <;> rfl
  right_inv x := by rcases x with u | (x | x) <;> rfl

def Internal.fintype : (t : BTree) → Fintype (Internal t)
  | .leaf => { elems := ∅, complete := fun x => by cases x }
  | .node l r =>
      haveI := Internal.fintype l
      haveI := Internal.fintype r
      Fintype.ofEquiv (PUnit.{1} ⊕ (Internal l ⊕ Internal r))
        Internal.rootEquivSum.symm

def Activity.sumEquiv (t : BTree) :
    Activity t ≃ PUnit.{1} ⊕ (Internal t ⊕ Leaf t) where
  toFun
    | .root => Sum.inl PUnit.unit
    | .split v => Sum.inr (Sum.inl v)
    | .technique x => Sum.inr (Sum.inr x)
  invFun
    | Sum.inl _ => .root
    | Sum.inr (Sum.inl v) => .split v
    | Sum.inr (Sum.inr x) => .technique x
  left_inv a := by cases a <;> rfl
  right_inv x := by rcases x with u | (v | x) <;> rfl

def Activity.fintype (t : BTree) : Fintype (Activity t) :=
  haveI := Leaf.fintype t
  haveI := Internal.fintype t
  Fintype.ofEquiv (PUnit.{1} ⊕ (Internal t ⊕ Leaf t)) (Activity.sumEquiv t).symm

instance (t : BTree) : Fintype (Leaf t) := Leaf.fintype t
instance (t : BTree) : Fintype (Internal t) := Internal.fintype t
instance (t : BTree) : Fintype (Activity t) := Activity.fintype t
instance (t : BTree) : Fintype (Node t) := by
  unfold Node
  infer_instance

end BTree

private lemma card_leaf_leaf : Fintype.card (BTree.Leaf .leaf) = 1 := by
  have h := Fintype.card_congr BTree.Leaf.leafEquiv
  rw [Fintype.card_punit] at h
  exact h.symm

private lemma card_leaf_node {l r : BTree} :
    Fintype.card (BTree.Leaf (.node l r)) =
      Fintype.card (BTree.Leaf l) + Fintype.card (BTree.Leaf r) := by
  rw [Fintype.card_congr BTree.Leaf.nodeEquivSum, Fintype.card_sum]

private lemma card_internal_leaf : Fintype.card (BTree.Internal .leaf) = 0 := by
  rw [Fintype.card_eq_zero_iff]
  exact ⟨fun v => by cases v⟩

private lemma card_internal_node {l r : BTree} :
    Fintype.card (BTree.Internal (.node l r)) =
      1 + Fintype.card (BTree.Internal l) + Fintype.card (BTree.Internal r) := by
  rw [Fintype.card_congr BTree.Internal.rootEquivSum, Fintype.card_sum, Fintype.card_sum]
  simp [Nat.add_assoc]

private lemma card_activity_tree (t : BTree) :
    Fintype.card (BTree.Activity t) =
      1 + Fintype.card (BTree.Internal t) + Fintype.card (BTree.Leaf t) := by
  rw [Fintype.card_congr (BTree.Activity.sumEquiv t), Fintype.card_sum, Fintype.card_sum]
  simp [Nat.add_assoc]

theorem BTree.counts (t : BTree) :
    1 ≤ BTree.leafCount t ∧
    BTree.leafCount t = Fintype.card (BTree.Leaf t) ∧
    BTree.internalCount t = Fintype.card (BTree.Internal t) ∧
    BTree.nodeCount t = Fintype.card (BTree.Node t) ∧
    BTree.activityCount t = Fintype.card (BTree.Activity t) := by
  induction t with
  | leaf =>
    refine ⟨?_, ?_, ?_, ?_, ?_⟩
    · simp [BTree.leafCount]
    · simp [BTree.leafCount, card_leaf_leaf]
    · simp [BTree.internalCount, card_internal_leaf]
    · rw [BTree.nodeCount, BTree.leafCount, BTree.internalCount]
      have hsum : Fintype.card (BTree.Node .leaf) =
          Fintype.card (BTree.Leaf .leaf) + Fintype.card (BTree.Internal .leaf) := by
        change Fintype.card (BTree.Leaf .leaf ⊕ BTree.Internal .leaf) = _
        rw [Fintype.card_sum]
      rw [hsum, card_leaf_leaf, card_internal_leaf]
    · rw [BTree.activityCount, card_activity_tree]
      simp [BTree.internalCount, BTree.leafCount, card_leaf_leaf, card_internal_leaf]
  | node l r ihl ihr =>
    rcases ihl with ⟨hl1, hlc, hic, hnc, hac⟩
    rcases ihr with ⟨hr1, hrc, hric, hrnc, hrac⟩
    have hL : BTree.leafCount (.node l r) = Fintype.card (BTree.Leaf (.node l r)) := by
      rw [BTree.leafCount, card_leaf_node, ← hlc, ← hrc]
    have hI : BTree.internalCount (.node l r) = Fintype.card (BTree.Internal (.node l r)) := by
      rw [BTree.internalCount, card_internal_node, ← hic, ← hric]
      omega
    refine ⟨?_, hL, hI, ?_, ?_⟩
    · simp [BTree.leafCount]
      omega
    · rw [BTree.nodeCount]
      have hsum : Fintype.card (BTree.Node (.node l r)) =
          Fintype.card (BTree.Leaf (.node l r)) +
            Fintype.card (BTree.Internal (.node l r)) := by
        change Fintype.card (BTree.Leaf (.node l r) ⊕ BTree.Internal (.node l r)) = _
        rw [Fintype.card_sum]
      rw [hsum, ← hL, ← hI]
    · rw [BTree.activityCount, card_activity_tree, ← hI, ← hL]

namespace BTree

noncomputable def leafEquiv (t : BTree) : Leaf t ≃ Fin (leafCount t) :=
  Fintype.equivFinOfCardEq (BTree.counts t).2.1.symm

noncomputable def nodeEquiv (t : BTree) : Node t ≃ Fin (nodeCount t) :=
  Fintype.equivFinOfCardEq (BTree.counts t).2.2.2.1.symm

noncomputable def activityEquiv (t : BTree) : Activity t ≃ Fin (activityCount t) :=
  Fintype.equivFinOfCardEq (BTree.counts t).2.2.2.2.symm

def rootNode : (t : BTree) → Node t
  | .leaf => Sum.inl .here
  | .node _ _ => Sum.inr .root

def Node.leftEmb {l r : BTree} : Node l → Node (.node l r)
  | Sum.inl x => Sum.inl (.left x)
  | Sum.inr x => Sum.inr (.left x)

def Node.rightEmb {l r : BTree} : Node r → Node (.node l r)
  | Sum.inl x => Sum.inl (.right x)
  | Sum.inr x => Sum.inr (.right x)

def Internal.leftChild : (t : BTree) → Internal t → Node t
  | .node l r, .root => Node.leftEmb (l := l) (r := r) (rootNode l)
  | .node l r, .left v => Node.leftEmb (l := l) (r := r) (Internal.leftChild l v)
  | .node l r, .right v => Node.rightEmb (l := l) (r := r) (Internal.leftChild r v)
  | .leaf, v => nomatch v

def Internal.rightChild : (t : BTree) → Internal t → Node t
  | .node l r, .root => Node.rightEmb (l := l) (r := r) (rootNode r)
  | .node l r, .left v => Node.leftEmb (l := l) (r := r) (Internal.rightChild l v)
  | .node l r, .right v => Node.rightEmb (l := l) (r := r) (Internal.rightChild r v)
  | .leaf, v => nomatch v

noncomputable def useEntry (t : BTree) : Activity t → Node t → ℝ
  | .root, _ => 0
  | .split v, g => by classical exact if g = Sum.inr v then 1 else 0
  | .technique _, _ => 0

noncomputable def makeEntry (t : BTree) : Activity t → Node t → ℝ
  | .root, g => by classical exact if g = rootNode t then 1 else 0
  | .split v, g => by
      classical
      exact (if g = Internal.leftChild t v then 1 else 0) +
        (if g = Internal.rightChild t v then 1 else 0)
  | .technique x, g => by classical exact if g = Sum.inl x then 1 else 0

def activityLabour (t : BTree) (k : ℕ) : Activity t → ℝ
  | .root => (k : ℝ)
  | .split _ => 0
  | .technique _ => 1

def leafPriceSum : (t : BTree) → (Leaf t → ℝ) → ℝ
  | .leaf, q => q .here
  | .node l r, q =>
      leafPriceSum l (fun x => q (.left x)) + leafPriceSum r (fun y => q (.right y))

def subtreePrice : (t : BTree) → (Leaf t → ℝ) → Node t → ℝ
  | _, q, Sum.inl x => q x
  | .leaf, _, Sum.inr v => nomatch v
  | .node l r, q, Sum.inr .root =>
      leafPriceSum l (fun x => q (.left x)) + leafPriceSum r (fun y => q (.right y))
  | .node l r, q, Sum.inr (.left v) =>
      subtreePrice l (fun x => q (.left x)) (Sum.inr v)
  | .node l r, q, Sum.inr (.right v) =>
      subtreePrice r (fun y => q (.right y)) (Sum.inr v)

def IsTreePrice (t : BTree) (k : ℕ) (p : Node t → ℝ) : Prop :=
  (∀ g : Node t, 0 ≤ p g) ∧
  p (rootNode t) ≤ (k : ℝ) ∧
  (∀ v : Internal t,
    p (Internal.leftChild t v) + p (Internal.rightChild t v) ≤ p (Sum.inr v)) ∧
  (∀ x : Leaf t, p (Sum.inl x) ≤ 1)

end BTree

noncomputable def treeModel (t : BTree) (k : ℕ) :
    ProductionModel (BTree.nodeCount t) (BTree.activityCount t) where
  A i j := BTree.useEntry t ((BTree.activityEquiv t).symm j)
    ((BTree.nodeEquiv t).symm i)
  B i j := BTree.makeEntry t ((BTree.activityEquiv t).symm j)
    ((BTree.nodeEquiv t).symm i)
  labour j := BTree.activityLabour t k ((BTree.activityEquiv t).symm j)
  nonnegA i j := by
    classical
    cases h : (BTree.activityEquiv t).symm j <;>
      simp [BTree.useEntry, h] <;> split_ifs <;> norm_num
  nonnegB i j := by
    classical
    cases h : (BTree.activityEquiv t).symm j <;>
      simp [BTree.makeEntry, h] <;> split_ifs <;> norm_num
  nonnegLabour j := by
    classical
    cases h : (BTree.activityEquiv t).symm j <;>
      simp [BTree.activityLabour, h]

noncomputable def leafEmbed (t : BTree) :
    Fin (BTree.leafCount t) → Fin (BTree.nodeCount t) :=
  fun i => BTree.nodeEquiv t (Sum.inl ((BTree.leafEquiv t).symm i))

def leafProjection {n m q : ℕ} (E : ProductionModel n m) (f : Fin q → Fin n) :
    Set (Fin q → ℝ) :=
  {p | ∃ r : Fin n → ℝ, r ∈ E.P ∧ ∀ i : Fin q, p i = r (f i)}

noncomputable def AtMostTwoOutputs {n m : ℕ} (E : ProductionModel n m) : Prop := by
  classical
  exact ∀ j : Fin m, (Finset.univ.filter (fun i : Fin n => E.B i j ≠ 0)).card ≤ 2

def balanced4 : BTree :=
  .node (.node .leaf .leaf) (.node .leaf .leaf)

end Production
end LeanMarx

namespace LeanMarx
namespace Production

private lemma sum_leaf_eq_leafPriceSum {t : BTree} (q : BTree.Leaf t → ℝ) :
    (∑ x : BTree.Leaf t, q x) = BTree.leafPriceSum t q := by
  induction t with
  | leaf =>
      have h := (Equiv.sum_comp BTree.Leaf.leafEquiv q).symm
      simpa [BTree.leafPriceSum, BTree.Leaf.leafEquiv] using h
  | node l r ihl ihr =>
      calc
        (∑ x : BTree.Leaf (.node l r), q x)
            = ∑ z : BTree.Leaf l ⊕ BTree.Leaf r,
                q (BTree.Leaf.nodeEquivSum.symm z) :=
              (Equiv.sum_comp BTree.Leaf.nodeEquivSum.symm q).symm
        _ = (∑ x : BTree.Leaf l, q (.left x)) +
              (∑ y : BTree.Leaf r, q (.right y)) := by
              rw [Fintype.sum_sum_type]
              rfl
        _ = BTree.leafPriceSum l (fun x => q (.left x)) +
              BTree.leafPriceSum r (fun y => q (.right y)) := by
              rw [ihl (fun x => q (.left x)), ihr (fun y => q (.right y))]
        _ = BTree.leafPriceSum (.node l r) q := rfl

private lemma sum_ite_mul_one {t : BTree} [DecidableEq (BTree.Node t)]
    (a : BTree.Node t) (p : BTree.Node t → ℝ) :
    (∑ g : BTree.Node t, (if g = a then (1 : ℝ) else 0) * p g) = p a := by
  classical
  have h : ∀ g : BTree.Node t,
      (if g = a then (1 : ℝ) else 0) * p g =
        (if g = a then p g else 0) := by
    intro g
    split_ifs <;> ring
  simp_rw [h]
  simp [Finset.sum_ite_eq']

private lemma treeModel_col_root (t : BTree) (p : BTree.Node t → ℝ) :
    (∑ g : BTree.Node t,
        (BTree.makeEntry t .root g - BTree.useEntry t .root g) * p g) =
      p (BTree.rootNode t) := by
  classical
  have h : ∀ g : BTree.Node t,
      (BTree.makeEntry t .root g - BTree.useEntry t .root g) * p g =
        (if g = BTree.rootNode t then (1 : ℝ) else 0) * p g := by
    intro g
    simp [BTree.makeEntry, BTree.useEntry]
  simp_rw [h]
  exact sum_ite_mul_one _ p

private lemma treeModel_col_split (t : BTree) (v : BTree.Internal t) (p : BTree.Node t → ℝ) :
    (∑ g : BTree.Node t,
        (BTree.makeEntry t (.split v) g - BTree.useEntry t (.split v) g) * p g) =
      p (BTree.Internal.leftChild t v) + p (BTree.Internal.rightChild t v) -
        p (Sum.inr v) := by
  classical
  have hsub : ∀ g : BTree.Node t,
      (BTree.makeEntry t (.split v) g - BTree.useEntry t (.split v) g) * p g =
        BTree.makeEntry t (.split v) g * p g - BTree.useEntry t (.split v) g * p g := by
    intro g
    exact sub_mul _ _ _
  have hmake : ∀ g : BTree.Node t,
      BTree.makeEntry t (.split v) g * p g =
        (if g = BTree.Internal.leftChild t v then (1 : ℝ) else 0) * p g +
        (if g = BTree.Internal.rightChild t v then (1 : ℝ) else 0) * p g := by
    intro g
    simp only [BTree.makeEntry]
    ring
  have huse : ∀ g : BTree.Node t,
      BTree.useEntry t (.split v) g * p g =
        (if g = Sum.inr v then (1 : ℝ) else 0) * p g := by
    intro g
    simp only [BTree.useEntry]
  simp_rw [hsub]
  rw [Finset.sum_sub_distrib]
  simp_rw [hmake, huse]
  rw [Finset.sum_add_distrib]
  rw [sum_ite_mul_one, sum_ite_mul_one, sum_ite_mul_one]

private lemma treeModel_col_technique (t : BTree) (x : BTree.Leaf t) (p : BTree.Node t → ℝ) :
    (∑ g : BTree.Node t,
        (BTree.makeEntry t (.technique x) g - BTree.useEntry t (.technique x) g) * p g) =
      p (Sum.inl x) := by
  classical
  have h : ∀ g : BTree.Node t,
      (BTree.makeEntry t (.technique x) g - BTree.useEntry t (.technique x) g) * p g =
        (if g = Sum.inl x then (1 : ℝ) else 0) * p g := by
    intro g
    simp [BTree.makeEntry, BTree.useEntry]
  simp_rw [h]
  exact sum_ite_mul_one _ p

private lemma treeModel_mulVec_apply (t : BTree) (k : ℕ) (p : BTree.Node t → ℝ)
    (a : BTree.Activity t) :
    ((treeModel t k).M.transpose *ᵥ
        (fun i : Fin (BTree.nodeCount t) => p ((BTree.nodeEquiv t).symm i)))
      (BTree.activityEquiv t a) =
      ∑ g : BTree.Node t,
        (BTree.makeEntry t a g - BTree.useEntry t a g) * p g := by
  classical
  have hm : ∀ i : Fin (BTree.nodeCount t),
      (treeModel t k).M i (BTree.activityEquiv t a) =
        BTree.makeEntry t a ((BTree.nodeEquiv t).symm i) -
          BTree.useEntry t a ((BTree.nodeEquiv t).symm i) := by
    intro i
    have hM : (treeModel t k).M i (BTree.activityEquiv t a) =
        (treeModel t k).B i (BTree.activityEquiv t a) -
          (treeModel t k).A i (BTree.activityEquiv t a) := by
      simp only [ProductionModel.M, Matrix.sub_apply]
    rw [hM]
    have hB : (treeModel t k).B i (BTree.activityEquiv t a) =
        BTree.makeEntry t a ((BTree.nodeEquiv t).symm i) := by
      simp only [treeModel, Equiv.symm_apply_apply]
    have hA : (treeModel t k).A i (BTree.activityEquiv t a) =
        BTree.useEntry t a ((BTree.nodeEquiv t).symm i) := by
      simp only [treeModel, Equiv.symm_apply_apply]
    rw [hB, hA]
  have hvec : ((treeModel t k).M.transpose *ᵥ
        (fun i : Fin (BTree.nodeCount t) => p ((BTree.nodeEquiv t).symm i)))
      (BTree.activityEquiv t a) =
      ∑ i : Fin (BTree.nodeCount t),
        p ((BTree.nodeEquiv t).symm i) *
          (treeModel t k).M i (BTree.activityEquiv t a) := by
    calc
      ((treeModel t k).M.transpose *ᵥ
          (fun i : Fin (BTree.nodeCount t) => p ((BTree.nodeEquiv t).symm i)))
          (BTree.activityEquiv t a)
          = ((fun i : Fin (BTree.nodeCount t) => p ((BTree.nodeEquiv t).symm i)) ᵥ*
              (treeModel t k).M) (BTree.activityEquiv t a) := by
              rw [Matrix.mulVec_transpose]
      _ = ∑ i : Fin (BTree.nodeCount t),
            p ((BTree.nodeEquiv t).symm i) *
              (treeModel t k).M i (BTree.activityEquiv t a) :=
          Matrix.vecMul_apply_eq_sum _ (treeModel t k).M (BTree.activityEquiv t a)
  rw [hvec]
  simp_rw [hm]
  have hcomm : ∀ i : Fin (BTree.nodeCount t),
      p ((BTree.nodeEquiv t).symm i) *
          (BTree.makeEntry t a ((BTree.nodeEquiv t).symm i) -
            BTree.useEntry t a ((BTree.nodeEquiv t).symm i)) =
        (BTree.makeEntry t a ((BTree.nodeEquiv t).symm i) -
            BTree.useEntry t a ((BTree.nodeEquiv t).symm i)) *
          p ((BTree.nodeEquiv t).symm i) := by
    intro i
    ring
  simp_rw [hcomm]
  rw [← Equiv.sum_comp (BTree.nodeEquiv t)
    (fun i : Fin (BTree.nodeCount t) =>
      (BTree.makeEntry t a ((BTree.nodeEquiv t).symm i) -
        BTree.useEntry t a ((BTree.nodeEquiv t).symm i)) *
      p ((BTree.nodeEquiv t).symm i))]
  simp only [Equiv.symm_apply_apply]

private lemma treeModel_labour_apply (t : BTree) (k : ℕ) (a : BTree.Activity t) :
    (treeModel t k).labour (BTree.activityEquiv t a) = BTree.activityLabour t k a := by
  simp only [treeModel, Equiv.symm_apply_apply]

theorem treeModel_admissible_iff (t : BTree) (k : ℕ) (p : BTree.Node t → ℝ) : (fun i : Fin (BTree.nodeCount t) => p ((BTree.nodeEquiv t).symm i)) ∈ (treeModel t k).P ↔ BTree.IsTreePrice t k p := by
  classical
  rw [ProductionModel.mem_P]
  constructor
  · rintro ⟨h0, hle⟩
    refine ⟨?_, ?_, ?_, ?_⟩
    · intro g
      have h := h0 (BTree.nodeEquiv t g)
      dsimp only at h
      rwa [Equiv.symm_apply_apply] at h
    · have h := hle (BTree.activityEquiv t .root)
      rw [treeModel_mulVec_apply t k p .root, treeModel_col_root] at h
      rw [treeModel_labour_apply] at h
      simpa [BTree.activityLabour] using h
    · intro v
      have h := hle (BTree.activityEquiv t (.split v))
      rw [treeModel_mulVec_apply t k p (.split v), treeModel_col_split] at h
      rw [treeModel_labour_apply] at h
      simp only [BTree.activityLabour] at h
      linarith
    · intro x
      have h := hle (BTree.activityEquiv t (.technique x))
      rw [treeModel_mulVec_apply t k p (.technique x), treeModel_col_technique] at h
      rw [treeModel_labour_apply] at h
      simpa [BTree.activityLabour] using h
  · rintro ⟨h0, hroot, hsplit, htech⟩
    refine ⟨?_, ?_⟩
    · intro i
      exact h0 ((BTree.nodeEquiv t).symm i)
    · intro j
      obtain ⟨a, rfl⟩ : ∃ a, BTree.activityEquiv t a = j :=
        ⟨(BTree.activityEquiv t).symm j, Equiv.apply_symm_apply _ _⟩
      rw [treeModel_mulVec_apply t k p a, treeModel_labour_apply]
      cases a with
      | root =>
          rw [treeModel_col_root]
          simpa [BTree.activityLabour] using hroot
      | split v =>
          rw [treeModel_col_split]
          simp only [BTree.activityLabour]
          have hv := hsplit v
          linarith
      | technique x =>
          rw [treeModel_col_technique]
          simpa [BTree.activityLabour] using htech x

theorem BTree.sum_leaves_le_root (t : BTree) (p : BTree.Node t → ℝ) (hsplit : ∀ v : BTree.Internal t, p (BTree.Internal.leftChild t v) + p (BTree.Internal.rightChild t v) ≤ p (Sum.inr v)) : (∑ x : BTree.Leaf t, p (Sum.inl x)) ≤ p (BTree.rootNode t) := by
  induction t with
  | leaf =>
      rw [sum_leaf_eq_leafPriceSum]
      simp [BTree.leafPriceSum, BTree.rootNode]
  | node l r ihl ihr =>
      let pl : BTree.Node l → ℝ := fun g => p (BTree.Node.leftEmb g)
      let pr : BTree.Node r → ℝ := fun g => p (BTree.Node.rightEmb g)
      have hsplit_l : ∀ v : BTree.Internal l,
          pl (BTree.Internal.leftChild l v) + pl (BTree.Internal.rightChild l v) ≤
            pl (Sum.inr v) := by
        intro v
        exact hsplit (BTree.Internal.left v)
      have hsplit_r : ∀ v : BTree.Internal r,
          pr (BTree.Internal.leftChild r v) + pr (BTree.Internal.rightChild r v) ≤
            pr (Sum.inr v) := by
        intro v
        exact hsplit (BTree.Internal.right v)
      have hl := ihl pl hsplit_l
      have hr := ihr pr hsplit_r
      have hsum_split :
          (∑ x : BTree.Leaf (.node l r), p (Sum.inl x)) =
            (∑ x : BTree.Leaf l, pl (Sum.inl x)) +
              (∑ y : BTree.Leaf r, pr (Sum.inl y)) := by
        calc
          (∑ x : BTree.Leaf (.node l r), p (Sum.inl x))
              = ∑ z : BTree.Leaf l ⊕ BTree.Leaf r,
                  p (Sum.inl (BTree.Leaf.nodeEquivSum.symm z)) :=
                (Equiv.sum_comp BTree.Leaf.nodeEquivSum.symm _).symm
          _ = (∑ x : BTree.Leaf l, p (Sum.inl (BTree.Leaf.left x))) +
                (∑ y : BTree.Leaf r, p (Sum.inl (BTree.Leaf.right y))) := by
                rw [Fintype.sum_sum_type]
                simp [BTree.Leaf.nodeEquivSum]
          _ = (∑ x : BTree.Leaf l, pl (Sum.inl x)) +
                (∑ y : BTree.Leaf r, pr (Sum.inl y)) := rfl
      calc
        (∑ x : BTree.Leaf (.node l r), p (Sum.inl x))
            = (∑ x : BTree.Leaf l, pl (Sum.inl x)) +
                (∑ y : BTree.Leaf r, pr (Sum.inl y)) := hsum_split
        _ ≤ pl (BTree.rootNode l) + pr (BTree.rootNode r) := add_le_add hl hr
        _ ≤ p (Sum.inr .root) := hsplit (BTree.Internal.root : BTree.Internal (.node l r))
        _ = p (BTree.rootNode (.node l r)) := rfl

private lemma subtreePrice_rootNode (t : BTree) (q : BTree.Leaf t → ℝ) :
    BTree.subtreePrice t q (BTree.rootNode t) = BTree.leafPriceSum t q := by
  cases t <;> rfl

private lemma subtreePrice_leaf (t : BTree) (q : BTree.Leaf t → ℝ) (x : BTree.Leaf t) :
    BTree.subtreePrice t q (Sum.inl x) = q x := by
  cases t <;> rfl

private lemma subtreePrice_leftEmb {l r : BTree} (q : BTree.Leaf (.node l r) → ℝ)
    (g : BTree.Node l) :
    BTree.subtreePrice (.node l r) q (BTree.Node.leftEmb g) =
      BTree.subtreePrice l (fun x => q (.left x)) g := by
  rcases g with x | v
  · simp only [BTree.Node.leftEmb, subtreePrice_leaf]
  · simp [BTree.Node.leftEmb, BTree.subtreePrice]

private lemma subtreePrice_rightEmb {l r : BTree} (q : BTree.Leaf (.node l r) → ℝ)
    (g : BTree.Node r) :
    BTree.subtreePrice (.node l r) q (BTree.Node.rightEmb g) =
      BTree.subtreePrice r (fun y => q (.right y)) g := by
  rcases g with x | v
  · simp only [BTree.Node.rightEmb, subtreePrice_leaf]
  · simp [BTree.Node.rightEmb, BTree.subtreePrice]

private lemma leafPriceSum_nonneg : (t : BTree) → (q : BTree.Leaf t → ℝ) →
    (∀ x, 0 ≤ q x) → 0 ≤ BTree.leafPriceSum t q
  | .leaf, q, hq => hq .here
  | .node l r, q, hq =>
      add_nonneg
        (leafPriceSum_nonneg l (fun x => q (.left x)) (fun x => hq (.left x)))
        (leafPriceSum_nonneg r (fun y => q (.right y)) (fun y => hq (.right y)))

private lemma subtreePrice_nonneg : (t : BTree) → (q : BTree.Leaf t → ℝ) →
    (∀ x, 0 ≤ q x) → (g : BTree.Node t) → 0 ≤ BTree.subtreePrice t q g
  | .leaf, q, hq, Sum.inl x => hq x
  | .leaf, q, hq, Sum.inr v => nomatch v
  | .node l r, q, hq, Sum.inl x => hq x
  | .node l r, q, hq, Sum.inr .root =>
      add_nonneg
        (leafPriceSum_nonneg l (fun x => q (.left x)) (fun x => hq (.left x)))
        (leafPriceSum_nonneg r (fun y => q (.right y)) (fun y => hq (.right y)))
  | .node l r, q, hq, Sum.inr (.left v) =>
      subtreePrice_nonneg l (fun x => q (.left x)) (fun x => hq (.left x)) (Sum.inr v)
  | .node l r, q, hq, Sum.inr (.right v) =>
      subtreePrice_nonneg r (fun y => q (.right y)) (fun y => hq (.right y)) (Sum.inr v)

private lemma subtreePrice_child_le : (t : BTree) → (q : BTree.Leaf t → ℝ) →
    (v : BTree.Internal t) →
    BTree.subtreePrice t q (BTree.Internal.leftChild t v) +
      BTree.subtreePrice t q (BTree.Internal.rightChild t v) ≤
    BTree.subtreePrice t q (Sum.inr v)
  | .leaf, q, v => nomatch v
  | .node l r, q, .root => by
      rw [show BTree.Internal.leftChild (.node l r) BTree.Internal.root =
            BTree.Node.leftEmb (BTree.rootNode l) from rfl,
          show BTree.Internal.rightChild (.node l r) BTree.Internal.root =
            BTree.Node.rightEmb (BTree.rootNode r) from rfl,
          subtreePrice_leftEmb q (BTree.rootNode l),
          subtreePrice_rightEmb q (BTree.rootNode r),
          subtreePrice_rootNode l (fun x => q (.left x)),
          subtreePrice_rootNode r (fun y => q (.right y))]
      exact le_rfl
  | .node l r, q, .left v => by
      rw [show BTree.Internal.leftChild (.node l r) (.left v) =
            BTree.Node.leftEmb (BTree.Internal.leftChild l v) from rfl,
          show BTree.Internal.rightChild (.node l r) (.left v) =
            BTree.Node.leftEmb (BTree.Internal.rightChild l v) from rfl,
          subtreePrice_leftEmb q (BTree.Internal.leftChild l v),
          subtreePrice_leftEmb q (BTree.Internal.rightChild l v)]
      exact subtreePrice_child_le l (fun x => q (.left x)) v
  | .node l r, q, .right v => by
      rw [show BTree.Internal.leftChild (.node l r) (.right v) =
            BTree.Node.rightEmb (BTree.Internal.leftChild r v) from rfl,
          show BTree.Internal.rightChild (.node l r) (.right v) =
            BTree.Node.rightEmb (BTree.Internal.rightChild r v) from rfl,
          subtreePrice_rightEmb q (BTree.Internal.leftChild r v),
          subtreePrice_rightEmb q (BTree.Internal.rightChild r v)]
      exact subtreePrice_child_le r (fun y => q (.right y)) v

theorem BTree.subtreePrice_admissible (t : BTree) {k : ℕ} (q : BTree.Leaf t → ℝ) (hq0 : ∀ x : BTree.Leaf t, 0 ≤ q x) (hq1 : ∀ x : BTree.Leaf t, q x ≤ 1) (hqsum : (∑ x : BTree.Leaf t, q x) ≤ (k : ℝ)) : BTree.IsTreePrice t k (BTree.subtreePrice t q) := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · intro g
    exact subtreePrice_nonneg t q hq0 g
  · rw [subtreePrice_rootNode]
    rw [← sum_leaf_eq_leafPriceSum q]
    exact hqsum
  · intro v
    exact subtreePrice_child_le t q v
  · intro x
    rw [subtreePrice_leaf]
    exact hq1 x

theorem tree_projection_eq_cappedCube (t : BTree) {k : ℕ} (hk : 1 ≤ k) : leafProjection (treeModel t k) (leafEmbed t) = cappedCube (BTree.leafCount t) k := by
  classical
  ext x
  constructor
  · rintro ⟨r, hrP, hxr⟩
    let p : BTree.Node t → ℝ := fun g => r (BTree.nodeEquiv t g)
    have hpP : (fun i : Fin (BTree.nodeCount t) => p ((BTree.nodeEquiv t).symm i)) ∈
        (treeModel t k).P := by
      have hf : (fun i : Fin (BTree.nodeCount t) => p ((BTree.nodeEquiv t).symm i)) = r := by
        funext i
        simp [p]
      rw [hf]
      exact hrP
    have hp : BTree.IsTreePrice t k p := (treeModel_admissible_iff t k p).mp hpP
    have hxi : ∀ i : Fin (BTree.leafCount t),
        x i = p (Sum.inl ((BTree.leafEquiv t).symm i)) := by
      intro i
      rw [hxr i]
      rfl
    refine ⟨?_, ?_, ?_⟩
    · intro i
      rw [hxi i]
      exact hp.1 _
    · intro i
      rw [hxi i]
      exact hp.2.2.2 _
    · have hsum_eq : (∑ i : Fin (BTree.leafCount t), x i) =
          ∑ l : BTree.Leaf t, p (Sum.inl l) := by
        simp_rw [hxi]
        rw [← Equiv.sum_comp (BTree.leafEquiv t)
          (fun i : Fin (BTree.leafCount t) =>
            p (Sum.inl ((BTree.leafEquiv t).symm i)))]
        simp only [Equiv.symm_apply_apply]
      calc
        (∑ i : Fin (BTree.leafCount t), x i)
            = ∑ l : BTree.Leaf t, p (Sum.inl l) := hsum_eq
        _ ≤ p (BTree.rootNode t) := BTree.sum_leaves_le_root t p hp.2.2.1
        _ ≤ (k : ℝ) := hp.2.1
  · rintro ⟨hx0, hx1, hxsum⟩
    let q : BTree.Leaf t → ℝ := fun l => x (BTree.leafEquiv t l)
    have hq0 : ∀ l, 0 ≤ q l := fun l => hx0 (BTree.leafEquiv t l)
    have hq1 : ∀ l, q l ≤ 1 := fun l => hx1 (BTree.leafEquiv t l)
    have hqsum : (∑ l : BTree.Leaf t, q l) ≤ (k : ℝ) := by
      have hsum_eq : (∑ l : BTree.Leaf t, q l) =
          ∑ i : Fin (BTree.leafCount t), x i := by
        simpa [q] using Equiv.sum_comp (BTree.leafEquiv t) x
      rw [hsum_eq]
      exact hxsum
    have hadm : BTree.IsTreePrice t k (BTree.subtreePrice t q) :=
      BTree.subtreePrice_admissible t q hq0 hq1 hqsum
    refine ⟨fun i : Fin (BTree.nodeCount t) =>
        BTree.subtreePrice t q ((BTree.nodeEquiv t).symm i), ?_, ?_⟩
    · exact (treeModel_admissible_iff t k (BTree.subtreePrice t q)).mpr hadm
    · intro i
      have hleaf : leafEmbed t i =
          BTree.nodeEquiv t (Sum.inl ((BTree.leafEquiv t).symm i)) := rfl
      rw [hleaf]
      dsimp only
      rw [Equiv.symm_apply_apply, subtreePrice_leaf]
      simp [q]

private lemma card_filter_le_two_of_forall_mem {α β : Type*} [Fintype α]
    (e : α ≃ β) {p : α → Prop} [DecidablePred p] (S : Finset β)
    (hS : S.card ≤ 2) (h : ∀ i, p i → e i ∈ S) :
    (Finset.univ.filter p).card ≤ 2 := by
  classical
  have hsub : Finset.univ.filter p ⊆ S.image e.symm := by
    intro i hi
    rw [Finset.mem_filter] at hi
    rw [Finset.mem_image]
    exact ⟨e i, h i hi.2, Equiv.symm_apply_apply e i⟩
  calc
    (Finset.univ.filter p).card ≤ (S.image e.symm).card := Finset.card_le_card hsub
    _ ≤ S.card := Finset.card_image_le
    _ ≤ 2 := hS

theorem treeModel_atMostTwoOutputs (t : BTree) (k : ℕ) : AtMostTwoOutputs (treeModel t k) := by
  classical
  unfold AtMostTwoOutputs
  intro j
  change (Finset.univ.filter (fun i : Fin (BTree.nodeCount t) =>
      BTree.makeEntry t ((BTree.activityEquiv t).symm j) ((BTree.nodeEquiv t).symm i) ≠ 0)).card ≤ 2
  generalize h : (BTree.activityEquiv t).symm j = a
  cases a with
  | root =>
      refine card_filter_le_two_of_forall_mem (BTree.nodeEquiv t).symm
        {BTree.rootNode t} ?_ ?_
      · simp
      · intro i hi
        rw [Finset.mem_singleton]
        by_contra hne
        exact hi (by simp [BTree.makeEntry, hne])
  | split v =>
      refine card_filter_le_two_of_forall_mem (BTree.nodeEquiv t).symm
        {BTree.Internal.leftChild t v, BTree.Internal.rightChild t v} ?_ ?_
      · calc ({BTree.Internal.leftChild t v, BTree.Internal.rightChild t v} :
              Finset (BTree.Node t)).card
            ≤ ({BTree.Internal.rightChild t v} : Finset (BTree.Node t)).card + 1 :=
              Finset.card_insert_le _ _
        _ ≤ 2 := by simp
      · intro i hi
        rw [Finset.mem_insert, Finset.mem_singleton]
        by_contra hne
        push_neg at hne
        obtain ⟨h1, h2⟩ := hne
        exact hi (by simp [BTree.makeEntry, h1, h2])
  | technique x =>
      refine card_filter_le_two_of_forall_mem (BTree.nodeEquiv t).symm
        {Sum.inl x} ?_ ?_
      · simp
      · intro i hi
        rw [Finset.mem_singleton]
        by_contra hne
        exact hi (by simp [BTree.makeEntry, hne])

theorem balanced4_projection_eq_cappedCube : leafProjection (treeModel balanced4 2) (leafEmbed balanced4) = cappedCube 4 2 := by
  have h := tree_projection_eq_cappedCube balanced4 (k := 2) (by norm_num)
  simpa [balanced4, BTree.leafCount] using h

theorem balanced4_witness : (fun _ : Fin 4 => (1 / 2 : ℝ)) ∈ leafProjection (treeModel balanced4 2) (leafEmbed balanced4) ∧ (fun _ : Fin 4 => (1 : ℝ)) ∉ leafProjection (treeModel balanced4 2) (leafEmbed balanced4) := by
  constructor
  · rw [balanced4_projection_eq_cappedCube]
    refine ⟨fun _ => by norm_num, fun _ => by norm_num, ?_⟩
    simp [Fin.sum_univ_four]
    norm_num
  · rw [balanced4_projection_eq_cappedCube]
    rintro ⟨_, _, hsum⟩
    simp [Fin.sum_univ_four] at hsum
    norm_num at hsum

end Production
end LeanMarx
