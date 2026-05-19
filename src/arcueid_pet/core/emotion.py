from __future__ import annotations

import re
from dataclasses import dataclass

# Long form anywhere in the assistant message (multi-step portrait switching).
# Allows spaces around ":" and ignores case of the word "emotion".
EMOTION_TAG_LONG = re.compile(
    r"\[\s*emotion\s*:\s*([a-zA-Z0-9_-]+)\s*\]",
    re.IGNORECASE,
)

# Legacy export: same as long-form matcher (strict parsers may still import this name).
EMOTION_TAG_ANY = EMOTION_TAG_LONG

# Short form [key] — only applied when ``key`` resolves to a configured emotion
# (see ``parse_emotion``); avoids stripping arbitrary bracketed text.
EMOTION_TAG_SHORT = re.compile(r"\[([a-zA-Z0-9_-]+)\]")


def _resolve_if_supported(raw: str, supported: set[str]) -> str | None:
    if raw in supported:
        return raw
    by_lower = {e.lower(): e for e in supported}
    return by_lower.get(raw.lower())


def _resolve_long(raw: str, supported: set[str], default_emotion: str) -> str:
    r = _resolve_if_supported(raw, supported)
    return r if r is not None else default_emotion


def _intervals_overlap(a0: int, a1: int, b0: int, b1: int) -> bool:
    return a0 < b1 and b0 < a1


@dataclass(frozen=True)
class EmotionParseResult:
    """Primary ``emotion`` is the last resolved tag (for history / fallbacks)."""

    emotion: str
    visible_text: str
    raw_text: str
    portrait_sequence: tuple[str, ...] = ()


def parse_emotion(
    raw_text: str, supported_emotions: set[str], default_emotion: str
) -> EmotionParseResult:
    """Strip emotion tags from visible text; build ordered portrait keys.

    Accepted forms:

    - ``[emotion:key]``, ``[emotion: key]``, ``[ Emotion : key ]`` (key must match
      ``[a-zA-Z0-9_-]+``; unknown keys fall back to ``default_emotion`` but the tag
      is still removed).
    - ``[key]`` only when ``key`` is a configured emotion (case-insensitive); unknown
      bracketed words are left unchanged so incidental ``[note]`` text is preserved.

    Consecutive duplicate tags (after resolution) are collapsed so the UI does not
    no-op switch the same frame repeatedly.
    """
    supported = set(supported_emotions)

    long_events: list[tuple[int, int, str]] = []
    for m in EMOTION_TAG_LONG.finditer(raw_text):
        resolved = _resolve_long(m.group(1), supported, default_emotion)
        long_events.append((m.start(), m.end(), resolved))

    long_spans = [(s, e) for s, e, _ in long_events]

    short_events: list[tuple[int, int, str]] = []
    for m in EMOTION_TAG_SHORT.finditer(raw_text):
        if any(_intervals_overlap(m.start(), m.end(), ls, le) for ls, le in long_spans):
            continue
        resolved = _resolve_if_supported(m.group(1), supported)
        if resolved is not None:
            short_events.append((m.start(), m.end(), resolved))

    all_events = sorted(long_events + short_events, key=lambda x: x[0])

    resolved_keys: list[str] = []
    for _, _, r in all_events:
        resolved_keys.append(r)

    deduped: list[str] = []
    for e in resolved_keys:
        if not deduped or deduped[-1] != e:
            deduped.append(e)

    visible = raw_text
    for start, end, _ in sorted(all_events, key=lambda x: -x[0]):
        visible = visible[:start] + visible[end:]

    visible = re.sub(r"\s+", " ", visible).strip()

    if not deduped:
        return EmotionParseResult(
            emotion=default_emotion,
            visible_text=visible,
            raw_text=raw_text,
            portrait_sequence=(),
        )

    return EmotionParseResult(
        emotion=deduped[-1],
        visible_text=visible,
        raw_text=raw_text,
        portrait_sequence=tuple(deduped),
    )
