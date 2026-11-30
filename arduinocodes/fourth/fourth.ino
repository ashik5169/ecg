#define ECG_PIN 34
#define LO_PLUS 18
#define LO_MINUS 19

const unsigned long SAMPLE_INTERVAL_US = 4000;  // 250 Hz
unsigned long lastSampleTime = 0;

// Filter constants
const float HP_ALPHA = 0.9876;
const float LP_ALPHA = 0.501;

float previousRaw = 0;
float highPass = 0;
float lowPass = 0;

// R-peak detection
const float R_THRESHOLD = 500.0;
const unsigned long REFRACTORY_MS = 400;

unsigned long lastPeakTime = 0;
bool firstPeak = true;

void setup() {
  Serial.begin(115200);

  pinMode(LO_PLUS, INPUT);
  pinMode(LO_MINUS, INPUT);

  analogReadResolution(12);

  delay(1000);

  Serial.println("Real-Time ECG BPM Started");
}

void loop() {

  unsigned long currentTime = micros();

  if (currentTime - lastSampleTime >= SAMPLE_INTERVAL_US) {

    lastSampleTime += SAMPLE_INTERVAL_US;

    if (digitalRead(LO_PLUS) == LOW &&
        digitalRead(LO_MINUS) == LOW) {

      int rawECG = analogRead(ECG_PIN);

      // High-pass filter
      highPass =
        HP_ALPHA *
        (highPass + rawECG - previousRaw);

      previousRaw = rawECG;

      // Low-pass filter
      lowPass =
        lowPass +
        LP_ALPHA * (highPass - lowPass);

      unsigned long nowMs = millis();

      // Detect R-peak
      if (lowPass > R_THRESHOLD &&
          (nowMs - lastPeakTime) > REFRACTORY_MS) {

        if (firstPeak) {
          lastPeakTime = nowMs;
          firstPeak = false;

          Serial.println("First R-peak detected");
        }

        else {
          unsigned long RR_ms = nowMs - lastPeakTime;

          lastPeakTime = nowMs;

          float RR_sec = RR_ms / 1000.0;

          float BPM = 60.0 / RR_sec;

          // Reject obviously bad values
          if (BPM >= 40 && BPM <= 180) {

            Serial.print("RR = ");
            Serial.print(RR_ms);

            Serial.print(" ms   BPM = ");
            Serial.println(BPM, 1);
          }
        }
      }
    }
  }
}