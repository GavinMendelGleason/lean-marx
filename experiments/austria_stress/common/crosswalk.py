"""Crosswalk from the 21 manufacturing divisions to IOTAB product indices.

Divisions C11-C12 (combined in the product table) and C19 (refining) are
excluded rather than guessed; their products remain in the table as
intermediate suppliers.
"""

from __future__ import annotations

from typing import Iterable, Union

MANUFACTURING_DIVISIONS: tuple[str, ...] = (
    "C10",
    "C13",
    "C14",
    "C15",
    "C16",
    "C17",
    "C18",
    "C20",
    "C21",
    "C22",
    "C23",
    "C24",
    "C25",
    "C26",
    "C27",
    "C28",
    "C29",
    "C30",
    "C31",
    "C32",
    "C33",
)


def manufacturing_crosswalk(
    product_codes: Iterable[Union[str, int]],
) -> dict[str, int]:
    """Map each manufacturing division to its index in ``product_codes``.

    A division such as ``C10`` corresponds to the two-digit product code
    ``10``; both ``10`` and ``C10`` forms are accepted in ``product_codes``.
    Raises ``ValueError`` when a matching product is missing or duplicated.
    """

    codes = [str(code).strip() for code in product_codes]
    crosswalk: dict[str, int] = {}
    for division in MANUFACTURING_DIVISIONS:
        two_digit = division[1:]
        matches = [
            index
            for index, code in enumerate(codes)
            if code == two_digit or code == division
        ]
        if not matches:
            raise ValueError(
                f"manufacturing division {division} has no matching product "
                f"code {two_digit!r} in product codes"
            )
        if len(matches) > 1:
            raise ValueError(
                f"manufacturing division {division} matches multiple product "
                f"indices {matches} for code {two_digit!r}"
            )
        crosswalk[division] = matches[0]
    return crosswalk
