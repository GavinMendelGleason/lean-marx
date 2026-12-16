# Roadmap: Kliman's objection to price–labour correlations

Source: [`docs/lean-marx-kliman-handoff.md`](docs/lean-marx-kliman-handoff.md).

Lean modules K0–K6 under `LeanMarx/Production/Kliman/`, registered in the root
import list and audit by K7, and an Austrian diagnostic E1–E23 under
`experiments/kliman/`.

## Decisions

- **Lean builds run on a remote worker**, never locally. Items K0–K6 build their own
  module and audit it with a module-local command; only K7 edits `LeanMarx.lean` and
  `LeanMarxAudit.lean`, so no two items write the same file.
- **Python and data fetches run on the developer machine.** Extracts are stored with
  URL and SHA-256; later runs read stored extracts only.
- **The diagnostic design is committed before any score is computed.**
- **Adverse results are reported.** No cost proxy is chosen to minimise correlation.
- **Tests are standalone `test_*.py` scripts**, as elsewhere in `experiments/`, rather
  than the handoff's `unittest discover` form.

## Items

- **K0 Finite-sample moments**
- **K1 Common scale creates correlation** (needs K0)
- **K2 Cost-deflated stability bound** (needs K0)
- **K3 Four-industry family** (needs K0)
- **K4 Productive full-rank witness** (needs K3)
- **K5 Resource mixing contraction**
- **K6 Permutation expectation** (needs K0)
- **K7 Register the Kliman modules in the root imports and audit** (needs K0, K1, K2, K3, K4, K5, K6)
- **E1 Freeze the Austrian diagnostic design and extracts**
- **E23 Run the Austrian diagnostic with both controls** (needs E1)

Waves: {K0, K5, E1} → {K1, K2, K3, K6, E23} → {K4} → {K7}.

