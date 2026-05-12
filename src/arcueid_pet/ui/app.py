import sys
from argparse import ArgumentParser
from pathlib import Path

from PySide6.QtWidgets import QApplication

from arcueid_pet.adapters.gptsovits_api_v2_tts import GptSoVitsApiV2TTSAdapter
from arcueid_pet.adapters.http_tts import HttpTTSAdapter
from arcueid_pet.adapters.openai_chat import OpenAIChatAdapter
from arcueid_pet.core.config import load_character_config
from arcueid_pet.core.conversation import ConversationService
from arcueid_pet.ui.main_window import MainWindow
from arcueid_pet.ui.qt_audio import QtAudioPlayer


def run_app(argv: list[str] | None = None) -> int:
    parser = ArgumentParser()
    parser.add_argument("--character", default="configs/characters/nanami.yaml")
    args = parser.parse_args(argv)

    project_root = Path.cwd()
    character = load_character_config(project_root / args.character)
    llm = OpenAIChatAdapter(character.llm)
    if character.tts.provider == "gptsovits_api_v2":
        tts = GptSoVitsApiV2TTSAdapter(character.tts)
    else:
        tts = HttpTTSAdapter(character.tts)
    conversation = ConversationService(character, llm, tts)

    app = QApplication(sys.argv if argv is None else ["arcueid-pet", *argv])
    window = MainWindow(character, conversation, QtAudioPlayer(), project_root)
    window.show()
    return app.exec()
