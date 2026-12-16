#!/usr/bin/env python3
"""The independent verifier prints a consistent report and runs without pilot.py."""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
PILOT_DIR = REPO_ROOT / "experiments" / "austria_stress" / "pilot"
VERIFY_SCRIPT = PILOT_DIR / "verify.py"
COMMON_DIR = REPO_ROOT / "experiments" / "austria_stress" / "common"

EXPECTED_CHECK_NAMES = (
    "Path-sum convergence within 10000 terms",
    "Path-sum recurrence residual at most 1e-12",
    "Official-inverse recurrence residual below 1e-10",
    "Table 34 max absolute discrepancy below 7e-11",
    "Spectral radius of A",
    "Food C10 h path-sum vs official-inverse",
    "Printing C18 h path-sum vs official-inverse",
)

CHECK_ROW = re.compile(r"^(PASS|FAIL) ([^:]+): (.*)$")
PLAIN_TAIL = re.compile(
    r"^(?P<obs>[^\s]+) (?P<op><=|<) (?P<thresh>[^\s]+)(?: \((?P<suffix>[^)]*)\))?$"
)
SPECTRAL_TAIL = re.compile(
    r"^(?P<printed>[0-9.]+) \(full (?P<full>[0-9.]+)\) "
    r"matches rounded (?P<thresh>[0-9.]+) and < (?P<limit>[0-9.]+)$"
)
SPECTRAL_OBS = re.compile(r"^(?P<printed>[0-9.]+) \(full (?P<full>[0-9.]+)\)$")
PAIR_SUFFIX = re.compile(
    r"^h_path=(?P<h_path>[0-9.]+), h_inv=(?P<h_inv>[0-9.]+)$"
)
TERMS_SUFFIX = re.compile(r"^terms=(?P<terms>\d+)$")
OVERALL_LINE = re.compile(
    r"^Overall status: (PASS|FAIL) \((\d+) (?:checks|failing checks)\)$"
)
EXIT_LINE = re.compile(r"^Exit code: (\d+)$")


def extract_unique(lines, pattern, label, flags=0):
    regex = re.compile(pattern, flags)
    matches = [regex.match(line) for line in lines]
    found = [match for match in matches if match is not None]
    assert len(found) == 1, (
        f"expected exactly one {label} line, found {len(found)}"
    )
    return found[0]


def extract_percent_heading(lines, label):
    regex = re.compile(
        r"^" + re.escape(label) + r": ([0-9.]+) \(([0-9.]+)%\)$"
    )
    found = [match for match in (regex.match(line) for line in lines) if match]
    assert len(found) == 1, (
        f"expected exactly one {label} line, found {len(found)}"
    )
    return float(found[0].group(1)), float(found[0].group(2))


def parse_header(lines):
    table32 = int(extract_unique(lines, r"^Table 32 product codes: (\d+)$", "Table 32 product codes").group(1))
    table34 = int(extract_unique(lines, r"^Table 34 product codes: (\d+)$", "Table 34 product codes").group(1))
    index = int(extract_unique(lines, r"^Product 35 index: (\d+)$", "Product 35 index").group(1))
    remaining = int(extract_unique(lines, r"^Remaining products N: (\d+)$", "Remaining products N").group(1))
    terms = int(extract_unique(lines, r"^Path-sum terms: (\d+)$", "Path-sum terms").group(1))
    final_term = float(
        extract_unique(
            lines,
            r"^Path-sum final term max abs: ([0-9.eE+-]+)$",
            "Path-sum final term max abs",
        ).group(1)
    )
    food_path = extract_percent_heading(lines, "Path-sum h Food C10")
    printing_path = extract_percent_heading(lines, "Path-sum h Printing C18")
    food_inv = extract_percent_heading(lines, "Official-inverse h Food C10")
    printing_inv = extract_percent_heading(lines, "Official-inverse h Printing C18")
    return {
        "table32_codes": table32,
        "table34_codes": table34,
        "product35_index": index,
        "remaining_N": remaining,
        "terms": terms,
        "final_term_max": final_term,
        "food_path": food_path,
        "printing_path": printing_path,
        "food_inv": food_inv,
        "printing_inv": printing_inv,
    }


def parse_check_tail(tail):
    matched_ok = tail.endswith(" ok")
    if matched_ok:
        tail = tail[: -len(" ok")]
    spectral = SPECTRAL_TAIL.match(tail)
    if spectral is not None:
        return {
            "passed_marker": matched_ok,
            "observed": f"{spectral.group('printed')} (full {spectral.group('full')})",
            "operator": "matches rounded",
            "threshold": spectral.group("thresh"),
            "threshold_value": float(spectral.group("thresh")),
            "limit_value": float(spectral.group("limit")),
            "suffix": None,
        }
    plain = PLAIN_TAIL.match(tail)
    assert plain is not None, f"unparsable check row tail: {tail!r}"
    observed = plain.group("obs")
    threshold = plain.group("thresh")
    return {
        "passed_marker": matched_ok,
        "observed": observed,
        "observed_value": float(observed),
        "operator": plain.group("op"),
        "threshold": threshold,
        "threshold_value": float(threshold),
        "suffix": plain.group("suffix"),
    }


