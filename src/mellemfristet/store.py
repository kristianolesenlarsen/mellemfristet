"""Labelled annual series, and the rules for who may read them.

All inputs share one table format: variable, year, value, unit, label, source.
See PROJECT.md section 3.2 for the meaning of the labels.
"""

from copy import copy
from enum import StrEnum

import pandas as pd

INPUT_COLUMNS = ["variable", "year", "value", "unit", "label", "source"]
RESULT_COLUMNS = ["scenario", "variable", "year", "value", "unit", "label", "borrowed"]


class Label(StrEnum):
    DATA = "data"
    PARAMETER = "parameter"
    POLICY = "policy"
    BENCHMARK = "benchmark"
    RESULT = "result"  # calculated by us


class IndependenceError(Exception):
    """A projection step tried to use somebody else's estimate."""


def empty_inputs() -> pd.DataFrame:
    return pd.DataFrame(columns=INPUT_COLUMNS)


def check_inputs(inputs: pd.DataFrame) -> pd.DataFrame:
    """Validate an input table. Raises ValueError on the first problem."""
    if list(inputs.columns) != INPUT_COLUMNS:
        raise ValueError(f"Expected columns {INPUT_COLUMNS}, got {list(inputs.columns)}")
    if inputs.isna().any(axis=None):
        raise ValueError("Inputs contain missing values; leave the row out instead")
    if inputs.duplicated(["variable", "year"]).any():
        raise ValueError("Inputs contain the same variable and year more than once")
    if (inputs["source"].astype(str).str.strip() == "").any():
        raise ValueError("Every input needs a source")
    unknown = set(inputs["label"]) - (set(Label) - {Label.RESULT})
    if unknown:
        raise ValueError(f"Unknown input labels: {sorted(unknown)}")
    for column in ("label", "unit"):
        if (inputs.groupby("variable")[column].nunique() > 1).any():
            raise ValueError(f"A variable must have the same {column} in all years")
    return inputs


class Store:
    """The series available to the model steps within one scenario.

    Projection steps cannot read benchmarks unless the exception is declared in
    config.toml. Anything calculated from a borrowed series is marked with it,
    and anything a comparison step produces counts as a benchmark itself, so
    others' estimates cannot slip in through an intermediate result.
    """

    def __init__(self, inputs: pd.DataFrame, scenario: str, borrowed: dict[str, str]):
        self.scenario = scenario
        self._allowed = borrowed
        self.options: dict = {}  # changed assumptions, see outlook.py
        self._series: dict[str, pd.Series] = {}
        self._meta: dict[str, dict] = {}
        self._results: list[str] = []
        self._comparison = False
        self._used: set[str] = set()
        for variable, rows in check_inputs(inputs).groupby("variable"):
            self._series[variable] = (
                rows.astype({"year": int}).set_index("year")["value"].astype(float).sort_index()
            )
            self._meta[variable] = {
                "label": Label(rows["label"].iloc[0]),
                "unit": rows["unit"].iloc[0],
                "borrowed": frozenset(),
            }

    def fork(self, options: dict | None = None) -> "Store":
        """A copy in the same state, to run the remaining steps with other assumptions."""
        other = copy(self)
        for name in ("_series", "_meta", "_results"):
            setattr(other, name, copy(getattr(self, name)))
        other.options = self.options | (options or {})
        return other

    def begin_step(self, *, comparison: bool) -> None:
        self._comparison = comparison
        self._used = set()

    def get(self, variable: str) -> pd.Series:
        """Return a series indexed by year."""
        if variable not in self._series:
            raise KeyError(f"No such series: {variable!r}")
        meta = self._meta[variable]
        if meta["label"] == Label.BENCHMARK and not self._comparison:
            if variable not in self._allowed:
                raise IndependenceError(
                    f"{variable!r} is a benchmark and may only be used for comparison. "
                    "A temporary exception must be declared under [borrowed] in config.toml."
                )
            self._used.add(variable)
        self._used |= meta["borrowed"]
        return self._series[variable].copy()

    def put(self, variable: str, series: pd.Series, unit: str) -> None:
        """Save a calculated series indexed by year."""
        if variable in self._series:
            raise ValueError(f"{variable!r} already exists")
        if series.isna().any() or series.index.has_duplicates:
            raise ValueError(f"{variable!r} has missing values or repeated years")
        self._series[variable] = series.astype(float).sort_index()
        self._meta[variable] = {
            "label": Label.BENCHMARK if self._comparison else Label.RESULT,
            "unit": unit,
            "borrowed": frozenset(self._used),
        }
        self._results.append(variable)

    def results(self) -> pd.DataFrame:
        rows = [
            (
                self.scenario,
                variable,
                int(year),
                value,
                self._meta[variable]["unit"],
                str(self._meta[variable]["label"]),
                ";".join(sorted(self._meta[variable]["borrowed"])),
            )
            for variable in self._results
            for year, value in self._series[variable].items()
        ]
        return pd.DataFrame(rows, columns=RESULT_COLUMNS)
