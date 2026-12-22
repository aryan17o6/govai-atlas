"""Fetch every source, convert to the common format and write the dataset.

A source that fails keeps its previous records (marked stale in sources.json), so one government
site being down never empties the atlas.
"""

from __future__ import annotations

import collections
import csv
import datetime as dt
import json
from pathlib import Path

from .http import Http
from .model import CSV_COLUMNS, Record
from .sources import SOURCES


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _read_jsonl(path: Path) -> list[Record]:
    if not path.exists():
        return []
    return [Record.from_dict(json.loads(line)) for line in path.read_text("utf-8").splitlines() if line.strip()]


def _write_jsonl(path: Path, records: list[Record]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for r in sorted(records, key=lambda r: r.id):
            f.write(json.dumps(r.to_dict(), ensure_ascii=False, sort_keys=True) + "\n")


def build(data_dir: str | Path = "data", only: list[str] | None = None, http=None, log=print) -> dict:
    data = Path(data_dir)
    http = http or Http()
    old_status = {}
    if (data / "sources.json").exists():
        old_status = {s["key"]: s for s in json.loads((data / "sources.json").read_text("utf-8"))}

    status = []
    for key, mod in SOURCES.items():
        path = data / "by_source" / f"{key}.jsonl"
        entry = {**mod.META, "records": 0, "state": "ok", "fetched_at": None, "note": ""}
        if only and key not in only:
            prev = old_status.get(key, {})
            entry.update(records=len(_read_jsonl(path)), state=prev.get("state", "not fetched"),
                         fetched_at=prev.get("fetched_at"), note=prev.get("note", ""))
            status.append(entry)
            continue
        try:
            records = mod.parse(mod.fetch(http))
            if not records:
                raise RuntimeError("source returned no records")
            ids = collections.Counter(r.id for r in records)
            dupes = [i for i, n in ids.items() if n > 1]
            if dupes:  # keep the first occurrence, report the rest
                seen, kept = set(), []
                for r in records:
                    if r.id not in seen:
                        seen.add(r.id)
                        kept.append(r)
                entry["note"] = f"{len(records) - len(kept)} duplicate ids dropped"
                records = kept
            _write_jsonl(path, records)
            entry.update(records=len(records), fetched_at=_now())
            log(f"{key}: {len(records)} records")
        except Exception as e:  # noqa: BLE001 - one broken source must not stop the others
            prev = _read_jsonl(path)
            prev_info = old_status.get(key, {})
            entry.update(records=len(prev), state="stale" if prev else "failed",
                         fetched_at=prev_info.get("fetched_at"),
                         note=f"last fetch failed: {e}" + (" (previous records kept)" if prev else ""))
            log(f"{key}: FAILED ({e}); keeping {len(prev)} previous records")
        status.append(entry)

    everything: list[Record] = []
    for key in SOURCES:
        everything += _read_jsonl(data / "by_source" / f"{key}.jsonl")
    _write_jsonl(data / "records.jsonl", everything)
    _write_csv(data / "records.csv", everything)
    (data / "sources.json").write_text(json.dumps(status, indent=2, ensure_ascii=False) + "\n", "utf-8")
    summary = summarise(everything, status)
    (data / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", "utf-8")
    return summary


def _write_csv(path: Path, records: list[Record]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for r in sorted(records, key=lambda r: r.id):
            d = r.to_dict()
            d["high_impact"] = "" if r.high_impact is None else str(r.high_impact).lower()
            d["personal_data"] = "" if r.personal_data is None else str(r.personal_data).lower()
            w.writerow(d)


GENAI = ("generative", "large language model", "llm", "gpt", "chatbot", "copilot", "genai")


def is_genai(r: Record) -> bool:
    blob = f"{r.techniques} {r.name} {r.description}".lower()
    return any(w in blob for w in GENAI)


def summarise(records: list[Record], status: list[dict]) -> dict:
    by_country = collections.defaultdict(lambda: collections.Counter())
    for r in records:
        c = by_country[r.country]
        c["total"] += 1
        c[f"status_{r.status}"] += 1
        if r.high_impact:
            c["high_impact"] += 1
        if is_genai(r):
            c["generative_ai"] += 1
        c[f"level_{r.level}"] += 1
    orgs = collections.Counter((r.country, r.organisation) for r in records if r.organisation)
    return {
        "generated_at": _now(),
        "total": len(records),
        "countries": {k: dict(v) for k, v in sorted(by_country.items())},
        "top_organisations": [{"country": c, "organisation": o, "records": n} for (c, o), n in orgs.most_common(25)],
        "sources": [{"key": s["key"], "country": s["country"], "records": s["records"], "state": s["state"],
                     "fetched_at": s["fetched_at"]} for s in status],
    }
