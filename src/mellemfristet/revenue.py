"""Public revenue by item to the horizon, in DKK billion (task 12).

Each tax follows its own base with the tax rules of today. Agreed changes come from
policy.py. Corporate and share tax return to their normal level, and the pension yield
tax follows a normal return. Interest income belongs to balance.py.
Method and tests are in docs/method.md section 3.7.
"""

from functools import cache

import numpy as np
import pandas as pd

from mellemfristet import policy
from mellemfristet.config import Config
from mellemfristet.expenditure import carry, people, so_far
from mellemfristet.special_items import (
    SPECIAL_REVENUE,
    actual_levels,
    source_data,
    structural_levels,
)
from mellemfristet.statbank import load_table
from mellemfristet.store import Store

LABOUR_MARKET_RATE = 8.0  # pct. of wages, paid before income tax
REMAINS = 0.7  # share of the distance to normal left a year later, corporate and share tax
# Taxes where the published quarters tell as much as the rule, so the average is used.
# The quarters for corporate and pension yield tax are only an assumed yearly figure in
# four equal parts, and are not used (docs/method.md section 3.7).
QUARTERLY = {"personal": "1.1.1", "labour_market": "1.1.2", "vat": "5.1.1"}
# The registration tax on electric cars rises in steps until 2036. By the law of 2025 there
# is one step in each of 2027-2031 and small ones afterwards; the delay agreed in 2026 is a
# measure in policy_measures.csv. The value of a step (DKK billion, 2027 prices, after
# changes in behaviour) is Skatteministeriet's estimate in bill L 105 (2026), and a small step is
# worth a fifth, as in its note on the delay agreed in 2025.
ELECTRIC_CARS = {2027: 1, 2028: 2, 2029: 3, 2030: 4, 2031: 5, 2032: 5.2, 2033: 5.4, 2034: 5.6}
ELECTRIC_CARS |= {2035: 5.8, 2036: 6.0}
STEP, STEP_PRICES = 0.825, 2027
LAND_TAX = "1"  # all property taxes to municipalities, the same as 4.4 in the accounts
SPANS = (1, 5)  # years ahead in the tests
FIRST_TEST = 2006
UNIT = "Mia. kr."


@cache
def private_pensions() -> tuple[pd.Series, pd.Series]:
    """Private pensions paid out, DKK billion: by year, and by age in the last year."""
    frame = load_table("indkp201").query("ALDER != '14TOT'")
    wide = frame.pivot_table(index=["Tid", "ALDER"], columns="ENHED", values="value")
    amount = wide["0050"] * wide["105"] / 1e9  # average x people
    total = amount.groupby(level="Tid").sum().rename(index=int)
    return total, amount[str(total.index[-1])]


def pension_index() -> pd.Series:
    """Growth in private pensions from the number of people at each age. First year = 1."""
    _, by_age = private_pensions()
    stock = people()
    average = ((stock + stock.shift(-1, axis=1)) / 2).dropna(axis=1)
    total = 0.0
    for label, amount in by_age.items():
        low, high = label.split("-")
        size = average.loc[int(low) : 200 if high == "00" else int(high)].sum()
        total = total + amount * size / size.iloc[0]
    return total / total.iloc[0]


def pensions_ahead(wages: pd.Series) -> pd.Series:
    """Private pensions in DKK billion. Each age gets amounts that grow with wages."""
    past, _ = private_pensions()
    people_effect = pension_index()
    last, first = int(past.index[-1]), int(people_effect.index[0])
    # The projection of people starts a year or more after the latest pensions
    step = people_effect.iloc[1]
    earlier = pd.Series({y: step ** (y - first) for y in range(last, first)})
    numbers = pd.concat([earlier, people_effect])
    value = (1 + wages.loc[last + 1 :] / 100).cumprod()
    return pd.concat([past, past[last] * (numbers / numbers[last] * value).dropna()])


def history(store: Store) -> pd.DataFrame:
    """Revenue items in the public accounts, without interest and sales."""
    data = source_data()

    def tax(*codes: str) -> pd.Series:
        return sum(store.get(f"off12.{code}") for code in codes) / 1000

    def accounts(*codes: str) -> pd.Series:
        return sum(store.get(f"off3.{code}") for code in codes) / 1000

    foreign = data["foreign_dividends"] * store.get("rate.foreign_dividend") / 100
    share = data["share_residents"] + foreign
    oil, registration = data["oil_companies"], data["registration"]
    frame = pd.DataFrame(
        {
            "personal": tax("1.1.1") - share,
            "labour_market": tax("1.1.2"),
            "share": share,
            "other_personal": tax(
                "1.1.3", "1.1.4", "4.3.1", "4.5"
            ),  # 4.5: media licence until 2021
            "corporate": tax("1.2") - oil,
            "pal": tax("1.3"),
            "vat": tax("5.1.1"),
            "registration": registration,
            "excise": tax("5.3") - registration,
            "land": tax("4.4"),
            "other_indirect": accounts("2.7") - tax("5.1.1", "5.3", "4.4"),
            "north_sea": oil + accounts("2.6"),
            "other_revenue": accounts("2.4", "2.9", "2.10", "2.11", "2.12", "2.14", "2.15"),
        }
    )
    return frame.dropna()


def electric_cars(gdp: pd.Series, known: int) -> pd.Series:
    """Extra registration tax from the steps after `known`, DKK billion."""
    steps = pd.Series(ELECTRIC_CARS, dtype=float).reindex(gdp.index).ffill().fillna(0.0)
    return STEP * (steps - steps[known]) * gdp / gdp[STEP_PRICES]


