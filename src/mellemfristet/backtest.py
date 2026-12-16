"""Back-test: the same model run as if it were an earlier autumn, next to what happened.

For each starting year every table is cut off so that it ends as many years earlier as the
starting year lies before the latest accounts. The normal steps then run unchanged. Three
things are not tested and are given as they turned out: the population, public consumption
and investment, and donations to Ukraine, because they are decided by others or published
in projections that we do not have. Legislation after the starting year is not given.
Method and limits are in docs/method.md section 3.10.
"""

import hashlib
from pathlib import Path

import pandas as pd
import statsmodels

from mellemfristet import balance, expenditure, gaps, labour_force, macro, policy, revenue
from mellemfristet import special_items as special
from mellemfristet.balance import balance_path
from mellemfristet.config import ROOT, Config
from mellemfristet.gaps import CACHE_DIR
from mellemfristet.pipeline import STEPS
from mellemfristet.statbank import Cutoff, cut_off, latest, load_specs, load_table
from mellemfristet.store import Label, Store

FIRST_ORIGIN = 2010  # the employment statistics start in 2008
HORIZON = 2036  # past the last year in the files with assumptions
DRIFT_YEARS = 10  # the drift in some transfers is an average of so many years
# Shown in full: series that are only used to link tables, and to spread public consumption
# on ages, which is not tested. None of them gives later levels to the tested items.
WHOLE = frozenset(
    {
        "ipop21",
        "ipop2021",
        "kbi04",
        "kbi4",
        "ab611x",
        "ab612",
        "aus01",
        "baro4x",
        "nasf",
        "penfor20",
    }
    | {"frdk1", "off25", "sbr01", "sygus1", "regk31", "aed022", "aed07"}
)
# One-offs that were known as such at the time and are taken out before anything is
# calculated, DKK billion (data/manual/one_offs.csv has the sources). The quarters: frozen
# holiday pay was paid out at the turn of 2020, and aid to firms is spread as the excess
# over a normal quarter of 9.6.
ONE_OFFS = {
    "off12.1.1.4": {2009: 17.1, 2013: 34.8, 2014: 62.4, 2015: 22.9},  # tax on pension savings
    "off12.1.1.1": {"2020K4": 20.1, "2021K1": 14.6},
    "off3.1.6": {
        **{"2020K1": 4.0, "2020K2": 19.3, "2020K3": 4.9, "2020K4": 8.8},
        **{"2021K1": 15.6, "2021K2": 6.3, "2021K3": 1.3, "2021K4": 1.7},
    },
}
GIVEN = ("consumption", "investment", "ukraine")  # decided by politicians
CACHED = (
    *(balance.stocks, expenditure.people, expenditure.people_before, expenditure.use_by_age),
    *(gaps.quarterly_data, gaps.all_estimates, macro.accounts, macro.bond_rate),
    *(labour_force.population, labour_force.rates_by_age, labour_force.rates_by_group),
    *(revenue.private_pensions, special.source_data),
)
BEFORE_POLICY = ("history", "potential", "labour_force", "special_items")
SOURCES = (  # the calculations are done again when one of these files changes
    *("backtest", "balance", "expenditure", "gaps", "labour_force", "macro", "manual"),
    *("policy", "revenue", "special_items", "statbank"),
)
COLUMNS = ["origin", "variable", "year", "value", "actual", "constant"]
LEVELS = {  # variables that are compared in DKK or people, the rest in pct. of GDP
    "gdp": "macro.gdp.nominal",
    "gdp_real": "macro.gdp.real",
    "employment": "macro.employment",
    "wages": "macro.wages",
    "consumption": "macro.consumption.nominal",
}


def clear_caches() -> None:
    for function in CACHED:
        function.cache_clear()


