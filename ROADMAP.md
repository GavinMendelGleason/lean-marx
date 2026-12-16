# Roadmap: observable price geometry, sparse projections and hidden intermediates

Source: `docs/production-geometry-research-handoff.md`, section 4 (work packages 3 and the
second review point). Builds on the production model in `LeanMarx/Production/Basic.lean`,
the support function in `LeanMarx/Production/Leontief.lean`, the capped cube in
`LeanMarx/Production/SharpExample.lean` and the LP driver in `experiments/sparse_demand/`.

## Decisions

- The observable object is the downward closure `K` of the admissible price set; every
  theorem states which observation model (all nonnegative demands, demands of support at
  most `k`, or demands with an endowment) it uses.
- The facet criterion is stated for a finite irredundant half-space representation of
  `K`; no general polyhedral facet theory is built.
- Eliminating intermediate goods means projecting the admissible price set onto the
  final-good coordinates.
- Positive splitting costs are studied computationally only; any pattern found is
  formalised in a later roadmap.
- Allowed axioms: `propext`, `Classical.choice`, `Quot.sound` (`AGENTS.md`).

## Interfaces

| Id | Name | Owner | Surface |
| --- | --- | --- | --- |
| OBSK | downward closure `K` and its separation characterisation | G1 | `LeanMarx/Production/Observable.lean` |
| SPARSEK | sparse-order closure `K_k` and its projection characterisation | G3A | `LeanMarx/Production/Projections.lean` |

`LeanMarx.lean` and `LeanMarxAudit.lean` are shared advisory surfaces: each Lean item adds
its import and its `#print axioms` lines; merges are textual glue.

## Items

- **G1 Observable object** — `K = {q ≥ 0 : qᵀd ≤ C(d) ∀ d ≥ 0}` by separation, for compact convex `P`; convexity cannot be dropped.
- **G2 Indistinguishable economies and bundle distances** — square vs triangle; `d_P`.
- **G3A Sparse projections** — `K_k` equals the intersection over `k`-coordinate projections, for compact convex `P` (needs G1).
- **G3B Facet criterion** — `K_k = K` iff every upper facet normal has support at most `k`, for compact full-dimensional `K` given irredundantly; compactness cannot be dropped (needs G3A).
- **G4 Hidden intermediates** — binary splitting trees project exactly to the capped cube.
- **G5 Splitting-cost experiment** — facets and minimum sufficient `k` against tree shape and cost.
- **G6 Transport spreads** — largest spread equals shortest directed distance.
- **G7 Additive-valuation error** — `0 ≤ uᵀd − C(d) ≤ ‖d‖∞ Δ` with `Δ = Σ C(eᵢ) − C(1)`;
  sharp on the capped cube; the one-valuation diagnostic is its `Δ = 0` case. Stated for
  the support function; its reading as a minimum-labour cost rests on LP duality, which is
  checked numerically, not proved.

