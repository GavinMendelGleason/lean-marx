#!/usr/bin/env python3
"""common_mix_matrix preserves unweighted margins and rejects invalid inputs."""

import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiments.austria_stress.common import load_product_table
from experiments.austria_stress.pilot.pilot import common_mix_matrix

TABLE32_PATH = (
    REPO_ROOT
    / "experiments"
    / "austria_stress"
    / "pilot"
    / "extracts"
    / "statistik_austria"
    / "E_tab32.xlsx"
)


def check_mix_properties(B, label, rtol, atol, total_tolerance):
    matrix = np.asarray(B, dtype=np.float64)
    r = matrix.sum(axis=1)
    s = matrix.sum(axis=0)
    total = float(matrix.sum())
    q = r / total
    assert total > 0.0, f"{label}: test input total is not positive"

    Bprime = common_mix_matrix(matrix)
    assert isinstance(Bprime, np.ndarray), f"{label}: result is not an ndarray"
    assert Bprime.shape == matrix.shape, (
        f"{label}: expected shape {matrix.shape}, got {Bprime.shape}"
    )
    assert Bprime.dtype == np.float64, (
        f"{label}: expected dtype float64, got {Bprime.dtype}"
    )
    assert np.all(np.isfinite(Bprime)), f"{label}: result contains non-finite entries"
    assert np.all(Bprime >= 0.0), f"{label}: result contains negative entries"

    assert np.allclose(Bprime.sum(axis=1), r, rtol=rtol, atol=atol), (
        f"{label}: unweighted row sums not preserved: "
        f"{Bprime.sum(axis=1)} vs {r}"
    )
    assert np.allclose(Bprime.sum(axis=0), s, rtol=rtol, atol=atol), (
        f"{label}: unweighted column sums not preserved: "
        f"{Bprime.sum(axis=0)} vs {s}"
    )
    assert abs(float(Bprime.sum()) - total) <= total_tolerance * max(
        1.0, abs(total)
    ), f"{label}: total not preserved: {Bprime.sum()} vs {total}"

    assert np.allclose(Bprime, np.outer(q, s), rtol=rtol, atol=atol), (
        f"{label}: result does not equal outer(q, s) of the input margins"
    )

    normalized_s = s / s.sum()
    for i in range(matrix.shape[0]):
        if q[i] > 0.0:
            row_sum = float(Bprime[i].sum())
            assert row_sum > 0.0, f"{label}: positive row {i} has zero output sum"
            assert np.allclose(
                Bprime[i] / row_sum, normalized_s, rtol=rtol, atol=atol
            ), f"{label}: row {i} proportions differ from column totals"
            assert np.allclose(
                Bprime[i] / q[i], s, rtol=rtol, atol=atol
            ), f"{label}: row {i} is not proportional to row totals"
        else:
            assert np.allclose(Bprime[i], 0.0, rtol=rtol, atol=atol)

    for j in range(matrix.shape[1]):
        if s[j] == 0.0:
            assert np.allclose(Bprime[:, j], 0.0, rtol=rtol, atol=atol), (
                f"{label}: zero column total {j} has nonzero output"
            )
            continue
        assert np.allclose(
            Bprime[:, j] / s[j], q, rtol=rtol, atol=atol
        ), f"{label}: column {j} is not proportional to row totals"

    for j in range(matrix.shape[1]):
        if s[j] == 0.0:
            continue
        for l in range(matrix.shape[1]):
            if l == j or s[l] == 0.0:
                continue
            positive_rows = q > 0.0
            assert np.any(positive_rows), f"{label}: no positive rows"
            expected_ratio = s[j] / s[l]
            ratios = Bprime[positive_rows, j] / Bprime[positive_rows, l]
            assert np.allclose(
                ratios,
                np.full(ratios.shape, expected_ratio),
                rtol=rtol,
                atol=atol,
            ), (
                f"{label}: column ratio for columns {j},{l} differs from "
                f"s[{j}]/s[{l}]"
            )


def check_synthetic_matrices():
    matrices = (
        np.array(
            [
                [2.0, 0.0, 1.5, 3.0, 0.5],
                [1.0, 2.5, 0.0, 1.0, 4.0],
                [0.25, 1.25, 2.0, 0.0, 1.5],
                [3.0, 0.5, 1.0, 2.5, 0.25],
            ],
            dtype=np.float64,
        ),
        np.array(
            [
                [1.0, 2.0, 0.0, 4.5],
                [0.5, 0.0, 1.0, 1.0],
                [2.0, 1.5, 4.5, 0.0],
            ],
            dtype=np.float64,
        ),
    )
    for index, matrix in enumerate(matrices):
        assert np.all(matrix >= 0.0)
        assert np.any(matrix > 0.0)
        assert float(matrix.sum()) > 0.0
        check_mix_properties(
            matrix,
            f"synthetic matrix {index}",
            rtol=1e-12,
            atol=1e-12,
            total_tolerance=1e-12,
        )


def check_stored_table32():
    table = load_product_table(TABLE32_PATH)
    utility_index = table.product_codes.index("35")
    assert utility_index == 28, (
        f"product 35 index: expected 28, got {utility_index}"
    )
    remaining = tuple(
        index
        for index in range(len(table.product_codes))
        if index != utility_index
    )
    coefficients = np.asarray(table.coefficients, dtype=np.float64)
    B = coefficients[np.ix_(remaining, remaining)]
    assert B.shape == (73, 73), f"stored table 32 B shape: got {B.shape}"
    check_mix_properties(
        B,
        "stored table 32 B",
        rtol=1e-11,
        atol=1e-12,
        total_tolerance=1e-10,
    )


def expect_value_error(value, label, shape_text=None):
    try:
        common_mix_matrix(value)
    except ValueError as error:
        message = str(error)
        assert isinstance(message, str) and message.strip() != "", (
            f"{label}: ValueError message is empty"
        )
        if shape_text is not None:
            assert shape_text in message, (
                f"{label}: expected shape text {shape_text!r} in message, "
                f"got {message!r}"
            )
    else:
        raise AssertionError(f"{label}: expected ValueError, got no exception")


def check_input_validation():
    expect_value_error(
        np.array([1.0, 2.0, 3.0]), "1-D array", shape_text="(3,)"
    )
    expect_value_error(
        np.zeros((2, 0)), "2-D array with zero columns", shape_text="(2, 0)"
    )
    expect_value_error(
        np.zeros((0, 2)), "2-D array with zero rows", shape_text="(0, 2)"
    )
    expect_value_error(
        np.zeros((2, 2, 2)), "3-D array", shape_text="(2, 2, 2)"
    )
    expect_value_error(
        np.array([[1.0, np.nan], [2.0, 0.0]]), "nan matrix"
    )
    expect_value_error(
        np.array([[1.0, np.inf], [2.0, 0.0]]), "inf matrix"
    )
    expect_value_error(np.zeros((3, 3)), "all-zero 2-D matrix")


def main():
    check_synthetic_matrices()
    check_stored_table32()
    check_input_validation()
    print(
        "ok: common_mix_matrix preserves margins on synthetic and stored table 32 "
        "matrices and rejects invalid inputs"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