def parse_checks(lines):
    checks_index = lines.index("Checks")
    assert checks_index + 1 < len(lines), "Checks section has no rule"
    assert lines[checks_index + 1] == "------", (
        f"Checks section rule is {lines[checks_index + 1]!r}"
    )
    rows = []
    unparsed = []
    for line in lines[checks_index + 2 :]:
        if line.strip() == "":
            break
        match = CHECK_ROW.match(line)
        if match is None:
            unparsed.append(line)
            continue
        status, name, tail = match.groups()
        rows.append(
            {
                "status": status,
                "name": name,
                **parse_check_tail(tail),
            }
        )
    assert not unparsed, f"unparsed check lines: {unparsed!r}"
    return rows


def parse_overall(lines):
    overall = [
        OVERALL_LINE.match(line)
        for line in lines
        if OVERALL_LINE.match(line)
    ]
    overall = [match for match in overall if match is not None]
    assert len(overall) == 1, f"expected one overall status line, found {len(overall)}"
    exits = [
        EXIT_LINE.match(line)
        for line in lines
        if EXIT_LINE.match(line)
    ]
    exits = [match for match in exits if match is not None]
    assert len(exits) == 1, f"expected one exit code line, found {len(exits)}"
    return {
        "status": overall[0].group(1),
        "count": int(overall[0].group(2)),
        "exit_code": int(exits[0].group(1)),
    }


def parse_report(text):
    lines = text.splitlines()
    return {
        "header": parse_header(lines),
        "checks": parse_checks(lines),
        "overall": parse_overall(lines),
    }


def assert_header(header):
    assert header["table32_codes"] == 74, header["table32_codes"]
    assert header["table34_codes"] == 74, header["table34_codes"]
    assert header["product35_index"] == 28, header["product35_index"]
    assert header["remaining_N"] == 73, header["remaining_N"]
    assert header["terms"] == 42, header["terms"]
    assert header["final_term_max"] < 1e-18, header["final_term_max"]

    for key in ("food_path", "printing_path", "food_inv", "printing_inv"):
        h_value, percent_value = header[key]
        assert abs(percent_value - h_value * 100.0) <= 1e-9, (
            key,
            h_value,
            percent_value,
        )

    food_path_h, food_inv_h = header["food_path"][0], header["food_inv"][0]
    printing_path_h = header["printing_path"][0]
    printing_inv_h = header["printing_inv"][0]
    assert round(food_path_h * 100.0, 2) == 2.71, food_path_h
    assert round(food_inv_h * 100.0, 2) == 2.71, food_inv_h
    assert round(printing_path_h * 100.0, 2) == 2.21, printing_path_h
    assert round(printing_inv_h * 100.0, 2) == 2.21, printing_inv_h
    assert round(food_path_h * 100.0, 2) == round(food_inv_h * 100.0, 2)
    assert round(printing_path_h * 100.0, 2) == round(printing_inv_h * 100.0, 2)