```json
{
  "version": 2,
  "amendments": [
    {
      "revision": 2,
      "source": "#user",
      "reason": "Landed proofs showed the outcomes false without these hypotheses; Lean counterexamples P={e1,e2} (convexity) and the empty inequality family in dimension 1 (compactness) are in G1/G3A/G3B",
      "changes": [
        {
          "item": "G1",
          "field": "outcome",
          "kind": "criterion",
          "from": "For a nonempty compact price set P ⊆ ℝⁿ≥0 with support function C, the downward closure K = {q ≥ 0 : ∃ p ∈ P, q ≤ p} equals {q ≥ 0 : qᵀd ≤ C(d) for all d ≥ 0}; stated for a general compact P and instantiated for a ProductionModel whose admissible set is bounded, so a full nonnegative demand oracle determines exactly K.",
          "to": "For a nonempty compact convex price set P ⊆ ℝⁿ≥0 with support function C, the downward closure K = {q ≥ 0 : ∃ p ∈ P, q ≤ p} equals {q ≥ 0 : qᵀd ≤ C(d) for all d ≥ 0}; stated for a general compact convex P and instantiated for a ProductionModel whose admissible set is bounded, so a full nonnegative demand oracle determines exactly K. Convexity cannot be dropped: P = {e₁, e₂} with q = (½, ½) is a counterexample."
        },
        {
          "item": "G3A",
          "field": "outcome",
          "kind": "criterion",
          "from": "K_k = {q ≥ 0 : qᵀd ≤ C(d) for all d ≥ 0 with |supp d| ≤ k} equals the set of q ≥ 0 whose restriction to every k-element coordinate set lies in the projection of K onto those coordinates; K ⊆ K_k, K_k is antitone in k and K_n = K.",
          "to": "For nonempty compact convex P, K_k = {q ≥ 0 : qᵀd ≤ C(d) for all d ≥ 0 with |supp d| ≤ k} equals the set of q ≥ 0 whose restriction to every k-element coordinate set lies in the projection of K onto those coordinates; K ⊆ K_k, K_k is antitone in k and K_n = K."
        },
        {
          "item": "G3B",
          "field": "outcome",
          "kind": "criterion",
          "from": "For K = {q ≥ 0 : wᵢᵀq ≤ bᵢ, i ∈ I} given by a finite irredundant family of upper inequalities with wᵢ ≥ 0 and full-dimensional K, K_k = K if and only if every wᵢ has support of size at most k; coordinate lower bounds are treated separately.",
          "to": "For a compact, full-dimensional K = {q ≥ 0 : wᵢᵀq ≤ bᵢ, i ∈ I} given by a finite irredundant family of upper inequalities with wᵢ ≥ 0, K_k = K if and only if every wᵢ has support of size at most k; coordinate lower bounds are treated separately. Compactness cannot be dropped (the empty family in dimension 1 gives K = ℝ≥0), and the capped-cube family is irredundant for 2 ≤ c < n."
        }
      ]
    }
  ],
  "collector": "dag/observable-geometry",
  "base": "81bcc2e",
  "merge": "merge",
  "delivery": "pr",
  "ci": "advisory",
  "gate": "nix develop -c lake build && nix develop -c lake env lean LeanMarxAudit.lean && nix develop -c python experiments/sparse_demand/driver.py --check && nix develop -c python experiments/hidden_intermediates/driver.py --check",
  "interfaces": [
    {
      "id": "OBSK",
      "name": "downward closure K of the admissible prices and its separation characterisation",
      "owner": "G1",
      "surface": [
        "LeanMarx/Production/Observable.lean"
      ]
    },
    {
      "id": "SPARSEK",
      "name": "sparse-order closure K_k and its coordinate-projection characterisation",
      "owner": "G3A",
      "surface": [
        "LeanMarx/Production/Projections.lean"
      ]
    }
  ],
  "settlements": [
    {
      "interface": "OBSK",
      "commit": "da6b89bb2a5136fc42fcf5ba598675b056f8af1d",
      "reason": "G1 merged via PR #9 (requires convex P)"
    },
    {
      "interface": "SPARSEK",
      "commit": "59758df66f8e40b3a6069a785072d1e7964fa5d6",
      "reason": "G3A merged via PR #13 (requires convex P)"
    }
  ],
  "items": [
    {
      "id": "G1",
      "title": "Downward closure and its separation characterisation",
      "outcome": "For a nonempty compact convex price set P ⊆ ℝⁿ≥0 with support function C, the downward closure K = {q ≥ 0 : ∃ p ∈ P, q ≤ p} equals {q ≥ 0 : qᵀd ≤ C(d) for all d ≥ 0}; stated for a general compact convex P and instantiated for a ProductionModel whose admissible set is bounded, so a full nonnegative demand oracle determines exactly K. Convexity cannot be dropped: P = {e₁, e₂} with q = (½, ½) is a counterexample.",
      "dependsOn": [],
      "ownedPaths": [
        "LeanMarx/Production/Observable.lean",
        "LeanMarx.lean",
        "LeanMarxAudit.lean"
      ],
      "overlap": "advisory",
      "overlapNote": "LeanMarx.lean and LeanMarxAudit.lean are shared with every Lean item",
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "lake build green",
        "separation step proved with the negative components of the normal replaced by zero",
        "witness: the capped cube and [0,1]^2 instantiate every hypothesis",
        "#print axioms within the allowed set"
      ],
      "commit": "production: characterise the observable price set"
    },
    {
      "id": "G2",
      "title": "Indistinguishable economies and bundle distances",
      "outcome": "P = [0,1]^2 and P' = {0 ≤ p₁ ≤ p₂ ≤ 1} (from the zero-labour conversion of good 2 into good 1) have equal support functions on every d ≥ 0; d_P(x,y) = max_{p∈P} |pᵀ(x-y)| is a seminorm whose kernel is the orthogonal complement of span P; d_P((2,0),(0,1)) = 2 and d_P'((2,0),(0,1)) = 1, so distances between bundles separate economies that nonnegative demand costs cannot.",
      "dependsOn": [],
      "ownedPaths": [
        "LeanMarx/Production/Indistinguishable.lean",
        "LeanMarx.lean",
        "LeanMarxAudit.lean"
      ],
      "overlap": "advisory",
      "overlapNote": "LeanMarx.lean and LeanMarxAudit.lean are shared with every Lean item",
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "lake build green",
        "P' derived as the admissible set of an explicit ProductionModel with the conversion activity",
        "triangle inequality and kernel characterisation proved for general compact P",
        "#print axioms within the allowed set"
      ],
      "commit": "production: separate indistinguishable economies by bundle distance"
    },
    {
      "id": "G3A",
      "title": "Sparse-order closure via coordinate projections",
      "outcome": "For nonempty compact convex P, K_k = {q ≥ 0 : qᵀd ≤ C(d) for all d ≥ 0 with |supp d| ≤ k} equals the set of q ≥ 0 whose restriction to every k-element coordinate set lies in the projection of K onto those coordinates; K ⊆ K_k, K_k is antitone in k and K_n = K.",
      "dependsOn": [
        "G1"
      ],
      "consumes": [
        "OBSK"
      ],
      "ownedPaths": [
        "LeanMarx/Production/Projections.lean",
        "LeanMarx.lean",
        "LeanMarxAudit.lean"
      ],
      "overlap": "advisory",
      "overlapNote": "LeanMarx.lean and LeanMarxAudit.lean are shared with every Lean item",
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "lake build green",
        "witness: for the capped cube with k < n, the all-ones vector lies in K_k but not in K",
        "#print axioms within the allowed set"
      ],
      "commit": "production: characterise sparse-order closures by projections"
    },
    {
      "id": "G3B",
      "title": "Facet criterion for recovery from sparse orders",
      "outcome": "For a compact, full-dimensional K = {q ≥ 0 : wᵢᵀq ≤ bᵢ, i ∈ I} given by a finite irredundant family of upper inequalities with wᵢ ≥ 0, K_k = K if and only if every wᵢ has support of size at most k; coordinate lower bounds are treated separately. Compactness cannot be dropped (the empty family in dimension 1 gives K = ℝ≥0), and the capped-cube family is irredundant for 2 ≤ c < n.",
      "dependsOn": [
        "G3A"
      ],
      "consumes": [
        "OBSK",
        "SPARSEK"
      ],
      "ownedPaths": [
        "LeanMarx/Production/Facets.lean",
        "LeanMarx.lean",
        "LeanMarxAudit.lean"
      ],
      "overlap": "advisory",
      "overlapNote": "LeanMarx.lean and LeanMarxAudit.lean are shared with every Lean item",
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "lake build green",
        "irredundancy stated as a hypothesis with a witness that the capped cube family satisfies it",
        "corollary: the capped cube with k < n needs observation order n",
        "#print axioms within the allowed set"
      ],
      "commit": "production: prove the facet criterion for sparse recovery"
    },
    {
      "id": "G4",
      "title": "Binary splitting trees hide the capped cube",
      "outcome": "For every 1 ≤ k and every binary tree with n leaves, the economy with a root intermediate costing k labour, zero-labour splits of each intermediate into its two children, and single-good techniques of labour 1 has admissible price set whose projection onto the n final goods is exactly the capped cube {p ∈ [0,1]ⁿ : Σ pᵢ ≤ k}; every activity has at most two outputs.",
      "dependsOn": [],
      "ownedPaths": [
        "LeanMarx/Production/HiddenIntermediates.lean",
        "LeanMarx.lean",
        "LeanMarxAudit.lean"
      ],
      "overlap": "advisory",
      "overlapNote": "LeanMarx.lean and LeanMarxAudit.lean are shared with every Lean item",
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "lake build green",
        "proved for an arbitrary binary tree by induction, not for a fixed n",
        "witness: the balanced tree with n = 4, k = 2",
        "#print axioms within the allowed set"
      ],
      "commit": "production: show binary splitting hides the capped cube"
    },
    {
      "id": "G5",
      "title": "Splitting-cost experiment on projected price sets",
      "outcome": "experiments/hidden_intermediates/driver.py builds splitting-tree economies (balanced and caterpillar trees, n ≤ 8, splitting cost c ∈ {0, 1/4, 1/2, 1}, plus cyclic variants), eliminates intermediate prices, enumerates the upper facets of the projected price set with exact rational arithmetic, and reports the minimum sufficient observation order k against shape, depth and c; --check reproduces the zero-cost capped cube and exits nonzero on any failed certificate, saving the smallest failing case.",
      "dependsOn": [],
      "ownedPaths": [
        "experiments/hidden_intermediates/"
      ],
      "profile": "Standard",
      "workflow": "build-first",
      "evidence": [
        "zero-cost runs reproduce the capped cube facet list for every tree",
        "facets certified by exact primal/dual certificates, not solver status",
        "injected wrong-facet test fails --check",
        "report table of minimum sufficient k by shape, depth and c"
      ],
      "commit": "experiments: measure facets of splitting-tree economies"
    },
    {
      "id": "G6",
      "title": "Transport spreads equal shortest directed distances",
      "outcome": "On a finite strongly connected directed network with conversion costs c_ij ≥ 0, the price constraints p_j - p_i ≤ c_ij give sup{p_t - p_s} equal to the shortest directed distance from s to t, attained by the distances from s.",
      "dependsOn": [],
      "ownedPaths": [
        "LeanMarx/Production/Transport.lean",
        "LeanMarx.lean",
        "LeanMarxAudit.lean"
      ],
      "overlap": "advisory",
      "overlapNote": "LeanMarx.lean and LeanMarxAudit.lean are shared with every Lean item",
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "lake build green",
        "witness: a three-node cycle with distinct costs",
        "#print axioms within the allowed set"
      ],
      "commit": "production: equate transport spreads with shortest distances"
    },
    {
      "id": "G7",
      "title": "Error bound for the additive labour valuation",
      "outcome": "For a nonempty compact P ⊆ ℝⁿ with support function C, u = (C(e₁), …, C(eₙ)) and Δ = Σᵢ C(eᵢ) − C(1), every d ≥ 0 satisfies 0 ≤ uᵀd − C(d) ≤ ‖d‖∞ · Δ; Δ ≥ 0; the bound is attained with equality by the capped cube {p ∈ [0,1]ⁿ : Σ pᵢ ≤ k} at d = 1 for every 1 ≤ k ≤ n; and Δ = 0 gives C(d) = uᵀd for all d ≥ 0, recovering the last clause of one_valuation_diagnostic.",
      "dependsOn": [],
      "ownedPaths": [
        "LeanMarx/Production/AdditiveError.lean",
        "LeanMarx.lean",
        "LeanMarxAudit.lean"
      ],
      "overlap": "advisory",
      "overlapNote": "LeanMarx.lean and LeanMarxAudit.lean are shared with every Lean item",
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "lake build green",
        "bound proved for general compact nonempty P and arbitrary d ≥ 0, n",
        "sharpness: equality n − k proved for the capped cube at d = 1 using SharpExample",
        "zero-error corollary derived from the bound and shown to imply the one_valuation_diagnostic clause",
        "#print axioms within the allowed set"
      ],
      "commit": "production: bound the error of the additive labour valuation"
    }
  ]
}
```
