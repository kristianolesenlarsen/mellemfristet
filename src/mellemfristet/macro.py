"""Output, employment, wages, prices, interest rates and consumption to the horizon (task 11).

Potential output outside pharmaceuticals and mining ("core") is structural employment
times hours times productivity. The business cycle model in gaps.py says how fast the
gaps close. Wages follow productivity, two per cent inflation and the employment gap.
Prices follow inflation, the gap and the wage share. Public demand, exports and
investment are not modelled: output is set by supply and the cycle, and only private
consumption is split out, because taxes depend on it.
Method and tests are in docs/method.md section 3.4.
"""

from dataclasses import dataclass
from functools import cache

import numpy as np
import pandas as pd

from mellemfristet import policy
from mellemfristet.benchmarks import publications
from mellemfristet.config import Config
from mellemfristet.gaps import (
    HEADLINE,
    _table,
    all_estimates,
    annual_gaps,
    pharma,
    quarterly_data,
)
from mellemfristet.store import Store
from mellemfristet.structural import EMPLOYMENT_WEIGHT

FIRST_YEAR = 1995
NORMAL_FROM = 2000  # first year behind the long-run averages, which end with the accounts
BILLION = 1000


@dataclass(frozen=True)
class Assumptions:
    """The defaults are the headline. Growth rates are in pct. a year."""

    inflation: float = 2.0  # the ECB's target, which the krone's euro peg imports
    # Estimated on yearly data 1994-2025, see docs/method.md section 3.4
    wage_gap: float = 0.35  # extra wage growth per pct. employment gap
    price_gap: float = 0.2  # the same for prices
    price_share: float = 0.22  # extra price growth per point that the wage share is too high
    consumption_remains: float = 0.88  # share of the distance to normal left a year later
    remains: float = 0.8  # share of the distance to normal productivity growth left a year later
    productivity: float = 0.0  # added to productivity growth every year
    pharma: float = 0.0  # growth in pharmaceuticals beyond the rest of the economy
    employment: str = "labour.employment"
    trends: str = HEADLINE  # how flexible the trends in gaps.py are


VARIANTS = {
    "low_productivity": Assumptions(productivity=-0.3),
    "high_productivity": Assumptions(productivity=0.3),
    "low_pharma": Assumptions(pharma=-5.0),
    "high_pharma": Assumptions(pharma=5.0),
    "low_participation": Assumptions(employment="labour.employment.constant"),
    "stiff": Assumptions(trends="stiff"),
    "loose": Assumptions(trends="loose"),
}


# --- Data -----------------------------------------------------------------------------


@cache
def accounts() -> pd.DataFrame:
    """Quarterly figures behind the starting point, DKK billion and 1,000 hours."""
    supply = _table("nkbp10", ["TRANSAKT", "BRANCHE", "PRISENHED"], "Q")
    work = _table("nkbb10", ["SOCIO", "BRANCHE"], "Q")
    demand = _table("nkn1", ["TRANSAKT", "PRISENHED"], "Q", SÆSON="Y")
    data = quarterly_data()
    total = supply["B1GD", "V", "V"] / BILLION
    drugs = pharma(supply.index) / BILLION
    frame = pd.DataFrame(
        {
            "total": total,
            "core": total * data["core_share"],
            "core_real": np.exp(data["output"] / 100) / BILLION,
            "pharma": drugs["nominal"],
            "pharma_real": drugs["real"],
            "mining": supply["B1GD", "VB", "V"] / BILLION,
            "mining_real": supply["B1GD", "VB", "LKV"] / BILLION,
            "wages": supply["D1D", "V", "V"] / BILLION,
            "hours": work["SALH_DC", "V"],
            "gdp": demand["B1GQK", "V_M"],
            "gdp_real": demand["B1GQK", "LKV_M"],
            "consumption": demand["P31S1MD", "V_M"],
            "consumption_real": demand["P31S1MD", "LKV_M"],
        }
    )
    return frame.dropna().astype(float)


