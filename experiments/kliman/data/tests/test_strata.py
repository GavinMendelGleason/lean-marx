"""Published strata assignments follow the fixed row82/row94 quartile rule."""

from __future__ import annotations

from pathlib import Path
import importlib.util
import math
import re
import sys

sys.dont_write_bytecode = True

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
TABLES_PATH = ROOT / "experiments" / "kliman" / "data" / "tables.py"


def load_tables_module():
    spec = importlib.util.spec_from_file_location("kliman_tables_strata_validation", TABLES_PATH)
    assert spec is not None and spec.loader is not None, "could not create import spec for tables.py"
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def check_tied_share_tie_break(module) -> None:
    codes = ("10", "02", "03", "01", "11")
    share = np.array([0.5, 0.5, 0.5, 0.25, 0.75], dtype=float)
    strata, ranks, sizes, assignments = module.build_strata(codes, share)

    expected_order = ("01", "02", "03", "10", "11")
    actual_order = tuple(entry["cpa"] for entry in assignments)
    assert actual_order == expected_order, (
        f"tied shares must sort ascending by CPA string, got {actual_order}, expected {expected_order}"
    )
    assert sizes == (2, 1, 1, 1), (
        f"synthetic tied-share stratum sizes must be (2, 1, 1, 1), got {sizes}"
    )
    expected_strata = np.array([3, 1, 2, 1, 4], dtype=int)
    expected_ranks = np.array([3, 1, 2, 0, 4], dtype=int)
    assert np.array_equal(strata, expected_strata), (
        f"synthetic tied-share strata must be {expected_strata.tolist()}, got {strata.tolist()}"
    )
    assert np.array_equal(ranks, expected_ranks), (
        f"synthetic tied-share ranks must be {expected_ranks.tolist()}, got {ranks.tolist()}"
    )

    for position, entry in enumerate(assignments):
        expected_rank = position
        expected_stratum = 1 + (4 * expected_rank) // len(codes)
        index = codes.index(entry["cpa"])
        assert entry["rank"] == expected_rank, (
            f"assignment {position}: rank must be {expected_rank}, got {entry['rank']}"
        )
        assert entry["stratum"] == expected_stratum, (
            f"CPA {entry['cpa']}: rank {expected_rank} must map to stratum {expected_stratum}, "
            f"got {entry['stratum']}"
        )
        assert int(ranks[index]) == expected_rank, (
            f"ranks[{index}] for CPA {entry['cpa']} must be {expected_rank}, got {ranks[index]}"
        )
        assert int(strata[index]) == expected_stratum, (
            f"strata[{index}] for CPA {entry['cpa']} must be {expected_stratum}, got {strata[index]}"
        )
        assert math.isclose(float(entry["share"]), float(share[index]), rel_tol=0.0, abs_tol=0.0), (
            f"CPA {entry['cpa']}: share must match input {share[index]}, got {entry['share']}"
        )
        expected_entry = {
            "cpa": entry["cpa"],
            "share": float(share[index]),
            "rank": expected_rank,
            "stratum": expected_stratum,
        }
        assert dict(entry) == expected_entry, (
            f"assignment {position} must be {expected_entry}, got {entry}"
        )

    # Reversed CPA order within equal shares would produce a different assignment order.
    reversed_index_order = sorted(
        range(len(codes)), key=lambda index: codes[index], reverse=True
    )
    reversed_index_order = sorted(
        reversed_index_order, key=lambda index: float(share[index])
    )
    reversed_order = tuple(codes[index] for index in reversed_index_order)
    assert reversed_order == ("01", "10", "03", "02", "11"), (
        f"reversed CPA tie-break control expected ('01', '10', '03', '02', '11'), got {reversed_order}"
    )
    assert reversed_order != actual_order, (
        "reversed CPA tie-break must differ from ascending CPA tie-break"
    )


