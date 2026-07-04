#!/usr/bin/env python3
"""Send one local LEGO image to Brickognize and save the raw JSON response."""

from __future__ import annotations

import argparse
import json
import mimetypes
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

API_BASE_URL = "https://api.brickognize.com"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_PATH = (
    PROJECT_ROOT / "data" / "raw" / "brickognize" / "brickognize_raw_response.json"
)
ENDPOINTS = {
    "general": "/predict/",
    "part": "/predict/parts/",
    "set": "/predict/sets/",
    "fig": "/predict/figs/",
}


def build_multipart_body(image_path: Path, field_name: str = "query_image") -> tuple[bytes, str]:
    boundary = f"----brickognize-{uuid.uuid4().hex}"
    content_type = mimetypes.guess_type(image_path.name)[0] or "application/octet-stream"
    image_bytes = image_path.read_bytes()

    chunks = [
        f"--{boundary}\r\n".encode(),
        (
            f'Content-Disposition: form-data; name="{field_name}"; filename="{image_path.name}"\r\n'
        ).encode(),
        f"Content-Type: {content_type}\r\n\r\n".encode(),
        image_bytes,
        b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ]
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Test direct Brickognize recognition with one local image."
    )
    parser.add_argument("image_path", help="Path to a local JPEG, PNG, or WebP image.")
    parser.add_argument(
        "--type",
        choices=sorted(ENDPOINTS),
        default="general",
        help="Recognition endpoint to use. Defaults to general.",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT_PATH),
        help=f"Where to save raw JSON. Defaults to {DEFAULT_OUTPUT_PATH}.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    image_path = Path(args.image_path).expanduser()
    output_path = Path(args.output).expanduser()

    if not image_path.exists():
        print(f"ERROR: image does not exist: {image_path}", file=sys.stderr)
        return 2
    if not image_path.is_file():
        print(f"ERROR: image path is not a file: {image_path}", file=sys.stderr)
        return 2

    body, content_type = build_multipart_body(image_path)
    url = API_BASE_URL + ENDPOINTS[args.type]
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": content_type,
            "Accept": "application/json",
            "User-Agent": "lego-apis-brickognize-test/0.1",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            status_code = response.status
            raw_bytes = response.read()
    except urllib.error.HTTPError as exc:
        status_code = exc.code
        raw_bytes = exc.read()
        print(f"Status: {status_code}")
        print(raw_bytes.decode("utf-8", errors="replace"))
        return 1
    except urllib.error.URLError as exc:
        print(f"ERROR: request failed: {exc}", file=sys.stderr)
        return 1

    raw_text = raw_bytes.decode("utf-8", errors="replace")
    print(f"Status: {status_code}")

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        print("ERROR: response was not valid JSON", file=sys.stderr)
        print(raw_text)
        return 1

    print(json.dumps(parsed, indent=2, sort_keys=True))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(parsed, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Saved raw JSON to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
