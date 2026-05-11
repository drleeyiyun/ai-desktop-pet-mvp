# Arcueid Pet

Arcueid Pet is a Python/PySide AI desktop pet MVP. Phase 1 supports local character config, OpenAI-compatible text chat, emotion-tag portrait switching, and HTTP TTS audio generation.

## Development

```bash
uv sync --dev
uv run pytest
uv run arcueid-pet --character configs/characters/nanami.yaml
```
