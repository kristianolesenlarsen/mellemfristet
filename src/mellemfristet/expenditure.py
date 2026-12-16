"""Public expenditure by item to the horizon, in DKK billion (task 13).

The latest accounts are carried to the current year with the quarters already published.
After that each item follows its own rule: transfers follow the number of people in the
relevant ages and the yearly regulation, and the rest mostly keeps its share of GDP.
Agreed measures come from policy.py. Public consumption depends on the scenario and is
set in outlook.py. Method and tests are in docs/method.md section 3.6.
"""

from functools import cache

import numpy as np
import pandas as pd

from mellemfristet import policy
from mellemfristet.config import Config
from mellemfristet.labour_force import pension_age
from mellemfristet.special_items import SPECIAL_EXPENDITURE
from mellemfristet.statbank import load_table
from mellemfristet.store import Store

TRANSFERS = {  # StatBank OFF10 codes
    "pension": ("1.2.1", "1.2.3"),
    "disability": ("1.2.2", "1.2.4"),
    "civil_servants": ("1.1",),
    "early_retirement": ("1.3",),
    "unemployment": ("1.4", "1.5"),
    "cash": ("1.6", "1.7", "1.8", "1.9", "1.10"),
    "sickness": ("1.11", "1.12"),
    "students": ("1.15",),
    "children": ("1.16", "1.17", "1.18"),
    "housing": ("1.19",),
    "other": ("1.13", "1.14", "1.20", "1.21", "1.22", "1.23", "1.24"),
}
UNTAXED = ("children", "housing", "other")
# Yearly change in spending beyond people and regulation, pct.: the average 2015-2025.
# Early retirement is being phased out, students finish faster and child benefits are
# regulated less. The other groups have shown no lasting drift.
DRIFT = {"early_retirement": -16.0, "students": -2.5, "children": -1.2}
REGULATION_LAG = 2  # benefits follow wages two years earlier
CONSUMPTION = {  # OFF3 codes and signs, without consumption of fixed capital
    **dict.fromkeys(("1.1", "1.2", "1.3", "1.4"), 1),
    **dict.fromkeys(("2.1", "2.2", "2.3"), -1),
}
FIRST_TEST = 2010  # employment statistics by single year of age start in 2008
UNIT = "Mia. kr."


# --- People ---------------------------------------------------------------------------


@cache
def people() -> pd.DataFrame:
    """People in thousands on 1 January by age (rows) and year, from the projection."""
    frame = load_table("frdk1")
    ages = frame["ALDER"].str.rstrip("-").astype(int)
    years = frame["Tid"].astype(int)
    return frame["value"].groupby([ages, years]).sum().unstack() / 1000


@cache
def people_before() -> pd.DataFrame:
    """The same for the past. Children under 13 and people over 70 are one group each."""
    frame = load_table("ras210").query("ALERAMS != 'TOT'")
    ages = frame["ALERAMS"].replace({"U13": "12", "71-": "71"}).astype(int)
    years = frame["Tid"].astype(int) + 1  # end of November, next to 1 January
    return frame["value"].groupby([ages, years]).sum().unstack() / 1000


def _any_pension_age(birth: np.ndarray) -> np.ndarray:
    """Also for earlier cohorts (Lov om social pension). 1954 and 1955 are averages."""
    earlier = np.select([birth < 1954, birth == 1954, birth == 1955], [65, 65.75, 66.75], 0)
    return np.where(earlier > 0, earlier, pension_age(birth))


def recipients(stock: pd.DataFrame) -> pd.DataFrame:
    """People who can receive each type of transfer, in thousands, yearly averages."""
    ages = stock.index.to_numpy()
    rows = {}
    for year in stock:
        # The age on 1 January is between `ages` and one year more
        retired = np.clip(ages + 1 - _any_pension_age(year - 1 - ages), 0, 1)
        size = stock[year].to_numpy()
        rows[year] = {
            "retired": (size * retired).sum(),
            "older_workers": (size * (1 - retired))[ages >= 40].sum(),
            "working_age": (size * (1 - retired))[ages >= 18].sum(),
            "young": size[(ages >= 18) & (ages <= 29)].sum(),
            "children": size[ages <= 17].sum(),
            "everyone": size.sum(),
        }
    frame = pd.DataFrame(rows).T
    return ((frame + frame.shift(-1)) / 2).dropna()


def followed(count: pd.DataFrame, employment: pd.Series, unemployed: pd.Series) -> pd.DataFrame:
    """The number of people that each group of transfers follows."""
    return pd.DataFrame(
        {
            "pension": count["retired"],
            "disability": count["older_workers"],
            "civil_servants": 1.0,
            "early_retirement": 1.0,
            "unemployment": unemployed.reindex(count.index),
            "cash": count["working_age"],
            "sickness": employment.reindex(count.index),
            "students": count["young"],
            "children": count["children"],
            "housing": count["everyone"],
        }
    )


