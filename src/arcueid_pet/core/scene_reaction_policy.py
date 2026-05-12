from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from difflib import SequenceMatcher


@dataclass(frozen=True)
class TriggerDecision:
    should_fire: bool
    reason: str


class SceneReactionPolicy:
    def __init__(
        self,
        *,
        min_seconds_between_auto_replies: float,
        max_auto_replies_per_hour: int,
        similarity_skip_threshold: float | None = 0.93,
    ) -> None:
        self._min_gap = min_seconds_between_auto_replies
        self._max_per_hour = max_auto_replies_per_hour
        self._sim_threshold = similarity_skip_threshold
        self._last_fire_monotonic: float | None = None
        self._last_digest: str | None = None
        self._fires: deque[float] = deque()

    def evaluate(self, digest: str, *, now: float | None = None) -> TriggerDecision:
        now = time.monotonic() if now is None else now
        digest = digest.strip()
        if not digest:
            return TriggerDecision(False, "empty_digest")

        while self._fires and now - self._fires[0] > 3600.0:
            self._fires.popleft()
        if len(self._fires) >= self._max_per_hour:
            return TriggerDecision(False, "hourly_cap")

        if self._last_fire_monotonic is not None and now - self._last_fire_monotonic < self._min_gap:
            return TriggerDecision(False, "cooldown")

        if self._sim_threshold is not None and self._last_digest is not None:
            ratio = SequenceMatcher(None, digest, self._last_digest).ratio()
            if ratio >= self._sim_threshold:
                return TriggerDecision(False, "similar_digest")

        self._last_fire_monotonic = now
        self._last_digest = digest
        self._fires.append(now)
        return TriggerDecision(True, "ok")