@cache
def bond_rate() -> pd.Series:
    """Yield on the ten-year government bond, pct., end of month."""
    return _table("mpk3", ["TYPE"], "M").iloc[:, 0].dropna()


def yearly(quarterly: pd.Series) -> pd.Series:
    """Sums of complete years."""
    groups = quarterly.groupby(quarterly.index.year)
    return groups.sum()[groups.size() == 4]


def growth(series: pd.Series) -> pd.Series:
    return (100 * series.pct_change(fill_method=None)).dropna()


def core_wages(wages: pd.Series) -> pd.Series:
    """Yearly wages outside pharmaceuticals and mining, to compare with core output.

    The wages of the two industries are only published by year, and follow all wages after
    the last one.
    """
    annual = _table("nabp36", ["BRANCHE"], "Y", TRANSAKT="D1D", PRISENHED="V") / BILLION
    annual.index = annual.index.year
    share = (annual[["VB", "VCF"]].sum(axis=1) / annual["V"]).dropna()
    return wages * (1 - share.reindex(wages.index).ffill())


# --- The assumptions about supply, wages and prices ---------------------------------------


def converge(start: float, normal: float, remains: float, years: int) -> np.ndarray:
    """A value that closes a fixed share of the distance to normal each year."""
    return normal + (start - normal) * remains ** np.arange(1, years + 1)


def trend_growth(trends: pd.DataFrame, base: int) -> pd.DataFrame:
    """Structural growth in hours per person and productivity, pct. a year, to `base`."""
    annual = trends.groupby(trends.index.year).mean().loc[:base]
    change = annual.diff().dropna()
    change["productivity"] = change["output"] - change["hours"] - change["employment"]
    return change


def complete_year(gaps: pd.DataFrame, rates: dict[str, float]) -> pd.DataFrame:
    """The quarterly accounts with the missing quarters of the last year filled in.

    Core output follows the cycle model. Everything else continues at the rates (pct. a
    year) used in the first projected year, and GDP follows total value added.
    """
    frame = accounts()
    last = frame.index[-1]
    result = frame.copy()
    core = np.exp(gaps["output.level"] / 100) / BILLION
    for step in range(1, 5 - last.quarter):
        now, before = last + step, result.loc[last + step - 1]
        move = {name: (1 + rate / 100) ** 0.25 for name, rate in rates.items()}
        row = {
            "core_real": core[now],
            "pharma_real": before["pharma_real"] * move["real"],
            "mining_real": before["mining_real"],
        }
        for part in ("core", "pharma", "mining"):
            change = row[f"{part}_real"] / before[f"{part}_real"]
            row[part] = before[part] * change * move["price"]
        row["total"] = row["core"] + row["pharma"] + row["mining"]
        nominal = row["total"] / before["total"]
        row["gdp"] = before["gdp"] * nominal
        row["gdp_real"] = before["gdp_real"] * nominal / move["price"]
        row["hours"] = before["hours"] * move["employee_hours"]
        row["wages"] = before["wages"] * move["employee_hours"] * move["wage"]
        row["consumption"] = before["consumption"] * nominal
        row["consumption_real"] = before["consumption_real"] * nominal / move["price"]
        result.loc[now] = row
    return result


# --- The path -------------------------------------------------------------------------


