# AI Desktop Pet MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first independent Python/PySide AI desktop pet MVP with OpenAI-compatible chat, emotion-tag portrait switching, HTTP TTS request handling, and testable non-UI core logic.

**Architecture:** The app is a modular monolith. `arcueid_pet.core` owns conversation behavior, emotion parsing, portrait selection, and adapter ports; `arcueid_pet.adapters` owns HTTP LLM/TTS clients; `arcueid_pet.ui` owns PySide widgets and translates user actions into core calls. Tests use fake adapters and HTTP mock transports so they do not require real LLM keys, a TTS server, microphone access, or internet access.

**Tech Stack:** Python 3.11+, uv, PySide6, httpx, pydantic, PyYAML, pytest, pytest-qt, pytest-httpx.

---

## Scope

Implement Phase 1 only from `docs/superpowers/specs/2026-05-11-ai-desktop-pet-design.md`:

- local config files
- PySide portrait and chat UI
- OpenAI-compatible LLM adapter
- emotion tag parser
- static PNG portrait switching
- HTTP TTS adapter and playback queue

Do not implement graphical settings, plugins, ASR, MCP, browser automation, visual input, Live2D, image generation, or long-term memory in this plan.

## File Structure

Create this structure:

```text
pyproject.toml
README.md
configs/characters/nanami.yaml
src/arcueid_pet/__init__.py
src/arcueid_pet/__main__.py
src/arcueid_pet/adapters/__init__.py
src/arcueid_pet/adapters/http_tts.py
src/arcueid_pet/adapters/openai_chat.py
src/arcueid_pet/core/__init__.py
src/arcueid_pet/core/config.py
src/arcueid_pet/core/conversation.py
src/arcueid_pet/core/emotion.py
src/arcueid_pet/core/ports.py
src/arcueid_pet/core/portrait.py
src/arcueid_pet/ui/__init__.py
src/arcueid_pet/ui/app.py
src/arcueid_pet/ui/main_window.py
src/arcueid_pet/ui/qt_audio.py
tests/conftest.py
tests/test_project_import.py
tests/core/test_config.py
tests/core/test_conversation.py
tests/core/test_emotion.py
tests/core/test_portrait.py
tests/adapters/test_http_tts.py
tests/adapters/test_openai_chat.py
tests/ui/test_main_window.py
```

Responsibility map:

- `core/config.py`: typed config models and YAML loader.
- `core/emotion.py`: emotion tag extraction and visible text cleanup.
- `core/portrait.py`: emotion-to-static-PNG resolution.
- `core/ports.py`: adapter protocols shared by core, adapters, and tests.
- `core/conversation.py`: conversation history, LLM request orchestration, TTS queue trigger.
- `adapters/openai_chat.py`: OpenAI-compatible chat completions client.
- `adapters/http_tts.py`: HTTP TTS client that returns audio bytes.
- `ui/main_window.py`: PySide portrait window, chat panel, and status display.
- `ui/qt_audio.py`: minimal Qt audio playback adapter.
- `ui/app.py` and `__main__.py`: application bootstrap.

## Task 1: Project Skeleton

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `src/arcueid_pet/__init__.py`
- Create: `src/arcueid_pet/__main__.py`
- Create: `src/arcueid_pet/core/__init__.py`
- Create: `src/arcueid_pet/adapters/__init__.py`
- Create: `src/arcueid_pet/ui/__init__.py`
- Create: `tests/conftest.py`
- Create: `tests/test_project_import.py`

- [ ] **Step 1: Write the failing import test**

Create `tests/test_project_import.py`:

```python
def test_package_imports() -> None:
    import arcueid_pet

    assert arcueid_pet.__version__ == "0.1.0"
```

- [ ] **Step 2: Run the import test to verify it fails**

Run: `uv run pytest tests/test_project_import.py -q`

Expected: command fails because the project package and uv environment are not created yet.

- [ ] **Step 3: Create project metadata**

Create `pyproject.toml`:

