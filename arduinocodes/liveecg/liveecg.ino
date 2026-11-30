#define ECG_PIN 34
#define LO_PLUS 18
#define LO_MINUS 19

const unsigned long SAMPLE_INTERVAL_US = 4000;   // 250 Hz
unsigned long lastSampleTime = 0;

// --------------------------------------------------
// FILTER
// --------------------------------------------------

const float HP_ALPHA = 0.9876;
const float LP_ALPHA = 0.501;

float previousRaw = 0;
float highPass = 0;
float lowPass = 0;
float previousFiltered = 0;

// --------------------------------------------------
// R-PEAK DETECTION
// --------------------------------------------------

const unsigned long REFRACTORY_MS = 400;

unsigned long lastPeakTime = 0;
bool firstPeak = true;

// Adaptive threshold
float signalPeak = 600.0;
float noiseLevel = 100.0;
float adaptiveThreshold = 300.0;

// --------------------------------------------------
// BPM AVERAGING
// --------------------------------------------------

const int BPM_COUNT = 5;

float bpmBuffer[BPM_COUNT];

int bpmIndex = 0;
int bpmSamples = 0;

float averageBPM = 0;

// --------------------------------------------------
// SIGNAL QUALITY
// --------------------------------------------------

float absSignalAverage = 0;
const float QUALITY_ALPHA = 0.01;


// --------------------------------------------------
// RESET
// --------------------------------------------------

void resetECGState() {

  firstPeak = true;
  lastPeakTime = 0;

  averageBPM = 0;

  bpmIndex = 0;
  bpmSamples = 0;

  signalPeak = 600.0;
  noiseLevel = 100.0;
  adaptiveThreshold = 300.0;

  previousRaw = 0;
  highPass = 0;
  lowPass = 0;
  previousFiltered = 0;

  absSignalAverage = 0;
}


// --------------------------------------------------
// SETUP
// --------------------------------------------------

void setup() {

  Serial.begin(115200);

  pinMode(LO_PLUS, INPUT);
  pinMode(LO_MINUS, INPUT);

  analogReadResolution(12);

  delay(1000);
}


// --------------------------------------------------
// LOOP
// --------------------------------------------------

void loop() {

  unsigned long currentTime = micros();

  if (currentTime - lastSampleTime < SAMPLE_INTERVAL_US) {
    return;
  }

  lastSampleTime += SAMPLE_INTERVAL_US;


  // ------------------------------------------------
  // ELECTRODE CHECK
  // ------------------------------------------------

  if (digitalRead(LO_PLUS) == HIGH ||
      digitalRead(LO_MINUS) == HIGH) {

    Serial.println("STATUS,DISCONNECTED");

    resetECGState();

    return;
  }


  // ------------------------------------------------
  // READ ECG
  // ------------------------------------------------

  int rawECG = analogRead(ECG_PIN);


  // ------------------------------------------------
  // HIGH-PASS FILTER
  // ------------------------------------------------

  highPass =
    HP_ALPHA *
    (highPass + rawECG - previousRaw);

  previousRaw = rawECG;


  // ------------------------------------------------
  // LOW-PASS FILTER
  // ------------------------------------------------

  lowPass =
    lowPass +
    LP_ALPHA *
    (highPass - lowPass);


  // ------------------------------------------------
  // SIGNAL QUALITY
  // ------------------------------------------------

  float absSignal = abs(lowPass);

  absSignalAverage =
    (1.0 - QUALITY_ALPHA) * absSignalAverage +
    QUALITY_ALPHA * absSignal;

  bool poorSignal = false;

  // Give filter some time after startup
  if (millis() > 2000) {

    if (absSignalAverage < 20 ||
        absSignalAverage > 1200) {

      poorSignal = true;
    }
  }


  // ------------------------------------------------
  // ADAPTIVE THRESHOLD
  // ------------------------------------------------

  float thresholdBeforeUpdate = adaptiveThreshold;

  if (lowPass > thresholdBeforeUpdate) {

    signalPeak =
      0.125 * lowPass +
      0.875 * signalPeak;
  }

  else if (lowPass > 0) {

    noiseLevel =
      0.125 * lowPass +
      0.875 * noiseLevel;
  }


  adaptiveThreshold =
    noiseLevel +
    0.35 * (signalPeak - noiseLevel);


  if (adaptiveThreshold < 150) {
    adaptiveThreshold = 150;
  }


  unsigned long nowMs = millis();


  // ------------------------------------------------
  // UPWARD THRESHOLD CROSSING
  // ------------------------------------------------

  bool thresholdCrossing =

    previousFiltered <= thresholdBeforeUpdate &&
    lowPass > thresholdBeforeUpdate;


  // ------------------------------------------------
  // R-PEAK / RR / BPM
  // ------------------------------------------------

  if (!poorSignal &&
      thresholdCrossing &&
      (nowMs - lastPeakTime) > REFRACTORY_MS) {

    if (firstPeak) {

      lastPeakTime = nowMs;

      firstPeak = false;
    }

    else {

      unsigned long RR_ms =
        nowMs - lastPeakTime;


      // Valid measurement range
      if (RR_ms >= 333 &&
          RR_ms <= 1500) {

        float instantBPM =
          60000.0 / RR_ms;

        lastPeakTime = nowMs;


        // --------------------------------------------
        // SEND EACH NEW HEARTBEAT ONCE
        // --------------------------------------------

        Serial.print("BEAT,");
        Serial.print(RR_ms);
        Serial.print(",");
        Serial.println(instantBPM, 1);


        // --------------------------------------------
        // MOVING AVERAGE BPM
        // --------------------------------------------

        bpmBuffer[bpmIndex] = instantBPM;

        bpmIndex++;

        if (bpmIndex >= BPM_COUNT) {
          bpmIndex = 0;
        }


        if (bpmSamples < BPM_COUNT) {
          bpmSamples++;
        }


        float bpmSum = 0;

        for (int i = 0; i < bpmSamples; i++) {
          bpmSum += bpmBuffer[i];
        }

        averageBPM =
          bpmSum / bpmSamples;
      }

      // Very long interval: resynchronize
      else if (RR_ms > 1500) {

        lastPeakTime = nowMs;
      }
    }
  }


  previousFiltered = lowPass;


  // ------------------------------------------------
  // SERIAL OUTPUT FOR PYTHON
  // ------------------------------------------------

  if (poorSignal) {

    Serial.print("STATUS,POOR_SIGNAL,");
    Serial.println(lowPass, 2);
  }

  else {

    Serial.print("ECG,");
    Serial.print(lowPass, 2);
    Serial.print(",");
    Serial.println(averageBPM, 1);
  }
}