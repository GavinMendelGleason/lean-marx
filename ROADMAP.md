# Roadmap: Austria's production network under energy stress

Source: [`docs/austria-stress-experiment.md`](docs/austria-stress-experiment.md).

The pilot is reconstructed from the public sources the handoff cites, because its
bundle is not in the repository. Its published numbers are the acceptance target for
the reconstruction. The timing test, the physical inventory and the capacity
scenarios follow the handoff's sections 4–6. One Lean theorem proves the
normalized-row identity behind the cost sensitivities.

## Decisions

- **Data fetches and Python run on the developer machine.** Statistics Austria and
  Eurostat are reached directly; every extract is stored with its source URL and
  SHA-256 hash, and later runs read the stored extract, never the network.
- **Lean builds run on a remote worker**, never locally.
- **The timing-test design is frozen before the evaluation panel exists.** The
  commit that records the design precedes the first commit that contains any
  producer price observation after December 2023.
- **The decision rule is applied whatever the result.** A losing network is
  reported with its counterexamples.
- **No unit conversion from euros to tonnes.** A physical quantity without a source
  is a labelled scenario range.

## Interfaces

| Id | Name | Owner | Surface |
|---|---|---|---|
| IOTAB | domestic coefficient matrix, product codes, manufacturing crosswalk and Eurostat extract loader | A2 | `experiments/austria_stress/common/` |
| PANEL | frozen timing-test design and versioned monthly panel | A3 | `experiments/austria_stress/timing/panel/` |
| PHYS | paper and printing physical inventory with sourced values and scenario ranges | A5 | `experiments/austria_stress/physical/inventory/` |

## Items

- **A1 Normalized-row identity** (Lean) — `L(I−A) = (I−A)L = I`, `L_ee ≠ 0` ⇒ `h_j = L_ej / L_ee` solves `(I − Bᵀ)h = d`.
- **A2 Pilot reproduction** — snapshot, cost sensitivities, common-mix and one-tier diagnostics, the results and robustness tables, independent verification.
- **A3 Timing-test design and panel** (needs A2) — design frozen first, then the 2016–2025 monthly panel and coverage table.
- **A4 Supplier-identity test** (needs A3) — three nested models, locked split, scorecard, 1,000 shuffles, decision rule.
- **A5 Paper and printing inventory** — sourced quantities or scenario ranges, material balance checks.
- **A6 Capacity scenarios** (needs A5) — `max λ` fulfilment LP, cut curves, shadow prices against finite differences.

Waves: {A1, A2, A5} → {A3, A6} → {A4}.

