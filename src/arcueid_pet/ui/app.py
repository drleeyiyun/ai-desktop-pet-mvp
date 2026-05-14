import sys
from argparse import ArgumentParser
from pathlib import Path

from PySide6.QtWidgets import QApplication

from arcueid_pet.adapters.gptsovits_api_v2_tts import GptSoVitsApiV2TTSAdapter
from arcueid_pet.adapters.http_tts import HttpTTSAdapter
from arcueid_pet.adapters.mcp_stdio_runtime import McpStdioRuntime
from arcueid_pet.adapters.openai_chat import OpenAIChatAdapter
from arcueid_pet.adapters.openai_vision_describe import OpenAIVisionDescribeAdapter
from arcueid_pet.adapters.qt_screen_capture import QtPrimaryScreenCapture
from arcueid_pet.core.config import load_character_config
from arcueid_pet.core.conversation import ConversationService
from arcueid_pet.core.scene_reaction_policy import SceneReactionPolicy
from arcueid_pet.ui.main_window import MainWindow
from arcueid_pet.ui.qt_audio import QtAudioPlayer
from arcueid_pet.ui.vision_reaction_controller import VisionReactionController


def run_app(argv: list[str] | None = None) -> int:
    parser = ArgumentParser()
    parser.add_argument("--character", default="configs/characters/nanami.yaml")
    args = parser.parse_args(argv)

    project_root = Path.cwd()
    character = load_character_config(project_root / args.character)
    llm = OpenAIChatAdapter(character.llm.model_copy(deep=True))
    if character.tts.provider == "gptsovits_api_v2":
        tts = GptSoVitsApiV2TTSAdapter(character.tts)
    else:
        tts = HttpTTSAdapter(character.tts)
    mcp_runtime = None
    mcp_startup_error: str | None = None
    if character.mcp is not None and character.mcp.enabled:
        mcp_rt = McpStdioRuntime(character.mcp)
        try:
            mcp_rt.start()
            mcp_runtime = mcp_rt
        except Exception as exc:
            mcp_startup_error = str(exc)
            try:
                mcp_rt.stop()
            except Exception:
                pass

    conversation = ConversationService(character, llm, tts, mcp_runtime=mcp_runtime)

    vision_controller: VisionReactionController | None = None
    if character.vision is not None and character.vision.enabled:
        vision_cfg = character.vision
        policy = SceneReactionPolicy(
            min_seconds_between_auto_replies=vision_cfg.min_seconds_between_auto_replies,
            max_auto_replies_per_hour=vision_cfg.max_auto_replies_per_hour,
            similarity_skip_threshold=0.93,
        )
        capture = QtPrimaryScreenCapture(
            vision_cfg.capture_mode,
            status_callback=lambda _m: None,
            screen_index=vision_cfg.capture_screen_index,
        )
        describe_llm = vision_cfg.llm if vision_cfg.llm is not None else character.llm
        vision_adapter = OpenAIVisionDescribeAdapter(describe_llm, vision_cfg)
        vision_controller = VisionReactionController(
            character,
            conversation,
            capture,
            vision_adapter,
            policy,
        )

    app = QApplication(sys.argv if argv is None else ["arcueid-pet", *argv])
    window = MainWindow(
        character,
        conversation,
        QtAudioPlayer(),
        project_root,
        vision_controller=vision_controller,
    )
    window.show()
    if mcp_startup_error is not None:
        window.append_chat_line(f"Error: MCP startup failed: {mcp_startup_error}")
    if mcp_runtime is not None:
        app.aboutToQuit.connect(mcp_runtime.stop)
    if vision_controller is not None:
        vision_controller.start()
    return app.exec()
