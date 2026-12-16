import numpy as np
import pandas as pd
import pytest
from scipy.optimize import linprog

from mellemfristet.benchmarks import BENCHMARK_DIR, ITEMS, load_benchmarks
from mellemfristet.config import load_config
from mellemfristet.pipeline import Step, run_steps
from mellemfristet.structural import check_against_fm, comparable_publications, structural_balance

YEARS = pd.Index([2026, 2027])


def series(*values):
    return pd.Series(values, index=YEARS, dtype=float)


def example(**changes):
    inputs = {
        "actual": series(1.0, 0.0),
        "items": pd.DataFrame({"pal": series(2.0, 1.0), "interest": series(0.5, 0.5)}),
        "structural_items": pd.DataFrame({"pal": series(1.0, 1.0), "interest": series(0.5, 0.5)}),
        "output_gap": series(2.0, 0.0),
        "employment_gap": series(1.0, 0.0),
        "budget_factor": series(0.7, 0.7),
        "other": series(0.1, 0.0),
    }
    return structural_balance(**(inputs | changes))


def test_calculation_by_hand():
    steps = example()
    # gap 0.6 * 1 + 0.4 * 2 = 1.4; ordinary items 1 - 2.5 = -1.5, converted by 2 pct.
    assert steps.loc[2026, "weighted_gap"] == pytest.approx(1.4)
    assert steps.loc[2026, "step.cyclical"] == pytest.approx(0.7 * 1.4 + 1.5 * 0.02)
    assert steps.loc[2026, "step.pal"] == pytest.approx(1.0)
    assert steps.loc[2026, "step.structural"] == pytest.approx(1 - 1.01 - 1 - 0.1)


def test_no_corrections_leaves_the_balance_unchanged():
    assert example().loc[2027, "step.structural"] == 0


@pytest.mark.parametrize(
    "changes",
    [
        {"other": pd.Series([0.0], index=[2026])},
        {"output_gap": series(1.0, float("nan"))},
        {"structural_items": pd.DataFrame({"pal": series(1.0, 1.0)})},
    ],
)
def test_incomplete_input_is_rejected(changes):
    with pytest.raises(ValueError):
        example(**changes)


@pytest.fixture(scope="module")
def comparison():
    """Our calculation on FM's figures, minus what FM published."""
    inputs = load_benchmarks()
    step = Step("check", "", 6, check_against_fm, comparison=True)
    results = run_steps(inputs, load_config(), [step])
    results = results[results["scenario"] == "planned"]
    assert set(results["label"]) == {"benchmark"}
    ours = results.set_index(["variable", "year"])["value"]
    theirs = inputs.set_index(["variable", "year"])["value"]
    ours.index = ours.index.map(lambda key: (key[0].removeprefix("check."), key[1]))
    return (ours - theirs.reindex(ours.index)).unstack(0)


def test_every_table_with_the_current_method_is_tested(comparison):
    assert comparable_publications()[:4] == ["fm-2025-05", "fm-2025-08", "fm-2026-08", "fm-2026-10"]
    assert comparison.filter(like="step.structural").count().sum() >= 21


def test_cyclical_correction_is_reproduced(comparison):
    errors = comparison.filter(like="step.cyclical").stack()
    assert errors.abs().max() < 0.08
    assert abs(errors.mean()) < 0.02


def test_structural_balance_is_reproduced_within_rounding(comparison):
    """Each published figure is rounded, which gives an error with a known spread.

    A figure with one decimal has a rounding error with standard deviation 0.1 / sqrt(12).
    The published balance, the actual balance, two levels per item and other corrections
    enter with weight one, and the two gaps with about 0.7 * 0.6 and 0.7 * 0.4.
    """
    weights = 3 + 2 * len(ITEMS) + (0.7 * 0.6) ** 2 + (0.7 * 0.4) ** 2
    expected = 0.1 / 12**0.5 * weights**0.5
    errors = comparison.filter(like="step.structural").stack()
    assert (errors**2).mean() ** 0.5 < 1.25 * expected
    assert abs(errors.mean()) < 2 * expected / len(errors) ** 0.5
    assert errors.abs().max() < 3 * expected


def smallest_rounding(row):
    """How far unrounded figures must lie from the published ones to match every line.

    0.05 or less means that FM's table agrees with our calculation exactly, apart from
    rounding. Unknowns: balance, actual and structural levels, employment gap, other
    corrections and the distance itself. The output gap and budget factor are searched.
    """
    count = len(ITEMS)
    unknown = np.eye(2 * count + 4)
    balance, gap, other, distance = unknown[0], unknown[-3], unknown[-2], unknown[-1]
    actual, structural = unknown[1 : count + 1], unknown[count + 1 : 2 * count + 1]
    best = np.inf
    for factor in row["budget_factor"] + np.linspace(-0.005, 0.005, 5):
        for output_gap in row["level.output_gap"] + np.linspace(-0.05, 0.05, 11):
            cyclical = factor * 0.6 * gap - output_gap / 100 * (balance - actual.sum(axis=0))
            constant = factor * 0.4 * output_gap
            total = balance - cyclical - (actual - structural).sum(axis=0) - other
            lines = [
                (balance, 0, "step.actual"),
                (gap, 0, "level.employment_gap"),
                (0.6 * gap, 0.4 * output_gap, "level.weighted_gap"),
                (cyclical, constant, "step.cyclical"),
                (other, 0, "step.other"),
                (total, -constant, "step.structural"),
            ]
            for i, item in enumerate(ITEMS):
                lines += [
                    (actual[i], 0, f"level.{item}.actual"),
                    (structural[i], 0, f"level.{item}.structural"),
                    (actual[i] - structural[i], 0, f"step.{item}"),
                ]
            limits, bounds = [], []
            for coefficients, fixed, name in lines:
                limits += [coefficients - distance, -coefficients - distance]
                bounds += [row[name] - fixed, fixed - row[name]]
            solution = linprog(distance, np.array(limits), bounds, bounds=(None, None))
            assert solution.success
            best = min(best, solution.fun)
    return best


@pytest.mark.parametrize("name", comparable_publications())
def test_every_published_line_agrees_apart_from_rounding(name):
    table = pd.read_csv(BENCHMARK_DIR / "transcribed" / f"{name}.csv", index_col="variable").T
    table = table.dropna(subset="step.structural")  # some figures cover more years
    for year, row in table.iterrows():
        assert smallest_rounding(row) <= 0.05 + 1e-6, year
