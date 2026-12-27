import time
from collections import defaultdict, deque
from collections.abc import Callable

from agentkit.caller import Caller

CALLS_PER_MINUTE = 30  # for each person, however many agents they use


class RateLimit:
    def __init__(self, now: Callable[[], float] = time.monotonic) -> None:
        self._now, self._calls = now, defaultdict(deque)

    def allow(self, caller: Caller) -> bool:
        now, calls = self._now(), self._calls[caller.name, caller.customer]
        while calls and calls[0] <= now - 60:
            calls.popleft()
        if len(calls) >= CALLS_PER_MINUTE:
            return False
        calls.append(now)
        return True
