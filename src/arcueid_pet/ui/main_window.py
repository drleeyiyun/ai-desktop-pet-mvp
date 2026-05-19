from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from arcueid_pet.core.config import CharacterConfig
from arcueid_pet.core.conversation import ConversationResult
from arcueid_pet.core.portrait import resolve_portrait_path

if TYPE_CHECKING:
    from arcueid_pet.ui.vision_reaction_controller import VisionReactionController

_PORTRAIT_MAX = 480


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
        vision_controller: VisionReactionController | None = None,
    ) -> None:
        super().__init__()
        self.character = character
        self.conversation = conversation
        self.audio_player = audio_player
        self.project_root = project_root
        self._vision_controller = vision_controller
        self._portrait_timers: list[QTimer] = []

        self.setWindowTitle(f"Arcueid Pet - {character.display_name}")

        self.portrait_label = QLabel()
        self.portrait_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.portrait_label.setMinimumHeight(200)
        self._update_portrait(character.default_emotion)

        self.chat_log = QTextEdit()
        self.chat_log.setReadOnly(True)

        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("Say something...")

        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self._send_message)

        layout = QVBoxLayout()
        layout.addWidget(self.portrait_label)
        layout.addWidget(self.chat_log)

        # Show the row whenever the character YAML includes a `vision:` block (even if
        # `vision.enabled` is false — then the controller is absent and the box is disabled).
        if character.vision is not None:
            self._vision_checkbox = QCheckBox("屏幕识别 (Screen reactions)")
            self._vision_checkbox.setObjectName("vision_reactions_checkbox")
            self._vision_status_label = QLabel("")
            self._vision_status_label.setWordWrap(True)
            if vision_controller is not None:
                self._vision_checkbox.setChecked(True)
                self._vision_checkbox.toggled.connect(self._on_vision_checkbox_toggled)
                vision_controller.status_message.connect(self._vision_status_label.setText)
                vision_controller.reaction_ready.connect(self._on_vision_reaction_ready)
            else:
                self._vision_checkbox.setChecked(False)
                self._vision_checkbox.setEnabled(False)
                self._vision_status_label.setText(
                    "已在配置中关闭。将 vision.enabled 设为 true 并重启应用后可用。"
                )
            layout.addWidget(self._vision_checkbox)
            layout.addWidget(self._vision_status_label)
        else:
            self._vision_checkbox = None
            self._vision_status_label = None

        layout.addWidget(self.input_box)
        layout.addWidget(self.send_button)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def _cancel_portrait_timers(self) -> None:
        for t in self._portrait_timers:
            t.stop()
            t.deleteLater()
        self._portrait_timers.clear()

    def _schedule_portrait_for_result(self, result: ConversationResult) -> None:
        self._cancel_portrait_timers()
        seq = getattr(result, "portrait_sequence", None)
        if not seq:
            self._update_portrait(result.emotion)
            return
        self._update_portrait(seq[0])
        if len(seq) <= 1:
            return
        delay_ms = self.character.portrait_switch_delay_ms
        for i, em in enumerate(seq[1:], start=1):
            t = QTimer(self)
            t.setSingleShot(True)
            t.timeout.connect(lambda e=em: self._update_portrait(e))
            t.start(delay_ms * i)
            self._portrait_timers.append(t)

    def _portrait_path(self, emotion: str) -> Path:
        return resolve_portrait_path(
            emotion,
            self.character.default_emotion,
            self.character.portraits,
            self.project_root,
        )

    def _update_portrait(self, emotion: str) -> None:
        path = self._portrait_path(emotion)
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            self.portrait_label.clear()
            self.portrait_label.setText(f"立绘文件不存在或无法读取:\n{path}")
            return
        scaled = pixmap.scaled(
            _PORTRAIT_MAX,
            _PORTRAIT_MAX,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.portrait_label.setText("")
        self.portrait_label.setPixmap(scaled)

    def append_chat_line(self, text: str) -> None:
        self.chat_log.append(text)

    def apply_conversation_result(self, result: ConversationResult) -> None:
        if result.error:
            self.chat_log.append(f"Error: {result.error}")
            return
        self._present_assistant_turn(result)

    def _present_assistant_turn(self, result: ConversationResult) -> None:
        self._schedule_portrait_for_result(result)
        self.chat_log.append(f"{self.character.display_name}: {result.assistant_text}")
        if result.audio:
            self.audio_player.play(result.audio)

    def _send_message(self) -> None:
        text = self.input_box.text().strip()
        if not text:
            return
        self.input_box.clear()
        self._cancel_portrait_timers()
        self.chat_log.append(f"You: {text}")

        result = self.conversation.send_user_message(text)
        if result.error:
            self.chat_log.append(f"Error: {result.error}")
            return

        self._present_assistant_turn(result)

    def _on_vision_checkbox_toggled(self, checked: bool) -> None:
        if self._vision_controller is None:
            return
        if checked:
            self._vision_controller.start()
        else:
            self._vision_controller.stop()

    def _on_vision_reaction_ready(
        self, digest_preview: str, result: ConversationResult
    ) -> None:
        if self._vision_status_label is not None and result.error:
            self._vision_status_label.setText(result.error)
        if result.error:
            self.chat_log.append(f"Error: {result.error}")
            return
        self.chat_log.append(f"You (scene): {digest_preview}")
        self._present_assistant_turn(result)
        if self._vision_status_label is not None:
            self._vision_status_label.setText("")
