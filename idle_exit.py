"""Leerlauf-Ende für lazy gestartete Worker (systemd-Socket startet sie bei der nächsten Anfrage neu)."""
from __future__ import annotations

import asyncio
import os
import signal
import time
from contextlib import asynccontextmanager


def install(app, *, idle_seconds: int, busy=lambda: False) -> None:
    """Beendet den Prozess nach idle_seconds ohne Anfrage (0 = nie), sobald busy() False meldet."""
    state = {"last": time.monotonic()}

    @app.middleware("http")
    async def _touch(request, call_next):
        state["last"] = time.monotonic()
        try:
            return await call_next(request)
        finally:
            state["last"] = time.monotonic()

    async def watch():
        while True:
            await asyncio.sleep(30)
            if time.monotonic() - state["last"] >= idle_seconds and not busy():
                os.kill(os.getpid(), signal.SIGTERM)
                return

    if idle_seconds <= 0:
        return
    previous = app.router.lifespan_context

    @asynccontextmanager
    async def lifespan(a):
        task = asyncio.create_task(watch())
        try:
            async with previous(a):
                yield
        finally:
            task.cancel()

    app.router.lifespan_context = lifespan
