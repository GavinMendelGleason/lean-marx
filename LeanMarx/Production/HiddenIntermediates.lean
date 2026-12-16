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

-- T1 stub: exact statement frozen; proof opens in proof phase.
theorem BTree.counts (t : BTree) :
    1 ≤ BTree.leafCount t ∧
    BTree.leafCount t = Fintype.card (BTree.Leaf t) ∧
    BTree.internalCount t = Fintype.card (BTree.Internal t) ∧
    BTree.nodeCount t = Fintype.card (BTree.Node t) ∧
    BTree.activityCount t = Fintype.card (BTree.Activity t) := by
  sorry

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

-- T2 stub: exact statement frozen; proof opens in proof phase.
theorem treeModel_admissible_iff (t : BTree) (k : ℕ) (p : BTree.Node t → ℝ) : (fun i : Fin (BTree.nodeCount t) => p ((BTree.nodeEquiv t).symm i)) ∈ (treeModel t k).P ↔ BTree.IsTreePrice t k p := by
  sorry

-- T3 stub: exact statement frozen; proof opens in proof phase.
theorem BTree.sum_leaves_le_root (t : BTree) (p : BTree.Node t → ℝ) (hsplit : ∀ v : BTree.Internal t, p (BTree.Internal.leftChild t v) + p (BTree.Internal.rightChild t v) ≤ p (Sum.inr v)) : (∑ x : BTree.Leaf t, p (Sum.inl x)) ≤ p (BTree.rootNode t) := by
  sorry

-- T4 stub: exact statement frozen; proof opens in proof phase.
theorem BTree.subtreePrice_admissible (t : BTree) {k : ℕ} (q : BTree.Leaf t → ℝ) (hq0 : ∀ x : BTree.Leaf t, 0 ≤ q x) (hq1 : ∀ x : BTree.Leaf t, q x ≤ 1) (hqsum : (∑ x : BTree.Leaf t, q x) ≤ (k : ℝ)) : BTree.IsTreePrice t k (BTree.subtreePrice t q) := by
  sorry

-- T5 stub: exact statement frozen; proof opens in proof phase.
theorem tree_projection_eq_cappedCube (t : BTree) {k : ℕ} (hk : 1 ≤ k) : leafProjection (treeModel t k) (leafEmbed t) = cappedCube (BTree.leafCount t) k := by
  sorry

-- T6 stub: exact statement frozen; proof opens in proof phase.
theorem treeModel_atMostTwoOutputs (t : BTree) (k : ℕ) : AtMostTwoOutputs (treeModel t k) := by
  sorry

-- T7 stub: exact statement frozen; proof opens in proof phase.
theorem balanced4_projection_eq_cappedCube : leafProjection (treeModel balanced4 2) (leafEmbed balanced4) = cappedCube 4 2 := by
  sorry

-- T8 stub: exact statement frozen; proof opens in proof phase.
theorem balanced4_witness : (fun _ : Fin 4 => (1 / 2 : ℝ)) ∈ leafProjection (treeModel balanced4 2) (leafEmbed balanced4) ∧ (fun _ : Fin 4 => (1 : ℝ)) ∉ leafProjection (treeModel balanced4 2) (leafEmbed balanced4) := by
  sorry

end Production
end LeanMarx
