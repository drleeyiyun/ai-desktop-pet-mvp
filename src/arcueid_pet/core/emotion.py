from dataclasses import dataclass
import re


EMOTION_TAG_RE = re.compile(r"^\s*\[emotion:(?P<emotion>[a-zA-Z0-9_-]+)\]\s*")


@dataclass(frozen=True)
class EmotionParseResult:
    emotion: str
    visible_text: str
    raw_text: str


def parse_emotion(
    raw_text: str, supported_emotions: set[str], default_emotion: str
) -> EmotionParseResult:
    match = EMOTION_TAG_RE.match(raw_text)
    if match is None:
        return EmotionParseResult(
            emotion=default_emotion,
            visible_text=raw_text.strip(),
            raw_text=raw_text,
        )

    requested_emotion = match.group("emotion")
    visible_text = raw_text[match.end() :].strip()
    emotion = requested_emotion if requested_emotion in supported_emotions else default_emotion
    return EmotionParseResult(emotion=emotion, visible_text=visible_text, raw_text=raw_text)
