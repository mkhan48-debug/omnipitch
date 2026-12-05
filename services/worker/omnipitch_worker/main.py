from __future__ import annotations

import asyncio
import logging
import os
import signal

from .database_runner import DatabaseWorker
from .queue import RedisQueue


async def main() -> None:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    redis_url = os.getenv("OMNIPITCH_REDIS_URL") or os.getenv("REDIS_URL")
    if not redis_url:
        raise SystemExit("REDIS_URL is required for the production worker")
    queue = RedisQueue(redis_url)
    runner = DatabaseWorker()
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signame in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(signame, stop.set)
    while not stop.is_set():
        job_id = await queue.dequeue(1.0)
        worked = await asyncio.to_thread(runner.run_once, job_id)
        if not worked and job_id is None:
            await asyncio.sleep(0.25)


if __name__ == "__main__":
    asyncio.run(main())
