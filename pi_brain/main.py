import signal
import time
from enum import Enum

from serial_bridge import RobotTelemetry, SerialBridge

try:
    from display_ui import DisplayUI
except ImportError:
    DisplayUI = None

try:
    from voice_assistant import VoiceAssistant
except ImportError:
    VoiceAssistant = None

try:
    from vision_follower import VisionFollower
except ImportError:
    VisionFollower = None


class RobotState(str, Enum):
    IDLE = "IDLE"
    LISTENING = "LISTENING"
    THINKING = "THINKING"
    SPEAKING = "SPEAKING"
    FOLLOW_ME = "FOLLOW_ME"


def set_ui_state(ui, state: RobotState, prompt: str = "", reply: str = "") -> None:
    if ui is None:
        return
    if reply and hasattr(ui, "show_message"):
        ui.show_message(prompt, reply)
    elif hasattr(ui, "set_state"):
        ui.set_state(state.value)


def main() -> None:
    running = True
    state = RobotState.IDLE
    last_follow_cmd_time = 0.0

    def handle_exit(signum, frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, handle_exit)
    signal.signal(signal.SIGTERM, handle_exit)

    ui = DisplayUI() if DisplayUI else None
    voice = VoiceAssistant() if VoiceAssistant else None
    vision = VisionFollower() if VisionFollower else None

    bridge = None
    try:
        bridge = SerialBridge(port="/dev/ttyACM0", baud=115200)
        bridge.start()
    except Exception as exc:
        print(f"[WARN] SerialBridge not connected yet: {exc}")

    set_ui_state(ui, state)
    print("Starting AI Companion Robot coordinator (Ctrl+C to stop)...")

    try:
        while running:
            now = time.monotonic()
            telemetry: RobotTelemetry | None = bridge.get_telemetry() if bridge else None

            # 1. Wake word / voice interaction takes priority over motion
            wake_detected = False
            if voice and hasattr(voice, "poll_wake_word"):
                wake_detected = bool(voice.poll_wake_word())

            if wake_detected:
                state = RobotState.LISTENING
                if bridge:
                    bridge.set_velocity(0.0, 0.0)
                set_ui_state(ui, state)

                prompt_text = ""
                if hasattr(voice, "listen_and_transcribe"):
                    prompt_text = (voice.listen_and_transcribe() or "").strip()

                if prompt_text:
                    state = RobotState.THINKING
                    set_ui_state(ui, state)

                    reply_text = (
                        voice.answer_query(prompt_text)
                        if hasattr(voice, "answer_query")
                        else f"Heard: {prompt_text}"
                    )

                    state = RobotState.SPEAKING
                    set_ui_state(ui, state, prompt=prompt_text, reply=reply_text)

                    if hasattr(voice, "speak"):
                        voice.speak(reply_text)

                if "follow" in prompt_text.lower() and vision is not None:
                    state = RobotState.FOLLOW_ME
                else:
                    state = RobotState.IDLE

                set_ui_state(ui, state)

            # 2. Visual servoing when in FOLLOW_ME with vision module available
            elif state == RobotState.FOLLOW_ME and vision is not None:
                if hasattr(vision, "compute_velocity"):
                    v_cmd, w_cmd = vision.compute_velocity(telemetry)
                    if bridge:
                        bridge.set_velocity(v_cmd, w_cmd)
                    last_follow_cmd_time = now

            # 3. Hold wheels stopped when idle or not actively commanding follow motion
            else:
                if bridge and (now - last_follow_cmd_time > 0.1):
                    bridge.set_velocity(0.0, 0.0)

            if ui and hasattr(ui, "update"):
                ui.update()

            time.sleep(0.05)  # 20 Hz loop matching SerialBridge _tx_loop

    finally:
        if bridge:
            try:
                bridge.stop()
            except Exception:
                pass
        if ui and hasattr(ui, "close"):
            try:
                ui.close()
            except Exception:
                pass
        print("Shutdown complete.")


if __name__ == "__main__":
    main()
