"""Command line: `uv run mellemfristet run`."""

import argparse
from collections.abc import Sequence

from mellemfristet.pipeline import STEPS
from mellemfristet.report import build_report
from mellemfristet.runs import create_run


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="mellemfristet", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="run the projection and build the report")
    run.add_argument("--no-report", action="store_true", help="skip the report")
    args = parser.parse_args(argv)

    run_dir = create_run()
    done = sum(step.run is not None for step in STEPS)
    print(f"Run saved in {run_dir} ({done} of {len(STEPS)} steps implemented)")
    if not args.no_report:
        print(f"Report (draft): {build_report(run_dir)}")
