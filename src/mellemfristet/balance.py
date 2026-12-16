"""Interest, debt, assets and the actual balance to the horizon (task 14).

Interest is calculated on the stocks at the beginning of the year, so nothing has to be
solved at the same time. Method in docs/method.md section 3.8.
"""

from functools import cache

import pandas as pd

from mellemfristet.config import Config
from mellemfristet.statbank import load_table
from mellemfristet.store import Store

REPLACED = 1 / 8  # share of the debt that gets a new interest rate each year
UNIT = "Mia. kr."


@cache
def stocks() -> pd.DataFrame:
    """Financial assets, net wealth and EMU debt at the end of the year, DKK billion."""
    frame = load_table("off13").query("KONTO == 'U' and KONSOL == 'CO' and AKTPAS == 'AS'")
    wide = frame.pivot(index="Tid", columns="FININS", values="value")
    debt = load_table("edp1").query("FUNKTION == 'GAELD' and ENHED == 'DKK'")
    table = pd.DataFrame(
        {
            "loans": wide["F.4"],
            "deposits": wide["F.2"] + wide["F.3"],  # also bonds
            "shares": wide["F.5"],
            "wealth": wide["BF.90"],
            "debt": debt.set_index("Tid")["value"],
        }
    )
    return (table / 1000).dropna().rename(index=int)


def roll(
    primary: pd.Series, gdp: pd.Series, bond: pd.Series, start: pd.Series, rates: dict
) -> pd.DataFrame:
    """Year by year from the stocks in `start`.

    A surplus reduces the debt. Loans (students, social housing) grow with GDP and are
    financed with debt. Shares keep their share of GDP through higher prices. Deposits
    and bonds stay unchanged in DKK.
    """
    loans, deposits, shares = start["loans"], start["deposits"], start["shares"]
    wealth, debt, cost = start["wealth"], start["debt"], rates["cost"]
    rows = {}
    for year in primary.index:
        growth = gdp[year] / gdp[year - 1] - 1
        cost += REPLACED * (bond[year] - cost)
        income = rates["income"] * (loans + deposits) + rates["dividend"] * shares
        expense = cost / 100 * debt
        surplus = primary[year] + income - expense
        lending, gain = growth * loans, growth * shares
        loans, shares = loans + lending, shares + gain
        debt += lending - surplus
        wealth += surplus + gain
        rows[year] = {
            "interest_income": income,
            "interest_expense": expense,
            "actual": surplus,
            "gain": gain,
            "lending": lending,
            "debt": debt,
            "wealth": wealth,
            "cost": cost,
        }
    return pd.DataFrame(rows).T


def balance_path(store: Store, primary: pd.Series) -> pd.DataFrame:
    """The balance and the stocks that follow from a primary balance after the accounts."""
    income, expense = store.get("off3.2.5") / 1000, store.get("off3.1.5") / 1000
    last = int(expense.index[-1])
    known = stocks()
    if known.index[-1] != last or primary.index[0] != last + 1:
        raise ValueError("The projection must start right after the latest accounts")
    opening = known.loc[last - 1]
    dividends = store.get("off18.21")[last] / 1000
    rates = {
        "income": (income[last] - dividends) / (opening["loans"] + opening["deposits"]),
        "dividend": dividends / opening["shares"],
        "cost": 100 * expense[last] / opening["debt"],  # pct.
    }
    gdp, bond = store.get("macro.gdp.nominal"), store.get("macro.rate.bond")
    return roll(primary, gdp, bond, known.loc[last], rates)


def balance(store: Store, config: Config) -> None:
    gdp = store.get("macro.gdp.nominal").loc[: config.horizon]
    surplus = store.get("off3.2.19") / 1000
    last = int(surplus.index[-1])
    primary = (store.get("revenue.total") - store.get("expenditure.total")).dropna()
    path = balance_path(store, primary.loc[last + 1 :])
    past = {
        "interest_income": store.get("off3.2.5") / 1000,
        "interest_expense": store.get("off3.1.5") / 1000,
        "actual": surplus,
        "debt": stocks()["debt"],
        "wealth": stocks()["wealth"],
    }
    for name, series in past.items():
        joined = pd.concat([series.loc[2000:last], path[name]])
        store.put(f"balance.{name}.bn", joined, UNIT)
        store.put(f"balance.{name}", 100 * joined / gdp.loc[joined.index], "Pct. af BNP")
    store.put("balance.primary.bn", primary, UNIT)
    store.put("balance.primary", 100 * primary / gdp.loc[primary.index], "Pct. af BNP")
    store.put("balance.gain.bn", path["gain"], UNIT)
    store.put("balance.lending.bn", path["lending"], UNIT)
    store.put("balance.rate.cost", path["cost"], "Pct.")
