"""United States: consolidated Federal Agency AI Use Case Inventory (OMB), 2025 edition."""

from __future__ import annotations

import csv
import hashlib
import io

from .. import clean
from ..model import Record

META = {
    "key": "us_federal",
    "country": "US",
    "name": "Federal Agency AI Use Case Inventory (2025)",
    "publisher": "Office of Management and Budget, Executive Office of the President",
    "home": "https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory",
    "data_url": "https://raw.githubusercontent.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/"
                "main/Data/2025_individually_reported_AI_use_cases.csv",
    "licence": "U.S. Government work (public domain in the United States)",
    "licence_url": "https://www.usa.gov/government-copyright",
    "language": "en",
}

_DEV = {"vendor purchased": "vendor", "in-house development": "in-house", "contracting and in house": "mixed"}


def _record_id(r: dict, agency: str, name: str) -> str:
    """Agency code + the agency's own id. Many rows have no id, and short ids like "35" repeat
    across agencies, so rows without one get a stable id from their content."""
    own = (r.get("id") or "").strip()
    if own:
        return own if own.upper().startswith(agency + "-") or not agency else f"{agency}-{own}"
    basis = "|".join([agency, (r.get("agency_bureau") or "").strip(), name, (r.get("problem_solved") or "").strip()[:200]])
    return f"{agency or 'US'}-h{hashlib.sha1(basis.encode()).hexdigest()[:10]}"


def fetch(http) -> bytes:
    return http.get(META["data_url"], accept="text/csv")


def parse(raw: bytes) -> list[Record]:
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig", errors="replace")))
    out: list[Record] = []
    seen: set[str] = set()
    for r in rows:
        name = clean.text(r.get("use_case_name"), 300)
        agency = (r.get("agency") or "").strip().upper()
        if not name:
            continue
        rid = _record_id(r, agency, name)
        n = 2
        base = rid
        while rid in seen:  # same agency, same name, same text: number the repeats
            rid = f"{base}~{n}"
            n += 1
        seen.add(rid)
        hi_raw = (r.get("is_high_impact") or "").strip()
        hi = True if hi_raw == "High-impact" else (False if hi_raw.startswith(("Not", "Presumed")) else None)
        out.append(Record(
            id=f"us_federal:{rid}",
            source="us_federal",
            country="US",
            level="national",
            source_record_id=rid,
            name=name,
            organisation=clean.text(r.get("agency_name"), 200),
            description=clean.text(r.get("problem_solved")),
            purpose=clean.text(r.get("benefits")),
            status=clean.status(r.get("development_stage")),
            status_raw=clean.text(r.get("development_stage"), 80),
            high_impact=hi,
            high_impact_raw=hi_raw,
            techniques=clean.text(r.get("classification"), 120),
            vendor=clean.text(r.get("vendor_name"), 200),
            developed_by=_DEV.get((r.get("contracting_usage") or "").strip().lower(),
                                  clean.text(r.get("contracting_usage"), 80)),
            personal_data=clean.yes_no(r.get("has_pii")),
            started=clean.year(r.get("operational_date")),
            topic=clean.text(r.get("topic_area"), 120),
            url="",
            language="en",
            extra={k: v for k, v in {
                "bureau": clean.text(r.get("agency_bureau"), 200),
                "agency_code": (r.get("agency") or "").strip(),
            }.items() if v},
        ))
        # contact_email is deliberately never copied.
    return out
