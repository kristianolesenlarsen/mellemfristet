"""Defence spending: from the NATO target to public consumption (task 13).

The target in spending_plan.csv is a share of GDP by NATO's definition. The national
accounts count less, for two reasons: NATO includes some costs outside the defence
ministry, and the accounts wait until equipment is delivered. This module turns the
target into the accounts and splits it in consumption, investment and support abroad.

Consumption and investment to 2030 come from the spending plan, which already includes
the lift, so nothing is added here. The result decides how consumption grows after the
plan ends, and how much of the fiscal space defence takes (outlook.py).
Method and limits are in docs/method.md section 3.6.
"""

import numpy as np
import pandas as pd

from mellemfristet import policy
from mellemfristet.config import Config
from mellemfristet.statbank import load_table
from mellemfristet.store import Store

FUNCTION = "2"  # defence in the classification of government functions
TYPES = {  # StatBank OFF25 codes
    "consumption": ("1.1", "1.2", "1.4"),
    "investment": ("1.9",),
    "abroad": ("1.7.4", "1.14.4"),
}
NORMAL_YEARS = slice(2021, 2022)  # before the build-up: the difference is only definitions
UNIT = "Pct. af BNP"


def in_accounts() -> pd.DataFrame:
    """Defence in the national accounts, DKK billion."""
    frame = load_table("off25")
    frame = frame[frame["FUNKTION"] == FUNCTION]
    wide = frame.pivot(index="Tid", columns="UDTYPE", values="value").rename(index=int) / 1000
    return pd.DataFrame(
        {name: wide[list(codes)].sum(axis=1, min_count=1) for name, codes in TYPES.items()}
    )


def split(
    target: pd.Series, accounts: pd.DataFrame, ukraine: pd.Series, delivered: int
) -> pd.DataFrame:
    """The target year by year as it appears in the accounts. Everything in pct. of GDP.

    `accounts` is the past, and `ukraine` planned support. From the year `delivered`
    there is no delay left. The delay in the latest accounts closes in equal steps.
    """
    last = int(accounts.index[-1])
    total = accounts.sum(axis=1)
    definition = (target - total).loc[NORMAL_YEARS].mean()
    delay_now = target[last] - total[last] - definition
    years = np.arange(last + 1, int(target.index[-1]) + 1)
    delay = delay_now * np.clip((delivered - years) / (delivered - last), 0, 1)
    table = pd.DataFrame(index=years)
    table["definition"] = definition
    table["delay"] = delay
    table["investment"] = accounts["investment"][last]
    table["abroad"] = ukraine.loc[years]
    table["consumption"] = target.loc[years] - table.sum(axis=1)
    past = accounts.assign(definition=definition)
    past["delay"] = target.reindex(past.index) - past.sum(axis=1)
    past = past.loc[target.index[0] :]
    return pd.concat([past, table])[["consumption", "investment", "abroad", "definition", "delay"]]


def defence(store: Store, config: Config) -> None:
    gdp = store.get("macro.gdp.nominal").loc[: config.horizon]
    plan = policy.spending_plan()
    target = policy.planned(plan, "defence")
    target = target.reindex(range(target.index[0], config.horizon + 1)).ffill()
    accounts = 100 * in_accounts().div(gdp, axis=0).dropna()
    ukraine = 100 * store.get("expenditure.ukraine") / gdp
    budget_year = int(policy.planned(plan, "consumption_growth").index[0])
    parts = split(target, accounts, ukraine, budget_year)
    store.put("defence.nato", target, UNIT)
    for name, series in parts.items():
        store.put(f"defence.{name}", series, UNIT)
    store.put("defence.accounts", accounts.sum(axis=1), UNIT)
    store.put(
        "defence.consumption.bn", parts["consumption"] * gdp.loc[parts.index] / 100, "Mia. kr."
    )
