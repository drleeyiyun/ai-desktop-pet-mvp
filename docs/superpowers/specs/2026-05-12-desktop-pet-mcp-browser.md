# Desktop Pet: MCP + Browser (Phase After Vision)

**Date:** 2026-05-12  
**Status:** Draft for review  
**Depends on:** `2026-05-11-ai-desktop-pet-design.md` (extension), vision spec already implemented in worktree  
**Explicitly deferred:** microphone / ASR (user: implement last)

## 1. Summary

Add **optional MCP (Model Context Protocol)** so the pet can call **stdio MCP servers** configured per character, and extend the chat path to an **OpenAI-compatible tool loop** (`tool_calls` → execute tools → feed `tool` role messages back until the model returns plain assistant text).

**Browser** in this phase means: **no mandatory embedded WebEngine in the pet window**. The pet gains web/page capability **through MCP tools** the user chooses (e.g. fetch, search, or browser-automation MCP servers). Optionally, the app may expose a tiny **“open URL in system default browser”** helper (Qt `QDesktopServices`) for human-readable links—not a full in-app browser unless a later spec adds it.

## 2. Goals

- Character YAML can declare `mcp.enabled` and a list of **stdio** servers (`command`, `args`, optional `env`, stable `name`).
- On app startup (when enabled), the pet connects to configured servers, aggregates **tool definitions** for the chat completion request (`tools` / `tool_choice` in OpenAI shape).
- During a user turn, if the LLM returns `tool_calls`, the pet executes them via MCP `tools/call`, appends results as `role: tool`, and continues until finish or a **max tool round-trip** cap (safety).
- Errors from MCP or missing servers surface in the existing chat error pattern (`ConversationResult.error` or status line).
- Unit tests use **fakes** or recorded HTTP mocks; CI does not spawn real `npx`/`uvx` servers unless explicitly opted in.

## 3. Non-Goals (This Spec)

- **ASR / microphone** — out of scope until a later phase.
- **Plugin marketplace**, arbitrary user code in the pet process beyond configured MCP commands.
- **Long-term memory / RAG** — separate future spec.
- **Guaranteed** support for every vendor’s non-standard tool dialect; first milestone targets **OpenAI-compatible** `tools` + `tool_calls` on the same `llm` endpoint as today.
- **Embedded** full browser UI inside the pet window — optional follow-up; default is MCP + system browser only.

## 4. Configuration (Character YAML)

New optional block on character root (names subject to minor tweak during implementation):

```yaml
mcp:
  enabled: false
  max_tool_rounds: 8
  servers:
    - name: example
      command: uvx
      args: ["some-mcp-server"]
      env: {}   # optional extra env vars for the subprocess
```

- `max_tool_rounds`: upper bound on assistant→tool→assistant cycles per user message (default e.g. 8).
- `servers[]`: each entry maps to one stdio MCP server process (or connection strategy TBD if we later add SSE).

**Validation:** `extra="forbid"` on models; reject duplicate `name`; require `command` non-empty.

## 5. Architecture

```mermaid
flowchart LR
  subgraph ui [PySide UI]
    MW[MainWindow]
  end
  subgraph core [Core]
    CS[ConversationService]
  end
  subgraph adapters [Adapters]
    OAI[OpenAI chat + tools]
    MCP[MCP stdio client]
  end
  MW --> CS
  CS --> OAI
  OAI -->|tool_calls| MCP
  MCP -->|tool results| CS
```

- **`McpToolRuntimePort`** (new protocol in `core/ports.py`): `list_tools() -> list[ToolSpec]`, `call_tool(name, arguments_json) -> str` (or structured result normalized to string for the LLM).
- **`StdioMcpRuntime`** (new adapter): uses official **`mcp`** Python SDK stdio client. Because the SDK is **async**, implementation runs MCP I/O on a **worker thread** with a dedicated event loop (or bounded `asyncio.run` per batch) so the **Qt main thread stays responsive**—exact pattern fixed in implementation plan.
- **`OpenAIChatAdapter`** (or successor): extend to send `tools` when runtime present; parse `message.tool_calls`; return a structured outcome (`assistant_text` vs `pending_tool_calls`) so `ConversationService` can loop.

**Browser:** If the user installs an MCP server that exposes `navigate`, `screenshot`, or `fetch`, those tools appear automatically—no separate “browser module” in the pet repo beyond optional `openUrl` helper.

## 6. UX

- No new requirement for a full settings GUI; YAML remains source of truth.
- Optional status text: “Calling tool: `name`…” during execution (short, non-spammy).
- **Security:** document that MCP servers run as the **same OS user** as the pet; users must only configure trusted commands.

## 7. Acceptance Criteria

- With `mcp.enabled: false`, behavior matches today (no `tools` in request, no subprocess).
- With a **fake** MCP runtime in tests, a single user message can trigger one synthetic tool call and produce a final assistant reply without network.
- README section: how to enable MCP, security warning, and example stub server list (no hard dependency on commercial keys).
- pytest green without long-running external MCP processes by default.

## 8. Open Questions (Resolve in Plan / Implementation)

1. **Tool name collision** when multiple servers expose the same tool name — prefix with `server.name` in the OpenAI `function.name` field (recommended).
2. **DashScope / DeepSeek** tool-call JSON compatibility — verify against chosen provider or document “OpenAI-compatible tools required”.
3. Whether to ship one **minimal in-repo “echo” MCP server** for dev demos (probably not; use community server or mock).

## 9. Relation to Roadmap

Aligns with design doc **Phase 4** (“MCP tool providers, browser self-checking…”) while **deferring Phase 3 voice** per user preference. Vision remains independent; MCP augments **text chat** only until a later spec merges flows.

---

**Next step (process):** After you approve this spec, use **superpowers:writing-plans** to produce `docs/superpowers/plans/2026-05-12-desktop-pet-mcp-browser.md` with ordered tasks, then implement task-by-task.
