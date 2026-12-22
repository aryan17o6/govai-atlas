"""United Kingdom: Algorithmic Transparency Recording Standard (ATRS) records on GOV.UK."""

from __future__ import annotations

import json

from .. import clean
from ..model import Record

BASE = "https://www.gov.uk"
SEARCH = (BASE + "/api/search.json?filter_format=algorithmic_transparency_record"
          "&fields=title,link,public_timestamp,description&count={count}&start={start}")

META = {
    "key": "uk_atrs",
    "country": "GB",
    "name": "Algorithmic Transparency Recording Standard records",
    "publisher": "Government Digital Service (GOV.UK)",
    "home": BASE + "/algorithmic-transparency-records",
    "data_url": SEARCH.format(count=100, start=0),
    "licence": "Open Government Licence v3.0",
    "licence_url": "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
    "language": "en",
}

_LOCAL_TYPES = {"local-authority", "local-government"}


def fetch(http) -> bytes:
    """List every record through GOV.UK search, then read each record's metadata from the content API."""
    items, start = [], 0
    while True:
        page = http.json(SEARCH.format(count=100, start=start))
        results = page.get("results", [])
        for r in results:
            content = http.json(BASE + "/api/content" + r["link"])
            items.append({"search": r, "content": {
                "base_path": content.get("base_path"),
                "title": content.get("title"),
                "description": content.get("description"),
                "public_updated_at": content.get("public_updated_at"),
                "details": {"metadata": (content.get("details") or {}).get("metadata", {})},
            }})
        start += len(results)
        if not results or start >= page.get("total", 0):
            break
    return json.dumps({"results": items}).encode()


def _org_name(title: str, slug: str) -> str:
    if ":" in title:
        return title.split(":", 1)[0].strip()
    return slug.replace("-", " ").title()


def parse(raw: bytes) -> list[Record]:
    data = json.loads(raw.decode("utf-8"))
    out: list[Record] = []
    for item in data.get("results", []):
        s, c = item.get("search", {}), item.get("content", {})
        meta = (c.get("details") or {}).get("metadata", {})
        path = c.get("base_path") or s.get("link") or ""
        slug = path.rstrip("/").rsplit("/", 1)[-1]
        title = clean.text(c.get("title") or s.get("title"), 300)
        if not slug or not title:
            continue
        name = title.split(":", 1)[1].strip() if ":" in title else title
        org_slug = meta.get("algorithmic_transparency_record_organisation", "")
        org_types = set(meta.get("algorithmic_transparency_record_organisation_type") or [])
        phase = meta.get("algorithmic_transparency_record_phase", "")
        out.append(Record(
            id=f"uk_atrs:{slug}",
            source="uk_atrs",
            country="GB",
            level="local" if org_types & _LOCAL_TYPES else "national",
            source_record_id=slug,
            name=name,
            organisation=_org_name(title, org_slug),
            description=clean.text(c.get("description") or s.get("description")),
            purpose="",
            status=clean.status(phase),
            status_raw=phase,
            high_impact=None,
            techniques=", ".join(meta.get("algorithmic_transparency_record_capability") or []),
            vendor="",
            developed_by="",
            personal_data=None,
            started="",
            topic=", ".join(meta.get("algorithmic_transparency_record_function") or []),
            url=BASE + path,
            language="en",
            published=meta.get("algorithmic_transparency_record_date_published", "")
                      or (c.get("public_updated_at") or "")[:10],
            extra={k: v for k, v in {
                "task": clean.text(meta.get("algorithmic_transparency_record_task"), 300),
                "atrs_version": meta.get("algorithmic_transparency_record_atrs_version", ""),
                "region": ", ".join(meta.get("algorithmic_transparency_record_region") or []),
            }.items() if v},
        ))
    return out
