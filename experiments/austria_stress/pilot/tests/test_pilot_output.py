#!/usr/bin/env python3
"""The pilot report prints every handoff section 1-3 number with consistent relations."""

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
PILOT_SCRIPT = (
    REPO_ROOT / "experiments" / "austria_stress" / "pilot" / "pilot.py"
)

HEADINGS = (
    "Design (software assumptions and data sources)",
    "Exposure network (product 35 shock)",
    "Exposure scores (Spearman rank correlation)",
    "Common-mix diagnostic",
    "Leave-one-out full minus direct differences",
    "Annual price windows (direct, all tiers, difference)",
    "Food and printing",
    "Immediate-supplier decomposition and observed prices",
    "Published-number comparison (handoff sections 2-3)",
)

EXPECTED_LEAVE_ONE_OUT_DIVISIONS = [
    "C10", "C13", "C14", "C15", "C16", "C17", "C18", "C20", "C21", "C22",
    "C23", "C24", "C25", "C26", "C27", "C28", "C29", "C30", "C31", "C32",
    "C33",
]

EXPECTED_CHECK_ROWS = {
    "Price score: direct utility share d": ("0.622", "0.622"),
    "Volume score: direct utility share d": ("0.591", "0.591"),
    "Price score: common supplier mix": ("0.688", "0.688"),
    "Volume score: common supplier mix": ("0.566", "0.566"),
    "Price score: one supplier tier d + B.T d": ("0.697", "0.697"),
    "Volume score: one supplier tier d + B.T d": ("0.553", "0.553"),
    "Price score: all domestic tiers h": ("0.697", "0.697"),
    "Volume score: all domestic tiers h": ("0.553", "0.553"),
    "Common-mix remaining price-rank advantage (full - mix)": (
        "0.009",
        "0.009",
    ),
    "Full-minus-direct price score difference": ("+0.075", "+0.075"),
    "Full-minus-direct volume score difference": ("-0.038", "-0.038"),
    "Leave-one-out price difference minimum": ("+0.036", "+0.036"),
    "Leave-one-out price difference maximum": ("+0.089", "+0.089"),
    "Leave-one-out volume difference negative in every omission": (
        "yes",
        "yes",
    ),
    "Window 2017 vs 2016: direct price score": ("0.000", "0.000"),
    "Window 2017 vs 2016: all-tier price score": ("0.005", "0.005"),
    "Window 2017 vs 2016: price score difference": ("+0.005", "+0.005"),
    "Window 2018 vs 2017: direct price score": ("0.356", "0.356"),
    "Window 2018 vs 2017: all-tier price score": ("0.404", "0.404"),
    "Window 2018 vs 2017: price score difference": ("+0.048", "+0.048"),
    "Window 2019 vs 2018: direct price score": ("-0.330", "-0.330"),
    "Window 2019 vs 2018: all-tier price score": ("-0.225", "-0.225"),
    "Window 2019 vs 2018: price score difference": ("+0.105", "+0.105"),
    "Window 2022 vs 2020: direct price score": ("0.682", "0.682"),
    "Window 2022 vs 2020: all-tier price score": ("0.743", "0.743"),
    "Window 2022 vs 2020: price score difference": ("+0.061", "+0.061"),
    "Window 2023 vs 2022: direct price score": ("-0.383", "-0.383"),
    "Window 2023 vs 2022: all-tier price score": ("-0.344", "-0.344"),
    "Window 2023 vs 2022: price score difference": ("+0.039", "+0.039"),
    "Food C10 direct share (%)": ("1.65", "1.65"),
    "Food C10 all-tier sensitivity (%)": ("2.71", "2.71"),
    "Food C10 direct rank": ("7", "7"),
    "Food C10 full rank": ("5", "5"),
    "Food C10 observed price rise (%)": ("14.70", "14.70"),
    "Food C10 observed price rank": ("4", "4"),
    "Printing C18 direct share (%)": ("1.45", "1.45"),
    "Printing C18 all-tier sensitivity (%)": ("2.21", "2.21"),
    "Printing C18 direct rank": ("10", "10"),
    "Printing C18 full rank": ("7", "7"),
    "Printing C18 observed price rise (%)": ("2.82", "2.82"),
    "Printing C18 observed price rank": ("14", "14"),
    "Agriculture share of food indirect exposure (%)": ("48.6", "48.6"),
    "Paper share of printing indirect exposure (%)": ("55.6", "55.6"),
    "Paper C17 price rise 2022 vs 2021 (%)": ("28.52", "28.52"),
    "Utility D35 price rise 2022 vs 2021 (%)": ("49.35", "49.35"),
    "Food C10 direct utility share (cents per euro)": ("1.648", "1.648"),
    "Food C10 all-tier coefficient per euro": ("0.02705", "0.02705"),
    "Food modelled cost pressure (percentage points, about 1.34)": (
        "1.335",
        "1.34",
    ),
    "Table 34 max absolute discrepancy below 7e-11": (
        "6.941e-11",
        "< 7e-11",
    ),
    "Spectral radius of A": ("0.616", "0.616"),
}


