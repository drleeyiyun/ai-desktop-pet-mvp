import pytest
from pydantic import ValidationError

from arcueid_pet.core.config import CharacterConfig, McpConfig, McpServerConfig


def test_mcp_defaults() -> None:
    m = McpConfig()
    assert m.enabled is False
    assert m.servers == []


def test_mcp_enabled_requires_server() -> None:
    with pytest.raises(ValidationError, match="mcp.enabled"):
        McpConfig(enabled=True, servers=[])


def test_mcp_duplicate_server_name() -> None:
    with pytest.raises(ValidationError, match="duplicate"):
        McpConfig(
            enabled=True,
            servers=[
                McpServerConfig(name="a", command="echo", args=[]),
                McpServerConfig(name="a", command="echo", args=[]),
            ],
        )


def test_character_loads_mcp_block() -> None:
    c = CharacterConfig.model_validate(
        {
            "id": "x",
            "display_name": "X",
            "system_prompt": "Hi",
            "default_emotion": "neutral",
            "emotions": ["neutral"],
            "portraits": {"neutral": "a.png"},
            "tts": {"endpoint": "http://127.0.0.1:1/tts", "voice": "v", "format": "wav"},
            "llm": {"base_url": "https://api.example.com/v1", "api_key": "k", "model": "m"},
            "mcp": {
                "enabled": True,
                "max_tool_rounds": 4,
                "servers": [
                    {"name": "s1", "command": "python", "args": ["-c", "0"], "env": {"FOO": "bar"}},
                    {"name": "s2", "command": "python", "args": ["-c", "0"]},
                ],
            },
        }
    )
    assert c.mcp is not None
    assert c.mcp.enabled is True
    assert c.mcp.max_tool_rounds == 4
    assert len(c.mcp.servers) == 2
    assert c.mcp.servers[0].env == {"FOO": "bar"}
