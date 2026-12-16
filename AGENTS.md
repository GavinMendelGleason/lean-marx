# Repository agent notes

## Allowed axioms

Lean proofs in this repository may rely only on the following axioms beyond the
kernel's own primitives:

- `propext`
- `Classical.choice`
- `Quot.sound`

No other axioms are allowed, and delivered proofs must contain no `sorry` or
`admit`. Every delivered theorem must have its `#print axioms` output inspected
and contained in this set.

## Toolchain and build

- Lean toolchain: `leanprover/lean4:v4.35.0` (recorded in `lean-toolchain`).
- Mathlib is pinned in `lakefile.toml`; do not update pins as part of a theorem
  change.
- Build with `nix develop -c lake build`.
- Library modules are under `LeanMarx/`; `LeanMarx.lean` is the root import list
  and must import every library module. `autoImplicit` is disabled in
  `lakefile.toml`.

## Layout

- General input–output material lives in `LeanMarx/Basic.lean` and the existing
  `LeanMarx/Basic.lean` `ProductionTable` namespace.
- The production-geometry development lives under `LeanMarx/Production/`; the
  foundations are `LeanMarx/Production/Basic.lean` in namespace
  `LeanMarx.Production`.
- Production-geometry notation is documented in `docs/production/notation.md`.
- New production modules import `Mathlib` directly and add one import line to
  `LeanMarx.lean`.

## Proof style

- State assumptions on nonnegative demands explicitly; keep cost function
  hypotheses visible in theorem statements.
- Use finite `Finset` sums and explicit casts for integer/real arithmetic.
- Prefer Mathlib's existing lemmas and keep declarations public until their
  module is final; do not leave commented-out `sorry`.
