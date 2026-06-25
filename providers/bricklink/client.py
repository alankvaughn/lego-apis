"""Small dependency-free BrickLink API client."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / "secrets" / ".env"
BASE_URL = "https://api.bricklink.com/api/store/v1"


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


class BrickLinkClient:
    def __init__(
        self,
        consumer_key: str,
        consumer_secret: str,
        token_value: str,
        token_secret: str,
    ) -> None:
        missing = [
            name
            for name, value in {
                "BRICKLINK_CONSUMER_KEY": consumer_key,
                "BRICKLINK_CONSUMER_SECRET": consumer_secret,
                "BRICKLINK_TOKEN_VALUE": token_value,
                "BRICKLINK_TOKEN_SECRET": token_secret,
            }.items()
            if not value
        ]
        if missing:
            raise ValueError(f"Missing BrickLink credential(s): {', '.join(missing)}")

        self.consumer_key = consumer_key
        self.consumer_secret = consumer_secret
        self.token_value = token_value
        self.token_secret = token_secret

    @classmethod
    def from_env(cls) -> BrickLinkClient:
        load_env_file()
        return cls(
            consumer_key=os.environ.get("BRICKLINK_CONSUMER_KEY", "").strip(),
            consumer_secret=os.environ.get("BRICKLINK_CONSUMER_SECRET", "").strip(),
            token_value=os.environ.get("BRICKLINK_TOKEN_VALUE", "").strip(),
            token_secret=os.environ.get("BRICKLINK_TOKEN_SECRET", "").strip(),
        )

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{BASE_URL}/{path.lstrip('/')}"
        query = {key: str(value) for key, value in (params or {}).items()}
        if query:
            url = f"{url}?{urlencode(query)}"

        request = Request(
            url,
            headers={
                "Authorization": self._authorization_header("GET", url, query),
                "Accept": "application/json",
                "User-Agent": "lego-apis-workspace/0.1",
            },
        )
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    def get_catalog_item(self, item_type: str, item_no: str) -> dict[str, Any]:
        return self.get(f"items/{item_type.upper()}/{quote(item_no, safe='')}/")

    def _authorization_header(self, method: str, url: str, query: dict[str, str]) -> str:
        oauth_params = {
            "oauth_consumer_key": self.consumer_key,
            "oauth_nonce": uuid.uuid4().hex,
            "oauth_signature_method": "HMAC-SHA1",
            "oauth_timestamp": str(int(time.time())),
            "oauth_token": self.token_value,
            "oauth_version": "1.0",
        }
        signature = self._signature(method, url, {**query, **oauth_params})
        oauth_params["oauth_signature"] = signature

        header_parts = [
            f'{key}="{quote(value, safe="")}"' for key, value in sorted(oauth_params.items())
        ]
        return "OAuth " + ", ".join(header_parts)

    def _signature(self, method: str, url: str, params: dict[str, str]) -> str:
        parsed = urlparse(url)
        normalized_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        normalized_params = "&".join(
            f"{quote(key, safe='')}={quote(value, safe='')}"
            for key, value in sorted(params.items())
        )
        base_string = "&".join(
            [
                method.upper(),
                quote(normalized_url, safe=""),
                quote(normalized_params, safe=""),
            ]
        )
        signing_key = f"{quote(self.consumer_secret, safe='')}&{quote(self.token_secret, safe='')}"
        digest = hmac.new(
            signing_key.encode("utf-8"),
            base_string.encode("utf-8"),
            hashlib.sha1,
        ).digest()
        return base64.b64encode(digest).decode("ascii")
