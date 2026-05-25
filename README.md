# Arcueid Pet

**中文说明：** [README.zh-CN.md](README.zh-CN.md)

Arcueid Pet is a Python/PySide AI desktop pet MVP. Phase 1 supports local character config, OpenAI-compatible text chat (optional **MCP tool loop**), emotion-tag portrait switching, and HTTP TTS audio generation.

## Setup

On Windows, double-click **`install.bat`** once (requires `uv` on your PATH), or:

```bash
uv sync --dev
```

## Configure A Character

Edit `configs/characters/nanami.yaml`.

Required fields:

- `system_prompt`: character persona and emotion-tag instruction
- `portraits`: one static PNG path per configured emotion (or extra poses; each key must appear in `emotions` and `portraits`)
- optional `portrait_switch_delay_ms` (50–15000, default 550): gap between portrait frames when the model emits several `[emotion:…]` tags in one reply
- `llm.base_url`, `llm.api_key`, `llm.model`: OpenAI-compatible LLM settings for **chat** (Send box). Use the API host only (e.g. `https://api.deepseek.com` or `https://dashscope.aliyuncs.com/compatible-mode/v1`); you may also paste a full `…/chat/completions` URL—either form works.
- `tts.endpoint`, `tts.voice`, `tts.format`: generic HTTP TTS (`tts.provider: http_simple`, default), or GPT-SoVITS (`tts.provider: gptsovits_api_v2` with `tts.gptsovits_api_v2`). Use **`server_api: api_v2`** for `api_v2.py` (`POST /tts`, weight `GET`s), **`server_api: api_legacy`** for `api.py` (`GET /set_model`, `POST /`), or **`server_api: gradio_http`** for the **Gradio WebUI port** (uses `gradio_client` to call `/get_tts_wav`; optional `gradio_gpt_choice` / `gradio_sovits_choice` must match the **dropdown labels** in the UI, not `.ckpt` paths—custom checkpoints must be selected in the browser first). Typical Gradio port is **9872**; raw `api_v2.py` is often **9880** unless you pass `-p`.

The MVP expects assistant replies to use `[emotion:…]` tags. You may place **multiple** tags in one reply; each tag switches the portrait after a short delay (`portrait_switch_delay_ms` on the character, default 550 ms). Tags are stripped before chat/TTS; only keys listed under `emotions` / `portraits` resolve to art—add new keys (e.g. `happy_wave`) to both lists when you add files.

## Screen reactions (vision)

Optional **periodic screen reaction** loop: the app captures the primary display, encodes a **JPEG in memory only** (no screenshot files written by default), and calls an OpenAI-compatible `POST …/chat/completions` with **`image_url`** content. By default it uses the character’s top-level **`llm`**. Set optional **`vision.llm`** to use a **different** endpoint for screen describe only (e.g. keep **`llm`** on DeepSeek for chat and put **Alibaba DashScope** OpenAI-compatible `base_url` + a **Qwen-VL** `model` under **`vision.llm`** for screen reactions).

**DeepSeek:** `https://api.deepseek.com` models such as **`deepseek-v4-flash`** and **`deepseek-v4-pro`** are **text-only** on the chat API; sending a screen image returns **400**. Use top-level **`llm`** for DeepSeek chat and **`vision.llm`** for a vision-capable provider, or switch **`llm`** entirely.

**Privacy:** frames are not saved to disk unless you add that yourself elsewhere. **Pause** without editing YAML: uncheck **屏幕识别 (Screen reactions)** in the pet window (when `vision.enabled` is true in config). **Cost / tokens:** each cycle sends image + text to your provider—expect usage charges and larger token counts; tune `capture_interval_seconds`, `min_seconds_between_auto_replies`, and `max_auto_replies_per_hour` accordingly.

The pet window shows that toggle **only if** the character YAML contains a `vision:` object. You can ship `vision.enabled: false` so the row is visible but inactive until you flip it to `true` and restart.

**Chat vs vision LLM:** manual chat always uses **top-level `llm` only**. `vision.llm` is used **only** for the screen digest request, then the pet’s reply still goes through the same chat `ConversationService` (top-level `llm`). If errors mention DashScope on a message you typed, the **saved** character file still has DashScope under top-level `llm`, or the app was started from a different working directory / `--character` path than the file you edited—save the YAML and restart.

**`capture_mode`:** `full_screen` grabs one display (see `capture_screen_index`). `foreground_window` is **not implemented** yet: the first capture shows a **one-time** status that it falls back to full-screen capture, then behaves like `full_screen`.

