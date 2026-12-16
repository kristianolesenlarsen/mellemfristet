import openpyxl
import pandas as pd
import pytest

from mellemfristet.benchmarks import BenchmarkError, check, load_benchmarks, read_fm_sheet


@pytest.fixture(scope="module")
def figures():
    frame = load_benchmarks()
    return frame.set_index(["variable", "year"])["value"]


@pytest.mark.parametrize(
    ("variable", "expected"),
    [  # the table in PROJECT.md, section 2
        ("fm-2026-10.balance.actual", [2.9, 1.2, -0.1, 0.0, -0.4]),
        ("dors-2026-10.balance.actual", [2.9, 1.3, 0.1, 0.3, -0.3]),
        ("fm-2026-10.balance.structural", [1.3, -0.7, -0.9, -0.5, -0.6]),
        ("dors-2026-10.balance.structural", [1.8, -0.9, -1.0, -0.2, 0.0]),
    ],
)
def test_project_table_is_reproduced(figures, variable, expected):
    actual = [round(figures[variable, year], 1) for year in (2025, 2026, 2027, 2030, 2035)]
    assert actual == expected


def test_everything_is_labelled_benchmark():
    frame = load_benchmarks()
    assert set(frame["label"]) == {"benchmark"}
    assert frame["unit"].notna().all()


@pytest.mark.parametrize(
    ("row", "message"),
    [("step.pal", "structural"), ("level.pal.actual", "levels for pal")],
)
def test_typing_error_is_caught(row, message):
    frame = load_benchmarks()
    frame = frame[frame["variable"].str.startswith("fm-2026-10.")].copy()
    frame["variable"] = frame["variable"].str.removeprefix("fm-2026-10.")
    check("ok", frame)
    frame.loc[(frame["variable"] == row) & (frame["year"] == 2026), "value"] += 1
    with pytest.raises(BenchmarkError, match=message):
        check("bad", frame)


def make_sheet(tmp_path, rows):
    book = openpyxl.Workbook()
    for row in [["Titel"], [None, 1999, 2000, 2001], ["Pct."], *rows]:
        book.active.append(row)
    book.save(tmp_path / "sheet.xlsx")
    return tmp_path / "sheet.xlsx"


def test_sheet_ignores_footnote_numbers_and_early_years(tmp_path):
    path = make_sheet(tmp_path, [["Renten 3)", 9, 1, 2]])
    frame = read_fm_sheet(path, {"rate": ["Pct.", "Renten"]})
    pd.testing.assert_series_equal(frame["value"], pd.Series([1.0, 2.0], name="value"))


@pytest.mark.parametrize(
    "rows",
    [[["Andet", 1, 1, 1]], [["Renten", 1, 1, 1], ["Renten", 1, 2, 2]], [["Renten", 1, "x", 2]]],
)
def test_missing_ambiguous_or_invalid_rows_are_rejected(tmp_path, rows):
    with pytest.raises(BenchmarkError):
        read_fm_sheet(make_sheet(tmp_path, rows), {"rate": ["Pct.", "Renten"]})
