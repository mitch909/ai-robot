import math
import os
import time
from typing import Optional

try:
    import pygame
except ImportError:
    pygame = None


class DisplayUI:
    """Animated face and status UI for the 7-inch screen on the Raspberry Pi."""

    def __init__(self, width: int = 1024, height: int = 600, fullscreen: bool = False) -> None:
        self.width = width
        self.height = height
        self.fullscreen = fullscreen
        self.state = "IDLE"
        self.prompt_text = ""
        self.reply_text = ""
        self._message_until = 0.0
        self._screen = None
        self._font_title = None
        self._font_body = None
        self._enabled = False

        if pygame is None:
            return

        try:
            if not os.environ.get("DISPLAY"):
                os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            pygame.init()
            pygame.font.init()
            flags = pygame.FULLSCREEN if fullscreen else 0
            self._screen = pygame.display.set_mode((self.width, self.height), flags)
            pygame.display.set_caption("AI Companion Robot UI")
            self._font_title = pygame.font.SysFont("dejavusans", 36, bold=True)
            self._font_body = pygame.font.SysFont("dejavusans", 24)
            self._enabled = True
        except Exception as exc:
            print(f"[WARN] DisplayUI graphical init skipped: {exc}")
            self._enabled = False

    def set_state(self, state: str) -> None:
        self.state = str(state).upper()

    def show_message(self, prompt: str, reply: str, duration_sec: float = 8.0) -> None:
        self.prompt_text = prompt.strip()
        self.reply_text = reply.strip()
        self._message_until = time.monotonic() + duration_sec
        if not self._enabled:
            if self.prompt_text:
                print(f"[UI You]: {self.prompt_text}")
            if self.reply_text:
                print(f"[UI Bot]: {self.reply_text}")

    def _draw_wrapped_text(self, text: str, font, color, center_x: int, top_y: int, max_width: int) -> None:
        if not text or not self._screen or not font:
            return
        words = text.split()
        lines = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.size(candidate)[0] <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)

        y = top_y
        for line in lines[:4]:
            surf = font.render(line, True, color)
            rect = surf.get_rect(center=(center_x, y + surf.get_height() // 2))
            self._screen.blit(surf, rect)
            y += surf.get_height() + 8

    def update(self) -> None:
        if not self._enabled or not self._screen:
            return

        now = time.monotonic()
        if now > self._message_until:
            self.prompt_text = ""
            self.reply_text = ""

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._enabled = False
                return

        bg = (14, 18, 28)
        accent = (72, 209, 204)
        text_main = (240, 244, 248)
        text_muted = (155, 168, 185)

        if self.state == "LISTENING":
            accent = (80, 220, 140)
        elif self.state == "THINKING":
            accent = (245, 190, 65)
        elif self.state == "SPEAKING":
            accent = (120, 175, 255)
        elif self.state == "FOLLOW_ME":
            accent = (255, 125, 110)

        self._screen.fill(bg)

        # Animated eyes
        pulse = 0.5 + 0.5 * math.sin(now * 4.0)
        eye_y = int(self.height * 0.34)
        left_eye_x = int(self.width * 0.36)
        right_eye_x = int(self.width * 0.64)

        eye_w = 92
        eye_h = 105
        if self.state == "THINKING":
            eye_h = int(75 + 20 * pulse)
        elif self.state == "SPEAKING":
            eye_h = int(68 + 34 * pulse)
        elif self.state == "LISTENING":
            eye_w = int(92 + 12 * pulse)
            eye_h = int(105 + 12 * pulse)

        # Periodic natural blink in IDLE / FOLLOW_ME
        blink_phase = now % 4.5
        if self.state in ("IDLE", "FOLLOW_ME") and blink_phase > 4.35:
            eye_h = 10

        for cx in (left_eye_x, right_eye_x):
            rect = pygame.Rect(0, 0, eye_w, eye_h)
            rect.center = (cx, eye_y)
            pygame.draw.rect(self._screen, accent, rect, border_radius=min(28, eye_h // 2))

        # Status badge
        if self._font_title:
            status_surf = self._font_title.render(f"STATE: {self.state}", True, accent)
            status_rect = status_surf.get_rect(center=(self.width // 2, 52))
            self._screen.blit(status_surf, status_rect)

        # Optional spoken prompt / reply caption area
        if self.reply_text:
            self._draw_wrapped_text(
                self.reply_text,
                self._font_body,
                text_main,
                self.width // 2,
                int(self.height * 0.60),
                self.width - 120,
            )
        elif self.prompt_text:
            self._draw_wrapped_text(
                f'"{self.prompt_text}"',
                self._font_body,
                text_muted,
                self.width // 2,
                int(self.height * 0.60),
                self.width - 120,
            )

        pygame.display.flip()

    def close(self) -> None:
        if self._enabled and pygame is not None:
            try:
                pygame.quit()
            except Exception:
                pass
        self._enabled = False
