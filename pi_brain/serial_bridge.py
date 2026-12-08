import threading
import time
from dataclasses import dataclass
from typing import Optional

import serial


@dataclass
class RobotTelemetry:
    tof_left_mm: int = 0
    tof_center_mm: int = 0
    tof_right_mm: int = 0
    yaw_deg: float = 0.0
    vel_left_ms: float = 0.0
    vel_right_ms: float = 0.0
    timestamp: float = 0.0


def compute_xor_checksum(payload: str) -> str:
    cs = 0
    for ch in payload:
        cs ^= ord(ch)
    return f"{cs:02X}"


class SerialBridge:
    def __init__(self, port: str = "/dev/ttyACM0", baud: int = 115200) -> None:
        self.port = port
        self.baud = baud
        self._ser: Optional[serial.Serial] = None
        self._running = False
        self._lock = threading.Lock()
        self._target_v = 0.0
        self._target_omega = 0.0
        self._telemetry = RobotTelemetry()
        self._rx_thread: Optional[threading.Thread] = None
        self._tx_thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self._ser = serial.Serial(self.port, self.baud, timeout=0.05)
        time.sleep(2.0)  # Allow Arduino auto-reset over USB
        self._running = True
        self._rx_thread = threading.Thread(target=self._rx_loop, daemon=True)
        self._tx_thread = threading.Thread(target=self._tx_loop, daemon=True)
        self._rx_thread.start()
        self._tx_thread.start()

    def stop(self) -> None:
        self._running = False
        self.set_velocity(0.0, 0.0)
        if self._ser and self._ser.is_open:
            try:
                self._ser.write(self._format_cmd(0.0, 0.0).encode("ascii"))
            except serial.SerialException:
                pass
            self._ser.close()

    def set_velocity(self, v_ms: float, omega_rads: float) -> None:
        with self._lock:
            self._target_v = float(v_ms)
            self._target_omega = float(omega_rads)

    def get_telemetry(self) -> RobotTelemetry:
        with self._lock:
            return RobotTelemetry(
                tof_left_mm=self._telemetry.tof_left_mm,
                tof_center_mm=self._telemetry.tof_center_mm,
                tof_right_mm=self._telemetry.tof_right_mm,
                yaw_deg=self._telemetry.yaw_deg,
                vel_left_ms=self._telemetry.vel_left_ms,
                vel_right_ms=self._telemetry.vel_right_ms,
                timestamp=self._telemetry.timestamp,
            )

    @staticmethod
    def _format_cmd(v_ms: float, omega_rads: float) -> str:
        payload = f"M,{v_ms:.3f},{omega_rads:.3f}"
        cs = compute_xor_checksum(payload)
        return f"<{payload}*{cs}>\n"

    def _tx_loop(self) -> None:
        while self._running:
            with self._lock:
                v, omega = self._target_v, self._target_omega
            packet = self._format_cmd(v, omega)
            if self._ser and self._ser.is_open:
                try:
                    self._ser.write(packet.encode("ascii"))
                except serial.SerialException as exc:
                    print(f"[SerialBridge TX] Error: {exc}")
            time.sleep(0.05)  # 20 Hz command rate

    def _rx_loop(self) -> None:
        while self._running:
            if not (self._ser and self._ser.is_open):
                time.sleep(0.05)
                continue
            try:
                raw = self._ser.readline().decode("ascii", errors="ignore").strip()
            except serial.SerialException as exc:
                print(f"[SerialBridge RX] Error: {exc}")
                time.sleep(0.05)
                continue

            if not (raw.startswith("<") and raw.endswith(">") and "*" in raw):
                continue

            body, cs_hex = raw[1:-1].rsplit("*", 1)
            if compute_xor_checksum(body) != cs_hex.upper():
                continue

            parts = body.split(",")
            if parts[0] == "T" and len(parts) == 7:
                try:
                    with self._lock:
                        self._telemetry = RobotTelemetry(
                            tof_left_mm=int(parts[1]),
                            tof_center_mm=int(parts[2]),
                            tof_right_mm=int(parts[3]),
                            yaw_deg=float(parts[4]),
                            vel_left_ms=float(parts[5]),
                            vel_right_ms=float(parts[6]),
                            timestamp=time.monotonic(),
                        )
                except ValueError:
                    continue
