# AI Desktop Pet Design

## Summary

This project builds an independent AI desktop pet inspired by Shinsekai's broad capability set, but not as a fork. The first milestone is a focused Python + PySide desktop application that can chat through an OpenAI-compatible LLM, parse emotional cues from the assistant response, switch static PNG portraits, and send the final assistant line to an HTTP TTS service for playback.

The MVP deliberately avoids building a full Galgame/RPG maker, plugin marketplace, ASR pipeline, MCP tool runtime, browser automation, visual input, and long-term memory. Those capabilities are reserved behind interface boundaries so they can be added after the core companion loop is reliable.

## Goals

- Create a local desktop pet application with a transparent or always-on-top character window and a lightweight chat interface.
- Support text chat through an OpenAI-compatible chat completion endpoint.
- Support a character profile containing name, persona prompt, emotion list, portrait file mapping, and TTS voice parameters.
- Parse explicit emotion tags from assistant output, such as `[emotion:happy]`, and switch the portrait image accordingly.
- Send assistant speech text to an HTTP TTS backend and play the returned audio.
- Keep non-UI logic testable without real LLM or TTS credentials.

## Non-Goals For MVP

- No fork or direct modification of Shinsekai.
- No graphical settings center in the first milestone; local YAML or JSON configuration is enough.
- No plugin system in the first milestone.
- No ASR or microphone input in the first milestone.
- No MCP tool execution, browser self-checking, visual input, or long-term memory in the first milestone.
- No Live2D, Spine, or 3D avatar runtime in the first milestone.
- No image generation or RPG authoring workflow in the first milestone.

## Reference From Shinsekai

Shinsekai is useful as a reference because it already combines character prompts, conversation history, portrait emotion linkage, TTS, ASR, MCP, and plugin extension into a desktop assistant workflow. For this project, the key lesson is not to copy all features at once. The useful pattern is separation between:

- settings/configuration and the chat presentation surface
- model adapters and UI code
- character resources and conversation runtime
- future extension points and current MVP behavior

The MVP keeps that separation, but starts as a modular monolith instead of a plugin-first platform.

## Product Experience

The first version should feel like a companion character on the desktop rather than a game editor.

The user starts the application, sees a character portrait window, and opens or focuses a compact chat panel. The user enters text. The assistant response streams or appears in the chat panel. If the response contains a supported emotion tag, the portrait changes immediately or before speech playback. The text that remains after removing control tags is sent to TTS, queued, and played.

The user configures the first character by editing local config files. The Phase 2 settings center will wrap the same configuration schema without changing the runtime model.

## Architecture

The application is a modular monolith with three layers:

```mermaid
flowchart TD
    userInput["User text input"] --> uiLayer["PySide UI"]
    uiLayer --> coreLayer["Conversation core"]
    coreLayer --> llmAdapter["OpenAI-compatible LLM adapter"]
    llmAdapter --> coreLayer
    coreLayer --> emotionParser["Emotion parser"]
    emotionParser --> portraitState["Portrait state"]
    portraitState --> uiLayer
    coreLayer --> ttsAdapter["HTTP TTS adapter"]
    ttsAdapter --> audioQueue["Audio playback queue"]
    audioQueue --> localSpeakers["Local speakers"]
```

### UI Layer

The UI layer owns PySide widgets and desktop behavior:

- desktop pet portrait window
- chat input and message display
- simple run-time status display for LLM/TTS errors
- signal/slot binding to core state updates

The UI does not build prompts, parse emotion tags, call model APIs directly, or know TTS request formats.

### Core Layer

The core layer owns product behavior:

- active character profile
- conversation history
- prompt/message construction
- assistant response normalization
- emotion parsing and fallback
- TTS queue decisions
- error states surfaced to the UI

The core depends on abstract adapter interfaces, not concrete network clients.

### Adapter Layer

The adapter layer owns external integrations:

- OpenAI-compatible chat completions over HTTP
- HTTP TTS request and response handling
- audio file or byte playback

