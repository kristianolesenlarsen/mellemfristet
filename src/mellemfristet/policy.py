"""Assumed policy: measures that are agreed or adopted, and the plan for public spending.

Both are files in data/manual that a person can edit. Nothing in the code depends on
which measures they hold:

    policy_measures.csv   one row per measure, effect on the balance in DKK million
    spending_plan.csv     public consumption, investment, defence, donations to Ukraine
                          and the targets for the structural balance

Method and instructions are in docs/method.md section 3.5.
"""

from pathlib import Path

import pandas as pd

from mellemfristet.manual import MANUAL_DIR, _read
from mellemfristet.store import Store

MEASURES, PLAN = "policy_measures.csv", "spending_plan.csv"
STATUS = {"agreed", "adopted", "proposed"}
# The budget items a measure may hit
REVENUE_ITEMS = {
    *("personal", "labour_market", "other_personal", "share", "corporate", "pal", "vat"),
    *("excise", "registration", "land", "other_indirect", "north_sea", "other_revenue"),
}
TRANSFERS = {
    *("pension", "disability", "civil_servants", "early_retirement", "unemployment", "cash"),
    *("sickness", "students", "children", "housing", "other"),
}
EXPENDITURE_ITEMS = {
    *("consumption", "investment", "subsidies", "abroad", "other_expenditure"),
    *(f"transfers.{group}" for group in TRANSFERS),
}
YEARLY = {"consumption_growth", "investment", "ukraine", "defence"}
PLAN_VARIABLES = YEARLY | {"structural_target"}


def measures(folder: Path = MANUAL_DIR) -> pd.DataFrame:
    """The measures, with one column per year (as a number). Errors are caught early."""
    frame = _read(MEASURES, folder)
    years = [int(c) for c in frame if c.isdigit()]
    if not years or years != list(range(years[0], years[-1] + 1)):
        raise ValueError(f"{MEASURES}: the years must follow each other")
    for column, allowed in {
        "active": {"yes", "no"},
        "handling": {"add", "in_plan"},
        "status": STATUS,
        "item": REVENUE_ITEMS | EXPENDITURE_ITEMS,
    }.items():
        if unknown := set(frame[column]) - allowed:
            raise ValueError(f"{MEASURES}: unknown {column} {sorted(unknown)}")
    if frame.duplicated(["agreement", "measure"]).any():
        raise ValueError(f"{MEASURES}: the same measure appears twice")
    if (frame["item"].eq("consumption") & frame["handling"].ne("in_plan")).any():
        raise ValueError(f"{MEASURES}: consumption is set in {PLAN}; use handling in_plan")
    return frame.rename(columns={str(year): year for year in years})


def spending_plan(folder: Path = MANUAL_DIR) -> pd.DataFrame:
    frame = _read(PLAN, folder)
    if unknown := set(frame["variable"]) - PLAN_VARIABLES:
        raise ValueError(f"{PLAN}: unknown variables {sorted(unknown)}")
    for variable, rows in frame.groupby("variable"):
        years = sorted(rows["year"])
        if variable in YEARLY and years != list(range(years[0], years[-1] + 1)):
            raise ValueError(f"{PLAN}: the years for {variable} must follow each other")
    return frame


def amounts(frame: pd.DataFrame, gdp: pd.Series) -> pd.DataFrame:
    """Effect on the balance in DKK billion at current prices, measures by year.

    Amounts grow with nominal GDP from their own price level, so the effect in the last
    given year stays a constant share of GDP. A measure that ends has a zero there.
    """
    given = [c for c in frame if isinstance(c, int)]
    years = [y for y in gdp.index if y >= given[0]]
    table = frame[given].astype(float).reindex(columns=years).ffill(axis=1) / 1000
    level = gdp.loc[frame["price_year"]].to_numpy()
    for year in years:
        table[year] *= gdp[year] / level
    return table


def effect(frame: pd.DataFrame, gdp: pd.Series, item: str, known: int) -> pd.Series:
    """Effect on one item of the active measures, compared with the rules in `known`.

    `known` is the latest year where the item itself is observed. What already applied
    that year is part of the observed level and must not be counted again.
    """
    active = frame["active"].eq("yes") & frame["handling"].eq("add")
    total = amounts(frame[active & frame["item"].eq(item)], gdp).sum()
    already = total.get(known, 0.0) / gdp[known]
    return (total - already * gdp.loc[total.index]).reindex(gdp.index, fill_value=0.0)


def for_scenario(store: Store) -> pd.DataFrame:
    """The measures in use, after changes made in a sensitivity test."""
    frame = measures()
    if without := store.options.get("without"):
        frame = frame[~frame["agreement"].isin(without)]
    if tax := store.options.get("tax"):
        years = [c for c in frame if isinstance(c, int)]
        first = int(planned(spending_plan(), "consumption_growth").index[0])  # price level
        row = {
            **{"active": "yes", "agreement": "Test", "measure": "Lavere skat"},
            **{"item": "other_revenue", "handling": "add", "price_year": first},
            **{"status": "proposed", "source": "-"},
            **(-1000.0 * tax * phase_in(years)).to_dict(),
        }
        frame = pd.concat([frame, pd.DataFrame([row])], ignore_index=True)
    return frame


def phase_in(years, full: int | None = None) -> pd.Series:
    """Weights for changes in a sensitivity test: 0 in the budget year, 1 from `full` on.

    A straight line in between. `full` is the first year with a target for the structural
    balance, which is the end of the government's plan, unless another year is given.
    """
    plan = spending_plan()
    first = int(planned(plan, "consumption_growth").index[0])
    full = full or int(planned(plan, "structural_target").index[0])
    weights = {year: min(max((year - first) / (full - first), 0.0), 1.0) for year in years}
    return pd.Series(weights, dtype=float)


def planned(plan: pd.DataFrame, variable: str, prices: pd.Series | None = None) -> pd.Series:
    """One series from the plan. Amounts are moved to current prices with a price index."""
    rows = plan[plan["variable"] == variable].sort_values("year").set_index("year")
    if prices is None:
        return rows["value"].astype(float)
    return rows["value"] * prices.loc[rows.index] / prices.loc[rows["price_year"]].to_numpy()
