#define ECG_PIN 34
#define LO_PLUS 18
#define LO_MINUS 19

const unsigned long SAMPLE_INTERVAL_US = 4000;  // 250 Hz
unsigned long lastSampleTime = 0;

// Sampling time
const float dt = 0.004;

// High-pass filter around 0.5 Hz
const float HP_ALPHA = 0.9876;

// Low-pass filter around 40 Hz
const float LP_ALPHA = 0.501;

float previousRaw = 0;
float highPass = 0;
float lowPass = 0;

void setup() {

  Serial.begin(115200);

  pinMode(LO_PLUS, INPUT);
  pinMode(LO_MINUS, INPUT);

  analogReadResolution(12);

  delay(1000);
}

void loop() {

  unsigned long currentTime = micros();

  if (currentTime - lastSampleTime >= SAMPLE_INTERVAL_US) {

    lastSampleTime += SAMPLE_INTERVAL_US;

    // Check electrodes
    if (digitalRead(LO_PLUS) == LOW &&
        digitalRead(LO_MINUS) == LOW) {

      int rawECG = analogRead(ECG_PIN);

      // -------------------------
      // High-pass filter
      // Removes baseline drift
      // -------------------------

      highPass =
        HP_ALPHA *
        (highPass + rawECG - previousRaw);

      previousRaw = rawECG;

      // -------------------------
      // Low-pass filter
      // Removes high-frequency noise
      // -------------------------

      lowPass =
        lowPass +
        LP_ALPHA * (highPass - lowPass);

      // -------------------------
      // Send Raw + Filtered
      // -------------------------

      Serial.print(rawECG);
      Serial.print(",");
      Serial.println(lowPass);
    }
  }
}