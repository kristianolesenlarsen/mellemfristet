"""The sequence of calculations, and running them."""

from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd

from mellemfristet.config import Config
from mellemfristet.gaps import potential
from mellemfristet.historical import historical_balance
from mellemfristet.labour_force import labour_force
from mellemfristet.macro import consensus, macro
from mellemfristet.special_items import special_items
from mellemfristet.store import Store
from mellemfristet.structural import check_against_fm


@dataclass(frozen=True)
class Step:
    """One calculation. `run` is None until the task in PROJECT.md is done."""

    name: str
    title: str  # Danish, shown in the report
    task: int
    run: Callable[[Store, Config], None] | None = None
    comparison: bool = False  # comparison steps may read benchmarks


def history(store: Store, config: Config) -> None:
    """Actual balance in pct. of GDP, calculated from the public accounts."""
    balance = store.get("off3.2.19") / 1000  # DKK million to billion
    gdp = store.get("nan1.B1GQK.V_M")
    store.put("history.balance", (balance / gdp * 100).dropna(), "Pct. af BNP")


STEPS = [
    Step("history", "Historisk faktisk saldo", 3, history),
    Step("potential", "Produktionspotentiale og konjunkturgab", 7, potential),
    Step("labour_force", "Befolkning og arbejdsstyrke", 10, labour_force),
    Step("special_items", "Strukturelle niveauer for særlige poster", 8, special_items),
    Step("historical", "Historisk strukturel saldo", 9, historical_balance),
    Step("macro", "Makroøkonomisk forløb", 11, macro),
    Step("revenue", "Offentlige indtægter", 12),
    Step("expenditure", "Offentlige udgifter", 13),
    Step("balance", "Renter, gæld og faktisk saldo", 14),
    Step("structural", "Fremskrevet strukturel saldo og råderum", 15),
    Step("calculator", "Kontrol af beregningen på FM's tal", 6, check_against_fm, comparison=True),
    Step("consensus", "Følsomhed: andres skøn på kort sigt", 11, consensus, comparison=True),
    Step("comparison", "Sammenligning med andre fremskrivninger", 15, comparison=True),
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
