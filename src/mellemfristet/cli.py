"""Command line: `uv run mellemfristet fetch` and `uv run mellemfristet run`."""

import argparse
import sys
from collections.abc import Sequence

from mellemfristet import statbank
from mellemfristet.pipeline import STEPS
from mellemfristet.report import build_report
from mellemfristet.runs import create_run


def fetch_all() -> None:
    """Update stored copies. One failing table does not stop the others."""
    client = statbank.Client()
    tables = client.tables()
    failed = 0
    for spec in statbank.load_specs():
        try:
            path, is_new = statbank.fetch(spec, client, tables)
            print(f"{'new      ' if is_new else 'unchanged'} {path.stem}")
        except (statbank.StatbankError, ValueError, KeyError) as error:
            failed += 1
            print(f"FAILED    {spec.key}: {error}", file=sys.stderr)
    if failed:
        sys.exit(f"{failed} table(s) failed. The previous copies are kept.")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="mellemfristet", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch", help="download updated tables from Statistics Denmark")
    run = commands.add_parser("run", help="run the projection and build the report")
    run.add_argument("--no-report", action="store_true", help="skip the report")
    args = parser.parse_args(argv)

    if args.command == "fetch":
        fetch_all()
        return

    run_dir = create_run()
    done = sum(step.run is not None for step in STEPS)
    print(f"Run saved in {run_dir} ({done} of {len(STEPS)} steps implemented)")
    if not args.no_report:
        print(f"Report (draft): {build_report(run_dir)}")