If reactions always sound like your IDE or the pet window, the JPEG may be dominated by those windows on the **captured** monitor—try `capture_screen_index` for the monitor where the game/stream runs, or temporarily minimize the pet / widen the game to fill more of the frame.

### `vision` block (character YAML)

Optional `vision` object on the character file (see `VisionConfig` in `src/arcueid_pet/core/config.py`):

| Field | Role |
|--------|------|
| `enabled` | Master switch for the feature (default `false`). |
| `capture_interval_seconds` | Seconds between capture attempts (`> 0`, max 3600). |
| `capture_mode` | `full_screen` or `foreground_window` (latter falls back; see above). |
| `capture_screen_index` | Which monitor to capture: `0` = first entry in Qt’s screen list (often primary), `1` = second monitor, etc., clamped if out of range. Use when games or streams run on a non-primary display. |
| `max_edge_px` | Longest image edge after downscale before JPEG (256–4096). |
| `jpeg_quality` | JPEG quality (40–95). |
| `min_seconds_between_auto_replies` | Minimum gap between auto-replies after a digest passes policy. |
| `max_auto_replies_per_hour` | Hard cap on auto-replies per rolling hour (1–120). |
| `scene_system_prompt` | System message for the vision describe request. |
| `digest_max_chars` | Max characters kept from the model’s scene digest (80–2000). |
| `llm` | Optional nested `base_url` / `api_key` / `model` / `timeout_seconds` (same shape as top-level `llm`). When set, **only** the screen-describe request uses it; chat + TTS still use top-level `llm`. |

Example (chat on DeepSeek, screen on DashScope Qwen-VL):

```yaml
llm:
  base_url: https://api.deepseek.com
  api_key: ${YOUR_DEEPSEEK_KEY}
  model: deepseek-v4-flash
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
  llm:
    base_url: https://dashscope.aliyuncs.com/compatible-mode/v1
    api_key: ${YOUR_DASHSCOPE_KEY}
    model: qwen-vl-plus
```

Omit `vision.llm` to reuse top-level `llm` for both chat and screen describe (must be vision-capable if `vision.enabled` is true).

## MCP tools (optional)

When **`mcp.enabled`** is `true`, the pet starts **stdio MCP servers** from your character YAML, exposes their tools to the chat model (OpenAI-style `tools` / `tool_calls`), and runs a bounded tool loop before TTS. **Browser / search / fetch** behavior comes from **which MCP servers you configure** (for example fetch or browser automation servers distributed for MCP)—the pet does not bundle Chrome automation by itself.

**Security:** each server is a **subprocess running as your user**; only add commands you trust. **Provider support:** your `llm` endpoint must accept `tools` and `tool_calls` in the same way as OpenAI’s Chat Completions API; not every host supports this.

### `mcp` block (character YAML)

| Field | Role |
|--------|------|
| `enabled` | When `true`, starts servers and enables the tool loop for chat (including vision-driven auto-replies). |
| `max_tool_rounds` | Max assistant↔tool cycles per user message (1–64, default 8). |
| `servers` | List of `{ name, command, args, env? }`. `name` must match `^[a-zA-Z0-9_-]+$` and be unique; it is prefixed onto tool names (`name__toolname`) for OpenAI. |

Example (commented—adjust commands for your OS and trust model):

```yaml
# mcp:
#   enabled: true
#   max_tool_rounds: 8
#   servers:
#     - name: fetch
#       command: uvx
#       args: ["mcp-server-fetch"]   # example only; install/configure separately
#       env: {}
```

If MCP fails to start, the app still opens; a one-line error is appended to the chat log and chat continues **without** tools.

## Run

On Windows, after a one-time **`install.bat`**, double-click **`run.bat`** in the project root (the script `cd`s to its own folder). With no arguments, **`run.bat` prefers `configs/characters/arcueid.yaml` when that file exists**; otherwise it matches the app default (`nanami.yaml`). Pass flags through: `run.bat --character configs\characters\nanami.yaml`.

If **`uv run` works in a terminal but `run.bat` fails when double-clicked**, Explorer often inherits a different **PATH** than your shell profile provides. The batch file tries common `uv.exe` install locations; if it still fails, add the folder containing `uv.exe` to your **user** PATH and sign out/in, or reinstall uv via the official installer. Errors pause the window so you can read the message.

```bash
uv run arcueid-pet --character configs/characters/nanami.yaml
```

## Test

```bash
uv run pytest
```

## Phase 1 Scope

Included:

- optional MCP stdio tool loop for chat (see **MCP tools** below)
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
