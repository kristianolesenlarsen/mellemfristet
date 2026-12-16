import pytest

from mellemfristet import figures
from mellemfristet.benchmarks import load_benchmarks, publications


@pytest.mark.parametrize(
    ("value", "text"), [(-0.04, "0,0"), (-0.6, "−0,6"), (1.25, "1,2"), (12.0, "12,0")]
)
def test_danish_numbers(value, text):
    assert figures.number(value) == text


def test_page_is_self_contained():
    listed = [{"id": k} | {a: str(b) for a, b in v.items()} for k, v in publications().items()]
    data = figures.Benchmarks(load_benchmarks(), listed)
    page = figures.Page()
    first = page.show(*figures.structural_balance(data), "a")
    second = page.show(*figures.revisions(data), "b")
    assert "cdn.plot.ly" not in first.split("<details>")[0][:500]
    assert len(second) < 200_000 < len(first)  # the library is included only once
