import json

from mellemfristet.runs import create_run


def test_run_is_saved_as_draft(tmp_path):
    run_dir = create_run(tmp_path)
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "draft"
    assert manifest["borrowed"] == {}
    assert (run_dir / "results.csv").read_text().startswith("scenario,variable,year")
