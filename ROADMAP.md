# Roadmap: the geometry of production — first review point

Source: `docs/production-geometry-research-handoff.md`, sections 1–3 (work packages 1, 2, 4
and the first review point). Sections 4–6 are a later roadmap built on this one.

## Decisions

- Production model and notation are fixed once, in `LeanMarx/Production/Basic.lean` and
  `docs/production/notation.md`; every later theorem cites that model.
- Cost functions are an explicit structure on demands `Fin n → ℝ` with the four assumptions
  (nonnegative, monotone, subadditive, positively homogeneous) stated on nonnegative
  demands. The sparse bound is stated as `k * C d ≤ n * D d` with explicit casts.
- No general LP duality enters the sparse-bound proof dependencies.
- The LP experiment is Python with exact rational certificates for named examples; the
  dev shell gains Python with NumPy and SciPy.
- Allowed axioms: `propext`, `Classical.choice`, `Quot.sound` (recorded in `AGENTS.md`).

## Interfaces

| Id | Name | Owner | Surface |
| --- | --- | --- | --- |
| PCOST | cost-function structure, restriction `d_S`, support | F1 | `LeanMarx/Production/Basic.lean` |

`LeanMarx.lean` (the library root import list) is shared by F1–F4 as an advisory surface:
each adds one import line and the merges are textual glue.

## Items

- **F1 Foundations** — the model, notation table, cost-function structure.
- **F2 Leontief baseline** — greatest price and the one-valuation diagnostic.
- **F3 Sparse bound** — fractional-cover lemma and `k C(d) ≤ n D(d)` (needs F1).
- **F4 Sharp example** — capped cube economies attain `n/k` for every `n, k` (needs F1).
- **F5 LP experiment** — deterministic primal/dual driver with independent certificate checks.