def split_sections(text):
    lines = text.splitlines()
    sections = {}
    current = None
    index = 0
    while index < len(lines):
        line = lines[index]
        if line in HEADINGS:
            assert line not in sections, f"duplicate section heading: {line!r}"
            assert index + 1 < len(lines), f"section heading without underline: {line!r}"
            assert re.fullmatch(r"-{3,}", lines[index + 1]), (
                f"section heading underline is malformed: {lines[index + 1]!r}"
            )
            current = line
            sections[current] = []
            index += 2
            continue
        if current is None:
            index += 1
            continue
        sections[current].append(line)
        index += 1
    for heading in HEADINGS:
        assert heading in sections, f"missing report section: {heading!r}"
    return sections


def parse_fields(lines, patterns, name):
    values = {}
    for line in lines:
        if not line.strip():
            continue
        for key, pattern in patterns:
            match = re.fullmatch(pattern, line)
            if match:
                assert key not in values, f"{name}: duplicate line for {key}"
                values[key] = match.groups()
                break
        else:
            raise AssertionError(f"{name}: unexpected or unparsable line: {line!r}")
    for key, _ in patterns:
        assert key in values, f"{name}: missing line for {key}"
    return values


def parse_scores(lines):
    rows = {}
    header_seen = False
    diff_price = None
    diff_volume = None
    for line in lines:
        if not line.strip():
            continue
        if re.fullmatch(r"Exposure\s+Price\s+Volume", line):
            assert not header_seen, "exposure scores: duplicate header row"
            header_seen = True
            continue
        match = re.fullmatch(
            r"(Direct utility share d|Common supplier mix|"
            r"Direct plus one tier d \+ B\.T d|All domestic tiers h)"
            r"\s+([-+]?\d+\.\d{3})\s+([-+]?\d+\.\d{3})",
            line,
        )
        if match:
            label = match.group(1)
            assert label not in rows, f"exposure scores: duplicate row {label!r}"
            rows[label] = (match.group(2), match.group(3))
            continue
        match = re.fullmatch(
            r"Full minus direct \(price\): ([-+]?\d+\.\d{3})", line
        )
        if match:
            assert diff_price is None, "exposure scores: duplicate price difference"
            diff_price = match.group(1)
            continue
        match = re.fullmatch(
            r"Full minus direct \(volume\): ([-+]?\d+\.\d{3})", line
        )
        if match:
            assert diff_volume is None, "exposure scores: duplicate volume difference"
            diff_volume = match.group(1)
            continue
        raise AssertionError(f"exposure scores: unexpected or unparsable line: {line!r}")
    assert header_seen, "exposure scores: missing header row"
    assert diff_price is not None, "exposure scores: missing price difference line"
    assert diff_volume is not None, "exposure scores: missing volume difference line"
    return rows, diff_price, diff_volume