```toml
[project]
name = "arcueid-pet"
version = "0.1.0"
description = "A Python/PySide AI desktop pet MVP."
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "httpx>=0.27",
    "pydantic>=2.7",
    "PySide6>=6.7",
    "PyYAML>=6.0",
]

[project.scripts]
arcueid-pet = "arcueid_pet.__main__:main"

[dependency-groups]
dev = [
    "pytest>=8.2",
    "pytest-httpx>=0.30",
    "pytest-qt>=4.4",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

Create `README.md`:

````markdown
# Arcueid Pet

Arcueid Pet is a Python/PySide AI desktop pet MVP. Phase 1 supports local character config, OpenAI-compatible text chat, emotion-tag portrait switching, and HTTP TTS audio generation.

## Development

```bash
uv sync --dev
uv run pytest
uv run arcueid-pet --character configs/characters/nanami.yaml
```
````

- [ ] **Step 4: Create minimal package files**

Create `src/arcueid_pet/__init__.py`:

```python
__version__ = "0.1.0"
```

Create `src/arcueid_pet/__main__.py`:

```python
from arcueid_pet.ui.app import run_app


def main() -> int:
    return run_app()


if __name__ == "__main__":
    raise SystemExit(main())
```

Create `src/arcueid_pet/core/__init__.py`:

```python
"""Core application behavior for Arcueid Pet."""
```

Create `src/arcueid_pet/adapters/__init__.py`:

```python
"""External service adapters for Arcueid Pet."""
```

Create `src/arcueid_pet/ui/__init__.py`:

```python
"""PySide user interface for Arcueid Pet."""
```

Create `tests/conftest.py`:

```python
from pathlib import Path

import pytest


@pytest.fixture
def fixture_root() -> Path:
    return Path(__file__).parent / "fixtures"
```

- [ ] **Step 5: Add temporary app bootstrap**

Create `src/arcueid_pet/ui/app.py`:

```python
def run_app() -> int:
    print("Arcueid Pet UI is not implemented yet.")
    return 0
```

- [ ] **Step 6: Run the import test to verify it passes**

Run: `uv run pytest tests/test_project_import.py -q`

Expected: `1 passed`.

- [ ] **Step 7: Commit**

```bash
git add pyproject.toml README.md src tests
git commit -m "chore: scaffold Python desktop pet project"
```

## Task 2: Character Config Models

**Files:**
- Create: `src/arcueid_pet/core/config.py`
- Create: `configs/characters/nanami.yaml`
- Create: `tests/core/test_config.py`

- [ ] **Step 1: Write failing config tests**

Create `tests/core/test_config.py`:

```python
from pathlib import Path

import pytest
from pydantic import ValidationError

from arcueid_pet.core.config import CharacterConfig, load_character_config


def test_loads_valid_character_config(tmp_path: Path) -> None:
    config_path = tmp_path / "character.yaml"
    config_path.write_text(
        """
id: nanami_local
display_name: Nanami
system_prompt: You are Nanami.
default_emotion: neutral
emotions:
  - neutral
  - happy
portraits:
  neutral: assets/characters/nanami/neutral.png
  happy: assets/characters/nanami/happy.png
tts:
  endpoint: http://127.0.0.1:9880/tts
  voice: nanami
  format: wav
llm:
  base_url: https://api.example.com/v1
  api_key: test-key
  model: test-model
""".strip(),
        encoding="utf-8",
    )

    config = load_character_config(config_path)

    assert config.id == "nanami_local"
    assert config.display_name == "Nanami"
    assert config.default_emotion == "neutral"
    assert config.tts.endpoint == "http://127.0.0.1:9880/tts"
    assert config.llm.model == "test-model"


def test_rejects_default_emotion_missing_from_emotions() -> None:
    with pytest.raises(ValidationError, match="default_emotion"):
        CharacterConfig.model_validate(
            {
                "id": "bad",
                "display_name": "Bad",
                "system_prompt": "Bad.",
                "default_emotion": "angry",
                "emotions": ["neutral"],
                "portraits": {"neutral": "neutral.png"},
                "tts": {
                    "endpoint": "http://127.0.0.1:9880/tts",
                    "voice": "bad",
                    "format": "wav",
                },
                "llm": {
                    "base_url": "https://api.example.com/v1",
                    "api_key": "test-key",
                    "model": "test-model",
                },
            }
        )


def test_rejects_missing_default_portrait() -> None:
    with pytest.raises(ValidationError, match="default emotion portrait"):
        CharacterConfig.model_validate(
            {
                "id": "bad",
                "display_name": "Bad",
                "system_prompt": "Bad.",
                "default_emotion": "neutral",
                "emotions": ["neutral"],
                "portraits": {},
                "tts": {
                    "endpoint": "http://127.0.0.1:9880/tts",
                    "voice": "bad",
                    "format": "wav",
                },
                "llm": {
                    "base_url": "https://api.example.com/v1",
                    "api_key": "test-key",
                    "model": "test-model",
                },
            }
        )
