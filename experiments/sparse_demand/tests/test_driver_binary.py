#!/usr/bin/env python3
"""A clean --check run reports binary pairs, canonical order and human report."""

import itertools
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CHECK_NAMES = (
    "x_nonnegative",
    "p_nonnegative",
    "primal_feasible",
    "dual_feasible",
    "duality_gap",
    "primal_objective_vs_expected",
    "dual_objective_vs_expected",
)

GAP_NAMES = (
    "max_duality_gap_relative",
    "max_objective_gap",
)

EXPECTED_COUNTS = {
    "binary_pairs": 3045,
    "binary_pairs_checked": 3045,
    "binary_pairs_passed": 3045,
    "general_cases": 132,
    "general_cases_checked": 132,
    "general_cases_passed": 132,
    "exact_certificate_rows": 4,
    "exact_rows_passed": 4,
    "total_cases": 3181,
    "failed_cases": 0,
}

EXPECTED_DETERMINISM = {
    "canonical_order": ["n", "k", "suite", "within_suite"],
    "suite_order": ["binary", "general", "exact"],
    "binary_order": ["subset_size", "lexicographic_subset"],
    "general_order": ["unequal", "fractional", "zero", "tie"],
    "random_sampling": False,
    "timestamp_free": True,
}

GENERAL_KINDS = ("unequal", "fractional", "zero", "tie")

FORBIDDEN_KEY_TERMS = (
    "timestamp",
    "time",
    "date",
    "random",
    "uuid",
    "nonce",
    "created",
    "generated",
)

ISO_DATETIME_RE = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}")


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def format_number(value):
    if value is None:
        return "none"
    return f"{float(value):.12g}"


def parse_json_bytes(raw, label):
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise AssertionError(
            f"{label} is not valid JSON: {exc}"
        ) from exc


def check_bounds(entries, expected_keys, label, abs_tol, rel_tol):
    assert isinstance(entries, dict), (
        f"{label} is not a JSON object: {entries!r}"
    )
    for key in expected_keys:
        assert key in entries, f"missing {label} entry {key!r}"
    for key, entry in entries.items():
        assert isinstance(entry, dict), (
            f"{label} entry {key!r} is not a JSON object: {entry!r}"
        )
        value = entry.get("value")
        scale = entry.get("scale")
        assert is_number(value), (
            f"{label} entry {key!r} value is not numeric: {value!r}"
        )
        assert is_number(scale), (
            f"{label} entry {key!r} scale is not numeric: {scale!r}"
        )
        bound = abs_tol + rel_tol * scale
        assert value <= bound, (
            f"{label} entry {key!r} value {value!r} exceeds "
            f"abs + rel * scale = {bound!r} with scale {scale!r}"
        )


def audit_timestamp_free(value, key_path=()):
    if isinstance(value, dict):
        for key, child in value.items():
            next_path = key_path + (key,)
            allowed = (
                key_path == ("determinism",)
                and key in ("random_sampling", "timestamp_free")
            )
            if not allowed:
                lowered = key.lower()
                assert lowered != "timestamp", (
                    f"forbidden timestamp key at "
                    f"{'.'.join(str(part) for part in next_path)}"
                )
                for term in FORBIDDEN_KEY_TERMS:
                    assert term not in lowered, (
                        f"forbidden key term {term!r} in "
                        f"{'.'.join(str(part) for part in next_path)}"
                    )
            audit_timestamp_free(child, next_path)
    elif isinstance(value, list):
        for item in value:
            audit_timestamp_free(item, key_path)
    elif isinstance(value, str):
        assert ISO_DATETIME_RE.search(value) is None, (
            f"ISO datetime string found in report: {value!r}"
        )


def canonical_case_ids():
    case_ids = []
    for n in range(3, 9):
        for k in range(1, n + 1):
            if k <= n - 1:
                for size in range(1, n + 1):
                    for subset in itertools.combinations(range(n), size):
                        case_ids.append(
                            f"binary-n{n}-k{k}-"
                            f"S{'-'.join(str(index) for index in subset)}"
                        )
            for kind in GENERAL_KINDS:
                case_ids.append(f"general-n{n}-k{k}-{kind}")
    for row_index in range(4):
        case_ids.append(f"exact-n3-k2-row{row_index}")
    return case_ids


