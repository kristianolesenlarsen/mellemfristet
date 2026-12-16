"""Manual inputs, levels of the special items and our own structural balance."""

import pandas as pd
import pytest

from mellemfristet import figures, manual
from mellemfristet.benchmarks import ITEMS, load_benchmarks, publications
from mellemfristet.config import load_config
from mellemfristet.historical import balance
from mellemfristet.pipeline import STEPS
from mellemfristet.runs import load_inputs
from mellemfristet.special_items import (
    Options,
    actual_levels,
    moving_average,
    smooth_trend,
    source_data,
    structural_levels,
)
from mellemfristet.store import Store

NEEDED = ("history", "potential", "special_items", "historical")


@pytest.fixture(scope="module")
def store():
    store = Store(load_inputs(), "planned", {})
    for step in STEPS:
        if step.name in NEEDED:
            store.begin_step(comparison=False)  # reading a benchmark would raise an error
            step.run(store, load_config())
    return store


@pytest.fixture(scope="module")
def fm():
    rows = load_benchmarks()
    rows = rows[rows["variable"].str.startswith("fm-2026-10.")]
    return rows.pivot(index="year", columns="variable", values="value").rename(
        columns=lambda name: name.removeprefix("fm-2026-10.")
    )


# --- Manual inputs ---


def write(folder, name, text):
    (folder / name).write_text(text, encoding="utf-8")


def test_parameters_apply_until_the_next_change():
    inputs = manual.load_inputs().set_index(["variable", "year"])["value"]
    assert inputs["rate.corporate"].loc[[2013, 2014, 2015, 2016, 2035]].tolist() == [
        25,
        24.5,
        23.5,
        22,
        22,
    ]


def test_one_offs_are_added_up_by_year_and_group():
    items = manual.one_offs()
    chosen = items[(items["year"] == 2015) & (items["group"] == "other")]
    inputs = manual.load_inputs().set_index(["variable", "year"])["value"]
    assert len(chosen) > 1
    assert inputs["one_off.other", 2015] == pytest.approx(chosen["amount"].sum())


@pytest.mark.parametrize(
    "row",
    [
        "2020;other;Test;1.0;",  # no source
        "2020;wrong;Test;1.0;Kilde",
        "2020;other;Test;1.0;Kilde\n2020;other;Test;2.0;Kilde",
    ],
)
def test_bad_one_offs_are_rejected(tmp_path, row):
    write(tmp_path, "one_offs.csv", f"year;group;item;amount;source\n{row}\n")
    with pytest.raises(ValueError):
        manual.one_offs(tmp_path)


# --- Rules for structural levels ---


def test_moving_average_is_centred_and_holds_the_latest_value():
    series = pd.Series(range(1, 11), index=range(2001, 2011), dtype=float)
    average = moving_average(series)
    assert average.index[0] == 2004
    assert average[2005] == 5
    assert average[2010] == pytest.approx((7 + 8 + 9 + 10 * 4) / 7)


def test_constant_share_of_gdp_is_its_own_trend():
    series = pd.Series(2.0, index=range(2001, 2026))
    assert smooth_trend(series, Options()).to_numpy() == pytest.approx(2)


def test_levels_do_not_use_later_years(store):
    """The same year gives the same result whether later data are cut off or missing."""
    cut = structural_levels(store, actual_levels(store, 2015))
    full = structural_levels(store, actual_levels(store))
    assert cut.index[-1] == 2015
    # The tax on pensions only looks back, the averages also look forward
    assert cut.loc[2015, "pal"] == pytest.approx(full.loc[2015, "pal"])
    assert cut.loc[2015, "interest"] != pytest.approx(full.loc[2015, "interest"])
    assert cut.loc[2012, "interest"] == pytest.approx(full.loc[2012, "interest"])


# --- Definitions, compared with the ministry's published history ---


@pytest.mark.parametrize(
    ("ours", "theirs", "tolerance"),
    [
        (("interest",), "net_interest", 0.1),
        (("pal",), "revenue.pal", 0.1),
        (("north_sea",), "revenue.north_sea", 0.25),
    ],
)
def test_definitions_match_published_history(store, fm, ours, theirs, tolerance):
    level = sum(store.get(f"item.{item}.actual") for item in ours)
    difference = (level - fm[theirs]).dropna()
    assert len(difference) >= 24
    assert difference.abs().max() < tolerance


def test_total_corporate_tax_matches_published_history(store, fm):
    total = source_data()["all_corporate"] / store.get("nan1.B1GQK.V_M") * 100
    difference = (total - fm["revenue.corporate"]).loc[2000:2025].dropna()
    assert len(difference) >= 24
    assert difference.abs().max() < 0.1


# --- Our structural balance ---


def test_steps_add_up_and_cover_all_years(store):
    actual = store.get("own.step.actual")
    corrections = ["cyclical", *ITEMS, "other"]
    total = sum(store.get(f"own.step.{name}") for name in corrections)
    structural = store.get("own.step.structural")
    assert (actual - total).to_numpy() == pytest.approx(structural.to_numpy())
    assert structural.index.tolist() == list(range(2001, structural.index[-1] + 1))
    assert structural.index[-1] == store.get("history.balance").index[-1]


def test_headline_lies_within_the_range(store):
    structural = store.get("own.step.structural")
    assert (store.get("own.structural.low") <= structural + 1e-9).all()
    assert (store.get("own.structural.high") >= structural - 1e-9).all()


def test_one_offs_in_special_items_only_enter_once(store):
    """Removing a one-off from the trend changes that trend, not the sum of corrections."""
    steps = balance(store)
    assert steps.loc[2012, "step.other"] == 0  # repaid early retirement contributions: special
    assert steps.loc[2012, "step.special"] < -1
    assert steps.loc[2014, "step.other"] > 3  # capital pensions


def test_difference_to_the_ministry_is_split_without_remainder(store):
    listed = [{"id": k} | {a: str(b) for a, b in v.items()} for k, v in publications().items()]
    data = figures.Benchmarks(load_benchmarks(), listed)
    own = figures.Results(store.results())
    _, table = figures.difference_to_fm(own, data)
    parts = table["Konjunkturgab"] + table["Særlige poster og øvrigt"]
    assert parts.to_numpy() == pytest.approx(table["Forskel i alt"].to_numpy())
    # With the ministry's gaps in place of ours, the calculation must give the same effect
    variant = balance(store)
    year = 2023
    gaps = {g: data.get(data.latest("FM"), f"gap.{g}")[year] for g in ("output", "employment")}
    ordinary = variant.loc[year, "step.actual"] - sum(
        store.get(f"item.{item}.actual")[year] for item in ITEMS
    )
    weighted = 0.6 * gaps["employment"] + 0.4 * gaps["output"]
    cyclical = store.get("budget_factor")[year] * weighted - ordinary * gaps["output"] / 100
    effect = cyclical - variant.loc[year, "step.cyclical"]
    assert table.loc[year, "Konjunkturgab"] == pytest.approx(effect)