```

- [ ] **Step 2: Run config tests to verify they fail**

Run: `uv run pytest tests/core/test_config.py -q`

Expected: import or validation failures because `core/config.py` does not exist yet.

- [ ] **Step 3: Implement config models**

Create `src/arcueid_pet/core/config.py`:

```python
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, HttpUrl, TypeAdapter, field_validator, model_validator


class LLMConfig(BaseModel):
    base_url: str
    api_key: str
    model: str
    timeout_seconds: float = Field(default=30.0, gt=0)


class TTSConfig(BaseModel):
    endpoint: str
    voice: str
    format: Literal["wav", "mp3"] = "wav"
    timeout_seconds: float = Field(default=30.0, gt=0)

    @field_validator("endpoint")
    @classmethod
    def endpoint_must_be_url(cls, value: str) -> str:
        TypeAdapter(HttpUrl).validate_python(value)
        return value


class CharacterConfig(BaseModel):
    id: str
    display_name: str
    system_prompt: str
    default_emotion: str
    emotions: list[str]
    portraits: dict[str, str]
    tts: TTSConfig
    llm: LLMConfig

    @model_validator(mode="after")
    def validate_emotions(self) -> "CharacterConfig":
        if self.default_emotion not in self.emotions:
            raise ValueError("default_emotion must appear in emotions")
        if self.default_emotion not in self.portraits:
            raise ValueError("default emotion portrait must be configured")
        missing_portraits = [emotion for emotion in self.emotions if emotion not in self.portraits]
        if missing_portraits:
            missing = ", ".join(missing_portraits)
            raise ValueError(f"portrait mapping missing for emotions: {missing}")
        return self


def load_character_config(path: Path) -> CharacterConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return CharacterConfig.model_validate(raw)
```

- [ ] **Step 4: Add sample character config**

Create `configs/characters/nanami.yaml`:

```yaml
id: nanami_local
display_name: Nanami
system_prompt: >
  You are Nanami, a warm desktop companion. Start each assistant reply with
  exactly one emotion tag from this set: [emotion:neutral], [emotion:happy],
  [emotion:sad], [emotion:surprised]. Then write the visible reply text.
default_emotion: neutral
emotions:
  - neutral
  - happy
  - sad
  - surprised
portraits:
  neutral: assets/characters/nanami/neutral.png
  happy: assets/characters/nanami/happy.png
  sad: assets/characters/nanami/sad.png
  surprised: assets/characters/nanami/surprised.png
tts:
  endpoint: http://127.0.0.1:9880/tts
  voice: nanami
  format: wav
llm:
  base_url: https://api.openai.com/v1
  api_key: replace-with-local-key
  model: gpt-4o-mini
```

- [ ] **Step 5: Run config tests**

Run: `uv run pytest tests/core/test_config.py -q`

Expected: `3 passed`.

- [ ] **Step 6: Commit**

```bash
git add configs src/arcueid_pet/core/config.py tests/core/test_config.py
git commit -m "feat: add character config model"
```

## Task 3: Emotion Parsing And Portrait Resolution

**Files:**
- Create: `src/arcueid_pet/core/emotion.py`
- Create: `src/arcueid_pet/core/portrait.py`
- Create: `tests/core/test_emotion.py`
- Create: `tests/core/test_portrait.py`

- [ ] **Step 1: Write failing emotion tests**

Create `tests/core/test_emotion.py`:

```python
from arcueid_pet.core.emotion import parse_emotion


def test_extracts_supported_emotion_and_visible_text() -> None:
    result = parse_emotion("[emotion:happy] Hello there!", {"neutral", "happy"}, "neutral")

    assert result.emotion == "happy"
    assert result.visible_text == "Hello there!"


def test_falls_back_when_tag_is_missing() -> None:
    result = parse_emotion("Hello there!", {"neutral", "happy"}, "neutral")

    assert result.emotion == "neutral"
    assert result.visible_text == "Hello there!"


def test_falls_back_and_removes_unsupported_tag() -> None:
    result = parse_emotion("[emotion:angry] Hello there!", {"neutral", "happy"}, "neutral")

    assert result.emotion == "neutral"
    assert result.visible_text == "Hello there!"