def land_tax(past: pd.Series, gdp: pd.Series) -> pd.Series:
    """A constant share of GDP after the latest year in the municipal land tax statistics."""
    frame = load_table("ejdsk1")
    total = frame[frame["SKATTER"] == LAND_TAX].set_index("Tid")["value"].rename(index=int)
    last, newest = int(past.index[-1]), int(total.index[-1])
    path = past[last] * total.loc[last:] / total[last]
    return pd.concat([path, carry(path[newest], gdp, newest).loc[newest + 1 :]])


def constant_share_errors(tax: pd.Series, base: pd.Series, gdp: pd.Series, span: int) -> pd.Series:
    """Errors in pct. of GDP if the tax had kept its share of the base for `span` years."""
    ratio = np.log(tax / base).dropna()
    return (-100 * ratio.diff(span) * tax / gdp).dropna()


def normal_pension_tax(store: Store, last: int) -> float:
    """Pct. of GDP with a normal return on the average wealth of the latest five years."""
    wealth = (source_data()["pension_wealth"] / store.get("nan1.B1GQK.V_M")).dropna()
    rate = store.get("rate.pal")[last] / 100 * store.get("return.pension")[last]
    return float(wealth.loc[last - 4 : last].mean() * rate)


def revenue(store: Store, config: Config) -> None:
    past = history(store)
    last = int(past.index[-1])
    now, end = last + 1, config.horizon
    gdp = store.get("macro.gdp.nominal").loc[:end]
    wage_sum = store.get("macro.wages").loc[:end]
    given = policy.for_scenario(store)

    def agreed(item: str, known: int) -> pd.Series:
        return policy.effect(given, gdp, item, known).loc[known:]

    # 1. Taxes that follow a base
    taxed = {
        "wages": (1 - LABOUR_MARKET_RATE / 100) * wage_sum,
        "transfers": store.get("expenditure.transfers_taxed"),
        "pensions": pensions_ahead(store.get("macro.growth.wages").loc[:end]),
    }
    income = pd.DataFrame(taxed).dropna().sum(axis=1)
    bases = {
        "personal": income,
        "labour_market": wage_sum,
        "vat": store.get("macro.consumption.nominal").loc[:end],
        "excise": pd.Series(1.0, gdp.index),  # duties per litre and kilo
        **dict.fromkeys(
            ("registration", "land", "other_personal", "other_indirect", "other_revenue"), gdp
        ),
    }
    result = {}
    for item, base in bases.items():
        path = carry(past.loc[last, item], base, last) + agreed(item, last)
        ratio = so_far("off12k", "SKATTER", (QUARTERLY[item],), now) if item in QUARTERLY else None
        if ratio is not None:
            level = (path[now] + past.loc[last, item] * ratio) / 2
            path = carry(level, base, now) + agreed(item, now)
        result[item] = path
    result["registration"] += electric_cars(gdp, last).loc[last:]
    result["land"] = land_tax(past["land"], gdp) + agreed("land", last)

    # 2. Taxes with large swings
    years = pd.Index(range(now, end + 1))
    normal = structural_levels(store, actual_levels(store)).iloc[-1]
    levels = {}
    for item in ("corporate", "share"):
        share = 100 * past.loc[last, item] / gdp[last]
        extra = (share - normal[item]) * REMAINS ** (years - last)
        levels[item] = normal[item] + 100 * (agreed(item, last) / gdp).loc[now:]
        result[item] = (levels[item] + extra) / 100 * gdp.loc[now:]
    pension_tax = normal_pension_tax(store, last) / 100 * gdp.loc[now:]
    result["pal"] = pension_tax + agreed("pal", last).loc[now:]
    levels["pal"] = 100 * result["pal"] / gdp.loc[now:]
    for item, level in levels.items():
        store.put(f"revenue.normal.{item}", level, "Pct. af BNP")
    mining = store.get("macro.value.mining").loc[:end]
    share = (past["north_sea"] / mining).loc[last - 2 : last].mean()
    result["north_sea"] = (share * mining + agreed("north_sea", last)).loc[now:]

    table = pd.DataFrame({name: series.loc[now:] for name, series in result.items()})
    table = pd.concat([past, table[past.columns]])
    table["total"] = table.sum(axis=1)
    for name, series in table.items():
        store.put(f"revenue.{name}", series.loc[2000:], UNIT)
    store.put("revenue.base.income", income, UNIT)
    special = sum(store.get(f"off3.{code}") for code in SPECIAL_REVENUE) / 1000
    special = pd.concat([special.loc[2000:last], carry(special[last], gdp, last).loc[now:]])
    store.put("revenue.special", special, UNIT)  # part of other_revenue

    # 3. Tests on the past, next to the simplest rule: a constant share of GDP
    known = gdp.loc[:last]
    for span in SPANS:
        for item in ("personal", "labour_market", "vat", "excise"):
            for rule, base in (("rule", bases[item]), ("gdp", gdp)):
                found = constant_share_errors(past[item], base.loc[:last], known, span)
                store.put(
                    f"revenue.test.{item}.{rule}{span}", found.loc[FIRST_TEST:], "Pct. af BNP"
                )
        for item in ("corporate", "share"):
            share = 100 * past[item] / known
            expected = store.get(f"item.{item}.structural")
            expected = expected + (share - expected) * REMAINS**span
            for rule, forecast in (("rule", expected), ("gdp", share)):
                found = (forecast.shift(span) - share).dropna()
                store.put(
                    f"revenue.test.{item}.{rule}{span}", found.loc[FIRST_TEST:], "Pct. af BNP"
                )
