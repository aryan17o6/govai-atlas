"""Netherlands: Algoritmeregister (national, provincial, municipal and other public bodies)."""

from __future__ import annotations

import csv
import io
import urllib.parse

from .. import clean
from ..model import Record

META = {
    "key": "nl_register",
    "country": "NL",
    "name": "Algoritmeregister van de Nederlandse overheid",
    "publisher": "Ministerie van Binnenlandse Zaken en Koninkrijksrelaties",
    "home": "https://algoritmes.overheid.nl",
    "data_url": "https://algoritmes.overheid.nl/api/downloads/NLD?filetype=csv",
    "licence": "Text may be reused (algoritmes.overheid.nl copyright page); no endorsement by the Dutch government implied",
    "licence_url": "https://algoritmes.overheid.nl/nl/footer/copyright",
    "language": "nl",
}

# Organisation codes in the register: gm = gemeente (municipality), pv = provincie,
# ws = waterschap (water authority). Everything else is treated as national.
_LEVEL = {"gm": "local", "pv": "regional", "ws": "regional"}


def fetch(http) -> bytes:
    return http.get(META["data_url"], accept="text/csv")


def _level(org_id: str) -> str:
    return _LEVEL.get(org_id[:2].lower(), "national")


def parse(raw: bytes) -> list[Record]:
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace")))
    out: list[Record] = []
    for r in rows:
        rid = (r.get("algorithm_id") or "").strip()
        name = clean.text(r.get("name"), 300)
        if not rid or not name:
            continue
        cat = (r.get("publication_category") or "").strip()
        hi = True if cat in ("Hoog-risico AI-systeem", "Impactvolle algoritmes") else (False if cat else None)
        search = "https://algoritmes.overheid.nl/nl/algoritme?" + urllib.parse.urlencode({"searchtext": name})
        out.append(Record(
            id=f"nl_register:{rid}",
            source="nl_register",
            country="NL",
            level=_level((r.get("org_id") or "").strip()),
            source_record_id=rid,
            name=name,
            organisation=clean.text(r.get("organization"), 200),
            description=clean.text(r.get("description_short")),
            purpose=clean.text(r.get("goal")),
            status=clean.status(r.get("status")),
            status_raw=clean.text(r.get("status"), 80),
            high_impact=hi,
            high_impact_raw=cat,
            techniques=clean.text(r.get("methods_and_models"), 600),
            vendor=clean.text(r.get("provider"), 200),
            developed_by="vendor" if (r.get("provider") or "").strip() else "",
            personal_data=None,
            started=clean.year(r.get("begin_date")),
            topic=clean.text(r.get("category"), 120),
            url=clean.text(r.get("url"), 500) or search,
            language="nl",
            published=(r.get("publication_dt") or "")[:10],
            extra={k: v for k, v in {
                "high_risk_ai": cat == "Hoog-risico AI-systeem",
                "end_date": clean.year(r.get("end_date")),
                "human_intervention": clean.text(r.get("human_intervention"), 800),
                "risks": clean.text(r.get("risks"), 800),
                "lawful_basis": clean.text(r.get("lawful_basis_grouping") or r.get("lawful_basis"), 600),
            }.items() if v not in ("", None, False)},
        ))
    return out