def project(
    structural_employment: pd.Series,
    horizon: int,
    assumptions: Assumptions,
    extra: pd.Series | None = None,
) -> pd.DataFrame:
    """Annual path from the first year to the horizon, one column per variable.

    `extra` is added to productivity growth and is only used for the consensus test.
    """
    data = quarterly_data()
    base = int(accounts().index[-1].year)
    ahead = list(range(base + 1, horizon + 1))
    n = len(ahead)
    normal_years = slice(NORMAL_FROM, base - 1)

    # 1. Gaps: the cycle model's own forecast
    cycle = all_estimates()["ahead"][assumptions.trends].loc[: str(horizon)]
    everything = pd.Series(1.0, cycle.index)  # all years count, also those not yet published
    gaps = annual_gaps(cycle, data, {name: everything for name in data})
    heads, core_gap = gaps["employment"], gaps["output_core"]

    # 2. Potential core output: people x hours x productivity
    trend = trend_growth(cycle, base)
    normal = trend.loc[normal_years].mean()
    start = trend.loc[base]
    hours = converge(start["hours"], normal["hours"], assumptions.remains, n)
    productivity = assumptions.productivity + converge(
        start["productivity"], normal["productivity"], assumptions.remains, n
    )
    productivity = pd.Series(productivity, ahead)
    hours = pd.Series(hours, ahead)
    people = 100 * np.log(structural_employment).diff().loc[ahead]
    potential = people + hours + productivity

    # 3. The latest year, completed with the rates of the first projected year
    employed = people + 100 * np.log1p(heads / 100).diff().loc[ahead]
    inflation = assumptions.inflation + assumptions.price_gap * heads.loc[ahead]
    rates = {
        "wage": assumptions.inflation + productivity.iloc[0] + assumptions.wage_gap * heads[base],
        "price": inflation.iloc[0],
        "real": potential.iloc[0],
        "employee_hours": employed.iloc[0] + hours.iloc[0],
    }
    quarters = complete_year(cycle, rates)
    known = pd.DataFrame({name: yearly(quarters[name]) for name in quarters})
    level = known.loc[base]
    if extra is not None:
        productivity = productivity.add(extra, fill_value=0.0)
        potential = people + hours + productivity

    # 4. Production. Industries are added with the weights of the year before.
    def path(first: float, rate: pd.Series) -> pd.Series:
        """Levels from the base year on, from growth rates in 100 x log points."""
        return pd.concat([pd.Series({base: first}), first * np.exp(rate.cumsum() / 100)])

    core_potential = path(level["core_real"] / (1 + core_gap[base] / 100), potential)
    real = pd.DataFrame({"core": core_potential * (1 + core_gap.loc[base:] / 100)})
    # The other two start from the last quarter, which is already above the year's average
    ending = quarters.iloc[-1]
    beyond = potential + assumptions.pharma
    beyond.iloc[0] *= 2.5 / 4  # from the last quarter to the middle of the next year
    real["pharma"] = path(4 * ending["pharma_real"], beyond)
    real["mining"] = 4 * ending["mining_real"]

    # 5. Wages and prices, year by year: a high wage share makes prices rise faster
    wage = assumptions.inflation + productivity + assumptions.wage_gap * heads.loc[ahead]
    share = 100 * core_wages(known["wages"]) / known["core"]
    normal_share = share.loc[normal_years].mean()
    now = share[base]
    price = {}
    volume = 100 * np.log(real["core"]).diff()
    for year in ahead:
        price[year] = inflation[year] + assumptions.price_share * (now - normal_share)
        now *= np.exp((wage + employed + hours - volume)[year] / 100 - price[year] / 100)
    price = pd.Series(price)
    prices = path(1.0, price)
    nominal = pd.DataFrame(
        {
            part: real[part] / real[part][base] * prices * (4 * ending[part])
            for part in ("pharma", "mining")
        }
    )
    nominal["core"] = real["core"] / real["core"][base] * prices * level["core"]
    for part in ("pharma", "mining"):
        real.loc[base, part] = level[f"{part}_real"]
        nominal.loc[base, part] = level[part]
    weights = nominal.div(nominal.sum(axis=1), axis=0).shift(1)
    supply = (weights * real.pct_change()).sum(axis=1).loc[ahead]  # real value added

    # 6. Extend the history. Taxes on products stay a constant share of value added.
    def extend(history: pd.Series, change: pd.Series) -> pd.Series:
        return pd.concat([history, history.iloc[-1] * (1 + change.loc[ahead]).cumprod()])

    value = nominal.sum(axis=1)
    result = pd.DataFrame(
        {
            "gdp.nominal": extend(known["gdp"], value.pct_change()),
            "gdp.real": extend(known["gdp_real"], supply),
            "wages": extend(known["wages"], np.expm1((wage + employed + hours) / 100)),
            "value.core": extend(known["core"], nominal["core"].pct_change()),
            "value.pharma": pd.concat([known["pharma"], nominal["pharma"].loc[ahead]]),
            "value.mining": pd.concat([known["mining"], nominal["mining"].loc[ahead]]),
        }
    )
    result["wage_share"] = 100 * core_wages(result["wages"]) / result["value.core"]
    hourly = known["wages"] / known["hours"]
    result["growth.wages"] = pd.concat([growth(hourly), 100 * np.expm1(wage / 100)])

    # 7. Private consumption: its share of core output returns slowly to the average
    ratio = known["consumption"] / known["core"]
    back = converge(ratio[base], ratio.loc[normal_years].mean(), assumptions.consumption_remains, n)
    spending = pd.concat([ratio, pd.Series(back, ahead)]) * result["value.core"]
    consumer = known["consumption"] / known["consumption_real"]
    core_price = known["core"] / known["core_real"]
    wedge = (growth(consumer) - growth(core_price)).loc[normal_years].mean()
    deflator = extend(consumer, np.expm1(price / 100) + wedge / 100)
    result["consumption.nominal"] = spending
    result["consumption.real"] = spending / deflator

    result["growth.gdp"] = growth(result["gdp.real"])
    result["growth.gdp_price"] = growth(result["gdp.nominal"] / result["gdp.real"])
    result["growth.consumption"] = growth(result["consumption.real"])
    result["growth.consumer_price"] = growth(deflator)
    result["growth.productivity"] = pd.concat([trend["productivity"], productivity])
    result["growth.hours"] = pd.concat([trend["hours"], hours])

    # 8. Gaps for the whole economy and the levels they give
    core_weight = result["value.core"] / result.filter(like="value.").sum(axis=1)
    # The history is the series from gaps.py, the projection uses the projected weights
    projected = (core_gap * core_weight).loc[ahead]
    result["gap.output"] = pd.concat([gaps["output"].loc[:base], projected])
    result["gap.employment"] = heads
    result["gap.unemployment"] = gaps["unemployment"]
    result["gap.weighted"] = (
        EMPLOYMENT_WEIGHT * heads + (1 - EMPLOYMENT_WEIGHT) * result["gap.output"]
    )
    result["gdp.structural"] = result["gdp.nominal"] / (1 + result["gap.output"] / 100)
    result["employment"] = structural_employment * (1 + heads / 100)
    result["growth.potential"] = growth(result["gdp.real"] / (1 + result["gap.output"] / 100))
    return result.loc[:horizon]


