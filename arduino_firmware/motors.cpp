#include "motors.h"
#include "config.h"

struct WheelPID {
  float integral = 0.0f;
  float prevErr  = 0.0f;

  int compute(float target, float actual, float dt) {
    if (fabs(target) < 0.01f) {
      integral = 0.0f;
      prevErr = 0.0f;
      return 0;
    }
    float err = target - actual;
    integral = constrain(integral + err * dt, -1.2f, 1.2f);
    float deriv = (err - prevErr) / dt;
    prevErr = err;

    float out = (PID_KP * err) + (PID_KI * integral) + (PID_KD * deriv);
    return (int)constrain(out, -255.0f, 255.0f);
  }

  void reset() {
    integral = 0.0f;
    prevErr = 0.0f;
  }
};

static WheelPID pidL, pidR;

static void setChannelPWM(uint8_t pwmPin, uint8_t in1, uint8_t in2, int pwm) {
  if (pwm > 0) {
    digitalWrite(in1, HIGH);
    digitalWrite(in2, LOW);
    analogWrite(pwmPin, pwm);
  } else if (pwm < 0) {
    digitalWrite(in1, LOW);
    digitalWrite(in2, HIGH);
    analogWrite(pwmPin, -pwm);
  } else {
    digitalWrite(in1, LOW);
    digitalWrite(in2, LOW);
    analogWrite(pwmPin, 0);
  }
}

void motorsInit() {
  pinMode(PIN_STBY, OUTPUT);
  pinMode(PIN_PWMA, OUTPUT);
  pinMode(PIN_AIN1, OUTPUT);
  pinMode(PIN_AIN2, OUTPUT);
  pinMode(PIN_PWMB, OUTPUT);
  pinMode(PIN_BIN1, OUTPUT);
  pinMode(PIN_BIN2, OUTPUT);
  digitalWrite(PIN_STBY, LOW); // Keep motors locked/safe during boot
}

void motorsEnable(bool enable) {
  digitalWrite(PIN_STBY, enable ? HIGH : LOW);
}

void motorsStop() {
  pidL.reset();
  pidR.reset();
  setChannelPWM(PIN_PWMA, PIN_AIN1, PIN_AIN2, 0);
  setChannelPWM(PIN_PWMB, PIN_BIN1, PIN_BIN2, 0);
}

void motorsDrivePID(float targetV, float targetOmega,
                    float actualVL, float actualVR, float dtSec) {
  float vL_target = targetV - (targetOmega * WHEEL_BASE_M * 0.5f);
  float vR_target = targetV + (targetOmega * WHEEL_BASE_M * 0.5f);

  vL_target = constrain(vL_target, -MAX_WHEEL_SPEED_MS, MAX_WHEEL_SPEED_MS);
  vR_target = constrain(vR_target, -MAX_WHEEL_SPEED_MS, MAX_WHEEL_SPEED_MS);

  int pwmL = pidL.compute(vL_target, actualVL, dtSec);
  int pwmR = pidR.compute(vR_target, actualVR, dtSec);

  setChannelPWM(PIN_PWMA, PIN_AIN1, PIN_AIN2, pwmL);
  setChannelPWM(PIN_PWMB, PIN_BIN1, PIN_BIN2, pwmR);
}
