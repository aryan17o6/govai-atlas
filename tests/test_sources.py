from conftest import raw

from govai_atlas import clean
from govai_atlas.sources import ca_federal, nl_register, uk_atrs, us_federal


def test_us_inventory():
    recs = us_federal.parse(raw("us.csv"))
    assert len(recs) == 8
    by = {r.source_record_id: r for r in recs}
    assert by["DHS-185"].status == "in_use" and by["DHS-185"].high_impact is True
    assert by["DHS-2572"].status == "pilot" and by["DHS-2572"].high_impact is False  # "Presumed ..., but Not"
    assert by["DHS-165"].status == "retired"
    assert by["DHS-2705"].status == "in_development"
    assert by["DHS-2556"].techniques == "Generative AI"
    assert all(r.country == "US" and r.id.startswith("us_federal:") for r in recs)


def test_us_ids_are_unique_and_stable():
    a = us_federal.parse(raw("us.csv"))
    b = us_federal.parse(raw("us.csv"))
    ids = [r.id for r in a]
    assert len(set(ids)) == len(ids) == 8 and ids == [r.id for r in b]
    assert "us_federal:TVA-35" in ids and "us_federal:ED-35" in ids
    assert any(i.startswith("us_federal:HHS-h") for i in ids)


def test_no_email_addresses_survive():
    recs = us_federal.parse(raw("us.csv")) + nl_register.parse(raw("nl.csv"))
    blob = repr([r.to_dict() for r in recs])
    assert "@agency.gov" not in blob and "@example.nl" not in blob
    assert "[email removed]" in blob  # the one inside free text


def test_canada_register():
    recs = ca_federal.parse(raw("ca.csv"))
    assert [r.status for r in recs] == ["in_use", "in_development", "retired"]
    w = recs[0]
    assert w.organisation == "Administrative Tribunals Support Service of Canada"
    assert w.developed_by == "vendor" and w.vendor == "Thomson Reuters"
    assert w.personal_data is False and recs[2].personal_data is True
    assert w.extra["users_notified"] is True
    assert recs[1].developed_by == "in-house"


def test_canada_picks_newest_csv(http):
    assert ca_federal.fetch(http) == raw("ca.csv")
    assert "https://example.org/new.csv" in http.calls and "https://example.org/old.csv" not in http.calls


def test_netherlands_register():
    recs = nl_register.parse(raw("nl.csv"))
    by = {r.source_record_id: r for r in recs}
    t = by["53517933"]
    assert t.language == "nl" and t.status == "in_use" and t.high_impact is True and t.level == "national"
    assert t.started == "2022-09" and t.published == "2026-12-18"
    assert by["38937314"].level == "local" and by["38937314"].high_impact is False
    assert by["38937314"].developed_by == "vendor" and by["38937314"].vendor == "Docyard"
    hr = by["11112222"]
    assert hr.level == "regional" and hr.status == "retired" and hr.extra["high_risk_ai"] is True
    assert t.url.startswith("https://algoritmes.overheid.nl/nl/algoritme?searchtext=")


def test_uk_records(http):
    recs = uk_atrs.parse(uk_atrs.fetch(http))
    by = {r.source_record_id: r for r in recs}
    d = by["whitemail-insights-and-vulnerability-scanner"]
    assert d.organisation == "DWP" and d.name == "Whitemail Insights and Vulnerability Scanner"
    assert d.status == "in_use" and d.techniques == "computer-vision" and d.published == "2025-11-27"
    assert d.url == "https://www.gov.uk/algorithmic-transparency-records/whitemail-insights-and-vulnerability-scanner"
    assert by["survey-summarisation-tool"].status == "pilot"
    local = by["example-housing-triage"]
    assert local.level == "local" and local.status == "retired"
    assert local.organisation == "Example Borough Council"


def test_clean_helpers():
    assert clean.year("01/2023") == "2023" and clean.year("Jan-24") == "2024" and clean.year("2025-03") == "2025-03"
    assert clean.year("unknown") == ""
    assert clean.status("In development ") == "in_development" and clean.status("in production") == "in_use"
    assert clean.status("Buiten gebruik") == "retired" and clean.status("weird") == "unknown"
    assert clean.yes_no("Y") is True and clean.yes_no("") is None
    assert clean.text("a  b\n\n\n\nc") == "a b\n\nc"
