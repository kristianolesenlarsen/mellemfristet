"""Build the report for a stored run with Quarto."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

from mellemfristet.config import ROOT


def build_report(run_dir: Path) -> Path:
    quarto = shutil.which("quarto")
    if quarto is None:
        raise RuntimeError("Quarto was not found. Install it from https://quarto.org")
    output = run_dir.resolve() / "report"
    env = os.environ | {
        "MELLEMFRISTET_RUN": str(run_dir.resolve()),
        "QUARTO_PYTHON": sys.executable,
    }
    subprocess.run(
        [
            quarto,
            "render",
            str(ROOT / "report"),
            "--output-dir",
            str(output),
            "--no-execute-daemon",
        ],
        env=env,
        check=True,
    )
    page = output / "index.html"
    if not page.exists():
        raise RuntimeError(f"Quarto finished without creating {page}")
    return page
