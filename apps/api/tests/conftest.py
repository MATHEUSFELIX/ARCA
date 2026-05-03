import asyncio
import sys


if sys.platform == "win32":
    # Psycopg async does not support ProactorEventLoop.
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
