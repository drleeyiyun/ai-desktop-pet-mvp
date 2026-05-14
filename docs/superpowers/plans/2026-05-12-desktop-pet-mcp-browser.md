# MCP + Browser (Tool Loop) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Optional per-character MCP stdio servers + OpenAI-compatible chat **tool_calls** loop; browser capability via user-chosen MCP tools; **no** microphone/ASR in this plan.

**Architecture:** `McpConfig` on `CharacterConfig` gates subprocess MCP. A port `McpToolRuntimePort` lists tools and executes `call_tool`. Adapter uses PyPI `mcp` SDK stdio client with MCP I/O confined to **background threads** + dedicated asyncio loop per batch (Qt main thread never blocks). `ConversationService` orchestrates multi-round LLM ↔ tool until plain assistant text or `max_tool_rounds`.

**Tech Stack:** existing uv/PySide6/httpx/pydantic; add dependency `mcp` (official Python SDK). Tests: fakes + pytest; optional opt-in integration test marked `slow` if needed later.

**Authoritative spec:** `docs/superpowers/specs/2026-05-12-desktop-pet-mcp-browser.md`

---

## File map

| Area | Files (expected) |
|------|-------------------|
| Config | `src/arcueid_pet/core/config.py` — `McpServerConfig`, `McpConfig`, optional on `CharacterConfig` |
| Ports | `src/arcueid_pet/core/ports.py` — `McpToolRuntimePort`, tool schema types (minimal) |
| MCP adapter | `src/arcueid_pet/adapters/mcp_stdio_runtime.py` — connect, `list_tools`, `call_tool`, shutdown |
| LLM | `src/arcueid_pet/adapters/openai_chat.py` (or split `openai_chat_tools.py`) — POST with `tools`, parse `tool_calls` / finish_reason |
| Core | `src/arcueid_pet/core/conversation.py` — tool loop calling LLM + runtime |
| Bootstrap | `src/arcueid_pet/ui/app.py` — build runtime when `mcp.enabled`, inject into `ConversationService` |
| Docs | `README.md` — enablement, security, provider tool compatibility |
| Tests | `tests/core/test_mcp_config.py`, `tests/adapters/test_openai_chat_tools.py`, `tests/core/test_conversation_tools.py`, fakes under `tests/` |

---

## Tasks

- [x] **Task 1 — Config models:** Add `McpServerConfig` (name, command, args list, env dict optional), `McpConfig` (enabled, max_tool_rounds, servers), optional `mcp: McpConfig | None` on `CharacterConfig`. YAML tests: disabled default, enabled with two servers, duplicate name rejected.

- [x] **Task 2 — `McpToolRuntimePort` + fake:** Protocol methods for lifecycle: `start()`, `stop()`, `openai_tools_payload() -> list[dict]` (already OpenAI JSON shape), `call_tool(openai_function_name, arguments: dict) -> str`. Fake implementation for tests (fixed tool list, echo args).

- [x] **Task 3 — Stdio MCP adapter (minimal):** Implement `McpStdioRuntime` using `mcp` SDK: on `start()`, spawn servers (one session per server or sequential aggregate—**recommend one ClientSession per server**, merge tool list with prefixed names `servername__toolname`). `stop()` closes sessions/processes. Run `asyncio` in a **dedicated worker thread** with `loop.run_until_complete` for each public sync method called from core, or small internal `asyncio.run` per operation if lifetime allows—**pick one pattern** and document in module docstring. Handle startup timeout and surface errors as strings.

- [x] **Task 4 — OpenAI tools request/response:** Extend chat adapter to support optional `tools` + `tool_choice="auto"`, return structure: either final `assistant_text` or `tool_calls` list (OpenAI shape). Unit test with `httpx.MockTransport`: one response with `tool_calls`, second response with assistant content.

- [x] **Task 5 — `ConversationService` loop:** When `mcp_runtime` present and enabled, after user message: loop (bounded by `max_tool_rounds`): call LLM with accumulated messages + tools; if tool_calls, execute each via runtime, append `tool` messages; else break and run emotion parse + TTS as today. If runtime absent, preserve current single-shot `complete()` path.

- [x] **Task 6 — `app.py` wiring:** If `character.mcp and character.mcp.enabled`, construct `McpStdioRuntime`, `start()` before window show, pass into `ConversationService`; on exit `stop()` (if Qt aboutToQuit or explicit cleanup). If start fails, show error in status / first chat line per existing patterns.

- [x] **Task 7 — README + example YAML snippet:** Security warning (subprocess = user privileges). Note DashScope/DeepSeek tool support may vary. Example `mcp.servers` block commented.

- [x] **Task 8 — Verification:** `uv run pytest -q`; manual smoke only if you opt in with a known MCP server locally.

---

## Notes

- **Browser:** No separate task until an MCP server is chosen; document in README (e.g. fetch / playwright MCP).
- **Mic:** Explicitly excluded; do not add `QAudioInput` or ASR deps in this plan.