UNITS = {
    "gdp.nominal": "Mia. kr.",
    "gdp.real": "Mia. 2020-kr., kædede værdier",
    "gdp.structural": "Mia. kr.",
    "wages": "Mia. kr.",
    "wage_share": "Pct. af BVT ekskl. medicinal og råstoffer",
    "consumption.nominal": "Mia. kr.",
    "consumption.real": "Mia. 2020-kr., kædede værdier",
    "value.core": "Mia. kr.",
    "value.pharma": "Mia. kr.",
    "value.mining": "Mia. kr.",
    "employment": "1.000 personer",
    "gap.output": "Pct. af strukturelt BVT",
    "gap.employment": "Pct. af strukturel beskæftigelse",
    "gap.unemployment": "Pct. af arbejdsstyrken",
    "gap.weighted": "Pct.",
}
COMPARED = ["gdp.nominal", "gdp.real", "growth.gdp", "gap.output"]  # saved for the variants


def rate_path(horizon: int) -> pd.Series:
    """Yearly averages, then the latest observation. A random walk is hard to beat."""
    monthly = bond_rate()
    average = monthly.groupby(monthly.index.year).mean()
    last = int(average.index[-1])
    future = pd.Series(monthly.iloc[-1], range(last + 1, horizon + 1))
    return pd.concat([average, future])


