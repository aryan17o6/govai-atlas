import csv
import json

from conftest import FakeHttp

from govai_atlas.build import build
from govai_atlas.cli import main
from govai_atlas.site import build_site


def test_full_build(tmp_path, http):
    s = build(tmp_path, http=http, log=lambda *_: None)
    assert s["total"] == 8 + 3 + 3 + 3
    assert set(s["countries"]) == {"US", "CA", "NL", "GB"}
    assert s["countries"]["US"]["high_impact"] == 3
    assert s["countries"]["GB"]["generative_ai"] == 1  # the LLM summariser
    rows = list(csv.DictReader((tmp_path / "records.csv").open(encoding="utf-8")))
    assert len(rows) == s["total"] and "extra" not in rows[0]
    ids = [json.loads(x)["id"] for x in (tmp_path / "records.jsonl").read_text().splitlines()]
    assert ids == sorted(ids) and len(set(ids)) == len(ids)
    states = {x["key"]: x["state"] for x in json.loads((tmp_path / "sources.json").read_text())}
    assert set(states.values()) == {"ok"}


def test_failed_source_keeps_previous_records(tmp_path, http):
    build(tmp_path, http=http, log=lambda *_: None)
    s = build(tmp_path, http=FakeHttp(fail={"algoritmes.overheid.nl"}), log=lambda *_: None)
    assert s["countries"]["NL"]["total"] == 3  # previous records kept
    src = {x["key"]: x for x in json.loads((tmp_path / "sources.json").read_text())}
    assert src["nl_register"]["state"] == "stale" and "previous records kept" in src["nl_register"]["note"]
    assert src["us_federal"]["state"] == "ok"


def test_first_run_failure_is_reported_not_fatal(tmp_path):
    s = build(tmp_path, http=FakeHttp(fail={"gov.uk"}), log=lambda *_: None)
    assert "GB" not in s["countries"]
    src = {x["key"]: x for x in json.loads((tmp_path / "sources.json").read_text())}
    assert src["uk_atrs"]["state"] == "failed"


def test_only_refreshes_named_sources(tmp_path, http):
    build(tmp_path, http=http, log=lambda *_: None)
    h2 = FakeHttp()
    build(tmp_path, only=["us_federal"], http=h2, log=lambda *_: None)
    assert all("ombegov" in u for u in h2.calls)


def test_site(tmp_path, http):
    build(tmp_path / "data", http=http, log=lambda *_: None)
    index = build_site(tmp_path / "data", tmp_path / "site")
    page = index.read_text()
    assert "GovAI Atlas" in page and "not affiliated with or endorsed by any government" in page
    recs = json.loads((tmp_path / "site" / "records.json").read_text())
    assert len(recs) == 17 and {"n", "o", "c", "s"} <= set(recs[0])
    assert (tmp_path / "site" / "records.csv").exists()


def test_cli(tmp_path, http, capsys, monkeypatch):
    import govai_atlas.cli as cli

    monkeypatch.setattr(cli, "Http", lambda delay: http)
    assert main(["build", "--data", str(tmp_path)]) == 0
    assert main(["stats", "--data", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "17 systems" in out and "NL:" in out
    assert main(["build", "--data", str(tmp_path), "--only", "nope"]) == 2
    assert main(["sources"]) == 0
