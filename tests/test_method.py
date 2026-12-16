"""Numerical claims in docs/method.md, tested on FM's published tables."""

import pandas as pd
import pytest

from mellemfristet.benchmarks import load_benchmarks
from mellemfristet.statbank import load_table

TABLES = ["fm-2025-08", "fm-2026-08", "fm-2026-10"]
ITEMS = ["corporate", "registration", "share", "pal", "north_sea", "interest", "special"]
HALF = 0.05  # published figures have one decimal
EPS = 1e-9


@pytest.fixture(scope="module")
def tables():
    frame = load_benchmarks()
    frame[["publication", "name"]] = frame["variable"].str.split(".", n=1, expand=True)
    return {
        publication: group.pivot_table(index="year", columns="name", values="value")
        for publication, group in frame.groupby("publication")
    }


def columns(tables):
    for name in TABLES:
        yield from tables[name].dropna(subset="level.weighted_gap").iterrows()


def overlaps(low, high, published):
    return low <= published + HALF + EPS and high >= published - HALF - EPS


def gap_range(row, weight):
    middle = weight * row["level.employment_gap"] + (1 - weight) * row["level.output_gap"]
    return middle - HALF, middle + HALF


def explained(tables, conversion):
    """Number of published cyclical corrections that fit, given rounding of all inputs."""
    count = 0
    for _, row in columns(tables):
        ordinary = row["step.actual"] - sum(row[f"level.{item}.actual"] for item in ITEMS)
        low, high = gap_range(row, 0.6)
        gaps = (
            max(low, row["level.weighted_gap"] - HALF),
            min(high, row["level.weighted_gap"] + HALF),
        )
        results = [
            (row["budget_factor"] + f) * gap - (ordinary + o) * ratio
            for gap in gaps
            for f in (-0.005, 0.005)
            for o in (-HALF * 8, HALF * 8)
            for ratio in conversion(row)
        ]
        count += overlaps(min(results), max(results), row["step.cyclical"])
    return count


def test_cyclical_correction_needs_conversion_to_structural_gdp(tables):
    assert len(list(columns(tables))) == 18
    assert explained(tables, lambda row: [0]) == 14
    assert explained(tables, lambda row: [row["gdp.nominal"] / row["gdp.structural"] - 1]) == 17
    assert (
        explained(tables, lambda r: [(r["level.output_gap"] + e) / 100 for e in (-HALF, HALF)])
        == 18
    )


def test_weights_allowed_by_rounding(tables):
    allowed = [
        weight
        for weight in range(101)
        if all(
            overlaps(*gap_range(row, weight / 100), row["level.weighted_gap"])
            for _, row in columns(tables)
        )
    ]
    assert (allowed[0], allowed[-1]) == (50, 71)


def test_net_interest_average_is_centred(tables):
    series = tables["fm-2026-10"]["net_interest"]
    assert series.rolling(7, center=True).mean()[2026] == pytest.approx(0.67, abs=0.005)
    assert series.rolling(7).mean()[2026] == pytest.approx(0.56, abs=0.005)
    assert tables["fm-2026-10"]["level.interest.structural"][2026] == 0.7


@pytest.mark.parametrize(
    ("years", "rate", "kroner", "share"), [(5, 0.045, 1.06, 1.18), (7, 0.041, 0.94, 1.11)]
)
def test_pension_yield_tax_level(tables, years, rate, kroner, share):
    table = tables["fm-2026-10"]
    wealth = load_table("penfor20").query(
        "PENSIONSFORM == '31' and SELTYPE == '8' and ALDER == 'TOT18'"
        " and POPU == 'ALLE' and BESKAT == '30'"
    )
    wealth = pd.Series(wealth["value"].to_numpy() / 1e6, wealth["Tid"].astype(int)).sort_index()
    recent = wealth.loc[2026 - years : 2025]  # stays on these years when new data arrive
    tax = rate * 0.153 * 100
    assert recent.mean() / table["gdp.structural"][2026] * tax == pytest.approx(kroner, abs=0.03)
    ratio = (recent / table["gdp.nominal"]).dropna().mean()
    assert ratio * tax == pytest.approx(share, abs=0.03)  # room for data revisions


def test_older_tables_used_a_different_conversion(tables):
    """Until 2024 FM printed the formula: weighted gap * budget factor * (1 - output gap)."""
    table = tables["fm-2024-08"].dropna(subset="level.weighted_gap")
    gap = 0.6 * table["level.employment_gap"] + 0.4 * table["level.output_gap"]
    old = gap * table["budget_factor"] * (1 - table["level.output_gap"] / 100)
    assert (old - table["step.cyclical"]).abs().max() < 0.05
