#include "config.h"
#include "sensors.h"
#include "motors.h"

SensorData telemetry = {4000, 4000, 4000, 0.0f, 0.0f, 0.0f};

float cmdV = 0.0f;
float cmdOmega = 0.0f;
uint32_t lastCmdMs = 0;
uint32_t lastLoopMs = 0;

// Fixed-size serial receive buffer (avoids AVR String heap fragmentation)
static char rxBuf[64];
static uint8_t rxIdx = 0;
static bool inPacket = false;

uint8_t computeChecksum(const char *str) {
  uint8_t cs = 0;
  while (*str && *str != '*') {
    cs ^= (uint8_t)(*str++);
  }
  return cs;
}

void parsePacket(char *pkt) {
  // Expected payload inside <...>: M,0.35,-0.20*CS
  char *star = strchr(pkt, '*');
  if (!star) return;

  uint8_t expectedCs = (uint8_t)strtol(star + 1, nullptr, 16);
  *star = '\0';
  if (computeChecksum(pkt) != expectedCs) return;

  if (pkt[0] == 'M' && pkt[1] == ',') {
    char *p1 = pkt + 2;
    char *comma = strchr(p1, ',');
    if (!comma) return;
    *comma = '\0';
    cmdV = atof(p1);
    cmdOmega = atof(comma + 1);
    lastCmdMs = millis();
  }
}

void pollSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '<') {
      inPacket = true;
      rxIdx = 0;
    } else if (c == '>' && inPacket) {
      rxBuf[rxIdx] = '\0';
      parsePacket(rxBuf);
      inPacket = false;
    } else if (inPacket && rxIdx < sizeof(rxBuf) - 1) {
      rxBuf[rxIdx++] = c;
    }
  }
}

void sendTelemetry() {
  char sYaw[10], sVL[10], sVR[10], payload[64];
  dtostrf(telemetry.yawDeg, 0, 1, sYaw);
  dtostrf(telemetry.velLeftMs, 0, 2, sVL);
  dtostrf(telemetry.velRightMs, 0, 2, sVR);

  snprintf(payload, sizeof(payload), "T,%d,%d,%d,%s,%s,%s",
           telemetry.tofLeftMm, telemetry.tofCenterMm, telemetry.tofRightMm,
           sYaw, sVL, sVR);

  uint8_t cs = computeChecksum(payload);
  Serial.print('<');
  Serial.print(payload);
  Serial.print('*');
  if (cs < 0x10) Serial.print('0');
  Serial.print(cs, HEX);
  Serial.println('>');
}

void setup() {
  Serial.begin(115200);
  motorsInit();

  if (!sensorsInit()) {
    Serial.println(F("<ERR,SENSOR_INIT>"));
  }

  motorsEnable(true);
  lastLoopMs = millis();
  Serial.println(F("<READY>"));
}

void loop() {
  pollSerial();

  uint32_t now = millis();
  if (now - lastLoopMs < CONTROL_PERIOD_MS) return;

  float dtSec = (now - lastLoopMs) / 1000.0f;
  lastLoopMs = now;

  // 1. Poll ToF, IMU, and Wheel Encoders
  sensorsUpdate(dtSec, telemetry);

  // 2. Safety & Reflex Gate (Highest Priority)
  float safeV = cmdV;
  float safeOmega = cmdOmega;

  if (now - lastCmdMs > WATCHDOG_TIMEOUT_MS) {
    // Watchdog tripped: Pi silent
    motorsStop();
  } else {
    bool blocked = (telemetry.tofLeftMm < TOF_STOP_MM) ||
                   (telemetry.tofCenterMm < TOF_STOP_MM) ||
                   (telemetry.tofRightMm < TOF_STOP_MM);
    if (blocked && safeV > 0.0f) {
      safeV = 0.0f;
      // Steer away from the closer obstacle side
      safeOmega = (telemetry.tofLeftMm < telemetry.tofRightMm) ? -0.6f : 0.6f;
    }
    // 3. Differential Kinematics & Dual PID
    motorsDrivePID(safeV, safeOmega, telemetry.velLeftMs, telemetry.velRightMs, dtSec);
  }

  // 4. Stream Telemetry to Pi (50 Hz)
  sendTelemetry();
}
