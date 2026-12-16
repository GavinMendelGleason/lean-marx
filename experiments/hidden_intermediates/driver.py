#!/usr/bin/env python3
"""Exact rational projected-price driver for binary splitting-tree economies.

Balanced and caterpillar splitting trees are generated for n = 2..8 with
splitting cost c in {0, 1/4, 1/2, 1}, together with their cyclic reciprocal
variants.  Intermediate prices are eliminated by exact rational
Fourier-Motzkin elimination, irredundant upper facets are certified by exact
dual multipliers and tight feasible primal points, and the minimum sufficient
observation order is reported by shape, depth and cost.
"""

import argparse
import json
import os
import sys
from fractions import Fraction
from math import gcd
from pathlib import Path

SCHEMA_VERSION = 1
DEFAULT_FAILURE_REPORT = "hidden_intermediates_failure.json"
SEED_NOTE = "deterministic enumeration; no random sampling"

N_VALUES = (2, 3, 4, 5, 6, 7, 8)
C_VALUES = (
    Fraction(0),
    Fraction(1, 4),
    Fraction(1, 2),
    Fraction(1),
)
C_TOKENS = {
    Fraction(0): "0",
    Fraction(1, 4): "1-4",
    Fraction(1, 2): "1-2",
    Fraction(1): "1",
}
SHAPES = (
    "balanced",
    "caterpillar",
    "cyclic-balanced",
    "cyclic-caterpillar",
)
SHAPE_SPECS = {
    "balanced": ("balanced", False),
    "caterpillar": ("caterpillar", False),
    "cyclic-balanced": ("balanced", True),
    "cyclic-caterpillar": ("caterpillar", True),
}
INJECTION_CHOICES = ("none", "validity", "irredundancy")
ROOT_LABOUR_COST = Fraction(1)


def _lcm(a, b):
    return a * b // gcd(a, b)


def _fraction_string(value):
    return str(Fraction(value))


