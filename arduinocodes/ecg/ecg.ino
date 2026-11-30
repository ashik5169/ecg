// ESP32 + AD8232 ECG Sensor
// ECG Screening System

#define ECG_PIN 34
#define LO_PLUS 18
#define LO_MINUS 19

unsigned long lastSample = 0;

// Sampling frequency ≈ 250 Hz
// 1 second / 250 = 4000 microseconds
const unsigned long sampleInterval = 4000;


void setup() {

  Serial.begin(115200);

  pinMode(LO_PLUS, INPUT);
  pinMode(LO_MINUS, INPUT);

  analogReadResolution(12);

  delay(1000);
}


void loop() {

  if (micros() - lastSample >= sampleInterval) {

    lastSample = micros();


    // Check if electrodes are disconnected
    if (digitalRead(LO_PLUS) == HIGH ||
        digitalRead(LO_MINUS) == HIGH) {

      Serial.println("LEADS_OFF");

    }

    else {

      // Read ECG signal from AD8232
      int ecgValue = analogRead(ECG_PIN);

      // Send only ECG value
      // Python ECG UI reads this
      Serial.println(ecgValue);

    }
  }
}