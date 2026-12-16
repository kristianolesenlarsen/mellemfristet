import pandas as pd
import pytest

from mellemfristet import backtest, figures, statbank
from mellemfristet.runs import load_inputs


@pytest.fixture(scope="module")
def inputs():
    return load_inputs()


@pytest.fixture(scope="module")
def result(inputs):
    return backtest.cached_back_test(inputs)


def test_tables_end_earlier_with_the_same_lag():
    yearly, quarterly = statbank.load_table("off3"), statbank.load_table("off3k")
    with statbank.cut_off(statbank.Cutoff(5, frozenset({"nasf"}))):
        for key, whole in (("off3", yearly), ("off3k", quarterly)):
            newest, before = whole["Tid"].max(), statbank.load_table(key)["Tid"].max()
            assert int(before[:4]) == int(newest[:4]) - 5
            assert before[4:] == newest[4:]
        assert len(statbank.load_table("nasf"))
    assert len(statbank.load_table("off3")) == len(yearly)


def test_inputs_stop_at_the_starting_year(inputs):
    known = backtest.known_inputs(inputs, 2015)
    later = known[known["year"] > 2015]
    assert later["variable"].str.match(r"rate\.|return\.|budget_factor|one_off\.").all()
    assert (later.loc[later["variable"].str.startswith("one_off."), "value"] == 0).all()
    assert not known["label"].eq("benchmark").any()
    rate = known[known["variable"] == "rate.corporate"].set_index("year")["value"]
    assert rate[2020] == 23.5  # the cut in 2016 is not used


def test_population_follows_the_official_figures():
    people = backtest.actual_population(2016)
    total = people.groupby("Tid")["value"].sum()
    assert total["2016"] == pytest.approx(5_707_000, rel=0.001)
    projection = statbank.load_table("frdk1").groupby("Tid")["value"].sum()
    assert total["2030"] == pytest.approx(projection["2030"])


def test_one_offs_are_in_the_file_with_sources(inputs):
    known = inputs[inputs["variable"] == "one_off.other"].set_index("year")["value"]
    assert backtest.ONE_OFFS["off12.1.1.4"][2014] == pytest.approx(known[2014])
    for year in ("2020", "2021"):
        total = 0.0
        for name, amounts in backtest.ONE_OFFS.items():
            sign = -1 if name.startswith("off3.") else 1
            total += sign * sum(v for k, v in amounts.items() if str(k).startswith(year))
        # The rest of the year's one-offs are health spending and lump sums to households
        assert total < 0 and total > known[int(year)]


def test_every_year_after_the_start_is_tested(result):
    newest = result["year"].max()
    counts = result[result["variable"] == "gdp"].groupby("origin")["year"].agg(["min", "max"])
    assert (counts["min"] == counts.index + 1).all() and (counts["max"] == newest).all()
    assert not result.isna().any(axis=None)


def test_item_errors_add_up_to_the_error_in_the_balance(result):
    errors = figures.back_test_errors(result, 5)
    total = errors[list(figures.ITEMS_TESTED)].sum(axis=1)
    pd.testing.assert_series_equal(total, errors["balance.actual"], check_names=False, atol=0.001)


def test_given_items_have_no_error(result):
    for item in backtest.GIVEN:
        rows = result[result["variable"] == f"expenditure.{item}"]
        assert rows["value"].tolist() == pytest.approx(rows["actual"].tolist())


def test_systematic_needs_both_size_and_direction():
    def rows(name, errors):
        return [(2000 + i, name, 2005 + i, e, 0.0, 0.0) for i, e in enumerate(errors)]

    names = [*figures.ITEMS_TESTED, *figures.ECONOMY_TESTED, figures.TESTED_BALANCE]
    cases = {"revenue.share": [-0.5] * 5, "revenue.vat": [-0.5, 0.6] * 2 + [0.9]}
    cases["revenue.land"] = [0.01] * 5
    cases["expenditure.subsidies"] = [0.3] * 5
    table = []
    for name in names:
        table += rows(name, cases.get(name, [0.0] * 5))
    test = pd.DataFrame(table, columns=backtest.COLUMNS)
    test.loc[test["variable"].isin(figures.ECONOMY_TESTED), ["value", "actual"]] = 1.0
    summary = figures.back_test_summary(test, 5)
    assert set(summary.index[summary["systematic"]]) == {"revenue.share", "expenditure.subsidies"}
    assert summary.loc["expenditure.subsidies", "mean"] == pytest.approx(-0.3)  # on the balance
