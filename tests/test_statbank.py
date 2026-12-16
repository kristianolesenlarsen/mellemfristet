import copy
import json

import pytest

from mellemfristet import statbank
from mellemfristet.checks import Check, DataCheckError, run_checks
from mellemfristet.statbank import StatbankError, TableSpec, build_query, fetch, parse_data

INFO = {
    "id": "T1",
    "text": "Test",
    "unit": "Mio. kr.",
    "updated": "2026-06-03T08:00:00",
    "suppressedDataValue": "0",
    "variables": [
        {"id": "UI", "text": "", "values": [{"id": "1", "text": "a"}, {"id": "2", "text": "b"}]},
        {"id": "SEKTOR", "text": "", "values": [{"id": "S", "text": ""}, {"id": "K", "text": ""}]},
        {
            "id": "Tid",
            "text": "",
            "values": [{"id": "2024", "text": ""}, {"id": "2025", "text": ""}],
        },
    ],
}
SPEC = TableSpec("t1", table="T1", select={"SEKTOR": ["S"]}, inputs=True)
GOOD = "\ufeffUI;SEKTOR;TID;INDHOLD\n2;S;2025;-3,5\n1;S;2025;7\n1;S;2024;..\n".encode()


class FakeClient:
    def __init__(self, content=GOOD, info=INFO):
        self.content, self.table_info, self.downloads = content, info, 0

    def info(self, table):
        return self.table_info

    def data(self, query):
        self.downloads += 1
        return self.content


def test_table_is_stored_sorted_and_read_back(tmp_path):
    _, is_new = fetch(SPEC, FakeClient(), [], tmp_path)
    assert is_new
    # 1/2024 is marked missing, 2/2024 is omitted and therefore zero
    assert statbank.load_table("t1", tmp_path)["value"].dropna().tolist() == [7.0, 0.0, -3.5]
    inputs = statbank.load_inputs([SPEC], tmp_path)
    assert inputs["variable"].tolist() == ["t1.1", "t1.2", "t1.2"]
    assert set(inputs["label"]) == {"data"}


def test_unchanged_table_is_not_downloaded_again(tmp_path):
    client = FakeClient()
    fetch(SPEC, client, [], tmp_path)
    _, is_new = fetch(SPEC, client, [], tmp_path)
    assert not is_new
    assert client.downloads == 1


def test_updated_table_keeps_the_old_copy(tmp_path):
    fetch(SPEC, FakeClient(), [], tmp_path)
    newer = copy.deepcopy(INFO) | {"updated": "2027-06-03T08:00:00"}
    fetch(SPEC, FakeClient(info=newer), [], tmp_path)
    assert len(list((tmp_path / "t1").glob("*.csv"))) == 2
    assert statbank.latest("t1", tmp_path)["updated"].startswith("2027")


def test_edited_copy_is_rejected(tmp_path):
    path, _ = fetch(SPEC, FakeClient(), [], tmp_path)
    data = path.with_suffix(".csv")
    data.write_text(data.read_text().replace("7", "8"))
    with pytest.raises(StatbankError, match="changed since"):
        statbank.load_table("t1", tmp_path)


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"<html>Error</html>",
        b"\xff\xfe\x00",
        b"UI;SEKTOR;TID;INDHOLD\n",
        b"UI;SEKTOR;TID;INDHOLD\n9;S;2025;1\n",
        b"UI;SEKTOR;TID;INDHOLD\n1;K;2025;1\n",
        b"UI;SEKTOR;TID;INDHOLD\n1;S;2025;=1+1\n",
        b"UI;SEKTOR;TID;INDHOLD\n1;S;2025;1\n1;S;2025;1\n",
    ],
)
def test_unexpected_content_is_not_stored(content, tmp_path):
    with pytest.raises(StatbankError):
        fetch(SPEC, FakeClient(content), [], tmp_path)
    assert not list(tmp_path.rglob("*.*"))


def test_discontinued_code_is_reported():
    with pytest.raises(StatbankError, match="no longer exists"):
        build_query("T1", TableSpec("t1", table="T1", select={"UI": ["3"]}), INFO)


def test_too_large_request_is_refused(monkeypatch):
    monkeypatch.setattr(statbank, "MAX_CELLS", 15)
    with pytest.raises(StatbankError, match="cells requested"):
        build_query("T1", SPEC, INFO)


def test_newest_yearly_table_is_chosen():
    spec = TableSpec("frdk1", pattern=r"FRDK1\d\d")
    tables = [{"id": x} for x in ("FRDK127", "FRDK126", "FRDK326")]
    assert statbank.resolve_table(spec, tables) == "FRDK127"


def test_redirects_are_refused():
    with pytest.raises(StatbankError, match="redirect"):
        statbank._NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.com")


def test_parse_accepts_missing_marker():
    assert parse_data(GOOD, SPEC, INFO)[1] == ["1", "S", "2024", ".."]


def test_check_fails_when_accounts_do_not_add_up(tmp_path):
    fetch(SPEC, FakeClient(), [], tmp_path)
    inputs = statbank.load_inputs([SPEC], tmp_path)
    run_checks(inputs, [Check("ok", 2025, "t1.1", ("t1.2",), tolerance=10.5)])
    with pytest.raises(DataCheckError, match="off by 10.50 in 2025"):
        run_checks(inputs, [Check("bad", 2025, "t1.1", ("t1.2",), tolerance=10)])
    with pytest.raises(DataCheckError, match="missing"):
        run_checks(inputs, [Check("absent", 2025, "t1.1", ("t1.9",))])


def test_stored_metadata_names_source_and_licence(tmp_path):
    path, _ = fetch(SPEC, FakeClient(), [], tmp_path)
    meta = json.loads(path.read_text("utf-8"))
    assert meta["source"].endswith("/T1")
    assert "kildeangivelse" in meta["licence"]


def test_check_fails_when_years_are_missing(tmp_path):
    fetch(SPEC, FakeClient(), [], tmp_path)
    inputs = statbank.load_inputs([SPEC], tmp_path)
    with pytest.raises(DataCheckError, match="incomplete in"):
        run_checks(inputs, [Check("short", 2024, "t1.1", ("t1.2",), tolerance=99)])


def test_omitted_cells_are_zero_only_where_the_version_has_data(tmp_path):
    def values(*codes):
        return [{"id": c, "text": ""} for c in codes]

    info = INFO | {
        "variables": [
            {"id": "VERSION", "text": "", "values": values("OLD", "NEW")},
            {"id": "UI", "text": "", "values": values("1", "2")},
            {"id": "Tid", "text": "", "values": values("2024", "2025")},
        ]
    }
    content = b"VERSION;UI;TID;INDHOLD\nOLD;1;2024;5\nNEW;1;2024;6\nNEW;1;2025;7\n"
    fetch(TableSpec("v", table="T1"), FakeClient(content, info), [], tmp_path)
    table = statbank.load_table("v", tmp_path).set_index(["VERSION", "UI", "Tid"])["value"]
    assert table["NEW", "2", "2025"] == 0
    assert table["OLD", "2", "2024"] == 0
    assert ("OLD", "1", "2025") not in table.index
