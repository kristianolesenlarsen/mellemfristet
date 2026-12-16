import pandas as pd
import pytest

from mellemfristet.config import Config
from mellemfristet.pipeline import Step, run_steps
from mellemfristet.store import INPUT_COLUMNS, IndependenceError, check_inputs


def make_inputs():
    return pd.DataFrame(
        [
            ("gdp", 2025, 100.0, "bn", "data", "test"),
            ("gdp", 2026, 102.0, "bn", "data", "test"),
            ("fm.gap", 2025, 1.1, "pct", "benchmark", "test"),
        ],
        columns=INPUT_COLUMNS,
    )


def make_config(**borrowed):
    return Config(2035, "planned", {"planned": "Planlagt politik"}, borrowed)


def copy_step(source, target, comparison=False):
    return Step(
        target, "", 0, lambda s, c: s.put(target, s.get(source), "pct"), comparison=comparison
    )


def test_projection_can_use_data():
    results = run_steps(make_inputs(), make_config(), [copy_step("gdp", "out")])
    assert results["value"].tolist() == [100.0, 102.0]
    assert set(results["label"]) == {"result"}


def test_projection_cannot_read_benchmark():
    with pytest.raises(IndependenceError):
        run_steps(make_inputs(), make_config(), [copy_step("fm.gap", "out")])


def test_benchmark_cannot_slip_in_through_comparison_step():
    steps = [copy_step("fm.gap", "difference", comparison=True), copy_step("difference", "out")]
    with pytest.raises(IndependenceError):
        run_steps(make_inputs(), make_config(), steps)


def test_declared_exception_is_traced_through_later_steps():
    config = make_config(**{"fm.gap": "test"})
    steps = [copy_step("fm.gap", "a"), copy_step("a", "b"), copy_step("gdp", "clean")]
    results = run_steps(make_inputs(), config, steps).set_index("variable")["borrowed"]
    assert results["a"] == "fm.gap"
    assert results["b"] == "fm.gap"
    assert set(results["clean"]) == {""}


@pytest.mark.parametrize(
    ("column", "value"),
    [("label", "guess"), ("label", "result"), ("source", " "), ("value", None), ("year", 2026)],
)
def test_bad_inputs_are_rejected(column, value):
    inputs = make_inputs()
    inputs.loc[0, column] = value
    with pytest.raises(ValueError):
        check_inputs(inputs)


def test_borrowed_input_needs_a_reason():
    with pytest.raises(ValueError):
        make_config(**{"fm.gap": " "})