```json
{
  "version": 2,
  "collector": "dag/kliman",
  "base": "origin/main",
  "merge": "merge",
  "delivery": "pr",
  "ci": "advisory",
  "gate": "lake build on the remote worker and lake env lean LeanMarxAudit.lean there; then each experiments/kliman/**/tests/test_*.py and experiments/austria_stress/**/tests/test_*.py via nix develop -i -k HOME -c python, and experiments/kliman/driver.py --check",
  "interfaces": [
    {
      "id": "MOMENTS",
      "name": "centred sums, cross-products and correlation domain",
      "owner": "K0",
      "surface": [
        "LeanMarx/Production/Kliman/Moments.lean"
      ]
    },
    {
      "id": "FOUR",
      "name": "four-industry observations C, V, P and their lemmas",
      "owner": "K3",
      "surface": [
        "LeanMarx/Production/Kliman/FourIndustries.lean"
      ]
    },
    {
      "id": "IOTAB",
      "name": "Austrian input-output loader (already on main)",
      "owner": "K0",
      "surface": [
        "experiments/austria_stress/common/"
      ]
    },
    {
      "id": "KDATA",
      "name": "frozen design and parsed 2019 tables 27/29/32/34",
      "owner": "E1",
      "surface": [
        "experiments/kliman/DESIGN.md",
        "experiments/kliman/data/"
      ]
    }
  ],
  "settlements": [
    {
      "interface": "IOTAB",
      "commit": "99d32f228edce4c404ff9fe35c845d23c7fc5e41",
      "reason": "landed on main via #22; consumed read-only"
    },
    {
      "interface": "KDATA",
      "commit": "f9aede477fe8b3eebe77f9bfa3d833119a882633",
      "reason": "design frozen at 1ca6a5d; extracts landed via #23"
    },
    {
      "interface": "MOMENTS",
      "commit": "7d54f8ce2795180a4b93c9de4cd116211a9a23a8",
      "reason": "moments landed via #25"
    },
    {
      "interface": "FOUR",
      "commit": "36c089ab2920ec709b0c7faa0fa4e030e980ae7c",
      "reason": "four-industry family landed via #26"
    }
  ],
  "items": [
    {
      "id": "K0",
      "title": "Finite-sample moments",
      "outcome": "Over a finite nonempty index type: centring z° = z − z̄·1, S(z) = Σ(z°)², B(x,y) = Σ x°y°, bilinearity and symmetry of B, S(z) = B(z,z), S of a constant is zero, invariance of B and S under adding constants, and a correlation defined only on the domain S(x)S(y) > 0 (no total-division zero for constant data), with lemmas used downstream.",
      "dependsOn": [],
      "ownedPaths": [
        "LeanMarx/Production/Kliman/Moments.lean"
      ],
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "remote lake build of the module on the worker",
        "#print axioms of every delivered theorem within propext, Classical.choice, Quot.sound (module-local audit command, not the root audit file)",
        "no sorry or admit",
        "constant-series lemma showing correlation is not defined there"
      ],
      "commit": "kliman: finite-sample centred moments and correlation domain"
    },
    {
      "id": "K1",
      "title": "Common scale creates correlation",
      "outcome": "Handoff K1: for Q,X,Y on a finite product sample space (or under explicit moment factorisation hypotheses) Cov(QX,QY) = Var(Q)E[X]E[Y]; the coefficient-of-variation form ρ = a/√((a+b+ab)(a+c+ac)) ≤ 1/√((1+b)(1+c)) where both normalised variances are positive; vanishing for constant Q; and the additive identity Cov(P,V) = Var(C)+Cov(C,s)+Cov(C,π)+Cov(π,s) for P = C+π, V = C+s.",
      "dependsOn": [
        "K0"
      ],
      "consumes": [
        "MOMENTS"
      ],
      "ownedPaths": [
        "LeanMarx/Production/Kliman/CommonScale.lean"
      ],
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "remote lake build of the module on the worker",
        "#print axioms of every delivered theorem within propext, Classical.choice, Quot.sound (module-local audit command, not the root audit file)",
        "no sorry or admit",
        "example a=1, b=c=1/100 evaluated to 1/1.02"
      ],
      "commit": "kliman: common-scale covariance theorem and additive identity"
    },
    {
      "id": "K2",
      "title": "Cost-deflated stability bound",
      "outcome": "Handoff K2: with y = x + e, deflator invariance of e under multiplying P and V by a common positive vector; the identities 2B(x,y) = S(x)+S(y)−S(e) and B(x,y)² − S(y)(S(x)−S(e)) = (S(y)−B(x,y))²; when S(e) < S(x): S(y) > 0 and ρ(x,y) ≥ √(1 − S(e)/S(x)) > 0; equality iff B(y,e) = 0; sharpness for every 0 < t < 1 by an explicit witness in dimension ≥ 3; and exactly zero correlation with both series varying forces S(e) = S(x)+S(y).",
      "dependsOn": [
        "K0"
      ],
      "consumes": [
        "MOMENTS"
      ],
      "ownedPaths": [
        "LeanMarx/Production/Kliman/Stability.lean"
      ],
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "remote lake build of the module on the worker",
        "#print axioms of every delivered theorem within propext, Classical.choice, Quot.sound (module-local audit command, not the root audit file)",
        "no sorry or admit",
        "sharpness witness theorem quantified over every t in (0,1)"
      ],
      "commit": "kliman: cost-deflated correlation bound and sharpness"
    },
    {
      "id": "K3",
      "title": "Four-industry family",
      "outcome": "Handoff K3: for a = 6/5 and 0 < t < 1/10 with C = (100,100,1000,1000), V and P as defined, Σ P = Σ V = 2640, P > C and V > C componentwise, adjusted correlation exactly zero in levels and in logs (both series nonconstant), max |P_i/V_i − 1| = 2t/(a−t), a public theorem that for every δ > 0 some t gives all of these with deviation < δ, and the raw log correlation equals m²/(m²+h²) with limit 1 as t ↓ 0; the t = 1/100 table as a concrete instance.",
      "dependsOn": [
        "K0"
      ],
      "consumes": [
        "MOMENTS"
      ],
      "ownedPaths": [
        "LeanMarx/Production/Kliman/FourIndustries.lean"
      ],
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "remote lake build of the module on the worker",
        "#print axioms of every delivered theorem within propext, Classical.choice, Quot.sound (module-local audit command, not the root audit file)",
        "no sorry or admit",
        "public theorem quantified over every positive tolerance δ"
      ],
      "commit": "kliman: four-industry zero-correlation family"
    },
    {
      "id": "K4",
      "title": "Productive full-rank witness",
      "outcome": "Handoff K4 on K3's observations for 0 ≤ η ≤ 1/4, w = 1/2: steps 1–5 (positivity of U and ℓ, A1 = (2/3)1, U² = (2/3−η)U, L = (I+3U)/(1−η) supplied to LeanMarx.Leontief.IsNonnegativeInverse for the transposed net operator, A⁻¹ = (I − 3/2 U)/η for η > 0, (I−Aᵀ)V = ℓ, Gℓ = V, AᵀP + wℓ = C, P−C > 0, V−C > 0, the η = 0 and η > 0 input-valuation facts); one public theorem: for every δ > 0 there is a fully connected productive economy with invertible A, equal aggregates, positive profits, deviation < δ and zero cost-adjusted correlation; and the boundary theorem AᵀP = AᵀV with A invertible implies P = V. Plus an offline exact-rational Python verifier over t ∈ {1/100, 1/10⁶, 99/1000} × η ∈ {0, 1/10, 1/4} with the failure cases of handoff section 6.",
      "dependsOn": [
        "K3"
      ],
      "consumes": [
        "MOMENTS",
        "FOUR"
      ],
      "ownedPaths": [
        "LeanMarx/Production/Kliman/ProductiveWitness.lean",
        "experiments/kliman/witness/"
      ],
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "remote lake build of the module on the worker",
        "#print axioms of every delivered theorem within propext, Classical.choice, Quot.sound (module-local audit command, not the root audit file)",
        "no sorry or admit",
        "Python verifier and its standalone tests pass offline via nix develop -i -k HOME -c python",
        "η = 1/4 used for the existential witness if simpler"
      ],
      "commit": "kliman: productive full-rank witness and rational verifier"
    },
    {
      "id": "K5",
      "title": "Resource mixing contraction",
      "outcome": "Handoff K5: for G ≥ 0 with no zero rows and b, c > 0, the row weights W sum to one and (Gb)/(Gc) = W r; the finite Dobrushin bound osc(Gb/Gc) ≤ τ(W)·osc(b/c); sharpness when τ > 0; the log corollary H(Gb,Gc) ≤ log(1 + τ(W)(exp H(b,c) − 1)); test instances: identity, identical rows, disjoint rows, and the K4 family (stated against K4's matrix once FOUR and K4 exist is not required — use a self-contained rank-one-plus-diagonal instance).",
      "dependsOn": [],
      "ownedPaths": [
        "LeanMarx/Production/Kliman/ResourceMixing.lean"
      ],
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "remote lake build of the module on the worker",
        "#print axioms of every delivered theorem within propext, Classical.choice, Quot.sound (module-local audit command, not the root audit file)",
        "no sorry or admit",
        "sharpness witness"
      ],
      "commit": "kliman: Dobrushin contraction for resource ratios"
    },
    {
      "id": "K6",
      "title": "Permutation expectation",
      "outcome": "Handoff E2's exact check: averaging over all permutations σ of a finite sample, E_σ D(P,V*)² = Var(x)+Var(y) (population variance) and E_σ D² − D(P,V)² = 2Cov(x,y); hence when both variances are positive, lower squared log dispersion and higher adjusted correlation rank permutations identically; an exhaustive 24-permutation check on four labelled observations.",
      "dependsOn": [
        "K0"
      ],
      "consumes": [
        "MOMENTS"
      ],
      "ownedPaths": [
        "LeanMarx/Production/Kliman/Permutation.lean"
      ],
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "remote lake build of the module on the worker",
        "#print axioms of every delivered theorem within propext, Classical.choice, Quot.sound (module-local audit command, not the root audit file)",
        "no sorry or admit",
        "4-observation exhaustive instance"
      ],
      "commit": "kliman: permutation expectation and score equivalence"
    },
    {
      "id": "K7",
      "title": "Register the Kliman modules in the root imports and audit",
      "outcome": "LeanMarx.lean imports every LeanMarx/Production/Kliman module and LeanMarxAudit.lean prints axioms for every delivered public theorem; the whole library builds remotely and every audit line reports only the allowed axioms; docs/production/notation.md and README.md list the modules.",
      "dependsOn": [
        "K0",
        "K1",
        "K2",
        "K3",
        "K4",
        "K5",
        "K6"
      ],
      "ownedPaths": [
        "LeanMarx.lean",
        "LeanMarxAudit.lean",
        "docs/production/notation.md",
        "README.md"
      ],
      "profile": "Standard",
      "workflow": "lean-proof",
      "evidence": [
        "remote whole-library lake build",
        "remote lake env lean LeanMarxAudit.lean with every new line inspected"
      ],
      "commit": "kliman: register the modules and their axiom audit"
    },
    {
      "id": "E1",
      "title": "Freeze the Austrian diagnostic design and extracts",
      "outcome": "experiments/kliman/DESIGN.md fixes handoff E1–E3 (sample of 21 scored products plus the predeclared all-eligible panel, cost proxy and its two recomputations, α convention, stratum assignments by quartile of domestic intermediate input share with CPA tie-break, controls A and B, seeds 3519/3520, 9,999 draws, statistics and the 5% trigger) and is committed before any score is computed; Statistics Austria 2019 tables 27, 29, 32 and 34 are stored with URL and SHA-256 (archive hash checked against cdcd9469…), parsed by trimmed CPA string with all 74 codes verified, the table-34 inverse error reported (target < 1e-7), and the hours/money thousands scaling and every nonpositive or unavailable denominator recorded.",
      "dependsOn": [],
      "consumes": [
        "IOTAB"
      ],
      "ownedPaths": [
        "experiments/kliman/DESIGN.md",
        "experiments/kliman/data/"
      ],
      "profile": "Standard",
      "workflow": "build-first",
      "evidence": [
        "git history: DESIGN.md commit precedes any scoring code or result",
        "stored extracts match manifest hashes",
        "standalone test of the 74-code match and inverse error"
      ],
      "commit": "kliman: freeze the Austrian diagnostic design and source extracts"
    },
    {
      "id": "E23",
      "title": "Run the Austrian diagnostic with both controls",
      "outcome": "experiments/kliman/driver.py computes, for each sample and cost convention, the handoff E2 statistics and regressions, control A (9,999 permutations, PCG64 seed 3519) and control B (stratified primary plus unrestricted 74-way, seed 3520) including the G = I and G = I + Aᵀ diagnostics, τ(W), least-overlapping rows and overlap distribution, p-values, median gaps, quantiles and leave-one-output-out sensitivity; writes a machine-readable scorecard and report; --check regenerates offline in a temporary directory and fails on any discrepancy; tests check the K2 bound and K6 permutation identity arithmetically and the reported interpretation row per the handoff's table, adverse results included.",
      "dependsOn": [
        "E1"
      ],
      "consumes": [
        "IOTAB",
        "KDATA"
      ],
      "ownedPaths": [
        "experiments/kliman/driver.py",
        "experiments/kliman/tests/",
        "experiments/kliman/results/",
        "experiments/kliman/README.md"
      ],
      "profile": "Standard",
      "workflow": "build-first",
      "evidence": [
        "driver.py --check passes",
        "standalone tests pass",
        "draw indices or their hash stored"
      ],
      "commit": "kliman: score the Austrian diagnostic under both controls"
    }
  ]
}
```
