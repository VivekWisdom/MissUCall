"""The fixed lines of one call, spoken by Sarvam before they are needed."""

import asyncio
import logging
from collections.abc import Awaitable, Callable, Hashable, Iterable, Mapping

import httpx
from sarvamai.core.api_error import ApiError

from ..sarvam.voice import Clip

logger = logging.getLogger("missucall.clips")

AT_ONCE = 3  # speech requests at a time. LiveKit runs each call in a process of its own.
IN_BACKGROUND = AT_ONCE - 1  # so that a line needed now never waits for one that isn't
TRIES = 2  # for the lines no call starts without, on top of the retries in Sarvam's library
PAUSE_SECONDS = 2
SETUP_SECONDS = 25  # for all of those lines together
WAIT_SECONDS = 8  # for a line that is needed now and isn't ready


class NoClip(RuntimeError):
    """Sarvam couldn't speak this line."""


class Clips:
    """`makers` says how to make each line, in the order they are likely to be needed."""

    def __init__(self, makers: Mapping[Hashable, Callable[[], Awaitable[Clip]]]) -> None:
        self.ready: dict[Hashable, Clip] = {}
        self._makers = makers
        self._making: dict[Hashable, asyncio.Task[Clip]] = {}
        self._slots = asyncio.Semaphore(AT_ONCE)
        self._background: list[asyncio.Task] = []

    @property
    def new(self) -> int:
        """How many had to be spoken. The others were already saved."""
        return sum(clip.new for clip in self.ready.values())

    async def _make(self, key: Hashable) -> Clip:
        async with self._slots:
            try:
                clip = await self._makers[key]()
            except (ApiError, httpx.HTTPError, OSError, LookupError, ValueError) as error:
                why = getattr(error, "status_code", None) or type(error).__name__
                logger.warning("couldn't speak %s (%s)", key, why)
                raise NoClip(key) from None
        self.ready[key] = clip
        return clip

    def _start(self, key: Hashable) -> asyncio.Task[Clip]:
        """The one task that makes this line. A line that failed is started again."""
        task = self._making.get(key)
        if task is None or (task.done() and key not in self.ready):
            task = self._making[key] = asyncio.create_task(self._make(key))
            # Whoever asked may have stopped waiting, and nobody else reads the error.
            task.add_done_callback(lambda done: done.cancelled() or done.exception())
        return task

    async def prepare(self, keys: Iterable[Hashable]) -> None:
        """Make all of these. Raises NoClip if one of them still fails after another try."""
        wanted = list(keys)
        try:
            async with asyncio.timeout(SETUP_SECONDS):
                for left in reversed(range(TRIES)):
                    await asyncio.wait([self._start(key) for key in wanted])
                    wanted = [key for key in wanted if key not in self.ready]
                    if not wanted:
                        return
                    if left:
                        await asyncio.sleep(PAUSE_SECONDS)
        except TimeoutError:
            pass
        raise NoClip(*wanted)

    def prepare_rest(self) -> asyncio.Task:
        """Make every other line while the call goes on. One that fails can wait until needed."""
        waiting = iter([key for key in self._makers if key not in self.ready])

        async def work() -> None:
            for key in waiting:
                await asyncio.wait([self._start(key)])

        workers = [asyncio.create_task(work()) for _ in range(IN_BACKGROUND)]
        self._background += workers
        return asyncio.gather(*workers)

    async def get(self, key: Hashable) -> Clip:
        """This line, made now if it isn't ready. Raises NoClip."""
        if key in self.ready:
            return self.ready[key]
        if key not in self._makers:
            raise NoClip(key)
        try:
            # Whoever waits may be interrupted, and the line can still be needed later.
            return await asyncio.wait_for(asyncio.shield(self._start(key)), WAIT_SECONDS)
        except TimeoutError:
            raise NoClip(key) from None

    def stop(self) -> None:
        """The call is over, so nothing more is needed."""
        for task in [*self._background, *self._making.values()]:
            task.cancel()
