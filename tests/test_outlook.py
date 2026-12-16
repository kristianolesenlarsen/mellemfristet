"""The projection of revenue, expenditure, debt, balances and fiscal space (tasks 12-15)."""

import shutil

import pandas as pd
import pytest

from mellemfristet import policy
from mellemfristet.balance import roll
from mellemfristet.config import load_config
from mellemfristet.expenditure import care_for_old, depreciation, use_by_age
from mellemfristet.figures import Results, shares
from mellemfristet.manual import MANUAL_DIR
from mellemfristet.outlook import CHANGES
from mellemfristet.pipeline import STEPS, rerun
from mellemfristet.revenue import STEP, electric_cars
from mellemfristet.runs import load_inputs
from mellemfristet.store import Store

AHEAD = range(2026, 2036)


@pytest.fixture(scope="module")
def config():
    return load_config()


@pytest.fixture(scope="module")
def stores(config):
    """Every scenario without the sensitivity runs, and the state before the macro path."""
    inputs, done = load_inputs(), {}
    for scenario in config.scenarios:
        store = Store(inputs, scenario, config.borrowed)
        for step in STEPS:
            if step.name == "macro":
                before = store.fork()
            if not step.comparison:
                store.begin_step(comparison=False)
                step.run(store, config)
        done[scenario] = store, before
    return done


@pytest.fixture(scope="module")
def own(stores):
    return {name: Results(store.results()) for name, (store, _) in stores.items()}


# --- Policy files ---------------------------------------------------------------------


def test_tax_reform_adds_up_to_the_total_in_the_agreement():
    frame = policy.measures()
    reform = frame[frame["agreement"].str.startswith("Aftale om skattereform")]
    total = reform[[2027, 2028, 2029, 2030]].astype(float).sum()
    assert total.tolist() == [-4225, -2800, -4775, -4850]


