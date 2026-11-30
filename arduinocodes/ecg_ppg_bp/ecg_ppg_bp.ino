// ESP32 + AD8232 (ECG) + MAX30102 (PPG) acquisition for the ECG / cuffless BP project
//
// Why this sketch replaces the previous combined sketch:
//  - getIR()/getRed() block until a NEW MAX30102 sample arrives, so each loop
//    waited for two sensor samples + delay(10) + the SpO2 algorithm. The real
//    output rate was only ~25 Hz (40 ms per line), far too slow for ECG R-peaks.
//  - This sketch samples the ECG on a fixed 250 Hz clock and drains the MAX30102
//    FIFO without blocking, so ECG and PPG share one clock.
//  - SpO2 / HR / BP are computed in Python (bp_core.py), not here.
//
// Wiring (unchanged):
//   AD8232  OUTPUT -> GPIO34, LO+ -> GPIO18, LO- -> GPIO19, 3.3V, GND
//   MAX30102 VIN -> 3.3V, GND, SDA -> GPIO21, SCL -> GPIO22
//
// Serial 115200 baud, one line every 4 ms:
//   t_ms,ecg,ir,red,lo
//   ecg = 12-bit ADC (0..4095), ir/red = latest MAX30102 counts,
//   lo = 1 when AD8232 reports an electrode off (ecg value is then meaningless)
// Lines starting with '#' are information messages.

#include <Wire.h>
#include "MAX30105.h"

#define ECG_PIN 34
#define LO_PLUS 18
#define LO_MINUS 19

const unsigned long SAMPLE_INTERVAL_US = 4000;   // 250 Hz

MAX30105 particleSensor;
bool ppgOk = false;

unsigned long nextSampleUs = 0;
uint32_t latestIR = 0;
uint32_t latestRed = 0;

void setup() {
  Serial.begin(115200);

  pinMode(LO_PLUS, INPUT);
  pinMode(LO_MINUS, INPUT);
  analogReadResolution(12);
  analogSetPinAttenuation(ECG_PIN, ADC_11db);   // full 0..3.3 V range

  Wire.begin(21, 22);
  ppgOk = particleSensor.begin(Wire, I2C_SPEED_FAST);

  if (ppgOk) {
    // LED power 0x1F, average 4, Red+IR only, 400 Hz raw -> 100 Hz output,
    // 411 us pulse width, 4096 nA ADC range
    particleSensor.setup(0x1F, 4, 2, 400, 411, 4096);
    Serial.println("# MAX30102 OK");
  } else {
    // Do not hang: keep streaming ECG so the ECG side can still be tested
    Serial.println("# MAX30102 NOT FOUND - check SDA=21 SCL=22 3.3V GND");
  }

  Serial.println("# ECG_PPG_V2 fs=250");
  Serial.println("t_ms,ecg,ir,red,lo");

  delay(500);
  nextSampleUs = micros();   // start the clock after setup to avoid catch-up bursts
}

void loop() {
  // Drain the MAX30102 FIFO without blocking
  if (ppgOk) {
    particleSensor.check();
    while (particleSensor.available()) {
      latestIR = particleSensor.getFIFOIR();
      latestRed = particleSensor.getFIFORed();
      particleSensor.nextSample();
    }
  }

  unsigned long now = micros();
  if ((long)(now - nextSampleUs) < 0) {
    return;
  }
  nextSampleUs += SAMPLE_INTERVAL_US;

  // If we fell far behind (e.g. USB stall), resynchronise instead of bursting
  if ((long)(now - nextSampleUs) > (long)(10 * SAMPLE_INTERVAL_US)) {
    nextSampleUs = now + SAMPLE_INTERVAL_US;
  }

  int leadsOff = (digitalRead(LO_PLUS) == HIGH || digitalRead(LO_MINUS) == HIGH) ? 1 : 0;
  int ecgValue = analogRead(ECG_PIN);

  char line[48];
  snprintf(line, sizeof(line), "%lu,%d,%lu,%lu,%d",
           (unsigned long)millis(), ecgValue,
           (unsigned long)latestIR, (unsigned long)latestRed, leadsOff);
  Serial.println(line);
}
