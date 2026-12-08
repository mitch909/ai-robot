import os
import re
import subprocess
import tempfile
import urllib.request
import json
from typing import Optional


class VoiceAssistant:
    """Handles wake-word detection, speech capture, math/Q&A routing, and TTS."""

    def __init__(
        self,
        wake_phrase: str = "hey buddy",
        gemini_api_key: Optional[str] = None,
        gemini_model: str = "gemini-2.5-flash",
    ) -> None:
        self.wake_phrase = wake_phrase.lower()
        self.gemini_api_key = gemini_api_key or os.getenv("GEMINI_API_KEY", "")
        self.gemini_model = gemini_model

    def poll_wake_word(self) -> bool:
        """Return True when wake word is triggered; falls back to Enter key on bench."""
        # Replace this stub with your openWakeWord / mic stream listener when active
        return False

    def listen_and_transcribe(self, timeout_sec: float = 5.0) -> str:
        """Capture speech from mic and return transcribed text."""
        # Wire your microphone capture + STT backend (e.g., Whisper / Vosk) here
        return ""

    @staticmethod
    def _try_solve_math(text: str) -> Optional[str]:
        """Safely evaluate basic arithmetic expressions when asked a math question."""
        cleaned = (
            text.lower()
            .replace("what is", "")
            .replace("calculate", "")
            .replace("times", "*")
            .replace("multiplied by", "*")
            .replace("divided by", "/")
            .replace("plus", "+")
            .replace("minus", "-")
            .strip(" ?.")
        )
        if not cleaned or not re.fullmatch(r"[0-9+\-*/().\s^]+", cleaned):
            return None
        expr = cleaned.replace("^", "**")
        try:
            result = eval(expr, {"__builtins__": {}}, {})
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            elif isinstance(result, float):
                result = round(result, 4)
            return f"The answer is {result}."
        except Exception:
            return None

    def _ask_gemini(self, prompt: str) -> Optional[str]:
        """Query Gemini REST API if GEMINI_API_KEY is configured."""
        if not self.gemini_api_key:
            return None
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.gemini_model}:generateContent?key={self.gemini_api_key}"
        )
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": (
                                "Answer concisely in 1-2 short sentences suitable for "
                                "speaking out loud on a robot: " + prompt
                            )
                        }
                    ]
                }
            ]
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        return parts[0]["text"].strip()
        except Exception:
            return None
        return None

    def answer_query(self, prompt: str) -> str:
        """Route math questions to the calculator first, then Q&A fallback."""
        math_ans = self._try_solve_math(prompt)
        if math_ans:
            return math_ans

        cloud_ans = self._ask_gemini(prompt)
        if cloud_ans:
            return cloud_ans

        return "I heard you, though I am running in offline bench mode right now."

    def speak(self, text: str) -> None:
        """Speak response out loud via espeak if available, else print."""
        print(f"[Assistant]: {text}")
        try:
            subprocess.run(["espeak", "-s", "160", text], check=False, timeout=15)
        except FileNotFoundError:
            pass
