"""Registered sources. Each module exposes META, fetch(http) -> bytes and parse(bytes) -> list[Record]."""

from . import ca_federal, nl_register, uk_atrs, us_federal

SOURCES = {m.META["key"]: m for m in (us_federal, ca_federal, nl_register, uk_atrs)}
