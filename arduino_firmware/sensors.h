#pragma once
#include <Arduino.h>

struct SensorData {
  int16_t tofLeftMm;
  int16_t tofCenterMm;
  int16_t tofRightMm;
  float   yawDeg;
  float   velLeftMs;
  float   velRightMs;
};

bool sensorsInit();
void sensorsUpdate(float dtSec, SensorData &out);