def _canonical_primitive(coeffs):
    """Return a primitive integer direction and the positive scale factor."""
    scale = 1
    for value in coeffs:
        scale = _lcm(scale, value.denominator)
    ints = [int(value * scale) for value in coeffs]
    divisor = 0
    for value in ints:
        divisor = gcd(divisor, abs(value))
    if divisor == 0:
        return None, None
    key = tuple(value // divisor for value in ints)
    factor = Fraction(scale, divisor)
    return key, factor


def _shape_tree(kind, n):
    if kind == "balanced":
        def build(lo, hi):
            if hi - lo == 1:
                return ("L", lo)
            mid = lo + (hi - lo) // 2
            return ("N", build(lo, mid), build(mid, hi))
    else:
        def build(lo, hi):
            if hi - lo == 1:
                return ("L", lo)
            return ("N", ("L", lo), build(lo + 1, hi))
    return build(0, n)


def _number_tree(root, n):
    """Assign internal goods n, n+1, ... in preorder; return children map."""
    counter = [n]
    children = {}

    def visit(node):
        if node[0] == "L":
            return node[1]
        index = counter[0]
        counter[0] += 1
        left = visit(node[1])
        right = visit(node[2])
        children[index] = (left, right)
        return index

    visit(root)
    return children


def _tree_depth(node):
    if node[0] == "L":
        return 0
    return 1 + max(_tree_depth(node[1]), _tree_depth(node[2]))


def _build_economy(n, kind, cyclic, cost):
    shape = _shape_tree(kind, n)
    children = _number_tree(shape, n)
    total = 2 * n - 1
    root = n
    rows = []

    def add(terms, rhs):
        row = [Fraction(0)] * total
        for index, value in terms.items():
            row[index] = Fraction(value)
        rows.append((row, Fraction(rhs)))

    add({root: 1}, 1)
    for leaf in range(n):
        add({leaf: 1}, 1)
    for node in range(n, 2 * n - 1):
        left, right = children[node]
        add({left: 1, right: 1, node: -1}, cost)
    if cyclic:
        for node in range(n, 2 * n - 1):
            left, right = children[node]
            add({node: 1, left: -1, right: -1}, cost)
    for good in range(total):
        add({good: -1}, 0)
    return children, rows, _tree_depth(shape)


def _dedupe_rows(rows):
    best = {}
    for key, rhs, multipliers in rows:
        if key not in best or rhs < best[key][1]:
            best[key] = (key, rhs, multipliers)
    return list(best.values())


def _eliminate(rows, n, total):
    """Eliminate intermediate coordinates n..total-1 with exact propagation."""
    constraint_count = len(rows)
    working = []
    for index, (coeffs, rhs) in enumerate(rows):
        key, factor = _canonical_primitive(coeffs)
        multipliers = [Fraction(0)] * constraint_count
        multipliers[index] = Fraction(1)
        working.append(
            (
                key,
                rhs * factor,
                [value * factor for value in multipliers],
            )
        )
    working = _dedupe_rows(working)
    for variable in range(n, total):
        positive = []
        negative = []
        zero = []
        for entry in working:
            coefficient = entry[0][variable]
            if coefficient > 0:
                positive.append(entry)
            elif coefficient < 0:
                negative.append(entry)
            else:
                zero.append(entry)
        new_rows = list(zero)
        for p_key, p_rhs, p_mult in positive:
            p_coeff = p_key[variable]
            for q_key, q_rhs, q_mult in negative:
                q_coeff = q_key[variable]
                first = -q_coeff
                second = p_coeff
                coeffs = [
                    first * p_key[column] + second * q_key[column]
                    for column in range(total)
                ]
                rhs = first * p_rhs + second * q_rhs
                multipliers = [
                    first * p_mult[index] + second * q_mult[index]
                    for index in range(constraint_count)
                ]
                key, factor = _canonical_primitive(coeffs)
                if key is None:
                    if rhs < 0:
                        raise RuntimeError("projected price set is empty")
                    continue
                new_rows.append(
                    (
                        key,
                        rhs * factor,
                        [value * factor for value in multipliers],
                    )
                )
        working = _dedupe_rows(new_rows)
    return working


def _solve_lp(matrix, bounds, objective, want_solution=False):
    """Exact dictionary simplex: maximize objective.x with A x <= b, x >= 0."""
    row_count = len(matrix)
    variable_count = len(objective)
    basic = []
    rows = []
    rhs = []
    nonbasic = list(range(variable_count))
    artificial_ids = []
    next_variable = variable_count
    for index in range(row_count):
        coefficients = matrix[index]
        bound = Fraction(bounds[index])
        slack = next_variable
        next_variable += 1
        if bound >= 0:
            basic.append(slack)
            rows.append(
                {
                    column: -coefficients[column]
                    for column in range(variable_count)
                    if coefficients[column] != 0
                }
            )
            rhs.append(bound)
        else:
            artificial = next_variable
            next_variable += 1
            artificial_ids.append(artificial)
            basic.append(artificial)
            row = {
                column: Fraction(coefficients[column])
                for column in range(variable_count)
                if coefficients[column] != 0
            }
            row[slack] = Fraction(1)
            rows.append(row)
            rhs.append(-bound)
            nonbasic.append(slack)
    artificial_set = set(artificial_ids)

    def optimize(objective_coefficients, forbidden=frozenset()):
        constant = Fraction(0)
        reduced = {}
        basic_map = {variable: index for index, variable in enumerate(basic)}
        for variable, value in objective_coefficients.items():
            value = Fraction(value)
            if value == 0:
                continue
            if variable in basic_map:
                index = basic_map[variable]
                constant += value * rhs[index]
                for other, coefficient in rows[index].items():
                    reduced[other] = (
                        reduced.get(other, Fraction(0)) + value * coefficient
                    )
            else:
                reduced[variable] = (
                    reduced.get(variable, Fraction(0)) + value
                )
        reduced = {key: value for key, value in reduced.items() if value != 0}
        while True:
            entering = None
            for variable in sorted(reduced):
                if reduced[variable] > 0 and variable not in forbidden:
                    entering = variable
                    break
            if entering is None:
                return constant
            leaving_index = None
            best_ratio = None
            for index, row in enumerate(rows):
                coefficient = row.get(entering, 0)
                if coefficient < 0:
                    ratio = rhs[index] / (-coefficient)
                    if (
                        best_ratio is None
                        or ratio < best_ratio
                        or (
                            ratio == best_ratio
                            and basic[index] < basic[leaving_index]
                        )
                    ):
                        best_ratio = ratio
                        leaving_index = index
            if leaving_index is None:
                return None
            pivot_index = leaving_index
            leaving = basic[pivot_index]
            pivot_coefficient = rows[pivot_index][entering]
            inverse = Fraction(1) / pivot_coefficient
            new_rhs = -rhs[pivot_index] * inverse
            new_row = {}
            for variable, coefficient in rows[pivot_index].items():
                if variable == entering:
                    continue
                new_row[variable] = -coefficient * inverse
            new_row[leaving] = inverse
            rhs[pivot_index] = new_rhs
            rows[pivot_index] = new_row
            basic[pivot_index] = entering
            for index in range(row_count):
                if index == pivot_index:
                    continue
                coefficient = rows[index].get(entering, 0)
                if coefficient == 0:
                    continue
                del rows[index][entering]
                rhs[index] += coefficient * new_rhs
                for variable, value in new_row.items():
                    updated = (
                        rows[index].get(variable, Fraction(0))
                        + coefficient * value
                    )
                    if updated:
                        rows[index][variable] = updated
                    elif variable in rows[index]:
                        del rows[index][variable]
            coefficient = reduced.get(entering, 0)
            if coefficient != 0:
                del reduced[entering]
                constant += coefficient * new_rhs
                for variable, value in new_row.items():
                    updated = (
                        reduced.get(variable, Fraction(0))
                        + coefficient * value
                    )
                    if updated:
                        reduced[variable] = updated
                    elif variable in reduced:
                        del reduced[variable]
            nonbasic.remove(entering)
            nonbasic.append(leaving)

    if artificial_ids:
        phase_one = optimize(
            {variable: Fraction(-1) for variable in artificial_ids}
        )
        if phase_one is None:
            return "unbounded", None, None
        if phase_one < 0:
            return "infeasible", None, None
        index = 0
        while index < len(basic):
            if basic[index] in artificial_set:
                entering = None
                for variable in nonbasic:
                    if (
                        variable not in artificial_set
                        and rows[index].get(variable, 0) != 0
                    ):
                        entering = variable
                        break
                if entering is None:
                    if rhs[index] != 0:
                        return "infeasible", None, None
                    del basic[index]
                    del rows[index]
                    del rhs[index]
                    row_count -= 1
                    continue
                pivot_index = index
                leaving = basic[pivot_index]
                pivot_coefficient = rows[pivot_index][entering]
                inverse = Fraction(1) / pivot_coefficient
                new_rhs = -rhs[pivot_index] * inverse
                new_row = {}
                for variable, coefficient in rows[pivot_index].items():
                    if variable == entering:
                        continue
                    new_row[variable] = -coefficient * inverse
                new_row[leaving] = inverse
                rhs[pivot_index] = new_rhs
                rows[pivot_index] = new_row
                basic[pivot_index] = entering
                for other in range(row_count):
                    if other == pivot_index:
                        continue
                    coefficient = rows[other].get(entering, 0)
                    if coefficient == 0:
                        continue
                    del rows[other][entering]
                    rhs[other] += coefficient * new_rhs
                    for variable, value in new_row.items():
                        updated = (
                            rows[other].get(variable, Fraction(0))
                            + coefficient * value
                        )
                        if updated:
                            rows[other][variable] = updated
                        elif variable in rows[other]:
                            del rows[other][variable]
                nonbasic.remove(entering)
                nonbasic.append(leaving)
            index += 1
        nonbasic = [
            variable for variable in nonbasic if variable not in artificial_set
        ]
        for index in range(row_count):
            for variable in list(rows[index]):
                if variable in artificial_set:
                    del rows[index][variable]

    value = optimize(
        {
            variable: objective[variable]
            for variable in range(variable_count)
            if objective[variable] != 0
        },
        forbidden=artificial_set,
    )
    if value is None:
        return "unbounded", None, None
    solution = None
    if want_solution:
        solution = [Fraction(0)] * variable_count
        for index, variable in enumerate(basic):
            if variable < variable_count:
                solution[variable] = rhs[index]
    return "optimal", value, solution


def _facet_tight_points(normal, bound, projected):
    """Find tight feasible final points spanning an affine (n-1)-face."""
    n = len(normal)
    free_coordinate = next(
        index for index, value in enumerate(normal) if value > 0
    )
    weights = [Fraction(value) for value in normal]
    pivot_weight = weights[free_coordinate]
    free_indices = [
        index for index in range(n) if index != free_coordinate
    ]
    free_count = n - 1
    matrix = []
    bounds = []
    for coefficients, rhs in projected:
        pivot_coefficient = coefficients[free_coordinate]
        sub_coefficients = [
            coefficients[index]
            - pivot_coefficient * weights[index] / pivot_weight
            for index in free_indices
        ]
        sub_bound = rhs - pivot_coefficient * bound / pivot_weight
        if all(value == 0 for value in sub_coefficients):
            if sub_bound < 0:
                return None
            continue
        matrix.append(
            sub_coefficients + [Fraction(1), Fraction(-1)]
        )
        bounds.append(sub_bound)
    variable_count = free_count + 2
    objective = [Fraction(0)] * variable_count
    objective[-2] = Fraction(1)
    objective[-1] = Fraction(-1)
    status, slack_value, solution = _solve_lp(
        matrix, bounds, objective, want_solution=True
    )
    if status != "optimal" or slack_value is None or slack_value <= 0:
        return None
    free_point = solution[:free_count]
    pivot_position = free_coordinate
    free_positions = free_indices

    def lift_point(free_coords):
        point = [Fraction(0)] * n
        for position, index in enumerate(free_positions):
            point[index] = free_coords[position]
        total = sum(
            weights[index] * point[index] for index in free_positions
        )
        point[pivot_position] = (bound - total) / pivot_weight
        return point

    base_point = lift_point(free_point)
    largest = Fraction(0)
    for coefficients, _ in projected:
        pivot_coefficient = coefficients[free_coordinate]
        for index in free_indices:
            value = (
                coefficients[index]
                - pivot_coefficient * weights[index] / pivot_weight
            )
            if value < 0:
                value = -value
            if value > largest:
                largest = value
    step = slack_value / (2 * largest) if largest > 0 else slack_value / 2
    points = [base_point]
    for position in range(free_count):
        perturbed = [
            free_point[index]
            + (step if index == position else Fraction(0))
            for index in range(free_count)
        ]
        points.append(lift_point(perturbed))
    return points


def _intermediate_lift(final, children, n, total, cost):
    full = [Fraction(0)] * total
    for index in range(n):
        full[index] = Fraction(final[index])
    for node in range(total - 1, n - 1, -1):
        left, right = children[node]
        value = full[left] + full[right] - cost
        if value < 0:
            value = Fraction(0)
        full[node] = value
    return [full[index] for index in range(n, total)]


def _matrix_rank(rows, column_count):
    matrix = [
        [Fraction(value) for value in row]
        for row in rows
    ]
    rank = 0
    for column in range(column_count):
        pivot = None
        for index in range(rank, len(matrix)):
            if matrix[index][column] != 0:
                pivot = index
                break
        if pivot is None:
            continue
        matrix[rank], matrix[pivot] = matrix[pivot], matrix[rank]
        value = matrix[rank][column]
        matrix[rank] = [entry / value for entry in matrix[rank]]
        for index in range(len(matrix)):
            if index == rank:
                continue
            factor = matrix[index][column]
            if factor == 0:
                continue
            matrix[index] = [
                left - factor * right
                for left, right in zip(matrix[index], matrix[rank])
            ]
        rank += 1
        if rank == len(matrix):
            break
    return rank


def _build_case(n, shape, cost):
    kind, cyclic = SHAPE_SPECS[shape]
    children, constraints, depth = _build_economy(
        n, kind, cyclic, cost
    )
    total = 2 * n - 1
    projected_rows = _eliminate(constraints, n, total)
    projected = [
        (
            [Fraction(key[index]) for index in range(n)],
            rhs,
        )
        for key, rhs, _ in projected_rows
    ]
    facets = []
    for key, rhs, multipliers in projected_rows:
        normal = tuple(int(value) for value in key[:n])
        if not any(value > 0 for value in normal):
            continue
        if any(value < 0 for value in normal):
            continue
        # Canonical primitive integer normal is already enforced by the FM rows.
        divisor = 0
        for value in normal:
            divisor = gcd(divisor, abs(value))
        if divisor == 0:
            continue
        normal = tuple(value // divisor for value in normal)
        if divisor != 1:
            rhs = rhs * divisor
            multipliers = [value * divisor for value in multipliers]
        final_points = _facet_tight_points(normal, rhs, projected)
        if final_points is None:
            continue
        points = []
        for final in final_points:
            intermediate = _intermediate_lift(
                final, children, n, total, cost
            )
            points.append(
                {
                    "final": list(final),
                    "intermediate": intermediate,
                }
            )
        facets.append(
            {
                "normal": normal,
                "bound": rhs,
                "multipliers": list(multipliers),
                "tight_points": points,
            }
        )
    facets.sort(key=lambda facet: (facet["normal"], facet["bound"]))
    min_order = max(
        (
            sum(1 for value in facet["normal"] if value > 0)
            for facet in facets
        ),
        default=0,
    )
    token = C_TOKENS[cost]
    case_id = f"{shape}-n{n}-c{token}"
    return {
        "case_id": case_id,
        "shape": shape,
        "n": n,
        "depth": depth,
        "c_value": cost,
        "c": _fraction_string(cost),
        "cyclic": cyclic,
        "constraints": constraints,
        "children": children,
        "final_count": n,
        "total_goods": total,
        "facets": facets,
        "min_sufficient_order": min_order,
    }


def _apply_injection(cases, injection):
    if injection == "none":
        return
    if not cases or not cases[0]["facets"]:
        return
    facet = cases[0]["facets"][0]
    if injection == "validity":
        facet["bound"] = facet["bound"] + Fraction(1)
    elif injection == "irredundancy":
        point = facet["tight_points"][0]
        count = cases[0]["final_count"]
        facet["tight_points"] = [
            {
                "final": list(point["final"]),
                "intermediate": list(point["intermediate"]),
            }
            for _ in range(count)
        ]


def _is_canonical_normal(normal):
    if not normal:
        return False
    for value in normal:
        if not isinstance(value, int) or value < 0:
            return False
    if not any(value > 0 for value in normal):
        return False
    divisor = 0
    for value in normal:
        divisor = gcd(divisor, abs(value))
    return divisor == 1


def _check_facet_validity(facet, constraints, n, total):
    multipliers = facet["multipliers"]
    if len(multipliers) != len(constraints):
        return False
    if any(value < 0 for value in multipliers):
        return False
    accumulated = [Fraction(0)] * total
    accumulated_rhs = Fraction(0)
    for multiplier, (row, rhs) in zip(multipliers, constraints):
        if multiplier == 0:
            continue
        accumulated_rhs += multiplier * rhs
        for index in range(total):
            accumulated[index] += multiplier * row[index]
    target = [Fraction(value) for value in facet["normal"]] + [
        Fraction(0)
    ] * (total - n)
    return accumulated == target and accumulated_rhs == facet["bound"]


def _check_facet_tight_feasible(facet, constraints, n, total):
    points = facet["tight_points"]
    if len(points) != n:
        return False
    for point in points:
        final = point["final"]
        intermediate = point["intermediate"]
        if len(final) != n or len(intermediate) != total - n:
            return False
        full = list(final) + list(intermediate)
        for row, rhs in constraints:
            value = sum(
                row[index] * full[index] for index in range(total)
            )
            if value > rhs:
                return False
        if (
            sum(
                Fraction(facet["normal"][index]) * final[index]
                for index in range(n)
            )
            != facet["bound"]
        ):
            return False
    return True


def _check_facet_irredundancy(facet, n):
    points = facet["tight_points"]
    if len(points) != n:
        return False
    base = points[0]["final"]
    if len(base) != n:
        return False
    differences = []
    for point in points[1:]:
        final = point["final"]
        if len(final) != n:
            return False
        differences.append(
            [Fraction(final[index]) - Fraction(base[index])
             for index in range(n)]
        )
    return _matrix_rank(differences, n) == n - 1


def _facet_set(facets):
    return {(facet["normal"], facet["bound"]) for facet in facets}


def _check_case(case, injection):
    n = case["n"]
    total = case["total_goods"]
    constraints = case["constraints"]
    failed = []

    def fail(name):
        if name not in failed:
            failed.append(name)

    for facet in case["facets"]:
        if not _is_canonical_normal(facet["normal"]):
            fail("facet_canonical")
        if not _check_facet_validity(
            facet, constraints, n, total
        ):
            fail("facet_validity")
        if not _check_facet_tight_feasible(
            facet, constraints, n, total
        ):
            fail("facet_tight_feasible")
        if not _check_facet_irredundancy(facet, n):
            fail("facet_irredundancy")
    if case["c_value"] == 0:
        expected = {((1,) * n, Fraction(1))}
        if _facet_set(case["facets"]) != expected:
            fail("zero_cost_capped_cube")
    computed_order = max(
        (
            sum(1 for value in facet["normal"] if value > 0)
            for facet in case["facets"]
        ),
        default=0,
    )
    if (
        computed_order != case["min_sufficient_order"]
        or not (1 <= computed_order <= n)
    ):
        fail("min_order_relation")
    return failed


def _serialize_constraint(row):
    return {
        "coefficients": [_fraction_string(value) for value in row[0]],
        "rhs": _fraction_string(row[1]),
    }


def _serialize_facet(facet):
    return {
        "normal": [int(value) for value in facet["normal"]],
        "bound": _fraction_string(facet["bound"]),
        "validity": {
            "multipliers": [
                _fraction_string(value)
                for value in facet["multipliers"]
            ]
        },
        "tight_points": [
            {
                "final": [
                    _fraction_string(value)
                    for value in point["final"]
                ],
                "intermediate": [
                    _fraction_string(value)
                    for value in point["intermediate"]
                ],
            }
            for point in facet["tight_points"]
        ],
    }


def _serialize_case(case, failed_checks):
    n = case["n"]
    total = case["total_goods"]
    lower_bounds = []
    for index in range(n):
        coefficients = ["0"] * n
        coefficients[index] = "-1"
        lower_bounds.append(
            {
                "index": index,
                "coefficients": coefficients,
                "rhs": "0",
            }
        )
    return {
        "case_id": case["case_id"],
        "shape": case["shape"],
        "n": n,
        "depth": case["depth"],
        "c": case["c"],
        "cyclic": bool(case["cyclic"]),
        "economy": {
            "goods": [f"good_{index}" for index in range(total)],
            "final_indices": list(range(n)),
            "intermediate_indices": list(range(n, total)),
            "constraints": [
                _serialize_constraint(constraint)
                for constraint in case["constraints"]
            ],
        },
        "upper_facets": [
            _serialize_facet(facet) for facet in case["facets"]
        ],
        "coordinate_lower_bounds": lower_bounds,
        "min_sufficient_order": case["min_sufficient_order"],
        "failed_checks": list(failed_checks),
        "passed": len(failed_checks) == 0,
    }


def run_experiment(injection="none"):
    cases = []
    for n in N_VALUES:
        for shape in SHAPES:
            for cost in C_VALUES:
                cases.append(_build_case(n, shape, cost))
    _apply_injection(cases, injection)

    serialized_cases = []
    summary_table = []
    failed_case_ids = []
    failed_summaries = []
    facets_total = 0
    capped_cube_cases = 0
    capped_cube_passed = 0
    passed_count = 0
    for case in cases:
        failed_checks = _check_case(case, injection)
        serialized = _serialize_case(case, failed_checks)
        serialized_cases.append(serialized)
        facets_total += len(case["facets"])
        if case["c_value"] == 0:
            capped_cube_cases += 1
            if "zero_cost_capped_cube" not in failed_checks:
                capped_cube_passed += 1
        if failed_checks:
            failed_case_ids.append(case["case_id"])
            failed_summaries.append((case, serialized))
        else:
            passed_count += 1
        summary_table.append(
            {
                "shape": case["shape"],
                "n": case["n"],
                "depth": case["depth"],
                "c": case["c"],
                "min_sufficient_order": case["min_sufficient_order"],
            }
        )

    total_cases = len(cases)
    failed_count = total_cases - passed_count
    status = "pass" if failed_count == 0 else "fail"
    smallest_failing = (
        failed_summaries[0][1] if failed_summaries else None
    )
    counts = {
        "cases_total": total_cases,
        "cases_passed": passed_count,
        "cases_failed": failed_count,
        "facets_total": facets_total,
        "capped_cube_cases": capped_cube_cases,
        "capped_cube_passed": capped_cube_passed,
    }
    report = {
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "counts": counts,
        "parameters": {
            "n_values": list(N_VALUES),
            "c_values": [_fraction_string(value) for value in C_VALUES],
            "shapes": list(SHAPES),
            "root_labour_cost": _fraction_string(ROOT_LABOUR_COST),
        },
        "cases": serialized_cases,
        "summary_table": summary_table,
        "smallest_failing_case": smallest_failing,
        "failure_report_path": None,
        "injection": injection,
        "seed": None,
        "seed_note": SEED_NOTE,
        "determinism": {
            "canonical_order": ["n", "shape", "c"],
            "shape_order": list(SHAPES),
            "c_order": [_fraction_string(value) for value in C_VALUES],
            "random_sampling": False,
            "timestamp_free": True,
        },
    }
    failure_report = None
    if failed_summaries:
        failure_report = {
            "schema_version": SCHEMA_VERSION,
            "status": "fail",
            "injection": injection,
            "failed_case_count": len(failed_case_ids),
            "failed_case_ids": failed_case_ids,
            "failed_checks": list(smallest_failing["failed_checks"]),
            "smallest_failing_case": smallest_failing,
        }
    return report, failure_report


def human_report(report):
    lines = []
    lines.append("hidden-intermediates splitting-cost driver")
    counts = report["counts"]
    lines.append(
        f"status: {report['status']}"
    )
    lines.append(
        f"cases: {counts['cases_passed']}/{counts['cases_total']} passed "
        f"(failed {counts['cases_failed']})"
    )
    lines.append(f"facets: {counts['facets_total']}")
    lines.append(
        f"capped-cube cases: {counts['capped_cube_passed']}/"
        f"{counts['capped_cube_cases']} passed"
    )
    lines.append(f"injection: {report['injection']}")
    lines.append("shape | n | depth | c | k")
    for row in report["summary_table"]:
        lines.append(
            f"{row['shape']} | {row['n']} | {row['depth']} | "
            f"{row['c']} | {row['min_sufficient_order']}"
        )
    if report.get("smallest_failing_case") is not None:
        smallest = report["smallest_failing_case"]
        lines.append(f"smallest failing case: {smallest['case_id']}")
        lines.append(
            "failed checks: " + ", ".join(smallest["failed_checks"])
        )
    if report.get("failure_report_path"):
        lines.append(f"failure report: {report['failure_report_path']}")
    return "\n".join(lines) + "\n"


class OutputPathError(Exception):
    """Raised when an explicit output path cannot be written."""


def validate_output_path(raw_path):
    """Require an existing writable parent directory for an output path."""
    if raw_path is None:
        return
    path = Path(raw_path)
    parent = path.parent if str(path.parent) != "" else Path(".")
    if not parent.exists() or not parent.is_dir():
        raise OutputPathError(
            f"output parent directory does not exist: {parent}"
        )
    if not os.access(parent, os.W_OK | os.X_OK):
        raise OutputPathError(
            f"output parent directory is not writable: {parent}"
        )
    if path.exists():
        if path.is_dir():
            raise OutputPathError(f"output path is a directory: {path}")
        if not os.access(path, os.W_OK):
            raise OutputPathError(f"output file is not writable: {path}")


def write_json(path, payload):
    """Write a deterministic JSON file with sorted keys and trailing newline."""
    text = json.dumps(
        payload, sort_keys=True, indent=2, allow_nan=False
    ) + "\n"
    Path(path).write_text(text, encoding="utf-8")


def build_parser():
    parser = argparse.ArgumentParser(
        description=(
            "Exact rational projected-price driver for splitting-tree "
            "economies."
        )
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=(
            "exit 1 when any certificate, irredundancy or capped-cube "
            "check fails"
        ),
    )
    parser.add_argument(
        "--json",
        dest="json_path",
        metavar="PATH",
        default=None,
        help="write the deterministic machine-readable JSON report",
    )
    parser.add_argument(
        "--report",
        dest="report_path",
        metavar="PATH",
        default=None,
        help="write the deterministic human-readable report",
    )
    parser.add_argument(
        "--failure-report",
        dest="failure_report",
        metavar="PATH",
        default=DEFAULT_FAILURE_REPORT,
        help="path for the smallest failing case report",
    )
    parser.add_argument(
        "--inject-wrong-facet",
        dest="injection",
        choices=INJECTION_CHOICES,
        default=None,
        help="deterministically corrupt the first canonical facet",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        validate_output_path(args.json_path)
        validate_output_path(args.report_path)
        validate_output_path(args.failure_report)
        injection = args.injection or "none"
        report, failure_report = run_experiment(injection=injection)
        if failure_report is not None:
            report["failure_report_path"] = args.failure_report
            write_json(args.failure_report, failure_report)
        text = human_report(report)
        if args.json_path is not None:
            write_json(args.json_path, report)
        if args.report_path is not None:
            Path(args.report_path).write_text(text, encoding="utf-8")
    except OutputPathError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    except Exception as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    sys.stdout.write(text)
    if args.check and report["counts"]["cases_failed"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
