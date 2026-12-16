"""The sequence of calculations, and running them."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

import pandas as pd

from mellemfristet.balance import balance
from mellemfristet.config import Config
from mellemfristet.defence import defence
from mellemfristet.expenditure import expenditure
from mellemfristet.gaps import potential
from mellemfristet.historical import historical_balance
from mellemfristet.labour_force import labour_force
from mellemfristet.macro import consensus, macro
from mellemfristet.outlook import consumption, fiscal_space, projected_structural
from mellemfristet.revenue import revenue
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
    surplus = store.get("off3.2.19") / 1000  # DKK million to billion
    gdp = store.get("nan1.B1GQK.V_M")
    store.put("history.balance", (surplus / gdp * 100).dropna(), "Pct. af BNP")


STEPS = [
    Step("history", "Historisk faktisk saldo", 3, history),
    Step("potential", "Produktionspotentiale og konjunkturgab", 7, potential),
    Step("labour_force", "Befolkning og arbejdsstyrke", 10, labour_force),
    Step("special_items", "Strukturelle niveauer for særlige poster", 8, special_items),
    Step("historical", "Historisk strukturel saldo", 9, historical_balance),
    Step("macro", "Makroøkonomisk forløb", 11, macro),
    Step("expenditure", "Offentlige udgifter", 13, expenditure),
    Step("defence", "Forsvarsudgifter", 13, defence),
    Step("revenue", "Offentlige indtægter", 12, revenue),  # after benefits, which are taxed
    Step("consumption", "Offentligt forbrug i hvert scenarie", 15, consumption),
    Step("balance", "Renter, gæld og faktisk saldo", 14, balance),
    Step("structural", "Fremskrevet strukturel saldo", 15, projected_structural),
    Step("calculator", "Kontrol af beregningen på FM's tal", 6, check_against_fm, comparison=True),
    Step("consensus", "Følsomhed: andres skøn på kort sigt", 11, consensus, comparison=True),
]


FIRST_VARIED = "macro"  # the steps from here on can be run again with other assumptions
VARIED = ("macro", "expenditure", "defence", "revenue", "consumption")


def rerun(before: Store, config: Config, options: dict) -> Store:
    """The steps that decide fiscal space, with changed assumptions (outlook.py)."""
    store = before.fork(options)
    for step in STEPS:
        if step.name in VARIED:
            store.begin_step(comparison=False)
            step.run(store, config)
    return store


def run_steps(inputs: pd.DataFrame, config: Config, steps: list[Step] | None = None):
    """Run all finished steps in every scenario and return the results table."""
    full = steps is None
    steps = STEPS if full else steps
    if full and not inputs["label"].eq("benchmark").any():
        steps = [step for step in steps if not step.comparison]  # nothing to compare with
    tables = []
    for scenario in config.scenarios:
        store = Store(inputs, scenario, config.borrowed)
        for step in steps:
            if step.name == FIRST_VARIED:
                before = store.fork()
            if step.run is not None:
                store.begin_step(comparison=step.comparison)
                step.run(store, config)
        if full and scenario == "target":
            store.begin_step(comparison=False)
            fiscal_space(store, config, partial(rerun, before, config))
        tables.append(store.results())
    return pd.concat(tables, ignore_index=True)