def parse_leave_one_out(lines):
    rows = []
    header_seen = False
    range_values = None
    negative_value = None
    for line in lines:
        if not line.strip():
            continue
        if re.fullmatch(r"Division\s+Price\s+Volume", line):
            assert not header_seen, "leave-one-out: duplicate header row"
            header_seen = True
            continue
        match = re.fullmatch(
            r"([A-Z]\d+)\s+([-+]?\d+\.\d{3})\s+([-+]?\d+\.\d{3})", line
        )
        if match:
            rows.append((match.group(1), match.group(2), match.group(3)))
            continue
        match = re.fullmatch(
            r"Price range: ([-+]?\d+\.\d{3}) to ([-+]?\d+\.\d{3}); "
            r"Volume range: ([-+]?\d+\.\d{3}) to ([-+]?\d+\.\d{3})",
            line,
        )
        if match:
            assert range_values is None, "leave-one-out: duplicate range line"
            range_values = match.groups()
            continue
        match = re.fullmatch(
            r"Volume difference negative in every omission: (yes|no)", line
        )
        if match:
            assert negative_value is None, "leave-one-out: duplicate negative line"
            negative_value = match.group(1)
            continue
        raise AssertionError(f"leave-one-out: unexpected or unparsable line: {line!r}")
    assert header_seen, "leave-one-out: missing header row"
    assert range_values is not None, "leave-one-out: missing range line"
    assert negative_value is not None, "leave-one-out: missing negative-omission line"
    return rows, range_values, negative_value


def parse_annual_windows(lines):
    rows = {}
    header_seen = False
    for line in lines:
        if not line.strip():
            continue
        if re.fullmatch(r"Window\s+Direct\s+All tiers\s+Difference", line):
            assert not header_seen, "annual windows: duplicate header row"
            header_seen = True
            continue
        match = re.fullmatch(
            r"(\d{4} vs \d{4})\s+([-+]?\d+\.\d{3})\s+([-+]?\d+\.\d{3})"
            r"\s+([-+]?\d+\.\d{3})",
            line,
        )
        if match:
            window = match.group(1)
            assert window not in rows, f"annual windows: duplicate row {window!r}"
            rows[window] = (match.group(2), match.group(3), match.group(4))
            continue
        raise AssertionError(f"annual windows: unexpected or unparsable line: {line!r}")
    assert header_seen, "annual windows: missing header row"
    return rows


def parse_food_and_printing(lines):
    rows = {}
    header_seen = False
    for line in lines:
        if not line.strip():
            continue
        if re.fullmatch(
            r"Division\s+Direct share\s+All-tier\s+Direct rank -> full rank"
            r"\s+Observed price rise and rank",
            line,
        ):
            assert not header_seen, "food and printing: duplicate header row"
            header_seen = True
            continue
        match = re.fullmatch(
            r"(Food C10|Printing C18)\s+([0-9.]+)%\s+([0-9.]+)%\s+"
            r"(\d+) -> (\d+)\s+([0-9.]+)%, (\d+)th",
            line,
        )
        if match:
            label = match.group(1)
            assert label not in rows, f"food and printing: duplicate row {label!r}"
            rows[label] = match.groups()[1:]
            continue
        raise AssertionError(
            f"food and printing: unexpected or unparsable line: {line!r}"
        )
    assert header_seen, "food and printing: missing header row"
    return rows


def parse_published_comparison(lines):
    header_index = None
    for index, line in enumerate(lines):
        if re.fullmatch(r"Quantity\s+Observed\s+Published\s+Status\s*", line):
            header_index = index
            break
    assert header_index is not None, "published comparison: missing header row"
    rows = {}
    order = []
    summary_lines = []
    in_summary = False
    for line in lines[header_index + 1:]:
        if not line.strip():
            in_summary = True
            continue
        if in_summary:
            summary_lines.append(line)
            continue
        assert not line.startswith("MISMATCH"), (
            f"published comparison: mismatch detail line: {line!r}"
        )
        match = re.fullmatch(
            r"(?P<label>.+?)\s+(?P<observed>\S+)\s+"
            r"(?P<published>< 7e-11|\S+)\s+(?P<status>ok|MISMATCH)\s*",
            line,
        )
        assert match is not None, (
            f"published comparison: unexpected or unparsable row: {line!r}"
        )
        label = match.group("label")
        assert label not in rows, f"published comparison: duplicate row {label!r}"
        rows[label] = (
            match.group("observed"),
            match.group("published"),
            match.group("status"),
        )
        order.append(label)
    return rows, order, summary_lines