# --- Demographic pull on public consumption ----------------------------------------------


def band(label: str) -> tuple[int, int]:
    """'1-4' -> (1, 4), '0' -> (0, 0), '85-' and '9099' -> open-ended."""
    if label == "9099":
        return 90, 200
    low, dash, high = label.partition("-")
    return int(low), int(high) if high else (200 if dash else int(low))


def _per_person(amount: pd.Series, size: pd.Series) -> np.ndarray:
    """Use per person by single year of age, from amounts in age bands."""
    ages = size.index.to_numpy()
    result = np.zeros(len(ages))
    for label, value in amount.items():
        low, high = band(label)
        inside = (ages >= low) & (ages <= high)
        result[inside] = value / size[inside].sum()
    return result


CARE_AGES = {
    **{"100": "0-64", "200": "65-66", "300": "67-69", "400": "70-74", "500": "75-79"},
    **{"600": "80-84", "700": "85-89", "800": "90-"},
}


NURSING_HOMES = "53027"  # municipal accounts; the other functions are care at home


def care_for_old(year: str) -> pd.Series:
    """What municipalities spend on care for old people, DKK million."""
    frame = load_table("regk31")
    spent = frame[frame["Tid"] == year].set_index("FUNKTION")["value"] / 1000
    return pd.Series({"nursing": spent[NURSING_HOMES], "home": spent.drop(NURSING_HOMES).sum()})


def depreciation(past: pd.Series, investment: pd.Series, price: pd.Series) -> pd.Series:
    """Wear on public capital: the latest rate on a stock that grows with investment."""
    stock = load_table("nask").set_index("Tid")["value"].rename(index=int) / 1000
    last = int(past.index[-1])
    rate = past[last] / stock[last]  # the stock is at the beginning of the year
    level, worn = stock[last], past.copy()
    for year in price.index:
        level = (level + investment[year - 1] - worn[year - 1]) * (1 + price[year])
        worn[year] = rate * level
    return worn


@cache
def use_by_age() -> tuple[pd.DataFrame, pd.Series]:
    """Use per person by age of each service, and its share of public consumption."""
    size = people().iloc[:, 0]
    ages = size.index.to_numpy()

    def newest(frame: pd.DataFrame, column: str) -> pd.Series:
        frame = frame[~frame[column].isin(["TOT", "IALT"])].dropna(subset="value")
        frame = frame[frame["Tid"] == frame["Tid"].max()]
        return frame.groupby(column)["value"].sum()

    def between(low: int, high: int) -> np.ndarray:
        return ((ages >= low) & (ages <= high)).astype(float)

    def together(profiles: list[np.ndarray]) -> np.ndarray:
        """Two measures of use with equal weight."""
        return sum(p / (p * size).sum() for p in profiles)

    stays = load_table("sbr01")
    kind = stays["OPHOLD_PÅ_SYGEHUS"]  # patients with stays below and above 12 hours
    hospital = [_per_person(newest(stays[kind == c], "ALDER"), size) for c in ("200220", "200230")]
    care = {}
    for name, key in {"home": "aed022", "nursing": "aed07"}.items():  # hours, and residents
        table = load_table(key)
        table = table[table["ALDER"].isin(CARE_AGES)]
        care[name] = _per_person(newest(table.replace({"ALDER": CARE_AGES}), "ALDER"), size)
    profiles = pd.DataFrame(
        {
            "hospital": together(hospital),
            "doctor": _per_person(newest(load_table("sygus1"), "ALERAMS"), size),
            **care,
            "day_care": between(0, 9),
            "school": between(6, 15),
            "upper_secondary": between(16, 19),
            "university": between(20, 29),
            "disability": between(18, 66),
            "everyone": np.ones(len(ages)),
        },
        index=size.index,
    )
    cost = load_table("off25").query("UDTYPE in ['1.1', '1.2', '1.4']")
    year = cost["Tid"].max()
    cost = cost[cost["Tid"] == year].groupby("FUNKTION")["value"].sum()
    # The national accounts count nursing homes as hospital services, and most of the care
    # at home as outpatient treatment. Only the rest of it is under old age (10.2).
    old = care_for_old(year)
    weight = pd.Series(
        {
            "hospital": cost["7.3"] - old["nursing"],
            "doctor": cost["7.1"] + cost["7.2"] - (old["home"] - cost["10.2"]),
            "nursing": old["nursing"],
            "home": old["home"],
            "day_care": cost["10.4"],
            "school": cost["9.1"],
            "upper_secondary": cost["9.2"],
            "university": cost["9.3"],
            "disability": cost["10.1"],
        }
    )
    weight["everyone"] = cost["TOTAL"] - weight.sum()
    return profiles / profiles.mul(size, axis=0).sum(), weight / weight.sum()