def actual_population(first: int) -> pd.DataFrame:
    """People on 1 January from the year `first`, laid out as the official projection.

    The past is the published population. The split on origin follows the employment
    statistics, which count people a month earlier. The official projection continues it.
    """
    ahead = load_table("frdk1")
    oldest = ahead["ALDER"].str.rstrip("-").astype(int).max()
    people = load_table("folk1a").query("ALDER != 'IALT'")
    people = people[people["Tid"].str.endswith("K1")]
    people = people.assign(year=people["Tid"].str[:4].astype(int), age=people["ALDER"].astype(int))
    people = people[people["year"].between(first, int(ahead["Tid"].min()) - 1)]
    people["KØN"] = people["KØN"].map({"1": "M", "2": "K"})
    people["ALDER"] = people["age"].clip(upper=oldest).astype(str)
    people["group"] = people["age"].map(labour_force.age_group)

    counted = load_table("ras201").rename(columns={"ALDER": "group"})
    counted["year"] = counted["Tid"].astype(int) + 1
    keys = ["year", "group", "KØN"]
    size = counted.groupby([*keys, "HERKOMST"])["value"].sum()
    share = (size / size.groupby(level=keys).transform("sum")).rename("share").reset_index()
    people = people.merge(share, on=keys)
    people["value"] *= people["share"]
    people["Tid"] = people["year"].astype(str)
    ahead["ALDER"] = ahead["ALDER"].str.rstrip("-")
    people = people.groupby([c for c in ahead if c != "value"], as_index=False)["value"].sum()
    return pd.concat([people[ahead.columns], ahead], ignore_index=True)


