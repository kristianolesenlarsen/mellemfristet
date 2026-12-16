"""Our own structural balance for the years with public accounts (task 9)."""

import pandas as pd

from mellemfristet.config import Config
from mellemfristet.special_items import (
    FIRST_YEAR,
    Options,
    actual_levels,
    structural_levels,
)
from mellemfristet.store import Store
from mellemfristet.structural import structural_balance

GAP_VARIANTS = ("", ".stiff", ".loose", ".hp", ".hp_1600")
ITEM_VARIANTS = (
    Options(),
    Options(smoothing=400),
    Options(smoothing=10_000),
    Options(extend=False),
    Options(pension_return=4.1),  # the return DØRS uses
)
UNIT = "Pct. af strukturelt BNP"


def balance(
    store: Store,
    *,
    gap: str = "",
    options: Options | None = None,
    first: int = FIRST_YEAR,
    last: int | None = None,
) -> pd.DataFrame:
    """All steps from actual to structural balance, for one set of choices.

    With `last`, only data for the years until then are used.
    """
    actual = actual_levels(store, last)
    structural = structural_levels(store, actual, options).loc[first:]
    years = structural.index
    one_offs = store.get("one_off.other").reindex(years, fill_value=0.0)
    gdp = store.get("nan1.B1GQK.V_M").loc[years]
    return structural_balance(
        actual=store.get("history.balance").loc[years],
        items=actual.loc[years],
        structural_items=structural,
        output_gap=store.get(f"gap.output{gap}").loc[years],
        employment_gap=store.get(f"gap.employment{gap}").loc[years],
        budget_factor=store.get("budget_factor").loc[years],
        other=one_offs / gdp * 100,
    )


def real_time(store: Store) -> pd.Series:
    """The structural balance for each year, using only data up to that same year.

    The gaps stop at the third quarter of the year. Later revisions of the data
    themselves are not part of the test.
    """
    end = store.get("history.balance").index[-1]
    years = [y for y in store.get("gap.output.real_time").index if y <= end]
    rows = [balance(store, gap=".real_time", first=y, last=y)["step.structural"] for y in years]
    return pd.concat(rows)


def historical_balance(store: Store, config: Config) -> None:
    headline = balance(store)
    for name in headline.columns.drop("weighted_gap"):
        store.put(f"own.{name}", headline[name], UNIT)
    used = store.get("budget_factor").loc[headline.index]
    store.put("own.budget_factor", used, "Pct. af BNP pr. pct. gab")
    variants = pd.DataFrame(
        {
            **{f"gap{g}": balance(store, gap=g)["step.structural"] for g in GAP_VARIANTS},
            **{str(o): balance(store, options=o)["step.structural"] for o in ITEM_VARIANTS},
        }
    )
    store.put("own.structural.low", variants.min(axis=1), UNIT)
    store.put("own.structural.high", variants.max(axis=1), UNIT)
    store.put("own.structural.real_time", real_time(store), UNIT)