def _defence_share() -> float:
    """Defence as a share of public consumption in the latest accounts."""
    cost = load_table("off25").query("UDTYPE in ['1.1', '1.2', '1.4']")
    cost = cost[cost["Tid"] == cost["Tid"].max()].groupby("FUNKTION")["value"].sum()
    return cost["2"] / cost["TOTAL"]


def demographic_index(*, defence: bool = True) -> pd.Series:
    """Need for public services if each age uses as much as today. The first year is 1.

    Defence counts as used equally by everyone. It can be left out.
    """
    profiles, weight = use_by_age()
    if not defence:
        weight = weight.copy()
        weight["everyone"] -= _defence_share()
    need = people().T.dot(profiles).dot(weight)
    average = ((need + need.shift(-1)) / 2).dropna()
    return average / average.iloc[0]


# --- Rules -----------------------------------------------------------------------------


def so_far(table: str, column: str, codes: tuple, year: int) -> float | None:
    """Level in the published quarters of `year` relative to the same quarters before.

    None when nothing is published. The rules then start from the latest accounts.
    """
    frame = load_table(table)
    for name, code in {"PRISENHED": "V_M", "SÆSON": "N"}.items():
        if name in frame:
            frame = frame[frame[name] == code]
    frame = frame[frame[column].isin(codes)].dropna(subset="value")
    years, quarters = frame["Tid"].str[:4].astype(int), frame["Tid"].str[-1]
    known = set(quarters[years == year])
    if not known:
        return None
    chosen = quarters.isin(known)
    total = frame["value"][chosen].groupby(years[chosen]).sum()
    return float(total[year] / total[year - 1])


def regulation(wages: pd.Series) -> pd.Series:
    """Index for the yearly regulation of benefits."""
    return (1 + wages.shift(REGULATION_LAG).dropna() / 100).cumprod()


def carry(level: float, index: pd.Series, start: int, drift: float = 0.0) -> pd.Series:
    """`level` in the year `start`, moved with an index and a yearly drift in pct."""
    future = index.loc[start:]
    return level * future / future[start] * (1 + drift / 100) ** (future.index - start)


def transfer_test(spent: pd.DataFrame, index: pd.DataFrame) -> pd.DataFrame:
    """Errors in pct. if spending had followed the rule from the year before."""
    change = 100 * (np.log(index).diff() - np.log(spent[index.columns]).diff())
    for group, drift in DRIFT.items():
        change[group] += drift
    return change.loc[FIRST_TEST:].dropna()


def history(store: Store) -> pd.DataFrame:
    """Expenditure items in the public accounts. Interest is left out."""

    def accounts(*codes: str) -> pd.Series:
        return sum(store.get(f"off3.{code}") for code in codes) / 1000

    frame = pd.DataFrame(
        {
            "consumption": sum(sign * accounts(code) for code, sign in CONSUMPTION.items()),
            "investment": accounts("1.9", "1.10", "1.11"),
            **{
                f"transfers.{group}": sum(store.get(f"off10.{c}") for c in codes) / 1000
                for group, codes in TRANSFERS.items()
            },
            "subsidies": accounts("1.6"),
            "abroad": accounts("1.7.4"),
            "ukraine": accounts("1.14.4"),  # capital transfers abroad, since 2023 nearly all
            "special": accounts(*SPECIAL_EXPENDITURE),  # see special_items.py
            "other_households": store.get("off10.2") / 1000,
        }
    )
    return frame.dropna()


def special_path(store: Store, past: pd.Series, gdp: pd.Series) -> pd.Series:
    """Special budget items swing a lot. The average of three years, and known one-offs."""
    one_offs = -store.get("one_off.special").reindex(gdp.index, fill_value=0.0)
    normal = ((past - one_offs) / gdp).dropna().iloc[-3:].mean()
    return normal * gdp + one_offs


