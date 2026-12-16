"""Offline exact-rational verifier for the four-industry productive witness.

All arithmetic uses ``fractions.Fraction``. Vectors are length-4 tuples of
``Fraction`` and matrices are 4-tuples of 4-tuples of ``Fraction``.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import sys
from typing import Iterable, Tuple

sys.dont_write_bytecode = True

W = Fraction(1, 2)
A_COEF = Fraction(6, 5)
C_BASE = (Fraction(100), Fraction(100), Fraction(1000), Fraction(1000))
TS = (Fraction(1, 100), Fraction(1, 1_000_000), Fraction(99, 1000))
ETAS = (Fraction(0), Fraction(1, 10), Fraction(1, 4))

VECTOR = Tuple[Fraction, ...]
MATRIX = Tuple[Tuple[Fraction, ...], ...]

_D = 4


@dataclass(frozen=True)
class WitnessCase:
    t: Fraction
    eta: Fraction
    C: VECTOR
    V: VECTOR
    P: VECTOR
    b: VECTOR
    d: VECTOR
    U: MATRIX
    A: MATRIX
    L: MATRIX
    G: MATRIX
    ell: VECTOR
    Ainv: MATRIX | None


def _as_fraction(x: Fraction | int) -> Fraction:
    return x if isinstance(x, Fraction) else Fraction(x)


def _as_vector(v: Iterable[Fraction | int]) -> VECTOR:
    out = tuple(_as_fraction(x) for x in v)
    if len(out) != _D:
        raise ValueError(f"expected vector of length {_D}, got {len(out)}")
    return out


def _as_matrix(M: Iterable[Iterable[Fraction | int]]) -> MATRIX:
    rows = tuple(tuple(_as_fraction(x) for x in row) for row in M)
    if len(rows) != _D or any(len(row) != _D for row in rows):
        raise ValueError(f"expected {_D}x{_D} matrix")
    return rows


def _value_totals_for(t: Fraction, C: VECTOR) -> VECTOR:
    signs = (1, -1, 1, -1)
    return tuple(C[i] * (A_COEF + signs[i] * t) for i in range(_D))


def _price_totals_for(t: Fraction, C: VECTOR) -> VECTOR:
    signs = (1, -1, -1, 1)
    return tuple(C[i] * (A_COEF + signs[i] * t) for i in range(_D))


def value_totals(t: Fraction) -> VECTOR:
    return _value_totals_for(_as_fraction(t), C_BASE)


def price_totals(t: Fraction) -> VECTOR:
    return _price_totals_for(_as_fraction(t), C_BASE)


def _b_for(t: Fraction, C: VECTOR, V: VECTOR) -> VECTOR:
    return tuple(C[i] - W * V[i] for i in range(_D))


def _d_for(t: Fraction, C: VECTOR, P: VECTOR, V: VECTOR) -> VECTOR:
    return tuple(P[i] - W * V[i] for i in range(_D))


def b_vector(t: Fraction) -> VECTOR:
    t = _as_fraction(t)
    return _b_for(t, C_BASE, _value_totals_for(t, C_BASE))


def d_vector(t: Fraction) -> VECTOR:
    t = _as_fraction(t)
    V = _value_totals_for(t, C_BASE)
    return _d_for(t, C_BASE, _price_totals_for(t, C_BASE), V)


def _U_for(eta: Fraction, b: VECTOR, d: VECTOR) -> MATRIX:
    row = tuple((b[j] - eta * d[j]) / 1320 for j in range(_D))
    return tuple(row for _ in range(_D))


def U(eta: Fraction, t: Fraction) -> MATRIX:
    eta = _as_fraction(eta)
    t = _as_fraction(t)
    V = _value_totals_for(t, C_BASE)
    P = _price_totals_for(t, C_BASE)
    b = _b_for(t, C_BASE, V)
    d = _d_for(t, C_BASE, P, V)
    return _U_for(eta, b, d)


def _A_for(eta: Fraction, Umat: MATRIX) -> MATRIX:
    I = identity()
    return tuple(
        tuple(eta * I[i][j] + Umat[i][j] for j in range(_D)) for i in range(_D)
    )


def A(eta: Fraction, t: Fraction) -> MATRIX:
    eta = _as_fraction(eta)
    t = _as_fraction(t)
    return _A_for(eta, U(eta, t))


def _ell_for(eta: Fraction, V: VECTOR, P: VECTOR, C: VECTOR) -> VECTOR:
    return tuple(
        2 * ((1 - eta) * (V[i] - C[i]) + eta * (P[i] - C[i]))
        for i in range(_D)
    )


def ell(eta: Fraction, t: Fraction) -> VECTOR:
    eta = _as_fraction(eta)
    t = _as_fraction(t)
    V = _value_totals_for(t, C_BASE)
    P = _price_totals_for(t, C_BASE)
    return _ell_for(eta, V, P, C_BASE)


def _L_for(eta: Fraction, Umat: MATRIX) -> MATRIX:
    I = identity()
    scale = Fraction(1) / (1 - eta)
    return tuple(
        tuple(scale * (I[i][j] + 3 * Umat[i][j]) for j in range(_D))
        for i in range(_D)
    )


def L(eta: Fraction, t: Fraction) -> MATRIX:
    eta = _as_fraction(eta)
    return _L_for(eta, U(eta, _as_fraction(t)))


def G(eta: Fraction, t: Fraction) -> MATRIX:
    return transpose(L(eta, t))


def _Ainv_for(eta: Fraction, Umat: MATRIX) -> MATRIX:
    if eta <= 0:
        raise ValueError("Ainv requires eta > 0")
    I = identity()
    scale = Fraction(1) / eta
    return tuple(
        tuple(
            scale * (I[i][j] - Fraction(3, 2) * Umat[i][j]) for j in range(_D)
        )
        for i in range(_D)
    )


def Ainv(eta: Fraction, t: Fraction) -> MATRIX:
    eta = _as_fraction(eta)
    return _Ainv_for(eta, U(eta, _as_fraction(t)))


def build_case(t: Fraction, eta: Fraction, C: Iterable[Fraction | int] = C_BASE) -> WitnessCase:
    t = _as_fraction(t)
    eta = _as_fraction(eta)
    Cv = _as_vector(C)
    V = _value_totals_for(t, Cv)
    P = _price_totals_for(t, Cv)
    b = _b_for(t, Cv, V)
    d = _d_for(t, Cv, P, V)
    Umat = _U_for(eta, b, d)
    Amat = _A_for(eta, Umat)
    Lmat = _L_for(eta, Umat)
    Gmat = transpose(Lmat)
    ellv = _ell_for(eta, V, P, Cv)
    Ainvmat = _Ainv_for(eta, Umat) if eta > 0 else None
    return WitnessCase(
        t=t,
        eta=eta,
        C=Cv,
        V=V,
        P=P,
        b=b,
        d=d,
        U=Umat,
        A=Amat,
        L=Lmat,
        G=Gmat,
        ell=ellv,
        Ainv=Ainvmat,
    )


def identity() -> MATRIX:
    return tuple(
        tuple(Fraction(1 if i == j else 0) for j in range(_D)) for i in range(_D)
    )


def transpose(M: Iterable[Iterable[Fraction | int]]) -> MATRIX:
    Mx = _as_matrix(M)
    return tuple(tuple(Mx[j][i] for j in range(_D)) for i in range(_D))


def mat_mul(M: Iterable[Iterable[Fraction | int]], N: Iterable[Iterable[Fraction | int]]) -> MATRIX:
    Mx = _as_matrix(M)
    Nx = _as_matrix(N)
    return tuple(
        tuple(
            sum((Mx[i][k] * Nx[k][j] for k in range(_D)), Fraction(0))
            for j in range(_D)
        )
        for i in range(_D)
    )


def mat_vec(M: Iterable[Iterable[Fraction | int]], v: Iterable[Fraction | int]) -> VECTOR:
    Mx = _as_matrix(M)
    vx = _as_vector(v)
    return tuple(
        sum((Mx[i][j] * vx[j] for j in range(_D)), Fraction(0)) for i in range(_D)
    )


def mat_add(M: Iterable[Iterable[Fraction | int]], N: Iterable[Iterable[Fraction | int]]) -> MATRIX:
    Mx = _as_matrix(M)
    Nx = _as_matrix(N)
    return tuple(
        tuple(Mx[i][j] + Nx[i][j] for j in range(_D)) for i in range(_D)
    )


def mat_sub(M: Iterable[Iterable[Fraction | int]], N: Iterable[Iterable[Fraction | int]]) -> MATRIX:
    Mx = _as_matrix(M)
    Nx = _as_matrix(N)
    return tuple(
        tuple(Mx[i][j] - Nx[i][j] for j in range(_D)) for i in range(_D)
    )


def mat_scale(M: Iterable[Iterable[Fraction | int]], c: Fraction | int) -> MATRIX:
    Mx = _as_matrix(M)
    cx = _as_fraction(c)
    return tuple(tuple(cx * Mx[i][j] for j in range(_D)) for i in range(_D))


def vec_add(u: Iterable[Fraction | int], v: Iterable[Fraction | int]) -> VECTOR:
    ux = _as_vector(u)
    vx = _as_vector(v)
    return tuple(ux[i] + vx[i] for i in range(_D))


def vec_sub(u: Iterable[Fraction | int], v: Iterable[Fraction | int]) -> VECTOR:
    ux = _as_vector(u)
    vx = _as_vector(v)
    return tuple(ux[i] - vx[i] for i in range(_D))


def vec_scale(v: Iterable[Fraction | int], c: Fraction | int) -> VECTOR:
    vx = _as_vector(v)
    cx = _as_fraction(c)
    return tuple(cx * vx[i] for i in range(_D))


def matrix_inverse(M: Iterable[Iterable[Fraction | int]]) -> MATRIX:
    Mx = _as_matrix(M)
    aug = [list(Mx[i]) + [Fraction(1 if i == j else 0) for j in range(_D)] for i in range(_D)]
    for col in range(_D):
        pivot = col
        while pivot < _D and aug[pivot][col] == 0:
            pivot += 1
        if pivot == _D:
            raise ValueError(f"matrix is singular at column {col}")
        if pivot != col:
            aug[col], aug[pivot] = aug[pivot], aug[col]
        piv = aug[col][col]
        aug[col] = [entry / piv for entry in aug[col]]
        for row in range(_D):
            if row == col:
                continue
            factor = aug[row][col]
            if factor != 0:
                aug[row] = [
                    aug[row][k] - factor * aug[col][k] for k in range(2 * _D)
                ]
    return tuple(tuple(aug[i][_D + j] for j in range(_D)) for i in range(_D))


def dot(u: Iterable[Fraction | int], v: Iterable[Fraction | int]) -> Fraction:
    ux = _as_vector(u)
    vx = _as_vector(v)
    return sum((ux[i] * vx[i] for i in range(_D)), Fraction(0))


def center(x: Iterable[Fraction | int]) -> VECTOR:
    xv = _as_vector(x)
    mean = sum(xv, Fraction(0)) / _D
    return tuple(xv[i] - mean for i in range(_D))


def S(x: Iterable[Fraction | int]) -> Fraction:
    xc = center(x)
    return sum((xc[i] * xc[i] for i in range(_D)), Fraction(0))


def B(x: Iterable[Fraction | int], y: Iterable[Fraction | int]) -> Fraction:
    xc = center(x)
    yc = center(y)
    return sum((xc[i] * yc[i] for i in range(_D)), Fraction(0))


def check_adjusted_zero(level_v: Iterable[Fraction | int], level_p: Iterable[Fraction | int]) -> None:
    lv = _as_vector(level_v)
    lp = _as_vector(level_p)
    sv = S(lv)
    sp = S(lp)
    assert sv > 0, "value-per-cost series is constant; adjusted correlation is undefined"
    assert sp > 0, "price-per-cost series is constant; adjusted correlation is undefined"
    b = B(lv, lp)
    assert b == 0, f"adjusted cross-product is nonzero: {b}"


def _assert_identity(actual: MATRIX, expected: MATRIX, message: str) -> None:
    assert actual == expected, message


def validate_case(case: WitnessCase) -> None:
    C = tuple(_as_fraction(x) for x in case.C)
    V = tuple(_as_fraction(x) for x in case.V)
    P = tuple(_as_fraction(x) for x in case.P)
    b = tuple(_as_fraction(x) for x in case.b)
    d = tuple(_as_fraction(x) for x in case.d)
    Umat = tuple(tuple(_as_fraction(x) for x in row) for row in case.U)
    Amat = tuple(tuple(_as_fraction(x) for x in row) for row in case.A)
    Lmat = tuple(tuple(_as_fraction(x) for x in row) for row in case.L)
    Gmat = tuple(tuple(_as_fraction(x) for x in row) for row in case.G)
    ellv = tuple(_as_fraction(x) for x in case.ell)
    eta = _as_fraction(case.eta)
    I = identity()
    ones = (Fraction(1), Fraction(1), Fraction(1), Fraction(1))

    # 1. Positivity of costs, values and prices.
    for i in range(_D):
        assert C[i] > 0, f"C[{i}] must be positive, got {C[i]}"
        assert V[i] > 0, f"V[{i}] must be positive, got {V[i]}"
        assert P[i] > 0, f"P[{i}] must be positive, got {P[i]}"

    # 2. Aggregate totals and componentwise dominance over cost.
    assert sum(V, Fraction(0)) == 2640, f"sum V must be 2640, got {sum(V, Fraction(0))}"
    assert sum(P, Fraction(0)) == 2640, f"sum P must be 2640, got {sum(P, Fraction(0))}"
    for i in range(_D):
        assert P[i] > C[i], f"P[{i}] must exceed C[{i}], got {P[i]} <= {C[i]}"
        assert V[i] > C[i], f"V[{i}] must exceed C[{i}], got {V[i]} <= {C[i]}"

    # 3. Sums and bounds of b and d; strict positivity of U and ell.
    assert sum(b, Fraction(0)) == 880, f"sum b must be 880, got {sum(b, Fraction(0))}"
    assert sum(d, Fraction(0)) == 1320, f"sum d must be 1320, got {sum(d, Fraction(0))}"
    for i in range(_D):
        assert b[i] > Fraction(7, 20) * C[i], f"b[{i}] must exceed (7/20) C[{i}]"
        assert d[i] > 0, f"d[{i}] must be positive, got {d[i]}"
        assert d[i] < Fraction(3, 4) * C[i], f"d[{i}] must be below (3/4) C[{i}]"
    for i in range(_D):
        for j in range(_D):
            assert Umat[i][j] > 0, f"U[{i}][{j}] must be positive, got {Umat[i][j]}"
    for i in range(_D):
        assert ellv[i] > 0, f"ell[{i}] must be positive, got {ellv[i]}"

    # 4. Row sums of A and of I - A.
    A_ones = mat_vec(Amat, ones)
    expected_row = tuple(Fraction(2, 3) for _ in range(_D))
    assert A_ones == expected_row, f"A * ones must be (2/3) ones, got {A_ones}"
    M = mat_sub(I, Amat)
    M_ones = mat_vec(M, ones)
    expected_net = tuple(Fraction(1, 3) for _ in range(_D))
    assert M_ones == expected_net, f"(I - A) * ones must be (1/3) ones, got {M_ones}"

    # 5. Rank-one square identity.
    U2 = mat_mul(Umat, Umat)
    expected_U2 = mat_scale(Umat, Fraction(2, 3) - eta)
    _assert_identity(U2, expected_U2, "U^2 must equal (2/3 - eta) U")

    # 6. Net-operator inverse, transpose relation and independent inverse checks.
    M = mat_sub(I, Amat)
    assert mat_mul(M, Lmat) == I, "(I - A) * L must equal I"
    assert mat_mul(Lmat, M) == I, "L * (I - A) must equal I"
    assert Gmat == transpose(Lmat), "G must equal transpose(L)"
    MT = transpose(M)
    assert mat_mul(MT, Gmat) == I, "(I - A)^T * G must equal I"
    assert mat_mul(Gmat, MT) == I, "G * (I - A)^T must equal I"
    assert matrix_inverse(M) == Lmat, "matrix_inverse(I - A) must equal L"
    assert matrix_inverse(MT) == Gmat, "matrix_inverse((I - A)^T) must equal G"

    # 7. Use-matrix inverse when eta > 0.
    if eta > 0:
        assert case.Ainv is not None, "Ainv must be present when eta > 0"
        Ainvmat = tuple(tuple(_as_fraction(x) for x in row) for row in case.Ainv)
        assert mat_mul(Amat, Ainvmat) == I, "A * Ainv must equal I"
        assert mat_mul(Ainvmat, Amat) == I, "Ainv * A must equal I"
        assert matrix_inverse(Amat) == Ainvmat, "matrix_inverse(A) must equal Ainv"

    # 8. Labour and cost equations.
    AT = transpose(Amat)
    UT = transpose(Umat)
    Mn = mat_sub(I, AT)
    assert mat_vec(Mn, V) == ellv, "(I - A^T) V must equal ell"
    assert mat_vec(Gmat, ellv) == V, "G ell must equal V"
    cost_lhs = vec_add(mat_vec(AT, P), vec_scale(ellv, W))
    assert cost_lhs == C, f"cost equation A^T P + W ell = C fails: {cost_lhs} != {C}"
    assert mat_vec(UT, V) == vec_scale(
        vec_sub(b, vec_scale(d, eta)), 2
    ), "U^T V must equal 2 (b - eta d)"
    assert mat_vec(AT, d) == b, "A^T d must equal b"

    # 9. Adjusted level cross-product.
    level_v = tuple(V[i] / C[i] for i in range(_D))
    level_p = tuple(P[i] / C[i] for i in range(_D))
    check_adjusted_zero(level_v, level_p)

    # 10. Parameter facts at endpoints and interior.
    if eta == 0:
        assert mat_vec(AT, P) == mat_vec(AT, V), "at eta = 0, A^T P must equal A^T V"
        assert vec_sub(V, C) == vec_scale(ellv, 1 - W), (
            "at eta = 0, V - C must equal (1 - W) ell"
        )
    else:
        diff = vec_sub(P, V)
        assert mat_vec(AT, diff) == vec_scale(diff, eta), (
            "for eta > 0, A^T (P - V) must equal eta (P - V)"
        )


def verify_all() -> int:
    count = 0
    for t in TS:
        for eta in ETAS:
            validate_case(build_case(t, eta))
            count += 1
    return count
