import pytest

from mellemfristet.report import publish


def test_newest_finished_report_is_published(tmp_path):
    with pytest.raises(RuntimeError, match="no report"):
        publish(tmp_path, tmp_path / "index.html")
    for name in ("2026-01-01_120000", "2026-02-01_120000"):
        (tmp_path / name / "report").mkdir(parents=True)
        (tmp_path / name / "report" / "index.html").write_text(name)
    (tmp_path / "2026-03-01_120000").mkdir()  # a run without a report
    publish(tmp_path, tmp_path / "index.html")
    assert (tmp_path / "index.html").read_text() == "2026-02-01_120000"
