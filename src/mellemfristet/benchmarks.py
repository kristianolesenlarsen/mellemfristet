"""Others' projections: the Ministry of Finance, DØRS and Nationalbanken.

Nothing here goes online. The ministry's data sheets are imported from a file that a
person has downloaded, and tables that only exist in PDF are typed in by hand. Every
publication is checked for internal consistency when it is loaded.
"""

import re
import tomllib
from pathlib import Path

import pandas as pd

from mellemfristet.config import ROOT
from mellemfristet.store import INPUT_COLUMNS, Label

BENCHMARK_DIR = ROOT / "data" / "benchmarks"
FIRST_YEAR, LAST_YEAR = 2000, 2035
ITEMS = ("corporate", "registration", "share", "pal", "north_sea", "interest", "special")
# The same figure in a transcribed table and in the ministry's data sheet
SAME = {
    "step.actual": "balance.actual",
    "step.structural": "balance.structural",
    "level.output_gap": "gap.output",
    "level.employment_gap": "gap.employment",
    "level.pal.actual": "revenue.pal",
    "level.registration.actual": "revenue.registration",
}


class BenchmarkError(Exception):
    """A benchmark file is incomplete or does not add up."""


def _toml(name: str, folder: Path) -> dict:
    return tomllib.loads((folder / name).read_text(encoding="utf-8"))


def publications(folder: Path = BENCHMARK_DIR) -> dict[str, dict]:
    """All publications, oldest first."""
    raw = _toml("publications.toml", folder)
    return dict(sorted(raw.items(), key=lambda item: item[1]["published"]))


def _label(cell) -> str:
    """Row label without footnote numbers: 'Obligationsrenten 3)' -> 'Obligationsrenten'."""
    return re.sub(r"\s*\d+\)$", "", str(cell).strip()) if cell is not None else ""


def read_fm_sheet(path: Path, series: dict[str, list[str]]) -> pd.DataFrame:
    """Read the selected series from one of the ministry's data sheets."""
    import openpyxl

    book = openpyxl.load_workbook(path, data_only=True, read_only=True)
    rows = list(book.worksheets[0].iter_rows(max_row=200, max_col=60, values_only=True))
    book.close()
    header = next((i for i, row in enumerate(rows) if "2000" in map(str, row)), None)
    if header is None:
        raise BenchmarkError(f"{path.name}: no row with years")
    columns = {
        int(cell): i
        for i, cell in enumerate(rows[header])
        if re.fullmatch(r"\d{4}", str(cell)) and FIRST_YEAR <= int(cell) <= LAST_YEAR
    }
    found: dict[tuple[str, str], list[list]] = {}
    section = ""
    for row in rows[header + 1 :]:
        label = _label(row[0])
        values = [row[i] for i in columns.values()]
        if label and all(v is None for v in values):
            section = label
        elif label:
            # Some series are shown twice with identical figures. Rows that differ are
            # both kept, so that asking for them below is reported as ambiguous.
            versions = found.setdefault((section, label), [])
            if values not in versions:
                versions.append(values)
    records = []
    for name, (wanted_section, *labels) in series.items():
        match = [row for x in labels for row in found.get((wanted_section, x), [])]
        if len(match) != 1:
            raise BenchmarkError(f"{path.name}: {len(match)} rows match {name}")
        for year, value in zip(columns, match[0], strict=True):
            if isinstance(value, bool) or not isinstance(value, int | float):
                raise BenchmarkError(f"{path.name}: {name} {year} is not a number: {value!r}")
            records.append((name, year, round(float(value), 4)))
    return pd.DataFrame(records, columns=["variable", "year", "value"])


def import_fm(publication: str, path: Path, folder: Path = BENCHMARK_DIR) -> Path:
    """Import a downloaded data sheet. The publication must be listed first."""
    if publication not in publications(folder):
        raise BenchmarkError(f"Add {publication!r} to publications.toml first")
    frame = read_fm_sheet(path, _toml("variables.toml", folder)["series"])
    target = folder / "imported" / f"{publication}.csv"
    target.parent.mkdir(exist_ok=True)
    frame.to_csv(target, index=False, lineterminator="\n")
    return target


def check(publication: str, frame: pd.DataFrame) -> None:
    """Catch typing errors. Tolerances allow for figures published with one decimal."""
    wide = frame.pivot(index="year", columns="variable", values="value")

    def compare(what: str, left: pd.Series, right: pd.Series, tolerance: float) -> None:
        gap = (left - right).abs().dropna()
        if gap.empty:
            raise BenchmarkError(f"{publication}: nothing to compare for {what}")
        if gap.max() > tolerance + 1e-9:
            raise BenchmarkError(
                f"{publication}: {what} is off by {gap.max():.2f} in {gap.idxmax()}"
            )

    if "step.structural" in wide:
        corrections = [f"step.{item}" for item in ("cyclical", *ITEMS, "other")]
        total = wide["step.actual"] - wide[corrections].sum(axis=1, skipna=False)
        compare("actual - corrections = structural", total, wide["step.structural"], 0.25)
    for item in ITEMS:
        if f"level.{item}.structural" in wide:
            gap = wide[f"level.{item}.actual"] - wide[f"level.{item}.structural"]
            compare(f"levels for {item}", gap, wide[f"step.{item}"], 0.15)
    if "budget_factor" in wide:
        weighted = 0.6 * wide["level.employment_gap"] + 0.4 * wide["level.output_gap"]
        compare("weighted gap", weighted, wide["level.weighted_gap"], 0.1)
        cyclical = wide["budget_factor"] * wide["level.weighted_gap"]
        # Rounding explains 0.09. The rest is the conversion to structural GDP, which is
        # left out here; structural.py has the full calculation.
        compare("cyclical correction", cyclical, wide["step.cyclical"], 0.13)
    for left, right in SAME.items():
        if left in wide and right in wide:
            compare(f"{left} = {right}", wide[left], wide[right], 0.051)
    if {"balance.primary", "net_interest"} <= set(wide):
        total = wide["balance.primary"] + wide["net_interest"]
        compare("primary balance + interest", total, wide["balance.actual"], 0.15)


def available(folder: Path = BENCHMARK_DIR) -> bool:
    """Whether any figures are stored. They are kept out of the public repository."""
    return any(folder.glob("imported/*.csv")) or any(folder.glob("transcribed/*.csv"))


def load_benchmarks(folder: Path = BENCHMARK_DIR) -> pd.DataFrame:
    """All publications in the common input format, named <publication>.<variable>."""
    units = _toml("variables.toml", folder)["units"]
    if not available(folder):
        raise BenchmarkError(
            "Others' projections are not part of the public repository. "
            "docs/usage.md explains how to add them."
        )
    tables = []
    for name, meta in publications(folder).items():
        parts = []
        imported = folder / "imported" / f"{name}.csv"
        transcribed = folder / "transcribed" / f"{name}.csv"
        if imported.exists():
            parts.append(pd.read_csv(imported))
        if transcribed.exists():
            wide = pd.read_csv(transcribed)
            parts.append(wide.melt("variable", var_name="year").astype({"year": int}).dropna())
        if not parts:
            raise BenchmarkError(f"{name}: no figures stored")
        frame = pd.concat(parts, ignore_index=True)
        check(name, frame)
        frame["unit"] = frame["variable"].str.split(".").str[0].map(units)
        frame["variable"] = name + "." + frame["variable"]
        frame["label"] = str(Label.BENCHMARK)
        frame["source"] = f"{meta['title']} ({meta['published']}), {meta['url']}"
        tables.append(frame)
    return pd.concat(tables, ignore_index=True)[INPUT_COLUMNS]
