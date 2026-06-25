from __future__ import annotations

import os
from pathlib import Path

import uvicorn


def main() -> None:
    app_dir = Path(__file__).resolve().parent
    port = int(os.environ.get("MOSAIC_STUDIO_PORT", "8765"))
    uvicorn.run(
        "api:app",
        app_dir=str(app_dir),
        host="127.0.0.1",
        port=port,
        reload=True,
    )


if __name__ == "__main__":
    main()
