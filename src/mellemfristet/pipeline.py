"""The sequence of calculations, and running them."""

from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd

from mellemfristet.config import Config
from mellemfristet.store import Store


@dataclass(frozen=True)
class Step:
    """One calculation. `run` is None until the task in PROJECT.md is done."""

    name: str
    title: str  # Danish, shown in the report
    task: int
    run: Callable[[Store, Config], None] | None = None
    comparison: bool = False  # comparison steps may read benchmarks


STEPS = [
    Step("population", "Befolkning og arbejdsstyrke", 10),
    Step("potential", "Produktionspotentiale og konjunkturgab", 7),
    Step("macro", "Makroøkonomisk forløb", 11),
    Step("revenue", "Offentlige indtægter", 12),
    Step("expenditure", "Offentlige udgifter", 13),
    Step("balance", "Renter, gæld og faktisk saldo", 14),
    Step("special_items", "Strukturelle niveauer for særlige poster", 8),
    Step("structural", "Strukturel saldo og råderum", 15),
    Step("comparison", "Sammenligning med andre fremskrivninger", 4, comparison=True),
]


def run_steps(inputs: pd.DataFrame, config: Config, steps: list[Step] | None = None):
    """Run all finished steps in every scenario and return the results table."""
    steps = STEPS if steps is None else steps
    tables = []
    for scenario in config.scenarios:
        store = Store(inputs, scenario, config.borrowed)
        for step in steps:
            if step.run is not None:
                store.begin_step(comparison=step.comparison)
                step.run(store, config)
        tables.append(store.results())
    return pd.concat(tables, ignore_index=True)