def macro(store: Store, config: Config) -> None:
    """The headline path and the variants, starting from structural employment."""
    base = int(accounts().index[-1].year)
    people = store.get("labour.employment")
    # Changes in a sensitivity test start after the budget year and come in gradually
    people += store.options.get("employment", 0.0) * policy.phase_in(people.index, config.horizon)
    extra = None
    if faster := store.options.get("productivity"):
        weights = policy.phase_in(range(base + 1, config.horizon + 1))
        extra = faster * (weights > 0)  # every year after the budget year
    path = project(people, config.horizon, Assumptions(), extra)
    # GDP in the official annual accounts and the quarterly ones are the same figures
    for name, column in path.loc[FIRST_YEAR:].items():
        store.put(f"macro.{name}", column.dropna(), UNITS.get(name, "Pct."))
    for variant, assumptions in ({} if store.options else VARIANTS).items():
        other = project(store.get(assumptions.employment), config.horizon, assumptions)
        for name in COMPARED:
            series = other[name].loc[base:]
            store.put(f"macro.{name}.{variant}", series, UNITS.get(name, "Pct."))
    unemployment = store.get("structural.unemployment")
    gap = path["gap.unemployment"].loc[unemployment.index[0] :]
    level = unemployment.reindex(gap.index).ffill() + gap
    store.put("macro.unemployment", level, "Pct. af arbejdsstyrken")
    bond = rate_path(config.horizon)
    bond += store.options.get("bond", 0.0) * policy.phase_in(bond.index)
    store.put("macro.rate.bond", bond, "Pct.")
    store.put("macro.base_year", pd.Series({base: 1.0}), "Seneste år med regnskabstal")

    forecasts = all_estimates()["real_time"]
    for name in ("output", "employment"):
        actual = quarterly_data()[name]
        actual = growth_of_complete_years(actual)
        for label, column, ahead in (
            ("model1", f"{name}.model1", 1),
            ("model2", f"{name}.model2", 2),
            ("naive1", f"{name}.naive", 1),
            ("naive2", f"{name}.naive", 2),
        ):
            forecast = forecasts[column].rename(lambda year, ahead=ahead: year + ahead)
            store.put(f"macro.test.{name}.{label}", (forecast - actual).dropna(), "Pct.-point")


def growth_of_complete_years(level: pd.Series) -> pd.Series:
    """Yearly change in a quarterly series in 100 x logs."""
    return (yearly(level) / 4).diff().dropna()


CONSENSUS_YEARS = 2  # the years where the institutions' forecasts replace ours


def consensus(store: Store, config: Config) -> None:
    """Sensitivity test: the others' near-term growth in place of our own.

    The gaps stay the same, so the extra growth counts as productivity and is permanent.
    The institutions themselves expect gaps that are no larger than ours.
    """
    base = int(store.get("macro.base_year").index[0])
    years = range(base + 1, base + 1 + CONSENSUS_YEARS)
    latest = {p["institution"]: name for name, p in publications().items()}  # oldest first
    growth_rates = [store.get(f"{latest[i]}.growth.gdp").reindex(years) for i in ("FM", "NB")]
    target = pd.concat(growth_rates, axis=1).dropna().mean(axis=1)
    people = store.get("labour.employment")
    extra = pd.Series(0.0, target.index)
    for _ in range(20):  # each round removes most of the remaining difference
        path = project(people, config.horizon, Assumptions(), extra)
        missing = (target - path["growth.gdp"]).loc[target.index]
        if missing.abs().max() < 0.001:
            break
        extra += missing
    else:
        raise RuntimeError("The consensus path did not converge")
    for name in COMPARED:
        store.put(f"consensus.{name}", path[name].loc[base:], UNITS.get(name, "Pct."))