def parse_report(text):
    sections = split_sections(text)
    network = parse_fields(
        sections["Exposure network (product 35 shock)"],
        (
            ("product", r"Product (\d+) index: (\d+)"),
            ("remaining", r"Remaining products N: (\d+)"),
            (
                "food_direct",
                r"Food C10 direct domestic utility share: (\S+) cents per euro",
            ),
            (
                "table34",
                r"Table 34 max absolute discrepancy: (\S+) \(threshold < (\S+)\)",
            ),
            ("spectral", r"Spectral radius of A: (\S+)"),
        ),
        "exposure network",
    )
    scores, diff_price, diff_volume = parse_scores(
        sections["Exposure scores (Spearman rank correlation)"]
    )
    common_mix = parse_fields(
        sections["Common-mix diagnostic"],
        (
            (
                "remaining_advantage",
                r"Remaining price-rank advantage \(full - common mix\): (\S+)",
            ),
        ),
        "common-mix diagnostic",
    )
    leave_one_out = parse_leave_one_out(
        sections["Leave-one-out full minus direct differences"]
    )
    annual = parse_annual_windows(
        sections["Annual price windows (direct, all tiers, difference)"]
    )
    food = parse_food_and_printing(sections["Food and printing"])
    immediate = parse_fields(
        sections["Immediate-supplier decomposition and observed prices"],
        (
            (
                "agriculture",
                r"Agriculture share of food indirect exposure: (\S+)%",
            ),
            ("paper", r"Paper share of printing indirect exposure: (\S+)%"),
            ("paper_price", r"Paper C17 price rise 2022 vs 2021: (\S+)%"),
            ("utility_price", r"Utility D35 price rise 2022 vs 2021: (\S+)%"),
            (
                "coefficient",
                r"Food C10 all-tier coefficient per euro: (\S+)",
            ),
            (
                "pressure",
                r"Food modelled cost pressure: (\S+) \* (\S+)% = about "
                r"(\S+) percentage points",
            ),
        ),
        "immediate-supplier decomposition",
    )
    published, published_order, summary_lines = parse_published_comparison(
        sections["Published-number comparison (handoff sections 2-3)"]
    )
    return {
        "network": network,
        "scores": scores,
        "diff_price": diff_price,
        "diff_volume": diff_volume,
        "common_mix": common_mix,
        "leave_one_out": leave_one_out,
        "annual": annual,
        "food": food,
        "immediate": immediate,
        "published": published,
        "published_order": published_order,
        "summary_lines": summary_lines,
        "last_line": text.splitlines()[-1],
    }


def assert_network(network):
    code, index = network["product"]
    assert code == "35", f"Product code: expected '35', got {code!r}"
    assert index == "28", f"Product 35 index: expected '28', got {index!r}"
    remaining = network["remaining"][0]
    assert remaining == "73", f"Remaining products N: expected '73', got {remaining!r}"

    food_direct = network["food_direct"][0]
    assert food_direct == "1.648", (
        f"Food C10 direct share: expected '1.648', got {food_direct!r}"
    )
    assert float(food_direct) == 1.648

    observed, threshold = network["table34"]
    assert observed == "6.941e-11", (
        f"Table 34 discrepancy observed: expected '6.941e-11', got {observed!r}"
    )
    assert float(observed) == 6.941e-11
    assert threshold == "7e-11", (
        f"Table 34 discrepancy threshold: expected '7e-11', got {threshold!r}"
    )
    assert float(threshold) == 7e-11
    assert float(observed) < float(threshold), (
        f"Table 34 discrepancy {observed} is not below threshold {threshold}"
    )

    spectral = network["spectral"][0]
    assert spectral == "0.616", (
        f"Spectral radius of A: expected printed value '0.616', got {spectral!r}"
    )
    assert float(spectral) == 0.616


