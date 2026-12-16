"""Public consumption by scenario, projected structural balance and fiscal space (task 15).

Revenue and all other expenditure are known when this module starts. Consumption is
then set by the scenario:

    planned   the spending plan, afterwards demographics and prosperity, while defence
              keeps its share of GDP
    neutral   demographics and prosperity from the first projected year
    target    solved, so the structural balance follows the government's targets

Fiscal space is how much public consumption can grow in the `target` scenario, in fixed
prices, as the Ministry of Finance defines it. Method in docs/method.md section 3.9.
"""

import numpy as np
import pandas as pd

from mellemfristet import policy
from mellemfristet.balance import balance_path
from mellemfristet.benchmarks import ITEMS
from mellemfristet.config import Config
from mellemfristet.special_items import moving_average
from mellemfristet.store import Store
from mellemfristet.structural import structural_balance

UNIT = "Mia. kr."
TOLERANCE = 0.0005  # pct. of GDP


# --- Structural balance in the projected years -------------------------------------------


def item_levels(store: Store, path: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Actual and structural level of the special items in the projected years.

    `path` is the result of `balance_path`. Corporate, share and pension yield tax have
    a normal level from revenue.py. The other items use the same centred average as in
    the past, now with our own projection in place of constant years.
    """
    gdp = store.get("macro.gdp.nominal").loc[: path.index[-1]]
    years = path.index

    def share(series: pd.Series) -> pd.Series:
        return (100 * series / gdp).dropna()

    net_interest = store.get("off3.2.5") / 1000 - store.get("off3.1.5") / 1000
    net_interest = pd.concat([net_interest, path["interest_income"] - path["interest_expense"]])
    special = store.get("revenue.special") - store.get("expenditure.special")
    actual = pd.DataFrame(
        {
            **{
                item: share(store.get(f"revenue.{item}"))
                for item in ("corporate", "registration", "share", "pal", "north_sea")
            },
            "interest": share(net_interest),
            "special": share(special),
        }
    )[list(ITEMS)].loc[2000:]
    one_offs = store.get("one_off.special").reindex(actual.index, fill_value=0.0)
    regular = actual["special"] - 100 * one_offs / gdp.loc[actual.index]
    structural = pd.DataFrame(
        {
            **{i: store.get(f"revenue.normal.{i}") for i in ("corporate", "share", "pal")},
            **{i: moving_average(actual[i]) for i in ("registration", "north_sea", "interest")},
            "special": moving_average(regular),
        }
    )[list(ITEMS)]
    return actual.loc[years], structural.loc[years]


def structural_path(store: Store, primary: pd.Series) -> dict[str, pd.DataFrame]:
    """Everything that follows from the primary balance in the projected years."""
    path = balance_path(store, primary)
    years = path.index
    gdp = store.get("macro.gdp.nominal").loc[years]
    actual, structural = item_levels(store, path)
    one_offs = store.get("one_off.other").reindex(years, fill_value=0.0)
    steps = structural_balance(
        actual=100 * path["actual"] / gdp,
        items=actual,
        structural_items=structural,
        output_gap=store.get("macro.gap.output").loc[years],
        employment_gap=store.get("macro.gap.employment").loc[years],
        budget_factor=store.get("budget_factor").loc[years],
        other=100 * one_offs / gdp,
    )
    return {"path": path, "steps": steps, "items": actual, "structural_items": structural}


# --- Consumption ----------------------------------------------------------------------


def grow(
    level: float,
    start: int,
    volume: pd.Series,
    need: pd.Series,
    value: pd.Series,
    cost: pd.Series,
    defence: pd.Series | None = None,
) -> pd.Series:
    """Nominal consumption after `start`. `volume` is planned real growth in pct.

    In years without a plan each user gets services that grow in value with wages.
    `defence` has its own path and is then not part of those services.
    """
    levels = {start: level}
    for year in range(start + 1, int(cost.index[-1]) + 1):
        before = levels[year - 1]
        if year in volume.index:
            levels[year] = before * (1 + volume[year] / 100) * (1 + cost[year] / 100)
            continue
        change = need[year] / need[year - 1] * (1 + value[year] / 100)
        if defence is None:
            levels[year] = before * change
        else:
            levels[year] = (before - defence[year - 1]) * change + defence[year]
    return pd.Series(levels)


def target_path(targets: pd.Series, start: int, today: float, end: int) -> pd.Series:
    """The government's targets, with straight lines from the latest budget year."""
    years = np.arange(start + 1, end + 1)
    points = targets[targets.index > start]
    values = np.interp(years, [start, *points.index], [today, *points])
    return pd.Series(values, years)


def solve(store: Store, consumption: pd.Series, others: pd.Series, start: int) -> pd.Series:
    """Consumption after `start` that puts the structural balance on the target path."""
    targets = policy.planned(policy.spending_plan(), "structural_target")
    structural_gdp = store.get("macro.gdp.structural")
    consumption = consumption.copy()
    wanted = store.options.get("wanted")  # a sensitivity test keeps the path of the main run
    for _ in range(50):
        balance = structural_path(store, others - consumption)["steps"]["step.structural"]
        if wanted is None:  # the years up to `start` do not change
            wanted = target_path(targets, start, balance[start], int(consumption.index[-1]))
        missing = (balance - wanted).loc[start + 1 :]
        if missing.abs().max() < TOLERANCE:
            return consumption
        consumption.loc[missing.index] += missing / 100 * structural_gdp.loc[missing.index]
    raise RuntimeError("No path for consumption meets the targets")


def consumption(store: Store, config: Config) -> None:
    """Sets public consumption and adds up expenditure."""
    known = store.get("consumption.known")
    now, end = int(known.index[-1]), config.horizon
    cost, need = store.get("consumption.cost"), store.get("consumption.need")
    wages = store.get("macro.growth.wages").loc[:end]
    plan = policy.planned(policy.spending_plan(), "consumption_growth")
    plan = plan[plan.index > now]
    budget_year = int(plan.index[0]) if len(plan) else now + 1
    military, need_other = store.get("defence.consumption.bn"), store.get("consumption.need_other")
    if store.scenario == "neutral":  # no plan, and no lift of defence
        level = grow(known[now], now, plan.iloc[:0], need, wages, cost)
    else:
        level = grow(known[now], now, plan, need_other, wages, cost, military)
    if store.scenario == "target":
        revenue, other = store.get("revenue.total"), store.get("expenditure.other_items")
        level = solve(store, level, (revenue - other).loc[now:], budget_year)
        balance = structural_path(store, (revenue - other).loc[now:] - level)["steps"]
        wanted = balance["step.structural"].loc[budget_year + 1 :]
        store.put("space.target", wanted, "Pct. af strukturelt BNP")

    total = pd.concat([known.iloc[:-1], level])
    store.put("expenditure.consumption", total, UNIT)
    store.put("expenditure.total", total + store.get("expenditure.other_items"), UNIT)
    prices = (1 + cost.loc[budget_year + 1 :] / 100).cumprod()
    prices = pd.concat([pd.Series({budget_year: 1.0}), prices])
    growth = 100 * ((1 + level.pct_change()) / (1 + cost.loc[level.index] / 100) - 1)
    store.put("consumption.real_growth", growth.dropna(), "Pct.")
    start = level[budget_year]
    unit = f"Mia. kr., {budget_year}-priser"
    store.put("space.growth", (level.loc[budget_year:] / prices - start), unit)
    # What the rest of the services need, and what defence needs, out of that growth
    pull = need_other.loc[budget_year:end] / need_other[budget_year] - 1
    store.put("space.demography", (start - military[budget_year]) * pull, unit)
    needed = military.loc[budget_year:end] / prices - military[budget_year]
    store.put("space.defence", needed, unit)
    claims = store.get("space.demography") + store.get("space.defence")
    store.put("space.free", store.get("space.growth") - claims, unit)
    store.put("space.gdp", store.get("macro.gdp.nominal").loc[budget_year:end] / prices, unit)


def projected_structural(store: Store, config: Config) -> None:
    """The last steps from actual to structural balance in all projected years."""
    primary = store.get("balance.primary.bn")
    last = int(store.get("own.step.structural").index[-1])
    result = structural_path(store, primary.loc[last + 1 : config.horizon])
    for name in result["steps"].columns.drop("weighted_gap"):
        joined = pd.concat([store.get(f"own.{name}"), result["steps"][name]])
        store.put(f"outlook.{name}", joined, "Pct. af strukturelt BNP")
    for item in ITEMS:
        for kind, key in (("actual", "items"), ("structural", "structural_items")):
            joined = pd.concat([store.get(f"item.{item}.{kind}"), result[key][item]])
            store.put(f"outlook.item.{item}.{kind}", joined, "Pct. af BNP")


# --- Sensitivity of fiscal space ---------------------------------------------------------

# One change at a time. The report scales and adds them, which is nearly exact
# (tests/test_outlook.py). The size of each step is what `1` means on the slider.
# Changes start after the budget year and grow in a straight line (policy.phase_in).
CHANGES = {
    "target": {"target": -0.1},  # pct. of GDP, a weaker target at the horizon
    "productivity": {"productivity": 0.1},  # pct.-points more growth in every year
    "employment": {"employment": 10.0},  # thousand people at the horizon
    "tax": {"tax": 1.0},  # DKK bn a year, lower taxes from 2030
    "investment": {"investment": 0.1},  # pct. of GDP from 2030
    "bond": {"bond": 0.5},  # pct.-points from 2030
}


def fiscal_space(store: Store, config: Config, rerun) -> None:
    """How fiscal space changes with each assumption. `rerun(options)` gives a new store."""
    base, wanted = store.get("space.growth"), store.get("space.target")
    ramp = policy.phase_in(wanted.index, config.horizon)
    agreements = policy.measures()["agreement"].drop_duplicates()
    changes = CHANGES | {f"without.{i}": {"without": (a,)} for i, a in enumerate(agreements)}
    for name, options in changes.items():
        path = wanted + options.get("target", 0.0) * ramp
        other = rerun(options | {"wanted": path}).get("space.growth")
        store.put(f"space.change.{name}", other - base, "Mia. kr.")