def assert_checks(checks, header):
    names = [row["name"] for row in checks]
    assert len(checks) == 7, f"expected 7 check rows, got {len(checks)}"
    assert len(set(names)) == len(names), f"duplicate check names: {names}"
    assert tuple(names) == EXPECTED_CHECK_NAMES, names

    for row in checks:
        assert row["status"] == "PASS", (
            f"check {row['name']!r} status is {row['status']!r}"
        )
        assert row["passed_marker"] is True, (
            f"check {row['name']!r} lacks the ok marker"
        )

    row1, row2, row3, row4, row5, row6, row7 = checks

    # 1. Path-sum convergence within 10000 terms
    assert row1["operator"] == "<", row1["operator"]
    assert row1["threshold_value"] == 1e-18, row1["threshold"]
    assert row1["observed_value"] < row1["threshold_value"], row1
    assert row1["suffix"] is not None, row1
    terms_match = TERMS_SUFFIX.match(row1["suffix"])
    assert terms_match is not None, row1["suffix"]
    parsed_terms = int(terms_match.group("terms"))
    assert parsed_terms == 42, parsed_terms
    assert header["terms"] == parsed_terms, (header["terms"], parsed_terms)

    # 2. Path-sum recurrence residual
    assert row2["operator"] == "<=", row2["operator"]
    assert row2["threshold_value"] == 1e-12, row2["threshold"]
    assert row2["observed_value"] <= row2["threshold_value"], row2

    # 3. Official-inverse recurrence residual
    assert row3["operator"] == "<", row3["operator"]
    assert row3["threshold_value"] == 1e-10, row3["threshold"]
    assert row3["observed_value"] < row3["threshold_value"], row3

    # 4. Table 34 maximum absolute discrepancy
    assert row4["operator"] == "<", row4["operator"]
    assert row4["threshold_value"] == 7e-11, row4["threshold"]
    assert row4["observed"] == "6.941e-11", row4["observed"]
    assert row4["observed_value"] == float("6.941e-11"), row4["observed"]
    assert row4["observed_value"] < row4["threshold_value"], row4

    # 5. Spectral radius of A
    assert row5["operator"] == "matches rounded", row5["operator"]
    spectral_obs = SPECTRAL_OBS.match(row5["observed"])
    assert spectral_obs is not None, row5["observed"]
    printed_radius = spectral_obs.group("printed")
    full_radius = float(spectral_obs.group("full"))
    assert printed_radius == "0.616", printed_radius
    assert full_radius == 0.615826173442722, full_radius
    assert f"{full_radius:.3f}" == printed_radius == "0.616"
    assert full_radius < 1.0, full_radius
    assert row5["threshold_value"] == 0.616, row5["threshold"]
    assert row5["limit_value"] == 1.0, row5["threshold"]

    # 6. Food C10 path-sum vs official-inverse
    food_path_h, food_inv_h = header["food_path"][0], header["food_inv"][0]
    assert row6["operator"] == "<", row6["operator"]
    assert row6["threshold_value"] == 7e-11, row6["threshold"]
    assert row6["observed_value"] < row6["threshold_value"], row6
    assert row6["suffix"] is not None, row6
    food_suffix = PAIR_SUFFIX.match(row6["suffix"])
    assert food_suffix is not None, row6["suffix"]
    suffix_food_path = float(food_suffix.group("h_path"))
    suffix_food_inv = float(food_suffix.group("h_inv"))
    assert suffix_food_path == food_path_h, (suffix_food_path, food_path_h)
    assert suffix_food_inv == food_inv_h, (suffix_food_inv, food_inv_h)
    assert round(suffix_food_path * 100.0, 2) == 2.71, suffix_food_path
    assert round(suffix_food_inv * 100.0, 2) == 2.71, suffix_food_inv

    # 7. Printing C18 path-sum vs official-inverse
    printing_path_h = header["printing_path"][0]
    printing_inv_h = header["printing_inv"][0]
    assert row7["operator"] == "<", row7["operator"]
    assert row7["threshold_value"] == 7e-11, row7["threshold"]
    assert row7["observed_value"] < row7["threshold_value"], row7
    assert row7["suffix"] is not None, row7
    printing_suffix = PAIR_SUFFIX.match(row7["suffix"])
    assert printing_suffix is not None, row7["suffix"]
    suffix_printing_path = float(printing_suffix.group("h_path"))
    suffix_printing_inv = float(printing_suffix.group("h_inv"))
    assert suffix_printing_path == printing_path_h, (
        suffix_printing_path,
        printing_path_h,
    )
    assert suffix_printing_inv == printing_inv_h, (
        suffix_printing_inv,
        printing_inv_h,
    )
    assert round(suffix_printing_path * 100.0, 2) == 2.21, suffix_printing_path
    assert round(suffix_printing_inv * 100.0, 2) == 2.21, suffix_printing_inv


def assert_invocation(result, label):
    assert result.returncode == 0, (
        f"{label}: exit status {result.returncode}, "
        f"stdout tail: {result.stdout[-500:]!r}"
    )
    assert "Traceback" not in result.stderr, (
        f"{label}: stderr contained a traceback: {result.stderr!r}"
    )
    parsed = parse_report(result.stdout)
    assert_header(parsed["header"])
    assert_checks(parsed["checks"], parsed["header"])
    assert parsed["overall"]["status"] == "PASS", parsed["overall"]
    assert parsed["overall"]["count"] == len(parsed["checks"]) == 7, parsed["overall"]
    assert parsed["overall"]["exit_code"] == 0, parsed["overall"]


def run_script(script_path, cwd):
    return subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )


def build_independence_tree(tmp_root):
    target_pilot = tmp_root / "experiments" / "austria_stress" / "pilot"
    target_common = tmp_root / "experiments" / "austria_stress" / "common"
    target_common.mkdir(parents=True)
    target_pilot.mkdir(parents=True)
    shutil.copy2(VERIFY_SCRIPT, target_pilot / "verify.py")
    for name in ("__init__.py", "io_tables.py", "crosswalk.py", "eurostat.py"):
        shutil.copy2(COMMON_DIR / name, target_common / name)
    shutil.copytree(PILOT_DIR / "extracts", target_pilot / "extracts")


def main():
    assert VERIFY_SCRIPT.is_file(), f"verify script is missing: {VERIFY_SCRIPT}"

    primary = run_script(VERIFY_SCRIPT, REPO_ROOT)

    with tempfile.TemporaryDirectory() as temp_dir:
        tmp_root = Path(temp_dir)
        build_independence_tree(tmp_root)
        temp_pilot = tmp_root / "experiments" / "austria_stress" / "pilot"
        assert not (temp_pilot / "pilot.py").exists(), "pilot.py present in copy"
        assert not (temp_pilot / "tests").exists(), "pilot tests present in copy"
        independent = run_script(temp_pilot / "verify.py", tmp_root)

    assert_invocation(primary, "primary")
    assert_invocation(independent, "independence copy")
    print("ok: verify report and independence copy pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
