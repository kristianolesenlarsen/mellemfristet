"""Structural employment and labour force to the horizon (task 10).

The official population projection gives the number of people by age, sex and origin.
Each group's employment rate starts at the latest observed level and changes for two
reasons: the pension age rises, and participation below 60 has been growing. The sum
gives the growth in structural employment from the latest level in gaps.py.
Method and tests are in docs/method.md section 3.3.
"""

from dataclasses import dataclass
from functools import cache

import numpy as np
import pandas as pd

from mellemfristet.config import Config
from mellemfristet.manual import pension_ages
from mellemfristet.statbank import load_table
from mellemfristet.store import Store

GROUP_STARTS = {
    0: "-15",
    **{16: "16-19", 20: "20-24", 25: "25-29", 30: "30-34", 35: "35-39", 40: "40-44"},
    **{45: "45-49", 50: "50-54", 55: "55-59", 60: "60-64", 65: "65-66", 67: "67-"},
}
YOUNGEST, OLDEST = 12, 71  # open-ended groups in the employment statistics
# A higher pension age moves employment rates in these ages. Senior pension, the first
# early exit that follows the pension age, can be had six years before it.
PENSION_AGES = range(61, 71)
TREND_AGES = list(GROUP_STARTS.values())[1:10]  # 16-59 years
TREND_YEARS = 6  # compares 2025 with 2019, the last year before the pandemic
TEST_YEARS = 5
KEYS = ["age", "sex", "origin"]
GROUP_KEYS = ["group", "sex", "origin"]


@dataclass(frozen=True)
class Assumptions:
    """The defaults are the headline."""

    pension: float = 1.0  # years that employment rates move per year of higher pension age
    participation: float = 0.8  # share of the latest yearly change that remains a year later


VARIANTS = {
    "constant": Assumptions(participation=0.0),
    "half_pension": Assumptions(pension=0.5),
    "long_trend": Assumptions(participation=0.9),
}


def age_group(age: int) -> str:
    return GROUP_STARTS[max(start for start in GROUP_STARTS if start <= age)]


@cache
def population() -> pd.DataFrame:
    """People on 1 January by age, sex and origin (rows) and year (columns)."""
    frame = load_table("frdk1")
    frame["age"] = frame["ALDER"].str.rstrip("-").astype(int).clip(YOUNGEST, OLDEST)
    frame = frame.rename(columns={"KØN": "sex", "HERKOMST": "origin"})
    frame["year"] = frame["Tid"].astype(int)
    return frame.groupby([*KEYS, "year"])["value"].sum().unstack()


