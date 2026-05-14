"""MCP stdio client runtime (background asyncio thread).

Each configured server runs as a subprocess with a persistent ``ClientSession``.
Public methods are synchronous and marshal work onto the worker thread via
``asyncio.run_coroutine_threadsafe`` so Qt's main thread never blocks on MCP I/O.
"""

from __future__ import annotations

import asyncio
import os
import re
import threading
from contextlib import AsyncExitStack

from mcp import types as mcp_types
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from arcueid_pet.core.config import McpConfig, McpServerConfig
from arcueid_pet.core.ports import McpToolRuntimePort


def _openai_function_name(server_name: str, tool_name: str) -> str:
    raw = f"{server_name}__{tool_name}"
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", raw)
    return safe[:128]


def _call_tool_result_text(result: mcp_types.CallToolResult) -> str:
    parts: list[str] = []
    for block in result.content or []:
        if isinstance(block, mcp_types.TextContent):
            parts.append(block.text)
        else:
            parts.append(str(block))
    body = "\n".join(parts).strip()
    if result.isError:
        return f"MCP tool error: {body or 'unknown'}"
    return body or ""


class McpStdioRuntime(McpToolRuntimePort):
    def __init__(self, config: McpConfig, *, startup_timeout: float = 60.0) -> None:
        self._config = config
        self._startup_timeout = startup_timeout
        self._thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._ready = threading.Event()
        self._start_error: BaseException | None = None
        self._routing: dict[str, tuple[ClientSession, str]] = {}
        self._sessions: dict[str, ClientSession] = {}
        self._stop_evt: asyncio.Event | None = None

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._ready.clear()
        self._start_error = None
        self._routing.clear()
        self._sessions.clear()
        self._stop_evt = None
        self._thread = threading.Thread(target=self._thread_main, name="mcp-stdio-runtime", daemon=True)
        self._thread.start()
        if not self._ready.wait(timeout=self._startup_timeout + 10.0):
            self.stop()
            raise TimeoutError("MCP runtime startup timed out")
        if self._start_error is not None:
            err = self._start_error
            self.stop()
            raise RuntimeError(f"MCP startup failed: {err}") from err

    def _thread_main(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        try:
            loop.run_until_complete(self._async_runner())
        finally:
            self._loop = None
            loop.close()

    async def _async_runner(self) -> None:
        stack = AsyncExitStack()
        await stack.__aenter__()
        try:
            for server in self._config.servers:
                await self._attach_server(stack, server)
            self._stop_evt = asyncio.Event()
            self._start_error = None
            self._ready.set()
            assert self._stop_evt is not None
            await self._stop_evt.wait()
        except BaseException as exc:
            self._start_error = exc
            self._ready.set()
        finally:
            await stack.aclose()

    async def _attach_server(self, stack: AsyncExitStack, server: McpServerConfig) -> None:
        env = {**os.environ, **(server.env or {})}
        params = StdioServerParameters(
            command=server.command,
            args=list(server.args),
            env=env,
        )
        read, write = await stack.enter_async_context(stdio_client(params))
        session = await stack.enter_async_context(ClientSession(read, write))
        await session.initialize()
        self._sessions[server.name] = session

    def stop(self) -> None:
        loop = self._loop
        if loop is not None and loop.is_running():
            evt = self._stop_evt
            if evt is not None:
                fut = asyncio.run_coroutine_threadsafe(self._set_stop(evt), loop)
                try:
                    fut.result(timeout=10.0)
                except (RuntimeError, TimeoutError, asyncio.CancelledError):
                    pass
        if self._thread is not None:
            self._thread.join(timeout=30.0)
            self._thread = None

    @staticmethod
    async def _set_stop(evt: asyncio.Event) -> None:
        evt.set()

    def openai_tools_payload(self) -> list[dict[str, object]]:
        if self._loop is None:
            raise RuntimeError("MCP runtime not started")
        fut = asyncio.run_coroutine_threadsafe(self._list_tools_async(), self._loop)
        return fut.result(timeout=self._startup_timeout)

    async def _list_tools_async(self) -> list[dict[str, object]]:
        tools_out: list[dict[str, object]] = []
        self._routing.clear()
        for server_name, session in self._sessions.items():
            listed = await session.list_tools()
            for t in listed.tools:
                fname = _openai_function_name(server_name, t.name)
                self._routing[fname] = (session, t.name)
                params: dict[str, object] = t.inputSchema or {"type": "object", "properties": {}}
                tools_out.append(
                    {
                        "type": "function",
                        "function": {
                            "name": fname,
                            "description": (t.description or "")[:4096],
                            "parameters": params,
                        },
                    }
                )
        return tools_out

    def call_tool(self, openai_function_name: str, arguments: dict[str, object]) -> str:
        if self._loop is None:
            raise RuntimeError("MCP runtime not started")
        fut = asyncio.run_coroutine_threadsafe(
            self._call_tool_async(openai_function_name, arguments),
            self._loop,
        )
        return fut.result(timeout=self._startup_timeout)

    async def _call_tool_async(self, openai_function_name: str, arguments: dict[str, object]) -> str:
        route = self._routing.get(openai_function_name)
        if route is None:
            return f"Unknown tool: {openai_function_name}"
        session, orig_name = route
        result = await session.call_tool(orig_name, arguments)
        return _call_tool_result_text(result)