```

- [ ] **Step 2: Write failing portrait tests**

Create `tests/core/test_portrait.py`:

```python
from pathlib import Path

from arcueid_pet.core.portrait import resolve_portrait_path


def test_resolves_requested_emotion() -> None:
    portraits = {
        "neutral": "assets/nanami/neutral.png",
        "happy": "assets/nanami/happy.png",
    }

    path = resolve_portrait_path("happy", "neutral", portraits, Path("/app"))

    assert path == Path("/app/assets/nanami/happy.png")


def test_falls_back_to_default_emotion() -> None:
    portraits = {
        "neutral": "assets/nanami/neutral.png",
    }

    path = resolve_portrait_path("sad", "neutral", portraits, Path("/app"))

    assert path == Path("/app/assets/nanami/neutral.png")
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/core/test_emotion.py tests/core/test_portrait.py -q`

Expected: import failures because the modules do not exist yet.

- [ ] **Step 4: Implement emotion parser**

Create `src/arcueid_pet/core/emotion.py`:

```python
from dataclasses import dataclass
import re


EMOTION_TAG_RE = re.compile(r"^\s*\[emotion:(?P<emotion>[a-zA-Z0-9_-]+)\]\s*")


@dataclass(frozen=True)
class EmotionParseResult:
    emotion: str
    visible_text: str
    raw_text: str


def parse_emotion(raw_text: str, supported_emotions: set[str], default_emotion: str) -> EmotionParseResult:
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
```

- [ ] **Step 5: Implement portrait resolver**

Create `src/arcueid_pet/core/portrait.py`:

```python
from pathlib import Path


def resolve_portrait_path(
    emotion: str,
    default_emotion: str,
    portraits: dict[str, str],
    project_root: Path,
) -> Path:
    portrait = portraits.get(emotion) or portraits[default_emotion]
    return project_root / portrait
```

- [ ] **Step 6: Run tests**

Run: `uv run pytest tests/core/test_emotion.py tests/core/test_portrait.py -q`

Expected: `5 passed`.

- [ ] **Step 7: Commit**

```bash
git add src/arcueid_pet/core/emotion.py src/arcueid_pet/core/portrait.py tests/core/test_emotion.py tests/core/test_portrait.py
git commit -m "feat: parse emotion tags and resolve portraits"
```

## Task 4: Conversation Core

**Files:**
- Create: `src/arcueid_pet/core/ports.py`
- Create: `src/arcueid_pet/core/conversation.py`
- Create: `tests/core/test_conversation.py`

- [ ] **Step 1: Write failing conversation tests**

Create `tests/core/test_conversation.py`:

```python
from dataclasses import dataclass

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.core.conversation import ConversationService
from arcueid_pet.core.ports import ChatMessage, LLMPort


@dataclass
class FakeLLM:
    response: str
    received_messages: list[ChatMessage] | None = None

    def complete(self, messages: list[ChatMessage]) -> str:
        self.received_messages = messages
        return self.response


@dataclass
class FakeTTS:
    received_text: str | None = None

    def synthesize(self, text: str) -> bytes:
        self.received_text = text
        return b"audio-bytes"


def make_config() -> CharacterConfig:
    return CharacterConfig.model_validate(
        {
            "id": "nanami_local",
            "display_name": "Nanami",
            "system_prompt": "You are Nanami.",
            "default_emotion": "neutral",
            "emotions": ["neutral", "happy"],
            "portraits": {
                "neutral": "assets/characters/nanami/neutral.png",
                "happy": "assets/characters/nanami/happy.png",
            },
            "tts": {
                "endpoint": "http://127.0.0.1:9880/tts",
                "voice": "nanami",
                "format": "wav",
            },
            "llm": {
                "base_url": "https://api.example.com/v1",
                "api_key": "test-key",
                "model": "test-model",
            },
        }
    )


def test_sends_user_message_to_llm_and_queues_tts() -> None:
    llm = FakeLLM("[emotion:happy] Nice to see you.")
    tts = FakeTTS()
    service = ConversationService(make_config(), llm, tts)

    result = service.send_user_message("Hello")

    assert result.assistant_text == "Nice to see you."
    assert result.emotion == "happy"
    assert result.audio == b"audio-bytes"
    assert tts.received_text == "Nice to see you."
    assert llm.received_messages is not None
    assert llm.received_messages[0].role == "system"
    assert llm.received_messages[-1].content == "Hello"