def main() -> int:
    module = load_tables_module()
    check_tied_share_tie_break(module)
    tables = module.load_tables()
    report = module.load_validation_report()
    built_one = module.build_validation_report()
    built_two = module.build_validation_report()

    strata = report["strata"]
    assignments = strata["assignments"]
    assert isinstance(assignments, list), "strata assignments must be a list"
    assert len(assignments) == 74, f"strata must have 74 assignments, got {len(assignments)}"
    assert strata["assignment_count"] == 74, "strata assignment_count must be 74"
    assert strata["stratum_sizes"] == [19, 18, 19, 18], (
        f"stratum sizes must be [19, 18, 19, 18], got {strata['stratum_sizes']}"
    )
    assert strata["tie_count"] == 0, f"stored vintage must have no share ties, got {strata['tie_count']}"

    # Independent recomputation from stored raw table 29 rows 82 and 94.
    codes = list(tables.codes)
    shares = tables.table29_row82_raw / tables.table29_row94_raw
    assert len(codes) == 74, "table must contain 74 CPA codes"
    assert len(set(codes)) == 74, "table CPA codes must be unique"
    order = sorted(range(len(codes)), key=lambda index: (float(shares[index]), codes[index]))

    sorted_shares = [float(shares[index]) for index in order]
    independent_ties = sum(
        1 for left, right in zip(sorted_shares, sorted_shares[1:]) if left == right
    )
    assert independent_ties == 0, "independent recomputation found share ties"

    expected_by_rank = []
    expected_strata_counts = [0, 0, 0, 0]
    for rank, index in enumerate(order):
        stratum = 1 + (4 * rank) // 74
        expected_strata_counts[stratum - 1] += 1
        expected_by_rank.append(
            {
                "cpa": codes[index],
                "share": float(shares[index]),
                "rank": rank,
                "stratum": stratum,
            }
        )
    assert expected_strata_counts == [19, 18, 19, 18], (
        f"independent stratum sizes must be [19, 18, 19, 18], got {expected_strata_counts}"
    )

    ranks = [entry["rank"] for entry in assignments]
    assert ranks == list(range(74)), "report assignments must be ordered by ranks 0..73"
    assert len(set(ranks)) == 74, "report ranks must be unique"
    assigned_codes = [entry["cpa"] for entry in assignments]
    assert sorted(assigned_codes) == sorted(codes), (
        "every CPA code must appear exactly once in the report assignments"
    )
    assert len(set(assigned_codes)) == 74, "each CPA code must be assigned once"
    assert "11-12" in assigned_codes and "19" in assigned_codes, (
        "combined 11-12 and refining 19 must receive strata with the other products"
    )

    report_counts = [0, 0, 0, 0]
    for entry, expected in zip(assignments, expected_by_rank):
        assert entry["cpa"] == expected["cpa"], (
            f"rank {expected['rank']}: CPA mismatch report={entry['cpa']} expected={expected['cpa']}"
        )
        assert math.isclose(
            float(entry["share"]), expected["share"], rel_tol=1e-12, abs_tol=0.0
        ), (
            f"CPA {expected['cpa']}: share mismatch report={entry['share']} expected={expected['share']}"
        )
        assert entry["rank"] == expected["rank"], (
            f"CPA {expected['cpa']}: rank mismatch report={entry['rank']} expected={expected['rank']}"
        )
        assert entry["stratum"] == expected["stratum"], (
            f"CPA {expected['cpa']}: stratum mismatch report={entry['stratum']} expected={expected['stratum']}"
        )
        report_counts[entry["stratum"] - 1] += 1
    assert report_counts == [19, 18, 19, 18], (
        f"report stratum counts must be [19, 18, 19, 18], got {report_counts}"
    )

    # tables.strata / tables.strata_rank match the report in table order.
    by_code = {
        entry["cpa"]: (entry["rank"], entry["stratum"]) for entry in assignments
    }
    for index, code in enumerate(tables.codes):
        expected_rank, expected_stratum = by_code[code]
        assert int(tables.strata_rank[index]) == expected_rank, (
            f"tables.strata_rank for {code} must match report rank {expected_rank}"
        )
        assert int(tables.strata[index]) == expected_stratum, (
            f"tables.strata for {code} must match report stratum {expected_stratum}"
        )

    # Deterministic repeat build and report consistency.
    assert built_one["strata"] == built_two["strata"], (
        "repeated build_validation_report() must produce identical strata assignments"
    )
    assert built_one["strata"] == strata, (
        "stored validation_report.json strata must equal regenerated strata"
    )
    assert list(tables.strata_assignments) == assignments, (
        "tables.strata_assignments must equal published report assignments"
    )

    # Rule strings must state the frozen rule.
    share_formula = flat(str(strata["share_formula"]))
    tie_break = flat(str(strata["tie_break"]))
    rule = flat(str(strata["rule"]))
    assert "row82" in share_formula and "row94" in share_formula, (
        f"share_formula must mention row82 and row94: {share_formula!r}"
    )
    assert "CPA" in tie_break and "ascending" in tie_break.lower(), (
        f"tie_break must mention ascending CPA string: {tie_break!r}"
    )
    assert "floor(4 * r / 74)" in rule, f"rule must mention floor(4 * r / 74): {rule!r}"
    assert "CPA" in rule, f"rule must mention CPA tie-break: {rule!r}"

    print(
        "ok: 74 products assigned to strata by ascending row82/row94 share with CPA "
        "tie-break, sizes 19/18/19/18, deterministic and matching the report"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