def _rates(frame: pd.DataFrame, keys: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """People and the share in employment at the end of November."""
    frame["year"] = frame["Tid"].astype(int)
    people = frame.groupby([*keys, "year"])["value"].sum().unstack()
    employed = frame[frame["SOCIO"] == "00"].groupby([*keys, "year"])["value"].sum().unstack()
    return people, (employed / people).fillna(0.0)


@cache
def rates_by_age() -> pd.DataFrame:
    frame = load_table("ras210").query("ALERAMS != 'TOT'").rename(columns={"KON": "sex"})
    ages = frame["ALERAMS"].replace({"U13": str(YOUNGEST), "71-": str(OLDEST)})
    frame["age"] = ages.astype(int)
    return _rates(frame, ["age", "sex"])[1]


@cache
def rates_by_group() -> tuple[pd.DataFrame, pd.DataFrame]:
    names = {"ALDER": "group", "KØN": "sex", "HERKOMST": "origin"}
    return _rates(load_table("ras201").rename(columns=names), GROUP_KEYS)


def pension_age(birth_years) -> np.ndarray:
    """Pension age by year of birth."""
    rules = pension_ages()
    position = np.searchsorted(rules["first_birth_year"], birth_years, side="right") - 1
    return rules["age"].to_numpy()[np.clip(position, 0, None)]


def yearly_change(gap: pd.Series, base: int) -> pd.Series:
    """Recent yearly change in employment rates, corrected for the business cycle."""
    _, rates = rates_by_group()
    structural = rates * (1 - gap.reindex(rates.columns) / 100)
    years = min(TREND_YEARS, base - rates.columns[0])  # fewer only in the back-test
    change = (structural[base] - structural[base - years]) / years
    return change.where(change.index.get_level_values("group").isin(TREND_AGES), 0.0)


def damped(years: int, remains: float) -> float:
    """Total change after a number of years, in units of the latest yearly change."""
    return sum(remains**k for k in range(1, years + 1))


def employed(gap: pd.Series, assumptions: Assumptions, last: int) -> pd.Series:
    """People in employment by 1 January, at the cyclical position of the latest data."""
    people, by_age = population(), rates_by_age()
    _, by_group = rates_by_group()
    base = int(by_age.columns[-1])  # end of November, next to 1 January the year after
    if people.columns[0] != base + 1:
        raise ValueError("The population projection must start right after the employment data")
    ages, sexes = people.index.get_level_values("age"), people.index.get_level_values("sex")
    groups = pd.MultiIndex.from_arrays(
        [ages.map(age_group), sexes, people.index.get_level_values("origin")], names=GROUP_KEYS
    )

    def profile(shift: np.ndarray) -> np.ndarray:
        """Employment rates by age and sex, moved up by a number of years."""
        result = np.empty(len(ages))
        for sex in sexes.unique():
            rate = by_age[base].xs(sex, level="sex")
            chosen = sexes == sex
            result[chosen] = np.interp(ages[chosen] - shift[chosen], rate.index, rate)
        return result

    # Rates by single year of age are not split by origin, so each origin gets the factor
    # that gives its own employment in the age group.
    expected = (people[base + 1] * profile(np.zeros(len(ages)))).groupby(groups).sum()
    size = people[base + 1].groupby(groups).sum()
    factor = (by_group[base].reindex(size.index) * size / expected).fillna(1.0)
    factor = factor.reindex(groups).to_numpy()
    change = yearly_change(gap, base).reindex(groups).to_numpy()

    moved = np.isin(ages, PENSION_AGES)
    before = pension_age(base - ages)
    total = {}
    for year in range(base + 1, last + 1):
        later = pension_age(year - 1 - ages) - before
        rate = profile(assumptions.pension * moved * later) * factor
        rate += change * damped(year - 1 - base, assumptions.participation)
        total[year] = (people[year] * np.clip(rate, 0, 1)).sum() / 1000
    return pd.Series(total)


def index_path(gap: pd.Series, assumptions: Assumptions, horizon: int) -> pd.Series:
    """Yearly averages, relative to the first year of the projection."""
    stock = employed(gap, assumptions, horizon + 1)
    average = ((stock + stock.shift(-1)) / 2).dropna()
    return average / average.iloc[0]


def participation_test(gap: pd.Series) -> pd.DataFrame:
    """Errors in pct. after five years for ages 16-59, with the population known.

    Shows what the two rules for participation would have given in the past.
    """
    people, rates = rates_by_group()
    young = people.index.get_level_values("group").isin(TREND_AGES)
    structural = (rates * (1 - gap.reindex(rates.columns) / 100))[young]
    rows = {}
    first = rates.columns[0] + TREND_YEARS
    for base in range(first, rates.columns[-1] - TEST_YEARS + 1):
        end = base + TEST_YEARS
        size = people.loc[young, end]
        outcome = (size * structural[end]).sum()
        change = yearly_change(gap, base)[young]
        rows[end] = {
            name: 100 * ((size * (structural[base] + change * total)).sum() / outcome - 1)
            for name, total in {
                "constant": 0.0,
                "trend": damped(TEST_YEARS, Assumptions().participation),
            }.items()
        }
    return pd.DataFrame(rows).T


def labour_force(store: Store, config: Config) -> None:
    people = "1.000 personer"
    history = store.get("structural.employment")
    unemployment = store.get("structural.unemployment")
    gap = store.get("gap.employment")
    start, level = int(history.index[-1]), history.iloc[-1]

    def path(assumptions: Assumptions) -> pd.Series:
        index = index_path(gap, assumptions, config.horizon)
        if index.index[0] != start:
            raise ValueError("The projection must start in the latest year with structural levels")
        return pd.concat([history.iloc[:-1], level * index])

    headline = path(Assumptions())
    store.put("labour.employment", headline, people)
    variants = pd.DataFrame({name: path(a) for name, a in VARIANTS.items()})
    for name in variants:
        store.put(f"labour.employment.{name}", variants[name], people)

    # What drives the change since the first year, one assumption at a time
    population_only = path(Assumptions(pension=0.0, participation=0.0))
    with_pension = path(Assumptions(participation=0.0))
    effects = {
        "population": population_only - level,
        "pension": with_pension - population_only,
        "participation": headline - with_pension,
    }
    for name, effect in effects.items():
        store.put(f"labour.effect.{name}", effect.loc[start:], people)

    # Structural unemployment stays at its latest level
    share = unemployment.reindex(headline.index).ffill()
    store.put("labour.force", headline / (1 - share / 100), people)

    stock = population()
    ages = stock.index.get_level_values("age")
    for name, chosen in {"total": ages >= 0, "25_66": (ages >= 25) & (ages <= 66)}.items():
        store.put(f"labour.people.{name}", stock[chosen].sum() / 1000, people)
    for name, errors in participation_test(gap).items():
        store.put(f"labour.test.{name}", errors, "Pct.")
