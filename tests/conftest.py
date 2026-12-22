import json
from pathlib import Path

import pytest

FIX = Path(__file__).parent / "fixtures"


def raw(name: str) -> bytes:
    return (FIX / name).read_bytes()


class FakeHttp:
    """Serves fixture files for the URLs each source asks for; any other URL fails like a dead server."""

    def __init__(self, fail: set[str] | None = None):
        self.fail = fail or set()
        self.calls: list[str] = []

    def _route(self, url: str) -> bytes:
        from govai_atlas.http import FetchError

        self.calls.append(url)
        for key in self.fail:
            if key in url:
                raise FetchError(f"{url}: HTTP 503")
        if "ombegov" in url:
            return raw("us.csv")
        if "package_show" in url:
            return raw("ca_package.json")
        if url == "https://example.org/new.csv":
            return raw("ca.csv")
        if "algoritmes.overheid.nl" in url:
            return raw("nl.csv")
        if "gov.uk/api/search.json" in url:
            items = json.loads(raw("uk.json"))["results"]
            start = int(url.split("start=")[1])
            page = [i["search"] for i in items][start:start + 100]
            return json.dumps({"total": len(items), "results": page}).encode()
        if "gov.uk/api/content/" in url:
            path = url.split("/api/content", 1)[1]
            for i in json.loads(raw("uk.json"))["results"]:
                if i["content"]["base_path"] == path:
                    return json.dumps(i["content"]).encode()
        from govai_atlas.http import FetchError as FE

        raise FE(f"{url}: HTTP 404")

    def get(self, url, accept="*/*"):
        return self._route(url)

    def json(self, url):
        return json.loads(self._route(url).decode())


@pytest.fixture
def http():
    return FakeHttp()