```json
{
  "version": 2,
  "collector": "dag/production-geometry",
  "base": "89bc06b",
  "merge": "merge",
  "delivery": "pr",
  "ci": "advisory",
  "gate": "nix develop -c lake build && nix develop -c python experiments/sparse_demand/driver.py --check",
  "interfaces": [
    {
      "id": "PCOST",
      "name": "cost-function structure, demand restriction and support",
      "owner": "F1",
      "surface": [
        "LeanMarx/Production/Basic.lean"
      ]
    }
  ],
  "settlements": [
    {
      "interface": "PCOST",
      "commit": "5318f872a99932e6cf70c5dd7058b20c6363d351",
      "reason": "F1 merged via PR #1"
    }
  ],
  "items": [
    {
      "id": "F1",
      "title": "Production model, notation and cost-function structure",
      "outcome": "LeanMarx/Production/Basic.lean defines the production model (A, B, M = B - A, labour ℓ, admissible prices P) and a CostFunction structure on demands Fin n → ℝ carrying nonnegativity, monotonicity, subadditivity and positive homogeneity on nonnegative demands, plus restriction d_S and support; docs/production/notation.md tabulates every symbol and states which model each later theorem uses; AGENTS.md records the allowed axiom set.",
      "dependsOn": [],
      "ownedPaths": [
        "LeanMarx/Production/Basic.lean",
        "docs/production/notation.md",
        "AGENTS.md",
        "LeanMarx.lean"
      ],
      "overlap": "advisory",
      "overlapNote": "LeanMarx.lean import list is shared with F2, F3, F4",
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "lake build green",
        "non-triviality witness: Economy I cost (sum of quantities) is a CostFunction",
        "#print axioms within the allowed set"
      ],
      "commit": "production: define the production model and cost functions"
    },
    {
      "id": "F2",
      "title": "Leontief greatest price and the one-valuation diagnostic",
      "outcome": "For B = I, A ≥ 0 with (I - Aᵀ) invertible and nonnegative inverse, p* = (I - Aᵀ)⁻¹ℓ is the greatest feasible price and C(d) = p*ᵀd for d ≥ 0; for a compact price set with C its support function, u ∈ P ↔ C(1) = Σ C(eᵢ) ↔ C(d) = uᵀd for all d ≥ 0, where uᵢ = C(eᵢ).",
      "dependsOn": [],
      "ownedPaths": [
        "LeanMarx/Production/Leontief.lean",
        "LeanMarx.lean"
      ],
      "overlap": "advisory",
      "overlapNote": "LeanMarx.lean import list is shared with F1, F3, F4",
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "lake build green",
        "witness: a 2-good Leontief instance satisfies every hypothesis",
        "#print axioms within the allowed set"
      ],
      "commit": "production: prove the Leontief greatest-price criterion"
    },
    {
      "id": "F3",
      "title": "Sparse-order bound via fractional covers",
      "outcome": "A fractional-cover lemma (d ≤ Σ αⱼ zⱼ with αⱼ ≥ 0 gives C d ≤ Σ αⱼ C zⱼ) and the theorem: for cost functions C, D agreeing on every nonnegative demand with support of size at most k, 1 ≤ k ≤ n, k * C d ≤ n * D d and k * D d ≤ n * C d for every nonnegative d, quantified over general C, D and d, with no LP duality in its dependencies.",
      "dependsOn": [
        "F1"
      ],
      "consumes": [
        "PCOST"
      ],
      "ownedPaths": [
        "LeanMarx/Production/SparseBound.lean",
        "LeanMarx.lean"
      ],
      "overlap": "advisory",
      "overlapNote": "LeanMarx.lean import list is shared with F1, F2, F4",
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "lake build green",
        "witness: hypotheses instantiated by the F4-style economies or Economy I with itself",
        "#print axioms within the allowed set",
        "counting identity Σ_{|S|=k} d_S = C(n-1,k-1) d proved"
      ],
      "commit": "production: bound costs from sparse orders"
    },
    {
      "id": "F4",
      "title": "Sharp capped-cube example for every n and k",
      "outcome": "For every 1 ≤ k ≤ n, Economy I (cost = sum of quantities) and Economy II (support function of the capped cube {p ∈ [0,1]ⁿ : Σ p ≤ k}) are CostFunctions that agree on every nonnegative demand of support at most k, while C_I(1) = n and C_II(1) = k, so the n/k factor is attained; the n = 3, k = 2 table values are checked.",
      "dependsOn": [
        "F1"
      ],
      "consumes": [
        "PCOST"
      ],
      "ownedPaths": [
        "LeanMarx/Production/SharpExample.lean",
        "LeanMarx.lean"
      ],
      "overlap": "advisory",
      "overlapNote": "LeanMarx.lean import list is shared with F1, F2, F3",
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "lake build green",
        "sharpness proved for arbitrary n, k without sorting",
        "#print axioms within the allowed set"
      ],
      "commit": "production: show the sparse bound is sharp"
    },
    {
      "id": "F5",
      "title": "Deterministic LP experiment with certificate checks",
      "outcome": "experiments/sparse_demand/driver.py solves primal and dual for Economy II (net matrix [I | 1], labour (1,…,1,k)) for n = 3..8, k = 1..n-1, all nonempty binary demands (3,045 pairs) plus unequal, fractional, zero, tie and k = n demands; it checks x, p ≥ 0, Mx ≥ d, Mᵀp ≤ ℓ and ℓᵀx = pᵀd independently of solver status with explicit absolute and relative tolerances, compares against min(k,|S|) and the sum of the k largest quantities, uses exact rational certificates for the named examples, records maximum violations and gaps, and writes the smallest failing case with its witnesses and solver version; --check exits nonzero on any failure.",
      "dependsOn": [],
      "ownedPaths": [
        "experiments/",
        "flake.nix",
        "flake.lock"
      ],
      "profile": "Standard",
      "workflow": "build-first",
      "evidence": [
        "driver --check exits 0 and reports 3,045 binary pairs",
        "a scenario that injects a wrong certificate makes --check exit nonzero",
        "exact rational certificates for the n = 3, k = 2 table"
      ],
      "commit": "experiments: add the sparse-demand LP certificate driver"
    }
  ]
}
```
