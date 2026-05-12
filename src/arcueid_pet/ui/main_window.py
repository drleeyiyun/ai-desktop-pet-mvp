from pathlib import Path
from typing import Protocol

from PySide6.QtWidgets import (
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.core.portrait import resolve_portrait_path


class ConversationLike(Protocol):
    def send_user_message(self, text: str):
        raise NotImplementedError


class AudioLike(Protocol):
    def play(self, audio: bytes) -> None:
        raise NotImplementedError


class MainWindow(QMainWindow):
    def __init__(
        self,
        character: CharacterConfig,
        conversation: ConversationLike,
        audio_player: AudioLike,
        project_root: Path,
    ) -> None:
        super().__init__()
        self.character = character
        self.conversation = conversation
        self.audio_player = audio_player
        self.project_root = project_root

        self.setWindowTitle(f"Arcueid Pet - {character.display_name}")

        self.portrait_label = QLabel()
        self.portrait_label.setText(str(self._portrait_path(character.default_emotion)))

        self.chat_log = QTextEdit()
        self.chat_log.setReadOnly(True)

        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("Say something...")

        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self._send_message)

        layout = QVBoxLayout()
        layout.addWidget(self.portrait_label)
        layout.addWidget(self.chat_log)
        layout.addWidget(self.input_box)
        layout.addWidget(self.send_button)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def _portrait_path(self, emotion: str) -> Path:
        return resolve_portrait_path(
            emotion,
            self.character.default_emotion,
            self.character.portraits,
            self.project_root,
        )

    def _send_message(self) -> None:
        text = self.input_box.text().strip()
        if not text:
            return
        self.input_box.clear()
        self.chat_log.append(f"You: {text}")

        result = self.conversation.send_user_message(text)
        if result.error:
            self.chat_log.append(f"Error: {result.error}")
            return

        self.portrait_label.setText(str(self._portrait_path(result.emotion)))
        self.chat_log.append(f"{self.character.display_name}: {result.assistant_text}")
        if result.audio:
            self.audio_player.play(result.audio)
