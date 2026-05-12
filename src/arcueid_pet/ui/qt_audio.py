import tempfile
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer


class QtAudioPlayer:
    def __init__(self) -> None:
        self._player = QMediaPlayer()
        self._audio_output = QAudioOutput()
        self._player.setAudioOutput(self._audio_output)
        self._temp_files: list[Path] = []

    def play(self, audio: bytes) -> None:
        handle = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
        handle.write(audio)
        handle.close()
        path = Path(handle.name)
        self._temp_files.append(path)
        self._player.setSource(QUrl.fromLocalFile(str(path)))
        self._player.play()