def expenditure(store: Store, config: Config) -> None:
    past = history(store)
    last = int(past.index[-1])
    now, end = last + 1, config.horizon  # `now` is the year with only some quarters
    gdp = store.get("macro.gdp.nominal").loc[:end]
    wages = store.get("macro.growth.wages").loc[:end]
    price_index = (1 + store.get("macro.growth.consumer_price") / 100).cumprod()
    given, plan = policy.for_scenario(store), policy.spending_plan()
    budget_year = int(policy.planned(plan, "consumption_growth").index[0])

    def start(item: str, table: str, column: str, codes: tuple) -> tuple[int, float]:
        """The latest year that can be observed and the level in it."""
        ratio = so_far(table, column, codes, now)
        return (
            (last, past.loc[last, item]) if ratio is None else (now, past.loc[last, item] * ratio)
        )

    def agreed(item: str, known: int) -> pd.Series:
        """Extra spending from the agreed measures."""
        return -policy.effect(given, gdp, item, known).loc[known:]

    result = {}

    # Transfers: people x regulation x drift
    unemployed = store.get("labour.force") * store.get("macro.unemployment") / 100
    employment = store.get("macro.employment")
    rate = regulation(wages)
    index = {
        name: followed(recipients(stock), employment, unemployed).mul(rate, axis=0).dropna()
        for name, stock in (("past", people_before()), ("ahead", people()))
    }
    # The two statistics count slightly different people, so only their growth is used
    for group in index["ahead"]:
        item = f"transfers.{group}"
        year, level = start(item, "off10k", "INDKOMSTTYPE", TRANSFERS[group])
        path = carry(level, index["ahead"][group], max(year, now), DRIFT.get(group, 0.0))
        if year == last:  # no quarters yet: one more year with the older statistics
            path *= rate[now] / rate[last]
        result[item] = path + agreed(item, year).loc[path.index[0] :]
    item = "transfers.other"
    path = carry(past.loc[last, item], gdp, last)
    year, level = start(item, "off10k", "INDKOMSTTYPE", TRANSFERS["other"])
    path[year] = level  # one-off payments this year do not continue
    result[item] = path + agreed(item, last)

    # Public consumption: what is known, and what outlook.py needs to continue it
    pay = store.get("off3.1.1")[last] / (store.get("off3.1.1") + store.get("off3.1.2"))[last]
    prices = store.get("macro.growth.consumer_price").loc[:end]
    cost = (pay * wages + (1 - pay) * prices).dropna()
    year, level = start("consumption", "nkn1", "TRANSAKT", ("P3S13D",))
    if year == last:
        level *= 1 + wages[now] / 100
    known = pd.concat([past["consumption"].loc[2000:], pd.Series({now: level})])
    store.put("consumption.known", known, UNIT)
    store.put("consumption.cost", cost.loc[now:], "Pct.")
    store.put("consumption.need", 100 * demographic_index().loc[:end], "Indeks, første år = 100")
    other = 100 * demographic_index(defence=False).loc[:end]
    store.put("consumption.need_other", other, "Indeks, første år = 100")

    # Investment: the plan, otherwise a constant share of GDP
    year, level = start("investment", "off3k", "UI", ("1.9", "1.10"))
    path = carry(level, gdp, year)
    if store.scenario != "neutral":
        plans = policy.planned(plan, "investment", price_index)
        plans = plans[plans.index > year]
        tail = carry(plans.iloc[-1], gdp, plans.index[-1])
        path = pd.concat([path.loc[: plans.index[0] - 1], plans.iloc[:-1], tail])
    extra = store.options.get("investment", 0.0) / 100 * gdp.loc[budget_year + 1 :]
    path = path.add(extra, fill_value=0.0)
    result["investment"] = path + agreed("investment", year)

    # The rest keeps its share of GDP
    for item, code in (("subsidies", "1.6"), ("abroad", "1.7.4")):
        year, level = start(item, "off3k", "UI", (code,))
        result[item] = carry(level, gdp, year) + agreed(item, year)
    ahead = range(now, end + 1)
    result["ukraine"] = policy.planned(plan, "ukraine", price_index).reindex(ahead, fill_value=0.0)
    result["special"] = special_path(store, past["special"], gdp)
    result["other_households"] = carry(past.loc[last, "other_households"], gdp, last)
    result["other_households"] += agreed("other_expenditure", last)

    table = pd.DataFrame({name: series.loc[now:end] for name, series in result.items()})
    table = pd.concat([past.drop(columns="consumption"), table]).loc[2000:]
    table["transfers"] = table.filter(like="transfers.").sum(axis=1)
    # Everything except consumption, which depends on the scenario (outlook.py)
    table["other_items"] = table[[c for c in table if "." not in c]].sum(axis=1)
    for name, series in table.items():
        store.put(f"expenditure.{name}", series, UNIT)
    taxed = [f"transfers.{group}" for group in TRANSFERS if group not in UNTAXED]
    store.put("expenditure.transfers_taxed", table[taxed].sum(axis=1), UNIT)
    # Only used to show revenue and expenditure the way the institutions do
    price = store.get("macro.growth.gdp_price").loc[now:end] / 100
    worn = depreciation(store.get("off26.2") / 1000, table["investment"], price)
    store.put("expenditure.depreciation", worn.loc[2000:], UNIT)

    spent = past.filter(like="transfers.").rename(columns=lambda c: c.removeprefix("transfers."))
    for group, errors in transfer_test(spent, index["past"]).items():
        store.put(f"expenditure.test.{group}", errors, "Pct.")
