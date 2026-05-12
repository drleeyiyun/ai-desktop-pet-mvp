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
