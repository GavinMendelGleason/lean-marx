"""Standalone checks for the offline exact-rational witness verifier."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import importlib.util
from pathlib import Path
import sys

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[4]
VERIFIER_PATH = ROOT / "experiments" / "kliman" / "witness" / "verifier.py"


def load_verifier_module():
    spec = importlib.util.spec_from_file_location("kliman_witness_verifier", VERIFIER_PATH)
    assert spec is not None and spec.loader is not None, (
        "could not create import spec for verifier.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def expect_assertion(fn, needle: str) -> None:
    try:
        fn()
    except AssertionError as exc:
        assert needle in str(exc), f"expected assertion containing {needle!r}, got {exc!r}"
        return
    raise AssertionError(f"expected AssertionError containing {needle!r}")


def check_nine_valid_cases(v) -> None:
    assert len(v.TS) * len(v.ETAS) == 9, "expected nine t and eta combinations"
    I = v.identity()
    ones = tuple(Fraction(1) for _ in range(4))
    for t in v.TS:
        for eta in v.ETAS:
            case = v.build_case(t, eta)
            v.validate_case(case)
            assert sum(case.V, Fraction(0)) == 2640, "sum V must be 2640"
            assert sum(case.P, Fraction(0)) == 2640, "sum P must be 2640"
            expected_rows = tuple(Fraction(2, 3) for _ in range(4))
            assert v.mat_vec(case.A, ones) == expected_rows, "A * ones must be (2/3) ones"
            M = v.mat_sub(I, case.A)
            assert v.mat_mul(M, case.L) == I, "(I - A) * L must be I"
            MT = v.transpose(M)
            assert v.mat_mul(MT, case.G) == I, "(I - A)^T * G must be I"
            for row in case.U:
                for entry in row:
                    assert entry > 0, "every U entry must be positive"
            level_v = tuple(case.V[i] / case.C[i] for i in range(4))
            level_p = tuple(case.P[i] / case.C[i] for i in range(4))
            assert v.S(level_v) > 0 and v.S(level_p) > 0, "adjusted series must vary"
            assert v.B(level_v, level_p) == 0, "adjusted cross-product must be zero"
            if eta > 0:
                assert case.Ainv is not None, "Ainv must exist when eta > 0"
                assert v.mat_mul(case.A, case.Ainv) == I, "A * Ainv must be I"
                assert v.mat_mul(case.Ainv, case.A) == I, "Ainv * A must be I"
    assert v.verify_all() == 9, "verify_all must validate nine cases"


def check_handoff_fixture(v) -> None:
    t = Fraction(1, 100)
    case0 = v.build_case(t, Fraction(0))
    row0 = tuple(1320 * case0.U[0][j] for j in range(4))
    expected_row0 = (Fraction(79, 2), Fraction(81, 2), Fraction(395), Fraction(405))
    assert row0 == expected_row0, f"1320 U row at eta=0 is {row0}"
    for i in range(4):
        assert tuple(1320 * case0.U[i][j] for j in range(4)) == expected_row0, (
            "every 1320 U row must match the handoff fixture at eta=0"
        )
    expected_ell0 = (Fraction(42), Fraction(38), Fraction(420), Fraction(380))
    assert case0.ell == expected_ell0, f"ell at eta=0 is {case0.ell}"

    caseq = v.build_case(t, Fraction(1, 4))
    rowq = tuple(1320 * caseq.U[0][j] for j in range(4))
    expected_rowq = (
        Fraction(195, 8),
        Fraction(205, 8),
        Fraction(995, 4),
        Fraction(1005, 4),
    )
    assert rowq == expected_rowq, f"1320 U row at eta=1/4 is {rowq}"
    for i in range(4):
        assert tuple(1320 * caseq.U[i][j] for j in range(4)) == expected_rowq, (
            "every 1320 U row must match the handoff fixture at eta=1/4"
        )
    expected_ellq = (Fraction(42), Fraction(38), Fraction(410), Fraction(390))
    assert caseq.ell == expected_ellq, f"ell at eta=1/4 is {caseq.ell}"


def check_constant_adjusted_rejected(v) -> None:
    constant = (Fraction(1), Fraction(1), Fraction(1), Fraction(1))
    nonconstant_a = (Fraction(1), Fraction(2), Fraction(1), Fraction(2))
    nonconstant_b = (Fraction(1), Fraction(2), Fraction(2), Fraction(1))
    expect_assertion(lambda: v.check_adjusted_zero(constant, nonconstant_b), "constant")
    expect_assertion(lambda: v.check_adjusted_zero(nonconstant_a, constant), "constant")
    assert v.S(nonconstant_a) > 0 and v.S(nonconstant_b) > 0, "nonconstant series vary"
    v.check_adjusted_zero(nonconstant_a, nonconstant_b)
    assert v.B(nonconstant_a, nonconstant_b) == 0, "nonconstant orthogonal series accepted"


def check_wrong_transpose_rejected(v) -> None:
    case = v.build_case(Fraction(1, 100), Fraction(1, 4))
    assert case.G == v.transpose(case.L), "G must equal transpose(L)"
    assert case.G != case.L, "G must differ from the untransposed L"
    mutated = replace(case, G=case.L)
    expect_assertion(lambda: v.validate_case(mutated), "transpose")


def check_changed_price_coordinate_rejected(v) -> None:
    case = v.build_case(Fraction(1, 100), Fraction(1, 4))
    P = case.P
    mutated = replace(case, P=(P[1], P[0], P[2], P[3]))
    expect_assertion(lambda: v.validate_case(mutated), "cost equation")


def check_zero_cost_rejected(v) -> None:
    case = v.build_case(Fraction(1, 100), Fraction(1, 4), C=(0, 100, 1000, 1000))
    expect_assertion(lambda: v.validate_case(case), "positive")


def main() -> int:
    v = load_verifier_module()
    assert v.W == Fraction(1, 2)
    assert v.A_COEF == Fraction(6, 5)
    assert v.C_BASE == (Fraction(100), Fraction(100), Fraction(1000), Fraction(1000))
    assert v.TS == (
        Fraction(1, 100),
        Fraction(1, 1_000_000),
        Fraction(99, 1000),
    )
    assert v.ETAS == (Fraction(0), Fraction(1, 10), Fraction(1, 4))
    check_nine_valid_cases(v)
    check_handoff_fixture(v)
    check_constant_adjusted_rejected(v)
    check_wrong_transpose_rejected(v)
    check_changed_price_coordinate_rejected(v)
    check_zero_cost_rejected(v)
    print("ok: nine cases validated, handoff fixtures exact, four failure cases rejected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
