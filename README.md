# ai-robot
Dual-processor autonomous AI robot (Raspberry Pi 4 + Coral TPU + Arduino).


An indoor autonomous companion robot designed around a dual-processor architecture: a **Raspberry Pi 4 (4GB)** + **Google Coral USB Accelerator** for high-level voice interaction, Q&A/math routing, UI, and planned vision tracking, paired with an **Arduino** over a 115200-baud USB serial link for deterministic motor control, sensor polling, and real-time safety reflexes.

---

## Project Overview & Goals

The goal of this build is an indoor "AI Robot" that can respond to voice prompts, answer everyday questions and math problems, display status/expressions on a 7-inch screen, and eventually follow and navigate around rooms using person detection, wheel odometry, IMU heading, and Time-of-Flight (ToF) distance sensors.

Rather than forcing a single processor to juggle neural network inference, audio/UI, and tight 50 Hz motor/sensor loops, the system splits responsibilities cleanly:
* **Raspberry Pi 4 + Coral TPU (pi_brain/):** Coordinates the top-level state machine (IDLE, LISTENING, THINKING, SPEAKING, FOLLOW_ME), voice/Q&A/math responses, 7-inch display UI, serial bridge, and future camera/EdgeTPU person tracking.
* **Arduino (arduino_firmware/):** Runs a deterministic 50 Hz control loop reading quadrature wheel encoders, BNO055 IMU orientation, and VL53L1X ToF sensors, enforcing a 250 ms serial watchdog and front obstacle stop/steer override, and driving dual PID wheel velocity control through a SparkFun TB6612FNG motor driver.

---

## Repository Structure

```text
ai-robot/
├── arduino_firmware/
│   ├── arduino_firmware.ino   # 50 Hz control loop, serial packet parser, watchdog & ToF safety gate
│   ├── config.h               # Pin map, wheel/encoder kinematics, PID gains, timing & safety limits
│   ├── motors.h               # Motor control & PID interface
│   ├── motors.cpp             # Differential kinematics, anti-windup dual PID & TB6612FNG PWM output
│   ├── sensors.h              # Sensor telemetry struct & interface
│   └── sensors.cpp            # XSHUT I2C address assignment (0x30–0x32), BNO055 & encoder ISRs
├── pi_brain/
│   ├── main.py                # Top-level state machine & subsystem coordinator
│   ├── serial_bridge.py       # 115200-baud background RX/TX threads & XOR checksum framing
│   ├── voice_assistant.py     # Wake-word hook, STT/TTS hooks, math solver & Q&A response routing
│   └── display_ui.py          # 7-inch display animated face & state/caption renderer (pygame)
├── requirements.txt           # Python dependencies for pi_brain/
└── README.md
```

## How It Came Together: AI Stack, Coral TPU & Voice Setup

### 1. Where the AI Stack Came From
Rather than relying on a single heavy model or a single processor, I split the AI and interaction features across lightweight, purpose-built pieces:
* **Object & Person Detection (FOLLOW_ME):** Built around **Ultralytics YOLOv8n** exported as an **INT8 TensorFlow Lite / EdgeTPU** model so person bounding boxes can drive steering (omega) and distance (v) without needing AprilTags or floor markers.
* **Wake Word, Speech & Q&A (voice_assistant.py):** Designed around **openWakeWord** for local wake-word listening, speech-to-text/text-to-speech (espeak on the bench), a deterministic arithmetic solver for math queries, and a **Gemini** API call (with an offline bench fallback) for quick spoken answers.
* **Face & Status UI (display_ui.py):** Built with **Pygame** on the 7-inch display to show animated eyes and current states (IDLE, LISTENING, THINKING, SPEAKING, FOLLOW_ME).

### 2. Hooking Up the Google Coral USB Accelerator
* **USB 3.0 & Power:** Plugged the **Google Coral USB Accelerator** into a blue USB 3.0 port on the Raspberry Pi 4 so inference isn't bottlenecked by USB 2.0, powered through a dedicated 5V/5A buck supply on the robot.
* **Runtime & Model Flow:** Configured to run quantized **INT8** .tflite EdgeTPU models via the EdgeTPU runtime so the Pi 4's CPU stays free for state management, display rendering, and communication with the Arduino.
* **Current Status:** The Coral TPU and Pi 4 are on the bench, while live camera-to-Coral person tracking will be validated once the **Pi Camera Module 3 Wide** is mounted and wired.

### 3. Getting It Talking & Responding
* **Audio Hardware:** Hooked up a compact **USB microphone** (SuziePi) and **USB speaker** (HONKYOB) to the Raspberry Pi 4, mounting the mic up away from motor vibration and keeping audio prompts short so spoken replies sound natural.
* **Math vs. General Q&A Routing:** Checked incoming prompts for math expressions first so arithmetic is solved reliably, then routed general questions to Gemini for concise 1–2 sentence spoken responses and displayed captions on the 7-inch screen.