def assert_scores(scores, diff_price, diff_volume):
    expected = {
        "Direct utility share d": ("0.622", "0.591"),
        "Common supplier mix": ("0.688", "0.566"),
        "Direct plus one tier d + B.T d": ("0.697", "0.553"),
        "All domestic tiers h": ("0.697", "0.553"),
    }
    assert set(scores) == set(expected), (
        f"exposure score rows: expected {sorted(expected)}, got {sorted(scores)}"
    )
    for label, expected_row in expected.items():
        price_token, volume_token = scores[label]
        assert (price_token, volume_token) == expected_row, (
            f"score row {label!r}: expected {expected_row}, "
            f"got {(price_token, volume_token)}"
        )
        assert float(price_token) == float(expected_row[0])
        assert float(volume_token) == float(expected_row[1])

    assert diff_price == "+0.075", (
        f"Full minus direct (price): expected '+0.075', got {diff_price!r}"
    )
    assert float(diff_price) == 0.075
    assert diff_volume == "-0.038", (
        f"Full minus direct (volume): expected '-0.038', got {diff_volume!r}"
    )
    assert float(diff_volume) == -0.038

    direct_price = float(scores["Direct utility share d"][0])
    direct_volume = float(scores["Direct utility share d"][1])
    all_price = float(scores["All domestic tiers h"][0])
    all_volume = float(scores["All domestic tiers h"][1])
    assert round(all_price - direct_price, 3) == 0.075, (
        f"all-tier minus direct price {all_price - direct_price} does not round to 0.075"
    )
    assert abs((all_price - direct_price) - 0.075) <= 1.5e-3
    assert round(all_volume - direct_volume, 3) == -0.038, (
        f"all-tier minus direct volume {all_volume - direct_volume} does not round to -0.038"
    )
    assert abs((all_volume - direct_volume) - (-0.038)) <= 1.5e-3


def assert_common_mix(common_mix, scores):
    advantage = common_mix["remaining_advantage"][0]
    assert advantage == "0.009", (
        f"Remaining price-rank advantage: expected '0.009', got {advantage!r}"
    )
    assert float(advantage) == 0.009
    all_price = float(scores["All domestic tiers h"][0])
    common_price = float(scores["Common supplier mix"][0])
    assert abs((all_price - common_price) - float(advantage)) <= 1.5e-3, (
        f"all-tier minus common-mix price {all_price - common_price} "
        f"does not match printed advantage {advantage}"
    )


def assert_leave_one_out(leave_one_out):
    rows, range_values, negative_value = leave_one_out
    divisions = [division for division, _, _ in rows]
    assert divisions == EXPECTED_LEAVE_ONE_OUT_DIVISIONS, (
        f"leave-one-out divisions: expected {EXPECTED_LEAVE_ONE_OUT_DIVISIONS}, "
        f"got {divisions}"
    )
    prices = {division: price for division, price, _ in rows}
    volumes = {division: volume for division, _, volume in rows}
    for division, price_token, volume_token in rows:
        price = float(price_token)
        volume = float(volume_token)
        assert price > 0.0, f"leave-one-out price for {division} is not positive: {price_token}"
        assert volume < 0.0, f"leave-one-out volume for {division} is not negative: {volume_token}"
        assert 0.036 <= price <= 0.089, (
            f"leave-one-out price for {division} outside printed range: {price_token}"
        )
        assert -0.068 <= volume <= -0.018, (
            f"leave-one-out volume for {division} outside printed range: {volume_token}"
        )

    min_price = min(float(value) for value in prices.values())
    max_price = max(float(value) for value in prices.values())
    min_volume = min(float(value) for value in volumes.values())
    max_volume = max(float(value) for value in volumes.values())
    min_price_token = min(prices.values(), key=float)
    max_price_token = max(prices.values(), key=float)
    min_volume_token = min(volumes.values(), key=float)
    max_volume_token = max(volumes.values(), key=float)
    assert min_price == 0.036 and min_price_token == "+0.036", (
        f"leave-one-out price minimum: expected '+0.036', got {min_price_token!r}"
    )
    assert max_price == 0.089 and max_price_token == "+0.089", (
        f"leave-one-out price maximum: expected '+0.089', got {max_price_token!r}"
    )
    assert min_volume == -0.068 and min_volume_token == "-0.068", (
        f"leave-one-out volume minimum: expected '-0.068', got {min_volume_token!r}"
    )
    assert max_volume == -0.018 and max_volume_token == "-0.018", (
        f"leave-one-out volume maximum: expected '-0.018', got {max_volume_token!r}"
    )

    price_min_bound, price_max_bound, volume_min_bound, volume_max_bound = (
        range_values
    )
    assert price_min_bound == min_price_token and float(price_min_bound) == min_price
    assert price_max_bound == max_price_token and float(price_max_bound) == max_price
    assert volume_min_bound == min_volume_token and float(volume_min_bound) == min_volume
    assert volume_max_bound == max_volume_token and float(volume_max_bound) == max_volume

    assert negative_value == "yes", (
        f"volume negative in every omission: expected 'yes', got {negative_value!r}"
    )
    assert all(float(volume) < 0.0 for volume in volumes.values())


