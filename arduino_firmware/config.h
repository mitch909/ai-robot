#pragma once
#include <Arduino.h>

// --- Motor Driver Pins (SparkFun Dual TB6612FNG) ---
constexpr uint8_t PIN_STBY = 4;
constexpr uint8_t PIN_PWMA = 5;   // Left PWM
constexpr uint8_t PIN_AIN1 = 7;   // Left Dir 1
constexpr uint8_t PIN_AIN2 = 8;   // Left Dir 2
constexpr uint8_t PIN_PWMB = 6;   // Right PWM
constexpr uint8_t PIN_BIN1 = 9;   // Right Dir 1
constexpr uint8_t PIN_BIN2 = 10;  // Right Dir 2

// --- Quadrature Encoder Pins (JGA25-371) ---
constexpr uint8_t PIN_ENC_L_A = 2;   // INT0
constexpr uint8_t PIN_ENC_L_B = 11;
constexpr uint8_t PIN_ENC_R_A = 3;   // INT1
constexpr uint8_t PIN_ENC_R_B = 12;

// --- VL53L1X XSHUT Pins & Assigned I2C Addresses ---
constexpr uint8_t PIN_XSHUT_L = A0;
constexpr uint8_t PIN_XSHUT_C = A1;
constexpr uint8_t PIN_XSHUT_R = A2;
constexpr uint8_t ADDR_TOF_L  = 0x30;
constexpr uint8_t ADDR_TOF_C  = 0x31;
constexpr uint8_t ADDR_TOF_R  = 0x32;
constexpr uint8_t ADDR_BNO055 = 0x28;

// --- Robot Geometry & Kinematics ---
constexpr float WHEEL_DIAMETER_M    = 0.065f;  // 65 mm wheels
constexpr float WHEEL_BASE_M        = 0.200f;  // Track width center-to-center
constexpr float TICKS_PER_WHEEL_REV = 495.0f;  // JGA25-371 encoder ticks per rev
constexpr float METERS_PER_TICK     = (PI * WHEEL_DIAMETER_M) / TICKS_PER_WHEEL_REV;

// --- Control Loop & Safety Limits ---
constexpr uint32_t CONTROL_PERIOD_MS   = 20;    // 50 Hz loop
constexpr uint32_t WATCHDOG_TIMEOUT_MS = 250;   // Stop if Pi is silent > 250 ms
constexpr int16_t  TOF_STOP_MM         = 250;   // Front obstacle stop threshold (mm)
constexpr float    MAX_WHEEL_SPEED_MS  = 0.65f;

// --- Dual Velocity PID Gains ---
constexpr float PID_KP = 220.0f;
constexpr float PID_KI = 180.0f;
constexpr float PID_KD = 8.0f;
