from __future__ import annotations

import asyncio
import contextlib
import logging
import math
from typing import TYPE_CHECKING

import aiohttp

if TYPE_CHECKING:
    from discord.ext import commands

logger = logging.getLogger(__name__)

PUSH_INTERVAL_SECONDS = 60
REQUEST_TIMEOUT_SECONDS = 10


class Heartbeat:
    def __init__(self, bot: commands.Bot, push_url: str | None, name: str):
        self.bot = bot
        self.name = name
        self.push_url = push_url.split("?", 1)[0].strip() if push_url else None
        self._task: asyncio.Task | None = None

    def start(self, session: aiohttp.ClientSession) -> None:
        url = self.push_url
        if not url:
            logger.info(f"Heartbeat[{self.name}]: no push URL configured, disabled")
            return
        self._task = asyncio.create_task(
            self._run(session, url), name=f"heartbeat-{self.name}"
        )
        logger.info(f"Heartbeat[{self.name}]: started")

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task
        self._task = None

    async def _run(self, session: aiohttp.ClientSession, url: str) -> None:
        await self.bot.wait_until_ready()
        while not self.bot.is_closed():
            await self._push(session, url)
            await asyncio.sleep(PUSH_INTERVAL_SECONDS)

    def _build_params(self) -> dict[str, str]:
        latency = self.bot.latency
        if self.bot.is_ready() and math.isfinite(latency):
            return {"status": "up", "msg": "OK", "ping": str(round(latency * 1000))}
        return {"status": "down", "msg": "Disconnected from Discord"}

    async def _push(self, session: aiohttp.ClientSession, url: str) -> None:
        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_SECONDS)
        try:
            async with session.get(
                url, params=self._build_params(), timeout=timeout
            ) as response:
                if response.status != 200:
                    logger.warning(
                        f"Heartbeat[{self.name}]: push returned HTTP {response.status}"
                    )
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            logger.warning(f"Heartbeat[{self.name}]: push failed: {e}")
