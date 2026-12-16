"""Hand-kept inputs in data/manual: tax rates, published parameters and one-offs."""

from pathlib import Path

import pandas as pd

from mellemfristet.config import ROOT
from mellemfristet.store import INPUT_COLUMNS, Label

MANUAL_DIR = ROOT / "data" / "manual"
LAST_YEAR = 2035  # parameters stay at their latest value until this year
GROUPS = {"special", "other"}


def _read(name: str, folder: Path) -> pd.DataFrame:
    frame = pd.read_csv(folder / name, sep=";", encoding="utf-8")
    if frame.isna().any(axis=None):
        raise ValueError(f"{name}: every row must be complete, including the source")
    return frame


def one_offs(folder: Path = MANUAL_DIR) -> pd.DataFrame:
    """One row per item: year, group, item, amount in DKK billion and source.

    Revenue is positive and expenditure negative. `special` items are part of the
    special budget items, `other` items are corrected separately.
    """
    frame = _read("one_offs.csv", folder)
    if unknown := set(frame["group"]) - GROUPS:
        raise ValueError(f"one_offs.csv: unknown groups {sorted(unknown)}")
    if frame.duplicated(["year", "group", "item"]).any():
        raise ValueError("one_offs.csv: the same item appears twice in a year")
    return frame


def pension_ages(folder: Path = MANUAL_DIR) -> pd.DataFrame:
    """The state pension age by first year of birth, oldest cohorts first."""
    frame = _read("pension_age.csv", folder)
    if not (
        frame["first_birth_year"].is_monotonic_increasing and frame["age"].is_monotonic_increasing
    ):
        raise ValueError("pension_age.csv: both columns must rise from row to row")
    return frame


def load_inputs(folder: Path = MANUAL_DIR) -> pd.DataFrame:
    """Annual series in the common input format."""
    parameters = _read("parameters.csv", folder)
    rows = []
    for variable, steps in parameters.groupby("variable"):
        steps = steps.sort_values("first_year")
        ends = [*(steps["first_year"].iloc[1:] - 1), LAST_YEAR]
        for step, end in zip(steps.itertuples(), ends, strict=True):
            for year in range(step.first_year, end + 1):
                rows.append((variable, year, step.value, step.unit, step.label, step.source))
    for (group, year), items in one_offs(folder).groupby(["group", "year"]):
        source = "; ".join(items["source"].drop_duplicates())
        rows.append(
            (
                f"one_off.{group}",
                year,
                items["amount"].sum(),
                "Mia. kr.",
                str(Label.POLICY),
                source,
            )
        )
    return pd.DataFrame(rows, columns=INPUT_COLUMNS)
