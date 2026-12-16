"""From actual to structural balance. The method is documented in docs/method.md.

Actual figures are in pct. of actual GDP and structural figures in pct. of structural
GDP. Gaps are in pct.
"""

import pandas as pd

from mellemfristet.benchmarks import ITEMS, publications
from mellemfristet.config import Config
from mellemfristet.store import Store

EMPLOYMENT_WEIGHT = 0.6  # the rest is the weight on the output gap
METHOD_SINCE = "2025-05"  # FM changed the conversion to structural GDP in May 2025


def structural_balance(
    actual: pd.Series,
    items: pd.DataFrame,
    structural_items: pd.DataFrame,
    output_gap: pd.Series,
    employment_gap: pd.Series,
    budget_factor: pd.Series,
    other: pd.Series,
) -> pd.DataFrame:
    """The steps from actual to structural balance, one row per year.

    `items` holds the special items, one column each, and `structural_items` their
    structural levels. All other revenue and expenditure is corrected by the gap.
    `other` is one-offs that are not part of any special item.
    """
    if set(items) != set(structural_items):
        raise ValueError("Actual and structural levels must cover the same items")
    for name, data in {
        "special items": items,
        "structural levels": structural_items,
        "output gap": output_gap,
        "employment gap": employment_gap,
        "budget factor": budget_factor,
        "other corrections": other,
    }.items():
        if not data.index.equals(actual.index):
            raise ValueError(f"The years for {name} differ from those for the actual balance")
        if data.isna().any(axis=None):
            raise ValueError(f"Missing values in {name}")
    if actual.isna().any() or actual.index.has_duplicates:
        raise ValueError("Missing values or repeated years in the actual balance")

    weighted_gap = EMPLOYMENT_WEIGHT * employment_gap + (1 - EMPLOYMENT_WEIGHT) * output_gap
    ordinary = actual - items.sum(axis=1)
    # Ordinary items are also converted from pct. of actual to pct. of structural GDP
    conversion = -ordinary * output_gap / 100
    steps = pd.DataFrame(
        {
            "weighted_gap": weighted_gap,
            "step.actual": actual,
            "step.cyclical": budget_factor * weighted_gap + conversion,
            **{f"step.{item}": items[item] - structural_items[item] for item in items},
            "step.other": other,
        }
    )
    corrections = ["step.cyclical", *(f"step.{item}" for item in items), "step.other"]
    steps["step.structural"] = actual - steps[corrections].sum(axis=1)
    return steps


def comparable_publications() -> list[str]:
    """FM projections with a full correction table, calculated with the current method."""
    return [
        name
        for name, meta in publications().items()
        if meta["institution"] == "FM"
        and "transcribed" in meta
        and str(meta["published"]) >= METHOD_SINCE
    ]


def check_against_fm(store: Store, config: Config) -> None:
    """Run the calculation on FM's own figures, so that errors in it would show."""
    for name in comparable_publications():

        def levels(kind: str, name: str = name) -> pd.DataFrame:
            return pd.DataFrame({item: store.get(f"{name}.level.{item}.{kind}") for item in ITEMS})

        steps = structural_balance(
            actual=store.get(f"{name}.step.actual"),
            items=levels("actual"),
            structural_items=levels("structural"),
            output_gap=store.get(f"{name}.level.output_gap"),
            employment_gap=store.get(f"{name}.level.employment_gap"),
            budget_factor=store.get(f"{name}.budget_factor"),
            other=store.get(f"{name}.step.other"),
        )
        for step in ("step.cyclical", "step.structural"):
            store.put(f"check.{name}.{step}", steps[step], "Pct. af BNP")