def assert_annual_windows(annual):
    expected = {
        "2017 vs 2016": ("0.000", "0.005", "+0.005"),
        "2018 vs 2017": ("0.356", "0.404", "+0.048"),
        "2019 vs 2018": ("-0.330", "-0.225", "+0.105"),
        "2022 vs 2020": ("0.682", "0.743", "+0.061"),
        "2023 vs 2022": ("-0.383", "-0.344", "+0.039"),
    }
    assert len(annual) == 5, f"annual windows: expected 5 rows, got {len(annual)}"
    assert set(annual) == set(expected), (
        f"annual windows: expected {sorted(expected)}, got {sorted(annual)}"
    )
    for window, expected_row in expected.items():
        direct_token, all_token, difference_token = annual[window]
        assert (direct_token, all_token, difference_token) == expected_row, (
            f"annual window {window}: expected {expected_row}, "
            f"got {(direct_token, all_token, difference_token)}"
        )
        assert float(direct_token) == float(expected_row[0])
        assert float(all_token) == float(expected_row[1])
        assert float(difference_token) == float(expected_row[2])
        assert abs(
            (float(all_token) - float(direct_token)) - float(difference_token)
        ) <= 1.5e-3, (
            f"annual window {window}: difference {difference_token} does not match "
            f"all-tier {all_token} minus direct {direct_token}"
        )


def assert_food_and_printing(food):
    expected = {
        "Food C10": ("1.65", "2.71", "7", "5", "14.70", "4"),
        "Printing C18": ("1.45", "2.21", "10", "7", "2.82", "14"),
    }
    assert set(food) == set(expected), (
        f"food and printing rows: expected {sorted(expected)}, got {sorted(food)}"
    )
    for label, expected_row in expected.items():
        (
            direct_share,
            all_tier,
            direct_rank,
            full_rank,
            price_rise,
            price_rank,
        ) = food[label]
        parsed = (
            direct_share,
            all_tier,
            direct_rank,
            full_rank,
            price_rise,
            price_rank,
        )
        assert parsed == expected_row, (
            f"{label}: expected {expected_row}, got {parsed}"
        )
        assert float(direct_share) == float(expected_row[0])
        assert float(all_tier) == float(expected_row[1])
        assert int(direct_rank) == int(expected_row[2])
        assert int(full_rank) == int(expected_row[3])
        assert float(price_rise) == float(expected_row[4])
        assert int(price_rank) == int(expected_row[5])