def test_llm_failure_does_not_append_assistant_message() -> None:
    class BrokenLLM:
        def complete(self, messages: list[ChatMessage]) -> str:
            raise RuntimeError("network down")

    service = ConversationService(make_config(), BrokenLLM(), FakeTTS())

    result = service.send_user_message("Hello")

    assert result.assistant_text == ""
    assert result.error == "LLM request failed: network down"
    assert [message.role for message in service.history] == ["user"]
```

- [ ] **Step 2: Run conversation tests to verify they fail**

Run: `uv run pytest tests/core/test_conversation.py -q`

Expected: import failures because `ports.py` and `conversation.py` do not exist yet.

- [ ] **Step 3: Implement adapter ports**

Create `src/arcueid_pet/core/ports.py`:

```python
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str


class LLMPort(Protocol):
    def complete(self, messages: list[ChatMessage]) -> str:
        raise NotImplementedError


class TTSPort(Protocol):
    def synthesize(self, text: str) -> bytes:
        raise NotImplementedError
```

- [ ] **Step 4: Implement conversation service**

Create `src/arcueid_pet/core/conversation.py`:

```python
from dataclasses import dataclass, field

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.core.emotion import parse_emotion
from arcueid_pet.core.ports import ChatMessage, LLMPort, TTSPort


@dataclass(frozen=True)
class ConversationResult:
    assistant_text: str
    emotion: str
    audio: bytes | None = None
    error: str | None = None


@dataclass
class ConversationService:
    character: CharacterConfig
    llm: LLMPort
    tts: TTSPort
    history: list[ChatMessage] = field(default_factory=list)

    def send_user_message(self, text: str) -> ConversationResult:
        user_message = ChatMessage(role="user", content=text)
        self.history.append(user_message)
        llm_messages = [ChatMessage(role="system", content=self.character.system_prompt), *self.history]

        try:
            raw_response = self.llm.complete(llm_messages)
        except Exception as exc:
            return ConversationResult(
                assistant_text="",
                emotion=self.character.default_emotion,
                error=f"LLM request failed: {exc}",
            )

        parsed = parse_emotion(
            raw_response,
            supported_emotions=set(self.character.emotions),
            default_emotion=self.character.default_emotion,
        )
        assistant_message = ChatMessage(role="assistant", content=parsed.visible_text)
        self.history.append(assistant_message)

        try:
            audio = self.tts.synthesize(parsed.visible_text)
        except Exception as exc:
            return ConversationResult(
                assistant_text=parsed.visible_text,
                emotion=parsed.emotion,
                audio=None,
                error=f"TTS request failed: {exc}",
            )

        return ConversationResult(
            assistant_text=parsed.visible_text,
            emotion=parsed.emotion,
            audio=audio,
        )
```

- [ ] **Step 5: Run conversation tests**

Run: `uv run pytest tests/core/test_conversation.py -q`

Expected: `2 passed`.

- [ ] **Step 6: Commit**

```bash
git add src/arcueid_pet/core/ports.py src/arcueid_pet/core/conversation.py tests/core/test_conversation.py
git commit -m "feat: add conversation core"
```

## Task 5: OpenAI-Compatible LLM Adapter

**Files:**
- Create: `src/arcueid_pet/adapters/openai_chat.py`
- Create: `tests/adapters/test_openai_chat.py`

- [ ] **Step 1: Write failing adapter tests**

Create `tests/adapters/test_openai_chat.py`:

```python
import json

import httpx

from arcueid_pet.adapters.openai_chat import OpenAIChatAdapter
from arcueid_pet.core.config import LLMConfig
from arcueid_pet.core.ports import ChatMessage


def test_posts_openai_compatible_chat_request() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": "[emotion:happy] Hello."}},
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    adapter = OpenAIChatAdapter(
        LLMConfig(base_url="https://api.example.com/v1", api_key="test-key", model="test-model"),
        client=client,
    )

    result = adapter.complete([ChatMessage(role="user", content="Hi")])

    assert result == "[emotion:happy] Hello."
    assert requests[0].url == httpx.URL("https://api.example.com/v1/chat/completions")
    assert requests[0].headers["authorization"] == "Bearer test-key"
    body = json.loads(requests[0].content)
    assert body["model"] == "test-model"
    assert body["messages"] == [{"role": "user", "content": "Hi"}]
