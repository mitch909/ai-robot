#include "sensors.h"
#include "config.h"
#include <Wire.h>
#include <Adafruit_Sensor.h>
#include <Adafruit_BNO055.h>
#include <Adafruit_VL53L1X.h>

static Adafruit_VL53L1X tofL(PIN_XSHUT_L);
static Adafruit_VL53L1X tofC(PIN_XSHUT_C);
static Adafruit_VL53L1X tofR(PIN_XSHUT_R);
static Adafruit_BNO055  bno(55, ADDR_BNO055);

static volatile long ticksL = 0;
static volatile long ticksR = 0;
static long prevTicksL = 0;
static long prevTicksR = 0;

static void isrLeft() {
  if (digitalRead(PIN_ENC_L_B) == HIGH) ticksL++;
  else ticksL--;
}

static void isrRight() {
  // Inverted relative to left motor so forward motion is positive on both wheels
  if (digitalRead(PIN_ENC_R_B) == HIGH) ticksR--;
  else ticksR++;
}

static bool initSingleToF(Adafruit_VL53L1X &tof, uint8_t xshutPin, uint8_t newAddr) {
  digitalWrite(xshutPin, HIGH);
  delay(15);
  if (!tof.begin(newAddr, &Wire)) return false;
  if (!tof.startRanging()) return false;
  tof.setTimingBudget(20); // 20 ms -> 50 Hz updates
  return true;
}

static void readToFNonBlocking(Adafruit_VL53L1X &tof, int16_t &destMm) {
  if (tof.dataReady()) {
    int16_t d = tof.distance();
    if (d > 0) destMm = d;
    else destMm = 4000; // Out of range / clear
    tof.clearInterrupt();
  }
}

bool sensorsInit() {
  Wire.begin();
  Wire.setClock(400000); // 400 kHz Fast I2C

  // 1. Hold all three VL53L1X sensors in hardware reset
  pinMode(PIN_XSHUT_L, OUTPUT);
  pinMode(PIN_XSHUT_C, OUTPUT);
  pinMode(PIN_XSHUT_R, OUTPUT);
  digitalWrite(PIN_XSHUT_L, LOW);
  digitalWrite(PIN_XSHUT_C, LOW);
  digitalWrite(PIN_XSHUT_R, LOW);
  delay(20);

  // 2. Wake one by one and assign unique I2C addresses (0x30, 0x31, 0x32)
  bool ok = true;
  ok &= initSingleToF(tofL, PIN_XSHUT_L, ADDR_TOF_L);
  ok &= initSingleToF(tofC, PIN_XSHUT_C, ADDR_TOF_C);
  ok &= initSingleToF(tofR, PIN_XSHUT_R, ADDR_TOF_R);

  // 3. Initialize BNO055 IMU in NDOF fusion mode
  if (!bno.begin()) ok = false;
  else bno.setExtCrystalUse(true);

  // 4. Attach hardware interrupts for quadrature encoders
  pinMode(PIN_ENC_L_A, INPUT_PULLUP);
  pinMode(PIN_ENC_L_B, INPUT_PULLUP);
  pinMode(PIN_ENC_R_A, INPUT_PULLUP);
  pinMode(PIN_ENC_R_B, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_L_A), isrLeft, RISING);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_R_A), isrRight, RISING);

  return ok;
}

void sensorsUpdate(float dtSec, SensorData &out) {
  // Non-blocking ToF reads
  readToFNonBlocking(tofL, out.tofLeftMm);
  readToFNonBlocking(tofC, out.tofCenterMm);
  readToFNonBlocking(tofR, out.tofRightMm);

  // BNO055 fused heading (Yaw in degrees, 0-360)
  sensors_event_t orient;
  bno.getEvent(&orient, Adafruit_BNO055::VECTOR_EULER);
  out.yawDeg = orient.orientation.x;

  // Atomic read of encoder ticks
  noInterrupts();
  long curL = ticksL;
  long curR = ticksR;
  interrupts();

  long dL = curL - prevTicksL;
  long dR = curR - prevTicksR;
  prevTicksL = curL;
  prevTicksR = curR;

  out.velLeftMs  = (dL * METERS_PER_TICK) / dtSec;
  out.velRightMs = (dR * METERS_PER_TICK) / dtSec;
}