```json
{
  "version": 2,
  "collector": "dag/austria-stress",
  "base": "origin/main",
  "merge": "merge",
  "delivery": "pr",
  "ci": "advisory",
  "gate": "lake build on the remote worker; then each experiments/austria_stress/**/tests/test_*.py via nix develop -i -k HOME -c python",
  "interfaces": [
    {
      "id": "IOTAB",
      "name": "domestic coefficient matrix, product codes, manufacturing crosswalk and Eurostat extract loader",
      "owner": "A2",
      "surface": [
        "experiments/austria_stress/common/"
      ]
    },
    {
      "id": "PANEL",
      "name": "frozen timing-test design and versioned monthly panel",
      "owner": "A3",
      "surface": [
        "experiments/austria_stress/timing/panel/"
      ]
    },
    {
      "id": "PHYS",
      "name": "paper and printing physical inventory with sourced values and scenario ranges",
      "owner": "A5",
      "surface": [
        "experiments/austria_stress/physical/inventory/"
      ]
    }
  ],
  "settlements": [
    {
      "interface": "PHYS",
      "commit": "5b912195a3f4e24e064b2d82cc45d743d09f895b",
      "reason": "inventory and monthly interface landed via #16"
    },
    {
      "interface": "IOTAB",
      "commit": "b0fa83b753d552f6c6caf480a7c6838bfeb009b2",
      "reason": "loader landed via #19"
    },
    {
      "interface": "PANEL",
      "commit": "6ce22306afd0d2cdd9c6bc022805c14abde1b718",
      "reason": "design frozen at 128dee9; panel landed via #20"
    }
  ],
  "items": [
    {
      "id": "A1",
      "title": "Normalized-row identity for the cost sensitivities",
      "outcome": "For a finite index type, a matrix A and an index e, if L(I−A) = I and (I−A)L = I and L_ee ≠ 0, then h_j = L_ej / L_ee for j ≠ e satisfies h_j = A_ej + Σ_{i≠e} A_ij h_i, i.e. (I − Bᵀ)h = d with B = A restricted to the other indices and d_j = A_ej; a concrete 3×3 instance witnesses the hypotheses.",
      "dependsOn": [],
      "ownedPaths": [
        "LeanMarx/Production/NormalizedRow.lean",
        "LeanMarx.lean",
        "LeanMarxAudit.lean"
      ],
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "remote lake build of LeanMarx.Production.NormalizedRow and the whole library",
        "#print axioms within propext, Classical.choice, Quot.sound",
        "no sorry",
        "concrete instance example"
      ],
      "commit": "production: prove the normalized-row identity for cost sensitivities"
    },
    {
      "id": "A2",
      "title": "Reproduce the Austria pilot from the cited public sources",
      "outcome": "experiments/austria_stress/pilot reproduces the handoff's sections 1–3 from stored extracts of Statistics Austria tables 32 and 34 and Eurostat sts_inppd_m and sts_inpr_m, each with URL and SHA-256: the price and volume Spearman scores for direct, common-mix, one-tier and all-tier exposure, the 21 leave-one-out differences, the annual windows table, the food and printing rows, and the table-34 discrepancy and spectral radius; verify.py recomputes h by an iterative path sum and from the official inverse independently of pilot.py. Every published number is matched to its printed precision, or the mismatch is reported with its cause.",
      "dependsOn": [],
      "ownedPaths": [
        "experiments/austria_stress/common/",
        "experiments/austria_stress/pilot/",
        "experiments/austria_stress/README.md",
        "flake.nix"
      ],
      "profile": "Standard",
      "workflow": "build-first",
      "evidence": [
        "pilot.py output table compared number by number with the handoff",
        "verify.py path-sum and table-34 checks",
        "SHA-256 manifest of every stored extract",
        "script test for the crosswalk, the twelve-month rule and the common-mix row and column sums"
      ],
      "commit": "austria: reproduce the energy-stress pilot from public sources"
    },
    {
      "id": "A3",
      "title": "Freeze the timing-test design and build the monthly panel",
      "outcome": "A design document fixing the target, the supplier terms, the three nested models, the split, the scoring, the shuffle and the decision rule of handoff section 4 is committed before any price observation after December 2023 is stored; then a versioned 2016–2025 monthly panel of the 21 divisions' domestic producer indices and the utility series is stored with fetch date, URL and SHA-256, with a coverage table of each sector's share of domestic intermediate spending represented by the panel and a check that every holdout target ends by December 2025.",
      "dependsOn": [
        "A2"
      ],
      "consumes": [
        "IOTAB"
      ],
      "ownedPaths": [
        "experiments/austria_stress/timing/panel/"
      ],
      "profile": "Standard",
      "workflow": "build-first",
      "evidence": [
        "git history: design commit precedes the first commit containing post-2023 observations",
        "coverage table",
        "script test that no predictor at origin t uses data after t and that targets end by December 2025"
      ],
      "commit": "austria: freeze the supplier-timing design and build the monthly panel"
    },
    {
      "id": "A4",
      "title": "Test whether supplier identity improves price timing",
      "outcome": "The three nested pooled models of the frozen design are fitted on targets through December 2021 and, separately, through December 2023 and scored on origins January 2024 to September 2025 without refitting; the scorecard reports MAE by the equal-division-then-origin rule, paired pooled-minus-network errors by month and sector, drop-one-sector and drop-one-quarter sensitivity, the 2022–23 episode separately, the paper term for printing and the metals term for fabricated metals, the 1,000-draw within-customer shuffle with seed 3519, and the decision rule's verdict.",
      "dependsOn": [
        "A3"
      ],
      "consumes": [
        "IOTAB",
        "PANEL"
      ],
      "ownedPaths": [
        "experiments/austria_stress/timing/scorecard/"
      ],
      "profile": "Standard",
      "workflow": "build-first",
      "evidence": [
        "scorecard regenerated from the stored panel",
        "script test that the shuffle preserves column totals and weight multisets and excludes self purchases",
        "script test that evaluation rows are identical across models",
        "decision-rule verdict with its three conditions"
      ],
      "commit": "austria: score supplier identity in the price-timing test"
    },
    {
      "id": "A5",
      "title": "Inventory physical quantities for paper and printing",
      "outcome": "A monthly-period inventory for Austrian paper and printing gives, for supply by grade, inventories, imports arriving within a month, delivery commitments, energy per tonne, capacity and substitution possibilities, either a sourced value with units and citation or an explicit scenario range labelled as such, in a machine-readable file whose material balances are checked.",
      "dependsOn": [],
      "ownedPaths": [
        "experiments/austria_stress/physical/inventory/"
      ],
      "profile": "Standard",
      "workflow": "build-first",
      "evidence": [
        "each row has a source or a scenario label",
        "script test for units and material balance",
        "no euro-to-tonne conversion"
      ],
      "commit": "austria: inventory paper and printing physical quantities"
    },
    {
      "id": "A6",
      "title": "Run the capacity scenarios",
      "outcome": "A solver for max λ subject to Mx + u ≥ λf, Rx ≤ b, x ≥ 0 reports attainable fulfilment for the A5 baseline, fulfilment under 5%, 10% and 20% cuts in usable energy and paper supply, the smallest relaxation restoring full fulfilment, inventory and import-replacement variations, and shadow prices checked against one-sided finite differences, both sides reported at a kink; a resource is called a robust choke point only if its loss reduces fulfilment across every scenario variant.",
      "dependsOn": [
        "A5"
      ],
      "consumes": [
        "PHYS"
      ],
      "ownedPaths": [
        "experiments/austria_stress/physical/capacity/"
      ],
      "profile": "Standard",
      "workflow": "build-first",
      "evidence": [
        "script test on hand-solvable LPs including a kink",
        "shadow price vs finite difference table",
        "fulfilment curves regenerated from the stored inventory"
      ],
      "commit": "austria: run paper and printing capacity scenarios"
    }
  ]
}
```