```

- [ ] **Step 2: Run adapter tests to verify they fail**

Run: `uv run pytest tests/adapters/test_openai_chat.py -q`

Expected: import failure because `openai_chat.py` does not exist yet.

- [ ] **Step 3: Implement OpenAI-compatible adapter**

Create `src/arcueid_pet/adapters/openai_chat.py`:

```python
import json

import httpx

from arcueid_pet.core.config import LLMConfig
from arcueid_pet.core.ports import ChatMessage, LLMPort


class OpenAIChatAdapter(LLMPort):
    def __init__(self, config: LLMConfig, client: httpx.Client | None = None) -> None:
        self._config = config
        self._client = client or httpx.Client(timeout=config.timeout_seconds)

    def complete(self, messages: list[ChatMessage]) -> str:
        url = self._config.base_url.rstrip("/") + "/chat/completions"
        response = self._client.post(
            url,
            headers={"Authorization": f"Bearer {self._config.api_key}"},
            json={
                "model": self._config.model,
                "messages": [{"role": message.role, "content": message.content} for message in messages],
            },
        )
        response.raise_for_status()
        payload = response.json()
        return str(payload["choices"][0]["message"]["content"])
```

- [ ] **Step 4: Run OpenAI adapter tests**

Run: `uv run pytest tests/adapters/test_openai_chat.py -q`

Expected: `1 passed`.

- [ ] **Step 5: Commit**

```bash
git add src/arcueid_pet/adapters/openai_chat.py tests/adapters/test_openai_chat.py
git commit -m "feat: add OpenAI-compatible chat adapter"
```

## Task 6: HTTP TTS Adapter And Audio Port

**Files:**
- Create: `src/arcueid_pet/adapters/http_tts.py`
- Modify: `src/arcueid_pet/core/ports.py`
- Create: `tests/adapters/test_http_tts.py`

- [ ] **Step 1: Write failing HTTP TTS tests**

Create `tests/adapters/test_http_tts.py`:

```python
import httpx

from arcueid_pet.adapters.http_tts import HttpTTSAdapter
from arcueid_pet.core.config import TTSConfig