def test_measure_is_not_counted_twice():
    gdp = pd.Series({2026: 100.0, 2027: 110.0, 2028: 120.0})
    row = {"active": "yes", "handling": "add", "item": "vat", "price_year": 2026}
    frame = pd.DataFrame([row | {2026: -1000, 2027: -1000, 2028: -2000}])
    seen = policy.effect(frame, gdp, "vat", known=2026)
    assert seen[2026] == seen[2027] == pytest.approx(0)  # already in the figures for 2026
    assert seen[2028] == pytest.approx(-1.2)
    assert policy.effect(frame.assign(active="no"), gdp, "vat", 2026).eq(0).all()
    assert policy.effect(frame.assign(handling="in_plan"), gdp, "vat", 2026).eq(0).all()


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (";vat;add;", ";moms;add;", "unknown item"),
        ("yes;Finansloven for 2027;", "ja;Finansloven for 2027;", "unknown active"),
        (";consumption;in_plan;", ";consumption;add;", "consumption is set in"),
    ],
)
def test_mistakes_in_the_policy_file_are_explained(tmp_path, old, new, message):
    for path in MANUAL_DIR.glob("*.csv"):
        shutil.copy(path, tmp_path)
    file = tmp_path / policy.MEASURES
    file.write_text(file.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        policy.measures(tmp_path)


# --- Accounts -------------------------------------------------------------------------


@pytest.mark.parametrize("scenario", ["planned", "neutral", "target"])
def test_accounts_add_up_in_every_year(own, scenario):
    r = own[scenario]
    get = lambda name: r.get(name).loc[2005:2035]  # noqa: E731
    interest = get("balance.interest_income.bn") - get("balance.interest_expense.bn")
    total = get("revenue.total") - get("expenditure.total") + interest
    assert (total - get("balance.actual.bn")).abs().max() < 0.05
    assert len(total) == 31
    items = get("expenditure.consumption") + get("expenditure.other_items")
    assert (items - get("expenditure.total")).abs().max() < 1e-6
    revenue, expenditure = shares(r)
    both = revenue.sum(axis=1) - expenditure.sum(axis=1)
    assert (both - get("balance.primary")).abs().max() < 1e-6


@pytest.mark.parametrize("scenario", ["planned", "neutral", "target"])
def test_debt_and_wealth_follow_from_the_balance(own, scenario):
    r = own[scenario]
    balance, gain, lending = (r.get(f"balance.{k}.bn") for k in ("actual", "gain", "lending"))
    debt = r.get("balance.debt.bn").diff().loc[AHEAD]
    wealth = r.get("balance.wealth.bn").diff().loc[AHEAD]
    assert (debt - (lending - balance).loc[AHEAD]).abs().max() < 1e-6
    assert (wealth - (balance + gain).loc[AHEAD]).abs().max() < 1e-6


def test_debt_stays_put_when_nothing_happens():
    years = range(2026, 2030)
    start = pd.Series({"loans": 0.0, "deposits": 0.0, "shares": 0.0, "wealth": -50.0, "debt": 50.0})
    gdp, bond = pd.Series(100.0, range(2025, 2030)), pd.Series(2.0, years)
    rates = {"income": 0.0, "dividend": 0.0, "cost": 2.0}
    path = roll(pd.Series(1.0, years), gdp, bond, start, rates)  # exactly pays the interest
    assert path["debt"].tolist() == pytest.approx([50.0] * 4)


# --- Scenarios ------------------------------------------------------------------------


def test_targets_are_met(own):
    balance = own["target"].get("outlook.step.structural")
    assert balance[2030] == pytest.approx(-0.5, abs=0.001)
    assert balance[2035] == pytest.approx(-0.6, abs=0.001)


def test_scenarios_differ_only_in_policy(own):
    planned, neutral, target = (own[s] for s in ("planned", "neutral", "target"))
    for name in ("revenue.total", "expenditure.transfers", "macro.gdp.nominal"):
        assert planned.get(name).equals(neutral.get(name))
        assert planned.get(name).equals(target.get(name))
    other = "expenditure.other_items"  # with investment, which is also planned
    assert planned.get(other).equals(target.get(other))
    known = planned.get("consumption.known")
    for r in (planned, neutral, target):
        assert (r.get("expenditure.consumption").loc[known.index] - known).abs().max() < 1e-9
    assert planned.get("consumption.real_growth")[2027] == pytest.approx(5.8)


def test_history_is_unchanged_by_the_projection(own):
    for r in own.values():
        past = r.get("own.step.structural")
        assert r.get("outlook.step.structural").loc[past.index].equals(past)


def test_need_for_services_grows_with_the_number_of_old_people(own):
    need = own["planned"].get("consumption.need")
    assert 101 < need[2035] < 106


def test_care_is_moved_from_health_and_nothing_is_lost():
    profiles, weight = use_by_age()
    assert set(profiles) == set(weight.index)
    assert weight.sum() == pytest.approx(1)
    care = care_for_old("2025")
    assert 55_000 < care.sum() < 65_000  # DKK million
    assert weight["nursing"] / weight["home"] == pytest.approx(care["nursing"] / care["home"])
    assert (weight > 0).all()


# --- Revenue --------------------------------------------------------------------------


def test_tax_on_electric_cars_rises_in_steps():
    gdp = pd.Series(1000.0, range(2025, 2038))
    extra = electric_cars(gdp, 2025)
    assert extra[2026] == 0
    assert extra[2030] == pytest.approx(4 * STEP)
    assert extra[2036] == extra[2037] == pytest.approx(6 * STEP)
    # A step that is part of the latest accounts is not counted again
    assert electric_cars(gdp, 2028)[2028] == 0


def test_agreed_delay_removes_the_first_step(own):
    share = own["planned"].get("revenue.registration") / own["planned"].get("macro.gdp.nominal")
    assert share[2027] == pytest.approx(share[2026])
    assert share[2028] > share[2027]


def test_depreciation_follows_investment():
    years = range(2025, 2036)
    past, price = pd.Series({2024: 69.0, 2025: 71.0}), pd.Series(0.0, range(2026, 2036))
    same = depreciation(past, pd.Series(71.0, years), price)
    more = depreciation(past, pd.Series(100.0, years), price)
    assert same[2035] == pytest.approx(71)  # the stock is only replaced
    assert more.loc[2025:].is_monotonic_increasing


# --- Fiscal space ---------------------------------------------------------------------


def test_effects_can_be_scaled_and_added(stores, config):
    """The sliders in the report use this."""
    store, before = stores["target"]
    base, wanted = store.get("space.growth"), store.get("space.target")

    def space(options):
        return rerun(before, config, options | {"wanted": wanted}).get("space.growth") - base

    steps = {"productivity": 5, "employment": 5, "tax": 10, "investment": -5, "bond": -2}
    added = sum(times * space(CHANGES[name]) for name, times in steps.items())
    options = {name: times * CHANGES[name][name] for name, times in steps.items()}
    together = space(options)
    assert together[2035] > 40
    assert (together - added).abs().max() < 1.5


@pytest.mark.parametrize("name", list(CHANGES))
def test_sensitivity_changes_come_in_gradually(stores, config, name):
    """No slider may shift the whole curve from the first year."""
    store, before = stores["target"]
    path = store.get("space.target")
    path = path + CHANGES[name].get("target", 0.0) * policy.phase_in(path.index, 2035)
    other = rerun(before, config, CHANGES[name] | {"wanted": path})
    change = (other.get("space.growth") - store.get("space.growth")).abs()
    assert change[2027] == pytest.approx(0, abs=1e-6)
    assert change[2028] < 0.5 * change[2030]
    assert change[2035] > 0.9 * change.max()


def test_free_money_is_what_remains_of_fiscal_space(own):
    r = own["target"]
    parts = r.get("space.free") + r.get("space.demography") + r.get("space.defence")
    assert (parts - r.get("space.growth")).abs().max() < 1e-9


def test_fiscal_space_without_an_agreement(stores, config):
    """Cancelling a tax cut gives more room, about as much as the cut itself."""
    store, before = stores["target"]
    options = {"without": ("Lavere moms på fødevarer",), "wanted": store.get("space.target")}
    change = rerun(before, config, options).get("space.growth") - store.get("space.growth")
    assert change.loc[2028:].between(5.5, 6.8).all()


# --- Defence --------------------------------------------------------------------------


def test_defence_parts_add_up_to_the_target(own):
    r = own["planned"]
    parts = ("consumption", "investment", "abroad", "definition", "delay")
    total = sum(r.get(f"defence.{name}") for name in parts)
    target = r.get("defence.nato")
    assert (total - target).abs().max() < 1e-9
    assert (target.loc[2030:] == 3.5).all() and target.index[-1] == 2035
    assert r.get("defence.delay").loc[2027:].eq(0).all()
    assert (r.get("defence.consumption") > 0).all()


def test_defence_is_not_added_to_the_plan(own):
    """The plan to 2030 includes the lift. Only the years after are affected."""
    r = own["planned"]
    growth = policy.planned(policy.spending_plan(), "consumption_growth")
    assert (r.get("consumption.real_growth")[growth.index] - growth).abs().max() < 1e-9


def test_defence_keeps_its_share_after_the_plan(own):
    r = own["planned"]
    consumption, military = r.get("expenditure.consumption"), r.get("defence.consumption.bn")
    share = military / r.get("macro.gdp.nominal")
    assert share.loc[2030:].std() < 1e-12
    other, need = consumption - military, r.get("consumption.need_other")
    wages = r.get("macro.growth.wages")[2035]
    expected = need[2035] / need[2034] * (1 + wages / 100)
    assert other[2035] / other[2034] == pytest.approx(expected)


def test_claims_on_fiscal_space_are_zero_in_the_budget_year(own):
    r = own["target"]
    for name in ("space.growth", "space.demography", "space.defence"):
        assert r.get(name)[2027] == pytest.approx(0)
    assert r.get("space.defence").loc[2028:].gt(0).all()
