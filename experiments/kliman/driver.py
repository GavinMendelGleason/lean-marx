"""Offline deterministic driver for the Austrian diagnostic under both controls.

The driver reads only the stored extracts through ``experiments/kliman/data/tables.py``
and the stored ``validation_report.json``. It computes the E2 statistics and
regressions, control A permutations, control B permutations and network
diagnostics, leave-one-output-out sensitivity, interpretation rows and the 5%
trigger, writes ``results/scorecard.json`` and ``results/report.md``, and checks
byte-identical regeneration with ``--check``.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import hashlib
import json
import math
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import openpyxl
import scipy

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
DATA_DIR = HERE / "data"

if str(DATA_DIR) not in sys.path:
    sys.path.insert(0, str(DATA_DIR))

import tables as kl_tables  # noqa: E402

DRAW_COUNT = 9999
SEED_A = 3519
SEED_B = 3520
GENERATOR_NAME = "PCG64"
COST_CONVENTIONS = ("C0", "C_tax", "C_imp")
SAMPLE_NAMES = ("primary_21", "all_eligible_74")
DRAW_FAMILIES = ("within_stratum_primary", "unrestricted_74")
MATRIX_NAMES = ("G", "I", "I_plus_A_T")
MATRIX_LABELS = {
    "G": "G = L^T",
    "I": "I",
    "I_plus_A_T": "I + A^T",
}
M_RAW_THRESHOLD = 0.5
SIGNIFICANCE_LEVEL = 0.05
CLOSE_FRACTION_THRESHOLD = 0.5
TOLERANCE_FACTOR = 1e-12
NEAR_DEGENERATE_SERIES_FACTOR = 1e-20
NEAR_DEGENERATE_CORRELATION_FACTOR = 1e-40

INTERPRETATION_ROWS = (
    (
        "R1",
        "Raw correlation survives A while the adjusted pairing is ordinary",
        "Size and the observed distribution of margins can reproduce the headline result.",
    ),
    (
        "R2",
        "Labour is ordinary under B and many draws become close after propagation",
        "The network is a plausible contributor to low dispersion. Quantify the extent.",
    ),
    (
        "R3",
        "Labour is unusual under B but ordinary under A",
        "Its network position is informative even though matching cost-adjusted margins adds little.",
    ),
    (
        "R4",
        "Labour is unusual under both",
        "Replicate with physical quantities, imported inputs and independent resource alternatives before inferring special status.",
    ),
    (
        "R5",
        "Conclusions switch with cost convention or one omitted product",
        "Report the conditioning variable or influential sector and limit the claim.",
    ),
)

ASSUMPTIONS = [
    "Supplier order is the 74-product table order in tables.codes; scored-sample order is the subsequence of tables.codes matching each sample; all vector and matrix positions use these frozen orders.",
    "Strata are the frozen validation-report strata assignments by supplier index.",
    "Quantities use tables.load_tables() verbatim: P = P_euros, h = h_hours, ell = h/P, A, G = L^T, v = G ell, H = P * v; alpha = sum(P over primary_21) / sum(H over primary_21) is computed once and frozen for both panels; V = alpha * H on all 74 products; C is C0, C_tax or C_imp.",
    "E2 log quantities: x = log(V/C), y = log(P/C), e = log(P/V) = y - x on scored products; z^0 = z - mean(z); S(z) = sum z_i^0^2; B(a,b) = sum a_i^0 b_i^0; sd(z) = sqrt(S(z)/n) with population denominator n; rho(a,b) = B(a,b)/sqrt(S(a)S(b)) only when S(a)S(b) > 0.",
    "Adjusted log correlation is rho(x,y) = corr(log(V/C), log(P/C)); adjusted level correlation is rho(P/C, V/C); raw level correlation is rho(P,V); raw log correlation is rho(log P, log V).",
    "D = sd(e), D^2 = S(e)/n, and max relative deviation is max_i |P_i/V_i - 1| requiring positive V.",
    "A series z is constant when max(z) - min(z) == 0.0 in float64; a varying series is numerically near-degenerate when S(z) <= 1e-20 * max(1.0, sum z_i^2); a correlation is near-degenerate if either operand series is so flagged or S(a)S(b) <= 1e-40 * max(1.0, (sum a_i^2)(sum b_i^2)).",
    "Equality and identity comparisons use abs(lhs-rhs) <= 1e-12 * max(1.0, abs(lhs), abs(rhs)); raw float values and residuals are stored alongside comparisons.",
    "The main regression is OLS of log P on an intercept, log V and log C; the separate adjusted-margin regression is OLS of log(P/C) on an intercept and log(V/C); rank is checked by SVD with tolerance max(shape) * eps * sigma_max and any collinearity is named from the null space.",
    "Control A holds P and C fixed, permutes x = log(V/C) across scored positions, forms V* = C * exp(x_sigma), and recomputes the published E2 correlation and dispersion list for every draw; OLS regressions are reported only in the E2 panel.",
    "Control A draws are 9,999 permutations from NumPy Generator(PCG64(3519)) in sample order primary_21 then all_eligible_74, rng.permutation(n) per draw in draw order; the same per-sample draw array is used for all three cost conventions.",
    "Control A permutation identity: var_x = S(x)/n, var_y = S(y)/n, cov_xy = B(x,y)/n; theoretical E_sigma[D(P,V*)^2] = var_x + var_y and E_sigma[D(P,V*)^2] - D^2 = 2*cov_xy; one lower-tail D test p = (1 + #{D* <= D_obs})/10000 is stored and adjusted correlation is not double-counted.",
    "Control B draws use NumPy Generator(PCG64(3520)); within-stratum primary draws are generated first (9,999 draws, ascending stratum 1..4, ascending supplier index within stratum, rng.permutation(group_size) per group), then unrestricted 74-way draws (rng.permutation(74)); the same draw arrays are used for G, I and I + A^T.",
    "Control B holds G and P fixed, permutes ell = h/P across the 74 supplier positions (b[i] = ell[sigma[i]]), propagates full 74x74 M in {G, I, I + A^T} with scoring rows restricted and all supplier columns retained, and reports D_b = sd(log(M b)), direct dispersion sd(log b) over all 74 suppliers, H(Mb,M1) with c = 1 on scored rows, and dispersion changes relative to I.",
    "Network overlap uses W_ij = M_ij/(M1)_i with c = 1; overlap(i,k) = sum_j min(W_ij,W_kj) over all 74 supplier columns; tau(W) = 1 - min overlap; the least-overlapping pair uses the smallest (i,k) supplier indices as deterministic tie-break; distributions are reported for all 74 rows, primary_21 rows and all_eligible_74 rows.",
    "Every D null summary uses p = (1 + #{D* <= D_obs})/10000, median gap median(D* - D_obs), and linear 2.5/50/97.5 quantiles; p-values are stored only for smaller-is-closer D, not for H, direct dispersion or dispersion changes.",
    "If a null draw has an undefined primary score the run stops with a diagnostic; draws are never dropped or substituted.",
    "Leave-one-output-out keeps A, G, L, ell, v, H, V, alpha, all 74 supplier positions, strata and draw sequences intact; only the scoring set drops one product. Control A reduced draws delete the omitted target position from the ascending remaining-position list and delete the omitted value from the draw's value list, pair in order and rerank values to 0..n-2; control B reuses the frozen 74-supplier draw arrays and full 74x74 M and only restricts scoring rows.",
    "Predeclared raw-survives-A reading: for each raw correlation, null_substantial = null median >= 0.5; observed_within_null_bulk = observed lies inclusively within the control A null 2.5th-97.5th percentile interval; survives = both; raw_survives_A requires both raw level and raw log survival.",
    "Predeclared many-draws-close reading: under within_stratum_primary, primary_21 and G, close_fraction = #{D* <= D_obs}/9999 and many_draws_close = close_fraction >= 0.5; propagation_reduction_fraction = #{D_G* < sd(log b)}/9999 with sd(log b) over all 74 suppliers; diffs sd(log b)-D_G* and D_I*-D_G* are reported with median and 2.5/50/97.5 quantiles.",
    "Predeclared 5% trigger: p_B <= 0.05 under control B primary within-stratum G on primary_21 and the same direction D_obs < median(unrestricted D*) against the unrestricted 74-way median; it is a project decision, not a causal mechanism.",
]

LIMITS = [
    "This is an Austrian diagnostic, not a replication of Kliman's US definitions, data period, exclusions or specifications.",
    "Percentile ranks and permutation p-values are conditional diagnostics unless exchangeability is defended.",
    "The 5% trigger is a predeclared project decision and does not establish a causal mechanism.",
    "H and V are gross embodied-hour quantities that count intermediate activity repeatedly and are not national income estimates.",
    "Foreign labour and the history of fixed capital are missing from the accounting boundary; no independent physical unit prices are predicted.",
    "The cost proxy and simultaneous domestic Leontief measure are design choices fixed before scores; the two cost recomputations are reported alongside the primary proxy.",
    "Supply-chain position, imports and labour intensity can remain confounded within strata even after stratifying by domestic intermediate input share.",
    "The level and log adjusted error quantities are never mixed; dividing by costs and partialling out log costs by regression are distinct operations.",
]

UNRESOLVED_ISSUES = [
    "Exchangeability of the within-stratum and unrestricted permutations is not assumed or defended; percentile ranks remain conditional diagnostics.",
    "Energy and freight real alternatives are not included because no independent physical measures mapped to the same products and period are stored.",
    "Imports and foreign labour remain outside the direct resource accounting boundary; missing fixed-capital history is not reconstructed.",
    "Leave-one-output-out results are descriptive sensitivity checks and do not re-fit alpha or upstream quantities.",
]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_draw_bytes(array: np.ndarray) -> bytes:
    arr = np.ascontiguousarray(array, dtype="<i8")
    return arr.tobytes(order="C")


def _draw_metadata(array: np.ndarray, label: str) -> dict[str, Any]:
    if array.dtype != np.int64:
        raise TypeError(f"draw array {label} must have dtype int64")
    if array.ndim != 2:
        raise ValueError(f"draw array {label} must be two-dimensional")
    return {
        "label": label,
        "shape": [int(array.shape[0]), int(array.shape[1])],
        "dtype": "int64",
        "endianness": "little",
        "order": "C",
        "serialization": "little-endian C-order int64 tobytes()",
        "sha256": _sha256_bytes(_canonical_draw_bytes(array)),
        "draw_count": int(array.shape[0]),
    }


def _canonical_float_bytes(values: np.ndarray) -> bytes:
    arr = np.asarray(values, dtype=float)
    if arr.ndim != 1:
        raise ValueError("digest array must be one-dimensional")
    if not np.all(np.isfinite(arr)):
        raise ValueError("digest array contains non-finite values")
    return np.ascontiguousarray(arr, dtype="<f8").tobytes(order="C")


def _float_array_digest(values: np.ndarray) -> dict[str, Any]:
    arr = np.asarray(values, dtype=float)
    if arr.ndim != 1:
        raise ValueError("digest array must be one-dimensional")
    if not np.all(np.isfinite(arr)):
        raise ValueError("digest array contains non-finite values")
    return {
        "shape": [int(arr.size)],
        "dtype": "float64",
        "endianness": "little",
        "order": "C",
        "serialization": "little-endian C-order float64 tobytes()",
        "sha256": _sha256_bytes(_canonical_float_bytes(arr)),
    }


def _jsonable(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(key): _jsonable(value) for key, value in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(value) for value in obj]
    if isinstance(obj, np.ndarray):
        raise TypeError("full arrays must not be serialized; store hashes, shapes and summaries")
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        value = float(obj)
        if not math.isfinite(value):
            raise ValueError("non-finite float in scorecard")
        if value == 0.0:
            return 0.0
        return value
    if obj is None or isinstance(obj, (str, int)):
        return obj
    raise TypeError(f"cannot serialize object of type {type(obj)!r}")


def _json_descendants_are_scalars(value: Any) -> bool:
    if isinstance(value, dict):
        return all(_json_descendants_are_scalars(item) for item in value.values())
    if isinstance(value, list):
        return all(_json_descendants_are_scalars(item) for item in value)
    return not isinstance(value, (dict, list))


def _render_canonical_json(value: Any, level: int = 0) -> str:
    limit = 160
    if isinstance(value, dict):
        if not value:
            return "{}"
        if _json_descendants_are_scalars(value):
            compact = json.dumps(
                value, sort_keys=True, separators=(",", ": "), allow_nan=False
            )
            if len(compact) <= limit:
                return compact
        indent = "  " * (level + 1)
        items = sorted(value.items())
        rendered = [
            f"{indent}{json.dumps(key)}: "
            f"{_render_canonical_json(item, level + 1)}"
            + ("," if index < len(items) - 1 else "")
            for index, (key, item) in enumerate(items)
        ]
        return "{\n" + "\n".join(rendered) + "\n" + "  " * level + "}"
    if isinstance(value, list):
        if not value:
            return "[]"
        if _json_descendants_are_scalars(value):
            compact = json.dumps(
                value, sort_keys=True, separators=(",", ": "), allow_nan=False
            )
            if len(compact) <= limit:
                return compact
        indent = "  " * (level + 1)
        rendered = [
            f"{indent}{_render_canonical_json(item, level + 1)}"
            + ("," if index < len(value) - 1 else "")
            for index, item in enumerate(value)
        ]
        return "[\n" + "\n".join(rendered) + "\n" + "  " * level + "]"
    return json.dumps(value, allow_nan=False)


def _canonical_json(data: Any) -> str:
    return _render_canonical_json(data, 0) + "\n"


def _close(lhs: float, rhs: float) -> bool:
    return abs(lhs - rhs) <= TOLERANCE_FACTOR * max(1.0, abs(lhs), abs(rhs))


def _close_vec(lhs: np.ndarray, rhs: np.ndarray | float) -> np.ndarray:
    lhs_arr = np.asarray(lhs, dtype=float)
    rhs_arr = np.asarray(rhs, dtype=float)
    return np.abs(lhs_arr - rhs_arr) <= TOLERANCE_FACTOR * np.maximum(
        1.0, np.maximum(np.abs(lhs_arr), np.abs(rhs_arr))
    )


def _center(values: np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    return arr - arr.mean(axis=-1, keepdims=True)


def _quantile_dict(values: np.ndarray) -> dict[str, float]:
    qs = np.quantile(
        np.asarray(values, dtype=float),
        np.asarray([0.025, 0.5, 0.975], dtype=float),
        method="linear",
    )
    return {"2.5": float(qs[0]), "50": float(qs[1]), "97.5": float(qs[2])}


def _summarize_null(
    observed: float, draws: np.ndarray, include_p_value: bool
) -> dict[str, Any]:
    arr = np.asarray(draws, dtype=float)
    if arr.ndim != 1:
        raise ValueError("null draw summary expects a one-dimensional array")
    if arr.size == 0:
        raise ValueError("null draw summary received no draws")
    if not np.all(np.isfinite(arr)):
        bad = int(np.flatnonzero(~np.isfinite(arr))[0])
        raise RuntimeError(f"null draw score undefined at draw index {bad}")
    if not math.isfinite(float(observed)):
        raise RuntimeError("observed score is undefined")
    obs = float(observed)
    qs = np.quantile(arr, np.asarray([0.025, 0.5, 0.975]), method="linear")
    result: dict[str, Any] = {
        "observed": obs,
        "draw_count": int(arr.size),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "mean": float(np.mean(arr)),
        "null_median": float(qs[1]),
        "median_gap": float(np.median(arr - obs)),
        "quantiles": {
            "2.5": float(qs[0]),
            "50": float(qs[1]),
            "97.5": float(qs[2]),
        },
        "gap_quantiles": {
            "2.5": float(qs[0] - obs),
            "50": float(qs[1] - obs),
            "97.5": float(qs[2] - obs),
        },
    }
    if include_p_value:
        count_le = int(np.sum((arr < obs) | _close_vec(arr, obs)))
        result["count_le_observed"] = count_le
        result["close_fraction"] = float(count_le) / float(arr.size)
        result["p_value"] = float(1 + count_le) / float(arr.size + 1)
        result["p_value_formula"] = "(1 + #{D* <= D_observed}) / 10000"
    return result


def _compact_D_summary(summary: dict[str, Any]) -> dict[str, Any]:
    quantiles = summary.get("quantiles") or {}
    return {
        "observed": summary.get("observed"),
        "p_value": summary.get("p_value"),
        "null_median": summary.get("null_median"),
        "quantiles": {
            "2.5": quantiles.get("2.5"),
            "50": quantiles.get("50"),
            "97.5": quantiles.get("97.5"),
        },
        "median_gap": summary.get("median_gap"),
        "close_fraction": summary.get("close_fraction"),
    }


def _compact_e2_block(e2: dict[str, Any]) -> dict[str, Any]:
    defined = bool(
        e2["availability"].get("all_scored_denominators_positive", False)
    )
    reason = (
        None
        if defined
        else e2["availability"].get("reason", "unavailable denominator")
    )
    correlations: dict[str, Any] = {}
    for name in ("raw_level", "raw_log", "adjusted_level", "adjusted_log"):
        item = e2["correlations"][name]
        correlations[name] = item.get("value")
    dispersion = e2["dispersion"]
    k2 = e2["k2"]
    regressions: dict[str, Any] = {}
    for name in (
        "main_log_price_on_log_value_log_cost",
        "adjusted_margin_log_ratio",
    ):
        regression = e2["regressions"][name]
        regressions[name] = {"rank": regression.get("rank")}
        if regression.get("reason") is not None:
            regressions[name]["reason"] = regression.get("reason")
    return {
        "defined": defined,
        "reason": reason,
        "D": dispersion.get("D"),
        "D_squared": dispersion.get("D_squared"),
        "max_relative_deviation": dispersion.get("max_relative_deviation"),
        "correlations": correlations,
        "k2": {
            "applicable": k2.get("applicable"),
            "holds": k2.get("holds"),
            "rhs": k2.get("rhs"),
        },
        "regressions": regressions,
    }


def _compact_control_a_block(control_a: dict[str, Any]) -> dict[str, Any]:
    defined = bool(control_a.get("defined", True))
    reason = None if defined else control_a.get("reason")
    d_test = control_a.get("D_test", {})
    raw_survival = control_a.get("raw_survival", {})
    level = raw_survival.get("raw_level", {})
    log = raw_survival.get("raw_log", {})
    classification = control_a.get("classification", {})

    def quantiles(source: dict[str, Any], key: str) -> dict[str, Any]:
        block = source.get(key) or {}
        return {
            "2.5": block.get("2.5"),
            "50": block.get("50"),
            "97.5": block.get("97.5"),
        }

    def raw_item(block: dict[str, Any], survival_key: str) -> dict[str, Any]:
        return {
            "observed": block.get("observed"),
            "null_median": block.get("null_median"),
            "quantiles": quantiles(block, "null_quantiles"),
            "null_substantial": block.get("null_substantial"),
            "observed_within_null_bulk": block.get("observed_within_null_bulk"),
            survival_key: block.get(survival_key),
        }

    return {
        "defined": defined,
        "reason": reason,
        "p_A": classification.get("p_A"),
        "p_A_le_0_05": classification.get("p_A_le_0_05"),
        "D": {
            "observed": d_test.get("observed"),
            "null_median": d_test.get("null_median"),
            "p_value": d_test.get("p_value"),
            "quantiles": quantiles(d_test, "quantiles"),
            "median_gap": d_test.get("median_gap"),
            "close_fraction": d_test.get("close_fraction"),
        },
        "raw_level": raw_item(level, "survives_A_raw_level"),
        "raw_log": raw_item(log, "survives_A_raw_log"),
        "raw_survives_A": classification.get("raw_survives_A"),
        "survives_A_raw_level": classification.get("survives_A_raw_level"),
        "survives_A_raw_log": classification.get("survives_A_raw_log"),
    }


def _series_summary(values: np.ndarray) -> dict[str, Any]:
    z = np.asarray(values, dtype=float)
    if z.size == 0:
        raise ValueError("empty series")
    if not np.all(np.isfinite(z)):
        raise RuntimeError("non-finite series value")
    centered = _center(z)
    sumsq = float(np.sum(z * z))
    centered_sum = float(np.sum(centered * centered))
    minimum = float(np.min(z))
    maximum = float(np.max(z))
    constant = bool(minimum == maximum)
    near = bool(
        (not constant)
        and centered_sum <= NEAR_DEGENERATE_SERIES_FACTOR * max(1.0, sumsq)
    )
    return {
        "n": int(z.size),
        "min": minimum,
        "max": maximum,
        "mean": float(np.mean(z)),
        "sum_squares": sumsq,
        "centered_sum_of_squares": centered_sum,
        "constant": constant,
        "numerically_near_degenerate": near,
    }


def _correlation_report(
    a: np.ndarray,
    b: np.ndarray,
    series_a: dict[str, Any],
    series_b: dict[str, Any],
) -> dict[str, Any]:
    ca = _center(a)
    cb = _center(b)
    sa = float(np.sum(ca * ca))
    sb = float(np.sum(cb * cb))
    cross = float(np.sum(ca * cb))
    constant_operand = bool(series_a["constant"] or series_b["constant"])
    near = bool(
        series_a["numerically_near_degenerate"]
        or series_b["numerically_near_degenerate"]
        or sa * sb
        <= NEAR_DEGENERATE_CORRELATION_FACTOR
        * max(1.0, series_a["sum_squares"] * series_b["sum_squares"])
    )
    if sa * sb > 0.0 and not constant_operand:
        value: float | None = cross / math.sqrt(sa * sb)
        defined = True
        reason = None
    else:
        value = None
        defined = False
        if constant_operand:
            reason = "constant series"
        elif sa * sb == 0.0:
            reason = "zero centred sum of squares"
        else:
            reason = "correlation undefined"
    return {
        "value": value,
        "defined": defined,
        "reason": reason,
        "near_degenerate": near,
        "constant_operand": constant_operand,
        "B_ab": cross,
        "S_a": sa,
        "S_b": sb,
    }


def _k2_block(
    s_x: float,
    s_y: float,
    s_e: float,
    b_xy: float,
    b_ye: float,
    rho_xy: float | None,
) -> dict[str, Any]:
    se_lt_sx = bool(s_e < s_x)
    sy_gt_zero = bool(s_y > 0.0)
    applicable = bool(se_lt_sx and sy_gt_zero)
    rhs: float | None
    positive_rhs: bool | None
    holds: bool | None
    if applicable:
        rhs = math.sqrt(1.0 - s_e / s_x)
        positive_rhs = bool(rhs > 0.0)
        holds = bool(rho_xy is not None and rho_xy >= rhs)
        reason = None
    else:
        rhs = None
        positive_rhs = None
        holds = None
        reason = "S(e) >= S(x)" if not se_lt_sx else "S(y) <= 0"

    first_lhs = 2.0 * b_xy
    first_rhs = s_x + s_y - s_e
    first_residual = first_lhs - first_rhs
    second_lhs = b_xy * b_xy - s_y * (s_x - s_e)
    second_rhs = (s_y - b_xy) * (s_y - b_xy)
    second_residual = second_lhs - second_rhs

    both_vary = bool(s_x > 0.0 and s_y > 0.0)
    zero_residual = s_e - (s_x + s_y)
    zero_requires = bool(_close(s_e, s_x + s_y)) if both_vary else None
    equality = bool(_close(b_ye, 0.0)) if applicable else None

    return {
        "applicable": applicable,
        "applicable_condition": "S(e) < S(x) and S(y) > 0",
        "condition_terms": {
            "S_e_lt_S_x": se_lt_sx,
            "S_y_gt_0": sy_gt_zero,
        },
        "not_applicable_reason": reason,
        "S_x": float(s_x),
        "S_y": float(s_y),
        "S_e": float(s_e),
        "rho_xy": rho_xy,
        "rhs": rhs,
        "positive_rhs": positive_rhs,
        "holds": holds,
        "equality": equality,
        "equality_condition": "B(y,e) == 0 within tolerance",
        "B_ye": float(b_ye),
        "equality_residual": float(b_ye),
        "polynomial_residuals": {
            "first": {
                "formula": "2*B(x,y) - (S(x) + S(y) - S(e))",
                "lhs": float(first_lhs),
                "rhs": float(first_rhs),
                "residual": float(first_residual),
                "within_tolerance": bool(_close(first_lhs, first_rhs)),
            },
            "second": {
                "formula": "B(x,y)^2 - S(y)*(S(x) - S(e)) - (S(y) - B(x,y))^2",
                "lhs": float(second_lhs),
                "rhs": float(second_rhs),
                "residual": float(second_residual),
                "within_tolerance": bool(_close(second_lhs, second_rhs)),
            },
        },
        "zero_correlation_condition": {
            "formula": "S(e) == S(x) + S(y) when both series vary",
            "S_e": float(s_e),
            "S_x_plus_S_y": float(s_x + s_y),
            "residual": float(zero_residual),
            "both_series_vary": both_vary,
            "zero_requires": zero_requires,
            "zero_requires_reason": (
                None if both_vary else "not both series vary; correlation domain undefined"
            ),
        },
    }


def _ols_report(
    design: np.ndarray,
    response: np.ndarray,
    column_names: list[str],
    response_name: str,
) -> dict[str, Any]:
    x = np.asarray(design, dtype=float)
    y = np.asarray(response, dtype=float)
    n, k = x.shape
    u, singular_values, vt = np.linalg.svd(x, full_matrices=False)
    sigma_max = float(singular_values[0]) if singular_values.size else 0.0
    tolerance = (
        float(max(x.shape) * np.finfo(float).eps * sigma_max)
        if singular_values.size
        else 0.0
    )
    rank = int(np.sum(singular_values > tolerance))
    rank_deficient = bool(rank < k)

    if singular_values.size and singular_values[-1] > 0.0:
        condition_number: float | None = float(singular_values[0] / singular_values[-1])
        condition_reason: str | None = None
    else:
        condition_number = None
        condition_reason = "zero singular value"

    null_space: list[dict[str, Any]] = []
    collinear: set[str] = set()
    for index in range(singular_values.size):
        if singular_values[index] <= tolerance:
            vector = vt[index]
            max_abs = float(np.max(np.abs(vector))) if vector.size else 0.0
            nonzero = [
                name
                for j, name in enumerate(column_names)
                if abs(float(vector[j])) > 1e-8 * max(max_abs, 1e-300)
            ]
            for name in nonzero:
                collinear.add(name)
            null_space.append(
                {
                    "singular_value": float(singular_values[index]),
                    "null_vector_entries": {
                        name: float(vector[j])
                        for j, name in enumerate(column_names)
                    },
                    "nonzero_columns": nonzero,
                }
            )

    if rank > 0:
        fitted = u[:, :rank] @ (u[:, :rank].T @ y)
    else:
        fitted = np.zeros_like(y)
    residuals = y - fitted
    rss = float(np.sum(residuals * residuals))
    tss = float(np.sum((y - float(np.mean(y))) ** 2))
    explained = float(tss - rss)
    fitted_sum_sq = float(np.sum(fitted * fitted))

    if tss > 0.0:
        r_squared: float | None = float(1.0 - rss / tss)
        r_squared_reason: str | None = None
    else:
        r_squared = None
        r_squared_reason = "constant response series"

    coefficients: dict[str, float] | None
    coefficients_reason: str | None
    if rank == k:
        beta, *_ = np.linalg.lstsq(x, y, rcond=None)
        coefficients = {
            name: float(beta[j]) for j, name in enumerate(column_names)
        }
        coefficients_reason = None
    else:
        coefficients = None
        coefficients_reason = "rank deficient design matrix; coefficients not identifiable"

    return {
        "response": response_name,
        "column_names": list(column_names),
        "n": int(n),
        "rank": rank,
        "rank_tolerance": float(tolerance),
        "rank_deficient": rank_deficient,
        "singular_values": [float(value) for value in singular_values],
        "condition_number": condition_number,
        "condition_number_reason": condition_reason,
        "collinear_columns": sorted(collinear),
        "null_space": null_space,
        "coefficients": coefficients,
        "coefficients_reason": coefficients_reason,
        "residual_sum_of_squares": rss,
        "total_sum_of_squares": tss,
        "explained_sum_of_squares": explained,
        "fitted_values_sum_of_squares": fitted_sum_sq,
        "r_squared": r_squared,
        "r_squared_reason": r_squared_reason,
        "projection": "least-squares projection onto the design column space from the SVD",
    }


def _denominator_unavailable_observations(
    idx: np.ndarray,
    codes: tuple[str, ...],
    p_all: np.ndarray,
    v_all: np.ndarray,
    c_vec: np.ndarray,
    sample_name: str,
    cost_name: str,
) -> list[dict[str, Any]]:
    idx = np.asarray(idx, dtype=int)
    observations: list[dict[str, Any]] = []
    for label, arr in (("P", p_all), ("V", v_all), ("C", c_vec)):
        values = np.asarray(arr, dtype=float)[idx]
        for position in range(idx.size):
            value = float(values[position])
            if math.isfinite(value) and value > 0.0:
                continue
            reason = "nonpositive" if math.isfinite(value) else "nonfinite"
            code = codes[int(idx[position])]
            entry: dict[str, Any] = {
                "denominator": label,
                "product": code,
                "cpa": code,
                "product_index": int(idx[position]),
                "sample": sample_name,
                "sample_index": int(position),
                "cost_convention": cost_name,
                "value": value if math.isfinite(value) else None,
                "reason": reason,
            }
            if label == "C":
                entry["cost_denominator"] = cost_name
            observations.append(entry)
    return observations


def _unavailable_reason(observations: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for obs in observations:
        parts.append(
            f"{obs['denominator']} {obs['reason']} for product {obs['product']} "
            f"(sample {obs['sample']}, cost {obs['cost_convention']}, "
            f"value {obs['value']!r})"
        )
    if not parts:
        return "unavailable denominator"
    return "unavailable denominator: " + "; ".join(parts)


def _undefined_series_summary(n: int, reason: str) -> dict[str, Any]:
    return {
        "n": int(n),
        "min": None,
        "max": None,
        "mean": None,
        "sum_squares": None,
        "centered_sum_of_squares": None,
        "constant": None,
        "numerically_near_degenerate": None,
        "defined": False,
        "reason": reason,
    }


def _undefined_correlation_report(reason: str) -> dict[str, Any]:
    return {
        "value": None,
        "defined": False,
        "reason": reason,
        "near_degenerate": None,
        "constant_operand": None,
        "B_ab": None,
        "S_a": None,
        "S_b": None,
    }


def _undefined_k2_block(reason: str) -> dict[str, Any]:
    return {
        "defined": False,
        "reason": reason,
        "applicable": None,
        "applicable_condition": "S(e) < S(x) and S(y) > 0",
        "condition_terms": {
            "S_e_lt_S_x": None,
            "S_y_gt_0": None,
        },
        "not_applicable_reason": reason,
        "S_x": None,
        "S_y": None,
        "S_e": None,
        "rho_xy": None,
        "rhs": None,
        "positive_rhs": None,
        "holds": None,
        "equality": None,
        "equality_condition": "B(y,e) == 0 within tolerance",
        "B_ye": None,
        "equality_residual": None,
        "polynomial_residuals": {
            "first": {
                "formula": "2*B(x,y) - (S(x) + S(y) - S(e))",
                "lhs": None,
                "rhs": None,
                "residual": None,
                "within_tolerance": None,
            },
            "second": {
                "formula": "B(x,y)^2 - S(y)*(S(x) - S(e)) - (S(y) - B(x,y))^2",
                "lhs": None,
                "rhs": None,
                "residual": None,
                "within_tolerance": None,
            },
        },
        "zero_correlation_condition": {
            "formula": "S(e) == S(x) + S(y) when both series vary",
            "S_e": None,
            "S_x_plus_S_y": None,
            "residual": None,
            "both_series_vary": None,
            "zero_requires": None,
            "zero_requires_reason": reason,
        },
    }


def _undefined_ols_report(
    n: int,
    column_names: list[str],
    response_name: str,
    reason: str,
) -> dict[str, Any]:
    return {
        "response": response_name,
        "column_names": list(column_names),
        "n": int(n),
        "defined": False,
        "reason": reason,
        "rank": None,
        "rank_tolerance": None,
        "rank_deficient": None,
        "singular_values": None,
        "condition_number": None,
        "condition_number_reason": reason,
        "collinear_columns": None,
        "null_space": [],
        "coefficients": None,
        "coefficients_reason": reason,
        "residual_sum_of_squares": None,
        "total_sum_of_squares": None,
        "explained_sum_of_squares": None,
        "fitted_values_sum_of_squares": None,
        "r_squared": None,
        "r_squared_reason": reason,
        "projection": "least-squares projection onto the design column space from the SVD",
    }


def _undefined_e2_block(
    idx: np.ndarray,
    codes: tuple[str, ...],
    sample_name: str,
    cost_name: str,
    observations: list[dict[str, Any]],
    reason: str,
    include_membership: bool = True,
) -> dict[str, Any]:
    idx = np.asarray(idx, dtype=int)
    n = int(idx.size)
    series_names = (
        "P",
        "V",
        "log_P",
        "log_V",
        "P_over_C",
        "V_over_C",
        "x",
        "y",
        "e",
    )
    series = {
        name: _undefined_series_summary(n, reason) for name in series_names
    }
    correlations = {
        name: _undefined_correlation_report(reason)
        for name in ("raw_level", "raw_log", "adjusted_level", "adjusted_log")
    }
    block: dict[str, Any] = {
        "sample": sample_name,
        "cost_convention": cost_name,
        "sample_size": n,
        "availability": {
            "all_scored_denominators_positive": False,
            "unavailable_codes": sorted(
                {obs["product"] for obs in observations}
            ),
            "checked_denominators": ["P", "V", "C"],
            "no_epsilon_or_log_substitution": True,
            "defined": False,
            "reason": reason,
            "unavailable_observations": observations,
        },
        "unavailable_observations": observations,
        "series": series,
        "correlations": correlations,
        "dispersion": {
            "D": None,
            "D_squared": None,
            "D_formula": "sd(e) = sqrt(S(e)/n), population denominator n",
            "max_relative_deviation": None,
            "max_relative_deviation_formula": "max_i |P_i/V_i - 1|",
            "max_relative_deviation_defined": False,
            "defined": False,
            "reason": reason,
        },
        "sums": {
            "S_x": None,
            "S_y": None,
            "S_e": None,
            "B_xy": None,
            "B_ye": None,
            "defined": False,
            "reason": reason,
        },
        "k2": _undefined_k2_block(reason),
        "flags": {
            "constant_series": None,
            "near_degenerate_series": None,
            "near_degenerate_correlations": None,
            "undefined_correlations": None,
            "any_constant_series": None,
            "any_near_degenerate_series": None,
            "any_near_degenerate_correlation": None,
            "defined": False,
            "reason": reason,
        },
        "regressions": {
            "main_log_price_on_log_value_log_cost": _undefined_ols_report(
                n,
                ["intercept", "log_V", "log_C"],
                "log_P",
                reason,
            ),
            "adjusted_margin_log_ratio": _undefined_ols_report(
                n,
                ["intercept", "log_V_over_C"],
                "log_P_over_C",
                reason,
            ),
        },
    }
    if include_membership:
        block["membership_codes"] = [codes[int(i)] for i in idx]
    return block


def _e2_block(
    idx: np.ndarray,
    codes: tuple[str, ...],
    p_all: np.ndarray,
    v_all: np.ndarray,
    c_vec: np.ndarray,
    sample_name: str,
    cost_name: str,
    include_membership: bool = True,
) -> dict[str, Any]:
    idx = np.asarray(idx, dtype=int)
    p = p_all[idx]
    v = v_all[idx]
    c = c_vec[idx]
    n = int(idx.size)

    observations = _denominator_unavailable_observations(
        idx, codes, p_all, v_all, c_vec, sample_name, cost_name
    )
    if observations:
        return _undefined_e2_block(
            idx,
            codes,
            sample_name,
            cost_name,
            observations,
            _unavailable_reason(observations),
            include_membership=include_membership,
        )

    log_p = np.log(p)
    log_v = np.log(v)
    log_c = np.log(c)
    x = np.log(v / c)
    y = np.log(p / c)
    e = y - x

    series_arrays = {
        "P": p,
        "V": v,
        "log_P": log_p,
        "log_V": log_v,
        "P_over_C": p / c,
        "V_over_C": v / c,
        "x": x,
        "y": y,
        "e": e,
    }
    series = {
        name: _series_summary(values) for name, values in series_arrays.items()
    }

    correlations = {
        "raw_level": _correlation_report(
            p, v, series["P"], series["V"]
        ),
        "raw_log": _correlation_report(
            log_p, log_v, series["log_P"], series["log_V"]
        ),
        "adjusted_level": _correlation_report(
            p / c, v / c, series["P_over_C"], series["V_over_C"]
        ),
        "adjusted_log": _correlation_report(
            x, y, series["x"], series["y"]
        ),
    }

    centered_x = _center(x)
    centered_y = _center(y)
    centered_e = _center(e)
    s_x = float(np.sum(centered_x * centered_x))
    s_y = float(np.sum(centered_y * centered_y))
    s_e = float(np.sum(centered_e * centered_e))
    b_xy = float(np.sum(centered_x * centered_y))
    b_ye = float(np.sum(centered_y * centered_e))

    d_squared = float(s_e / float(n))
    d_value = math.sqrt(d_squared)

    max_rel_dev = float(np.max(np.abs(p / v - 1.0)))

    k2 = _k2_block(
        s_x,
        s_y,
        s_e,
        b_xy,
        b_ye,
        correlations["adjusted_log"]["value"],
    )

    main_regression = _ols_report(
        np.column_stack([np.ones(n, dtype=float), log_v, log_c]),
        log_p,
        ["intercept", "log_V", "log_C"],
        "log_P",
    )
    adjusted_regression = _ols_report(
        np.column_stack([np.ones(n, dtype=float), x]),
        y,
        ["intercept", "log_V_over_C"],
        "log_P_over_C",
    )

    constant_series = sorted(
        name for name, summary in series.items() if summary["constant"]
    )
    near_series = sorted(
        name
        for name, summary in series.items()
        if summary["numerically_near_degenerate"]
    )
    near_correlations = sorted(
        name
        for name, report in correlations.items()
        if report["near_degenerate"]
    )
    undefined_correlations = sorted(
        name for name, report in correlations.items() if not report["defined"]
    )

    block: dict[str, Any] = {
        "sample": sample_name,
        "cost_convention": cost_name,
        "sample_size": n,
        "availability": {
            "all_scored_denominators_positive": True,
            "unavailable_codes": [],
            "checked_denominators": ["P", "V", "C"],
            "no_epsilon_or_log_substitution": True,
        },
        "series": series,
        "correlations": correlations,
        "dispersion": {
            "D": d_value,
            "D_squared": d_squared,
            "D_formula": "sd(e) = sqrt(S(e)/n), population denominator n",
            "max_relative_deviation": max_rel_dev,
            "max_relative_deviation_formula": "max_i |P_i/V_i - 1|",
            "max_relative_deviation_defined": True,
        },
        "sums": {
            "S_x": s_x,
            "S_y": s_y,
            "S_e": s_e,
            "B_xy": b_xy,
            "B_ye": b_ye,
        },
        "k2": k2,
        "flags": {
            "constant_series": constant_series,
            "near_degenerate_series": near_series,
            "near_degenerate_correlations": near_correlations,
            "undefined_correlations": undefined_correlations,
            "any_constant_series": bool(constant_series),
            "any_near_degenerate_series": bool(near_series),
            "any_near_degenerate_correlation": bool(near_correlations),
        },
        "regressions": {
            "main_log_price_on_log_value_log_cost": main_regression,
            "adjusted_margin_log_ratio": adjusted_regression,
        },
    }
    if include_membership:
        block["membership_codes"] = [codes[int(i)] for i in idx]
    return block


def _raw_survival_block(
    observed_level: float,
    summary_level: dict[str, Any],
    observed_log: float,
    summary_log: dict[str, Any],
) -> dict[str, Any]:
    def one(
        observed: float,
        summary: dict[str, Any],
        key: str,
    ) -> dict[str, Any]:
        quantiles = summary["quantiles"]
        null_median = float(summary["null_median"])
        null_substantial = bool(null_median >= M_RAW_THRESHOLD)
        observed_le_97_5 = bool(float(observed) <= float(quantiles["97.5"]))
        observed_ge_2_5 = bool(float(observed) >= float(quantiles["2.5"]))
        within = bool(observed_le_97_5 and observed_ge_2_5)
        return {
            "observed": float(observed),
            "null_median": null_median,
            "null_quantiles": {
                "2.5": float(quantiles["2.5"]),
                "50": float(quantiles["50"]),
                "97.5": float(quantiles["97.5"]),
            },
            "magnitude_threshold_M_raw": M_RAW_THRESHOLD,
            "null_substantial": null_substantial,
            "observed_le_2_5": bool(float(observed) <= float(quantiles["2.5"])),
            "observed_ge_97_5": bool(float(observed) >= float(quantiles["97.5"])),
            "observed_le_null_97_5": observed_le_97_5,
            "observed_ge_null_2_5": observed_ge_2_5,
            "observed_within_null_bulk": within,
            key: bool(null_substantial and within),
        }

    level = one(observed_level, summary_level, "survives_A_raw_level")
    log = one(observed_log, summary_log, "survives_A_raw_log")
    return {
        "threshold_M_raw": M_RAW_THRESHOLD,
        "raw_level": level,
        "raw_log": log,
        "raw_survives_A": bool(
            level["survives_A_raw_level"] and log["survives_A_raw_log"]
        ),
    }


def _check_finite(arr: np.ndarray, label: str, context: str) -> None:
    if not np.all(np.isfinite(arr)):
        positions = np.flatnonzero(~np.isfinite(arr))
        first = int(positions[0])
        raise RuntimeError(
            f"undefined primary/null score in {label} ({context}) at index {first}"
        )


def _undefined_null_summary(
    reason: str,
    include_p_value: bool,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "observed": None,
        "draw_count": DRAW_COUNT,
        "min": None,
        "max": None,
        "mean": None,
        "null_median": None,
        "median_gap": None,
        "quantiles": {"2.5": None, "50": None, "97.5": None},
        "gap_quantiles": {"2.5": None, "50": None, "97.5": None},
        "defined": False,
        "reason": reason,
    }
    if include_p_value:
        result["count_le_observed"] = None
        result["close_fraction"] = None
        result["p_value"] = None
        result["p_value_formula"] = "(1 + #{D* <= D_observed}) / 10000"
    return result


def _undefined_raw_survival_block(reason: str) -> dict[str, Any]:
    def one(key: str) -> dict[str, Any]:
        return {
            "observed": None,
            "null_median": None,
            "null_quantiles": {"2.5": None, "50": None, "97.5": None},
            "magnitude_threshold_M_raw": M_RAW_THRESHOLD,
            "null_substantial": None,
            "observed_le_2_5": None,
            "observed_ge_97_5": None,
            "observed_le_null_97_5": None,
            "observed_ge_null_2_5": None,
            "observed_within_null_bulk": None,
            key: None,
            "defined": False,
            "reason": reason,
        }

    return {
        "threshold_M_raw": M_RAW_THRESHOLD,
        "raw_level": one("survives_A_raw_level"),
        "raw_log": one("survives_A_raw_log"),
        "raw_survives_A": None,
        "defined": False,
        "reason": reason,
    }


def _undefined_control_a_block(
    sample_name: str,
    cost_name: str,
    e2: dict[str, Any],
    draw_meta: dict[str, Any],
) -> dict[str, Any]:
    reason = e2["availability"].get("reason", "unavailable denominator")
    observations = e2.get(
        "unavailable_observations",
        e2["availability"].get("unavailable_observations", []),
    )
    stat_names = (
        "raw_level_correlation",
        "raw_log_correlation",
        "adjusted_level_correlation",
        "adjusted_log_correlation",
        "D",
        "D_squared",
        "max_relative_deviation",
        "S_x_star",
        "S_y",
        "S_e_star",
        "B_xy_star",
        "B_ye_star",
    )
    return {
        "sample": sample_name,
        "cost_convention": cost_name,
        "seed": SEED_A,
        "generator": GENERATOR_NAME,
        "draw_count": DRAW_COUNT,
        "draw_metadata": draw_meta,
        "draw_usage": "same per-sample draw array for C0, C_tax and C_imp",
        "defined": False,
        "reason": reason,
        "unavailable_observations": observations,
        "null_score_digests": {
            "D_star": None,
            "raw_level_correlation": None,
            "raw_log_correlation": None,
            "adjusted_level_correlation": None,
            "adjusted_log_correlation": None,
        },
        "primary_D_test": _undefined_null_summary(reason, True),
        "statistics": {
            name: _undefined_null_summary(reason, False) for name in stat_names
        },
        "raw_survival": _undefined_raw_survival_block(reason),
        "k6_expectation_identity": {
            "n": None,
            "variance_x": None,
            "variance_y": None,
            "covariance_xy": None,
            "D_squared_observed": None,
            "theoretical_E_D_squared": None,
            "theoretical_E_D_squared_minus_D_squared": None,
            "two_covariance_xy": None,
            "observed_D_squared_plus_2_cov_xy": None,
            "identity_residual": None,
            "identity_residual_within_tolerance": None,
            "var_y_minus_x": None,
            "variance_identity_residual": None,
            "variance_identity_within_tolerance": None,
            "empirical_mean_D_squared": None,
            "empirical_mean_minus_theory": None,
            "empirical_mean_minus_observed_plus_2cov": None,
            "draw_count": DRAW_COUNT,
            "defined": False,
            "reason": reason,
        },
        "k6_rank_equivalence": {
            "checked_draw_count": None,
            "excluded_draw_count": None,
            "fixed_variances_positive": None,
            "algebraic_defect_violation_count": None,
            "ordering_violation_count": None,
            "rank_equivalence_violation_count": None,
            "max_abs_algebraic_residual": None,
            "identity": "rho(x*,y) = (Var(x)+Var(y)-D*^2)/(2*sqrt(Var(x)*Var(y))) and lower D*^2 iff higher rho(x*,y)",
            "defined": False,
            "reason": reason,
        },
        "k2_draw_summary": {
            "draw_count": DRAW_COUNT,
            "applicable_count": None,
            "not_applicable_count": None,
            "condition_S_e_lt_S_x_count": None,
            "condition_S_y_gt_0_count": None,
            "positive_rhs_count": None,
            "holds_count": None,
            "holds_violation_count": None,
            "equality_B_ye_zero_count": None,
            "equality_bound_consistency_violation_count": None,
            "zero_condition_checked_count": None,
            "zero_requires_count": None,
            "polynomial_identity_1_within_tolerance_count": None,
            "polynomial_identity_1_violation_count": None,
            "max_abs_polynomial_residual_1": None,
            "polynomial_identity_2_within_tolerance_count": None,
            "polynomial_identity_2_violation_count": None,
            "max_abs_polynomial_residual_2": None,
            "defined": False,
            "reason": reason,
        },
        "flags_draw_summary": {
            "draw_count": DRAW_COUNT,
            "constant_series_draw_counts": None,
            "near_degenerate_series_draw_counts": None,
            "near_degenerate_correlation_draw_counts": None,
            "defined": False,
            "reason": reason,
        },
    }


def _undefined_control_a_reduced_block(
    sample_name: str,
    cost_name: str,
    sample_size: int,
    e2: dict[str, Any],
) -> dict[str, Any]:
    reason = e2["availability"].get("reason", "unavailable denominator")
    observations = e2.get(
        "unavailable_observations",
        e2["availability"].get("unavailable_observations", []),
    )
    return {
        "sample": sample_name,
        "cost_convention": cost_name,
        "sample_size": int(sample_size),
        "defined": False,
        "reason": reason,
        "unavailable_observations": observations,
        "D_test": _undefined_null_summary(reason, True),
        "statistics": {
            "raw_level_correlation": _undefined_null_summary(reason, False),
            "raw_log_correlation": _undefined_null_summary(reason, False),
        },
        "raw_survival": _undefined_raw_survival_block(reason),
        "classification": {
            "p_A": None,
            "p_A_le_0_05": None,
            "survives_A_raw_level": None,
            "survives_A_raw_log": None,
            "raw_survives_A": None,
            "defined": False,
            "reason": reason,
        },
    }


def _control_a_block(
    idx: np.ndarray,
    sample_name: str,
    cost_name: str,
    c_vec: np.ndarray,
    p_all: np.ndarray,
    v_all: np.ndarray,
    draws: np.ndarray,
    e2: dict[str, Any],
    draw_meta: dict[str, Any],
) -> dict[str, Any]:
    if not e2["availability"]["all_scored_denominators_positive"]:
        return _undefined_control_a_block(sample_name, cost_name, e2, draw_meta)
    idx = np.asarray(idx, dtype=int)
    n = int(idx.size)
    p = p_all[idx]
    v = v_all[idx]
    c = c_vec[idx]
    if draws.shape != (DRAW_COUNT, n):
        raise ValueError(
            f"control A draws shape {draws.shape} does not match sample size {n}"
        )

    x = np.log(v / c)
    y = np.log(p / c)
    log_p = np.log(p)
    log_v = np.log(v)

    x_perm = x[draws]
    v_star = c[np.newaxis, :] * np.exp(x_perm)
    context = f"control_a sample={sample_name} cost={cost_name}"
    if not np.all(np.isfinite(v_star)) or np.any(v_star <= 0.0):
        bad_rows = np.flatnonzero(
            (~np.all(np.isfinite(v_star), axis=1)) | (np.min(v_star, axis=1) <= 0.0)
        )
        first = int(bad_rows[0]) if bad_rows.size else -1
        raise RuntimeError(
            f"control A primary score undefined ({context}) at draw index {first}: "
            f"V* nonpositive or non-finite; min V*={float(np.min(v_star))}"
        )

    centered_p = _center(p)
    centered_y = _center(y)
    centered_log_p = _center(log_p)
    s_p = float(np.sum(centered_p * centered_p))
    s_y = float(np.sum(centered_y * centered_y))
    s_log_p = float(np.sum(centered_log_p * centered_log_p))
    sumsq_p = float(np.sum(p * p))
    sumsq_log_p = float(np.sum(log_p * log_p))

    centered_v_star = _center(v_star)
    s_v_star = np.sum(centered_v_star * centered_v_star, axis=1)
    b_pv_star = centered_v_star @ centered_p
    rho_raw_level = np.full(DRAW_COUNT, np.nan, dtype=float)
    mask = (s_p * s_v_star) > 0.0
    rho_raw_level[mask] = b_pv_star[mask] / np.sqrt(s_p * s_v_star[mask])
    if not np.all(np.isfinite(rho_raw_level)):
        bad = int(np.flatnonzero(~np.isfinite(rho_raw_level))[0])
        raise RuntimeError(
            f"control A raw level correlation undefined ({context}) at draw index {bad}"
        )

    log_v_star = np.log(v_star)
    centered_log_v_star = _center(log_v_star)
    s_log_v_star = np.sum(centered_log_v_star * centered_log_v_star, axis=1)
    b_log_pv_star = centered_log_v_star @ centered_log_p
    rho_raw_log = np.full(DRAW_COUNT, np.nan, dtype=float)
    mask = (s_log_p * s_log_v_star) > 0.0
    rho_raw_log[mask] = b_log_pv_star[mask] / np.sqrt(
        s_log_p * s_log_v_star[mask]
    )
    if not np.all(np.isfinite(rho_raw_log)):
        bad = int(np.flatnonzero(~np.isfinite(rho_raw_log))[0])
        raise RuntimeError(
            f"control A raw log correlation undefined ({context}) at draw index {bad}"
        )

    p_over_c = p / c
    centered_p_over_c = _center(p_over_c)
    s_p_over_c = float(np.sum(centered_p_over_c * centered_p_over_c))
    v_star_over_c = v_star / c[np.newaxis, :]
    centered_v_star_over_c = _center(v_star_over_c)
    s_v_star_over_c = np.sum(
        centered_v_star_over_c * centered_v_star_over_c, axis=1
    )
    b_adjusted_level = centered_v_star_over_c @ centered_p_over_c
    rho_adjusted_level = np.full(DRAW_COUNT, np.nan, dtype=float)
    mask = (s_p_over_c * s_v_star_over_c) > 0.0
    rho_adjusted_level[mask] = b_adjusted_level[mask] / np.sqrt(
        s_p_over_c * s_v_star_over_c[mask]
    )
    if not np.all(np.isfinite(rho_adjusted_level)):
        bad = int(np.flatnonzero(~np.isfinite(rho_adjusted_level))[0])
        raise RuntimeError(
            f"control A adjusted level correlation undefined ({context}) at draw index {bad}"
        )

    centered_x_perm = _center(x_perm)
    s_x_star = np.sum(centered_x_perm * centered_x_perm, axis=1)
    b_xy_star = centered_x_perm @ centered_y
    rho_adjusted_log = np.full(DRAW_COUNT, np.nan, dtype=float)
    mask = (s_x_star * s_y) > 0.0
    rho_adjusted_log[mask] = b_xy_star[mask] / np.sqrt(
        s_x_star[mask] * s_y
    )
    if not np.all(np.isfinite(rho_adjusted_log)):
        bad = int(np.flatnonzero(~np.isfinite(rho_adjusted_log))[0])
        raise RuntimeError(
            f"control A adjusted log correlation undefined ({context}) at draw index {bad}"
        )

    e_star = y[np.newaxis, :] - x_perm
    centered_e_star = _center(e_star)
    s_e_star = np.sum(centered_e_star * centered_e_star, axis=1)
    d_squared_star = s_e_star / float(n)
    d_star = np.sqrt(d_squared_star)
    _check_finite(d_star, "control_a_D_star", context)

    max_rel_dev_star = np.max(np.abs(p[np.newaxis, :] / v_star - 1.0), axis=1)
    _check_finite(max_rel_dev_star, "control_a_max_relative_deviation", context)

    b_ye_star = centered_y @ centered_e_star.T
    # centered_y is (n,), centered_e_star is (D,n); (n,) @ (n,D) gives (D,)
    s_x_const = float(np.sum(_center(x) ** 2))
    s_y_const = s_y

    observed = e2["correlations"]
    observed_D = e2["dispersion"]["D"]
    observed_D2 = e2["dispersion"]["D_squared"]
    observed_max_rel = e2["dispersion"]["max_relative_deviation"]
    s_x_obs = e2["sums"]["S_x"]
    s_y_obs = e2["sums"]["S_y"]
    s_e_obs = e2["sums"]["S_e"]
    b_xy_obs = e2["sums"]["B_xy"]
    b_ye_obs = e2["sums"]["B_ye"]

    d_summary = _summarize_null(observed_D, d_star, True)
    statistics = {
        "raw_level_correlation": _summarize_null(
            observed["raw_level"]["value"], rho_raw_level, False
        ),
        "raw_log_correlation": _summarize_null(
            observed["raw_log"]["value"], rho_raw_log, False
        ),
        "adjusted_level_correlation": _summarize_null(
            observed["adjusted_level"]["value"], rho_adjusted_level, False
        ),
        "adjusted_log_correlation": _summarize_null(
            observed["adjusted_log"]["value"], rho_adjusted_log, False
        ),
        "D": d_summary,
        "D_squared": _summarize_null(observed_D2, d_squared_star, False),
        "max_relative_deviation": _summarize_null(
            observed_max_rel, max_rel_dev_star, False
        ),
        "S_x_star": _summarize_null(s_x_obs, s_x_star, False),
        "S_y": _summarize_null(s_y_obs, np.full(DRAW_COUNT, s_y_const), False),
        "S_e_star": _summarize_null(s_e_obs, s_e_star, False),
        "B_xy_star": _summarize_null(b_xy_obs, b_xy_star, False),
        "B_ye_star": _summarize_null(b_ye_obs, b_ye_star, False),
    }

    raw_survival = _raw_survival_block(
        observed["raw_level"]["value"],
        statistics["raw_level_correlation"],
        observed["raw_log"]["value"],
        statistics["raw_log_correlation"],
    )

    var_x = s_x_obs / float(n)
    var_y = s_y_obs / float(n)
    cov_xy = b_xy_obs / float(n)
    theoretical_e_d2 = var_x + var_y
    theoretical_diff = theoretical_e_d2 - observed_D2
    empirical_mean_d2 = float(np.mean(d_squared_star))
    observed_decomposition = observed_D2 + 2.0 * cov_xy
    variance_y_minus_x = var_x + var_y - 2.0 * cov_xy
    k6_identity = {
        "n": n,
        "variance_x": var_x,
        "variance_y": var_y,
        "covariance_xy": cov_xy,
        "D_squared_observed": observed_D2,
        "theoretical_E_D_squared": theoretical_e_d2,
        "theoretical_E_D_squared_minus_D_squared": theoretical_diff,
        "two_covariance_xy": 2.0 * cov_xy,
        "observed_D_squared_plus_2_cov_xy": observed_decomposition,
        "identity_residual": float(theoretical_e_d2 - observed_decomposition),
        "identity_residual_within_tolerance": bool(
            _close(theoretical_e_d2, observed_decomposition)
        ),
        "var_y_minus_x": variance_y_minus_x,
        "variance_identity_residual": float(observed_D2 - variance_y_minus_x),
        "variance_identity_within_tolerance": bool(
            _close(observed_D2, variance_y_minus_x)
        ),
        "empirical_mean_D_squared": empirical_mean_d2,
        "empirical_mean_minus_theory": float(empirical_mean_d2 - theoretical_e_d2),
        "empirical_mean_minus_observed_plus_2cov": float(
            empirical_mean_d2 - observed_decomposition
        ),
        "draw_count": DRAW_COUNT,
    }

    checked = (s_x_star * s_y_const > 0.0) & (var_x > 0.0) & (var_y > 0.0)
    if np.any(checked) and var_x > 0.0 and var_y > 0.0:
        d2_checked = d_squared_star[checked]
        rho_checked = rho_adjusted_log[checked]
        expected_rho = (var_x + var_y - d2_checked) / (
            2.0 * math.sqrt(var_x * var_y)
        )
        algebraic_residual = rho_checked - expected_rho
        algebraic_tol = TOLERANCE_FACTOR * np.maximum(
            1.0, np.maximum(np.abs(rho_checked), np.abs(expected_rho))
        )
        algebraic_violations = int(
            np.sum(np.abs(algebraic_residual) > algebraic_tol)
        )
        order = np.argsort(d2_checked, kind="stable")
        d2_sorted = d2_checked[order]
        rho_sorted = rho_checked[order]
        if d2_sorted.size > 1:
            tol_pairs = TOLERANCE_FACTOR * np.maximum(
                1.0,
                np.maximum(
                    np.abs(rho_sorted[:-1]), np.abs(rho_sorted[1:])
                ),
            )
            equal_d2 = d2_sorted[:-1] == d2_sorted[1:]
            strict_increase = ~equal_d2
            ordering_violations = int(
                np.sum(
                    (strict_increase & (rho_sorted[:-1] < rho_sorted[1:] - tol_pairs))
                    | (equal_d2 & (np.abs(rho_sorted[:-1] - rho_sorted[1:]) > tol_pairs))
                )
            )
        else:
            ordering_violations = 0
        rank_equivalence = {
            "checked_draw_count": int(np.sum(checked)),
            "excluded_draw_count": int(DRAW_COUNT - np.sum(checked)),
            "fixed_variances_positive": True,
            "algebraic_defect_violation_count": algebraic_violations,
            "ordering_violation_count": ordering_violations,
            "rank_equivalence_violation_count": int(
                algebraic_violations + ordering_violations
            ),
            "max_abs_algebraic_residual": float(
                np.max(np.abs(algebraic_residual))
            ),
            "identity": "rho(x*,y) = (Var(x)+Var(y)-D*^2)/(2*sqrt(Var(x)*Var(y))) and lower D*^2 iff higher rho(x*,y)",
        }
    else:
        rank_equivalence = {
            "checked_draw_count": 0,
            "excluded_draw_count": int(DRAW_COUNT),
            "fixed_variances_positive": False,
            "algebraic_defect_violation_count": 0,
            "ordering_violation_count": 0,
            "rank_equivalence_violation_count": 0,
            "max_abs_algebraic_residual": 0.0,
            "reason": "fixed variances not positive or no draws with S(x*)S(y) > 0",
        }

    applicable = (s_e_star < s_x_star) & (s_y_const > 0.0)
    rhs = np.full(DRAW_COUNT, np.nan, dtype=float)
    if np.any(applicable):
        rhs[applicable] = np.sqrt(1.0 - s_e_star[applicable] / s_x_star[applicable])
    positive_rhs = applicable & (np.nan_to_num(rhs, nan=-1.0) > 0.0)
    holds = np.zeros(DRAW_COUNT, dtype=bool)
    holds[applicable] = rho_adjusted_log[applicable] >= rhs[applicable]
    b_ye_zero = _close_vec(b_ye_star, 0.0)
    equality_draws = applicable & b_ye_zero
    equality_close = np.zeros(DRAW_COUNT, dtype=bool)
    equality_close[applicable] = _close_vec(
        rho_adjusted_log[applicable], rhs[applicable]
    )
    both_vary = (s_x_star > 0.0) & (s_y_const > 0.0)
    zero_requires_vec = _close_vec(s_e_star, s_x_star + s_y_const) & both_vary

    first_lhs = 2.0 * b_xy_star
    first_rhs = s_x_star + s_y_const - s_e_star
    first_residual = first_lhs - first_rhs
    first_within = _close_vec(first_lhs, first_rhs)
    second_lhs = b_xy_star * b_xy_star - s_y_const * (s_x_star - s_e_star)
    second_rhs = (s_y_const - b_xy_star) ** 2
    second_residual = second_lhs - second_rhs
    second_within = _close_vec(second_lhs, second_rhs)

    k2_draw_summary = {
        "draw_count": DRAW_COUNT,
        "applicable_count": int(np.sum(applicable)),
        "not_applicable_count": int(DRAW_COUNT - np.sum(applicable)),
        "condition_S_e_lt_S_x_count": int(np.sum(s_e_star < s_x_star)),
        "condition_S_y_gt_0_count": DRAW_COUNT if s_y_const > 0.0 else 0,
        "positive_rhs_count": int(np.sum(positive_rhs)),
        "holds_count": int(np.sum(holds)),
        "holds_violation_count": int(np.sum(applicable & ~holds)),
        "equality_B_ye_zero_count": int(np.sum(equality_draws)),
        "equality_bound_consistency_violation_count": int(
            np.sum(equality_draws & ~equality_close)
        ),
        "zero_condition_checked_count": int(np.sum(both_vary)),
        "zero_requires_count": int(np.sum(zero_requires_vec)),
        "polynomial_identity_1_within_tolerance_count": int(np.sum(first_within)),
        "polynomial_identity_1_violation_count": int(np.sum(~first_within)),
        "max_abs_polynomial_residual_1": float(np.max(np.abs(first_residual))),
        "polynomial_identity_2_within_tolerance_count": int(np.sum(second_within)),
        "polynomial_identity_2_violation_count": int(np.sum(~second_within)),
        "max_abs_polynomial_residual_2": float(np.max(np.abs(second_residual))),
    }

    series_e2 = e2["series"]
    sumsq_v_star = np.sum(v_star * v_star, axis=1)
    sumsq_x_star = np.sum(x_perm * x_perm, axis=1)
    sumsq_y = float(np.sum(y * y))
    sumsq_v_star_over_c = np.sum(v_star_over_c * v_star_over_c, axis=1)
    const_v_star_over_c = (
        np.max(v_star_over_c, axis=1) - np.min(v_star_over_c, axis=1)
    ) == 0.0
    near_v_star_over_c = (~const_v_star_over_c) & (
        s_v_star_over_c
        <= NEAR_DEGENERATE_SERIES_FACTOR
        * np.maximum(1.0, sumsq_v_star_over_c)
    )
    const_x_star = (
        np.max(x_perm, axis=1) - np.min(x_perm, axis=1)
    ) == 0.0
    near_x_star = (~const_x_star) & (
        s_x_star
        <= NEAR_DEGENERATE_SERIES_FACTOR * np.maximum(1.0, sumsq_x_star)
    )
    const_v_star = (np.max(v_star, axis=1) - np.min(v_star, axis=1)) == 0.0
    near_v_star = (~const_v_star) & (
        s_v_star
        <= NEAR_DEGENERATE_SERIES_FACTOR * np.maximum(1.0, sumsq_v_star)
    )
    const_log_v_star = (
        np.max(log_v_star, axis=1) - np.min(log_v_star, axis=1)
    ) == 0.0
    sumsq_log_v_star = np.sum(log_v_star * log_v_star, axis=1)
    near_log_v_star = (~const_log_v_star) & (
        s_log_v_star
        <= NEAR_DEGENERATE_SERIES_FACTOR
        * np.maximum(1.0, sumsq_log_v_star)
    )
    const_e_star = (
        np.max(e_star, axis=1) - np.min(e_star, axis=1)
    ) == 0.0
    sumsq_e_star = np.sum(e_star * e_star, axis=1)
    near_e_star = (~const_e_star) & (
        s_e_star
        <= NEAR_DEGENERATE_SERIES_FACTOR * np.maximum(1.0, sumsq_e_star)
    )

    const_y = np.full(DRAW_COUNT, series_e2["y"]["constant"], dtype=bool)
    near_y = np.full(
        DRAW_COUNT, series_e2["y"]["numerically_near_degenerate"], dtype=bool
    )
    const_p = series_e2["P"]["constant"]
    near_p = series_e2["P"]["numerically_near_degenerate"]
    const_log_p = series_e2["log_P"]["constant"]
    near_log_p = series_e2["log_P"]["numerically_near_degenerate"]
    const_p_over_c = series_e2["P_over_C"]["constant"]
    near_p_over_c = series_e2["P_over_C"]["numerically_near_degenerate"]
    sumsq_log_v = np.sum(log_v * log_v)
    sumsq_v = float(np.sum(v * v))
    s_v_obs = series_e2["V"]["centered_sum_of_squares"]
    s_log_v_obs = series_e2["log_V"]["centered_sum_of_squares"]
    s_p_over_c = series_e2["P_over_C"]["centered_sum_of_squares"]
    s_v_over_c = series_e2["V_over_C"]["centered_sum_of_squares"]
    sumsq_p_over_c = series_e2["P_over_C"]["sum_squares"]
    sumsq_v_over_c = series_e2["V_over_C"]["sum_squares"]

    near_corr_raw_level = (
        near_p
        | near_v_star
        | (
            s_p * s_v_star
            <= NEAR_DEGENERATE_CORRELATION_FACTOR
            * np.maximum(1.0, sumsq_p * sumsq_v_star)
        )
    )
    near_corr_raw_log = (
        near_log_p
        | near_log_v_star
        | (
            s_log_p * s_log_v_star
            <= NEAR_DEGENERATE_CORRELATION_FACTOR
            * np.maximum(1.0, sumsq_log_p * sumsq_log_v_star)
        )
    )
    near_corr_adjusted_level = (
        near_p_over_c
        | near_v_star_over_c
        | (
            s_p_over_c * s_v_star_over_c
            <= NEAR_DEGENERATE_CORRELATION_FACTOR
            * np.maximum(1.0, sumsq_p_over_c * sumsq_v_star_over_c)
        )
    )
    near_corr_adjusted_log = (
        near_x_star
        | near_y
        | (
            s_x_star * s_y_const
            <= NEAR_DEGENERATE_CORRELATION_FACTOR
            * np.maximum(1.0, sumsq_x_star * sumsq_y)
        )
    )

    flags_draw_summary = {
        "draw_count": DRAW_COUNT,
        "constant_series_draw_counts": {
            "P": DRAW_COUNT if const_p else 0,
            "V_star": int(np.sum(const_v_star)),
            "log_P": DRAW_COUNT if const_log_p else 0,
            "log_V_star": int(np.sum(const_log_v_star)),
            "P_over_C": DRAW_COUNT if const_p_over_c else 0,
            "V_star_over_C": int(np.sum(const_v_star_over_c)),
            "x_star": int(np.sum(const_x_star)),
            "y": int(np.sum(const_y)),
            "e_star": int(np.sum(const_e_star)),
        },
        "near_degenerate_series_draw_counts": {
            "P": DRAW_COUNT if near_p else 0,
            "V_star": int(np.sum(near_v_star)),
            "log_P": DRAW_COUNT if near_log_p else 0,
            "log_V_star": int(np.sum(near_log_v_star)),
            "P_over_C": DRAW_COUNT if near_p_over_c else 0,
            "V_star_over_C": int(np.sum(near_v_star_over_c)),
            "x_star": int(np.sum(near_x_star)),
            "y": int(np.sum(near_y)),
            "e_star": int(np.sum(near_e_star)),
        },
        "near_degenerate_correlation_draw_counts": {
            "raw_level": int(np.sum(near_corr_raw_level)),
            "raw_log": int(np.sum(near_corr_raw_log)),
            "adjusted_level": int(np.sum(near_corr_adjusted_level)),
            "adjusted_log": int(np.sum(near_corr_adjusted_log)),
        },
    }

    return {
        "sample": sample_name,
        "cost_convention": cost_name,
        "seed": SEED_A,
        "generator": GENERATOR_NAME,
        "draw_count": DRAW_COUNT,
        "draw_metadata": draw_meta,
        "draw_usage": "same per-sample draw array for C0, C_tax and C_imp",
        "null_score_digests": {
            "D_star": _float_array_digest(d_star),
            "raw_level_correlation": _float_array_digest(rho_raw_level),
            "raw_log_correlation": _float_array_digest(rho_raw_log),
            "adjusted_level_correlation": _float_array_digest(
                rho_adjusted_level
            ),
            "adjusted_log_correlation": _float_array_digest(
                rho_adjusted_log
            ),
        },
        "primary_D_test": d_summary,
        "statistics": statistics,
        "raw_survival": raw_survival,
        "k6_expectation_identity": k6_identity,
        "k6_rank_equivalence": rank_equivalence,
        "k2_draw_summary": k2_draw_summary,
        "flags_draw_summary": flags_draw_summary,
    }


def _derive_reduced_draws(full_draws: np.ndarray, omitted_local_position: int) -> np.ndarray:
    draws = np.asarray(full_draws, dtype=np.int64)
    draw_count, n = draws.shape
    if n <= 1:
        raise ValueError("cannot omit the only output")
    mask = draws == omitted_local_position
    if not np.all(np.sum(mask, axis=1) == 1):
        raise ValueError("each draw must be a permutation")
    order = np.argsort(mask, axis=1, kind="stable")
    remaining_values = np.take_along_axis(draws, order[:, : n - 1], axis=1)
    reduced = remaining_values - (remaining_values > omitted_local_position)
    return reduced.astype(np.int64, copy=False)


def _control_a_reduced_block(
    idx_sub: np.ndarray,
    sample_name: str,
    cost_name: str,
    c_vec: np.ndarray,
    p_all: np.ndarray,
    v_all: np.ndarray,
    reduced_draws: np.ndarray,
    e2_sub: dict[str, Any],
) -> dict[str, Any]:
    idx_sub = np.asarray(idx_sub, dtype=int)
    n = int(idx_sub.size)
    if not e2_sub["availability"]["all_scored_denominators_positive"]:
        return _undefined_control_a_reduced_block(
            sample_name, cost_name, n, e2_sub
        )
    p = p_all[idx_sub]
    v = v_all[idx_sub]
    c = c_vec[idx_sub]
    if reduced_draws.shape != (DRAW_COUNT, n):
        raise ValueError(
            f"reduced control A draws shape {reduced_draws.shape} does not match {n}"
        )
    x = np.log(v / c)
    y = np.log(p / c)
    log_p = np.log(p)
    x_perm = x[reduced_draws]
    v_star = c[np.newaxis, :] * np.exp(x_perm)
    context = f"control_a_loo sample={sample_name} cost={cost_name}"
    if not np.all(np.isfinite(v_star)) or np.any(v_star <= 0.0):
        bad_rows = np.flatnonzero(
            (~np.all(np.isfinite(v_star), axis=1)) | (np.min(v_star, axis=1) <= 0.0)
        )
        first = int(bad_rows[0]) if bad_rows.size else -1
        raise RuntimeError(
            f"control A primary score undefined ({context}) at draw index {first}"
        )

    centered_p = _center(p)
    centered_log_p = _center(log_p)
    centered_y = _center(y)
    s_p = float(np.sum(centered_p * centered_p))
    s_log_p = float(np.sum(centered_log_p * centered_log_p))

    centered_v_star = _center(v_star)
    s_v_star = np.sum(centered_v_star * centered_v_star, axis=1)
    b_pv = centered_v_star @ centered_p
    rho_raw_level = np.full(DRAW_COUNT, np.nan, dtype=float)
    mask = (s_p * s_v_star) > 0.0
    rho_raw_level[mask] = b_pv[mask] / np.sqrt(s_p * s_v_star[mask])
    if not np.all(np.isfinite(rho_raw_level)):
        bad = int(np.flatnonzero(~np.isfinite(rho_raw_level))[0])
        raise RuntimeError(
            f"control A raw level correlation undefined ({context}) at draw index {bad}"
        )

    log_v_star = np.log(v_star)
    centered_log_v_star = _center(log_v_star)
    s_log_v_star = np.sum(centered_log_v_star * centered_log_v_star, axis=1)
    b_log_pv = centered_log_v_star @ centered_log_p
    rho_raw_log = np.full(DRAW_COUNT, np.nan, dtype=float)
    mask = (s_log_p * s_log_v_star) > 0.0
    rho_raw_log[mask] = b_log_pv[mask] / np.sqrt(s_log_p * s_log_v_star[mask])
    if not np.all(np.isfinite(rho_raw_log)):
        bad = int(np.flatnonzero(~np.isfinite(rho_raw_log))[0])
        raise RuntimeError(
            f"control A raw log correlation undefined ({context}) at draw index {bad}"
        )

    e_star = y[np.newaxis, :] - x_perm
    centered_e_star = _center(e_star)
    s_e_star = np.sum(centered_e_star * centered_e_star, axis=1)
    d_star = np.sqrt(s_e_star / float(n))
    _check_finite(d_star, "control_a_loo_D_star", context)

    observed = e2_sub["correlations"]
    observed_d = e2_sub["dispersion"]["D"]
    d_summary = _summarize_null(observed_d, d_star, True)
    level_summary = _summarize_null(
        observed["raw_level"]["value"], rho_raw_level, False
    )
    log_summary = _summarize_null(
        observed["raw_log"]["value"], rho_raw_log, False
    )
    raw_survival = _raw_survival_block(
        observed["raw_level"]["value"],
        level_summary,
        observed["raw_log"]["value"],
        log_summary,
    )
    p_a = float(d_summary["p_value"])
    return {
        "sample": sample_name,
        "cost_convention": cost_name,
        "sample_size": n,
        "D_test": d_summary,
        "statistics": {
            "raw_level_correlation": level_summary,
            "raw_log_correlation": log_summary,
        },
        "raw_survival": raw_survival,
        "classification": {
            "p_A": p_a,
            "p_A_le_0_05": bool(p_a <= SIGNIFICANCE_LEVEL),
            "survives_A_raw_level": bool(
                raw_survival["raw_level"]["survives_A_raw_level"]
            ),
            "survives_A_raw_log": bool(
                raw_survival["raw_log"]["survives_A_raw_log"]
            ),
            "raw_survives_A": bool(raw_survival["raw_survives_A"]),
        },
    }


def _sd_log_rows(log_matrix: np.ndarray, idx: np.ndarray) -> np.ndarray:
    sub = log_matrix[:, idx]
    centered = _center(sub)
    return np.sqrt(np.sum(centered * centered, axis=1) / float(idx.size))


def _sd_vector(values: np.ndarray) -> float:
    arr = np.asarray(values, dtype=float)
    centered = arr - float(np.mean(arr))
    return math.sqrt(float(np.sum(centered * centered)) / float(arr.size))


def _h_rows_single(ratio_vector: np.ndarray, idx: np.ndarray) -> float:
    sub = ratio_vector[idx]
    return float(math.log(float(np.max(sub)) / float(np.min(sub))))


def _h_rows_batch(ratio_matrix: np.ndarray, idx: np.ndarray) -> np.ndarray:
    sub = ratio_matrix[:, idx]
    return np.log(np.max(sub, axis=1) / np.min(sub, axis=1))


def _generate_control_a_draws(
    sample_indices: dict[str, np.ndarray],
) -> dict[str, np.ndarray]:
    rng = np.random.Generator(np.random.PCG64(SEED_A))
    draws: dict[str, np.ndarray] = {}
    for sample_name in SAMPLE_NAMES:
        n = int(sample_indices[sample_name].size)
        arr = np.empty((DRAW_COUNT, n), dtype=np.int64)
        for draw_index in range(DRAW_COUNT):
            arr[draw_index] = np.asarray(rng.permutation(n), dtype=np.int64)
        draws[sample_name] = arr
    return draws


def _generate_control_b_draws(
    strata: np.ndarray,
) -> dict[str, np.ndarray]:
    rng = np.random.Generator(np.random.PCG64(SEED_B))
    n_suppliers = int(strata.size)
    groups: list[np.ndarray] = []
    for stratum_id in sorted(int(value) for value in np.unique(strata)):
        groups.append(
            np.asarray(np.flatnonzero(strata == stratum_id), dtype=np.int64)
        )
    within = np.empty((DRAW_COUNT, n_suppliers), dtype=np.int64)
    for draw_index in range(DRAW_COUNT):
        sigma = np.arange(n_suppliers, dtype=np.int64)
        for group in groups:
            perm = np.asarray(rng.permutation(int(group.size)), dtype=np.int64)
            sigma[group] = group[perm]
        within[draw_index] = sigma
    unrestricted = np.empty((DRAW_COUNT, n_suppliers), dtype=np.int64)
    for draw_index in range(DRAW_COUNT):
        unrestricted[draw_index] = np.asarray(
            rng.permutation(n_suppliers), dtype=np.int64
        )
    return {
        "within_stratum_primary": within,
        "unrestricted_74": unrestricted,
    }


def _control_b_unavailable_observations(
    codes: tuple[str, ...],
    p_all: np.ndarray,
    ell: np.ndarray,
) -> list[dict[str, Any]]:
    observations: list[dict[str, Any]] = []
    p_values = np.asarray(p_all, dtype=float)
    ell_values = np.asarray(ell, dtype=float)
    invalid_p = np.zeros(p_values.size, dtype=bool)
    for index in range(p_values.size):
        value = float(p_values[index])
        if math.isfinite(value) and value > 0.0:
            continue
        invalid_p[index] = True
        code = codes[index]
        observations.append(
            {
                "denominator": "P",
                "product": code,
                "cpa": code,
                "product_index": int(index),
                "sample": "all_suppliers",
                "cost_convention": "not_cost_dependent",
                "value": value if math.isfinite(value) else None,
                "reason": "nonpositive" if math.isfinite(value) else "nonfinite",
            }
        )
    for index in range(ell_values.size):
        if invalid_p[index]:
            continue
        value = float(ell_values[index])
        if math.isfinite(value) and value > 0.0:
            continue
        code = codes[index]
        observations.append(
            {
                "denominator": "ell",
                "product": code,
                "cpa": code,
                "product_index": int(index),
                "sample": "all_suppliers",
                "cost_convention": "not_cost_dependent",
                "value": value if math.isfinite(value) else None,
                "reason": "nonpositive" if math.isfinite(value) else "nonfinite",
            }
        )
    return observations


def _undefined_control_b_block(
    sample_name: str,
    family: str,
    matrix_name: str,
    n_scored: int,
    reason: str,
) -> dict[str, Any]:
    return {
        "sample": sample_name,
        "draw_family": family,
        "matrix": matrix_name,
        "matrix_label": MATRIX_LABELS[matrix_name],
        "n_scored": int(n_scored),
        "defined": False,
        "reason": reason,
        "D": _undefined_null_summary(reason, True),
        "H": {
            "definition": "H(Mb, M1) = log(max_i((Mb)_i/(M1)_i) / min_i((Mb)_i/(M1)_i)) on scored rows, reference c = 1",
            **_undefined_null_summary(reason, False),
        },
        "dispersion_change_from_I": {
            "definition": "observed D_obs(M) - D_obs(I) and shuffled D_b(M) - D_b(I)",
            **_undefined_null_summary(reason, False),
        },
        "null_digests": {
            "D": None,
            "H": None,
            "dispersion_change_from_I": None,
        },
        "direct_dispersion": {
            **_undefined_null_summary(reason, False),
            "null_digest": None,
        },
    }


def _undefined_control_b_panel(
    codes: tuple[str, ...],
    sample_indices: dict[str, np.ndarray],
    draws_b_meta: dict[str, dict[str, Any]],
    loo_panel: dict[str, Any],
    observations: list[dict[str, Any]],
) -> dict[str, Any]:
    reason = _unavailable_reason(observations)
    n_suppliers = len(codes)
    matrices = {
        "G": {"label": MATRIX_LABELS["G"], "shape": [n_suppliers, n_suppliers]},
        "I": {"label": MATRIX_LABELS["I"], "shape": [n_suppliers, n_suppliers]},
        "I_plus_A_T": {
            "label": MATRIX_LABELS["I_plus_A_T"],
            "shape": [n_suppliers, n_suppliers],
        },
    }
    panel_samples: dict[str, Any] = {}
    for sample_name in SAMPLE_NAMES:
        full_idx = np.asarray(sample_indices[sample_name], dtype=int)
        sample_block: dict[str, Any] = {}
        for family in DRAW_FAMILIES:
            family_block = {
                matrix_name: _undefined_control_b_block(
                    sample_name,
                    family,
                    matrix_name,
                    int(full_idx.size),
                    reason,
                )
                for matrix_name in MATRIX_NAMES
            }
            family_block["direct_dispersion"] = {
                **_undefined_null_summary(reason, False),
                "null_digest": None,
            }
            sample_block[family] = family_block
        sample_block["classification"] = {
            "p_B": None,
            "p_B_le_0_05": None,
            "B_unusual": None,
            "D_obs_G": None,
            "unrestricted_D_median": None,
            "unrestricted_same_direction": None,
            "trigger": None,
            "defined": False,
            "reason": reason,
        }
        panel_samples[sample_name] = sample_block

    for sample_name in SAMPLE_NAMES:
        omissions = loo_panel["samples"][sample_name]["omissions"]
        for cpa, omission in omissions.items():
            omission["control_b"] = {
                family: {
                    "defined": False,
                    "reason": reason,
                    "direct_dispersion": {
                        "observed": None,
                        "null_median": None,
                        "quantiles": {
                            "2.5": None,
                            "50": None,
                            "97.5": None,
                        },
                    },
                    **{
                        matrix_name: {
                            "defined": False,
                            "reason": reason,
                            "D": _compact_D_summary(
                                _undefined_null_summary(reason, True)
                            ),
                        }
                        for matrix_name in MATRIX_NAMES
                    },
                }
                for family in DRAW_FAMILIES
            }
            omission["control_b_classification"] = {
                "p_B": None,
                "p_B_le_0_05": None,
                "D_obs_G": None,
                "unrestricted_D_median": None,
                "unrestricted_same_direction": None,
                "trigger": None,
                "defined": False,
                "reason": reason,
            }

    return {
        "seed": SEED_B,
        "generator": GENERATOR_NAME,
        "draw_count": DRAW_COUNT,
        "draw_metadata": draws_b_meta,
        "draw_families": list(DRAW_FAMILIES),
        "matrices": matrices,
        "definitions": {
            "D_b": "sd(log(M b)) over scored rows with population denominator n_scored",
            "observed_D": "sd(log(M ell)) over scored rows",
            "direct_dispersion": "sd(log b) over all 74 supplier positions; observed sd(log ell) over all 74 suppliers",
            "H": "H(Mb,M1) = log(max_i((Mb)_i/(M1)_i)/min_i((Mb)_i/(M1)_i)) on scored rows with c = 1",
            "dispersion_change_from_I": "observed D_obs(M)-D_obs(I); shuffled D_b(M)-D_b(I)",
            "same_draws": "same draw array used for G, I and I + A^T",
        },
        "direct_dispersion_observed": {
            "value": None,
            "definition": "sd(log ell) over all 74 supplier positions",
            "series": _undefined_series_summary(n_suppliers, reason),
            "defined": False,
            "reason": reason,
        },
        "samples": panel_samples,
        "defined": False,
        "reason": reason,
        "unavailable_observations": observations,
    }


def _build_control_b(
    codes: tuple[str, ...],
    sample_indices: dict[str, np.ndarray],
    ell: np.ndarray,
    g_matrix: np.ndarray,
    a_matrix: np.ndarray,
    draws_b: dict[str, np.ndarray],
    draws_b_meta: dict[str, dict[str, Any]],
    loo_panel: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    n_suppliers = int(ell.size)
    if not np.all(np.isfinite(ell)) or np.any(ell <= 0.0):
        raise RuntimeError("ell has nonpositive or non-finite entries in control B")
    log_ell = np.log(ell)
    direct_obs = _sd_vector(log_ell)
    direct_series = _series_summary(log_ell)

    matrices = {
        "G": np.asarray(g_matrix, dtype=float),
        "I": np.eye(n_suppliers, dtype=float),
        "I_plus_A_T": np.eye(n_suppliers, dtype=float)
        + np.asarray(a_matrix, dtype=float).T,
    }
    ones = np.ones(n_suppliers, dtype=float)
    observed_by_matrix: dict[str, dict[str, Any]] = {}
    for matrix_name in MATRIX_NAMES:
        matrix = matrices[matrix_name]
        m_one = matrix @ ones
        if not np.all(np.isfinite(m_one)) or np.any(m_one <= 0.0):
            raise RuntimeError(
                f"control B W/M1 row sum nonpositive for matrix {matrix_name}"
            )
        u_obs = matrix @ ell
        if not np.all(np.isfinite(u_obs)) or np.any(u_obs <= 0.0):
            raise RuntimeError(
                f"control B observed M ell nonpositive for matrix {matrix_name}"
            )
        ratio_obs = u_obs / m_one
        if not np.all(np.isfinite(ratio_obs)) or np.any(ratio_obs <= 0.0):
            raise RuntimeError(
                f"control B observed ratio nonpositive for matrix {matrix_name}"
            )
        observed_by_matrix[matrix_name] = {
            "log_u": np.log(u_obs),
            "ratio": ratio_obs,
            "m_one": m_one,
        }

    panel_samples: dict[str, Any] = {}
    for sample_name in SAMPLE_NAMES:
        panel_samples[sample_name] = {}
    for family in DRAW_FAMILIES:
        for sample_name in SAMPLE_NAMES:
            panel_samples[sample_name][family] = {}

    full_dstar_arrays: dict[tuple[str, str, str], np.ndarray] = {}
    direct_disp_arrays: dict[str, np.ndarray] = {}

    for family in DRAW_FAMILIES:
        sigma = draws_b[family]
        if sigma.shape != (DRAW_COUNT, n_suppliers):
            raise ValueError(f"control B draw shape mismatch for {family}")
        b = ell[sigma]
        if not np.all(np.isfinite(b)) or np.any(b <= 0.0):
            raise RuntimeError(f"control B permutation values nonpositive in {family}")
        log_b = np.log(b)
        direct_draw = np.sqrt(
            np.sum(_center(log_b) ** 2, axis=1) / float(n_suppliers)
        )
        _check_finite(direct_draw, "control_b_direct_dispersion", family)
        direct_disp_arrays[family] = direct_draw
        direct_summary = _summarize_null(direct_obs, direct_draw, False)
        direct_digest = _float_array_digest(direct_draw)
        family_direct_dispersion = {
            **direct_summary,
            "null_digest": direct_digest,
        }

        log_matrices: dict[str, np.ndarray] = {}
        ratio_matrices: dict[str, np.ndarray] = {}
        for matrix_name in MATRIX_NAMES:
            matrix = matrices[matrix_name]
            mb = b @ matrix.T
            context = f"control_b family={family} matrix={matrix_name}"
            if not np.all(np.isfinite(mb)) or np.any(mb <= 0.0):
                bad_rows = np.flatnonzero(
                    (~np.all(np.isfinite(mb), axis=1)) | (np.min(mb, axis=1) <= 0.0)
                )
                first = int(bad_rows[0]) if bad_rows.size else -1
                raise RuntimeError(
                    f"control B primary score undefined ({context}) at draw index {first}: "
                    f"min Mb={float(np.min(mb))}"
                )
            log_matrices[matrix_name] = np.log(mb)
            ratio_matrices[matrix_name] = (
                mb / observed_by_matrix[matrix_name]["m_one"][np.newaxis, :]
            )

        for sample_name in SAMPLE_NAMES:
            full_idx = np.asarray(sample_indices[sample_name], dtype=int)
            sample_size = int(full_idx.size)
            contexts: list[tuple[str | None, np.ndarray]] = [
                (None, full_idx)
            ]
            for local_position in range(sample_size):
                cpa = codes[int(full_idx[local_position])]
                remaining = np.delete(full_idx, local_position)
                contexts.append((cpa, remaining))

            for omitted_cpa, idx in contexts:
                context_d: dict[str, np.ndarray] = {}
                context_obs_d: dict[str, float] = {}
                context_h: dict[str, np.ndarray] = {}
                context_obs_h: dict[str, float] = {}
                for matrix_name in MATRIX_NAMES:
                    obs_log = observed_by_matrix[matrix_name]["log_u"]
                    d_obs = _sd_vector(obs_log[idx])
                    d_draw = _sd_log_rows(log_matrices[matrix_name], idx)
                    _check_finite(
                        d_draw,
                        "control_b_D_b",
                        f"family={family} sample={sample_name} matrix={matrix_name} omitted={omitted_cpa}",
                    )
                    h_obs = _h_rows_single(
                        observed_by_matrix[matrix_name]["ratio"], idx
                    )
                    h_draw = _h_rows_batch(ratio_matrices[matrix_name], idx)
                    _check_finite(
                        h_draw,
                        "control_b_H",
                        f"family={family} sample={sample_name} matrix={matrix_name} omitted={omitted_cpa}",
                    )
                    context_d[matrix_name] = d_draw
                    context_obs_d[matrix_name] = d_obs
                    context_h[matrix_name] = h_draw
                    context_obs_h[matrix_name] = h_obs
                    if omitted_cpa is None:
                        full_dstar_arrays[
                            (sample_name, family, matrix_name)
                        ] = d_draw

                for matrix_name in MATRIX_NAMES:
                    d_summary = _summarize_null(
                        context_obs_d[matrix_name], context_d[matrix_name], True
                    )
                    h_summary = _summarize_null(
                        context_obs_h[matrix_name], context_h[matrix_name], False
                    )
                    change_obs = (
                        context_obs_d[matrix_name] - context_obs_d["I"]
                    )
                    change_draw = (
                        context_d[matrix_name] - context_d["I"]
                    )
                    change_summary = _summarize_null(
                        change_obs, change_draw, False
                    )
                    block: dict[str, Any] = {
                        "sample": sample_name,
                        "draw_family": family,
                        "matrix": matrix_name,
                        "matrix_label": MATRIX_LABELS[matrix_name],
                        "n_scored": int(idx.size),
                        "D": d_summary,
                        "H": {
                            "definition": "H(Mb, M1) = log(max_i((Mb)_i/(M1)_i) / min_i((Mb)_i/(M1)_i)) on scored rows, reference c = 1",
                            **h_summary,
                        },
                        "dispersion_change_from_I": {
                            "definition": "observed D_obs(M) - D_obs(I) and shuffled D_b(M) - D_b(I)",
                            **change_summary,
                        },
                    }
                    if omitted_cpa is None:
                        block["null_digests"] = {
                            "D": _float_array_digest(
                                context_d[matrix_name]
                            ),
                            "H": _float_array_digest(
                                context_h[matrix_name]
                            ),
                            "dispersion_change_from_I": _float_array_digest(
                                change_draw
                            ),
                        }
                        block["direct_dispersion"] = {
                            **direct_summary,
                            "null_digest": direct_digest,
                        }
                        if sample_name == "primary_21":
                            block["membership_codes"] = [
                                codes[int(i)] for i in idx
                            ]
                        panel_samples[sample_name][family][matrix_name] = block
                        panel_samples[sample_name][family][
                            "direct_dispersion"
                        ] = family_direct_dispersion
                    else:
                        if sample_name not in panel_samples:
                            raise RuntimeError("missing panel sample")
                        omission = loo_panel["samples"][sample_name][
                            "omissions"
                        ][omitted_cpa]
                        family_block = omission["control_b"].setdefault(
                            family, {}
                        )
                        if "direct_dispersion" not in family_block:
                            family_block["direct_dispersion"] = {
                                "observed": float(direct_summary["observed"]),
                                "null_median": float(
                                    direct_summary["null_median"]
                                ),
                                "quantiles": {
                                    key: float(value)
                                    for key, value in direct_summary[
                                        "quantiles"
                                    ].items()
                                },
                            }
                        family_block[matrix_name] = {
                            "D": _compact_D_summary(d_summary),
                        }

    for sample_name in SAMPLE_NAMES:
        panel = panel_samples[sample_name]
        p_b = float(
            panel["within_stratum_primary"]["G"]["D"]["p_value"]
        )
        d_obs_g = float(
            panel["within_stratum_primary"]["G"]["D"]["observed"]
        )
        unrestricted_median = float(
            panel["unrestricted_74"]["G"]["D"]["null_median"]
        )
        same_direction = bool(d_obs_g < unrestricted_median)
        panel["classification"] = {
            "p_B": p_b,
            "p_B_le_0_05": bool(p_b <= SIGNIFICANCE_LEVEL),
            "B_unusual": bool(p_b <= SIGNIFICANCE_LEVEL),
            "D_obs_G": d_obs_g,
            "unrestricted_D_median": unrestricted_median,
            "unrestricted_same_direction": same_direction,
            "trigger": bool(
                p_b <= SIGNIFICANCE_LEVEL and same_direction
            ),
        }

        for cpa, omission in loo_panel["samples"][sample_name][
            "omissions"
        ].items():
            cb = omission["control_b"]
            p_b_om = float(
                cb["within_stratum_primary"]["G"]["D"]["p_value"]
            )
            d_obs_om = float(
                cb["within_stratum_primary"]["G"]["D"]["observed"]
            )
            med_unres_om = float(
                cb["unrestricted_74"]["G"]["D"]["null_median"]
            )
            same_dir_om = bool(d_obs_om < med_unres_om)
            omission["control_b_classification"] = {
                "p_B": p_b_om,
                "p_B_le_0_05": bool(p_b_om <= SIGNIFICANCE_LEVEL),
                "D_obs_G": d_obs_om,
                "unrestricted_D_median": med_unres_om,
                "unrestricted_same_direction": same_dir_om,
                "trigger": bool(
                    p_b_om <= SIGNIFICANCE_LEVEL and same_dir_om
                ),
            }

    control_b_panel: dict[str, Any] = {
        "seed": SEED_B,
        "generator": GENERATOR_NAME,
        "draw_count": DRAW_COUNT,
        "draw_metadata": draws_b_meta,
        "draw_families": list(DRAW_FAMILIES),
        "matrices": {
            name: {
                "label": MATRIX_LABELS[name],
                "shape": [int(matrices[name].shape[0]), int(matrices[name].shape[1])],
            }
            for name in MATRIX_NAMES
        },
        "definitions": {
            "D_b": "sd(log(M b)) over scored rows with population denominator n_scored",
            "observed_D": "sd(log(M ell)) over scored rows",
            "direct_dispersion": "sd(log b) over all 74 supplier positions; observed sd(log ell) over all 74 suppliers",
            "H": "H(Mb,M1) = log(max_i((Mb)_i/(M1)_i)/min_i((Mb)_i/(M1)_i)) on scored rows with c = 1",
            "dispersion_change_from_I": "observed D_obs(M)-D_obs(I); shuffled D_b(M)-D_b(I)",
            "same_draws": "same draw array used for G, I and I + A^T",
        },
        "direct_dispersion_observed": {
            "value": direct_obs,
            "definition": "sd(log ell) over all 74 supplier positions",
            "series": direct_series,
        },
        "samples": panel_samples,
    }
    internal = {
        "full_dstar": full_dstar_arrays,
        "direct_disp": direct_disp_arrays,
    }
    return control_b_panel, internal


def _build_overlap_diagnostics(
    codes: tuple[str, ...],
    sample_indices: dict[str, np.ndarray],
    ell: np.ndarray,
    g_matrix: np.ndarray,
    a_matrix: np.ndarray,
) -> dict[str, Any]:
    n_suppliers = int(ell.size)
    matrices = {
        "G": np.asarray(g_matrix, dtype=float),
        "I": np.eye(n_suppliers, dtype=float),
        "I_plus_A_T": np.eye(n_suppliers, dtype=float)
        + np.asarray(a_matrix, dtype=float).T,
    }
    ones = np.ones(n_suppliers, dtype=float)
    row_sets = {
        "all_74": np.arange(n_suppliers, dtype=int),
        "primary_21": np.asarray(sample_indices["primary_21"], dtype=int),
        "all_eligible_74": np.asarray(
            sample_indices["all_eligible_74"], dtype=int
        ),
    }
    output: dict[str, Any] = {
        "definition": "W_ij = M_ij/(M1)_i with c = 1; row-stochastic; overlap(i,k) = sum_j min(W_ij,W_kj) over all 74 supplier columns; tau(W) = 1 - min_{i<k} overlap(i,k); least-overlapping pair tie-broken by smallest (i,k) supplier indices",
        "supplier_column_count": n_suppliers,
        "matrices": {},
    }
    edges = np.linspace(0.0, 1.0, 11)
    for matrix_name in MATRIX_NAMES:
        matrix = matrices[matrix_name]
        row_sums = matrix @ ones
        if not np.all(np.isfinite(row_sums)) or np.any(row_sums <= 0.0):
            raise RuntimeError(
                f"overlap row sum nonpositive for matrix {matrix_name}"
            )
        w = matrix / row_sums[:, np.newaxis]
        row_stochastic_error = float(np.max(np.abs(np.sum(w, axis=1) - 1.0)))
        matrix_block: dict[str, Any] = {
            "label": MATRIX_LABELS[matrix_name],
            "shape": [int(matrix.shape[0]), int(matrix.shape[1])],
            "row_stochastic_max_abs_row_sum_error": row_stochastic_error,
            "row_sets": {},
        }
        for row_set_name, row_indices in row_sets.items():
            row_indices = np.asarray(row_indices, dtype=int)
            overlaps: list[float] = []
            pair_indices: list[tuple[int, int]] = []
            for a_pos in range(row_indices.size):
                i = int(row_indices[a_pos])
                for b_pos in range(a_pos + 1, row_indices.size):
                    k = int(row_indices[b_pos])
                    value = float(np.sum(np.minimum(w[i], w[k])))
                    overlaps.append(value)
                    pair_indices.append((i, k))
            if not overlaps:
                raise RuntimeError("overlap row set has no unordered pairs")
            values_arr = np.asarray(overlaps, dtype=float)
            sorted_values = np.sort(values_arr)
            min_value = float(np.min(values_arr))
            best_pair = min(
                (pair for pair, value in zip(pair_indices, overlaps) if value == min_value),
                key=lambda pair: (pair[0], pair[1]),
            )
            best_overlap = float(
                overlaps[pair_indices.index(best_pair)]
            )
            counts, _ = np.histogram(values_arr, bins=edges)
            in_range = bool(np.all((values_arr >= 0.0) & (values_arr <= 1.0)))
            if not in_range:
                raise RuntimeError(
                    f"overlap outside [0,1] for matrix {matrix_name} row set {row_set_name}"
                )
            if int(np.sum(counts)) != int(values_arr.size):
                raise RuntimeError("overlap histogram does not cover all pairs")
            qs = _quantile_dict(values_arr)
            matrix_block["row_sets"][row_set_name] = {
                "row_set": row_set_name,
                "row_count": int(row_indices.size),
                "row_indices": [int(i) for i in row_indices],
                "row_codes": [codes[int(i)] for i in row_indices],
                "supplier_column_count": n_suppliers,
                "supplier_columns_retained": True,
                "pair_count": int(values_arr.size),
                "overlap_distribution_digest": _float_array_digest(
                    sorted_values
                ),
                "count": int(values_arr.size),
                "min": float(np.min(values_arr)),
                "max": float(np.max(values_arr)),
                "mean": float(np.mean(values_arr)),
                "quantiles": qs,
                "histogram": {
                    "bins": 10,
                    "range": [0.0, 1.0],
                    "bin_edges": [float(edge) for edge in edges],
                    "counts": [int(count) for count in counts],
                },
                "least_overlapping_pair": {
                    "index_a": int(best_pair[0]),
                    "index_b": int(best_pair[1]),
                    "cpa_a": codes[int(best_pair[0])],
                    "cpa_b": codes[int(best_pair[1])],
                    "overlap": best_overlap,
                },
                "tau": float(1.0 - float(np.min(values_arr))),
            }
        output["matrices"][matrix_name] = matrix_block
    return output


def _sample_and_strata_provenance(
    tables: Any,
    validation: dict[str, Any],
    codes: tuple[str, ...],
) -> dict[str, Any]:
    samples = validation["samples"]
    primary_codes = list(samples["primary_21"])
    all_codes = list(samples["all_eligible_74"])
    derived_primary = [code for code in codes if code in set(primary_codes)]
    if derived_primary != primary_codes:
        raise RuntimeError("primary_21 membership order does not match table order")
    if all_codes != list(codes):
        raise RuntimeError("all_eligible_74 membership does not match table order")
    assignments = list(tables.strata_assignments)
    validation_assignments = validation["strata"]["assignments"]
    if assignments != validation_assignments:
        raise RuntimeError("strata assignments differ between tables and validation report")
    strata_hash = _sha256_bytes(
        json.dumps(
            assignments, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    )
    return {
        "samples": {
            "primary_21": primary_codes,
            "all_eligible_74": all_codes,
            "primary_count": int(len(primary_codes)),
            "all_eligible_count": int(len(all_codes)),
            "primary_table_indices": [
                int(index) for index in np.flatnonzero(
                    np.isin(np.asarray(codes), np.asarray(primary_codes))
                )
            ],
            "all_eligible_table_indices": list(range(len(codes))),
            "exclusions_from_primary": samples["exclusions_from_primary"],
            "exclusion_count": int(samples["exclusion_count"]),
            "upstream_retained": bool(samples["upstream_retained"]),
            "upstream_retained_groups": list(samples["upstream_retained_groups"]),
        },
        "strata": {
            "share_formula": validation["strata"]["share_formula"],
            "rule": validation["strata"]["rule"],
            "tie_break": validation["strata"]["tie_break"],
            "method": validation["strata"]["method"],
            "stratum_sizes": list(validation["strata"]["stratum_sizes"]),
            "tie_count": int(validation["strata"]["tie_count"]),
            "assignment_count": int(validation["strata"]["assignment_count"]),
            "assignments": assignments,
            "assignments_sha256": strata_hash,
            "supplier_index_by_code": {
                code: int(index) for index, code in enumerate(codes)
            },
            "stratum_by_supplier_index": [
                int(value) for value in tables.strata
            ],
        },
    }


def _loo_classification_switches(
    loo_panel: dict[str, Any],
    control_a_panel: dict[str, Any],
    control_b_panel: dict[str, Any],
) -> dict[str, Any]:
    control_a_variables = (
        "p_A_le_0_05",
        "raw_survives_A",
        "survives_A_raw_level",
        "survives_A_raw_log",
    )
    control_b_variables = ("p_B_le_0_05", "trigger")

    def optional_bool(value: Any) -> bool | None:
        return None if value is None else bool(value)

    baseline_a: dict[str, dict[str, dict[str, bool | None]]] = {}
    for sample_name in SAMPLE_NAMES:
        baseline_a[sample_name] = {}
        for cost_name in COST_CONVENTIONS:
            panel = control_a_panel[sample_name][cost_name]
            p_a_raw = panel["primary_D_test"].get("p_value")
            p_a_le = (
                None
                if p_a_raw is None
                else bool(float(p_a_raw) <= SIGNIFICANCE_LEVEL)
            )
            raw = panel["raw_survival"]
            baseline_a[sample_name][cost_name] = {
                "p_A_le_0_05": p_a_le,
                "survives_A_raw_level": optional_bool(
                    raw["raw_level"].get("survives_A_raw_level")
                ),
                "survives_A_raw_log": optional_bool(
                    raw["raw_log"].get("survives_A_raw_log")
                ),
                "raw_survives_A": optional_bool(raw.get("raw_survives_A")),
            }
    baseline_b: dict[str, dict[str, bool | None]] = {}
    for sample_name in SAMPLE_NAMES:
        classification = control_b_panel["samples"][sample_name][
            "classification"
        ]
        baseline_b[sample_name] = {
            "p_B_le_0_05": optional_bool(
                classification.get("p_B_le_0_05")
            ),
            "trigger": optional_bool(classification.get("trigger")),
        }

    undefined_comparisons: list[dict[str, Any]] = []
    cost_switches: list[dict[str, Any]] = []
    for sample_name in SAMPLE_NAMES:
        for variable in control_a_variables:
            values = {
                cost_name: baseline_a[sample_name][cost_name][variable]
                for cost_name in COST_CONVENTIONS
            }
            if any(value is None for value in values.values()):
                undefined_comparisons.append(
                    {
                        "sample": sample_name,
                        "variable": variable,
                        "classification_group": "control_a",
                        "values_by_cost": values,
                        "reason": "classification boolean undefined for at least one cost convention due to unavailable denominator",
                    }
                )
                continue
            if len(set(values.values())) > 1:
                cost_switches.append(
                    {
                        "sample": sample_name,
                        "variable": variable,
                        "classification_group": "control_a",
                        "values_by_cost": values,
                        "baseline_cost_values": values,
                        "switches_across_costs": True,
                    }
                )

    omission_switches: list[dict[str, Any]] = []
    for sample_name in SAMPLE_NAMES:
        omissions = loo_panel["samples"][sample_name]["omissions"]
        for cpa in sorted(
            omissions,
            key=lambda code: int(omissions[code]["sample_index_table"]),
        ):
            omission = omissions[cpa]
            for cost_name in COST_CONVENTIONS:
                current = omission["control_a"][cost_name]
                base = baseline_a[sample_name][cost_name]
                for variable in control_a_variables:
                    current_value = optional_bool(current.get(variable))
                    base_value = base[variable]
                    if current_value is None or base_value is None:
                        undefined_comparisons.append(
                            {
                                "sample": sample_name,
                                "cost_convention": cost_name,
                                "omitted_cpa": cpa,
                                "variable": variable,
                                "baseline_value": base_value,
                                "omitted_value": current_value,
                                "classification_group": "control_a",
                                "reason": "classification boolean undefined due to unavailable denominator",
                            }
                        )
                        continue
                    if current_value != base_value:
                        omission_switches.append(
                            {
                                "sample": sample_name,
                                "cost_convention": cost_name,
                                "omitted_cpa": cpa,
                                "variable": variable,
                                "baseline_value": bool(base_value),
                                "omitted_value": bool(current_value),
                                "classification_group": "control_a",
                            }
                        )
            cb_current = omission["control_b_classification"]
            cb_base = baseline_b[sample_name]
            for variable in control_b_variables:
                current_value = optional_bool(cb_current.get(variable))
                base_value = cb_base[variable]
                if current_value is None or base_value is None:
                    undefined_comparisons.append(
                        {
                            "sample": sample_name,
                            "cost_convention": "not_cost_dependent",
                            "omitted_cpa": cpa,
                            "variable": variable,
                            "baseline_value": base_value,
                            "omitted_value": current_value,
                            "classification_group": "control_b",
                            "reason": "classification boolean undefined due to unavailable denominator",
                        }
                    )
                    continue
                if current_value != base_value:
                    omission_switches.append(
                        {
                            "sample": sample_name,
                            "cost_convention": "not_cost_dependent",
                            "omitted_cpa": cpa,
                            "variable": variable,
                            "baseline_value": bool(base_value),
                            "omitted_value": bool(current_value),
                            "classification_group": "control_b",
                        }
                    )

    influential = sorted(
        {item["omitted_cpa"] for item in omission_switches}
    )
    changing_variables = sorted(
        {item["variable"] for item in cost_switches}
        | {item["variable"] for item in omission_switches}
    )
    switching = bool(cost_switches or omission_switches)
    result = {
        "baseline_control_a": baseline_a,
        "baseline_control_b": baseline_b,
        "control_a_variables": list(control_a_variables),
        "control_b_variables": list(control_b_variables),
        "cost_convention_switches": cost_switches,
        "omission_switches": omission_switches,
        "influential_omissions": influential,
        "changing_variables": changing_variables,
        "any_switch": switching,
        "cost_convention_switch_exists": bool(cost_switches),
        "omission_switch_exists": bool(omission_switches),
    }
    if undefined_comparisons:
        result["undefined_comparisons"] = undefined_comparisons
        result["comparisons_undefined"] = True
    return result


def _summarize_loo(
    loo_panel: dict[str, Any],
    switch_info: dict[str, Any],
) -> dict[str, Any]:
    def value_range(values: list[Any]) -> dict[str, Any]:
        defined = [float(value) for value in values if value is not None]
        if len(defined) == len(values) and defined:
            return {"min": float(min(defined)), "max": float(max(defined))}
        if not defined:
            return {
                "min": None,
                "max": None,
                "defined": False,
                "reason": "all entries undefined due to unavailable denominator",
            }
        return {
            "min": float(min(defined)),
            "max": float(max(defined)),
            "defined": False,
            "defined_count": len(defined),
            "total_count": len(values),
            "reason": "some entries undefined due to unavailable denominator",
        }

    per_sample: dict[str, Any] = {}
    for sample_name in SAMPLE_NAMES:
        omissions = loo_panel["samples"][sample_name]["omissions"]
        sample_switch_items = [
            item
            for item in switch_info["omission_switches"]
            if item["sample"] == sample_name
        ]
        control_a_ranges: dict[str, Any] = {}
        for cost_name in COST_CONVENTIONS:
            entries = [
                omission["control_a"][cost_name]
                for omission in omissions.values()
            ]
            p_values = [entry["p_A"] for entry in entries]
            d_values = [
                entry["D"]["observed"] for entry in entries
            ]
            flip_map: dict[str, list[str]] = {}
            for variable in switch_info["control_a_variables"]:
                flips = sorted(
                    {
                        item["omitted_cpa"]
                        for item in sample_switch_items
                        if item["classification_group"] == "control_a"
                        and item["cost_convention"] == cost_name
                        and item["variable"] == variable
                    }
                )
                flip_map[variable] = flips
            control_a_ranges[cost_name] = {
                "p_A": value_range(p_values),
                "D_observed": value_range(d_values),
                "flips_by_variable": flip_map,
                "switch_count": int(
                    sum(1 for item in sample_switch_items
                        if item["classification_group"] == "control_a"
                        and item["cost_convention"] == cost_name)
                ),
            }
        control_b_ranges: dict[str, Any] = {}
        for family in DRAW_FAMILIES:
            control_b_ranges[family] = {}
            for matrix_name in MATRIX_NAMES:
                entries = [
                    omission["control_b"][family][matrix_name]
                    for omission in omissions.values()
                ]
                d_observed = [entry["D"]["observed"] for entry in entries]
                p_values = [entry["D"]["p_value"] for entry in entries]
                close_fractions = [entry["D"]["close_fraction"] for entry in entries]
                control_b_ranges[family][matrix_name] = {
                    "D_observed": value_range(d_observed),
                    "p_value": value_range(p_values),
                    "close_fraction": value_range(close_fractions),
                }
        b_flips: dict[str, list[str]] = {}
        for variable in switch_info["control_b_variables"]:
            b_flips[variable] = sorted(
                {
                    item["omitted_cpa"]
                    for item in sample_switch_items
                    if item["classification_group"] == "control_b"
                    and item["variable"] == variable
                }
            )
        per_sample[sample_name] = {
            "omission_count": int(len(omissions)),
            "control_a_ranges_and_flips": control_a_ranges,
            "control_b_ranges": control_b_ranges,
            "control_b_flips_by_variable": b_flips,
            "switch_details": sample_switch_items,
            "influential_omissions": sorted(
                {item["omitted_cpa"] for item in sample_switch_items}
            ),
            "switch_count": int(len(sample_switch_items)),
        }
    return {
        "definition": "Leave-one-output-out keeps A, G, L, ell, v, H, V, alpha, all 74 supplier positions, strata and frozen draw sequences intact; only the scoring set drops one product.",
        "control_a_reduced_draw_rule": "delete the omitted target position from the ascending remaining-position list and delete the omitted value from the draw's value list, pair in order and rerank values to 0..n-2",
        "control_b_reuse_rule": "reuse the frozen 74-supplier draw arrays and full 74x74 M; only restrict scoring rows",
        "samples": per_sample,
        "global_influential_omissions": switch_info["influential_omissions"],
        "global_changing_variables": switch_info["changing_variables"],
        "cost_convention_switches": switch_info["cost_convention_switches"],
        "omission_switch_count": int(len(switch_info["omission_switches"])),
        "cost_convention_switch_count": int(
            len(switch_info["cost_convention_switches"])
        ),
    }


def _build_interpretation(
    control_a_panel: dict[str, Any],
    control_b_panel: dict[str, Any],
    control_b_internal: dict[str, Any],
    switch_info: dict[str, Any],
) -> dict[str, Any]:
    primary_a = control_a_panel["primary_21"]["C0"]
    p_a_raw = primary_a["primary_D_test"].get("p_value")
    if p_a_raw is None:
        p_a = None
        a_reason = primary_a.get("reason") or (
            primary_a.get("availability", {}).get(
                "reason", "unavailable denominator"
            )
        )
        adjusted_ordinary = None
        p_a_le = None
    else:
        p_a = float(p_a_raw)
        adjusted_ordinary = bool(p_a > SIGNIFICANCE_LEVEL)
        p_a_le = bool(p_a <= SIGNIFICANCE_LEVEL)
        a_reason = None

    primary_b_class = control_b_panel["samples"]["primary_21"]["classification"]
    p_b_raw = primary_b_class.get("p_B")
    if p_b_raw is None:
        p_b = None
        b_reason = primary_b_class.get(
            "reason",
            control_b_panel.get("reason", "unavailable denominator"),
        )
        b_unusual = None
        p_b_le = None
    else:
        p_b = float(p_b_raw)
        b_unusual = bool(p_b <= SIGNIFICANCE_LEVEL)
        p_b_le = bool(p_b <= SIGNIFICANCE_LEVEL)
        b_reason = None
    usd_raw = primary_b_class.get("unrestricted_same_direction")
    unrestricted_same_direction = (
        None if usd_raw is None else bool(usd_raw)
    )
    if p_b_le is None or unrestricted_same_direction is None:
        trigger = None
        trigger_reason = (
            b_reason
            if b_reason is not None
            else "unrestricted direction or p_B undefined"
        )
    else:
        trigger = bool(p_b_le and unrestricted_same_direction)
        trigger_reason = None

    raw_survival = primary_a["raw_survival"]
    raw_survives_a = (
        None
        if raw_survival.get("raw_survives_A") is None
        else bool(raw_survival["raw_survives_A"])
    )
    survives_level = (
        None
        if raw_survival["raw_level"].get("survives_A_raw_level") is None
        else bool(raw_survival["raw_level"]["survives_A_raw_level"])
    )
    survives_log = (
        None
        if raw_survival["raw_log"].get("survives_A_raw_log") is None
        else bool(raw_survival["raw_log"]["survives_A_raw_log"])
    )

    if not control_b_internal.get("defined", True):
        internal_reason = control_b_internal.get(
            "reason", "unavailable denominator"
        )
        d_obs = None
        close_fraction = None
        many_draws_close = None
        median_gap = None
        null_quantiles = {"2.5": None, "50": None, "97.5": None}
        propagation_reduction_count = None
        propagation_reduction_fraction = None
        direct_minus_g_quantiles = {
            "2.5": None,
            "50": None,
            "97.5": None,
        }
        direct_minus_g_median = None
        i_minus_g_quantiles = {"2.5": None, "50": None, "97.5": None}
        i_minus_g_median = None
    else:
        internal_reason = None
        dstar_g = control_b_internal["full_dstar"][
            ("primary_21", "within_stratum_primary", "G")
        ]
        dstar_i = control_b_internal["full_dstar"][(
            "primary_21",
            "within_stratum_primary",
            "I",
        )]
        direct_disp = control_b_internal["direct_disp"]["within_stratum_primary"]
        primary_g = control_b_panel["samples"]["primary_21"][
            "within_stratum_primary"
        ]["G"]
        d_obs = float(primary_g["D"]["observed"])
        close_fraction = float(primary_g["D"]["close_fraction"])
        many_draws_close = bool(close_fraction >= CLOSE_FRACTION_THRESHOLD)
        median_gap = float(primary_g["D"]["median_gap"])
        null_quantiles = {
            "2.5": float(primary_g["D"]["quantiles"]["2.5"]),
            "50": float(primary_g["D"]["quantiles"]["50"]),
            "97.5": float(primary_g["D"]["quantiles"]["97.5"]),
        }
        propagation_reduction_count = int(np.sum(dstar_g < direct_disp))
        propagation_reduction_fraction = float(
            propagation_reduction_count
        ) / float(DRAW_COUNT)
        direct_minus_g = direct_disp - dstar_g
        direct_minus_g_quantiles = _quantile_dict(direct_minus_g)
        direct_minus_g_median = float(np.median(direct_minus_g))
        i_minus_g = dstar_i - dstar_g
        i_minus_g_quantiles = _quantile_dict(i_minus_g)
        i_minus_g_median = float(np.median(i_minus_g))

    rows: list[dict[str, Any]] = []
    r1 = (
        None
        if raw_survives_a is None or adjusted_ordinary is None
        else bool(raw_survives_a and adjusted_ordinary)
    )
    r2 = (
        None
        if b_unusual is None or many_draws_close is None
        else bool((not b_unusual) and many_draws_close)
    )
    r3 = (
        None
        if b_unusual is None or adjusted_ordinary is None
        else bool(b_unusual and adjusted_ordinary)
    )
    r4 = (
        None
        if b_unusual is None or adjusted_ordinary is None
        else bool(b_unusual and (not adjusted_ordinary))
    )
    undefined_comparisons = switch_info.get("undefined_comparisons", [])
    if undefined_comparisons:
        r5 = None
        r5_reason = (
            "classification comparison undefined due to unavailable denominator"
        )
    else:
        r5 = bool(switch_info["any_switch"])
        r5_reason = None
    row_reasons = {
        "R1": a_reason or (
            "raw survival or adjusted control A boolean undefined"
        ),
        "R2": b_reason or internal_reason or (
            "control B boolean undefined"
        ),
        "R3": b_reason or a_reason or (
            "control B or control A boolean undefined"
        ),
        "R4": b_reason or a_reason or (
            "control B or control A boolean undefined"
        ),
        "R5": r5_reason,
    }
    conditions = {
        "R1": {
            "raw_survives_A": raw_survives_a,
            "adjusted_ordinary": adjusted_ordinary,
            "p_A": p_a,
            "p_A_gt_0_05": adjusted_ordinary,
        },
        "R2": {
            "B_unusual": b_unusual,
            "many_draws_close": many_draws_close,
            "close_fraction": close_fraction,
            "median_gap": median_gap,
        },
        "R3": {
            "B_unusual": b_unusual,
            "adjusted_ordinary": adjusted_ordinary,
        },
        "R4": {
            "B_unusual": b_unusual,
            "adjusted_ordinary": adjusted_ordinary,
        },
        "R5": {
            "any_cost_convention_switch": switch_info[
                "cost_convention_switch_exists"
            ],
            "any_omission_switch": switch_info["omission_switch_exists"],
            "changing_variables": switch_info["changing_variables"],
            "influential_omissions": switch_info["influential_omissions"],
        },
    }
    applicable_map = {"R1": r1, "R2": r2, "R3": r3, "R4": r4, "R5": r5}
    for row_id, finding, interpretation in INTERPRETATION_ROWS:
        applicable_value = applicable_map[row_id]
        row: dict[str, Any] = {
            "id": row_id,
            "finding": finding,
            "interpretation": interpretation,
            "applicable": (
                None if applicable_value is None else bool(applicable_value)
            ),
            "conditions": conditions[row_id],
        }
        if applicable_value is None:
            row["undefined_reason"] = row_reasons[row_id]
        rows.append(row)
    applicable_rows = [
        row["id"] for row in rows if row["applicable"] is True
    ]

    median_unrestricted_raw = primary_b_class.get("unrestricted_D_median")
    median_unrestricted_value = (
        None
        if median_unrestricted_raw is None
        else float(median_unrestricted_raw)
    )
    many_draws_block: dict[str, Any] = {
        "close_fraction": close_fraction,
        "close_fraction_definition": "#{D* <= D_obs}/9999",
        "many_draws_close": many_draws_close,
        "close_fraction_threshold": CLOSE_FRACTION_THRESHOLD,
        "median_gap": median_gap,
        "null_quantiles": null_quantiles,
        "propagation_reduction_fraction": propagation_reduction_fraction,
        "propagation_reduction_count": propagation_reduction_count,
        "propagation_reduction_formula": "#{D_G* < sd(log b)}/9999 with sd(log b) over all 74 suppliers",
        "sd_log_b_minus_D_G_star": {
            "median": direct_minus_g_median,
            "quantiles": direct_minus_g_quantiles,
            "note": "positive values are propagation reductions",
        },
        "D_I_star_minus_D_G_star": {
            "median": i_minus_g_median,
            "quantiles": i_minus_g_quantiles,
        },
    }
    if many_draws_close is None:
        many_draws_block["defined"] = False
        many_draws_block["reason"] = (
            internal_reason
            or b_reason
            or "control B values undefined due to unavailable denominator"
        )
    trigger_block: dict[str, Any] = {
        "p_B_le_0_05": p_b_le,
        "unrestricted_same_direction": unrestricted_same_direction,
        "trigger": trigger,
    }
    if trigger is None:
        trigger_block["defined"] = False
        trigger_block["reason"] = (
            trigger_reason or "trigger undefined due to unavailable denominator"
        )
    classification: dict[str, Any] = {
        "p_A": p_a,
        "p_A_le_0_05": p_a_le,
        "adjusted_ordinary": adjusted_ordinary,
        "p_B": p_b,
        "p_B_le_0_05": p_b_le,
        "B_unusual": b_unusual,
        "D_obs_primary_control_b": d_obs,
        "median_unrestricted_D_star": median_unrestricted_value,
        "unrestricted_same_direction": unrestricted_same_direction,
        "raw_survives_A": raw_survives_a,
        "raw_survival": raw_survival,
        "many_draws_close": many_draws_block,
        "trigger": trigger_block,
    }
    if p_a is None:
        classification["p_A_reason"] = a_reason
    if p_a_le is None:
        classification["p_A_le_0_05_reason"] = a_reason
    if adjusted_ordinary is None:
        classification["adjusted_ordinary_reason"] = a_reason
    if p_b is None:
        classification["p_B_reason"] = b_reason
    if p_b_le is None:
        classification["p_B_le_0_05_reason"] = b_reason
    if b_unusual is None:
        classification["B_unusual_reason"] = b_reason
    if d_obs is None:
        classification["D_obs_primary_control_b_reason"] = (
            internal_reason
            or b_reason
            or "control B observed D undefined"
        )
    if median_unrestricted_value is None:
        classification["median_unrestricted_D_star_reason"] = (
            b_reason or "unrestricted control B median undefined"
        )
    if unrestricted_same_direction is None:
        classification["unrestricted_same_direction_reason"] = (
            b_reason or "unrestricted direction undefined"
        )
    if raw_survives_a is None:
        classification["raw_survives_A_reason"] = a_reason
    if trigger is None:
        classification["trigger_reason"] = trigger_block["reason"]

    return {
        "primary_specification": {
            "sample": "primary_21",
            "cost_convention_for_E2_and_A": "C0",
            "control_a": "PCG64 seed 3519 permutations of x = log(V/C) on primary_21 and C0; lower-tail D test",
            "control_b": "PCG64 seed 3520 within_stratum_primary permutations of ell with full G on primary_21; cost convention does not enter B",
        },
        "classification": classification,
        "rows": rows,
        "applicable_rows": applicable_rows,
        "switch_details": switch_info,
        "warnings": [
            "Percentile ranks are conditional diagnostics unless exchangeability is defended.",
            "The 5% rule is a project decision and is not a causal mechanism.",
            "The Austrian diagnostic is not a replication of Kliman's US definitions, data period, exclusions or specifications.",
        ],
    }


def _load_design() -> dict[str, Any]:
    tables = kl_tables.load_tables()
    validation = kl_tables.load_validation_report()
    codes = tuple(str(code) for code in tables.codes)
    if len(codes) != 74:
        raise RuntimeError(f"expected 74 product codes, found {len(codes)}")

    samples = validation["samples"]
    primary_set = set(samples["primary_21"])
    if len(primary_set) != 21:
        raise RuntimeError("primary_21 sample must contain 21 products")
    if list(codes) != list(samples["all_eligible_74"]):
        raise RuntimeError("all_eligible_74 order differs from table order")
    primary_idx = np.asarray(
        [index for index, code in enumerate(codes) if code in primary_set],
        dtype=int,
    )
    if [codes[int(index)] for index in primary_idx] != list(samples["primary_21"]):
        raise RuntimeError("primary_21 order differs from table order")
    all_idx = np.arange(len(codes), dtype=int)
    sample_indices = {
        "primary_21": primary_idx,
        "all_eligible_74": all_idx,
    }

    p = np.asarray(tables.P_euros, dtype=float)
    h = np.asarray(tables.h_hours, dtype=float)
    ell = np.asarray(tables.ell, dtype=float)
    a_matrix = np.asarray(tables.A, dtype=float)
    g_matrix = np.asarray(tables.G, dtype=float)
    v_embodied = np.asarray(tables.v, dtype=float)
    h_embodied = np.asarray(tables.H, dtype=float)
    valid_p = np.isfinite(p) & (p > 0.0)
    valid_h = np.isfinite(h) & (h > 0.0)
    check_mask = valid_p & valid_h
    if np.all(check_mask):
        if not np.allclose(ell, h / p, rtol=0.0, atol=0.0):
            raise RuntimeError("tables.ell does not equal h/P")
    elif np.any(check_mask):
        ratio = h[check_mask] / p[check_mask]
        if not np.allclose(ell[check_mask], ratio, rtol=0.0, atol=0.0):
            raise RuntimeError("tables.ell does not equal h/P")
    alpha_numerator = float(np.sum(p[primary_idx]))
    alpha_denominator = float(np.sum(h_embodied[primary_idx]))
    if (
        math.isfinite(alpha_numerator)
        and math.isfinite(alpha_denominator)
        and alpha_denominator != 0.0
    ):
        alpha = alpha_numerator / alpha_denominator
        with np.errstate(all="ignore"):
            v_value = alpha * h_embodied
    else:
        alpha = float("nan")
        v_value = np.full_like(h_embodied, np.nan, dtype=float)

    costs = {
        "C0": np.asarray(tables.C0, dtype=float),
        "C_tax": np.asarray(tables.C_tax, dtype=float),
        "C_imp": np.asarray(tables.C_imp, dtype=float),
    }
    for name, values in costs.items():
        if values.shape != (74,):
            raise RuntimeError(f"cost vector {name} has wrong shape")

    strata = np.asarray(tables.strata, dtype=int)
    if strata.shape != (74,):
        raise RuntimeError("strata assignment has wrong shape")
    if not np.array_equal(
        strata,
        np.asarray(
            [
                next(
                    item["stratum"]
                    for item in validation["strata"]["assignments"]
                    if item["cpa"] == code
                )
                for code in codes
            ],
            dtype=int,
        ),
    ):
        raise RuntimeError("strata vector differs from validation assignments")

    return {
        "tables": tables,
        "validation": validation,
        "codes": codes,
        "sample_indices": sample_indices,
        "P": p,
        "h": h,
        "ell": ell,
        "A": a_matrix,
        "G": g_matrix,
        "v_embodied": v_embodied,
        "H": h_embodied,
        "alpha": alpha,
        "alpha_numerator": alpha_numerator,
        "alpha_denominator": alpha_denominator,
        "V": v_value,
        "costs": costs,
        "strata": strata,
    }


def build_scorecard() -> dict[str, Any]:
    design = _load_design()
    tables = design["tables"]
    validation = design["validation"]
    codes = design["codes"]
    sample_indices = design["sample_indices"]
    p_all = design["P"]
    v_all = design["V"]
    costs = design["costs"]

    input_files = {
        "experiments/kliman/DESIGN.md": _sha256_file(HERE / "DESIGN.md"),
        "experiments/kliman/data/validation_report.json": _sha256_file(
            DATA_DIR / "validation_report.json"
        ),
        "experiments/kliman/data/extracts/manifest.json": _sha256_file(
            DATA_DIR / "extracts" / "manifest.json"
        ),
        "experiments/kliman/data/tables.py": _sha256_file(DATA_DIR / "tables.py"),
    }
    manifest = json.loads(
        (DATA_DIR / "extracts" / "manifest.json").read_text(encoding="utf-8")
    )

    draws_a = _generate_control_a_draws(sample_indices)
    draws_a_meta = {
        sample_name: _draw_metadata(
            draws_a[sample_name],
            f"control_a_permutation_indices_{sample_name}",
        )
        for sample_name in SAMPLE_NAMES
    }
    draws_b = _generate_control_b_draws(design["strata"])
    draws_b_meta = {
        family: _draw_metadata(
            draws_b[family], f"control_b_supplier_permutation_indices_{family}"
        )
        for family in DRAW_FAMILIES
    }

    e2_panel: dict[str, Any] = {}
    control_a_panel: dict[str, Any] = {}
    loo_panel: dict[str, Any] = {"samples": {}}
    for sample_name in SAMPLE_NAMES:
        idx = sample_indices[sample_name]
        sample_codes = [codes[int(i)] for i in idx]
        omissions: dict[str, Any] = {}
        for local_position, cpa in enumerate(sample_codes):
            omissions[cpa] = {
                "cpa": cpa,
                "sample": sample_name,
                "omitted_local_position": int(local_position),
                "sample_index_table": int(idx[local_position]),
                "remaining_sample_size": int(idx.size - 1),
                "e2": {},
                "control_a": {},
                "control_b": {},
            }
        loo_panel["samples"][sample_name] = {
            "omissions": omissions,
        }
        e2_panel[sample_name] = {}
        control_a_panel[sample_name] = {}
        for cost_name in COST_CONVENTIONS:
            c_vec = costs[cost_name]
            e2 = _e2_block(
                idx,
                codes,
                p_all,
                v_all,
                c_vec,
                sample_name,
                cost_name,
                include_membership=True,
            )
            e2_panel[sample_name][cost_name] = e2
            control_a = _control_a_block(
                idx,
                sample_name,
                cost_name,
                c_vec,
                p_all,
                v_all,
                draws_a[sample_name],
                e2,
                draws_a_meta[sample_name],
            )
            control_a_panel[sample_name][cost_name] = control_a

        for local_position, cpa in enumerate(sample_codes):
            idx_sub = np.delete(idx, local_position)
            reduced_draws = _derive_reduced_draws(
                draws_a[sample_name], local_position
            )
            omission = loo_panel["samples"][sample_name]["omissions"][cpa]
            for cost_name in COST_CONVENTIONS:
                c_vec = costs[cost_name]
                parent_e2 = e2_panel[sample_name][cost_name]
                if not parent_e2["availability"]["all_scored_denominators_positive"]:
                    parent_obs = parent_e2.get(
                        "unavailable_observations",
                        parent_e2["availability"].get(
                            "unavailable_observations", []
                        ),
                    )
                    parent_reason = parent_e2["availability"].get(
                        "reason", "unavailable denominator"
                    )
                    e2_sub = _undefined_e2_block(
                        idx_sub,
                        codes,
                        sample_name,
                        cost_name,
                        parent_obs,
                        parent_reason,
                        include_membership=False,
                    )
                    control_a_sub = _undefined_control_a_reduced_block(
                        sample_name,
                        cost_name,
                        int(idx_sub.size),
                        e2_sub,
                    )
                else:
                    e2_sub = _e2_block(
                        idx_sub,
                        codes,
                        p_all,
                        v_all,
                        c_vec,
                        sample_name,
                        cost_name,
                        include_membership=False,
                    )
                    control_a_sub = _control_a_reduced_block(
                        idx_sub,
                        sample_name,
                        cost_name,
                        c_vec,
                        p_all,
                        v_all,
                        reduced_draws,
                        e2_sub,
                    )
                omission["e2"][cost_name] = _compact_e2_block(e2_sub)
                omission["control_a"][cost_name] = _compact_control_a_block(
                    control_a_sub
                )

    control_b_observations = _control_b_unavailable_observations(
        codes, p_all, design["ell"]
    )
    if control_b_observations:
        control_b_panel = _undefined_control_b_panel(
            codes,
            sample_indices,
            draws_b_meta,
            loo_panel,
            control_b_observations,
        )
        control_b_internal = {
            "defined": False,
            "reason": _unavailable_reason(control_b_observations),
        }
    else:
        control_b_panel, control_b_internal = _build_control_b(
            codes,
            sample_indices,
            design["ell"],
            design["G"],
            design["A"],
            draws_b,
            draws_b_meta,
            loo_panel,
        )
    overlap = _build_overlap_diagnostics(
        codes,
        sample_indices,
        design["ell"],
        design["G"],
        design["A"],
    )
    switch_info = _loo_classification_switches(
        loo_panel, control_a_panel, control_b_panel
    )
    loo_summary = _summarize_loo(loo_panel, switch_info)
    loo_panel["summary"] = loo_summary
    loo_panel["classification_switches"] = switch_info

    interpretation = _build_interpretation(
        control_a_panel, control_b_panel, control_b_internal, switch_info
    )

    sample_strata = _sample_and_strata_provenance(
        tables, validation, codes
    )

    alpha_value = float(design["alpha"])
    alpha_numerator_value = float(design["alpha_numerator"])
    alpha_denominator_value = float(design["alpha_denominator"])
    if math.isfinite(alpha_value):
        alpha_block = {
            "value": alpha_value,
            "formula": "sum_{i in primary_21} P_i / sum_{i in primary_21} H_i",
            "primary_sample": "primary_21",
            "frozen_scalar": True,
            "numerator_sum_P_primary_21": alpha_numerator_value,
            "denominator_sum_H_primary_21": alpha_denominator_value,
            "applied_to": "V = alpha * H on all 74 products and both scoring panels",
        }
    else:
        alpha_block = {
            "value": None,
            "formula": "sum_{i in primary_21} P_i / sum_{i in primary_21} H_i",
            "primary_sample": "primary_21",
            "frozen_scalar": True,
            "numerator_sum_P_primary_21": (
                alpha_numerator_value
                if math.isfinite(alpha_numerator_value)
                else None
            ),
            "denominator_sum_H_primary_21": (
                alpha_denominator_value
                if math.isfinite(alpha_denominator_value)
                else None
            ),
            "applied_to": "V = alpha * H on all 74 products and both scoring panels",
            "defined": False,
            "reason": "alpha unavailable: primary P or H nonpositive or non-finite",
        }

    validation_prov = validation["provenance"]
    provenance = {
        "input_sha256": input_files,
        "data_vintage": {
            "archive_url": validation_prov["archive_url"],
            "archive_sha256": validation_prov["archive_sha256"],
            "fetch_date_utc": validation_prov["fetch_date_utc_expected"],
            "extracts": [
                {
                    "file": entry["file"],
                    "path": entry["path"],
                    "sha256": entry["sha256"],
                    "archive_member": entry["archive_member"],
                    "archive_url": entry["archive_url"],
                    "archive_sha256": entry["archive_sha256"],
                    "source_url": entry["source_url"],
                    "fetch_date_utc": entry["fetch_date_utc"],
                }
                for entry in validation_prov["extracts"]
            ],
            "manifest_entries": [
                {
                    "path": entry["path"],
                    "sha256": entry["sha256"],
                    "archive_member": entry["archive_member"],
                    "archive_sha256": entry["archive_sha256"],
                }
                for entry in manifest["extracts"]
            ],
            "validation_inverse_max_abs_error": validation["inverse_check"][
                "max_abs_error"
            ],
            "validation_inverse_threshold": validation["inverse_check"][
                "threshold"
            ],
            "validation_contains_scores": validation["contains_scores"],
        },
        "tool_versions": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "openpyxl": openpyxl.__version__,
        },
        "seeds": {
            "control_a": SEED_A,
            "control_b": SEED_B,
        },
        "rng": {
            "bit_generator": GENERATOR_NAME,
            "generator": "numpy.random.Generator",
            "control_a_construction": "np.random.Generator(np.random.PCG64(3519))",
            "control_b_construction": "np.random.Generator(np.random.PCG64(3520))",
        },
        "draw_serialization": {
            "dtype": "int64",
            "endianness": "little",
            "order": "C",
            "encoding": "tobytes()",
            "serialization": "little-endian C-order int64 tobytes()",
            "sha256_algorithm": "sha256",
            "full_draw_arrays_stored": False,
            "stored": "canonical SHA-256 hash, shape, dtype, label and draw rule only",
        },
        "draws": {
            "control_a": {
                sample_name: {
                    **draws_a_meta[sample_name],
                    "seed": SEED_A,
                    "generator": GENERATOR_NAME,
                    "draw_rule": "rng.permutation(n) per draw in draw order; sample order primary_21 then all_eligible_74; same per-sample array for all three cost conventions",
                }
                for sample_name in SAMPLE_NAMES
            },
            "control_b": {
                "within_stratum_primary": {
                    **draws_b_meta["within_stratum_primary"],
                    "seed": SEED_B,
                    "generator": GENERATOR_NAME,
                    "draw_rule": "generated first: for each draw, ascending stratum ids 1..4 and ascending supplier index within stratum, rng.permutation(group_size) per group; full 74-supplier permutation array stored as hash only",
                },
                "unrestricted_74": {
                    **draws_b_meta["unrestricted_74"],
                    "seed": SEED_B,
                    "generator": GENERATOR_NAME,
                    "draw_rule": "generated after the within-stratum draws: rng.permutation(74) per draw; full 74-supplier permutation array stored as hash only",
                },
            },
        },
        "samples": sample_strata["samples"],
        "strata": sample_strata["strata"],
        "alpha": alpha_block,
        "assumptions": list(ASSUMPTIONS),
        "limits": list(LIMITS),
        "unresolved_issues": list(UNRESOLVED_ISSUES),
    }

    aggregate_observations: list[dict[str, Any]] = []
    seen_observations: set[tuple[Any, ...]] = set()
    for sample_name in SAMPLE_NAMES:
        for cost_name in COST_CONVENTIONS:
            block = e2_panel[sample_name][cost_name]
            for obs in block.get("unavailable_observations", []):
                key = (
                    obs.get("denominator"),
                    obs.get("product"),
                    obs.get("sample"),
                    obs.get("cost_convention"),
                    obs.get("value"),
                    obs.get("reason"),
                )
                if key not in seen_observations:
                    seen_observations.add(key)
                    aggregate_observations.append(obs)
    for obs in control_b_observations:
        key = (
            obs.get("denominator"),
            obs.get("product"),
            obs.get("sample"),
            obs.get("cost_convention"),
            obs.get("value"),
            obs.get("reason"),
        )
        if key not in seen_observations:
            seen_observations.add(key)
            aggregate_observations.append(obs)

    scorecard: dict[str, Any] = {
        "schema_version": 1,
        "title": "Austrian diagnostic under both controls",
        "provenance": provenance,
        "assumptions": list(ASSUMPTIONS),
        "limits": list(LIMITS),
        "unresolved_issues": list(UNRESOLVED_ISSUES),
        "samples": sample_strata["samples"],
        "strata": sample_strata["strata"],
        "alpha": alpha_block,
        "e2": e2_panel,
        "control_a": control_a_panel,
        "control_b": control_b_panel,
        "network_overlap": overlap,
        "loo": loo_panel,
        "interpretation": interpretation,
    }
    if aggregate_observations:
        scorecard["unavailable_observations"] = aggregate_observations
    return scorecard


def _fmt(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value == 0.0:
            return "0"
        return format(value, ".12g")
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_fmt(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(
            f"{key}: {_fmt(value[key])}" for key in sorted(value)
        ) + "}"
    return str(value)


def _table(headers: list[str], rows: list[list[str]]) -> list[str]:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return lines


def build_report(scorecard: dict[str, Any]) -> str:
    lines: list[str] = []
    add = lines.append

    add("# Austrian diagnostic under both controls")
    add("")
    add(
        "Deterministic report generated from the same computation that writes "
        "`results/scorecard.json`. Complete per-draw statistics are represented "
        "by compact summaries and canonical SHA-256 digests of draw indices, "
        "null-score arrays and sorted overlap distributions; full draw and "
        "null-score arrays are not stored."
    )
    add("")
    unavailable_top = scorecard.get("unavailable_observations")
    if unavailable_top:
        add("## Unavailable denominator observations")
        add("")
        add(
            "A scored denominator P, V or C was nonpositive or non-finite for "
            "the listed product and cost convention. The observation is marked "
            "unavailable; no log is taken of it, no division is performed by it, "
            "and no epsilon, imputation or substitution is applied. Dependent "
            "statistics, regressions, flags, control panels and interpretation "
            "booleans are reported undefined with the stated reason."
        )
        add("")
        lines.extend(
            _table(
                ["denominator", "product", "sample", "cost", "value", "reason"],
                [
                    [
                        str(item["denominator"]),
                        f"`{item['product']}`",
                        str(item["sample"]),
                        str(item["cost_convention"]),
                        _fmt(item["value"]),
                        str(item["reason"]),
                    ]
                    for item in unavailable_top
                ],
            )
        )
        add("")
    add("## Scope, warnings and limits")
    add("")
    for item in scorecard["limits"]:
        add(f"- {item}")
    add("")
    for item in scorecard["unresolved_issues"]:
        add(f"- Unresolved: {item}")
    add("")
    add(
        "Percentile ranks are conditional diagnostics unless exchangeability is "
        "defended. The 5% rule is a project decision and is not a causal "
        "mechanism. The Austrian diagnostic is not a replication."
    )
    add("")

    add("## Fixed readings and assumptions")
    add("")
    for item in scorecard["assumptions"]:
        add(f"- {item}")
    add("")

    prov = scorecard["provenance"]
    add("## Provenance")
    add("")
    add("### Input content SHA-256 hashes")
    add("")
    lines.extend(
        _table(
            ["input", "sha256"],
            [
                [f"`{path}`", f"`{digest}`"]
                for path, digest in sorted(prov["input_sha256"].items())
            ],
        )
    )
    add("")
    add("### Data vintage")
    add("")
    vintage = prov["data_vintage"]
    add(f"- Archive URL: {vintage['archive_url']}")
    add(f"- Archive SHA-256: `{vintage['archive_sha256']}`")
    add(f"- Fetch date (UTC): {vintage['fetch_date_utc']}")
    add(
        f"- Validation inverse max abs error: {_fmt(vintage['validation_inverse_max_abs_error'])} "
        f"(threshold {_fmt(vintage['validation_inverse_threshold'])})"
    )
    add(f"- Validation report contains scores: {_fmt(vintage['validation_contains_scores'])}")
    add("")
    lines.extend(
        _table(
            ["extract", "SHA-256", "archive member"],
            [
                [
                    f"`{entry['path']}`",
                    f"`{entry['sha256']}`",
                    f"`{entry['archive_member']}`",
                ]
                for entry in vintage["extracts"]
            ],
        )
    )
    add("")
    add("### Tool versions")
    add("")
    for name, version in sorted(prov["tool_versions"].items()):
        add(f"- {name}: {version}")
    add("")
    add("### Seeds, RNG, draw serialization and draw hashes")
    add("")
    add(f"- Seeds: control A = {prov['seeds']['control_a']}, control B = {prov['seeds']['control_b']}")
    add(
        f"- RNG: {prov['rng']['generator']} with {prov['rng']['bit_generator']}; "
        f"control A `{prov['rng']['control_a_construction']}`; "
        f"control B `{prov['rng']['control_b_construction']}`"
    )
    add(
        f"- Draw serialization: {prov['draw_serialization']['serialization']}; "
        "full draw arrays stored: false"
    )
    add("")
    draw_rows: list[list[str]] = []
    for sample_name in SAMPLE_NAMES:
        meta = prov["draws"]["control_a"][sample_name]
        draw_rows.append(
            [
                "control_a",
                sample_name,
                f"`{meta['label']}`",
                _fmt(meta["shape"]),
                f"`{meta['sha256']}`",
                meta["draw_rule"],
            ]
        )
    for family in DRAW_FAMILIES:
        meta = prov["draws"]["control_b"][family]
        draw_rows.append(
            [
                "control_b",
                family,
                f"`{meta['label']}`",
                _fmt(meta["shape"]),
                f"`{meta['sha256']}`",
                meta["draw_rule"],
            ]
        )
    lines.extend(
        _table(
            ["control", "sample/family", "label", "shape", "SHA-256", "draw rule"],
            draw_rows,
        )
    )
    add("")

    add("### Frozen alpha, samples and strata")
    add("")
    alpha = scorecard["alpha"]
    add(f"- Alpha value: {_fmt(alpha['value'])}")
    add(f"- Alpha formula: {alpha['formula']}")
    add(f"- Frozen scalar: {_fmt(alpha['frozen_scalar'])}; applied: {alpha['applied_to']}")
    add("")
    samples = scorecard["samples"]
    add(
        f"- Primary scored sample ({samples['primary_count']} products): "
        + ", ".join(f"`{code}`" for code in samples["primary_21"])
    )
    add(
        f"- All-eligible panel ({samples['all_eligible_count']} products): "
        + ", ".join(f"`{code}`" for code in samples["all_eligible_74"])
    )
    add(
        f"- Upstream retention: {_fmt(samples['upstream_retained'])}; retained groups: "
        + ", ".join(f"`{code}`" for code in samples["upstream_retained_groups"])
    )
    excluded_codes = [item["cpa"] for item in samples["exclusions_from_primary"]]
    add(
        f"- Exclusions from primary ({samples['exclusion_count']} products, retained upstream): "
        + ", ".join(f"`{code}`" for code in excluded_codes)
    )
    add("")
    strata = scorecard["strata"]
    add(f"- Strata rule: {strata['rule']}")
    add(f"- Strata sizes: {_fmt(strata['stratum_sizes'])}; tie count: {strata['tie_count']}")
    add(f"- Strata assignments SHA-256: `{strata['assignments_sha256']}`")
    add("")
    lines.extend(
        _table(
            ["CPA", "share", "rank", "stratum"],
            [
                [
                    f"`{item['cpa']}`",
                    _fmt(float(item["share"])),
                    str(item["rank"]),
                    str(item["stratum"]),
                ]
                for item in strata["assignments"]
            ],
        )
    )
    add("")

    add("## E2 statistics and regressions")
    add("")
    for sample_name in SAMPLE_NAMES:
        for cost_name in COST_CONVENTIONS:
            block = scorecard["e2"][sample_name][cost_name]
            add(f"### E2: {sample_name} / {cost_name}")
            add("")
            add(
                f"n = {block['sample_size']}; availability all positive = "
                f"{_fmt(block['availability']['all_scored_denominators_positive'])}; "
                "no epsilon or log substitution."
            )
            add("")
            corr_rows = []
            for name in ("raw_level", "raw_log", "adjusted_level", "adjusted_log"):
                item = block["correlations"][name]
                corr_rows.append(
                    [
                        name,
                        _fmt(item["value"]),
                        _fmt(item["defined"]),
                        item["reason"] or "",
                        _fmt(item["near_degenerate"]),
                        _fmt(item["S_a"]),
                        _fmt(item["S_b"]),
                        _fmt(item["B_ab"]),
                    ]
                )
            lines.extend(
                _table(
                    ["correlation", "value", "defined", "reason", "near_degenerate", "S_a", "S_b", "B_ab"],
                    corr_rows,
                )
            )
            add("")
            disp = block["dispersion"]
            add(
                f"- D = {_fmt(disp['D'])}; D^2 = {_fmt(disp['D_squared'])}; "
                f"max relative deviation = {_fmt(disp['max_relative_deviation'])}"
            )
            sums = block["sums"]
            add(
                f"- S(x) = {_fmt(sums['S_x'])}; S(y) = {_fmt(sums['S_y'])}; "
                f"S(e) = {_fmt(sums['S_e'])}; B(x,y) = {_fmt(sums['B_xy'])}; "
                f"B(y,e) = {_fmt(sums['B_ye'])}"
            )
            flags = block["flags"]
            add(
                f"- Constant series: {_fmt(flags['constant_series'])}; "
                f"near-degenerate series: {_fmt(flags['near_degenerate_series'])}; "
                f"near-degenerate correlations: {_fmt(flags['near_degenerate_correlations'])}; "
                f"undefined correlations: {_fmt(flags['undefined_correlations'])}"
            )
            add("")
            add("#### Series flags")
            add("")
            series_rows = []
            for name in sorted(block["series"]):
                s = block["series"][name]
                series_rows.append(
                    [
                        name,
                        str(s["n"]),
                        _fmt(s["min"]),
                        _fmt(s["max"]),
                        _fmt(s["mean"]),
                        _fmt(s["sum_squares"]),
                        _fmt(s["centered_sum_of_squares"]),
                        _fmt(s["constant"]),
                        _fmt(s["numerically_near_degenerate"]),
                    ]
                )
            lines.extend(
                _table(
                    ["series", "n", "min", "max", "mean", "sum_sq", "S", "constant", "near_degenerate"],
                    series_rows,
                )
            )
            add("")
            add("#### K2 bound block")
            add("")
            k2 = block["k2"]
            add(f"- Applicable: {_fmt(k2['applicable'])} ({k2['applicable_condition']}); reason if not: {_fmt(k2['not_applicable_reason'])}")
            add(f"- S(x) = {_fmt(k2['S_x'])}; S(y) = {_fmt(k2['S_y'])}; S(e) = {_fmt(k2['S_e'])}; rho(x,y) = {_fmt(k2['rho_xy'])}")
            add(f"- rhs = {_fmt(k2['rhs'])}; positive_rhs = {_fmt(k2['positive_rhs'])}; holds = {_fmt(k2['holds'])}")
            add(f"- Equality B(y,e) == 0: {_fmt(k2['equality'])}; B(y,e) = {_fmt(k2['B_ye'])}")
            poly = k2["polynomial_residuals"]
            add(f"- Polynomial identity 1 residual: {_fmt(poly['first']['residual'])} (within tolerance {_fmt(poly['first']['within_tolerance'])})")
            add(f"- Polynomial identity 2 residual: {_fmt(poly['second']['residual'])} (within tolerance {_fmt(poly['second']['within_tolerance'])})")
            zero = k2["zero_correlation_condition"]
            add(
                f"- Exactly-zero condition when both vary: S(e) = {_fmt(zero['S_e'])}; "
                f"S(x)+S(y) = {_fmt(zero['S_x_plus_S_y'])}; residual = {_fmt(zero['residual'])}; "
                f"both_vary = {_fmt(zero['both_series_vary'])}; zero_requires = {_fmt(zero['zero_requires'])}"
            )
            add("")
            for reg_name in (
                "main_log_price_on_log_value_log_cost",
                "adjusted_margin_log_ratio",
            ):
                reg = block["regressions"][reg_name]
                add(f"#### Regression: {reg_name}")
                add("")
                add(
                    f"- Response: {reg['response']}; columns: {_fmt(reg['column_names'])}; n = {reg['n']}; "
                    f"rank = {reg['rank']}; rank deficient = {_fmt(reg['rank_deficient'])}; "
                    f"collinear columns = {_fmt(reg['collinear_columns'])}"
                )
                add(
                    f"- Singular values: {_fmt(reg['singular_values'])}; condition number = "
                    f"{_fmt(reg['condition_number'])}; residual SS = {_fmt(reg['residual_sum_of_squares'])}; "
                    f"total SS = {_fmt(reg['total_sum_of_squares'])}; explained SS = {_fmt(reg['explained_sum_of_squares'])}; "
                    f"fitted values SS = {_fmt(reg['fitted_values_sum_of_squares'])}; R^2 = {_fmt(reg['r_squared'])}"
                )
                add(f"- Coefficients: {_fmt(reg['coefficients'])}; reason: {_fmt(reg['coefficients_reason'])}")
                for null_item in reg["null_space"]:
                    add(
                        f"- Null-space vector (singular value {_fmt(null_item['singular_value'])}): "
                        f"{_fmt(null_item['null_vector_entries'])}; nonzero columns {_fmt(null_item['nonzero_columns'])}"
                    )
                add("")

    add("## Control A: permutation of x = log(V/C), seed 3519")
    add("")
    for sample_name in SAMPLE_NAMES:
        for cost_name in COST_CONVENTIONS:
            block = scorecard["control_a"][sample_name][cost_name]
            add(f"### Control A: {sample_name} / {cost_name}")
            add("")
            meta = block["draw_metadata"]
            add(
                f"Draws: {block['draw_count']} from {block['generator']} seed {block['seed']}; "
                f"label `{meta['label']}`; shape {_fmt(meta['shape'])}; "
                f"SHA-256 `{meta['sha256']}`; {block['draw_usage']}."
            )
            add("")
            d_test = block["primary_D_test"]
            add(
                f"- Primary D test: observed {_fmt(d_test['observed'])}; p = {_fmt(d_test['p_value'])} "
                f"via {d_test['p_value_formula']}; count_le_observed = {d_test['count_le_observed']}; "
                f"close_fraction = {_fmt(d_test['close_fraction'])}; median gap = {_fmt(d_test['median_gap'])}; "
                f"null quantiles {_fmt(d_test['quantiles'])}; min = {_fmt(d_test['min'])}; "
                f"max = {_fmt(d_test['max'])}; mean = {_fmt(d_test['mean'])}"
            )
            add("")
            stat_rows = []
            for name in sorted(block["statistics"]):
                s = block["statistics"][name]
                stat_rows.append(
                    [
                        name,
                        _fmt(s["observed"]),
                        _fmt(s["null_median"]),
                        _fmt(s["quantiles"]["2.5"]),
                        _fmt(s["quantiles"]["50"]),
                        _fmt(s["quantiles"]["97.5"]),
                        _fmt(s["median_gap"]),
                        _fmt(s["min"]),
                        _fmt(s["max"]),
                        _fmt(s["mean"]),
                    ]
                )
            lines.extend(
                _table(
                    ["statistic", "observed", "null_median", "q2.5", "q50", "q97.5", "median_gap", "min", "max", "mean"],
                    stat_rows,
                )
            )
            add("")
            raw = block["raw_survival"]
            add(
                f"- Raw survives A: {_fmt(raw['raw_survives_A'])}; raw level survives = "
                f"{_fmt(raw['raw_level']['survives_A_raw_level'])}; raw log survives = "
                f"{_fmt(raw['raw_log']['survives_A_raw_log'])}"
            )
            for label in ("raw_level", "raw_log"):
                item = raw[label]
                add(
                    f"  - {label}: observed {_fmt(item['observed'])}; null median {_fmt(item['null_median'])}; "
                    f"null quantiles {_fmt(item['null_quantiles'])}; threshold {_fmt(item['magnitude_threshold_M_raw'])}; "
                    f"null_substantial = {_fmt(item['null_substantial'])}; "
                    f"observed_within_null_bulk = {_fmt(item['observed_within_null_bulk'])}"
                )
            add("")
            k6 = block["k6_expectation_identity"]
            add(
                f"- K6 expectation identity: var_x = {_fmt(k6['variance_x'])}; var_y = {_fmt(k6['variance_y'])}; "
                f"cov_xy = {_fmt(k6['covariance_xy'])}; theoretical E[D*^2] = {_fmt(k6['theoretical_E_D_squared'])}; "
                f"theoretical E[D*^2]-D^2 = {_fmt(k6['theoretical_E_D_squared_minus_D_squared'])}; "
                f"2*cov_xy = {_fmt(k6['two_covariance_xy'])}; identity residual = {_fmt(k6['identity_residual'])}; "
                f"within tolerance = {_fmt(k6['identity_residual_within_tolerance'])}; "
                f"empirical mean D*^2 = {_fmt(k6['empirical_mean_D_squared'])}; "
                f"empirical minus theory = {_fmt(k6['empirical_mean_minus_theory'])}; "
                f"empirical minus (D^2+2cov) = {_fmt(k6['empirical_mean_minus_observed_plus_2cov'])}"
            )
            rk = block["k6_rank_equivalence"]
            add(
                f"- K6 rank equivalence: checked draws = {rk['checked_draw_count']}; "
                f"excluded draws = {rk['excluded_draw_count']}; violation count = "
                f"{rk['rank_equivalence_violation_count']}; ordering violations = "
                f"{rk['ordering_violation_count']}; algebraic violations = "
                f"{rk['algebraic_defect_violation_count']}; max abs algebraic residual = "
                f"{_fmt(rk['max_abs_algebraic_residual'])}"
            )
            k2d = block["k2_draw_summary"]
            add(
                f"- K2 per-draw summary: applicable {k2d['applicable_count']}; not applicable "
                f"{k2d['not_applicable_count']}; holds {k2d['holds_count']}; holds violations "
                f"{k2d['holds_violation_count']}; equality B(y,e)=0 {k2d['equality_B_ye_zero_count']}; "
                f"zero-condition true {k2d['zero_requires_count']}; polynomial identity 1 violations "
                f"{k2d['polynomial_identity_1_violation_count']} (max residual "
                f"{_fmt(k2d['max_abs_polynomial_residual_1'])}); polynomial identity 2 violations "
                f"{k2d['polynomial_identity_2_violation_count']} (max residual "
                f"{_fmt(k2d['max_abs_polynomial_residual_2'])})"
            )
            flags_draw = block["flags_draw_summary"]
            add(
                "- Per-draw flags: constant series counts "
                f"{_fmt(flags_draw['constant_series_draw_counts'])}; near-degenerate series counts "
                f"{_fmt(flags_draw['near_degenerate_series_draw_counts'])}; near-degenerate correlation counts "
                f"{_fmt(flags_draw['near_degenerate_correlation_draw_counts'])}"
            )
            add("")

    add("## Control B: permutation of ell across 74 suppliers, seed 3520")
    add("")
    cb = scorecard["control_b"]
    add(f"- Seeds: {cb['seed']}; generator: {cb['generator']}; draws: {cb['draw_count']}")
    add(f"- Direct dispersion observed (sd(log ell) over all 74 suppliers): {_fmt(cb['direct_dispersion_observed']['value'])}")
    for family in DRAW_FAMILIES:
        meta = cb["draw_metadata"][family]
        add(
            f"- {family}: label `{meta['label']}`; shape {_fmt(meta['shape'])}; "
            f"SHA-256 `{meta['sha256']}`"
        )
    add("")
    for sample_name in SAMPLE_NAMES:
        sample_cb = cb["samples"][sample_name]
        add(f"### Control B: {sample_name}")
        add("")
        classification = sample_cb["classification"]
        add(
            f"- Classification: p_B = {_fmt(classification['p_B'])}; B_unusual = "
            f"{_fmt(classification['B_unusual'])}; D_obs(G) = {_fmt(classification['D_obs_G'])}; "
            f"unrestricted D* median = {_fmt(classification['unrestricted_D_median'])}; "
            f"unrestricted_same_direction = {_fmt(classification['unrestricted_same_direction'])}; "
            f"trigger = {_fmt(classification['trigger'])}"
        )
        add("")
        for family in DRAW_FAMILIES:
            for matrix_name in MATRIX_NAMES:
                block = sample_cb[family][matrix_name]
                add(f"#### Control B: {sample_name} / {family} / {matrix_name} ({block['matrix_label']})")
                add("")
                d = block["D"]
                add(
                    f"- D: observed {_fmt(d['observed'])}; p = {_fmt(d['p_value'])} via "
                    f"{d['p_value_formula']}; count_le = {d['count_le_observed']}; "
                    f"close_fraction = {_fmt(d['close_fraction'])}; median gap = {_fmt(d['median_gap'])}; "
                    f"quantiles {_fmt(d['quantiles'])}; min = {_fmt(d['min'])}; max = {_fmt(d['max'])}; "
                    f"mean = {_fmt(d['mean'])}"
                )
                h = block["H"]
                add(
                    f"- H(Mb, M1): observed {_fmt(h['observed'])}; null median {_fmt(h['null_median'])}; "
                    f"median gap {_fmt(h['median_gap'])}; quantiles {_fmt(h['quantiles'])}; "
                    f"min {_fmt(h['min'])}; max {_fmt(h['max'])}; mean {_fmt(h['mean'])}"
                )
                direct = block["direct_dispersion"]
                add(
                    f"- Direct dispersion sd(log b) over all 74 suppliers: observed "
                    f"{_fmt(direct['observed'])}; null median {_fmt(direct['null_median'])}; "
                    f"median gap {_fmt(direct['median_gap'])}; quantiles {_fmt(direct['quantiles'])}; "
                    f"min {_fmt(direct['min'])}; max {_fmt(direct['max'])}; mean {_fmt(direct['mean'])}"
                )
                change = block["dispersion_change_from_I"]
                add(
                    f"- Dispersion change relative to I: observed {_fmt(change['observed'])}; "
                    f"shuffled median {_fmt(change['null_median'])}; median gap {_fmt(change['median_gap'])}; "
                    f"quantiles {_fmt(change['quantiles'])}; min {_fmt(change['min'])}; "
                    f"max {_fmt(change['max'])}; mean {_fmt(change['mean'])}"
                )
                add("")

    add("## Network and overlap diagnostics")
    add("")
    overlap = scorecard["network_overlap"]
    add(overlap["definition"])
    add("")
    for matrix_name in MATRIX_NAMES:
        matrix_block = overlap["matrices"][matrix_name]
        add(f"### Overlap: {matrix_name} ({matrix_block['label']})")
        add("")
        add(
            f"- Shape: {_fmt(matrix_block['shape'])}; row-stochastic max row-sum error: "
            f"{_fmt(matrix_block['row_stochastic_max_abs_row_sum_error'])}"
        )
        add("")
        for row_set_name in ("all_74", "primary_21", "all_eligible_74"):
            item = matrix_block["row_sets"][row_set_name]
            pair = item["least_overlapping_pair"]
            add(
                f"- {row_set_name}: rows {item['row_count']}; pairs {item['pair_count']}; "
                f"supplier columns retained {item['supplier_column_count']}; "
                f"min {_fmt(item['min'])}; max {_fmt(item['max'])}; mean {_fmt(item['mean'])}; "
                f"quantiles {_fmt(item['quantiles'])}; tau = {_fmt(item['tau'])}; "
                f"least pair ({pair['index_a']}, {pair['index_b']}) = "
                f"(`{pair['cpa_a']}`, `{pair['cpa_b']}`) overlap {_fmt(pair['overlap'])}"
            )
            digest = item["overlap_distribution_digest"]
            add(
                f"  - histogram bins {item['histogram']['bins']} over [0,1]: "
                f"{_fmt(item['histogram']['counts'])}; overlap distribution digest "
                f"`{digest['sha256']}`; shape {_fmt(digest['shape'])}; "
                f"dtype {digest['dtype']}; serialization {digest['serialization']}"
            )
        add("")

    add("## Leave-one-output-out sensitivity")
    add("")
    loo = scorecard["loo"]
    loo_summary = loo["summary"]
    add(f"- Definition: {loo_summary['definition']}")
    add(f"- Control A reduced draw rule: {loo_summary['control_a_reduced_draw_rule']}")
    add(f"- Control B reuse rule: {loo_summary['control_b_reuse_rule']}")
    add(
        f"- Cost-convention switches: {loo_summary['cost_convention_switch_count']}; "
        f"omission switches: {loo_summary['omission_switch_count']}"
    )
    add("")
    for sample_name in SAMPLE_NAMES:
        add(f"### Leave-one-output-out: {sample_name}")
        add("")
        summary = loo_summary["samples"][sample_name]
        add("#### Ranges and flips")
        add("")
        for cost_name in COST_CONVENTIONS:
            entry = summary["control_a_ranges_and_flips"][cost_name]
            add(
                f"- Control A {cost_name}: p_A range [{_fmt(entry['p_A']['min'])}, "
                f"{_fmt(entry['p_A']['max'])}]; D_observed range "
                f"[{_fmt(entry['D_observed']['min'])}, {_fmt(entry['D_observed']['max'])}]; "
                f"switch count {entry['switch_count']}; flips {_fmt(entry['flips_by_variable'])}"
            )
        for family in DRAW_FAMILIES:
            for matrix_name in MATRIX_NAMES:
                entry = summary["control_b_ranges"][family][matrix_name]
                add(
                    f"- Control B {family}/{matrix_name}: D_observed range "
                    f"[{_fmt(entry['D_observed']['min'])}, {_fmt(entry['D_observed']['max'])}]; "
                    f"p_value range [{_fmt(entry['p_value']['min'])}, {_fmt(entry['p_value']['max'])}]; "
                    f"close_fraction range [{_fmt(entry['close_fraction']['min'])}, "
                    f"{_fmt(entry['close_fraction']['max'])}]"
                )
        add(f"- Control B flips by variable: {_fmt(summary['control_b_flips_by_variable'])}")
        add(f"- Influential omissions: {_fmt(summary['influential_omissions'])}")
        add("")

    add("### Compact leave-one-output-out summary")
    add("")
    omission_switches = loo.get("classification_switches", {}).get(
        "omission_switches", []
    )

    def switch_indication(
        sample_name: str, omitted_cpa: str, cost_name: str
    ) -> str:
        labels: list[str] = []
        for item in omission_switches:
            if (
                item["sample"] != sample_name
                or item["omitted_cpa"] != omitted_cpa
            ):
                continue
            if (
                item["classification_group"] == "control_a"
                and item["cost_convention"] == cost_name
            ):
                labels.append(str(item["variable"]))
            elif item["classification_group"] == "control_b":
                labels.append(f"B:{item['variable']}")
        return ", ".join(sorted(labels)) if labels else "none"

    loo_rows: list[list[str]] = []
    for sample_name in SAMPLE_NAMES:
        sample_omissions = loo["samples"][sample_name].get("omissions")
        if not sample_omissions:
            continue
        ordered_codes = sorted(
            sample_omissions,
            key=lambda cpa: int(sample_omissions[cpa]["sample_index_table"]),
        )
        for cpa in ordered_codes:
            omission = sample_omissions[cpa]
            cls_b = omission["control_b_classification"]
            for cost_name in COST_CONVENTIONS:
                ca = omission["control_a"][cost_name]
                d = ca["D"]
                loo_rows.append(
                    [
                        sample_name,
                        f"`{cpa}`",
                        cost_name,
                        _fmt(ca["p_A"]),
                        _fmt(d["observed"]),
                        _fmt(d["null_median"]),
                        _fmt(d["median_gap"]),
                        _fmt(ca["raw_survives_A"]),
                        _fmt(cls_b["p_B"]),
                        _fmt(cls_b["trigger"]),
                        switch_indication(sample_name, cpa, cost_name),
                    ]
                )
    lines.extend(
        _table(
            [
                "sample",
                "omitted CPA",
                "cost",
                "p_A",
                "D_observed",
                "D_null_median",
                "D_median_gap",
                "raw_survives_A",
                "p_B",
                "trigger",
                "switch",
            ],
            loo_rows,
        )
    )
    add("")

    add("## Interpretation table mapping, adverse results and 5% trigger")
    add("")
    interp = scorecard["interpretation"]
    cls = interp["classification"]
    add("### Classification values")
    add("")
    add(
        f"- Primary specification: sample {interp['primary_specification']['sample']}; "
        f"cost convention for E2 and A {interp['primary_specification']['cost_convention_for_E2_and_A']}; "
        f"control A: {interp['primary_specification']['control_a']}; "
        f"control B: {interp['primary_specification']['control_b']}"
    )
    add(f"- p_A = {_fmt(cls['p_A'])}; p_A <= 0.05 = {_fmt(cls['p_A_le_0_05'])}; adjusted_ordinary = {_fmt(cls['adjusted_ordinary'])}")
    add(f"- p_B = {_fmt(cls['p_B'])}; p_B <= 0.05 = {_fmt(cls['p_B_le_0_05'])}; B_unusual = {_fmt(cls['B_unusual'])}")
    add(
        f"- Raw survives A = {_fmt(cls['raw_survives_A'])}; raw level survives = "
        f"{_fmt(cls['raw_survival']['raw_level']['survives_A_raw_level'])}; raw log survives = "
        f"{_fmt(cls['raw_survival']['raw_log']['survives_A_raw_log'])}"
    )
    many = cls["many_draws_close"]
    add(
        f"- Many draws close = {_fmt(many['many_draws_close'])}; close_fraction = "
        f"{_fmt(many['close_fraction'])}; median gap = {_fmt(many['median_gap'])}; "
        f"null quantiles = {_fmt(many['null_quantiles'])}; propagation_reduction_fraction = "
        f"{_fmt(many['propagation_reduction_fraction'])}; "
        f"sd(log b)-D_G* median = {_fmt(many['sd_log_b_minus_D_G_star']['median'])} "
        f"quantiles {_fmt(many['sd_log_b_minus_D_G_star']['quantiles'])}; "
        f"D_I*-D_G* median = {_fmt(many['D_I_star_minus_D_G_star']['median'])} "
        f"quantiles {_fmt(many['D_I_star_minus_D_G_star']['quantiles'])}"
    )
    trig = cls["trigger"]
    add(
        f"- Trigger: p_B <= 0.05 = {_fmt(trig['p_B_le_0_05'])}; "
        f"unrestricted_same_direction = {_fmt(trig['unrestricted_same_direction'])}; "
        f"trigger = {_fmt(trig['trigger'])}"
    )
    add(f"- D_obs primary control B = {_fmt(cls['D_obs_primary_control_b'])}; median unrestricted D* = {_fmt(cls['median_unrestricted_D_star'])}")
    add("")
    add("### All interpretation rows (applicable and adverse)")
    add("")
    lines.extend(
        _table(
            ["row", "finding", "applicable", "defensible interpretation"],
            [
                [
                    row["id"],
                    row["finding"],
                    _fmt(row["applicable"]),
                    row["interpretation"],
                ]
                for row in interp["rows"]
            ],
        )
    )
    add("")
    add(f"Applicable rows: {_fmt(interp['applicable_rows'])}")
    add("")
    add("### Specification-switch details")
    add("")
    switches = interp["switch_details"]
    add(
        f"Cost-convention switches: {len(switches['cost_convention_switches'])}; "
        f"omission switches: {len(switches['omission_switches'])}"
    )
    if switches["cost_convention_switches"]:
        for item in switches["cost_convention_switches"]:
            add(
                f"- Cost switch: sample {item['sample']}, variable {item['variable']}, "
                f"values by cost {_fmt(item['values_by_cost'])}"
            )
    if switches["omission_switches"]:
        for item in switches["omission_switches"]:
            add(
                f"- Omission switch: sample {item['sample']}, cost {item['cost_convention']}, "
                f"omitted `{item['omitted_cpa']}`, variable {item['variable']}, "
                f"baseline {_fmt(item['baseline_value'])}, omitted {_fmt(item['omitted_value'])}"
            )
    if not switches["cost_convention_switches"] and not switches["omission_switches"]:
        add("- No cost-convention or one-output omission switched a classification boolean or trigger.")
    add("")
    add("### Warnings")
    add("")
    for warning in interp["warnings"]:
        add(f"- {warning}")
    add("")
    add(f"Applicable rows count: {len(interp['applicable_rows'])}")
    add("")
    return "\n".join(lines) + "\n"


def _write_outputs(scorecard: dict[str, Any], output_dir: Path) -> None:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    serializable = _jsonable(scorecard)
    scorecard_text = _canonical_json(serializable)
    report_text = build_report(serializable)
    (output_dir / "scorecard.json").write_bytes(scorecard_text.encode("utf-8"))
    (output_dir / "report.md").write_bytes(report_text.encode("utf-8"))


def _check_regeneration(stored_dir: Path) -> int:
    with tempfile.TemporaryDirectory() as temporary:
        temp_path = Path(temporary).resolve()
        try:
            temp_path.relative_to(REPO_ROOT.resolve())
        except ValueError:
            pass
        else:
            print("check error: temporary directory is inside the repository")
            return 1
        _write_outputs(build_scorecard(), temp_path)
        stored_path = Path(stored_dir)
        stored_files: set[str] = set()
        if stored_path.exists():
            stored_files = {
                path.relative_to(stored_path).as_posix()
                for path in stored_path.rglob("*")
                if path.is_file()
            }
        generated_files = {
            path.relative_to(temp_path).as_posix()
            for path in temp_path.rglob("*")
            if path.is_file()
        }
        missing = sorted(generated_files - stored_files)
        extra = sorted(stored_files - generated_files)
        differing = sorted(
            name
            for name in stored_files & generated_files
            if (stored_path / name).read_bytes()
            != (temp_path / name).read_bytes()
        )
        if missing or extra or differing:
            if missing:
                print("missing: " + ", ".join(missing))
            if extra:
                print("extra: " + ", ".join(extra))
            if differing:
                print("differing: " + ", ".join(differing))
            print("check failed")
            return 1
        print(
            f"check passed: {len(generated_files)} files match byte-for-byte"
        )
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Offline deterministic driver for the Austrian diagnostic under both controls."
        )
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="write scorecard.json and report.md into this directory",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=(
            "regenerate into a fresh temporary directory outside the repository "
            "and compare byte-for-byte with stored results"
        ),
    )
    args = parser.parse_args(argv)
    if args.check and args.output_dir is not None:
        parser.error("--check cannot be combined with --output-dir")
    if args.check:
        return _check_regeneration(HERE / "results")
    output_dir = args.output_dir if args.output_dir is not None else HERE / "results"
    _write_outputs(build_scorecard(), output_dir)
    print("wrote scorecard.json and report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
