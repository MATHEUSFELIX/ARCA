"""
Start API with a Windows-safe asyncio policy (psycopg async + SQLAlchemy).
Uvicorn imports the app after the event loop is created; policy must be set
before `uvicorn.run`, not in `main.py`. See: uvicorn/loops/asyncio.py
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


def main() -> None:
    import uvicorn

    p = argparse.ArgumentParser()
    p.add_argument("--host", default=os.environ.get("ARCA_API_HOST", "127.0.0.1"))
    p.add_argument("--port", type=int, default=int(os.environ.get("ARCA_API_PORT", "8000")))
    args = p.parse_args()

    uvicorn.run("main:app", host=args.host, port=args.port, factory=False, loop="asyncio")


if __name__ == "__main__":
    main()
