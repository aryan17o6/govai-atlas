"""The common record format every source is converted into."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields

STATUSES = ("in_use", "pilot", "in_development", "retired", "unknown")


@dataclass
class Record:
    """One algorithmic or AI system disclosed by a public body.

    Text fields are kept in the language the government published them in (``language``).
    Fields a source does not publish are left empty (``""`` or ``None``), never guessed.
    """

    id: str                       # "<source>:<source_record_id>", stable across runs
    source: str                   # key of the source, e.g. "us_federal"
    country: str                  # ISO 3166-1 alpha-2, e.g. "US"
    level: str                    # "national" | "regional" | "local"
    source_record_id: str
    name: str
    organisation: str
    description: str = ""
    purpose: str = ""
    status: str = "unknown"       # one of STATUSES
    status_raw: str = ""
    high_impact: bool | None = None   # as labelled by the government itself, never inferred
    high_impact_raw: str = ""
    techniques: str = ""          # e.g. "Generative AI", "computer-vision"
    vendor: str = ""
    developed_by: str = ""        # "in-house" | "vendor" | "mixed" | "open source" | raw value
    personal_data: bool | None = None
    started: str = ""             # year or YYYY-MM as published
    topic: str = ""
    url: str = ""                 # official page for this record, when one exists
    language: str = "en"
    published: str = ""           # date the record was published or last updated, if given
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> Record:
        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in names})


CSV_COLUMNS = [f.name for f in fields(Record) if f.name != "extra"]
