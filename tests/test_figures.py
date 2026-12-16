import re

import pandas as pd
import pytest

from mellemfristet import figures, layout
from mellemfristet.benchmarks import load_benchmarks, publications
from mellemfristet.config import ROOT


@pytest.mark.parametrize(
    ("value", "text"), [(-0.04, "0,0"), (-0.6, "−0,6"), (1.25, "1,2"), (12.0, "12,0")]
)
def test_danish_numbers(value, text):
    assert figures.number(value) == text


def test_page_is_self_contained():
    listed = [{"id": k} | {a: str(b) for a, b in v.items()} for k, v in publications().items()]
    data = figures.Benchmarks(load_benchmarks(), listed)
    page = layout.Report()
    page.chapter("Test")
    first = page.figure(figures.structural_balance(data), "A", "Pct.")
    second = page.figure(figures.revisions(data), "B", "Pct.", source="[x](https://dst.dk)")
    assert "cdn.plot.ly" not in first.split("<details>")[0][:900]
    assert len(second) < 200_000 < len(first)  # the library is included only once
    assert "Figur 1.1" in first and "Figur 1.2" in second
    assert '<a href="https://dst.dk">x</a>' in second


def test_text_in_exhibits_is_escaped():
    table = pd.DataFrame({"<b>": ["<script>"]}, index=["a & b"])
    shown = layout.table_html(table)
    assert "<script>" not in shown and "<b>" not in shown
    assert "href" not in layout._inline("[x](javascript:alert)")


def test_ministries_are_named_in_full():
    """Readers should never have to guess which ministry is meant."""
    files = [ROOT / "report" / "index.qmd", *(ROOT / "src" / "mellemfristet").glob("*.py")]
    for path in files:
        assert not re.search(r"\bministeriets?\b", path.read_text(encoding="utf-8"), re.I), path
