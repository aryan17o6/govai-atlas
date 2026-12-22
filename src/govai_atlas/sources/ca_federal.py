"""Canada: Government of Canada AI Register (minimum viable product), Treasury Board Secretariat."""

from __future__ import annotations

import csv
import io

from .. import clean
from ..model import Record

DATASET_ID = "fcbc0200-79ba-4fa4-94a6-00e32facea6b"

META = {
    "key": "ca_federal",
    "country": "CA",
    "name": "Government of Canada AI Register (MVP)",
    "publisher": "Treasury Board of Canada Secretariat",
    "home": f"https://open.canada.ca/data/en/dataset/{DATASET_ID}",
    "data_url": f"https://open.canada.ca/data/api/action/package_show?id={DATASET_ID}",
    "licence": "Open Government Licence – Canada",
    "licence_url": "https://open.canada.ca/en/open-government-licence-canada",
    "language": "en",
}

_DEV = {"government of canada": "in-house", "vendor": "vendor", "open source": "open source"}


def fetch(http) -> bytes:
    """Ask the open-data portal for the newest CSV resource; its file name changes with each release."""
    pkg = http.json(META["data_url"])
    csvs = [r for r in pkg["result"]["resources"] if (r.get("format") or "").upper() == "CSV"]
    if not csvs:
        raise RuntimeError("no CSV resource in the Canadian AI Register dataset")
    csvs.sort(key=lambda r: r.get("last_modified") or r.get("created") or "", reverse=True)
    return http.get(csvs[0]["url"], accept="text/csv")


def parse(raw: bytes) -> list[Record]:
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace")))
    out: list[Record] = []
    for r in rows:
        rid = (r.get("ai_register_id") or "").strip()
        name = clean.text(r.get("name_ai_system_en"), 300)
        if not rid or not name:
            continue
        org = clean.text(r.get("government_organization"), 300)
        dev_raw = (r.get("developed_by_en") or "").strip()
        out.append(Record(
            id=f"ca_federal:{rid}",
            source="ca_federal",
            country="CA",
            level="national",
            source_record_id=rid,
            name=name,
            organisation=org.split(" / ")[0],
            description=clean.text(r.get("description_ai_system_en")),
            purpose=clean.text(r.get("ai_system_results_en")),
            status=clean.status(r.get("ai_system_status_en")),
            status_raw=clean.text(r.get("ai_system_status_en"), 80),
            high_impact=None,  # the register does not label impact level
            techniques=clean.text(r.get("ai_system_capabilities_en"), 300),
            vendor=clean.text(r.get("vendor_information"), 200),
            developed_by=_DEV.get(dev_raw.lower(), dev_raw.lower()),
            personal_data=clean.yes_no(r.get("involves_personal_information")),
            started=clean.year(r.get("status_date")),
            topic="",
            url=META["home"],
            language="en",
            extra={k: v for k, v in {
                "primary_users": clean.text(r.get("ai_system_primary_users_en"), 200),
                "users_notified": clean.yes_no(r.get("notification_ai")),
                "name_fr": clean.text(r.get("name_ai_system_fr"), 300),
            }.items() if v not in ("", None)},
        ))
    return out
