#pragma once
#include <Arduino.h>

void motorsInit();
void motorsEnable(bool enable);
void motorsStop();
void motorsDrivePID(float targetV, float targetOmega,
                    float actualVL, float actualVR, float dtSec);