def test_posts_tts_request_and_returns_audio_bytes() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, content=b"wav-bytes", headers={"content-type": "audio/wav"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    adapter = HttpTTSAdapter(
        TTSConfig(endpoint="http://127.0.0.1:9880/tts", voice="nanami", format="wav"),
        client=client,
    )

    result = adapter.synthesize("Hello.")

    assert result == b"wav-bytes"
    assert requests[0].url == httpx.URL("http://127.0.0.1:9880/tts")
    body = json.loads(requests[0].content)
    assert body == {"text": "Hello.", "voice": "nanami", "format": "wav"}
```

- [ ] **Step 2: Run HTTP TTS tests to verify they fail**

Run: `uv run pytest tests/adapters/test_http_tts.py -q`

Expected: import failure because `http_tts.py` does not exist yet.

- [ ] **Step 3: Implement HTTP TTS adapter**

Create `src/arcueid_pet/adapters/http_tts.py`:

```python
import httpx

from arcueid_pet.core.config import TTSConfig
from arcueid_pet.core.ports import TTSPort


class HttpTTSAdapter(TTSPort):
    def __init__(self, config: TTSConfig, client: httpx.Client | None = None) -> None:
        self._config = config
        self._client = client or httpx.Client(timeout=config.timeout_seconds)

    def synthesize(self, text: str) -> bytes:
        response = self._client.post(
            self._config.endpoint,
            json={
                "text": text,
                "voice": self._config.voice,
                "format": self._config.format,
            },
        )
        response.raise_for_status()
        return response.content
```

- [ ] **Step 4: Run HTTP TTS tests**

Run: `uv run pytest tests/adapters/test_http_tts.py -q`

Expected: `1 passed`.

- [ ] **Step 5: Commit**

```bash
git add src/arcueid_pet/adapters/http_tts.py tests/adapters/test_http_tts.py
git commit -m "feat: add HTTP TTS adapter"
```

## Task 7: PySide UI And Audio Playback

**Files:**
- Replace: `src/arcueid_pet/ui/app.py`
- Create: `src/arcueid_pet/ui/main_window.py`
- Create: `src/arcueid_pet/ui/qt_audio.py`
- Create: `tests/ui/test_main_window.py`

- [ ] **Step 1: Write failing UI smoke test**

Create `tests/ui/test_main_window.py`:

```python
from pathlib import Path

from PySide6.QtCore import Qt

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.ui.main_window import MainWindow


def make_config() -> CharacterConfig:
    return CharacterConfig.model_validate(
        {
            "id": "nanami_local",
            "display_name": "Nanami",
            "system_prompt": "You are Nanami.",
            "default_emotion": "neutral",
            "emotions": ["neutral", "happy"],
            "portraits": {
                "neutral": "assets/characters/nanami/neutral.png",
                "happy": "assets/characters/nanami/happy.png",
            },
            "tts": {
                "endpoint": "http://127.0.0.1:9880/tts",
                "voice": "nanami",
                "format": "wav",
            },
            "llm": {
                "base_url": "https://api.example.com/v1",
                "api_key": "test-key",
                "model": "test-model",
            },
        }
    )


class FakeService:
    def send_user_message(self, text: str):
        class Result:
            assistant_text = "Nice to see you."
            emotion = "happy"
            audio = b"audio-bytes"
            error = None

        return Result()


class FakeAudio:
    played: bytes | None = None

    def play(self, audio: bytes) -> None:
        self.played = audio


def test_main_window_sends_message_and_displays_reply(qtbot) -> None:
    audio = FakeAudio()
    window = MainWindow(make_config(), FakeService(), audio, project_root=Path("/app"))
    qtbot.addWidget(window)

    window.input_box.setText("Hello")
    qtbot.mouseClick(window.send_button, Qt.MouseButton.LeftButton)

    assert "Hello" in window.chat_log.toPlainText()
    assert "Nice to see you." in window.chat_log.toPlainText()
    assert audio.played == b"audio-bytes"
```

- [ ] **Step 2: Run UI test to verify it fails**

Run: `uv run pytest tests/ui/test_main_window.py -q`

Expected: import failure because `main_window.py` does not exist yet.

- [ ] **Step 3: Implement Qt audio adapter**

Create `src/arcueid_pet/ui/qt_audio.py`:

```python
from pathlib import Path
import tempfile

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer


class QtAudioPlayer:
    def __init__(self) -> None:
        self._player = QMediaPlayer()
        self._audio_output = QAudioOutput()
        self._player.setAudioOutput(self._audio_output)
        self._temp_files: list[Path] = []

    def play(self, audio: bytes) -> None:
        handle = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
        handle.write(audio)
        handle.close()
        path = Path(handle.name)
        self._temp_files.append(path)
        self._player.setSource(QUrl.fromLocalFile(str(path)))
        self._player.play()
```

- [ ] **Step 4: Implement main window**

Create `src/arcueid_pet/ui/main_window.py`:

```python
from pathlib import Path
from typing import Protocol

from PySide6.QtWidgets import (
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.core.portrait import resolve_portrait_path


class ConversationLike(Protocol):
    def send_user_message(self, text: str):
        raise NotImplementedError


class AudioLike(Protocol):
    def play(self, audio: bytes) -> None:
        raise NotImplementedError


class MainWindow(QMainWindow):
    def __init__(
        self,
        character: CharacterConfig,
        conversation: ConversationLike,
        audio_player: AudioLike,
        project_root: Path,
    ) -> None:
        super().__init__()
        self.character = character
        self.conversation = conversation
        self.audio_player = audio_player
        self.project_root = project_root

        self.setWindowTitle(f"Arcueid Pet - {character.display_name}")

        self.portrait_label = QLabel()
        self.portrait_label.setText(str(self._portrait_path(character.default_emotion)))

        self.chat_log = QTextEdit()
        self.chat_log.setReadOnly(True)

        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("Say something...")

        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self._send_message)

        layout = QVBoxLayout()
        layout.addWidget(self.portrait_label)
        layout.addWidget(self.chat_log)
        layout.addWidget(self.input_box)
        layout.addWidget(self.send_button)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def _portrait_path(self, emotion: str) -> Path:
        return resolve_portrait_path(
            emotion,
            self.character.default_emotion,
            self.character.portraits,
            self.project_root,
        )

    def _send_message(self) -> None:
        text = self.input_box.text().strip()
        if not text:
            return
        self.input_box.clear()
        self.chat_log.append(f"You: {text}")

        result = self.conversation.send_user_message(text)
        if result.error:
            self.chat_log.append(f"Error: {result.error}")
            return

        self.portrait_label.setText(str(self._portrait_path(result.emotion)))
        self.chat_log.append(f"{self.character.display_name}: {result.assistant_text}")
        if result.audio:
            self.audio_player.play(result.audio)
```

- [ ] **Step 5: Implement application bootstrap**

Replace `src/arcueid_pet/ui/app.py`:

```python
from argparse import ArgumentParser
from pathlib import Path
import sys

from PySide6.QtWidgets import QApplication

from arcueid_pet.adapters.http_tts import HttpTTSAdapter
from arcueid_pet.adapters.openai_chat import OpenAIChatAdapter
from arcueid_pet.core.config import load_character_config
from arcueid_pet.core.conversation import ConversationService
from arcueid_pet.ui.main_window import MainWindow
from arcueid_pet.ui.qt_audio import QtAudioPlayer


def run_app(argv: list[str] | None = None) -> int:
    parser = ArgumentParser()
    parser.add_argument("--character", default="configs/characters/nanami.yaml")
    args = parser.parse_args(argv)

    project_root = Path.cwd()
    character = load_character_config(project_root / args.character)
    llm = OpenAIChatAdapter(character.llm)
    tts = HttpTTSAdapter(character.tts)
    conversation = ConversationService(character, llm, tts)

    app = QApplication(sys.argv if argv is None else ["arcueid-pet", *argv])
    window = MainWindow(character, conversation, QtAudioPlayer(), project_root)
    window.show()
    return app.exec()
```

- [ ] **Step 6: Run UI test**

Run: `uv run pytest tests/ui/test_main_window.py -q`

Expected: `1 passed`.

- [ ] **Step 7: Commit**

```bash
git add src/arcueid_pet/ui tests/ui/test_main_window.py
git commit -m "feat: add PySide chat window"
```

## Task 8: Full Verification And Documentation Pass

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Update README with configuration and run instructions**

Replace `README.md`:

````markdown
# Arcueid Pet

Arcueid Pet is a Python/PySide AI desktop pet MVP. Phase 1 supports local character config, OpenAI-compatible text chat, emotion-tag portrait switching, and HTTP TTS audio generation.

## Setup

```bash
uv sync --dev
```

## Configure A Character

Edit `configs/characters/nanami.yaml`.

Required fields:

- `system_prompt`: character persona and emotion-tag instruction
- `portraits`: one static PNG path per configured emotion
- `llm.base_url`, `llm.api_key`, `llm.model`: OpenAI-compatible LLM settings
- `tts.endpoint`, `tts.voice`, `tts.format`: HTTP TTS settings

The MVP expects assistant replies to start with one tag such as `[emotion:happy]`.

## Run

```bash
uv run arcueid-pet --character configs/characters/nanami.yaml
```

## Test

```bash
uv run pytest
```

## Phase 1 Scope

Included:

- local YAML character configuration
- PySide portrait and chat UI
- OpenAI-compatible LLM adapter
- emotion tag parser
- static PNG portrait switching
- HTTP TTS adapter and playback

Deferred:

- graphical settings center
- character package import/export
- ASR and microphone input
- MCP tools and browser automation
- visual input
- Live2D or 3D avatars
````

- [ ] **Step 2: Run all tests**

Run: `uv run pytest -q`

Expected: all tests pass.

- [ ] **Step 3: Run package entrypoint smoke check**

Run: `uv run python -m arcueid_pet --help`

Expected: argparse help text includes `--character`.

- [ ] **Step 4: Check git status**

Run: `git status --short`

Expected: only the README change is shown before the final commit.

- [ ] **Step 5: Commit**

```bash
git add README.md
git commit -m "docs: document desktop pet MVP usage"
```

## Self-Review Checklist

- Spec coverage: every Phase 1 requirement maps to at least one task.
- No out-of-scope features are included in tasks.
- Tests avoid real API keys, running TTS servers, microphone access, and internet access.
- Adapter names are consistent: `LLMPort`, `TTSPort`, `OpenAIChatAdapter`, `HttpTTSAdapter`.
- Config names are consistent: `CharacterConfig`, `LLMConfig`, `TTSConfig`.
- The implementation path preserves extension points for ASR, MCP, browser self-checking, visual input, and long-term memory without implementing them in Phase 1.