def expected_human_report(report):
    lines = []
    lines.append("sparse-demand LP certificate driver (Economy II)")
    tolerances = report["tolerances"]
    lines.append(
        "tolerances: abs="
        f"{format_number(tolerances['abs'])} "
        f"rel={format_number(tolerances['rel'])}"
    )
    counts = report["counts"]
    lines.append(
        f"binary pairs: {counts['binary_pairs_passed']}/"
        f"{counts['binary_pairs_checked']} passed "
        f"(enumerated {counts['binary_pairs']}, "
        f"{counts['binary_pairs']:,})"
    )
    lines.append(
        f"general cases: {counts['general_cases_passed']}/"
        f"{counts['general_cases_checked']} passed "
        f"(enumerated {counts['general_cases']})"
    )
    lines.append(
        f"exact rows: {counts['exact_rows_passed']}/"
        f"{counts['exact_certificate_rows']} passed"
    )
    lines.append(
        f"total cases: {counts['total_cases']}, "
        f"failed cases: {counts['failed_cases']}"
    )
    lines.append(f"overall status: {report['status']}")
    lines.append(f"solver: {report['solver']['solver_version']}")
    lines.append(f"injection: {report['injection']}")
    lines.append(f"failure injection: {report['failure_injection']}")
    lines.append("maximum violations:")
    for name in CHECK_NAMES:
        entry = report["max_violations"][name]
        lines.append(
            f"  {name}: {format_number(entry['value'])} "
            f"(case {entry['case_id']})"
        )
    lines.append("maximum gaps:")
    for name in GAP_NAMES:
        entry = report["max_gaps"][name]
        lines.append(
            f"  {name}: {format_number(entry['value'])} "
            f"(case {entry['case_id']})"
        )
    smallest = report.get("smallest_failing_case")
    if smallest is not None:
        lines.append(f"smallest failing case: {smallest['case_id']}")
        lines.append(
            "failed checks: " + ", ".join(smallest["failed_checks"])
        )
    if report.get("failure_report_path"):
        lines.append(f"failure report: {report['failure_report_path']}")
    return "\n".join(lines) + "\n"


def check_clean_report(report, label):
    assert report.get("status") == "pass", (
        f"{label} report status is {report.get('status')!r}"
    )
    assert report.get("injection") == "none", (
        f"{label} report injection is {report.get('injection')!r}"
    )
    assert report.get("failure_injection") == "none", (
        f"{label} report failure_injection is "
        f"{report.get('failure_injection')!r}, expected 'none'"
    )
    assert report.get("smallest_failing_case") is None, (
        f"{label} report smallest_failing_case is "
        f"{report.get('smallest_failing_case')!r}, expected None"
    )
    assert report.get("failure_report_path") is None, (
        f"{label} report failure_report_path is "
        f"{report.get('failure_report_path')!r}, expected None"
    )
    counts = report.get("counts")
    assert isinstance(counts, dict), (
        f"{label} counts is not a JSON object: {counts!r}"
    )
    for field, expected in EXPECTED_COUNTS.items():
        observed = counts.get(field)
        assert observed == expected, (
            f"{label} counts.{field} is {observed!r}, expected {expected}"
        )
    tolerances = report.get("tolerances")
    assert isinstance(tolerances, dict), (
        f"{label} tolerances is not a JSON object: {tolerances!r}"
    )
    abs_tol = tolerances.get("abs")
    rel_tol = tolerances.get("rel")
    assert is_number(abs_tol), (
        f"{label} absolute tolerance is not numeric: {abs_tol!r}"
    )
    assert is_number(rel_tol), (
        f"{label} relative tolerance is not numeric: {rel_tol!r}"
    )
    check_bounds(
        report.get("max_violations"),
        CHECK_NAMES,
        f"{label} max_violations",
        abs_tol,
        rel_tol,
    )
    check_bounds(
        report.get("max_gaps"),
        GAP_NAMES,
        f"{label} max_gaps",
        abs_tol,
        rel_tol,
    )
    solver = report.get("solver")
    assert isinstance(solver, dict), (
        f"{label} solver is not a JSON object: {solver!r}"
    )
    for field in ("scipy_version", "numpy_version", "solver_version"):
        value = solver.get(field)
        assert isinstance(value, str) and value.strip() != "", (
            f"{label} solver.{field} is not a nonempty string: {value!r}"
        )
    assert solver["scipy_version"] in solver["solver_version"], (
        f"{label} solver_version {solver['solver_version']!r} does not "
        f"include scipy version {solver['scipy_version']!r}"
    )
    assert solver["numpy_version"] in solver["solver_version"], (
        f"{label} solver_version {solver['solver_version']!r} does not "
        f"include numpy version {solver['numpy_version']!r}"
    )
    determinism = report.get("determinism")
    assert determinism == EXPECTED_DETERMINISM, (
        f"{label} determinism is {determinism!r}, "
        f"expected {EXPECTED_DETERMINISM!r}"
    )
    assert report.get("seed") is None, (
        f"{label} seed is {report.get('seed')!r}, expected None"
    )
    assert report.get("seed_note") == (
        "deterministic enumeration; no random sampling"
    ), f"{label} seed_note is {report.get('seed_note')!r}"
    audit_timestamp_free(report)


