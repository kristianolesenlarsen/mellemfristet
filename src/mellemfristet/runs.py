"""Store each run so that it can be traced and reproduced."""

import hashlib
import json
import platform
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import pandas as pd

from mellemfristet import benchmarks, manual, policy, statbank
from mellemfristet.backtest import cached_back_test
from mellemfristet.checks import run_checks
from mellemfristet.config import ROOT, Config, load_config
from mellemfristet.manual import MANUAL_DIR
from mellemfristet.pipeline import STEPS, run_steps


def _git(*args: str) -> str | None:
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_inputs() -> pd.DataFrame:
    """Collect all inputs from stored copies. Task 5 adds more sources."""
    tables = [statbank.load_inputs(statbank.load_specs()), manual.load_inputs()]
    if benchmarks.available():  # only needed for comparisons and the report
        tables.append(benchmarks.load_benchmarks())
    return pd.concat(tables, ignore_index=True)


def create_run(runs_dir: Path = ROOT / "runs") -> Path:
    """Run the projection and save inputs, results, settings and a manifest."""
    config: Config = load_config()
    inputs = load_inputs()
    checks = run_checks(inputs)
    results = run_steps(inputs, config)
    back_test = cached_back_test(inputs)

    now = datetime.now().astimezone()
    run_dir = runs_dir / now.strftime("%Y-%m-%d_%H%M%S")
    run_dir.mkdir(parents=True)
    inputs.to_csv(run_dir / "inputs.csv", index=False, lineterminator="\n")
    results.to_csv(run_dir / "results.csv", index=False, lineterminator="\n")
    back_test.to_csv(run_dir / "back_test.csv", index=False, lineterminator="\n")
    assumed = (ROOT / "config.toml", MANUAL_DIR / policy.MEASURES, MANUAL_DIR / policy.PLAN)
    for path in assumed:  # what a person can change, kept with the results
        shutil.copy(path, run_dir / path.name)

    status = _git("status", "--porcelain")
    manifest = {
        "run_at": now.isoformat(timespec="seconds"),
        "status": "draft",  # becomes "approved" only by a human decision (task 19)
        "git_commit": _git("rev-parse", "--verify", "HEAD"),
        "uncommitted_changes": None if status is None else bool(status),
        "python": platform.python_version(),
        "horizon": config.horizon,
        "headline_scenario": config.headline_scenario,
        "scenarios": config.scenarios,
        "borrowed": config.borrowed,
        "steps": [
            {"name": s.name, "title": s.title, "task": s.task, "done": s.run is not None}
            for s in STEPS
        ],
        "sources": [
            {k: meta[k] for k in ("table", "title", "updated", "source", "licence", "sha256")}
            for meta in (statbank.latest(spec.key) for spec in statbank.load_specs())
        ],
        "publications": [
            {"id": name} | {k: str(m[k]) for k in ("institution", "title", "published", "url")}
            for name, m in benchmarks.publications().items()
        ],
        "checks": checks.to_dict("records"),
        "sha256": {
            name: _sha256(run_dir / name)
            for name in (
                *("inputs.csv", "results.csv", "back_test.csv"),
                *(path.name for path in assumed),
            )
        },
    }
    (run_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return run_dir