def without_one_offs(inputs: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """The annual series, and the quarterly tables, without the one-offs above."""
    inputs = inputs.astype({"value": float})
    quarterly = {}
    for name, amounts in ONE_OFFS.items():
        table, _, code = name.partition(".")
        sign = -1 if table == "off3" else 1  # effect on the balance
        for period, amount in amounts.items():
            year = int(str(period)[:4])
            for variable, change in ((name, -amount), ("off3.2.19", -sign * amount)):
                row = inputs["variable"].eq(variable) & inputs["year"].eq(year)
                inputs.loc[row, "value"] += 1000 * change
            if period != year:
                key = f"{table}k"
                frame = quarterly.setdefault(key, load_table(key).astype({"value": float}))
                column = {"off12k": "SKATTER", "off3k": "UI"}[key]
                row = frame[column].eq(code) & frame["Tid"].eq(period)
                frame.loc[row, "value"] -= 1000 * amount
    return inputs, quarterly


def known_inputs(inputs: pd.DataFrame, last: int) -> pd.DataFrame:
    """Annual series to `last`. Tax rates and parameters stay at their value that year."""
    inputs = inputs[inputs["label"] != str(Label.BENCHMARK)]
    past = inputs[inputs["year"] <= last]
    steady = past["variable"].str.match(r"rate\.|return\.|budget_factor") & past["year"].eq(last)
    unknown = inputs[(inputs["year"] > last) & inputs["variable"].str.startswith("one_off.")]
    later = [unknown.assign(value=0.0)]
    later += [past[steady].assign(year=year) for year in range(last + 1, HORIZON + 1)]
    return pd.concat([past, *later], ignore_index=True)


def run_from(last: int, inputs: pd.DataFrame, config: Config) -> Store:
    """The steps up to revenue. `last` is the year where the accounts end."""
    store = Store(known_inputs(inputs, last), "neutral", {})

    def step(name: str, where: Store) -> None:
        where.begin_step(comparison=False)
        next(s for s in STEPS if s.name == name).run(where, config)

    for name in BEFORE_POLICY:
        step(name, store)
    none = {"without": tuple(policy.measures()["agreement"].unique()), "drift": {}}
    store = store.fork(none)
    step("macro", store)
    # The drift in some transfers is an average of the latest years, as in the main run
    trial = store.fork()
    step("expenditure", trial)
    drift = {
        group: -trial.get(f"expenditure.test.{group}").iloc[-DRIFT_YEARS:].mean()
        for group in expenditure.DRIFT
    }
    store = store.fork({"drift": drift})
    step("expenditure", store)
    step("revenue", store)
    return store


def outcomes(inputs: pd.DataFrame) -> pd.DataFrame:
    """What happened: budget items in pct. of GDP, and the levels, to the latest accounts."""
    store = Store(inputs[inputs["label"] != str(Label.BENCHMARK)], "neutral", {})
    gdp = store.get("nan1.B1GQK.V_M")
    amounts = pd.concat(
        [
            revenue.history(store).add_prefix("revenue."),
            expenditure.history(store).add_prefix("expenditure."),
        ],
        axis=1,
    )
    interest = (store.get("off3.2.5") - store.get("off3.1.5")) / 1000
    amounts["balance.interest"] = interest
    amounts["balance.actual"] = store.get("off3.2.19") / 1000
    return (100 * amounts.div(gdp, axis=0)).dropna()


def projected(store: Store, actual: pd.DataFrame, last: int) -> pd.DataFrame:
    """The projection on the same form, with the political items as they turned out."""
    gdp = store.get("macro.gdp.nominal")
    years = range(last + 1, int(actual.index[-1]) + 1)
    shares = {}
    for name in actual:
        kind, _, item = name.partition(".")
        if kind == "balance":
            continue
        if item in GIVEN:
            shares[name] = actual[name]
        else:
            shares[name] = 100 * store.get(name) / gdp
    shares = pd.DataFrame(shares).loc[years]
    income = shares.filter(like="revenue.").sum(axis=1)
    primary = income - shares.filter(like="expenditure.").sum(axis=1)
    path = balance_path(store, primary / 100 * gdp.loc[years])
    net = path["interest_income"] - path["interest_expense"]
    shares["balance.interest"] = 100 * net / gdp.loc[years]
    shares["balance.actual"] = 100 * path["actual"] / gdp.loc[years]
    return shares


def back_test(inputs: pd.DataFrame) -> pd.DataFrame:
    """One row per starting year, variable and projected year.

    `constant` is the value in the last year with accounts: the simplest rule there is.
    """
    inputs, quarterly = without_one_offs(inputs)
    actual = outcomes(inputs)
    newest = int(actual.index[-1])
    config = Config(HORIZON, "neutral", {"neutral": "Test"})
    rows = []
    reference = None
    for last in range(newest, FIRST_ORIGIN - 1, -1):
        clear_caches()
        cutoff = Cutoff(newest - last, WHOLE, quarterly | {"frdk1": actual_population(last + 1)})
        try:
            with cut_off(cutoff):
                store = run_from(last, inputs, config)
                if last == newest:  # gives the actual levels, not a test
                    reference = store
                    continue
                shares = projected(store, actual, last)
        finally:
            clear_caches()
        tables = {name: (shares[name], actual[name]) for name in shares}
        for name, key in LEVELS.items():
            found = reference.get(key).loc[:newest]
            tables[name] = store.get(key).loc[last + 1 : newest], found
        for name, (value, true) in tables.items():
            for year, number in value.items():
                rows.append((last, name, year, number, true[year], true[last]))
    return pd.DataFrame(rows, columns=COLUMNS)


def cached_back_test(inputs: pd.DataFrame, folder: Path = CACHE_DIR) -> pd.DataFrame:
    """`back_test` takes some minutes, so it is kept until data or calculations change."""
    digest = hashlib.sha256(statsmodels.__version__.encode())
    for name in SOURCES:
        digest.update((ROOT / "src" / "mellemfristet" / f"{name}.py").read_bytes())
    for path in sorted((ROOT / "data" / "manual").glob("*.csv")):
        digest.update(path.read_bytes())
    for spec in load_specs():
        digest.update(latest(spec.key)["sha256"].encode())
    path = folder / f"back_test_{digest.hexdigest()[:16]}.csv"
    if not path.exists():
        result = back_test(inputs)
        folder.mkdir(exist_ok=True)
        for old in folder.glob("back_test_*.csv"):
            old.unlink()
        result.to_csv(path, index=False, lineterminator="\n")
    return pd.read_csv(path)
