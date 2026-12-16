"""Accounting checks on the stored Statistics Denmark data.

A failed check stops the run: either the source has changed its structure or a
table has been read wrongly.
"""

from dataclasses import dataclass

import pandas as pd


class DataCheckError(Exception):
    """The stored data does not add up."""


@dataclass(frozen=True)
class Check:
    """`left` must equal the sum of `plus` less `minus` in every year from `first`."""

    name: str
    first: int
    left: str
    plus: tuple[str, ...]
    minus: tuple[str, ...] = ()
    tolerance: float = 0.0  # published figures are rounded


def _off3(*codes: str) -> tuple[str, ...]:
    return tuple(f"off3.{code}" for code in codes)


EXPENDITURE = _off3(
    "1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "1.7", "1.9", "1.10", "1.11", "1.12", "1.15"
)  # fmt: skip
REVENUE = _off3(
    "2.1", "2.2", "2.3", "2.4", "2.5", "2.6", "2.7", "2.8", "2.9", "2.10", "2.11", "2.12",
    "2.14", "2.15",
)  # fmt: skip
DEMAND = ("nan1.P31S1MD.V_M", "nan1.P3S13D.V_M", "nan1.P5GD.V_M", "nan1.P6D.V_M")

# Tolerances are in the unit of the series: DKK million, and DKK billion for GDP.
CHECKS = [
    Check("Balance = revenue - expenditure", 1971, "off3.2.19", _off3("2.17"), _off3("1.17"), 2),
    Check("Expenditure = sum of items", 1971, "off3.1.17", EXPENDITURE, tolerance=6),
    Check("Revenue = sum of items", 1971, "off3.2.17", REVENUE, tolerance=6),
    Check("Income taxes: OFF12 = OFF3", 1971, "off12.I.2", _off3("2.8"), tolerance=1),
    Check("Interest expenditure: OFF18 = OFF3", 1981, "off18.1", _off3("1.5"), tolerance=1),
    Check("GDP = demand components", 1966, "nan1.B1GQK.V_M", DEMAND, ("nan1.P7K.V_M",), 0.3),
]


def run_checks(inputs: pd.DataFrame, checks: list[Check] | None = None) -> pd.DataFrame:
    """Return the largest deviation for each check, or raise DataCheckError."""
    checks = CHECKS if checks is None else checks
    wide = inputs.pivot(index="year", columns="variable", values="value")
    rows, failures = [], []
    for check in checks:
        needed = [check.left, *check.plus, *check.minus]
        if absent := [v for v in needed if v not in wide]:
            failures.append(f"{check.name}: missing {absent}")
            continue
        last = int(wide[check.left].last_valid_index())
        data = wide[needed].reindex(range(check.first, last + 1))
        if gaps := data.index[data.isna().any(axis=1)].tolist():
            failures.append(f"{check.name}: incomplete in {gaps}")
            continue
        expected = data[list(check.plus)].sum(axis=1) - data[list(check.minus)].sum(axis=1)
        deviation = (data[check.left] - expected).abs()
        # The small addition ignores floating-point noise
        if deviation.max() > check.tolerance + 1e-6:
            failures.append(f"{check.name}: off by {deviation.max():.2f} in {deviation.idxmax()}")
        rows.append((check.name, check.first, last, round(float(deviation.max()), 3)))
    if failures:
        raise DataCheckError("; ".join(failures))
    return pd.DataFrame(rows, columns=["check", "first", "last", "largest_deviation"])