def assert_immediate(immediate):
    agriculture = immediate["agriculture"][0]
    assert agriculture == "48.6", (
        f"Agriculture share: expected '48.6', got {agriculture!r}"
    )
    assert float(agriculture) == 48.6
    paper = immediate["paper"][0]
    assert paper == "55.6", f"Paper share: expected '55.6', got {paper!r}"
    assert float(paper) == 55.6
    paper_price = immediate["paper_price"][0]
    assert paper_price == "28.52", (
        f"Paper C17 price rise: expected '28.52', got {paper_price!r}"
    )
    assert float(paper_price) == 28.52
    utility_price = immediate["utility_price"][0]
    assert utility_price == "49.35", (
        f"Utility D35 price rise: expected '49.35', got {utility_price!r}"
    )
    assert float(utility_price) == 49.35
    coefficient = immediate["coefficient"][0]
    assert coefficient == "0.02705", (
        f"Food all-tier coefficient: expected '0.02705', got {coefficient!r}"
    )
    assert float(coefficient) == 0.02705

    pressure_coefficient, pressure_rate, pressure_result = immediate["pressure"]
    assert pressure_coefficient == "0.02705", (
        f"Food cost pressure coefficient: expected '0.02705', "
        f"got {pressure_coefficient!r}"
    )
    assert pressure_rate == "49.35", (
        f"Food cost pressure rate: expected '49.35', got {pressure_rate!r}"
    )
    assert pressure_result == "1.335", (
        f"Food cost pressure result: expected '1.335', got {pressure_result!r}"
    )
    assert abs(float(pressure_result) - 1.34) <= 0.01, (
        f"Food cost pressure {pressure_result} is not within 0.01 of published 1.34"
    )
    assert abs(
        (float(pressure_coefficient) * float(pressure_rate))
        - float(pressure_result)
    ) <= 1.0e-3, (
        f"Food cost pressure relation failed: {pressure_coefficient} * "
        f"{pressure_rate} vs {pressure_result}"
    )
    assert pressure_coefficient == coefficient
    assert pressure_rate == utility_price


def assert_published(published, published_order, summary_lines, last_line):
    assert len(published) == 50, (
        f"published comparison: expected 50 rows, got {len(published)}"
    )
    assert len(published_order) == 50, (
        f"published comparison order: expected 50 rows, got {len(published_order)}"
    )
    assert set(published) == set(EXPECTED_CHECK_ROWS), (
        "published comparison labels differ from the expected 50: "
        f"missing {sorted(set(EXPECTED_CHECK_ROWS) - set(published))}, "
        f"extra {sorted(set(published) - set(EXPECTED_CHECK_ROWS))}"
    )
    for label, (observed, published_value, status) in published.items():
        expected_observed, expected_published = EXPECTED_CHECK_ROWS[label]
        assert (observed, published_value) == (
            expected_observed,
            expected_published,
        ), (
            f"published row {label!r}: expected "
            f"{(expected_observed, expected_published)}, "
            f"got {(observed, published_value)}"
        )
        assert status == "ok", (
            f"published row {label!r}: expected status 'ok', got {status!r}"
        )
    assert summary_lines == ["Published-number comparison: all 50 checks ok"], (
        f"published comparison summary: got {summary_lines!r}"
    )
    assert last_line == "Published-number comparison: all 50 checks ok", (
        f"final report line: got {last_line!r}"
    )


def main():
    assert PILOT_SCRIPT.is_file(), f"pilot script is missing: {PILOT_SCRIPT}"
    completed = subprocess.run(
        [sys.executable, str(PILOT_SCRIPT)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, (
        f"pilot script exited {completed.returncode}; stderr: {completed.stderr!r}"
    )
    report = parse_report(completed.stdout)
    assert_network(report["network"])
    assert_scores(report["scores"], report["diff_price"], report["diff_volume"])
    assert_common_mix(report["common_mix"], report["scores"])
    assert_leave_one_out(report["leave_one_out"])
    assert_annual_windows(report["annual"])
    assert_food_and_printing(report["food"])
    assert_immediate(report["immediate"])
    assert_published(
        report["published"],
        report["published_order"],
        report["summary_lines"],
        report["last_line"],
    )
    print(
        "ok: pilot report matches all 50 published checks and parsed internal relations"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
