"""Command line: govai-atlas build | site | stats | sources."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .build import build
from .http import Http
from .site import build_site
from .sources import SOURCES


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="govai-atlas", description="One open dataset of government AI and algorithm registers.")
    p.add_argument("--version", action="version", version=f"govai-atlas {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="fetch the registers and write the dataset")
    b.add_argument("--data", default="data", help="output folder (default: data)")
    b.add_argument("--only", help=f"comma-separated sources: {', '.join(SOURCES)}")
    b.add_argument("--delay", type=float, default=1.0, help="seconds between requests (default 1)")

    s = sub.add_parser("site", help="build the static website from the dataset")
    s.add_argument("--data", default="data")
    s.add_argument("--out", default="site")

    st = sub.add_parser("stats", help="print a summary of the dataset")
    st.add_argument("--data", default="data")

    sub.add_parser("sources", help="list the registers and their licences")

    a = p.parse_args(argv)
    if a.cmd == "build":
        only = [x.strip() for x in a.only.split(",")] if a.only else None
        unknown = [x for x in only or [] if x not in SOURCES]
        if unknown:
            print(f"unknown source(s): {', '.join(unknown)}", file=sys.stderr)
            return 2
        summary = build(a.data, only=only, http=Http(delay=a.delay))
        print(f"total: {summary['total']} records")
        failed = [s for s in summary["sources"] if s["state"] == "failed"]
        return 1 if failed and len(failed) == len(summary["sources"]) else 0
    if a.cmd == "site":
        print(build_site(a.data, a.out))
        return 0
    if a.cmd == "stats":
        summary = json.loads((Path(a.data) / "summary.json").read_text("utf-8"))
        print(f"{summary['total']:,} systems (generated {summary['generated_at'][:10]})")
        for code, c in summary["countries"].items():
            print(f"  {code}: {c['total']:>5,}  in use {c.get('status_in_use', 0):>5,}  "
                  f"high-impact {c.get('high_impact', 0):>4,}  generative AI {c.get('generative_ai', 0):>4,}")
        return 0
    for key, mod in SOURCES.items():
        m = mod.META
        print(f"{key:12} {m['country']}  {m['name']}\n{'':15}{m['home']}\n{'':15}licence: {m['licence']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
