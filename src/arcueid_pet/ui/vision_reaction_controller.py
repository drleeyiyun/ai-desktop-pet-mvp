from __future__ import annotations

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal, Slot

from arcueid_pet.adapters.image_jpeg import qimage_to_jpeg_scaled
from arcueid_pet.core.config import CharacterConfig, VisionConfig
from arcueid_pet.core.conversation import ConversationResult, ConversationService
from arcueid_pet.core.ports import ScreenCapturePort, VisionDescribePort
from arcueid_pet.core.scene_reaction_policy import SceneReactionPolicy

SCENE_USER_PREFIX = "[Scene observation]\n"

_DIGEST_PREVIEW_MAX = 120

_VISION_DESCRIBE_INSTRUCTION = (
    "Describe the main content on this monitor image (game, stream, browser, editor, etc.). "
    "If a small desktop pet window is visible, mention it only briefly; focus on what fills most of the screen."
)


def _digest_preview(digest: str, *, max_len: int = _DIGEST_PREVIEW_MAX) -> str:
    d = digest.strip()
    if len(d) <= max_len:
        return d
    return d[: max_len - 3] + "..."


class _DescribeBridge(QObject):
    """Lives on the UI thread; runnables emit here so slots run queued on UI thread."""

    digest_ready = Signal(str, str)  # digest, error (one is always empty)


class _DescribeRunnable(QRunnable):
    def __init__(
        self,
        jpeg: bytes,
        vision: VisionDescribePort,
        bridge: _DescribeBridge,
        user_instruction: str,
    ) -> None:
        super().__init__()
        self._jpeg = jpeg
        self._vision = vision
        self._bridge = bridge
        self._user_instruction = user_instruction

    def run(self) -> None:
        try:
            digest = self._vision.describe_screen(
                image_jpeg=self._jpeg,
                user_instruction=self._user_instruction,
            )
            self._bridge.digest_ready.emit(digest, "")
        except Exception as exc:  # noqa: BLE001 — surface to UI/status
            self._bridge.digest_ready.emit("", str(exc))


class VisionReactionController(QObject):
    status_message = Signal(str)
    reaction_ready = Signal(str, object)  # digest_preview, ConversationResult

    def __init__(
        self,
        character: CharacterConfig,
        conversation: ConversationService,
        capture: ScreenCapturePort,
        vision: VisionDescribePort,
        policy: SceneReactionPolicy,
    ) -> None:
        super().__init__()
        vision_cfg = character.vision
        if vision_cfg is None:
            raise ValueError("VisionReactionController requires character.vision")
        self._character = character
        self._vision_cfg: VisionConfig = vision_cfg
        self._conversation = conversation
        self._capture = capture
        self._vision = vision
        self._policy = policy

        self._bridge = _DescribeBridge(self)
        self._bridge.digest_ready.connect(self._on_digest_from_worker)

        self._timer = QTimer(self)
        self._timer.setInterval(int(self._vision_cfg.capture_interval_seconds * 1000))
        self._timer.timeout.connect(self._on_timer_tick)

        self._describe_busy = False
        self._stopped = False

    def start(self) -> None:
        self._stopped = False
        self._timer.start()

    def stop(self) -> None:
        self._stopped = True
        self._timer.stop()

    def _fail_result(self, error: str) -> ConversationResult:
        return ConversationResult(
            assistant_text="",
            emotion=self._character.default_emotion,
            audio=None,
            error=error,
        )

    @Slot()
    def _on_timer_tick(self) -> None:
        if self._stopped or self._describe_busy:
            return

        image = self._capture.capture_primary_screen_image()
        jpeg = qimage_to_jpeg_scaled(
            image,
            max_edge_px=self._vision_cfg.max_edge_px,
            quality=self._vision_cfg.jpeg_quality,
        )
        if not jpeg:
            self.status_message.emit("empty_capture")
            return

        self._describe_busy = True
        runnable = _DescribeRunnable(
            jpeg,
            self._vision,
            self._bridge,
            _VISION_DESCRIBE_INSTRUCTION,
        )
        QThreadPool.globalInstance().start(runnable)

    @Slot(str, str)
    def _on_digest_from_worker(self, digest: str, error: str) -> None:
        self._describe_busy = False
        if self._stopped:
            return

        if error:
            self.status_message.emit(error)
            self.reaction_ready.emit("", self._fail_result(error))
            return

        decision = self._policy.evaluate(digest)
        if not decision.should_fire:
            self.status_message.emit(decision.reason)
            return

        user_text = (
            f"{SCENE_USER_PREFIX}{digest}\n"
            "React briefly in character. Start with exactly one supported emotion tag."
        )
        preview = _digest_preview(digest)
        result = self._conversation.send_user_message(user_text)
        if result.error:
            self.status_message.emit(result.error)
        self.reaction_ready.emit(preview, result)