Adapters must be replaceable in tests with fake implementations.

## Data Model

### Character Profile

A character profile contains:

- `id`: stable local identifier
- `display_name`: shown in UI
- `system_prompt`: persona and behavior prompt
- `default_emotion`: fallback emotion
- `emotions`: list of allowed emotion names
- `portraits`: mapping from emotion name to static PNG path
- `tts`: HTTP TTS voice and request parameters

Example:

```yaml
id: nanami_local
display_name: Nanami
system_prompt: >
  You are Nanami, a warm desktop companion. Reply naturally and include one
  emotion tag at the beginning of each assistant message.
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
```

### Conversation Message

A conversation message contains:

- `role`: `system`, `user`, or `assistant`
- `content`: display text without runtime control tags
- `raw_content`: original model text when needed for debugging
- `emotion`: parsed assistant emotion, only present for assistant messages
- `created_at`: local timestamp

## LLM Behavior

The system prompt instructs the model to include one emotion tag in a constrained format:

```text
Start each assistant reply with exactly one emotion tag from this set:
[emotion:neutral], [emotion:happy], [emotion:sad], [emotion:surprised].
Then write the visible reply text.
```

The parser accepts one tag near the start of the assistant response. If no valid tag exists, it uses the character's `default_emotion`. If an unsupported emotion appears, it also falls back to the default emotion and keeps the visible text.

## TTS Behavior

TTS is triggered for assistant messages after emotion tags and other runtime control text are removed. The MVP supports an HTTP TTS adapter because it can connect to local services such as GPT-SoVITS, CosyVoice, or a custom local endpoint.

The first adapter contract must include:

- endpoint URL
- request method and JSON body format
- timeout
- returned audio content type or output file path
- voice parameter passthrough from character config

TTS errors do not block the chat response. If TTS fails, the UI shows a concise error state and the text reply remains usable.

## Error Handling

- Invalid config prevents startup and reports the exact invalid field.
- Missing portrait file falls back to the default emotion portrait if available.
- Missing default portrait prevents character loading.
- LLM request failure appends an error message to the chat status area without mutating conversation history as if the assistant had replied.
- TTS request failure keeps the assistant text and reports the TTS error separately.
- Audio playback failure clears the current audio item and lets later messages continue.

## Testing Strategy

Testing focuses on non-UI behavior first.

Unit tests must cover:

- loading valid character config
- rejecting invalid character config
- constructing LLM messages from character profile and conversation history
- extracting supported emotion tags
- falling back when emotion tags are absent or invalid
- resolving portrait paths from emotion state
- constructing HTTP TTS requests from assistant text and voice config
- queueing and clearing audio playback items

LLM and TTS tests use fake adapters and local test doubles. They must not require real API keys, a running TTS server, microphone access, or internet access.

## Evolution Roadmap

### Phase 1: MVP Chat, Portrait, TTS

Build the focused desktop pet loop:

- local config files
- PySide portrait and chat UI
- OpenAI-compatible LLM adapter
- emotion tag parser
- static PNG portrait switching
- HTTP TTS adapter and playback queue

### Phase 2: Settings Center And Character Packages

Add a graphical settings center and import/exportable character package format. This phase can take inspiration from Shinsekai's split between settings management and chat presentation.

### Phase 3: Voice Input

Add microphone input through an ASR adapter interface. The first backend can be local Whisper, Vosk, or another service chosen at that time.

### Phase 4: Tools, Vision, And Memory

Add MCP tool providers, browser self-checking, visual input, and long-term memory. These should enter through separate provider interfaces instead of being mixed into the MVP chat loop.

## Acceptance Criteria

- A developer can run the application locally and chat with one configured character.
- The assistant can switch between at least four static PNG emotion portraits.
- The assistant text can be sent to a configured HTTP TTS service and played locally.
- Invalid or missing configuration fails with actionable errors.
- Core behavior has unit tests that run without real LLM or TTS services.
- The design leaves clear extension points for ASR, MCP, browser self-checking, visual input, and long-term memory.

