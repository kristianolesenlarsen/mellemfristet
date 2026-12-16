"""Actual and structural level of the seven special items (task 8).

The items follow other patterns than the business cycle, so each has its own rule
for what is normal. Rules, sources and tests are in docs/method.md section 4. All
levels are in pct. of GDP: the actual in pct. of actual GDP, the structural in pct.
of structural GDP. Revenue is positive.
"""

from dataclasses import dataclass
from functools import cache

import pandas as pd
from statsmodels.tsa.filters.hp_filter import hpfilter

from mellemfristet.benchmarks import ITEMS
from mellemfristet.config import Config
from mellemfristet.statbank import load_table
from mellemfristet.store import Store

FIRST_YEAR = 2001  # the pension yield tax got its present form that year
WINDOW = 7  # years in the centred averages
# Corporate and share tax are smoothed together with this many extra years, where the
# share of GDP stays at its latest value. Task 12 replaces them with our projection.
EXTRA_YEARS = 15
NAMES = {
    "corporate": "Selskabsskat",
    "registration": "Registreringsafgift",
    "share": "Aktieskat",
    "pal": "Pensionsafkastskat",
    "north_sea": "Nordsøindtægter",
    "interest": "Nettorenter",
    "special": "Specielle budgetposter",
}
# OFF3 codes. Transfers abroad are left out: they count in full in the structural balance.
SPECIAL_REVENUE = ("2.4", "2.12.2", "2.14", "2.15.2")
SPECIAL_EXPENDITURE = ("1.7.3", "1.12", "1.14.1", "1.14.3")


@dataclass(frozen=True)
class Options:
    """Choices the data cannot settle. The defaults are the headline."""

    smoothing: float = 1_600  # Hodrick-Prescott, annual data
    extend: bool = True  # False: let the filter continue the latest trend
    pension_return: float | None = None  # None: the value in data/manual


def _annual(key: str, scale: float = 1.0, **where: str) -> pd.Series:
    """One series from a stored table, with months added up to years."""
    frame = load_table(key)
    for variable, code in where.items():
        frame = frame[frame[variable] == code]
    years = frame["Tid"].str[:4].astype(int)
    return (frame["value"] * scale).groupby(years).sum(min_count=1).dropna()


@cache
def source_data() -> dict[str, pd.Series]:
    """Series in DKK billion, and new cars in thousands."""
    tax = {
        name: _annual("skat", 1e-6, TYPE=code)
        for name, code in {
            "all_corporate": "1.2",
            "oil_companies": "1.2.05",
            "pal": "1.3",
            "registration": "5.3.02",
        }.items()
    }
    pension = {"PENSIONSFORM": "31", "SELTYPE": "8", "ALDER": "TOT18", "POPU": "ALLE"}
    wealth = _annual("penfor20", 1e-6, BESKAT="30", **pension)
    # Before 2014: households' claims in the financial accounts, at the level of PENFOR20.
    claims = _annual("nasf", 1e-3)
    first = wealth.index[0]
    older = claims.loc[: first - 1] * wealth[first] / claims[first]
    dividends = _annual("dnvpdku", 1e-3, INVSEKTOR="2000")
    cars = _annual("bil5", 1e-3)
    return {
        **tax,
        "share_residents": _annual("pskat1", 1e-3, TYPE="E18"),
        "foreign_dividends": dividends,
        "pension_wealth": pd.concat([older, wealth]),
        "cars": cars,
    }


def moving_average(series: pd.Series) -> pd.Series:
    """Seven-year centred average. Future years are set to the latest value."""
    last = series.index[-1]
    future = pd.Series(series.iloc[-1], range(last + 1, last + 1 + WINDOW // 2))
    return pd.concat([series, future]).rolling(WINDOW, center=True).mean().loc[:last].dropna()


def smooth_trend(series: pd.Series, options: Options) -> pd.Series:
    last = series.index[-1]
    if options.extend:
        future = pd.Series(series.iloc[-1], range(last + 1, last + 1 + EXTRA_YEARS))
        series = pd.concat([series, future])
    return hpfilter(series, options.smoothing)[1].loc[:last]


def actual_levels(store: Store, last: int | None = None) -> pd.DataFrame:
    """The seven items in pct. of GDP, up to the last year with public accounts."""
    data = source_data()
    gdp = store.get("nan1.B1GQK.V_M")
    last = last or int(store.get("off3.2.19").index[-1])

    def accounts(*codes: str) -> pd.Series:
        return sum(store.get(f"off3.{code}") for code in codes) / 1000

    foreign_tax = data["foreign_dividends"] * store.get("rate.foreign_dividend") / 100
    amounts = {
        "corporate": data["all_corporate"] - data["oil_companies"],
        "registration": data["registration"],
        "share": data["share_residents"] + foreign_tax,
        "pal": data["pal"],
        "north_sea": data["oil_companies"] + accounts("2.6"),
        "interest": accounts("2.5") - accounts("1.5"),
        "special": accounts(*SPECIAL_REVENUE) - accounts(*SPECIAL_EXPENDITURE),
    }
    assert tuple(amounts) == ITEMS
    return (pd.DataFrame(amounts).div(gdp, axis=0) * 100).loc[1990:last]


def structural_levels(
    store: Store, actual: pd.DataFrame, options: Options | None = None
) -> pd.DataFrame:
    """Normal level of each item, using only the years in `actual`."""
    options = options or Options()
    data, last = source_data(), int(actual.index[-1])
    gdp = store.get("nan1.B1GQK.V_M")

    # A lower tax rate counts at once, so the filter only sees revenue per point of tax.
    rate = store.get("rate.corporate")
    per_point = (actual["corporate"] / rate).dropna()
    one_offs = store.get("one_off.special").reindex(actual.index, fill_value=0.0)
    special = actual["special"] - (one_offs / gdp * 100).loc[actual.index]
    cars = data["cars"].loc[:last]
    wealth = (data["pension_wealth"] / gdp).loc[: last - 1].dropna()
    pension_return = options.pension_return or store.get("return.pension")
    # Average of the five years before the year in question
    normal_wealth = wealth.rolling(5).mean()
    normal_wealth.index = normal_wealth.index + 1

    levels = {
        "corporate": smooth_trend(per_point, options) * rate,
        "registration": actual["registration"] * moving_average(cars) / cars,
        "share": smooth_trend(actual["share"].dropna(), options),
        "pal": normal_wealth * pension_return * store.get("rate.pal") / 100,
        "north_sea": moving_average(actual["north_sea"]),
        "interest": moving_average(actual["interest"]),
        "special": moving_average(special),
    }
    return pd.DataFrame(levels)[list(ITEMS)].loc[FIRST_YEAR:last]


def special_items(store: Store, config: Config) -> None:
    """History only. The projection of the items comes in tasks 12-14."""
    actual = actual_levels(store)
    structural = structural_levels(store, actual)
    for item in ITEMS:
        store.put(f"item.{item}.actual", actual[item].loc[FIRST_YEAR:], "Pct. af BNP")
        store.put(f"item.{item}.structural", structural[item], "Pct. af strukturelt BNP")
