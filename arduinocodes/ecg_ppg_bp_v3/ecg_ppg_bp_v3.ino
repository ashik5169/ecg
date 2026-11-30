// ESP32 + AD8232 (ECG) + MAX30102 (PPG) acquisition, version 3 (sharper PPG timing)
//
// Same wiring, baud rate and line format as ecg_ppg_bp.ino (V2), so every Python script
// works unchanged with either version. V2 stays in arduinocodes/ecg_ppg_bp/ for rollback.
//
// What changed from V2, and why (2026-11-30):
//  1. MAX30102 FIFO averaging 4 -> 1. The sensor already samples at 400 Hz; V2 averaged
//     every 4 samples, so the PPG value changed only every 10 ms (100 Hz) and each value
//     was an average over 10 ms, which also delays the pulse upstroke. That 10 ms step
//     limited PAT timing (10 ms of PAT = 5 mmHg systolic with the default model). Now a
//     new PPG value arrives every 2.5 ms, faster than the 4 ms (250 Hz) output rate, so
//     every output line carries a fresh PPG value no older than 2.5 ms.
//  2. MAX30102 start-up is retried up to 5 times. On 2026-11-30 the sensor was "NOT FOUND"
//     in 3 of 12 restarts and found on the next restart every time.
//  Everything else (250 Hz ECG clock, non-blocking FIFO drain) is identical to V2.
//
// Wiring:
//   AD8232  OUTPUT -> GPIO34, LO+ -> GPIO18, LO- -> GPIO19, 3.3V -> 3V3, GND
//   MAX30102 VIN -> 3V3, GND, SDA -> GPIO21, SCL -> GPIO22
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
const byte PPG_AVERAGE = 1;                      // V2 used 4
const int PPG_RATE_HZ = 400;                     // sensor sampling rate (as in V2)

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
  for (int attempt = 0; attempt < 5 && !ppgOk; attempt++) {
    if (attempt > 0) delay(100);
    ppgOk = particleSensor.begin(Wire, I2C_SPEED_FAST);
  }

  if (ppgOk) {
    // LED power 0x1F, no averaging, Red+IR only, 400 Hz -> 400 Hz output,
    // 411 us pulse width, 4096 nA ADC range
    particleSensor.setup(0x1F, PPG_AVERAGE, 2, PPG_RATE_HZ, 411, 4096);
    Serial.println("# MAX30102 OK");
  } else {
    // Do not hang: keep streaming ECG so the ECG side can still be tested
    Serial.println("# MAX30102 NOT FOUND - check SDA=21 SCL=22 3.3V GND");
  }

  Serial.println("# ECG_PPG_V3 fs=250 ppg=400");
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
