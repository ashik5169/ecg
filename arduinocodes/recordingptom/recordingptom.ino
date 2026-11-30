#define ECG_PIN 34
#define LO_PLUS 18
#define LO_MINUS 19

const unsigned long SAMPLE_INTERVAL_US = 4000; // 250 Hz

unsigned long lastSampleTime = 0;

void setup() {
  Serial.begin(115200);

  pinMode(LO_PLUS, INPUT);
  pinMode(LO_MINUS, INPUT);

  analogReadResolution(12);

  delay(1000);

  Serial.println("time_ms,ecg");
}

void loop() {

  unsigned long currentTime = micros();

  if (currentTime - lastSampleTime >= SAMPLE_INTERVAL_US) {

    lastSampleTime += SAMPLE_INTERVAL_US;

    // Only record when electrodes are connected
    if (digitalRead(LO_PLUS) == LOW &&
        digitalRead(LO_MINUS) == LOW) {

      int ecgValue = analogRead(ECG_PIN);

      Serial.print(millis());
      Serial.print(",");
      Serial.println(ecgValue);
    }
  }
}