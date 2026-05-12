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
- `tts.endpoint`, `tts.voice`, `tts.format`: generic HTTP TTS (`tts.provider: http_simple`, default), or GPT-SoVITS (`tts.provider: gptsovits_api_v2` with `tts.gptsovits_api_v2`). Use **`server_api: api_v2`** for `api_v2.py` (`POST /tts`, weight `GET`s), **`server_api: api_legacy`** for `api.py` (`GET /set_model`, `POST /`), or **`server_api: gradio_http`** for the **Gradio WebUI port** (uses `gradio_client` to call `/get_tts_wav`; optional `gradio_gpt_choice` / `gradio_sovits_choice` must match the **dropdown labels** in the UI, not `.ckpt` paths—custom checkpoints must be selected in the browser first). Typical Gradio port is **9872**; raw `api_v2.py` is often **9880** unless you pass `-p`.

The MVP expects assistant replies to start with one tag such as `[emotion:happy]`.

## Screen reactions (vision)

Optional **periodic screen reaction** loop: the app captures the primary display, encodes a **JPEG in memory only** (no screenshot files written by default), and calls the same OpenAI-compatible `POST …/chat/completions` endpoint as chat using `llm.base_url`, `llm.api_key`, and **`llm.model`**. Use a **vision-capable** model on that `base_url`; text-only models will error when an image is sent.

**Privacy:** frames are not saved to disk unless you add that yourself elsewhere. **Pause** without editing YAML: uncheck **Screen reactions** in the pet window (when `vision.enabled` is true in config). **Cost / tokens:** each cycle sends image + text to your provider—expect usage charges and larger token counts; tune `capture_interval_seconds`, `min_seconds_between_auto_replies`, and `max_auto_replies_per_hour` accordingly.

**`capture_mode`:** `full_screen` grabs the primary screen. `foreground_window` is **not implemented** yet: the first capture shows a **one-time** status that it falls back to full-screen capture, then behaves like `full_screen`.

### `vision` block (character YAML)

Optional `vision` object on the character file (see `VisionConfig` in `src/arcueid_pet/core/config.py`):

| Field | Role |
|--------|------|
| `enabled` | Master switch for the feature (default `false`). |
| `capture_interval_seconds` | Seconds between capture attempts (`> 0`, max 3600). |
| `capture_mode` | `full_screen` or `foreground_window` (latter falls back; see above). |
| `max_edge_px` | Longest image edge after downscale before JPEG (256–4096). |
| `jpeg_quality` | JPEG quality (40–95). |
| `min_seconds_between_auto_replies` | Minimum gap between auto-replies after a digest passes policy. |
| `max_auto_replies_per_hour` | Hard cap on auto-replies per rolling hour (1–120). |
| `scene_system_prompt` | System message for the vision describe request. |
| `digest_max_chars` | Max characters kept from the model’s scene digest (80–2000). |

Example:

```yaml
vision:
  enabled: true
  capture_interval_seconds: 60
  capture_mode: full_screen
  max_edge_px: 1024
  jpeg_quality: 80
  min_seconds_between_auto_replies: 90
  max_auto_replies_per_hour: 12
  scene_system_prompt: "Describe what is on screen briefly for a desktop pet."
  digest_max_chars: 500
```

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
- optional screen capture + vision model reactions (YAML `vision`; see **Screen reactions (vision)**)

Deferred:

- graphical settings center
- character package import/export
- ASR and microphone input
- MCP tools and browser automation
- foreground-window-only capture (YAML accepts `foreground_window` but currently falls back to full screen)
- Live2D or 3D avatars
