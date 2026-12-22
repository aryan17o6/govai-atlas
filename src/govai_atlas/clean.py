"""Small helpers shared by the source parsers."""

from __future__ import annotations

import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_WS = re.compile(r"[ \t\r\f\v]+")
_YEAR = re.compile(r"\b(19[5-9]\d|20\d\d)\b")


def text(value, limit: int = 4000) -> str:
    """Trim whitespace, drop personal email addresses, cap the length."""
    if value is None:
        return ""
    s = str(value).replace("\u00a0", " ")
    s = _EMAIL.sub("[email removed]", s)
    s = "\n".join(_WS.sub(" ", line).strip() for line in s.splitlines())
    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    return s if len(s) <= limit else s[: limit - 1].rstrip() + "…"


def year(value) -> str:
    """First plausible year in a free-text date such as '01/2023', 'Jan-24' or '2025-03'."""
    s = str(value or "").strip()
    if not s:
        return ""
    m = re.match(r"^(\d{4})-(\d{2})", s)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    m = _YEAR.search(s)
    if m:
        return m.group(1)
    m = re.match(r"^[A-Za-z]{3}-(\d{2})$", s)  # 'Jan-24'
    if m:
        return "20" + m.group(1)
    return ""


def yes_no(value) -> bool | None:
    s = str(value or "").strip().lower()
    if s in ("y", "yes", "true", "ja", "oui", "1"):
        return True
    if s in ("n", "no", "false", "nee", "non", "0"):
        return False
    return None


_STATUS_WORDS = [
    ("retired", ("retired", "buiten gebruik", "decommissioned", "retiré", "no longer in use")),
    ("pilot", ("pilot", "private-beta", "public-beta", "beta")),
    ("in_development", ("pre-deployment", "in development", "in ontwikkeling", "development", "discovery",
                        "alpha", "en développement", "planned")),
    ("in_use", ("deployed", "in production", "in gebruik", "production", "live", "operational", "en production")),
]


def status(value) -> str:
    s = str(value or "").strip().lower()
    if not s:
        return "unknown"
    for norm, words in _STATUS_WORDS:
        if any(s == w or s.startswith(w) for w in words):
            return norm
    return "unknown"
