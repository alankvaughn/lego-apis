"""Small dependency-free Rebrickable API client."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / "secrets" / ".env"
BASE_URL = "https://rebrickable.com/api/v3/lego"


def load_env_file(path: Path = ENV_FILE) -> None:
    """Load simple KEY=VALUE lines into the process environment."""
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}")

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


class RebrickableClient:
    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise ValueError("Rebrickable API key is required")
        self.api_key = api_key

    @classmethod
    def from_env(cls) -> RebrickableClient:
        load_env_file()
        api_key = os.environ.get("REBRICKABLE_API_KEY", "").strip()
        if not api_key:
            raise ValueError("Missing REBRICKABLE_API_KEY in secrets/.env")
        return cls(api_key)

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{BASE_URL}/{path.lstrip('/')}"
        if params:
            url = f"{url}?{urlencode(params)}"

        request = Request(
            url,
            headers={
                "Authorization": f"key {self.api_key}",
                "User-Agent": "lego-apis-workspace/0.1",
            },
        )
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    def get_set(self, set_num: str) -> dict[str, Any]:
        return self.get(f"sets/{set_num}/")

    def get_set_parts(self, set_num: str, page_size: int = 1000) -> dict[str, Any]:
        first_page = self.get(f"sets/{set_num}/parts/", {"page_size": page_size})
        results = list(first_page.get("results", []))
        next_url = first_page.get("next")

        while next_url:
            request = Request(
                next_url,
                headers={
                    "Authorization": f"key {self.api_key}",
                    "User-Agent": "lego-apis-workspace/0.1",
                },
            )
            with urlopen(request, timeout=30) as response:
                page = json.loads(response.read().decode("utf-8"))
            results.extend(page.get("results", []))
            next_url = page.get("next")

        merged = dict(first_page)
        merged["next"] = None
        merged["previous"] = None
        merged["results"] = results
        return merged

    def get_colors(self, page_size: int = 1000) -> dict[str, Any]:
        first_page = self.get("colors/", {"page_size": page_size})
        results = list(first_page.get("results", []))
        next_url = first_page.get("next")

        while next_url:
            request = Request(
                next_url,
                headers={
                    "Authorization": f"key {self.api_key}",
                    "User-Agent": "lego-apis-workspace/0.1",
                },
            )
            with urlopen(request, timeout=30) as response:
                page = json.loads(response.read().decode("utf-8"))
            results.extend(page.get("results", []))
            next_url = page.get("next")

        merged = dict(first_page)
        merged["next"] = None
        merged["previous"] = None
        merged["results"] = results
        return merged