def run_clean(
    label,
    command,
    cwd,
    report_path,
    report_text_path,
    expected_ids,
    failure_path=None,
    default_failure_path=None,
):
    proc = subprocess.run(command, cwd=cwd, capture_output=True)
    assert proc.returncode == 0, (
        f"{label} clean driver --check exited with {proc.returncode}\n"
        f"command: {command}\n"
        f"stdout:\n{proc.stdout.decode('utf-8', 'replace')}\n"
        f"stderr:\n{proc.stderr.decode('utf-8', 'replace')}\n"
    )
    assert report_path.is_file(), (
        f"{label} JSON report was not written to {report_path}"
    )
    assert report_text_path.is_file(), (
        f"{label} human report was not written to {report_text_path}"
    )
    if failure_path is not None:
        assert not failure_path.exists(), (
            f"{label} wrote the explicit failure report despite a clean "
            f"run: {failure_path}"
        )
    if default_failure_path is not None:
        assert not default_failure_path.exists(), (
            f"{label} wrote the default failure report despite a clean "
            f"run: {default_failure_path}"
        )
    report_bytes = report_path.read_bytes()
    report_text_bytes = report_text_path.read_bytes()
    report = parse_json_bytes(report_bytes, f"{label} JSON report")
    check_clean_report(report, label)
    expected_text = expected_human_report(report).encode("utf-8")
    assert report_text_bytes == proc.stdout == expected_text, (
        f"{label} human report file or stdout does not match the expected "
        f"text built from the JSON report\ncommand: {command}\n"
    )
    assert (
        ISO_DATETIME_RE.search(report_text_bytes.decode("utf-8")) is None
    ), f"{label} human report contains an ISO datetime"
    observed_ids = report.get("evaluated_case_ids")
    assert isinstance(observed_ids, list), (
        f"{label} report evaluated_case_ids is not a JSON array: "
        f"{observed_ids!r}"
    )
    assert observed_ids == expected_ids, (
        f"{label} evaluated_case_ids does not equal the canonical sequence "
        f"(observed {len(observed_ids)} ids, expected "
        f"{len(expected_ids)})"
    )
    return report_bytes, report_text_bytes, proc.stdout


def main():
    repo_root = Path(__file__).resolve().parents[3]
    driver = repo_root / "experiments" / "sparse_demand" / "driver.py"
    with tempfile.TemporaryDirectory() as temp_dir:
        output_root = Path(temp_dir)
        report_path = output_root / "report.json"
        report_text_path = output_root / "report.txt"
        failure_path = output_root / "failure.json"
        default_failure_path = output_root / "sparse_demand_failure.json"
        expected_ids = canonical_case_ids()

        command1 = [
            sys.executable,
            str(driver),
            "--check",
            "--json",
            str(report_path),
            "--report",
            str(report_text_path),
            "--failure-report",
            str(failure_path),
        ]
        bytes1, text1, stdout1 = run_clean(
            "run 1",
            command1,
            output_root,
            report_path,
            report_text_path,
            expected_ids,
            failure_path=failure_path,
        )

        command2a = [
            sys.executable,
            str(driver),
            "--check",
            "--inject-wrong-certificate",
            "none",
            "--json",
            str(report_path),
            "--report",
            str(report_text_path),
        ]
        bytes2a, text2a, stdout2a = run_clean(
            "run 2a",
            command2a,
            output_root,
            report_path,
            report_text_path,
            expected_ids,
            default_failure_path=default_failure_path,
        )

        command2b = [
            sys.executable,
            str(driver),
            "--check",
            "--inject-failure",
            "none",
            "--json",
            str(report_path),
            "--report",
            str(report_text_path),
        ]
        bytes2b, text2b, stdout2b = run_clean(
            "run 2b",
            command2b,
            output_root,
            report_path,
            report_text_path,
            expected_ids,
            default_failure_path=default_failure_path,
        )

        assert bytes2a == bytes1, (
            "run 1 and run 2a produced different JSON report bytes"
        )
        assert bytes2b == bytes1, (
            "run 1 and run 2b produced different JSON report bytes"
        )
        assert text2a == text1, (
            "run 1 and run 2a produced different human report bytes"
        )
        assert text2b == text1, (
            "run 1 and run 2b produced different human report bytes"
        )
        assert stdout2a == stdout1, (
            "run 1 and run 2a produced different stdout bytes"
        )
        assert stdout2b == stdout1, (
            "run 1 and run 2b produced different stdout bytes"
        )
    print(
        "ok: clean run reports 3181 canonical cases, human report and "
        "repeat bytes"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
