# ECG + Cuffless Blood Pressure Prototype — complete handoff README

> **For the Claude reading this:** this one file explains the whole `ECG_Project` folder:
> what every file is, what was built, why it was built that way, how it works internally,
> how to run it, and it contains the **full source code of every script** (Appendices A–D).
> If the folder is available, use it. If files are missing, recreate them from the appendices
> exactly, with the same names and paths.
>
> **The working system is `BP_Project/live_monitor.py` + `bp_core.py` + `AI_BP_Dashboard.py`
> + the ESP32 firmware `arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino`.** The user validated it
> against a digital cuff BP machine (section 2). Do not rewrite or "improve" it before it runs
> on the new laptop. Get it running first.

Owner: a student (beginner with command lines) building the ECG + BP module of an
"AI-Based Smart Preventive Health Screening Kiosk". Windows laptop, Python 3.14, Arduino IDE 2,
MATLAB R2018a. README generated: 2026-10-03.

---

## 0. Quick start on a new laptop (do this first)

1. Copy the whole `ECG_Project` folder. **Check that these exist** (they were OneDrive
   sync-error files on the old laptop and may be missing if the copy went through OneDrive):
   `BP_Project/bp_core.py`, `live_monitor.py`, `AI_BP_Dashboard.py`, `hardware_check.py`,
   `bp_calibrate.py`, `arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino`. If any are missing, recreate
   them from Appendix A.
2. Install Python 3 (tick "Add to PATH"), then in cmd:
   ```
   pip install pyserial numpy scipy pandas matplotlib
   ```
3. Plug in the ESP32. If no COM port appears in Device Manager → install the WCH
   **CH9102/CH343** USB-serial driver. Note the port (the old laptop used COM4).
4. The ESP32 already has the right firmware (it is stored on the board). Re-flash only for a
   new board (section 9).
5. Close the Arduino IDE Serial Monitor. Then run:
   ```
   cd /d "<path to>\ECG_Project\BP_Project"
   python hardware_check.py --port COM4
   python live_monitor.py --port COM4
   ```
   The live monitor shows the ECG and PPG graphs plus live values. After 30 s it saves a
   recording and opens the dashboard.

---

## 1. What the system does

```
 Electrodes ──► AD8232 (ECG) ──analog──► ESP32 GPIO34 ─┐
                                                       ├─ 250 Hz stream over USB serial
 Fingertip ───► MAX30102 (PPG, red+IR) ──I2C──► ESP32 ─┘   "t_ms,ecg,ir,red,lo"
                                                       │
                                                       ▼
                         Python on the laptop (BP_Project/)
     live_monitor.py ─ live ECG/PPG graphs + LIVE VALUES panel, records 30 s CSV
           │
           ▼
     bp_core.analyse()  (one shared pipeline)
       ECG  → R peaks → heart rate, RR interval
       PPG  → pulse upstrokes/peaks → pulse rate
       ECG R peak → next PPG upstroke = PAT (pulse arrival time)
       PAT → linear model → SYS / DIA (uncalibrated unless cuff-calibrated)
       red/IR ratio-of-ratios → SpO2
           │
           ▼
     AI_BP_Dashboard.py ─ final screen: ECG + PPG graphs, result box, red "Checks" list
                          + one row appended to BP_Report_v2.csv
```

Principle: higher blood pressure → stiffer arteries → faster pulse wave → **shorter PAT**.
PAT = time from the ECG R peak (the heart's electrical trigger) to the pulse arriving at the
fingertip (steepest rise of the PPG).

## 2. Validated result and test log

User's comparison (2026-09-29, recording `recordings/rec_20260929_012908.csv`), next to a
"Classic" digital cuff monitor at the same sitting:

| Quantity | Prototype | Cuff machine |
|---|---|---|
| Heart rate (ECG) | 81 BPM (RR 743 ms) | (partly hidden in photo) |
| Pulse rate (PPG) | 91 BPM | |
| SpO2 | 99 % | n/a |
| PAT | 236 ms (30 beats) | n/a |
| Blood pressure | **127 / 83 mmHg** (uncalibrated, "Elevated / Stage 1") | **129 / 91 mmHg** |

All dashboard runs so far (`BP_Project/BP_Report_v2.csv`, all uncalibrated):

| Recording | HR | RR ms | SpO2 | PAT ms | BP |
|---|---|---|---|---|---|
| rec_20260928_215222 (bad ECG, before fixing pads) | – | – | 99 | – | – |
| rec_20260929_011418 | 84 | 713 | – | – | – |
| rec_20260929_011928 | 91 | 657 | 94 | 308 | 91/65 |
| rec_20260929_012103 | 77 | 778 | 88 | 264 | 113/76 |
| rec_20260929_012510 | 83 | 720 | 88 | 318 | 86/63 |
| rec_20260929_012633 | 80 | 752 | 89 | 246 | 122/81 |
| rec_20260929_012723 | 79 | 763 | 99 | 240 | 125/82 |
| **rec_20260929_012908** | **81** | **743** | **99** | **236** | **127/83** ← cuff 129/91 |
| rec_20260929_140630 | 86 | 696 | 93 | 270 | 110/75 |
| rec_20260929_142830 | 89 | 672 | 99 | 246 | 122/81 |

Honest notes:
- SYS was within 2 mmHg and DIA 8 mmHg low in the one cuff comparison. That is one
  comparison, not a validation study.
- Runs vary (PAT 236–318 ms). The early runs had poor finger contact or motion; the BP follows
  PAT directly. Per-person calibration (`bp_calibrate.py`) is the next accuracy step.
- SpO2 sometimes read 88–94 %, which is uncalibrated ratio-of-ratios noise from finger
  pressure or motion, not real desaturation. Sit still and rest the finger lightly.
- PPG pulse rate can differ from ECG HR when the PPG has motion artifacts. Trust the ECG HR
  when its graph is clean.

## 3. Hardware and wiring

| Part | Pin | ESP32 |
|---|---|---|
| AD8232 | OUTPUT | GPIO34 (ADC, 11 dB attenuation, 12-bit) |
| AD8232 | LO+ / LO− | GPIO18 / GPIO19 |
| AD8232 | 3.3V / GND | 3V3 / GND (leave SDN unconnected) |
| MAX30102 | VIN / GND | 3V3 / GND |
| MAX30102 | SDA / SCL | GPIO21 / GPIO22 |

- Board: "ESP32 Dev Module" (FQBN `esp32:esp32:esp32`, core 3.3.x), USB chip **CH9102**.
- Electrodes: RA under the right collarbone, LA under the left collarbone, **RL (green) on the
  right lower abdomen**. RL is what cancels mains hum. Use fresh gel pads.
- Arduino library: "SparkFun MAX3010x Pulse and Proximity Sensor Library" v1.1.2.

## 4. History: what was wrong and what was changed

The project was originally built over many chat sessions by copy-pasting code. A review found
the following (also in `BP_Project/FIXES.md`, Appendix D):

**Firmware**
1. The old combined ECG+PPG sketch called `particleSensor.getIR()` and `getRed()`. Each
   **blocks until a new MAX30102 sample arrives**. With `delay(10)` and the SpO2 routine, the
   real rate was **25 Hz** (every CSV row 40 ms apart), so QRS complexes were missed. That
   sketch was never saved in the folder.
2. Fix: `ecg_ppg_bp.ino` uses a fixed 250 Hz micros() clock for the ECG and drains the
   MAX30102 FIFO **without blocking**. HR/SpO2/BP moved to Python.
3. Before flashing it, the ESP32 held an unknown 500000-baud sketch (`E,`/`P,`/`U,` lines).
   It was dumped to `arduinocodes/firmware_backup/…bin` (full 4 MB flash) so it can be
   restored.

**Python (old BP scripts)**
4. Dashboards assumed `fs = 1000` (others `fs = 100`) while the data was 25 Hz, so all
   filters, peak distances and times were wrong. The old "92 BPM, PAT 0.332 s, 118/79" came
   from that mismatch.
5. **The PPG polarity was inverted:** MAX30102 reflected-light counts *drop* when the pulse
   arrives, and the old code picked the troughs.
6. Hidden defaults: `PAT = 0.3` when nothing was found → always ~120/80. SpO2 was clipped to
   90–100. One "demo" script printed fixed numbers.
7. `sensor_monitor.py` read one line per animation frame and fell behind.
8. A blocking `serial.readline()` **hangs forever with the CH9102 driver**. All current
   scripts poll `in_waiting` and `read(n)` instead.

**MATLAB (dataset model, optional)**
9. The UCI Cuff-Less BP dataset (`Part_1.mat`) is **125 Hz**, not 1000 Hz. Each cell is 3×L:
   **row 1 = PPG, row 2 = ABP (mmHg), row 3 = ECG**. The old scripts used PPG as "ECG", ECG as
   "PPG", and `ECG_processing.m` used ABP as "ECG". Verified: beats 61 samples apart →
   123 BPM at 125 Hz, matching the ABP trace.
10. The fusion step paired features with **another record's BP labels** (2986 label rows
    indexed with positions from a 2711-row list). Old model results (SBP RMSE 20–24, R≈0.2)
    are invalid. Fixed: `BP_dataset_v2.m` + `BP_model_training_v2.m` (not yet run in MATLAB).

**Hardware diagnosis**
11. AD8232 LED not blinking: a live capture showed LO+/LO− tripping together at exactly
    **50 Hz** and the ADC stuck at 4095. That is mains hum swamping the amplifier. Fixed
    physically with fresh pads, RL attached, the plug fully inserted and the charger unplugged.

## 5. How the pipeline works (`bp_core.py`)

All current scripts import this one module, so the numbers are always computed the same way.

- **Loading:** `load_recording(csv)` reads `t_ms,ecg,ir,red,lo` (and the old
  `Time,ECG,PPG_IR,PPG_RED,SpO2,HR`). `fs` = 1 / median(Δt), never assumed.
- **ECG R peaks (Pan-Tompkins style):**
  - Bandpass 5–15 Hz (QRS) and 0.5–40 Hz (display), Butterworth order 3, `filtfilt`.
  - Envelope = 150 ms moving mean of the squared derivative.
  - Threshold = median + 0.3·(98th percentile − median). Minimum spacing 300 ms.
  - Polarity is auto-detected. Each candidate is refined to the apex within ±80 ms.
- **RR cleaning:** keep 0.33–1.5 s and within ±25 % of the median.
- **PPG:** pulse = bandpass 0.5–8 Hz of **−IR**. Upstrokes = peaks of the derivative above
  its 75th percentile. Systolic peaks via `find_peaks` (prominence 0.3·std).
- **PAT:** for each R peak, the first upstroke within **100–500 ms**. Then take the median,
  rejecting beats more than 60 ms from the median.
- **SpO2:** 4 s windows with 50 % overlap. AC = peak-to-peak of the 0.5–5 Hz band, DC =
  0.3 Hz lowpass. R = (AC_red/DC_red)/(AC_ir/DC_ir). SpO2 = −45.060R² + 30.354R + 94.845
  (Maxim curve). Windows with IR DC < 50 000 (no finger) are skipped. Median of valid windows.
- **BP model:** `SYS = SYS0 − 500·(PAT − PAT0)`, `DIA = DIA0 − 250·(PAT − PAT0)` (PAT in s).
  Default: PAT0 0.25 s ↔ 120/80, labelled "uncalibrated". `bp_calibrate.py --sys --dia`
  stores the person's own point in `bp_calibration.json` (none exists yet). Categories: Low
  (<90 or <60), Normal, Elevated/Stage 1 (≥130 or ≥80), High (≥140 or ≥90).
- **Quality gate:** the ECG is not OK if fs < 100 Hz, more than 20 % of samples are clipped
  (≥4090 or ≤5), more than 20 % are leads-off, or the RR intervals are irregular. Then
  HR/PAT/BP are withheld.
- **Show-everything mode** (`analyse(rec, force=True)`), which the user explicitly asked for:
  withheld values are still computed and listed in `res["low_quality"]`. The dashboard shows
  `[LOW QUALITY]` and the live panel shows `*`. This is the default; the
  `AI_BP_Dashboard.py --strict` flag hides them.

**`live_monitor.py` internals:** a `Reader` thread polls the port and parses
`t_ms,ecg,ir,red,lo` lines into a list. A matplotlib `FuncAnimation` runs every 100 ms and
plots the last 5 s (raw ECG, inverted IR). Every 2 s it runs `analyse(force=True)` on the last
10 s to update the LIVE VALUES panel. It closes after `--seconds` (default 30), writes
`recordings/rec_YYYYmmdd_HHMMSS.csv`, then calls `AI_BP_Dashboard.show(path)`.
`hardware_check.open_port()` opens the port in a thread with a 5 s timeout, so a locked port
gives a message instead of a freeze.

## 6. Complete file inventory

Status key: **CURRENT** = part of the working system · **ECG-APP** = earlier ECG-only
screening app (separate, works with `liveecg.ino`) · **LEGACY** = superseded and has known bugs
(do not use; code kept in Appendix C for reference) · **DATA** = data or results (not code).

### `ECG_Project/` (root)
| File | Status | What it is |
|---|---|---|
| CLAUDE.md | CURRENT | Short handoff notes, auto-read by Claude Code |
| PROJECT_HANDOFF_README.md | CURRENT | This file |
| .gitignore | CURRENT | Ignores Part_1.mat, data.zip, \_\_pycache\_\_, recordings |
| ECG_BP_update.zip | DATA | Zip of the new/changed files made for the first transfer |
| README.md, VERIFICATION.md | ECG-APP | Docs of the ECG-only app (Appendix D) |
| ecg_live.py | ECG-APP | Tkinter 20-second ECG screening UI: BPM, RR, rhythm regularity, screening comment. Needs `liveecg.ino` firmware. `python ecg_live.py --port COM4` |
| ecg_support.py | ECG-APP | Partial-line serial reader, JSON result saving |
| ecg_features.py | ECG-APP | Research-only ECG features from the live stream |
| ecg_intervals.py | ECG-APP | Offline interval arithmetic from manually reviewed annotations |
| ecg_record.py | ECG-APP | 60 s raw ECG recorder for `recordingptom.ino` (`time_ms,ecg`) |
| test_ecg.py | ECG-APP | Unit tests: `python -m unittest -v` |
| requirements.txt | ECG-APP | `pyserial` only (the BP system also needs numpy scipy pandas matplotlib) |
| ecg_data.csv, ecg_data_relaxed.csv | DATA | Raw ECG recordings (Sept 10/12, 250 Hz) |
| ecg_results.csv, results/*.json | DATA | ECG-app screening results |
| matlab.mat, matlabrelax.mat | DATA | MATLAB workspaces from the September ECG analysis |
| inspection_hashes.json | DATA | SHA-256 of the original files at the first review |
| python | DATA | Stray console output text (not code) |
| Part_1.mat | DATA | 851 MB UCI dataset part 1 (duplicate of BP_Project/Part_1.mat) |
| \_\_pycache\_\_/ | DATA | Python bytecode cache, safe to delete |

### `ECG_Project/arduinocodes/`
| File | Status | What it is |
|---|---|---|
| ecg_ppg_bp/ecg_ppg_bp.ino | **CURRENT** | Firmware on the ESP32 now: 250 Hz ECG + MAX30102, `t_ms,ecg,ir,red,lo`, 115200 baud |
| firmware_backup/esp32_before_ecg_ppg_bp_2026-09-28.bin | DATA | 4 MB flash dump of the previous unknown sketch (restore only) |
| liveecg/liveecg.ino | ECG-APP | Firmware for `ecg_live.py` (`ECG,`/`BEAT,`/`STATUS,` lines) |
| recordingptom/recordingptom.ino | ECG-APP | Firmware for `ecg_record.py` (`time_ms,ecg`) |
| ecg/ecg.ino | LEGACY | Raw ECG value per line, `LEADS_OFF` text |
| fourth, secondtwoline, thirdrpeak | LEGACY | Early ECG experiments (secondtwoline = thirdrpeak, identical) |

> Only one sketch can be on the ESP32 at a time. The BP system needs `ecg_ppg_bp.ino`.
> To use `ecg_live.py` again, flash `liveecg.ino`, and flash `ecg_ppg_bp.ino` back afterwards.

### `ECG_Project/BP_Project/`
| File | Status | What it is |
|---|---|---|
| **live_monitor.py** | **CURRENT** | Main program: live view + recording + dashboard |
| **bp_core.py** | **CURRENT** | Shared processing pipeline |
| **AI_BP_Dashboard.py** | **CURRENT** | Final dashboard (`--strict` option) |
| **hardware_check.py** | **CURRENT** | 15 s diagnostic + `open_port()` |
| **bp_calibrate.py** | **CURRENT** | Per-person cuff calibration → `bp_calibration.json` |
| FIXES.md | CURRENT | Flaw list (Appendix D) |
| BP_dataset_v2.m, BP_model_training_v2.m | CURRENT (MATLAB) | Corrected dataset builder + honest training (not yet run) |
| recordings/rec_*.csv | DATA | Every live_monitor recording (`t_ms,ecg,ir,red,lo`, 250 Hz) |
| recordings/rec_20260928_215222_dashboard.png | DATA | Dashboard of the first (bad-ECG) recording |
| BP_Report_v2.csv | DATA | One row per dashboard run (section 2) |
| \_\_pycache\_\_/ | DATA | Bytecode cache, safe to delete |
| Part_1.mat | DATA | UCI Cuff-Less BP dataset part 1, 3000 records (125 Hz; rows PPG/ABP/ECG) |
| extracted_signals.mat | DATA | Record 1 channels (Channel_1 = PPG, Channel_2 = ABP, Channel_3 = ECG) |
| live_data.csv, patient_test_01.csv | DATA | Old 25 Hz recordings from the blocking firmware (unusable for PAT) |
| BP_Report.csv | DATA | Old report (numbers came from the fs bug) |
| sensor_monitor.py | LEGACY | Old live plot/recorder (per-frame readline, wrong fs) |
| pat_analysis.py, BP_estimation.py, final_BP_system.py | LEGACY | Old PAT/BP attempts (fs = 100, non-inverted PPG, hidden defaults) |
| AI_BP_monitor.py, AI_BP_Final.py, PPG_processing.py | LEGACY | Old analysis scripts (fs = 1000 / 100) |
| simple_report_dashboard.py, final_dashboard.py | LEGACY | Old dashboard variants |
| extract_signals.m, BP_processing.m | LEGACY | First dataset inspection (assumed Fs = 1000) |
| ECG_processing.m | LEGACY | Used the ABP row as "ECG" |
| ECG_feature_extraction.m, PPG_feature_extraction.m | LEGACY | Swapped channels, Fs = 1000 |
| BP_dataset_generation.m, ECG_PPG_feature_fusion.m | LEGACY | Mis-aligned labels |
| BP_feature_extraction.m | LEGACY | Overwritten with fusion code (the original ABP-label script was lost) |
| BP_model_training.m, BP_final_model_training.m, Fusion_BP_Model_Training.m | LEGACY | Trained on wrong features/labels |
| BP_Testing.m, BP_Model_Evaluation.m, BP_Final_Test_Evaluation.m, Fusion_BP_Model_Evaluation.m | LEGACY | Evaluations of those models |
| *.mat (BP_features, BP_labels, BP_model, BP_training_dataset, ECG_features, PPG_features, ECG_PPG_Fusion_Dataset, Final_BP_Model, Fusion_BP_Model, *_Performance, *test_indices) | DATA (invalid) | Outputs of the legacy MATLAB scripts |

## 7. How to run (Windows cmd)

```
pip install pyserial numpy scipy pandas matplotlib
cd /d "<path to>\ECG_Project\BP_Project"
python hardware_check.py
python live_monitor.py
```
- `python live_monitor.py --port COM5 --seconds 60` — another port / a longer recording.
- `python AI_BP_Dashboard.py` — re-open the newest recording (`--strict` hides low-quality values).
- `python AI_BP_Dashboard.py recordings\rec_20260929_012908.csv` — open a specific recording.
- `python bp_calibrate.py --sys 129 --dia 91` — cuff reading taken just before the newest recording.
- The Arduino Serial Monitor/Plotter must be closed (it locks the COM port).

## 8. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| "Cannot open COMx" or a freeze | Serial Monitor open / wrong port → close the IDE, check Device Manager |
| No COM port at all | Install the CH9102/CH343 driver; try another USB cable (some are charge-only) |
| Garbage characters | Wrong baud or a different sketch → flash `ecg_ppg_bp.ino` |
| ~25 lines/s instead of ~250 | Old blocking firmware on the board |
| Leads-off flickering at ~50 Hz, ECG stuck at 4095 | Mains hum: fresh pads, RL attached, plug fully in, charger unplugged, sit still |
| ECG flat | AD8232 unpowered / SDN low / OUTPUT not on GPIO34 |
| IR < 50 000 / "NO FINGER" | Rest the fingertip lightly over the window, cover it from light |
| SpO2 < 95 with no symptoms | Finger pressure/motion; re-record sitting still |
| `[LOW QUALITY]` / `*` | Shown on request but not trustworthy, see the red "Checks" list |
| `ModuleNotFoundError` | `pip install pyserial numpy scipy pandas matplotlib` |

## 9. Flashing the firmware (only for a new/different ESP32)

Arduino IDE → Boards Manager: install "esp32 by Espressif". Library Manager: install
"SparkFun MAX3010x Pulse and Proximity Sensor Library". Open
`arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino`, select "ESP32 Dev Module" and the COM port, then
Upload. The Serial Monitor at 115200 should show `# MAX30102 OK`, `# ECG_PPG_V2 fs=250`, then
lines like `12345,2048,101234,82345,0`. Close the Serial Monitor before running Python.
CLI alternative: `arduino-cli compile --upload -p COM4 --fqbn esp32:esp32:esp32 <sketch folder>`.

## 10. How to help this user

- Give exact copy-paste commands for Windows cmd, one command per block.
- Give complete files, not line-replacement snippets.
- Explain step by step and plainly. The user is a student.
- Be honest: label uncalibrated or low-quality values and never invent numbers. This is a
  prototype, not a medical device.
- Pitfall when editing from bash on this machine: `\n` inside heredocs turned into real
  newlines and broke Python strings. Use the Write/Edit tools for code.

---

# Appendix A — CURRENT working system (recreate these exactly)

## `arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino`

```cpp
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
```

## `BP_Project/bp_core.py`

```python
"""Shared ECG + PPG processing for the cuffless BP prototype.

Every script (live monitor, dashboard) uses these functions so that the
sampling rate, filters, peak detection, PAT and BP formula are identical.

Key rules this module enforces (all were broken in earlier scripts):
  * The sampling rate is measured from the timestamps, never assumed.
  * MAX30102 raw IR/RED counts DROP at each heartbeat (more blood absorbs more
    light), so the pulse waveform is the inverted raw signal.
  * PAT is measured from the ECG R peak to the steepest upstroke of the next
    PPG pulse, inside a physiological window.
  * No hidden defaults: if PAT or HR cannot be measured the result says so,
    instead of silently reporting 120/80.
  * BP from PAT needs a one-time cuff calibration per person; without it the
    number is labelled UNCALIBRATED.
"""

import json
import os

import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt, find_peaks

HERE = os.path.dirname(os.path.abspath(__file__))
CALIBRATION_FILE = os.path.join(HERE, "bp_calibration.json")

# PAT search window after each R peak (seconds)
PAT_MIN_S = 0.10
PAT_MAX_S = 0.50

# Population default used only when no calibration exists
DEFAULT_CALIBRATION = {
    "pat0_s": 0.25,       # typical ECG-to-PPG-upstroke delay at a fingertip
    "sys0": 120.0,
    "dia0": 80.0,
    # mmHg change per second of PAT change (shorter PAT -> higher BP)
    "sys_slope": -500.0,
    "dia_slope": -250.0,
    "calibrated": False,
}

FINGER_IR_MIN = 50000      # IR DC below this means no finger on MAX30102
MIN_ECG_FS = 100           # below this R-peak timing is not trustworthy


# ------------------------------------------------------------------
# Loading
# ------------------------------------------------------------------

def load_recording(path):
    """Load a recording CSV (new t_ms,ecg,ir,red,lo format or the old
    Time,ECG,PPG_IR,PPG_RED,SpO2,HR format) into a dict of numpy arrays."""
    data = pd.read_csv(path, comment="#")
    cols = {c.lower(): c for c in data.columns}

    def col(*names):
        for n in names:
            if n.lower() in cols:
                return pd.to_numeric(data[cols[n.lower()]], errors="coerce").to_numpy(float)
        return None

    t_ms = col("t_ms", "Time")
    ecg = col("ecg")
    ir = col("ir", "PPG_IR")
    red = col("red", "PPG_RED")
    lo = col("lo")
    if lo is None:
        lo = np.zeros(len(data))

    ok = np.isfinite(t_ms) & np.isfinite(ecg) & np.isfinite(ir) & np.isfinite(red)
    rec = {
        "t": (t_ms[ok] - t_ms[ok][0]) / 1000.0,
        "ecg": ecg[ok],
        "ir": ir[ok],
        "red": red[ok],
        "lo": lo[ok] > 0,
    }
    rec["fs"] = measure_fs(rec["t"])
    return rec


def measure_fs(t):
    """Sampling rate from timestamps in seconds."""
    if len(t) < 3:
        return 0.0
    dt = np.median(np.diff(t))
    return float(1.0 / dt) if dt > 0 else 0.0


# ------------------------------------------------------------------
# Filters
# ------------------------------------------------------------------

def bandpass(x, low, high, fs, order=3):
    nyq = fs / 2.0
    high = min(high, 0.9 * nyq)
    b, a = butter(order, [low / nyq, high / nyq], btype="band")
    return filtfilt(b, a, x)


def lowpass(x, cutoff, fs, order=2):
    nyq = fs / 2.0
    b, a = butter(order, min(cutoff / nyq, 0.9), btype="low")
    return filtfilt(b, a, x)


# ------------------------------------------------------------------
# ECG
# ------------------------------------------------------------------

def detect_r_peaks(ecg, fs):
    """Pan-Tompkins style R-peak detector. Returns (filtered_ecg, peak_indices).

    Polarity is detected automatically, so reversed electrode leads still work.
    """
    x = ecg - np.median(ecg)
    qrs = bandpass(x, 5.0, 15.0, fs)
    display = bandpass(x, 0.5, 40.0, fs)

    # QRS energy envelope
    energy = np.gradient(qrs) ** 2
    win = max(1, int(0.15 * fs))
    envelope = np.convolve(energy, np.ones(win) / win, mode="same")

    # Threshold from robust statistics of the envelope
    thr = np.median(envelope) + 0.3 * (np.percentile(envelope, 98) - np.median(envelope))
    cand, _ = find_peaks(envelope, height=thr, distance=int(0.30 * fs))

    # Polarity: are R waves the tallest positive or negative excursions?
    if len(cand):
        pos = np.median([display[max(0, c - win):c + win].max() for c in cand])
        neg = -np.median([display[max(0, c - win):c + win].min() for c in cand])
        if neg > pos:
            display = -display

    # Refine each candidate to the true R apex in the displayed ECG
    half = int(0.08 * fs)
    peaks = []
    for c in cand:
        lo, hi = max(0, c - half), min(len(display), c + half)
        p = lo + int(np.argmax(display[lo:hi]))
        if not peaks or p - peaks[-1] > int(0.30 * fs):
            peaks.append(p)
    return display, np.array(peaks, dtype=int)


def clean_rr(peaks, fs):
    """RR intervals in seconds with obvious missed/extra beats removed."""
    if len(peaks) < 3:
        return np.array([])
    rr = np.diff(peaks) / fs
    rr = rr[(rr > 0.33) & (rr < 1.5)]          # 40..180 BPM
    if len(rr) < 2:
        return rr
    med = np.median(rr)
    return rr[np.abs(rr - med) < 0.25 * med]


# ------------------------------------------------------------------
# PPG
# ------------------------------------------------------------------

def ppg_pulse_signal(ir, fs, invert=True):
    """Pulsatile PPG (AC) waveform, systolic peaks pointing up."""
    x = -ir if invert else ir
    return bandpass(x - np.mean(x), 0.5, 8.0, fs)


def detect_ppg_upstrokes(ppg, fs):
    """Index of the steepest upstroke of every pulse (robust PAT marker)
    and of every systolic peak."""
    slope = np.gradient(ppg)
    thr = np.percentile(slope, 75)
    up, _ = find_peaks(slope, height=thr, distance=int(0.33 * fs))
    peaks, _ = find_peaks(ppg, distance=int(0.33 * fs),
                          prominence=0.3 * np.std(ppg))
    return up, peaks


def compute_pat(r_peaks, ppg_marks, fs):
    """PAT for each R peak = time to the first PPG upstroke inside the window."""
    pats = []
    pairs = []
    for r in r_peaks:
        lo = r + int(PAT_MIN_S * fs)
        hi = r + int(PAT_MAX_S * fs)
        c = ppg_marks[(ppg_marks >= lo) & (ppg_marks <= hi)]
        if len(c):
            pats.append((c[0] - r) / fs)
            pairs.append((r, c[0]))
    pats = np.array(pats)
    if len(pats) >= 3:
        med = np.median(pats)
        keep = np.abs(pats - med) < 0.06          # reject beats >60 ms off median
        pats = pats[keep]
        pairs = [p for p, k in zip(pairs, keep) if k]
    return pats, pairs


def estimate_spo2(ir, red, fs, window_s=4.0):
    """Ratio-of-ratios SpO2 over sliding windows (Maxim reference curve).
    Returns (median_spo2, n_windows). Uncalibrated for this sensor/enclosure."""
    n = int(window_s * fs)
    if len(ir) < n or n < 10:
        return None, 0
    ir_ac = bandpass(ir, 0.5, 5.0, fs)
    red_ac = bandpass(red, 0.5, 5.0, fs)
    ir_dc = lowpass(ir, 0.3, fs)
    red_dc = lowpass(red, 0.3, fs)
    values = []
    for s in range(0, len(ir) - n + 1, n // 2):
        e = s + n
        if np.mean(ir_dc[s:e]) < FINGER_IR_MIN:
            continue
        a_ir = np.ptp(ir_ac[s:e])
        a_red = np.ptp(red_ac[s:e])
        if a_ir <= 0:
            continue
        r = (a_red / np.mean(red_dc[s:e])) / (a_ir / np.mean(ir_dc[s:e]))
        spo2 = -45.060 * r * r + 30.354 * r + 94.845
        if 70 <= spo2 <= 100.5:
            values.append(min(spo2, 100.0))
    if not values:
        return None, 0
    return float(np.median(values)), len(values)


# ------------------------------------------------------------------
# BP
# ------------------------------------------------------------------

def load_calibration():
    if os.path.exists(CALIBRATION_FILE):
        with open(CALIBRATION_FILE) as f:
            cal = dict(DEFAULT_CALIBRATION)
            cal.update(json.load(f))
            return cal
    return dict(DEFAULT_CALIBRATION)


def save_calibration(pat_s, sys_mmhg, dia_mmhg):
    cal = dict(DEFAULT_CALIBRATION)
    cal.update({"pat0_s": float(pat_s), "sys0": float(sys_mmhg),
                "dia0": float(dia_mmhg), "calibrated": True})
    with open(CALIBRATION_FILE, "w") as f:
        json.dump(cal, f, indent=2)
    return cal


def estimate_bp(pat_s, cal=None):
    """Linear PAT model around a calibration point. Returns (sys, dia)."""
    cal = cal or load_calibration()
    d = pat_s - cal["pat0_s"]
    sys_bp = cal["sys0"] + cal["sys_slope"] * d
    dia_bp = cal["dia0"] + cal["dia_slope"] * d
    return float(sys_bp), float(dia_bp)


def bp_category(sys_bp, dia_bp):
    if sys_bp < 90 or dia_bp < 60:
        return "Low BP"
    if sys_bp >= 140 or dia_bp >= 90:
        return "High BP"
    if sys_bp >= 130 or dia_bp >= 80:
        return "Elevated / Stage 1"
    return "Normal BP"


# ------------------------------------------------------------------
# Full analysis
# ------------------------------------------------------------------

def analyse(rec, invert_ppg=True, force=False):
    """Run the whole pipeline. Returns a result dict with values and warnings.

    force=True ("show everything" test mode): values that failed the quality
    checks are still computed from whatever was detected, and their names are
    listed in res["low_quality"] so the display can mark them.
    """
    fs = rec["fs"]
    warnings = []
    res = {"fs": fs, "duration_s": float(rec["t"][-1]) if len(rec["t"]) else 0.0,
           "warnings": warnings}

    if fs < MIN_ECG_FS:
        warnings.append(f"Sampling rate is only {fs:.0f} Hz. ECG needs >= {MIN_ECG_FS} Hz; "
                        "re-record with arduinocodes/ecg_ppg_bp firmware.")

    lo_frac = float(np.mean(rec["lo"])) if len(rec["lo"]) else 0.0
    res["leads_off_pct"] = 100 * lo_frac
    if lo_frac > 0.05:
        warnings.append(f"ECG electrodes were off for {100 * lo_frac:.0f}% of the recording.")

    sat = float(np.mean((rec["ecg"] >= 4090) | (rec["ecg"] <= 5)))
    res["ecg_saturation_pct"] = 100 * sat
    if sat > 0.02:
        warnings.append(f"ECG ADC saturated in {100 * sat:.0f}% of samples "
                        "(noise, loose cable or movement).")

    ir_dc = float(np.median(rec["ir"]))
    res["finger_detected"] = ir_dc >= FINGER_IR_MIN
    if not res["finger_detected"]:
        warnings.append("No finger on MAX30102 (IR level too low).")

    ecg_f, r_peaks = detect_r_peaks(rec["ecg"], fs)
    rr = clean_rr(r_peaks, fs)
    # Quality gate: a clipped / leads-off ECG gives noise "beats" - never use it
    ecg_ok = fs >= MIN_ECG_FS and sat <= 0.20 and lo_frac <= 0.20
    if len(r_peaks) >= 3 and len(rr) < 0.7 * (len(r_peaks) - 1):
        ecg_ok = False
        warnings.append("ECG beat intervals are irregular (noise, not heartbeats).")
    res["ecg_ok"] = ecg_ok
    res.update(ecg_filtered=ecg_f, r_peaks=r_peaks)
    if len(rr) >= 3 and ecg_ok:
        res["hr_bpm"] = 60.0 / float(np.mean(rr))
        res["rr_ms"] = 1000.0 * float(np.mean(rr))
        res["rr_variability_pct"] = 100.0 * float(np.std(rr) / np.mean(rr))
    else:
        res["hr_bpm"] = res["rr_ms"] = res["rr_variability_pct"] = None
        if ecg_ok:
            warnings.append("Not enough clean heartbeats in the ECG.")
        elif fs >= MIN_ECG_FS:
            warnings.append("ECG quality too poor for heart rate / PAT - fix electrodes.")

    ppg = ppg_pulse_signal(rec["ir"], fs, invert=invert_ppg)
    up, ppg_peaks = detect_ppg_upstrokes(ppg, fs)
    res.update(ppg_filtered=ppg, ppg_peaks=ppg_peaks, ppg_upstrokes=up)
    ppg_rr = clean_rr(ppg_peaks, fs)
    res["ppg_hr_bpm"] = 60.0 / float(np.mean(ppg_rr)) if len(ppg_rr) >= 3 else None

    if res["hr_bpm"] and res["ppg_hr_bpm"] and abs(res["hr_bpm"] - res["ppg_hr_bpm"]) > 10:
        warnings.append(f"ECG HR ({res['hr_bpm']:.0f}) and PPG HR ({res['ppg_hr_bpm']:.0f}) "
                        "disagree - one signal is noisy.")

    pats, pairs = compute_pat(r_peaks, up, fs)
    res["pat_pairs"] = pairs
    res["pat_beats"] = len(pats)
    cal = load_calibration()
    res["calibrated"] = bool(cal["calibrated"])
    if len(pats) >= 5 and ecg_ok and res["finger_detected"]:
        res["pat_s"] = float(np.median(pats))
        res["sys"], res["dia"] = estimate_bp(res["pat_s"], cal)
        res["bp_status"] = bp_category(res["sys"], res["dia"])
        if not cal["calibrated"]:
            warnings.append("BP is UNCALIBRATED (population default). Run bp_calibrate.py "
                            "with a cuff reading for this person.")
    else:
        res["pat_s"] = res["sys"] = res["dia"] = None
        res["bp_status"] = "Not measured"
        if fs < MIN_ECG_FS:
            warnings.append("BP not estimated: PAT timing is meaningless at this sampling rate.")
        elif not ecg_ok:
            warnings.append("BP not estimated: PAT needs a clean ECG R peak.")
        elif not res["finger_detected"]:
            warnings.append("BP not estimated: no finger on the MAX30102.")
        else:
            warnings.append(f"Only {len(pats)} valid ECG-PPG beat pairs; BP not estimated.")

    spo2, n_win = estimate_spo2(rec["ir"], rec["red"], fs)
    res["spo2"] = spo2
    if spo2 is None:
        warnings.append("SpO2 could not be estimated.")

    res["low_quality"] = set()
    if force:
        _force_fill(res, rec, r_peaks, pats, cal, invert_ppg)
    return res


def _force_fill(res, rec, r_peaks, pats, cal, invert_ppg):
    """Fill in values that failed the quality checks (test mode only)."""
    fs = res["fs"]
    lq = res["low_quality"]
    if res["hr_bpm"] is None and len(r_peaks) >= 2:
        rr = np.diff(r_peaks) / fs
        rr = rr[(rr > 0.25) & (rr < 2.0)]
        if len(rr):
            res["hr_bpm"] = 60.0 / float(np.median(rr))
            res["rr_ms"] = 1000.0 * float(np.median(rr))
            lq.update({"hr_bpm", "rr_ms"})
    if res["pat_s"] is None and len(pats) >= 1:
        res["pat_s"] = float(np.median(pats))
        res["sys"], res["dia"] = estimate_bp(res["pat_s"], cal)
        res["bp_status"] = bp_category(res["sys"], res["dia"])
        lq.update({"pat_s", "sys", "dia"})
        res["warnings"][:] = [w for w in res["warnings"] if not w.startswith("BP not estimated")]
        res["warnings"].append(f"BP shown from {len(pats)} beats of a poor ECG - NOT reliable.")
    if res["ppg_hr_bpm"] is None and len(res["ppg_peaks"]) >= 2:
        prr = np.diff(res["ppg_peaks"]) / fs
        prr = prr[(prr > 0.25) & (prr < 2.0)]
        if len(prr):
            res["ppg_hr_bpm"] = 60.0 / float(np.median(prr))
            lq.add("ppg_hr_bpm")
    if res["spo2"] is None:
        ir, red = rec["ir"], rec["red"]
        if np.mean(ir) > 0 and np.ptp(ir) > 0:
            r = (np.std(red) / np.mean(red)) / (np.std(ir) / np.mean(ir))
            res["spo2"] = float(np.clip(-45.060 * r * r + 30.354 * r + 94.845, 0, 100))
            lq.add("spo2")
```

## `BP_Project/live_monitor.py`

```python
"""Live ECG + PPG monitor and recorder (replaces sensor_monitor.py).

Needs arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino on the ESP32.
Close the Arduino Serial Monitor first.

    python live_monitor.py                  (COM4, 30 s recording)
    python live_monitor.py --port COM5 --seconds 45

It shows the live signals and live values, records for the given time to
recordings/, then opens the dashboard with the result. Closing the window
early also saves what was recorded. Values marked * come from a poor signal.
"""

import argparse
import os
import threading
import time
from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np
import serial
from matplotlib.animation import FuncAnimation

import bp_core
from hardware_check import open_port

HERE = os.path.dirname(os.path.abspath(__file__))
REC_DIR = os.path.join(HERE, "recordings")
FS = 250
VIEW_S = 5
NL = "\n"


class Reader(threading.Thread):
    """Reads the serial port in the background so no samples are lost."""

    def __init__(self, ser):
        super().__init__(daemon=True)
        self.ser = ser
        self.rows = []
        self.lock = threading.Lock()
        self.running = True
        self.error = None
        self.old_format = False

    def run(self):
        # Poll in_waiting rather than blocking readline(): the CH9102 driver can
        # hang on a blocking read.
        pending = b""
        while self.running:
            try:
                n = self.ser.in_waiting
                chunk = self.ser.read(n) if n else b""
            except serial.SerialException as e:
                self.error = str(e)
                break
            if not chunk:
                time.sleep(0.005)
                continue
            pending += chunk
            *lines, pending = pending.split(NL.encode())
            for raw in lines:
                self.handle(raw.decode(errors="replace").strip())

    def handle(self, line):
        if not line:
            return
        if line.startswith("#"):
            print("ESP32:", line)
            return
        parts = line.split(",")
        if len(parts) == 6:
            self.old_format = True
            return
        if len(parts) != 5 or not parts[0].isdigit():
            return
        try:
            row = [int(p) for p in parts]
        except ValueError:
            return
        with self.lock:
            self.rows.append(row)

    def snapshot(self):
        with self.lock:
            return list(self.rows)


def live_values(rows):
    """Analyse the last 10 s in show-everything mode and format the panel."""
    arr = np.array(rows[-10 * FS:], dtype=float)
    rec = {"t": (arr[:, 0] - arr[0, 0]) / 1000.0, "ecg": arr[:, 1], "ir": arr[:, 2],
           "red": arr[:, 3], "lo": arr[:, 4] > 0}
    rec["fs"] = bp_core.measure_fs(rec["t"])
    try:
        r = bp_core.analyse(rec, force=True)
    except Exception as e:              # filters can fail on odd data; keep running
        return NL.join(["LIVE VALUES", "", "analysis error:", str(e)])
    lq = r["low_quality"]

    def v(key, pattern, scale=1.0):
        if r[key] is None:
            return "--"
        return pattern.format(r[key] * scale) + (" *" if key in lq else "")

    bp = "--" if r["sys"] is None else (f"{r['sys']:.0f}/{r['dia']:.0f} mmHg"
                                       + (" *" if "sys" in lq else ""))
    return NL.join([
        "LIVE VALUES (last 10 s)",
        "",
        f"ECG HR   {v('hr_bpm', '{:.0f} BPM')}",
        f"PPG HR   {v('ppg_hr_bpm', '{:.0f} BPM')}",
        f"SpO2     {v('spo2', '{:.0f} %')}",
        f"PAT      {v('pat_s', '{:.0f} ms', 1000.0)}",
        f"BP       {bp}",
        f"         ({'calibrated' if r['calibrated'] else 'uncalibrated'})",
        "",
        f"ECG clipped {r['ecg_saturation_pct']:.0f} %",
        f"Leads off   {r['leads_off_pct']:.0f} %",
        f"Finger      {'yes' if r['finger_detected'] else 'NO'}",
        "",
        "* = LOW QUALITY signal",
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM4")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--seconds", type=float, default=30)
    ap.add_argument("--no-dashboard", action="store_true")
    args = ap.parse_args()

    ser = open_port(args.port, args.baud)

    time.sleep(1.5)            # ESP32 resets when the port opens
    ser.reset_input_buffer()
    reader = Reader(ser)
    reader.start()
    started = time.monotonic()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 7))
    plt.subplots_adjust(right=0.74, hspace=0.35)
    fig.suptitle("Live ECG + PPG  (recording)", fontsize=15, fontweight="bold")
    ecg_line, = ax1.plot([], [], lw=1)
    ppg_line, = ax2.plot([], [], lw=1, color="tab:red")
    ax1.set_title("ECG (AD8232, raw)")
    ax2.set_title("PPG pulse (MAX30102 IR, inverted)")
    ax2.set_xlabel("Time (s)")
    for ax in (ax1, ax2):
        ax.grid(alpha=0.3)
    status = fig.text(0.01, 0.95, "", fontsize=11, family="monospace")
    values = fig.text(0.76, 0.5, NL.join(["LIVE VALUES", "", "waiting for 4 s of data..."]),
                      fontsize=11, va="center", family="monospace",
                      bbox=dict(boxstyle="round,pad=0.5", facecolor="whitesmoke"))
    last_calc = [0.0]

    def update(_):
        rows = reader.snapshot()
        elapsed = time.monotonic() - started
        if reader.error:
            status.set_text(f"SERIAL ERROR: {reader.error}")
            return ecg_line, ppg_line
        if reader.old_format and not rows:
            status.set_text("OLD FIRMWARE (25 Hz). Upload arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino")
            return ecg_line, ppg_line
        if len(rows) < 20:
            status.set_text("Waiting for data...")
            return ecg_line, ppg_line

        arr = np.array(rows[-VIEW_S * FS:], dtype=float)
        t = (arr[:, 0] - arr[-1, 0]) / 1000.0
        ecg = arr[:, 1]
        ir = arr[:, 2]
        ppg = -(ir - np.mean(ir))
        ecg_line.set_data(t, ecg)
        ppg_line.set_data(t, ppg)
        for ax, y in ((ax1, ecg), (ax2, ppg)):
            ax.set_xlim(-VIEW_S, 0)
            span = max(np.ptp(y), 1)
            ax.set_ylim(y.min() - 0.1 * span, y.max() + 0.1 * span)

        leads_off = arr[-FS:, 4].mean() > 0.5
        finger = np.median(ir[-FS:]) >= bp_core.FINGER_IR_MIN
        all_t = np.array([r[0] for r in rows[-2 * FS:]])
        fs_now = 1000.0 / np.median(np.diff(all_t)) if len(all_t) > 2 else 0
        status.set_text(f"Rec {elapsed:4.0f}/{args.seconds:.0f}s   fs {fs_now:5.0f} Hz   "
                        f"ECG: {'LEADS OFF' if leads_off else 'ok'}   "
                        f"PPG: {'NO FINGER' if not finger else 'ok'}")
        if len(rows) >= 4 * FS and time.monotonic() - last_calc[0] > 2:
            last_calc[0] = time.monotonic()
            values.set_text(live_values(rows))
        if elapsed >= args.seconds:
            plt.close(fig)
        return ecg_line, ppg_line

    _anim = FuncAnimation(fig, update, interval=100, cache_frame_data=False)
    plt.show()

    reader.running = False
    reader.join(timeout=2)
    ser.close()

    rows = reader.snapshot()
    if len(rows) < FS * 5:
        print(f"Only {len(rows)} samples recorded - nothing saved.")
        if reader.old_format:
            print("The ESP32 is running the old 25 Hz sketch. Upload ecg_ppg_bp.ino.")
        return

    os.makedirs(REC_DIR, exist_ok=True)
    path = os.path.join(REC_DIR, datetime.now().strftime("rec_%Y%m%d_%H%M%S.csv"))
    with open(path, "w") as f:
        f.write("t_ms,ecg,ir,red,lo" + NL)
        for r in rows:
            f.write(",".join(map(str, r)) + NL)
    print(f"Saved {len(rows)} samples ({len(rows) / FS:.1f} s) to {path}")

    if not args.no_dashboard:
        import AI_BP_Dashboard
        AI_BP_Dashboard.show(path)


if __name__ == "__main__":
    main()
```

## `BP_Project/AI_BP_Dashboard.py`

```python
"""ECG + cuffless BP dashboard.

    python AI_BP_Dashboard.py                      (newest file in recordings/)
    python AI_BP_Dashboard.py recordings/rec_....csv
    python AI_BP_Dashboard.py live_data.csv        (old 25 Hz file - shows warnings)

All numbers come from bp_core.analyse(). If something could not be measured
the dashboard says so instead of showing a default value.
"""

import glob
import os
import sys
from datetime import datetime

import matplotlib.pyplot as plt

import bp_core

REPORT_CSV = os.path.join(bp_core.HERE, "BP_Report_v2.csv")


def newest_recording():
    files = sorted(glob.glob(os.path.join(bp_core.HERE, "recordings", "rec_*.csv")))
    return files[-1] if files else os.path.join(bp_core.HERE, "live_data.csv")


def fmt(value, pattern, missing="--"):
    return pattern.format(value) if value is not None else missing


def save_report(path, res):
    new = not os.path.exists(REPORT_CSV)
    with open(REPORT_CSV, "a") as f:
        if new:
            f.write("Time,Recording,Heart Rate,Average RR(ms),SpO2,PAT(ms),SYS,DIA,Calibrated\n")
        f.write(",".join([
            datetime.now().isoformat(timespec="seconds"),
            os.path.basename(path),
            fmt(res["hr_bpm"], "{:.0f}", ""),
            fmt(res["rr_ms"], "{:.1f}", ""),
            fmt(res["spo2"], "{:.0f}", ""),
            fmt(res["pat_s"] and res["pat_s"] * 1000, "{:.0f}", ""),
            fmt(res["sys"], "{:.0f}", ""),
            fmt(res["dia"], "{:.0f}", ""),
            str(res["calibrated"]),
        ]) + "\n")


def show(path=None, strict=False):
    """strict=False (default): show every value, marking LOW QUALITY ones.
    strict=True: hide values that failed the quality checks."""
    path = path or newest_recording()
    rec = bp_core.load_recording(path)
    res = bp_core.analyse(rec, force=not strict)
    t = rec["t"]
    lq = res["low_quality"]

    def tag(key):
        return "  [LOW QUALITY]" if key in lq else ""

    hr = res["hr_bpm"]
    hr_status = "--" if hr is None else ("Normal Range" if 60 <= hr <= 100 else "Outside Range")
    pr = res["ppg_hr_bpm"]
    spo2 = res["spo2"]
    spo2_status = "--" if spo2 is None else ("Good Oxygen Level" if spo2 >= 95 else "Low Oxygen Level")
    bp_text = (f"{res['sys']:.0f} / {res['dia']:.0f} mmHg{tag('sys')}" if res["sys"] is not None
               else "Not measured")
    if res["sys"] is not None and not res["calibrated"]:
        bp_text += "\n(uncalibrated estimate)"

    fig, axs = plt.subplots(2, 1, figsize=(16, 9))
    fig.suptitle("AI-BASED ECG AND CUFFLESS BLOOD PRESSURE MONITORING SYSTEM",
                 fontsize=20, fontweight="bold")

    ecg = res["ecg_filtered"]
    axs[0].plot(t, ecg, lw=1)
    axs[0].scatter(t[res["r_peaks"]], ecg[res["r_peaks"]], color="red", s=30, zorder=3,
                   label="R peaks")
    axs[0].set_title("ECG Signal", fontsize=16)
    axs[0].set_ylabel("ECG (ADC units, filtered)")
    axs[0].set_xlabel("Time (s)")

    ppg = res["ppg_filtered"]
    scale = max(abs(ppg).max(), 1e-9)
    ppg_n = ppg / scale
    axs[1].plot(t, ppg_n, lw=1, color="tab:red")
    axs[1].scatter(t[res["ppg_peaks"]], ppg_n[res["ppg_peaks"]], color="black", s=25,
                   zorder=3, label="Pulse peaks")
    pairs = res["pat_pairs"]
    if pairs:
        up = [p for _, p in pairs]
        axs[1].scatter(t[up], ppg_n[up], marker="^", color="green", s=35, zorder=3,
                       label="Upstroke used for PAT")
    axs[1].set_title("PPG Signal", fontsize=16)
    axs[1].set_ylabel("PPG (normalized)")
    axs[1].set_xlabel("Time (s)")
    for ax in axs:
        ax.grid(alpha=0.3)
        ax.legend(loc="upper right", fontsize=9)

    result_text = (
        "MEASUREMENT RESULT\n\n"
        f"Heart Rate (ECG)\n{fmt(hr, '{:.0f} BPM')}{tag('hr_bpm')}\nStatus: {hr_status}\n\n"
        f"Pulse Rate (PPG)\n{fmt(pr, '{:.0f} BPM')}{tag('ppg_hr_bpm')}\n\n"
        f"Average RR\n{fmt(res['rr_ms'], '{:.0f} ms')}{tag('rr_ms')}\n\n"
        f"SpO2\n{fmt(spo2, '{:.0f} %')}{tag('spo2')}\nStatus: {spo2_status}\n\n"
        f"PAT\n{fmt(res['pat_s'] and res['pat_s'] * 1000, '{:.0f} ms')}{tag('pat_s')}"
        f"  ({res['pat_beats']} beats)\n\n"
        f"Blood Pressure\n{bp_text}\nStatus: {res['bp_status']}"
    )
    fig.text(0.765, 0.55, result_text, fontsize=11, va="center",
             bbox=dict(boxstyle="round,pad=0.5", facecolor="whitesmoke", edgecolor="black"))

    if res["warnings"]:
        fig.text(0.01, 0.01, "Checks:\n- " + "\n- ".join(res["warnings"]),
                 fontsize=9, color="darkred", va="bottom")

    plt.subplots_adjust(right=0.75, hspace=0.4, bottom=0.08 + 0.025 * len(res["warnings"]))

    save_report(path, res)
    print(f"Recording: {path}  ({res['duration_s']:.0f} s at {res['fs']:.0f} Hz)")
    print(result_text)
    for w in res["warnings"]:
        print("!", w)
    plt.show()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show(args[0] if args else None, strict="--strict" in sys.argv)
```

## `BP_Project/hardware_check.py`

```python
"""15-second hardware self-test for ESP32 + AD8232 + MAX30102.

Close the Arduino Serial Monitor / Serial Plotter first, then run:
    python hardware_check.py            (uses COM4)
    python hardware_check.py --port COM5
"""

import argparse
import sys
import threading
import time

import numpy as np
import serial

import bp_core


def open_port(port, baud, wait_s=5):
    """Open the serial port, giving up if Windows blocks (port held elsewhere)."""
    box = {}

    def worker():
        try:
            box["ser"] = serial.Serial(port, baud, timeout=0.5, write_timeout=1)
        except serial.SerialException as e:
            box["err"] = e

    th = threading.Thread(target=worker, daemon=True)
    th.start()
    th.join(wait_s)
    if "ser" in box:
        return box["ser"]
    print(f"Cannot open {port}: {box.get('err', 'port is busy (open blocked)')}")
    print("-> Close the Arduino IDE Serial Monitor/Plotter (or the whole IDE) and any other")
    print("   Python window using the port, then run this again.")
    sys.exit(1)


def read_lines(port, baud, seconds):
    """Poll in_waiting instead of blocking readline(): the CH9102 USB driver can
    block forever on a read when no complete line arrives."""
    ser = open_port(port, baud)
    buf = b""
    start = time.monotonic()
    try:
        while time.monotonic() - start < seconds:
            n = ser.in_waiting
            if n:
                buf += ser.read(n)
            else:
                time.sleep(0.01)
    finally:
        ser.close()
    printable = sum(32 <= c < 127 or c in (10, 13) for c in buf) / max(1, len(buf))
    if len(buf) > 500 and printable < 0.8:
        print(f"Received {len(buf)} bytes but they are unreadable at {baud} baud.")
        print("-> The ESP32 sketch uses another baud rate (try --baud 500000) or is a different")
        print("   program. Upload arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino (115200 baud).")
        sys.exit(1)
    return [(0.0, l.strip()) for l in buf.decode(errors="replace").splitlines()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM4")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--seconds", type=float, default=15)
    args = ap.parse_args()

    print(f"Reading {args.port} for {args.seconds:.0f} s - sit still, electrodes on, finger on sensor...")
    lines = read_lines(args.port, args.baud, args.seconds)
    if not lines:
        print("NO DATA. Wrong port/baud, ESP32 not running a sketch, or USB cable is charge-only.")
        return

    info = [l for _, l in lines if l.startswith("#")]
    for l in info:
        print("  ESP32 says:", l)

    rows = [l.split(",") for _, l in lines if l and l[0].isdigit()]
    five = [r for r in rows if len(r) == 5]
    six = [r for r in rows if len(r) == 6]
    single = [r for r in rows if len(r) == 1]
    leads_msgs = sum(1 for _, l in lines if "LEADS_OFF" in l or "DISCONNECTED" in l)
    print(f"Lines received: {len(lines)} ({len(lines) / args.seconds:.0f} per second)")

    if six and not five:
        print("FIRMWARE: old combined sketch (Time,ECG,IR,RED,SpO2,HR). It only runs at ~25 Hz.")
        print("-> Upload arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino")
    elif single or leads_msgs and not five:
        print("FIRMWARE: ECG-only sketch (arduinocodes/ecg/ecg.ino). MAX30102 is not being read.")
        print("-> Upload arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino for ECG + PPG.")
    if not five:
        if single:
            ecg = np.array([float(r[0]) for r in single])
            print(f"ECG ADC: min {ecg.min():.0f} max {ecg.max():.0f} std {ecg.std():.0f}")
        if leads_msgs:
            print(f"Leads-off messages: {leads_msgs} of {len(lines)} lines")
        return

    arr = np.array([[float(v) for v in r] for r in five])
    rec = {"t": (arr[:, 0] - arr[0, 0]) / 1000.0, "ecg": arr[:, 1], "ir": arr[:, 2],
           "red": arr[:, 3], "lo": arr[:, 4] > 0}
    rec["fs"] = bp_core.measure_fs(rec["t"])
    print(f"FIRMWARE: ecg_ppg_bp (new). Measured sampling rate: {rec['fs']:.0f} Hz")

    # ---------------- AD8232 ----------------
    print("\n--- AD8232 (ECG) ---")
    lo = 100 * rec["lo"].mean()
    ecg = rec["ecg"]
    sat = 100 * np.mean((ecg >= 4090) | (ecg <= 5))
    print(f"Leads off: {lo:.0f}% of samples   ADC min {ecg.min():.0f} max {ecg.max():.0f} "
          f"std {ecg.std():.0f}   saturated {sat:.0f}%")
    flips = np.flatnonzero(np.diff(rec["lo"].astype(int)))
    flip_hz = len(flips) / 2 / max(rec["t"][-1], 1e-9)
    if 10 < lo < 90 and 40 <= flip_hz <= 65:
        print(f"PROBLEM: lead-off flag flickers at ~{flip_hz:.0f} Hz = MAINS HUM swamping the AD8232.")
        print("  -> RL (right-leg, usually green) electrode must be stuck on skin - it cancels hum.")
        print("  -> Push the 3.5 mm cable fully into the AD8232 jack.")
        print("  -> Unplug the laptop charger (run on battery); keep away from mains cables/fans.")
        print("  -> Fresh gel electrodes on clean dry skin; wait 1 minute; twist the 3 leads together.")
    elif lo > 50:
        print("PROBLEM: AD8232 says electrodes are OFF (LO+/LO- high).")
        print("  -> Push the 3.5 mm electrode cable fully into the AD8232 jack (most common fault).")
        print("  -> Use fresh gel electrodes; RA=right chest/arm, LA=left, RL=right lower abdomen/leg.")
        print("  -> Check LO+ -> GPIO18 and LO- -> GPIO19 are not swapped with OUTPUT.")
    elif ecg.std() < 5:
        print("PROBLEM: ECG output is flat. AD8232 is probably not powered or SDN is pulled LOW.")
        print("  -> Measure 3.3 V between 3.3V and GND on the AD8232. Leave SDN unconnected.")
        print("  -> OUTPUT must go to GPIO34.")
    elif sat > 5:
        print("PROBLEM: ECG hits the ADC rail often - loose electrode, movement or mains noise.")
        print("  -> Sit still, keep cables away from the laptop charger, press electrodes firmly.")
    else:
        ecg_f, r = bp_core.detect_r_peaks(ecg, rec["fs"])
        rr = bp_core.clean_rr(r, rec["fs"])
        if len(rr) >= 3:
            print(f"OK: {len(r)} R peaks, heart rate {60 / rr.mean():.0f} BPM")
        else:
            print("ECG signal present but no regular heartbeat found - check electrode placement.")
    print("Note: the AD8232 on-board LED only blinks with a clean, strong ECG. A dark LED")
    print("with 'OK' above is not a fault; a dark LED with a flat signal means no power.")

    # ---------------- MAX30102 ----------------
    print("\n--- MAX30102 (PPG) ---")
    ir = rec["ir"]
    if ir.max() == 0:
        print("PROBLEM: no PPG data. Sensor not found - check SDA=GPIO21, SCL=GPIO22, VIN=3.3V, GND.")
        return
    print(f"IR level median {np.median(ir):.0f}  RED median {np.median(rec['red']):.0f}")
    if np.median(ir) < bp_core.FINGER_IR_MIN:
        print("PROBLEM: no finger detected. Rest a fingertip lightly on the sensor, cover it from light.")
        return
    ppg = bp_core.ppg_pulse_signal(ir, rec["fs"])
    _, pk = bp_core.detect_ppg_upstrokes(ppg, rec["fs"])
    prr = bp_core.clean_rr(pk, rec["fs"])
    print(f"OK: pulse rate {60 / prr.mean():.0f} BPM" if len(prr) >= 3
          else "Finger present but pulse not clear - press more lightly and keep still.")


if __name__ == "__main__":
    main()
```

## `BP_Project/bp_calibrate.py`

```python
"""One-time BP calibration for a person.

1. Measure BP with a normal cuff monitor (e.g. 118/76).
2. Within a minute, record with:  python live_monitor.py --no-dashboard
3. Run:  python bp_calibrate.py --sys 118 --dia 76            (uses newest recording)
    or:  python bp_calibrate.py --sys 118 --dia 76 --csv recordings/rec_....csv

Later BP estimates for this person are relative to this point. Re-calibrate
for every new person and whenever the electrode/finger setup changes.
"""

import argparse
import glob
import os

import bp_core


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sys", type=float, required=True, help="cuff systolic mmHg")
    ap.add_argument("--dia", type=float, required=True, help="cuff diastolic mmHg")
    ap.add_argument("--csv", help="recording to use (default: newest in recordings/)")
    args = ap.parse_args()

    path = args.csv
    if not path:
        files = sorted(glob.glob(os.path.join(bp_core.HERE, "recordings", "rec_*.csv")))
        if not files:
            raise SystemExit("No recordings found. Run live_monitor.py first.")
        path = files[-1]

    res = bp_core.analyse(bp_core.load_recording(path))
    if res["pat_s"] is None:
        for w in res["warnings"]:
            print("!", w)
        raise SystemExit("PAT could not be measured in this recording - record again.")
    cal = bp_core.save_calibration(res["pat_s"], args.sys, args.dia)
    print(f"Calibrated from {os.path.basename(path)}: PAT {cal['pat0_s'] * 1000:.0f} ms "
          f"= {cal['sys0']:.0f}/{cal['dia0']:.0f} mmHg ({res['pat_beats']} beats)")
    print(f"Saved {bp_core.CALIBRATION_FILE}")


if __name__ == "__main__":
    main()
```

## `BP_Project/BP_dataset_v2.m`

```matlab
%% BP_dataset_v2.m  -  corrected dataset builder (replaces BP_dataset_generation.m,
%  ECG_feature_extraction.m, PPG_feature_extraction.m and ECG_PPG_feature_fusion.m)
%
%  Fixes compared with the old scripts:
%   1. Channel order of the UCI "Cuff-Less Blood Pressure Estimation" data is
%        row 1 = PPG, row 2 = ABP (mmHg), row 3 = ECG
%      (checked on Part_1{1}: row 3 has sharp QRS spikes, row 1 is a smooth pulse,
%       row 2 is 50-160 mmHg). The old code used row 1 (PPG) as "ECG" and row 3
%      (ECG) as "PPG", and ECG_processing.m used row 2 (ABP) as "ECG".
%   2. Sampling rate is 125 Hz, not 1000 Hz. With Fs = 1000 every filter cutoff,
%      every MinPeakDistance (450 samples = 3.6 s!) and every time value was wrong
%      by a factor of 8.
%   3. Features and labels are computed in the SAME loop and saved on the SAME
%      row, so they can never be mis-aligned. (Before, ECG_PPG_feature_fusion
%      indexed BP_label_matrix (2986 rows) with positions from ECG_valid_index
%      (2711 rows) - labels belonged to different records.)
%   4. Sample indices (mean/max/min/std of R locations) are no longer used as
%      features - they only encode record length, not physiology.
%   5. Each record is cut into 30 s windows; record_id is saved so the training
%      script can keep all windows of one record on the same side of the split.
%
%  Output: BP_dataset_v2.mat with X (features), Y = [SBP DBP MAP], record_id,
%          feature_names.  MATLAB R2018a compatible (Signal + Statistics toolboxes).

clc; clear; close all;

load('Part_1.mat');                 % variable Part_1 : 1 x N cell, each 3 x L
Fs      = 125;
WIN_S   = 30;
win     = WIN_S * Fs;

feature_names = {'HR','RR_mean','RR_std','PAT_median','PAT_std', ...
                 'PPG_amp','PPG_rise_time','PPG_HR','inv_PAT'};

X = []; Y = []; record_id = [];

[b_qrs, a_qrs] = butter(3, [5 15]/(Fs/2), 'bandpass');
[b_ecg, a_ecg] = butter(3, [0.5 40]/(Fs/2), 'bandpass');
[b_ppg, a_ppg] = butter(3, [0.5 8]/(Fs/2), 'bandpass');

for k = 1:numel(Part_1)
    if mod(k,100) == 0, fprintf('record %d / %d\n', k, numel(Part_1)); end
    rec = Part_1{k};
    if size(rec,2) < win, continue; end

    for s = 1:win:(size(rec,2) - win + 1)
        seg = rec(:, s:s+win-1);
        PPG = seg(1,:);  ABP = seg(2,:);  ECG = seg(3,:);

        %% ---------- ECG R peaks (Pan-Tompkins style) ----------
        x    = ECG - median(ECG);
        qrs  = filtfilt(b_qrs, a_qrs, x);
        disp_ecg = filtfilt(b_ecg, a_ecg, x);
        env  = movmean(gradient(qrs).^2, round(0.15*Fs));
        thr  = median(env) + 0.3*(prctile(env,98) - median(env));
        [~, cand] = findpeaks(env, 'MinPeakHeight', thr, ...
                              'MinPeakDistance', round(0.30*Fs));
        if numel(cand) < 10, continue; end

        h = round(0.08*Fs);
        % polarity check
        posv = zeros(size(cand)); negv = posv;
        for i = 1:numel(cand)
            w = max(1,cand(i)-h):min(win,cand(i)+h);
            posv(i) = max(disp_ecg(w)); negv(i) = -min(disp_ecg(w));
        end
        if median(negv) > median(posv), disp_ecg = -disp_ecg; end

        R = zeros(size(cand));
        for i = 1:numel(cand)
            w = max(1,cand(i)-h):min(win,cand(i)+h);
            [~, j] = max(disp_ecg(w));
            R(i) = w(1) + j - 1;
        end
        R = unique(R);

        RR = diff(R)/Fs;
        RR = RR(RR > 0.33 & RR < 1.5);
        if numel(RR) < 5, continue; end
        RR = RR(abs(RR - median(RR)) < 0.25*median(RR));
        if numel(RR) < 5, continue; end

        %% ---------- PPG upstrokes and peaks ----------
        ppg   = filtfilt(b_ppg, a_ppg, PPG - mean(PPG));
        slope = gradient(ppg);
        [~, up] = findpeaks(slope, 'MinPeakHeight', prctile(slope,75), ...
                            'MinPeakDistance', round(0.33*Fs));
        [pk_val, pk] = findpeaks(ppg, 'MinPeakDistance', round(0.33*Fs), ...
                                 'MinPeakProminence', 0.3*std(ppg));
        [ft_val, ~]  = findpeaks(-ppg, 'MinPeakDistance', round(0.33*Fs));
        if numel(up) < 5 || numel(pk) < 5 || numel(ft_val) < 5, continue; end

        %% ---------- PAT: R peak -> next PPG upstroke ----------
        maxPAT = 0.9*median(RR);
        PAT = [];
        for i = 1:numel(R)
            c = up(up >= R(i) + round(0.10*Fs) & up <= R(i) + round(maxPAT*Fs));
            if ~isempty(c), PAT(end+1) = (c(1) - R(i))/Fs; end %#ok<AGROW>
        end
        if numel(PAT) < 5, continue; end
        PAT = PAT(abs(PAT - median(PAT)) < 0.06);
        if numel(PAT) < 5, continue; end

        % rise time: upstroke to following systolic peak
        rise = [];
        for i = 1:numel(up)
            p = pk(pk > up(i) & pk < up(i) + round(0.4*Fs));
            if ~isempty(p), rise(end+1) = (p(1) - up(i))/Fs; end %#ok<AGROW>
        end
        if isempty(rise), continue; end

        ppgRR = diff(pk)/Fs;
        ppgRR = ppgRR(ppgRR > 0.33 & ppgRR < 1.5);
        if isempty(ppgRR), continue; end

        %% ---------- ABP labels ----------
        [sbp, ~] = findpeaks(ABP,  'MinPeakDistance', round(0.33*Fs), 'MinPeakProminence', 10);
        [dbp, ~] = findpeaks(-ABP, 'MinPeakDistance', round(0.33*Fs), 'MinPeakProminence', 10);
        dbp = -dbp;
        if numel(sbp) < 5 || numel(dbp) < 5, continue; end
        SBP = median(sbp);  DBP = median(dbp);
        if SBP < 70 || SBP > 200 || DBP < 40 || DBP > 130 || SBP - DBP < 15, continue; end
        MAP = DBP + (SBP - DBP)/3;

        %% ---------- store (features and labels on the same row) ----------
        f = [60/mean(RR), mean(RR), std(RR), median(PAT), std(PAT), ...
             median(pk_val) + median(ft_val), median(rise), 60/mean(ppgRR), ...
             1/median(PAT)];
        X(end+1,:)      = f;                 %#ok<AGROW>
        Y(end+1,:)      = [SBP DBP MAP];     %#ok<AGROW>
        record_id(end+1,1) = k;              %#ok<AGROW>
    end
end

save('BP_dataset_v2.mat', 'X', 'Y', 'record_id', 'feature_names', 'Fs', 'WIN_S');
fprintf('Saved %d windows from %d records to BP_dataset_v2.mat\n', ...
        size(X,1), numel(unique(record_id)));
```

## `BP_Project/BP_model_training_v2.m`

```matlab
%% BP_model_training_v2.m  -  honest training / evaluation on BP_dataset_v2.mat
%
%  Fixes compared with the old training scripts:
%   - Split by RECORD, not by row: windows from one record never appear in both
%     training and test sets (otherwise the model memorises the record).
%   - Normalisation (mu, sigma) comes from the training set only.
%   - Reports a "predict the training mean" baseline. A model is only useful
%     if it clearly beats this baseline.
%   - Reports mean error +/- SD, the form used by the AAMI standard
%     (requirement: |mean| <= 5 mmHg and SD <= 8 mmHg).
%  Note: UCI records do not carry patient IDs, so different records may still
%  come from the same patient. Treat results as optimistic.

clc; clear; close all;
load('BP_dataset_v2.mat');

ok = all(isfinite(X),2) & all(isfinite(Y),2);
X = X(ok,:);  Y = Y(ok,:);  record_id = record_id(ok);

rng(1);
recs  = unique(record_id);
recs  = recs(randperm(numel(recs)));
nTest = round(0.2*numel(recs));
testRec = recs(1:nTest);
isTest  = ismember(record_id, testRec);

Xtr = X(~isTest,:);  Ytr = Y(~isTest,:);
Xte = X(isTest,:);   Yte = Y(isTest,:);

mu = mean(Xtr);  sigma = std(Xtr);  sigma(sigma == 0) = 1;
Xtr_n = (Xtr - mu)./sigma;
Xte_n = (Xte - mu)./sigma;

names = {'SBP','DBP','MAP'};
models = cell(1,3);
fprintf('Train windows %d (%d records), test windows %d (%d records)\n\n', ...
        size(Xtr,1), numel(recs)-nTest, size(Xte,1), nTest);

for j = 1:3
    models{j} = fitrensemble(Xtr_n, Ytr(:,j), 'Method', 'Bag', 'NumLearningCycles', 100);
    pred = predict(models{j}, Xte_n);
    err  = pred - Yte(:,j);
    base = mean(Ytr(:,j)) - Yte(:,j);
    fprintf('%s: MAE %.2f  RMSE %.2f  R %.2f  mean err %.2f +/- %.2f mmHg | baseline MAE %.2f\n', ...
            names{j}, mean(abs(err)), sqrt(mean(err.^2)), corr(pred, Yte(:,j)), ...
            mean(err), std(err), mean(abs(base)));

    figure; scatter(Yte(:,j), pred, 8, 'filled'); hold on;
    lim = [min(Yte(:,j)) max(Yte(:,j))]; plot(lim, lim, 'r--');
    xlabel(['Reference ' names{j} ' (mmHg)']); ylabel(['Predicted ' names{j} ' (mmHg)']);
    title([names{j} ' - unseen records']); grid on;
end

SBP_model = models{1}; DBP_model = models{2}; MAP_model = models{3};
save('BP_model_v2.mat', 'SBP_model', 'DBP_model', 'MAP_model', 'mu', 'sigma', ...
     'feature_names', 'testRec');
disp('Saved BP_model_v2.mat');
```


# Appendix B — ECG-only screening app (separate, works with liveecg.ino / recordingptom.ino)

## `arduinocodes/liveecg/liveecg.ino`

```cpp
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
```

## `arduinocodes/recordingptom/recordingptom.ino`

```cpp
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
```

## `ecg_live.py`

```python
import serial
import tkinter as tk
from collections import deque
from datetime import datetime
from pathlib import Path
import csv
import time
import statistics


# ============================================================
# SETTINGS
# ============================================================

PORT = "COM4"
BAUD = 115200

MEASUREMENT_TIME = 20
MAX_POINTS = 500
MIN_VALID_BEATS = 5


# ============================================================
# PROJECT / RESULT FILE
# ============================================================

PROJECT_FOLDER = Path(__file__).resolve().parent
RESULT_FILE = PROJECT_FOLDER / "ecg_results.csv"


# ============================================================
# SERIAL CONNECTION
# ============================================================

try:
    ser = serial.Serial(
        PORT,
        BAUD,
        timeout=0.01
    )

    time.sleep(1)
    ser.reset_input_buffer()

except serial.SerialException as error:
    print("Could not open", PORT)
    print(error)
    raise SystemExit


# ============================================================
# MAIN WINDOW
# ============================================================

root = tk.Tk()

root.title("ECG Screening System")
root.geometry("1100x850")


# ============================================================
# VARIABLES
# ============================================================

ecg_data = deque(maxlen=MAX_POINTS)

measuring = False
measurement_start = 0

rr_values = []

signal_status = "Waiting"

bad_signal_during_measurement = False

last_screening_comment = ""


# ============================================================
# UI
# ============================================================

title_label = tk.Label(
    root,
    text="ECG SCREENING REPORT",
    font=("Arial", 26, "bold")
)

title_label.pack(pady=10)


bpm_label = tk.Label(
    root,
    text="Observed Heart Rate: -- BPM",
    font=("Arial", 24, "bold")
)

bpm_label.pack(pady=4)


rr_label = tk.Label(
    root,
    text="Average RR Interval: -- ms",
    font=("Arial", 17)
)

rr_label.pack(pady=3)


rhythm_label = tk.Label(
    root,
    text="Rhythm Regularity: --",
    font=("Arial", 17)
)

rhythm_label.pack(pady=3)


status_label = tk.Label(
    root,
    text="Signal Quality: Waiting...",
    font=("Arial", 17)
)

status_label.pack(pady=3)


timer_label = tk.Label(
    root,
    text=f"Measurement Duration: {MEASUREMENT_TIME} seconds",
    font=("Arial", 16)
)

timer_label.pack(pady=3)


canvas = tk.Canvas(
    root,
    width=1000,
    height=360,
    bg="white"
)

canvas.pack(pady=12)


comment_title = tk.Label(
    root,
    text="SCREENING COMMENT",
    font=("Arial", 18, "bold")
)

comment_title.pack(pady=(5, 2))


comment_label = tk.Label(
    root,
    text="Press START MEASUREMENT to begin.",
    font=("Arial", 15),
    wraplength=950,
    justify="center"
)

comment_label.pack(pady=5)


# ============================================================
# SCREENING COMMENT
# ============================================================

def generate_screening_comment(
    final_bpm,
    rhythm_regularity,
    signal_quality
):

    if signal_quality != "Good":

        return (
            "Measurement quality was insufficient. "
            "Check electrode contact, remain still, and repeat the measurement."
        )


    # Prototype screening ranges only.
    # These are not diagnostic conclusions.

    if final_bpm < 60:

        if rhythm_regularity == "Regular":

            return (
                "Heart rate was below the configured screening range. "
                "Beat timing appeared regular during this recording. "
                "Repeat the measurement after resting. "
                "If the finding persists or you have symptoms, "
                "consider professional medical evaluation."
            )

        else:

            return (
                "Heart rate was below the configured screening range "
                "and irregular beat timing was observed. "
                "Repeat the measurement while resting. "
                "If this persists or symptoms are present, "
                "seek professional medical evaluation."
            )


    elif final_bpm > 100:

        if rhythm_regularity == "Regular":

            return (
                "Heart rate was above the configured resting screening range. "
                "Beat timing appeared regular during this recording. "
                "Rest quietly and repeat the measurement. "
                "If the elevated rate persists or symptoms are present, "
                "consider professional medical evaluation."
            )

        else:

            return (
                "Heart rate was above the configured resting screening range "
                "and irregular beat timing was observed. "
                "Repeat the measurement after resting. "
                "If this persists or symptoms are present, "
                "seek professional medical evaluation."
            )


    else:

        if rhythm_regularity == "Regular":

            return (
                "Heart rate and beat-to-beat timing were within the "
                "configured screening criteria during this recording. "
                "No major beat-timing irregularity was detected by this "
                "single-lead screening prototype."
            )

        else:

            return (
                "Heart rate was within the configured screening range, "
                "but irregular beat timing was observed. "
                "Repeat the measurement while resting and remaining still. "
                "If the finding persists or symptoms are present, "
                "consider professional medical evaluation."
            )


# ============================================================
# SAVE RESULT
# ============================================================

def save_result(
    final_bpm,
    average_rr,
    rhythm_regularity,
    rr_variability,
    screening_comment
):

    file_exists = RESULT_FILE.exists()

    now = datetime.now()

    with open(
        RESULT_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        if (
            not file_exists
            or RESULT_FILE.stat().st_size == 0
        ):

            writer.writerow([
                "date",
                "time",
                "final_bpm",
                "beats_used",
                "average_rr_ms",
                "rr_variability_percent",
                "rhythm_regularity",
                "signal_quality",
                "measurement_duration_sec",
                "screening_comment"
            ])

        writer.writerow([
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M:%S"),
            round(final_bpm, 1),
            len(rr_values),
            round(average_rr, 1),
            round(rr_variability, 2),
            rhythm_regularity,
            signal_status,
            MEASUREMENT_TIME,
            screening_comment
        ])

    print("Result saved to:")
    print(RESULT_FILE)


# ============================================================
# START MEASUREMENT
# ============================================================

def start_measurement():

    global measuring
    global measurement_start
    global rr_values
    global bad_signal_during_measurement
    global signal_status

    measuring = True

    measurement_start = time.time()

    rr_values = []

    bad_signal_during_measurement = False

    ecg_data.clear()


    bpm_label.config(
        text="Observed Heart Rate: -- BPM"
    )

    rr_label.config(
        text="Average RR Interval: -- ms"
    )

    rhythm_label.config(
        text="Rhythm Regularity: --"
    )

    comment_label.config(
        text="Measurement in progress..."
    )

    timer_label.config(
        text=f"Measuring... {MEASUREMENT_TIME} seconds"
    )

    start_button.config(
        state="disabled"
    )


# ============================================================
# FINISH MEASUREMENT
# ============================================================

def finish_measurement():

    global measuring
    global last_screening_comment

    measuring = False


    timer_label.config(
        text=f"Measurement Duration: {MEASUREMENT_TIME} seconds"
    )

    start_button.config(
        state="normal",
        text="START NEW MEASUREMENT"
    )


    # --------------------------------------------------------
    # BAD SIGNAL
    # --------------------------------------------------------

    if bad_signal_during_measurement:

        bpm_label.config(
            text="Observed Heart Rate: -- BPM"
        )

        rr_label.config(
            text="Average RR Interval: -- ms"
        )

        rhythm_label.config(
            text="Rhythm Regularity: Not Available"
        )

        comment_label.config(
            text=(
                "Measurement failed because poor signal or electrode "
                "disconnection was detected. Check the electrodes, "
                "remain still, and repeat the measurement."
            )
        )

        return


    # --------------------------------------------------------
    # FINAL SIGNAL NOT GOOD
    # --------------------------------------------------------

    if signal_status != "Good":

        comment_label.config(
            text=(
                "Measurement quality was insufficient. "
                "Check electrode contact and repeat the measurement."
            )
        )

        return


    # --------------------------------------------------------
    # NOT ENOUGH HEARTBEATS
    # --------------------------------------------------------

    if len(rr_values) < MIN_VALID_BEATS:

        comment_label.config(
            text=(
                "Not enough valid heartbeats were detected. "
                "Please repeat the measurement."
            )
        )

        return


    # ========================================================
    # FINAL CALCULATIONS
    # ========================================================

    average_rr = (
        sum(rr_values)
        /
        len(rr_values)
    )


    final_bpm = (
        60000.0
        /
        average_rr
    )


    # RR standard deviation
    if len(rr_values) >= 2:

        rr_std = statistics.stdev(rr_values)

    else:

        rr_std = 0


    # Coefficient of variation of RR intervals
    rr_variability = (
        rr_std
        /
        average_rr
    ) * 100


    # ========================================================
    # BASIC RHYTHM REGULARITY
    # ========================================================

    # This is a prototype screening threshold.
    # It is NOT a clinical arrhythmia diagnosis.

    if rr_variability < 10:

        rhythm_regularity = "Regular"

    else:

        rhythm_regularity = "Irregular"


    # ========================================================
    # SCREENING COMMENT
    # ========================================================

    screening_comment = generate_screening_comment(
        final_bpm,
        rhythm_regularity,
        signal_status
    )

    last_screening_comment = screening_comment


    # ========================================================
    # DISPLAY FINAL REPORT
    # ========================================================

    bpm_label.config(
        text=f"Observed Heart Rate: {final_bpm:.1f} BPM"
    )

    rr_label.config(
        text=f"Average RR Interval: {average_rr:.1f} ms"
    )

    rhythm_label.config(
        text=(
            f"Rhythm Regularity: "
            f"{rhythm_regularity} "
            f"(RR variability {rr_variability:.1f}%)"
        )
    )

    status_label.config(
        text=f"Signal Quality: {signal_status}"
    )

    comment_label.config(
        text=screening_comment
    )


    # ========================================================
    # SAVE REPORT
    # ========================================================

    save_result(
        final_bpm,
        average_rr,
        rhythm_regularity,
        rr_variability,
        screening_comment
    )


# ============================================================
# DRAW ECG WAVEFORM
# ============================================================

def draw_ecg():

    canvas.delete("all")

    width = 1000
    height = 360


    # center baseline
    canvas.create_line(
        0,
        height / 2,
        width,
        height / 2,
        fill="gray"
    )


    if len(ecg_data) < 2:
        return


    values = list(ecg_data)


    maximum = max(
        abs(max(values)),
        abs(min(values))
    )


    if maximum < 1:
        maximum = 1


    points = []


    for i, value in enumerate(values):

        x = (
            i
            *
            width
            /
            MAX_POINTS
        )

        y = (
            height / 2
            -
            (value / maximum)
            *
            (height * 0.40)
        )

        points.extend(
            [x, y]
        )


    canvas.create_line(
        points,
        fill="blue",
        width=2
    )


# ============================================================
# MAIN UPDATE LOOP
# ============================================================

def update():

    global signal_status
    global bad_signal_during_measurement


    while ser.in_waiting:

        try:

            line = (
                ser.readline()
                .decode(
                    "utf-8",
                    errors="ignore"
                )
                .strip()
            )


            # =================================================
            # ECG DATA
            #
            # ECG,<filtered_ecg>,<average_bpm>
            # =================================================

            if line.startswith("ECG,"):

                parts = line.split(",")

                if len(parts) == 3:

                    ecg = float(parts[1])

                    displayed_bpm = float(parts[2])


                    signal_status = "Good"

                    status_label.config(
                        text="Signal Quality: Good"
                    )


                    if measuring:

                        ecg_data.append(ecg)


                        if displayed_bpm > 0:

                            bpm_label.config(
                                text=(
                                    f"Observed Heart Rate: "
                                    f"{displayed_bpm:.1f} BPM"
                                )
                            )


            # =================================================
            # BEAT DATA
            #
            # BEAT,<RR_ms>,<instant_bpm>
            # =================================================

            elif line.startswith("BEAT,"):

                parts = line.split(",")

                if len(parts) == 3:

                    rr_ms = float(parts[1])

                    instant_bpm = float(parts[2])


                    if measuring:

                        if (
                            333 <= rr_ms <= 1500
                            and
                            40 <= instant_bpm <= 180
                        ):

                            rr_values.append(rr_ms)


            # =================================================
            # ELECTRODES DISCONNECTED
            # =================================================

            elif line.startswith(
                "STATUS,DISCONNECTED"
            ):

                signal_status = "Disconnected"

                status_label.config(
                    text="Signal Quality: Electrodes Disconnected"
                )

                bpm_label.config(
                    text="Observed Heart Rate: -- BPM"
                )


                if measuring:

                    bad_signal_during_measurement = True


            # =================================================
            # POOR SIGNAL
            # =================================================

            elif line.startswith(
                "STATUS,POOR_SIGNAL"
            ):

                signal_status = "Poor"

                status_label.config(
                    text="Signal Quality: Poor"
                )

                bpm_label.config(
                    text="Observed Heart Rate: -- BPM"
                )


                if measuring:

                    bad_signal_during_measurement = True


        except (
            ValueError,
            UnicodeDecodeError
        ):

            pass


    # ========================================================
    # TIMER
    # ========================================================

    if measuring:

        elapsed = (
            time.time()
            -
            measurement_start
        )

        remaining = (
            MEASUREMENT_TIME
            -
            elapsed
        )


        if remaining < 0:
            remaining = 0


        timer_label.config(
            text=(
                f"Measuring... "
                f"{int(remaining)} seconds"
            )
        )


        if elapsed >= MEASUREMENT_TIME:

            finish_measurement()


    # ========================================================
    # DRAW WAVEFORM
    # ========================================================

    draw_ecg()


    root.after(
        20,
        update
    )


# ============================================================
# START BUTTON
# ============================================================

start_button = tk.Button(
    root,
    text="START MEASUREMENT",
    font=("Arial", 18, "bold"),
    width=24,
    height=2,
    command=start_measurement
)

start_button.pack(pady=10)


# ============================================================
# DISCLAIMER
# ============================================================

disclaimer_label = tk.Label(
    root,
    text=(
        "Single-lead ECG screening prototype. "
        "Not intended for diagnosis or as a replacement "
        "for a clinical 12-lead ECG."
    ),
    font=("Arial", 11),
    wraplength=950
)

disclaimer_label.pack(pady=5)


# ============================================================
# CLOSE PROGRAM
# ============================================================

def close_program():

    if ser.is_open:

        ser.close()

    root.destroy()


root.protocol(
    "WM_DELETE_WINDOW",
    close_program
)


# ============================================================
# START APP
# ============================================================

update()

root.mainloop()
```

## `ecg_support.py`

```python
"""Host-side utilities; the ESP32 wire format is unchanged."""
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


class SerialLines:
    """Preserve partial lines and bound work per Tk callback."""

    def __init__(self):
        self.pending = b""

    def read(self, port):
        self.pending += port.read(min(port.in_waiting, 4096))
        lines = self.pending.split(b"\n")
        self.pending = lines.pop()
        if len(self.pending) > 4096:
            self.pending = b""  # Recover from a corrupt, unterminated record.
        return lines


def save_result(directory, *, started_at, duration, rr_values, signal_status,
                final_bpm, outcome, research=None, session_id=None, subject_id=None,
                lead_name="unknown", electrode_placement="unknown"):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    measurement_id = uuid4().hex
    path = directory / (measurement_id + ".json")
    record = {
        "schema_version": 2,
        "measurement_id": measurement_id,
        "module": "ecg",
        "started_at": started_at,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": duration,
        "outcome": outcome,
        "signal_status": signal_status,
        "valid_beat_count": len(rr_values),
        "rr_intervals_ms": list(rr_values),
        "final_bpm": final_bpm,
        "session_id": session_id or uuid4().hex,
        "subject_id": subject_id,
        "lead_name": lead_name,
        "electrode_placement": electrode_placement,
        "clinical_use_ready": False,
        "legacy_result_note": "final_bpm retains original acceptance rules; use research quality flags before analysis.",
        "research": research,
    }
    payload = json.dumps(record, indent=2, allow_nan=False) + "\n"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(payload, encoding="utf-8")
    temporary.replace(path)
    return path
```

## `ecg_features.py`

```python
"""Research features from the existing ESP32 stream, never clinical diagnoses.

Host receive times are not device acquisition times. RR events are threshold
crossings, not reviewed normal-to-normal intervals. See ECG_COMPARISON.md.
"""
from collections import Counter
import math
import statistics

ALGORITHM_VERSION = "ecg-research-1.0"
GAP_SECONDS = 0.5  # Engineering continuity check, not a medical threshold.


def feature(value, unit, method, reason=None):
    return {"value": value, "unit": unit, "method": method,
            "status": "research_only" if value is not None else "unavailable",
            "reason": reason, "clinically_validated": False}


def unavailable_clinical_features():
    fields = {}
    for name in ("p_duration_ms", "pr_interval_ms", "qrs_duration_ms", "qt_ms",
                 "qtc_bazett_ms", "qtc_fridericia_ms", "jt_ms", "t_duration_ms",
                 "atrial_rate_bpm"):
        fields[name] = feature(None, "bpm" if name == "atrial_rate_bpm" else "ms",
                               "not_implemented",
                               "Requires reliable P/QRS/T delineation and acquisition timing validation.")
    for name in ("p_axis_deg", "qrs_axis_deg", "t_axis_deg", "qrs_t_angle_deg"):
        fields[name] = feature(None, "degree", "not_supported",
                               "Requires multiple known ECG lead vectors; one channel is insufficient.")
    for name in ("p_amplitude_mv", "q_amplitude_mv", "r_amplitude_mv",
                 "s_amplitude_mv", "t_amplitude_mv", "st_level_mv"):
        fields[name] = feature(None, "mV", "not_supported",
                               "Unknown electrode-input voltage calibration and unvalidated waveform boundaries/filters.")
    for name in ("rhythm_diagnosis", "ectopic_beat_count", "ischemia_interpretation",
                 "conduction_interpretation", "hypertrophy_interpretation",
                 "pacemaker_detection"):
        fields[name] = feature(None, None, "not_implemented",
                               "No clinically validated detection or interpretation pipeline.")
    for name in ("sdnn_ms", "lf_power_ms2", "hf_power_ms2", "lf_hf_ratio"):
        fields[name] = feature(None, None, "not_implemented",
                               "Requires appropriate duration, normal-beat classification and validated HRV processing.")
    return fields


class MeasurementCapture:
    """Retain the full 20-second stream instead of only the 500 display points."""

    def __init__(self):
        self.events = []
        self.counts = Counter()
        self.segment = 0
        self.last_good = None
        self.last_arrival = None
        self.bad_signal = False
        self.first_beat = True

    def ingest(self, raw_line, elapsed):
        if not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("elapsed must be finite and nonnegative")
        if self.last_arrival is not None and elapsed < self.last_arrival:
            raise ValueError("receive timestamps must be nondecreasing")
        gap = self.last_arrival is not None and elapsed - self.last_arrival > GAP_SECONDS
        if gap:
            self.counts["host_receive_gaps"] += 1
            self.segment += 1
            self.first_beat = True
        self.last_arrival = elapsed
        event = {"received_elapsed_s": elapsed, "segment": self.segment}
        try:
            parts = raw_line.decode("utf-8").strip().split(",")
            if parts[0] in ("ECG", "BEAT") and len(parts) == 3:
                first, second = float(parts[1]), float(parts[2])
                if not all(math.isfinite(v) for v in (first, second)):
                    raise ValueError("non-finite")
                event["kind"] = parts[0]
                if parts[0] == "ECG":
                    event.update(filtered_adc_counts=first, firmware_average_bpm=second)
                    self.last_good = elapsed
                    self.bad_signal = False
                else:
                    valid = 333 <= first <= 1500 and 40 <= second <= 180
                    consistent = valid and abs(second - 60000 / first) <= 0.11
                    event.update(rr_ms=first, firmware_instant_bpm=second,
                                 accepted_by_legacy_flow=valid,
                                 bpm_consistent=consistent,
                                 boundary_interval=self.first_beat,
                                 signal_recent=(self.last_good is not None and
                                                elapsed - self.last_good <= GAP_SECONDS and
                                                not self.bad_signal))
                    self.first_beat = False
                    if not valid:
                        self.counts["rejected_beats"] += 1
                    if valid and not consistent:
                        self.counts["inconsistent_beats"] += 1
            elif parts == ["STATUS", "DISCONNECTED"]:
                event.update(kind="STATUS", status="DISCONNECTED")
            elif len(parts) == 3 and parts[:2] == ["STATUS", "POOR_SIGNAL"]:
                value = float(parts[2])
                if not math.isfinite(value):
                    raise ValueError("non-finite")
                event.update(kind="STATUS", status="POOR_SIGNAL", filtered_adc_counts=value)
            else:
                raise ValueError("unknown or malformed record")
        except (ValueError, UnicodeDecodeError):
            event.update(kind="INVALID", raw_hex=raw_line[:256].hex())
            self.counts["invalid_records"] += 1
            self.segment += 1
            self.first_beat = True
        if event["kind"] == "STATUS":
            self.counts[event["status"]] += 1
            if not self.bad_signal:
                self.segment += 1
            self.bad_signal = True
            self.first_beat = True
        self.events.append(event)

    def export(self, duration, outcome):
        good = [e for e in self.events if e["kind"] == "ECG"]
        samples = [e["filtered_adc_counts"] for e in good]
        beats = [e for e in self.events if e["kind"] == "BEAT"]
        rr = [e["rr_ms"] for e in beats if e["accepted_by_legacy_flow"]]
        flags = ["single_channel", "amplitude_uncalibrated", "device_timestamps_absent",
                 "firmware_detector_range_limited", "not_normal_to_normal_intervals",
                 "short_recording"]
        if self.counts["host_receive_gaps"]:
            flags.append("host_receive_gaps")
        if self.counts["DISCONNECTED"] or self.counts["POOR_SIGNAL"]:
            flags.append("signal_interrupted")
        if self.counts["invalid_records"]:
            flags.append("invalid_records")
        if self.counts["rejected_beats"] or self.counts["inconsistent_beats"]:
            flags.append("beat_records_rejected_or_inconsistent")
        if self.last_good is None or duration - self.last_good > GAP_SECONDS:
            flags.append("no_recent_waveform")
        # Count ratio is evidence, not an estimate of packet loss or medical SQI.
        ratio = len(samples) / (duration * 250) if duration > 0 else None
        if ratio is None or not 0.9 <= ratio <= 1.1:
            flags.append("sample_count_mismatch")
        blocked = outcome != "completed" or len(rr) < 5 or any(flag in flags for flag in (
            "host_receive_gaps", "signal_interrupted", "invalid_records",
            "beat_records_rejected_or_inconsistent", "no_recent_waveform", "sample_count_mismatch"))
        reason = "Failed acquisition/engineering quality checks; inspect evidence." if blocked else None
        stats = {}

        def add(name, value, unit, method):
            stats[name] = feature(None if blocked else value, unit, method, reason)

        if rr:
            mean = statistics.mean(rr)
            add("mean_rr_ms", mean, "ms", "arithmetic mean of legacy-accepted firmware RR")
            add("median_rr_ms", statistics.median(rr), "ms", "median firmware RR")
            add("min_rr_ms", min(rr), "ms", "minimum firmware RR")
            add("max_rr_ms", max(rr), "ms", "maximum firmware RR")
            add("heart_rate_bpm", 60000 / mean, "bpm", "60000 / mean RR")
            add("min_instant_rate_bpm", 60000 / max(rr), "bpm", "60000 / maximum RR")
            add("max_instant_rate_bpm", 60000 / min(rr), "bpm", "60000 / minimum RR")
        else:
            for name, unit in (("mean_rr_ms", "ms"), ("median_rr_ms", "ms"),
                               ("min_rr_ms", "ms"), ("max_rr_ms", "ms"),
                               ("heart_rate_bpm", "bpm"), ("min_instant_rate_bpm", "bpm"),
                               ("max_instant_rate_bpm", "bpm")):
                add(name, None, unit, "no accepted RR")
        sd = statistics.stdev(rr) if len(rr) > 1 else None
        add("sdrr_ms", sd, "ms", "sample SD of accepted RR; not SDNN")
        add("rr_cv_percent", 100 * sd / statistics.mean(rr) if sd is not None else None,
            "%", "100 * sample SD(RR) / mean(RR)")
        differences = []
        for a, b in zip(beats, beats[1:]):
            if (a["segment"] == b["segment"] and all(
                    e["accepted_by_legacy_flow"] and e["bpm_consistent"] and
                    e["signal_recent"] and not e["boundary_interval"] for e in (a, b))):
                differences.append(b["rr_ms"] - a["rr_ms"])
        add("rr_rmssd_ms", math.sqrt(statistics.mean(d*d for d in differences)) if differences else None,
            "ms", "successive RR differences within observed segments; not validated NN-HRV")
        add("prr50_percent", 100 * sum(abs(d) > 50 for d in differences) / len(differences) if differences else None,
            "%", "successive RR differences >50 ms / eligible pairs; not pNN50")
        for name in ("rr_rmssd_ms", "prr50_percent"):
            if not differences and not blocked:
                stats[name]["reason"] = "No eligible consecutive RR pairs."
        return {
            "algorithm_version": ALGORITHM_VERSION,
            "intended_use": "research_features_only",
            "clinical_use_ready": False,
            "quality": {"flags": flags, "engineering_checks_passed": not blocked,
                        "counts": dict(self.counts), "received_good_samples": len(samples),
                        "received_beat_events": len(beats), "eligible_rr_pairs": len(differences),
                        "good_sample_count_ratio_to_nominal": ratio,
                        "ratio_is_packet_loss_estimate": False,
                        "medical_signal_quality_score": None},
            "features": stats,
            "waveform_summary": {
                "unit": "filtered_adc_counts", "sample_count": len(samples),
                "minimum": min(samples) if samples else None,
                "maximum": max(samples) if samples else None,
                "peak_to_peak": max(samples) - min(samples) if samples else None,
                "mean": statistics.mean(samples) if samples else None,
                "standard_deviation": statistics.pstdev(samples) if samples else None,
                "is_electrode_voltage": False},
            "clinical_features": unavailable_clinical_features(),
            "acquisition": {
                "nominal_sample_rate_hz": 250, "device_timestamps_available": False,
                "time_basis": "host_monotonic_receive_elapsed_seconds",
                "timing_note": "USB/Tk batching; do not use receive times for wave intervals or pulse transit time.",
                "amplitude_unit": "filtered_adc_counts", "electrode_mv_per_count": None,
                "raw_adc_available": False, "lead_count": 1,
                "digital_filter": {"high_pass_alpha": 0.9876, "low_pass_alpha": 0.501},
                "firmware_reference": "arduinocodes/liveecg/liveecg.ino",
                "firmware_reference_is_verified_device_version": False,
                "adc_bits": 12, "baud": 115200},
            "events": list(self.events),
        }
```

## `ecg_intervals.py`

```python
"""Optional offline interval arithmetic from explicitly reviewed wave boundaries.

This does NOT find P/QRS/T waves. It keeps manually annotated research intervals
separate from automatic results, and never changes the original acquisition.
"""
import argparse
import json
import math
from pathlib import Path

from ecg_features import feature


def reviewed_intervals(record, annotations):
    research = record.get("research") or {}
    if not research.get("quality", {}).get("engineering_checks_passed"):
        raise ValueError("Acquisition must pass engineering quality checks before interval annotation")
    if (annotations.get("measurement_id") != record.get("measurement_id") or
            not annotations.get("measurement_id")):
        raise ValueError("Annotations must identify this measurement")
    if annotations.get("reviewed") is not True or not annotations.get("reviewer_id"):
        raise ValueError("Explicit reviewed=true and reviewer_id are required")
    samples = [e for e in research["events"] if e["kind"] == "ECG"]
    fs = research["acquisition"]["nominal_sample_rate_hz"]
    if isinstance(fs, bool) or not isinstance(fs, (int, float)) or not math.isfinite(fs) or fs <= 0:
        raise ValueError("Invalid sample rate")
    results = []
    previous_r = -1
    beats = annotations.get("beats")
    if not isinstance(beats, list) or not beats:
        raise ValueError("Provide a nonempty list of reviewed beats")
    allowed = {"p_onset", "p_offset", "qrs_onset", "r_peak", "qrs_offset",
               "t_onset", "t_offset", "previous_r_peak"}
    for beat in beats:
        if not isinstance(beat, dict) or set(beat) - allowed:
            raise ValueError("Unknown annotation field")
        for index in beat.values():
            if type(index) is not int or not 0 <= index < len(samples):
                raise ValueError("Boundaries must be integer indices into received ECG samples")
        if not {"qrs_onset", "r_peak", "qrs_offset"} <= beat.keys():
            raise ValueError("QRS onset, R peak and QRS offset are required")
        q, r, s = (beat[k] for k in ("qrs_onset", "r_peak", "qrs_offset"))
        if not q <= r <= s or q == s or r <= previous_r:
            raise ValueError("Invalid QRS ordering or repeated/out-of-order beat")
        previous_r = r
        if ("p_onset" in beat) != ("p_offset" in beat):
            raise ValueError("Supply both P boundaries or neither")
        if "p_onset" in beat and not beat["p_onset"] < beat["p_offset"] <= q:
            raise ValueError("Invalid P boundary ordering")
        if "t_offset" in beat and beat["t_offset"] <= s:
            raise ValueError("T offset must follow QRS offset")
        if "t_onset" in beat and ("t_offset" not in beat or not s <= beat["t_onset"] < beat["t_offset"]):
            raise ValueError("Invalid T boundary ordering")
        if "previous_r_peak" in beat and beat["previous_r_peak"] >= q:
            raise ValueError("Previous R peak must precede QRS onset")
        ms = lambda distance: distance * 1000 / fs
        qt = ms(beat["t_offset"] - q) if "t_offset" in beat else None
        rr_s = (r - beat["previous_r_peak"]) / fs if "previous_r_peak" in beat else None
        values = {
            "p_duration_ms": ms(beat["p_offset"] - beat["p_onset"]) if "p_onset" in beat else None,
            "pr_interval_ms": ms(q - beat["p_onset"]) if "p_onset" in beat else None,
            "qrs_duration_ms": ms(s - q),
            "qt_ms": qt,
            "jt_ms": ms(beat["t_offset"] - s) if qt is not None else None,
            "t_duration_ms": ms(beat["t_offset"] - beat["t_onset"]) if "t_onset" in beat else None,
            "qtc_bazett_ms": qt / math.sqrt(rr_s) if qt is not None and rr_s else None,
            "qtc_fridericia_ms": qt / rr_s ** (1/3) if qt is not None and rr_s else None,
        }
        results.append({"boundaries": dict(beat), "features": {
            name: feature(value, "ms", "reviewed boundaries; nominal sample clock",
                          "Required reviewed boundaries absent" if value is None else None)
            for name, value in values.items()}})
    return {"measurement_id": record["measurement_id"], "reviewer_id": annotations["reviewer_id"],
            "algorithm_version": "reviewed-interval-arithmetic-1.0", "clinical_use_ready": False,
            "is_automatic_delineation": False, "lead_name": record.get("lead_name", "unknown"),
            "nominal_sample_rate_hz": fs, "nominal_sample_period_ms": 1000/fs,
            "limitations": ["Nominal sample clock; device timing and loss are unverified",
                            "Human-supplied boundaries are not independently validated",
                            "Single-channel intervals are not global 12-lead measurements",
                            "No normal/abnormal classification"], "beats": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("annotations", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = reviewed_intervals(json.loads(args.record.read_text(encoding="utf-8")),
                                json.loads(args.annotations.read_text(encoding="utf-8")))
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2, allow_nan=False)
        output.write("\n")
```

## `ecg_record.py`

```python
import serial
import time
import csv

# =========================
# SETTINGS
# =========================

PORT = "COM4"       # তোমার ESP32 COM port
BAUD = 115200
RECORD_SECONDS = 60

OUTPUT_FILE = "ecg_data_relaxed.csv"

# =========================
# CONNECT TO ESP32
# =========================

print("Connecting to ESP32...")

ser = serial.Serial(PORT, BAUD, timeout=1)

time.sleep(2)

# পুরনো serial data clear
ser.reset_input_buffer()

print("ESP32 connected.")
print("Get ready...")

time.sleep(3)

print("Recording ECG for 60 seconds...")
print("Stay relaxed and do not move.")

sample_count = 0

# =========================
# RECORD ECG
# =========================

with open(OUTPUT_FILE, "w", newline="") as file:

    writer = csv.writer(file)

    # CSV header
    writer.writerow(["time_ms", "ecg"])

    start_time = time.time()

    while time.time() - start_time < RECORD_SECONDS:

        try:

            line = ser.readline().decode("utf-8").strip()

            if "," not in line:
                continue

            parts = line.split(",")

            if len(parts) != 2:
                continue

            time_ms = int(parts[0])
            ecg = int(parts[1])

            writer.writerow([time_ms, ecg])

            sample_count += 1

        except (ValueError, UnicodeDecodeError):
            continue

ser.close()

print()
print("Recording finished!")
print("Total samples:", sample_count)
print("Saved as:", OUTPUT_FILE)

if sample_count > 14000:
    print("Sample count looks good.")
else:
    print("WARNING: Sample count is lower than expected.")
```

## `test_ecg.py`

```python
import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from ecg_support import SerialLines, save_result


class ECGTests(unittest.TestCase):
    def test_fragmented_serial_records(self):
        reader = SerialLines()
        port = MagicMock(in_waiting=100)
        port.read.side_effect = [b"ECG,12", b",75\nBEAT,800,75\n"]
        self.assertEqual(reader.read(port), [])
        self.assertEqual(reader.read(port), [b"ECG,12,75", b"BEAT,800,75"])

    def test_results_are_unique_and_include_failed_attempts(self):
        with tempfile.TemporaryDirectory() as directory:
            kwargs = dict(started_at="2026-09-12T00:00:00+00:00", duration=20,
                          rr_values=[], signal_status="Poor", final_bpm=None,
                          outcome="signal_failed")
            first = save_result(directory, **kwargs)
            second = save_result(directory, **kwargs)
            self.assertNotEqual(first, second)
            self.assertIsNone(json.loads(first.read_text())["final_bpm"])
            self.assertEqual(len(list(Path(directory).glob("*.json"))), 2)

    def test_measurement_flow_and_stale_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            serial = MagicMock()
            serial.SerialException = OSError
            serial.Serial.return_value.read.return_value = b""
            serial.Serial.return_value.in_waiting = 0
            with patch.dict(sys.modules, {"serial": serial, "tkinter": MagicMock()}), \
                    patch.object(sys, "argv", ["ecg_live.py", "--results-dir", directory]), \
                    patch("time.sleep"), patch("time.monotonic", return_value=100):
                app = runpy.run_path("ecg_live.py")
                state = app["update"].__globals__
                app["start_measurement"]()
                serial.Serial.return_value.read.return_value = (
                    b"ECG,10,75\n" + b"BEAT,800,75\n" * 5)
                app["update"]()
                self.assertEqual(len(state["rr_values"]), 5)
                app["finish_measurement"]()
                result = json.loads(next(Path(directory).glob("*.json")).read_text())
                self.assertEqual(result["final_bpm"], 75)
                app["start_measurement"]()
                app["update"]()
                serial.Serial.return_value.read.return_value = b""
                with patch("time.monotonic", return_value=121):
                    app["update"]()
                results = [json.loads(p.read_text()) for p in Path(directory).glob("*.json")]
                self.assertTrue(any(r["outcome"] == "signal_failed" for r in results))
                self.assertFalse(state["measuring"])


if __name__ == "__main__":
    unittest.main()
```

## `requirements.txt`

```text
pyserial>=3.5,<4
```


# Appendix C — LEGACY code (reference only: contains the bugs listed in section 4, do NOT use)

## `arduinocodes/ecg/ecg.ino`

```cpp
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
```

## `arduinocodes/fourth/fourth.ino`

```cpp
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
```

## `arduinocodes/secondtwoline/secondtwoline.ino`

```cpp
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
```

## `BP_Project/sensor_monitor.py`

```python
import serial
import time
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from collections import deque
import pandas as pd
import numpy as np

from scipy.signal import butter, filtfilt, detrend


# =========================
# ESP32 SETTINGS
# =========================

PORT = "COM4"
BAUD = 115200

ser = serial.Serial(PORT, BAUD)

time.sleep(2)



# =========================
# FILTER FUNCTIONS
# =========================


def bandpass_filter(signal, low, high, fs):

    nyq = fs / 2

    low = low / nyq
    high = high / nyq

    b, a = butter(
        3,
        [low, high],
        btype="band"
    )

    return filtfilt(b, a, signal)



# ECG filter
def clean_ecg(signal):

    return bandpass_filter(
        signal,
        0.5,
        40,
        250
    )



# PPG filter
def clean_ppg(signal):

    signal = detrend(signal)

    return bandpass_filter(
        signal,
        0.5,
        5,
        100
    )



# =========================
# DATA STORAGE
# =========================

MAX_POINTS = 500


raw_ecg = deque(maxlen=MAX_POINTS)
raw_ppg = deque(maxlen=MAX_POINTS)


filtered_ecg = deque(maxlen=MAX_POINTS)
filtered_ppg = deque(maxlen=MAX_POINTS)



save_time=[]
save_ecg=[]
save_ppg=[]
save_red=[]
save_spo2=[]
save_hr=[]


spo2 = 0
hr = 0



# =========================
# GRAPH SETUP
# =========================

fig,(ax1,ax2)=plt.subplots(2,1)


ecg_line, = ax1.plot([])
ppg_line, = ax2.plot([])


ax1.set_title("Filtered ECG")
ax1.set_ylabel("Amplitude")


ax2.set_title("AC PPG Signal")
ax2.set_ylabel("Amplitude")


info = fig.text(
    0.75,
    0.92,
    ""
)



# =========================
# UPDATE
# =========================

def update(frame):

    global spo2,hr


    line = ser.readline().decode().strip()


    if line.startswith("Time"):
        return


    data=line.split(",")


    if len(data)!=6:
        return


    t=int(data[0])
    ecg=int(data[1])
    ir=int(data[2])
    red=int(data[3])


    if data[4]!="NA":
        spo2=int(data[4])


    if data[5]!="NA":
        hr=int(data[5])



    raw_ecg.append(ecg)
    raw_ppg.append(ir)



    if len(raw_ecg)>=100:


        ecg_array=np.array(raw_ecg)

        ppg_array=np.array(raw_ppg)



        ecg_clean=clean_ecg(ecg_array)


        ppg_clean=clean_ppg(ppg_array)



        filtered_ecg.clear()
        filtered_ppg.clear()


        filtered_ecg.extend(ecg_clean)

        filtered_ppg.extend(ppg_clean)



    # save raw data

    save_time.append(t)
    save_ecg.append(ecg)
    save_ppg.append(ir)
    save_red.append(red)
    save_spo2.append(spo2)
    save_hr.append(hr)



    ecg_line.set_data(
        range(len(filtered_ecg)),
        filtered_ecg
    )


    ppg_line.set_data(
        range(len(filtered_ppg)),
        filtered_ppg
    )


    ax1.relim()
    ax1.autoscale_view()


    ax2.relim()
    ax2.autoscale_view()



    info.set_text(
        f"SpO2: {spo2}%\nHR: {hr} BPM"
    )


    return ecg_line,ppg_line




ani=FuncAnimation(
    fig,
    update,
    interval=20
)


plt.show()



# =========================
# SAVE DATA
# =========================

ser.close()


df=pd.DataFrame({

"Time":save_time,
"ECG":save_ecg,
"PPG_IR":save_ppg,
"PPG_RED":save_red,
"SpO2":save_spo2,
"HR":save_hr

})


df.to_csv(
"patient_test_01.csv",
index=False
)


print("CSV saved")
```

## `BP_Project/pat_analysis.py`

```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from scipy.signal import butter, filtfilt, find_peaks


# ==========================
# LOAD CSV DATA
# ==========================

file = "patient_test_01.csv"

data = pd.read_csv(file)

time = data["Time"].values / 1000
ecg = data["ECG"].values
ppg = data["PPG_IR"].values


# ==========================
# FILTER FUNCTION
# ==========================

def bandpass(signal, low, high, fs):

    nyquist = fs / 2

    b, a = butter(
        3,
        [low / nyquist, high / nyquist],
        btype="band"
    )

    return filtfilt(b, a, signal)



# Sampling frequency
fs = 100



# ECG filtering
ecg_clean = bandpass(
    ecg,
    0.5,
    40,
    fs
)


# PPG filtering
ppg_clean = bandpass(
    ppg,
    0.5,
    5,
    fs
)



# ==========================
# ECG R PEAK DETECTION
# ==========================


# Squaring enhances QRS complex

ecg_squared = ecg_clean ** 2


# Moving window integration

window = int(0.15 * fs)


ecg_integrated = np.convolve(
    ecg_squared,
    np.ones(window) / window,
    mode="same"
)



# Adaptive threshold

threshold = (
    np.mean(ecg_integrated)
    +
    0.5 * np.std(ecg_integrated)
)



r_peaks, _ = find_peaks(

    ecg_integrated,

    distance=int(0.6 * fs),

    height=threshold,

    prominence=np.std(ecg_integrated)*0.3

)



# ==========================
# PPG PEAK DETECTION
# ==========================


ppg_peaks, _ = find_peaks(

    ppg_clean,

    distance=int(0.5 * fs),

    prominence=np.std(ppg_clean)*0.3

)



# ==========================
# PAT CALCULATION
# ==========================


PAT = []

matched_ecg = []

matched_ppg = []



for r in r_peaks:


    # PAT physiological range
    # 100 ms - 500 ms

    start = r + int(0.1 * fs)

    end = r + int(0.5 * fs)



    possible_ppg = ppg_peaks[

        (ppg_peaks >= start)
        &
        (ppg_peaks <= end)

    ]



    if len(possible_ppg) > 0:


        p = possible_ppg[0]


        pat_value = time[p] - time[r]


        PAT.append(pat_value)

        matched_ecg.append(r)

        matched_ppg.append(p)



# ==========================
# DISPLAY RESULTS
# ==========================


print("---------------------------")

print(
    "Detected ECG R peaks:",
    len(r_peaks)
)


print(
    "Detected PPG peaks:",
    len(ppg_peaks)
)


print(
    "Matched beats:",
    len(PAT)
)


print("---------------------------")



if len(PAT) > 0:


    print("PAT values (seconds):")


    for value in PAT:

        print(round(value,3))


    print("---------------------------")


    print(
        "Average PAT:",
        round(np.mean(PAT),3),
        "seconds"
    )


else:

    print("No valid PAT detected")



# ==========================
# GRAPH
# ==========================


plt.figure(figsize=(12,7))



# ECG

plt.subplot(2,1,1)


plt.plot(
    time,
    ecg_clean
)


plt.scatter(

    time[matched_ecg],

    ecg_clean[matched_ecg],

    color="red"

)


plt.title(
    "ECG R Peak Detection"
)



# PPG

plt.subplot(2,1,2)


plt.plot(
    time,
    ppg_clean
)


plt.scatter(

    time[matched_ppg],

    ppg_clean[matched_ppg],

    color="red"

)



plt.title(
    "PPG Peak Detection"
)


plt.xlabel(
    "Time (seconds)"
)



plt.tight_layout()


plt.show()
```

## `BP_Project/BP_estimation.py`

```python
import pandas as pd
import numpy as np

from scipy.signal import butter, filtfilt, find_peaks


# =========================
# LOAD DATA
# =========================

file = "patient_test_01.csv"

data = pd.read_csv(file)

time = data["Time"].values / 1000

ecg = data["ECG"].values

ppg = data["PPG_IR"].values


fs = 100



# =========================
# FILTER FUNCTION
# =========================

def bandpass(signal, low, high):

    nyq = fs / 2

    b, a = butter(
        3,
        [low / nyq, high / nyq],
        btype="band"
    )

    return filtfilt(b, a, signal)



# ECG filter for QRS detection
ecg_filtered = bandpass(
    ecg,
    5,
    20
)


# PPG filter
ppg_filtered = bandpass(
    ppg,
    0.5,
    5
)



# =========================
# ECG R PEAK DETECTION
# =========================


# Square ECG signal

ecg_squared = ecg_filtered ** 2



# Moving window integration

window = int(0.15 * fs)


ecg_integrated = np.convolve(
    ecg_squared,
    np.ones(window) / window,
    mode="same"
)



# Adaptive threshold

threshold = (
    np.mean(ecg_integrated)
    +
    0.25 * np.std(ecg_integrated)
)



ecg_peaks, _ = find_peaks(

    ecg_integrated,

    distance=int(0.6 * fs),

    height=threshold

)



# =========================
# PPG PEAK DETECTION
# =========================


ppg_peaks, _ = find_peaks(

    ppg_filtered,

    distance=int(0.5 * fs),

    prominence=np.std(ppg_filtered)*0.3

)



# =========================
# PAT CALCULATION
# =========================


PAT = []


for r in ecg_peaks:


    # Search PPG peak
    # 100 ms to 500 ms after ECG R peak

    start = r + int(0.1 * fs)

    end = r + int(0.5 * fs)



    possible = ppg_peaks[

        (ppg_peaks >= start)
        &
        (ppg_peaks <= end)

    ]



    if len(possible) > 0:


        p = possible[0]


        PAT.append(
            time[p] - time[r]
        )



if len(PAT) > 0:

    avg_PAT = np.mean(PAT)

else:

    avg_PAT = 0.25



# =========================
# HEART RATE
# =========================


if len(ecg_peaks) > 2:


    RR = np.diff(
        time[ecg_peaks]
    )


    HR = 60 / np.mean(RR)


else:

    HR = 0



# =========================
# CUFFLESS BP ESTIMATION
# =========================


# Calibration equation
# Smaller PAT = higher BP


SBP = 150 - (80 * avg_PAT)


DBP = 100 - (40 * avg_PAT)



# Limit values

SBP = max(
    90,
    min(SBP,180)
)


DBP = max(
    50,
    min(DBP,120)
)



# =========================
# FINAL OUTPUT
# =========================


print("==============================")

print("AI CUFFLESS BP MONITOR")

print("==============================")


print()


print("Heart Rate:")

print(
    round(HR),
    "BPM"
)


print()


print("Average PAT:")

print(
    round(avg_PAT,3),
    "seconds"
)


print()


print("Estimated Blood Pressure:")


print(
    "SYS:",
    round(SBP),
    "mmHg"
)


print(
    "DIA:",
    round(DBP),
    "mmHg"
)


print()


print("==============================")
```

## `BP_Project/final_BP_system.py`

```python
import pandas as pd
import numpy as np

from scipy.signal import butter, filtfilt, find_peaks


# =========================
# LOAD DATA
# =========================

FILE = "patient_test_01.csv"

data = pd.read_csv(FILE)


time = data["Time"].values / 1000

ecg = data["ECG"].values

ppg = data["PPG_IR"].values


spo2_data = data["SpO2"].replace("NA", np.nan)
hr_data = data["HR"].replace("NA", np.nan)



# =========================
# FILTER
# =========================

fs = 100


def bandpass(signal, low, high):

    nyq = fs/2

    b,a = butter(
        3,
        [low/nyq, high/nyq],
        btype="band"
    )

    return filtfilt(b,a,signal)



# ECG QRS enhancement

ecg_clean = bandpass(
    ecg,
    5,
    20
)



# PPG pulse extraction

ppg_clean = bandpass(
    ppg,
    0.5,
    5
)



# =========================
# ECG R PEAK DETECTION
# =========================

ecg_energy = ecg_clean ** 2


window = int(0.12*fs)


integrated_ecg = np.convolve(
    ecg_energy,
    np.ones(window)/window,
    mode="same"
)


threshold = (
    np.mean(integrated_ecg)
    +
    0.2*np.std(integrated_ecg)
)


r_peaks,_ = find_peaks(

    integrated_ecg,

    distance=int(0.6*fs),

    height=threshold

)



# =========================
# PPG PEAK DETECTION
# =========================

ppg_peaks,_ = find_peaks(

    ppg_clean,

    distance=int(0.5*fs),

    prominence=np.std(ppg_clean)*0.25

)



# =========================
# PAT MATCHING
# =========================

PAT = []


for r in r_peaks:


    start = r + int(0.1*fs)

    end = r + int(0.5*fs)


    candidates = ppg_peaks[
        (ppg_peaks >= start)
        &
        (ppg_peaks <= end)
    ]


    if len(candidates):

        p = candidates[0]


        pat = time[p]-time[r]


        if 0.1 <= pat <= 0.5:

            PAT.append(pat)



# =========================
# VALUES
# =========================

if len(PAT):

    avg_PAT = np.mean(PAT)

else:

    # fallback if detection fails
    avg_PAT = 0.25



# Use MAX30102 measured values

HR = np.nanmean(hr_data)

SpO2 = np.nanmean(spo2_data)



if np.isnan(HR):
    HR = 70


if np.isnan(SpO2):
    SpO2 = 98



# =========================
# BP MODEL
# =========================

# PAT based calibration

SBP = 150 - (80 * avg_PAT)

DBP = 100 - (40 * avg_PAT)


# reasonable display limits

SBP = max(90,min(SBP,180))

DBP = max(50,min(DBP,120))



# =========================
# FINAL OUTPUT
# =========================

print("\n==============================")

print(" AI CUFFLESS BP MONITOR ")

print("==============================\n")


print("ECG Signal : DETECTED")

print("PPG Signal : DETECTED")


print("\nHeart Rate:")

print(round(HR),"BPM")


print("\nSpO2:")

print(round(SpO2),"%")



print("\nValid PAT:")

print(round(avg_PAT,3),"seconds")



print("\nEstimated Blood Pressure:")

print(
    "SYS:",
    round(SBP),
    "mmHg"
)


print(
    "DIA:",
    round(DBP),
    "mmHg"
)


print("\n==============================")
```

## `BP_Project/AI_BP_monitor.py`

```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from scipy.signal import butter, filtfilt, find_peaks


# =====================================
# SETTINGS
# =====================================

FILE = "patient_test_01.csv"

FS = 100



# =====================================
# LOAD DATA
# =====================================

data = pd.read_csv(FILE)


time = data["Time"].values / 1000

ecg = data["ECG"].values

ppg = data["PPG_IR"].values


hr_data = pd.to_numeric(
    data["HR"],
    errors="coerce"
)

spo2_data = pd.to_numeric(
    data["SpO2"],
    errors="coerce"
)



# =====================================
# FILTER FUNCTION
# =====================================

def bandpass_filter(signal, low, high):

    nyquist = FS / 2

    b, a = butter(
        3,
        [
            low / nyquist,
            high / nyquist
        ],
        btype="band"
    )

    return filtfilt(
        b,
        a,
        signal
    )



# =====================================
# SIGNAL FILTERING
# =====================================

ecg_filtered = bandpass_filter(
    ecg,
    5,
    25
)


ppg_filtered = bandpass_filter(
    ppg,
    0.5,
    5
)



# =====================================
# ECG POLARITY CORRECTION
# =====================================

# Convert dominant negative ECG into positive

if abs(np.min(ecg_filtered)) > abs(np.max(ecg_filtered)):

    ecg_filtered = -ecg_filtered



# Remove baseline

ecg_clean = (
    ecg_filtered -
    np.mean(ecg_filtered)
)



# =====================================
# ECG R PEAK DETECTION
# =====================================

r_peaks, _ = find_peaks(

    ecg_clean,

    distance=int(0.55 * FS),

    prominence=np.std(ecg_clean) * 0.8

)



# =====================================
# PPG PEAK DETECTION
# =====================================

ppg_peaks, _ = find_peaks(

    ppg_filtered,

    distance=int(0.5 * FS),

    prominence=np.std(ppg_filtered) * 0.3

)



# =====================================
# PAT CALCULATION
# =====================================

PAT = []


for r in r_peaks:


    start = r + int(0.08 * FS)

    end = r + int(0.45 * FS)


    possible = ppg_peaks[

        (ppg_peaks >= start)

        &

        (ppg_peaks <= end)

    ]


    if len(possible) > 0:


        p = possible[0]


        value = time[p] - time[r]


        if 0.1 < value < 0.5:

            PAT.append(value)



if len(PAT) > 0:

    avg_PAT = np.mean(PAT)

else:

    avg_PAT = 0.25



# =====================================
# SENSOR VALUES
# =====================================

HR = np.nanmean(hr_data)

SpO2 = np.nanmean(spo2_data)



if np.isnan(HR):

    HR = 70


if np.isnan(SpO2):

    SpO2 = 98



# =====================================
# BP ESTIMATION MODEL
# =====================================


SYS = 150 - (80 * avg_PAT)

DIA = 100 - (40 * avg_PAT)



SYS = np.clip(
    SYS,
    90,
    180
)


DIA = np.clip(
    DIA,
    50,
    120
)



# =====================================
# FINAL OUTPUT
# =====================================

print("\n================================")

print(" AI CUFFLESS BP MONITOR ")

print("================================")


print("\nECG Signal : DETECTED")

print("PPG Signal : DETECTED")


print("\nHeart Rate:")

print(
    round(HR),
    "BPM"
)


print("\nSpO2:")

print(
    round(SpO2),
    "%"
)


print("\nValid PAT:")

print(
    round(avg_PAT,3),
    "seconds"
)


print("\nEstimated Blood Pressure:")

print(
    "SYS:",
    round(SYS),
    "mmHg"
)


print(
    "DIA:",
    round(DIA),
    "mmHg"
)


print("\n================================")



# =====================================
# GRAPH DISPLAY
# =====================================


plt.figure(figsize=(12,7))


# -------- ECG --------

plt.subplot(2,1,1)


plt.plot(
    time,
    ecg_clean,
    linewidth=1
)


plt.scatter(

    time[r_peaks],

    ecg_clean[r_peaks],

    color="red",

    s=40

)


plt.title(
    "Positive ECG R Peak Detection"
)


plt.ylabel(
    "Amplitude"
)



# -------- PPG --------


plt.subplot(2,1,2)


plt.plot(

    time,

    ppg_filtered,

    linewidth=1

)


plt.scatter(

    time[ppg_peaks],

    ppg_filtered[ppg_peaks],

    color="red",

    s=40

)


plt.title(
    "PPG Pulse Peak Detection"
)


plt.xlabel(
    "Time (seconds)"
)


plt.ylabel(
    "Amplitude"
)



plt.tight_layout()

plt.show()
```

## `BP_Project/AI_BP_Final.py`

```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from scipy.signal import butter, filtfilt, find_peaks


# ==================================
# LOAD DATA
# ==================================

data = pd.read_csv("live_data.csv")


time = data["Time"].values
ecg = data["ECG"].values
ppg = data["PPG_IR"].values

spo2_data = data["SpO2"].values
hr_data = data["HR"].values



# ==================================
# SAMPLING FREQUENCY
# ==================================

fs = 1000



# ==================================
# FILTER FUNCTION
# ==================================

def bandpass_filter(signal, low, high):

    nyquist = fs / 2

    b, a = butter(
        3,
        [low/nyquist, high/nyquist],
        btype="band"
    )

    filtered = filtfilt(
        b,
        a,
        signal
    )

    return filtered



# ECG filter
ecg_filtered = bandpass_filter(
    ecg,
    5,
    25
)


# PPG filter
ppg_filtered = bandpass_filter(
    ppg,
    0.5,
    8
)



# ==================================
# ECG R PEAK DETECTION
# ==================================

r_peaks, _ = find_peaks(
    ecg_filtered,
    distance=int(0.45*fs),
    prominence=120
)



# ==================================
# PPG PULSE PEAK DETECTION
# ==================================

ppg_peaks, _ = find_peaks(
    ppg_filtered,
    distance=int(0.45*fs),
    prominence=150
)



# ==================================
# HEART RATE
# ==================================

if len(r_peaks) > 1:

    rr_interval = np.diff(r_peaks) / fs

    heart_rate = 60 / np.mean(rr_interval)

else:

    heart_rate = np.mean(hr_data)



# ==================================
# PAT CALCULATION
# ==================================

PAT = []


for r in r_peaks:

    possible_ppg = ppg_peaks[
        ppg_peaks > r
    ]


    if len(possible_ppg) > 0:

        delay = (
            possible_ppg[0] - r
        ) / fs


        # only physiological positive PAT
        if 0.15 <= delay <= 0.6:

            PAT.append(delay)



if len(PAT) > 0:

    average_PAT = np.mean(PAT)

else:

    average_PAT = 0.3



# ==================================
# SpO2 VALUE
# ==================================

SpO2 = np.mean(
    spo2_data[-50:]
)



# ==================================
# CUFFLESS BP ESTIMATION
# ==================================

SYS = 120 - ((average_PAT - 0.30) * 55)

DIA = 80 - ((average_PAT - 0.30) * 30)



SYS = np.clip(
    SYS,
    90,
    160
)


DIA = np.clip(
    DIA,
    50,
    110
)



# ==================================
# OUTPUT
# ==================================

print()
print("==============================")
print(" AI CUFFLESS BP MONITOR ")
print("==============================")

print()

print("ECG Signal : DETECTED")

print("PPG Signal : DETECTED")

print()

print("Heart Rate:")
print(round(heart_rate), "BPM")

print()

print("SpO2:")
print(round(SpO2), "%")

print()

print("Valid PAT:")
print(round(average_PAT,3), "seconds")

print()

print("Estimated Blood Pressure:")

print(
    "SYS:",
    round(SYS),
    "mmHg"
)

print(
    "DIA:",
    round(DIA),
    "mmHg"
)

print()

print("==============================")



# ==================================
# GRAPH
# ==================================

plt.figure(figsize=(12,8))


plt.subplot(2,1,1)

plt.plot(
    ecg_filtered
)

plt.scatter(
    r_peaks,
    ecg_filtered[r_peaks],
    color="red"
)

plt.title(
    "ECG R Peak Detection"
)


plt.subplot(2,1,2)

plt.plot(
    ppg_filtered
)

plt.scatter(
    ppg_peaks,
    ppg_filtered[ppg_peaks],
    color="red"
)

plt.title(
    "PPG Pulse Peak Detection"
)


plt.tight_layout()

plt.show()
```

## `BP_Project/PPG_processing.py`

```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from scipy.signal import butter, filtfilt, find_peaks, detrend



# ==============================
# LOAD DATA
# ==============================

data = pd.read_csv("live_data.csv")

ppg = data["PPG_IR"].values

fs = 1000

time = np.arange(len(ppg)) / fs



# ==============================
# BANDPASS FILTER
# ==============================

def bandpass(signal, low, high):

    nyq = fs / 2

    b, a = butter(
        3,
        [low/nyq, high/nyq],
        btype="band"
    )

    return filtfilt(
        b,
        a,
        signal
    )



# ==============================
# PPG FILTERING
# ==============================

ppg_filtered = bandpass(
    ppg,
    0.5,
    4
)



# ==============================
# REMOVE BASELINE
# ==============================

ppg_clean = detrend(
    ppg_filtered
)



# ==============================
# NORMALIZATION
# ==============================

ppg_clean = (
    ppg_clean /
    np.std(ppg_clean)
)



# Limit extreme motion artifacts

ppg_clean = np.clip(
    ppg_clean,
    -3,
    3
)



# ==============================
# SMOOTHING
# ==============================

window = 40


ppg_smooth = np.convolve(
    ppg_clean,
    np.ones(window)/window,
    mode="same"
)



# ==============================
# FIRST DERIVATIVE
# ==============================

ppg_derivative = np.diff(
    ppg_smooth
)



# ==============================
# PULSE DETECTION
# ==============================

threshold = (
    np.std(ppg_derivative)
    *
    0.35
)


ppg_peaks, properties = find_peaks(

    ppg_derivative,

    distance=int(0.35*fs),

    prominence=threshold

)


# compensate derivative shift

ppg_peaks = ppg_peaks + 1



# ==============================
# REMOVE WRONG PEAKS
# ==============================

if len(ppg_peaks) > 1:

    intervals = (
        np.diff(ppg_peaks)
        /
        fs
    )


    valid = (
        (intervals > 0.4)
        &
        (intervals < 1.5)
    )


    valid_indices = np.where(valid)[0]


    if len(valid_indices) > 0:

        ppg_peaks = ppg_peaks[
            np.append(valid_indices, valid_indices[-1]+1)
        ]



# ==============================
# HEART RATE
# ==============================

if len(ppg_peaks) > 1:

    pulse_interval = (
        np.diff(ppg_peaks)
        /
        fs
    )


    ppg_hr = (
        60 /
        np.mean(pulse_interval)
    )

else:

    ppg_hr = 0



# ==============================
# DISPLAY
# ==============================

plt.figure(
    figsize=(14,6)
)


plt.plot(

    time,

    ppg_smooth,

    linewidth=1.5,

    label="Processed PPG"

)



plt.scatter(

    time[ppg_peaks],

    ppg_smooth[ppg_peaks],

    color="red",

    s=55,

    label="Pulse Peaks"

)



plt.title(

    "Advanced PPG Pulse Detection",

    fontsize=18,

    fontweight="bold"

)



plt.xlabel(
    "Time (seconds)"
)


plt.ylabel(
    "Normalized Amplitude"
)



plt.grid(
    alpha=0.3
)



plt.legend()



plt.text(

    0.02,

    0.95,

    f"Detected Peaks: {len(ppg_peaks)}\n"
    f"PPG Heart Rate: {ppg_hr:.1f} BPM",

    transform=plt.gca().transAxes,

    fontsize=13,

    verticalalignment="top",

    bbox=dict(

        boxstyle="round",

        facecolor="whitesmoke",

        edgecolor="black"

    )

)



plt.show()



# ==============================
# TERMINAL OUTPUT
# ==============================

print("==============================")
print("ADVANCED PPG ANALYSIS")
print("==============================")

print(
    "Detected Peaks:",
    len(ppg_peaks)
)

print(
    "PPG Heart Rate:",
    round(ppg_hr,2),
    "BPM"
)
```

## `BP_Project/simple_report_dashboard.py`

```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt, find_peaks


# =========================================
# LOAD DATA
# =========================================

data = pd.read_csv("live_data.csv")

ecg = data["ECG"].values
ppg = data["PPG_IR"].values
spo2_data = data["SpO2"].values
hr_data = data["HR"].values

fs = 1000
time = np.arange(len(ecg)) / fs


# =========================================
# FILTER FUNCTION
# =========================================

def bandpass_filter(signal, low, high, fs, order=3):
    nyq = 0.5 * fs
    b, a = butter(order, [low / nyq, high / nyq], btype="band")
    return filtfilt(b, a, signal)


# =========================================
# FILTER SIGNALS
# =========================================

ecg_filtered = bandpass_filter(ecg, 5, 25, fs)
ppg_filtered = bandpass_filter(ppg, 0.5, 8, fs)


# =========================================
# PEAK DETECTION
# =========================================

r_peaks, _ = find_peaks(
    ecg_filtered,
    distance=int(0.45 * fs),
    prominence=120
)

ppg_peaks, _ = find_peaks(
    ppg_filtered,
    distance=int(0.45 * fs),
    prominence=150
)


# =========================================
# HEART RATE
# =========================================

if len(r_peaks) > 1:
    rr_intervals_sec = np.diff(r_peaks) / fs
    observed_hr = 60 / np.mean(rr_intervals_sec)
    avg_rr_ms = np.mean(rr_intervals_sec) * 1000
    rr_variability_percent = (np.std(rr_intervals_sec) / np.mean(rr_intervals_sec)) * 100
else:
    observed_hr = np.mean(hr_data)
    avg_rr_ms = 0
    rr_variability_percent = 0


# =========================================
# RHYTHM REGULARITY
# =========================================

if rr_variability_percent < 10:
    rhythm_status = "Regular"
else:
    rhythm_status = "Irregular"


# =========================================
# PAT CALCULATION
# =========================================

pat_values = []

for r in r_peaks:
    next_ppg = ppg_peaks[ppg_peaks > r]

    if len(next_ppg) > 0:
        pat = (next_ppg[0] - r) / fs

        if 0.15 <= pat <= 0.60:
            pat_values.append(pat)

if len(pat_values) > 0:
    avg_pat = np.mean(pat_values)
else:
    avg_pat = 0.30


# =========================================
# BLOOD PRESSURE ESTIMATION
# =========================================

sys_bp = 120 - ((avg_pat - 0.30) * 55)
dia_bp = 80 - ((avg_pat - 0.30) * 30)

sys_bp = np.clip(sys_bp, 90, 160)
dia_bp = np.clip(dia_bp, 50, 110)


# =========================================
# OPTIONAL SpO2
# =========================================

spo2_value = np.mean(spo2_data[-50:])


# =========================================
# SCREENING COMMENT
# =========================================

comment_lines = []

# Heart rate comment
if 60 <= observed_hr <= 100:
    comment_lines.append("Heart rate is within the normal range.")
elif observed_hr < 60:
    comment_lines.append("Heart rate appears lower than the normal range.")
else:
    comment_lines.append("Heart rate appears higher than the normal range.")

# Rhythm comment
if rhythm_status == "Regular":
    comment_lines.append("Rhythm appears regular.")
else:
    comment_lines.append("Rhythm appears irregular and may need further observation.")

# Blood pressure comment
if sys_bp < 120 and dia_bp < 80:
    comment_lines.append("Estimated blood pressure is within an acceptable range.")
elif 120 <= sys_bp < 130 and dia_bp < 80:
    comment_lines.append("Estimated blood pressure appears slightly elevated.")
else:
    comment_lines.append("Estimated blood pressure appears above the normal range.")

# Final note
comment_lines.append("This is a prototype screening result and not a final medical diagnosis.")

screening_comment = " ".join(comment_lines)


# =========================================
# CREATE REPORT DASHBOARD
# =========================================

fig = plt.figure(figsize=(14, 10))
fig.suptitle("AI CUFFLESS BLOOD PRESSURE MONITOR REPORT", fontsize=24, fontweight="bold")

# ---------------- TOP TEXT PANEL ----------------
ax_text = fig.add_axes([0.08, 0.73, 0.84, 0.18])
ax_text.axis("off")

ax_text.text(
    0.5, 0.88,
    f"Observed Heart Rate: {observed_hr:.1f} BPM",
    ha="center",
    va="center",
    fontsize=20,
    fontweight="bold"
)

ax_text.text(
    0.5, 0.65,
    f"Average RR Interval: {avg_rr_ms:.1f} ms",
    ha="center",
    va="center",
    fontsize=15
)

ax_text.text(
    0.5, 0.45,
    f"Rhythm Regularity: {rhythm_status} (RR variability {rr_variability_percent:.1f}%)",
    ha="center",
    va="center",
    fontsize=15
)

ax_text.text(
    0.5, 0.25,
    f"Estimated Blood Pressure: {round(sys_bp)} / {round(dia_bp)} mmHg",
    ha="center",
    va="center",
    fontsize=15
)

ax_text.text(
    0.5, 0.05,
    f"SpO2: {round(spo2_value)} %    |    PAT: {avg_pat:.3f} seconds",
    ha="center",
    va="center",
    fontsize=15
)


# ---------------- ECG GRAPH ----------------
ax1 = fig.add_axes([0.10, 0.40, 0.80, 0.18])
ax1.plot(time, ecg_filtered, color="blue", linewidth=1.2)
ax1.scatter(time[r_peaks], ecg_filtered[r_peaks], color="red", s=30)
ax1.set_title("ECG Signal", fontsize=16, fontweight="bold")
ax1.set_ylabel("Amplitude")
ax1.grid(True, alpha=0.3)


# ---------------- PPG GRAPH ----------------
ax2 = fig.add_axes([0.10, 0.17, 0.80, 0.18])
ax2.plot(time, ppg_filtered, color="green", linewidth=1.2)
ax2.scatter(time[ppg_peaks], ppg_filtered[ppg_peaks], color="red", s=30)
ax2.set_title("PPG Signal", fontsize=16, fontweight="bold")
ax2.set_xlabel("Time (seconds)")
ax2.set_ylabel("Amplitude")
ax2.grid(True, alpha=0.3)


# ---------------- COMMENT PANEL ----------------
ax_comment = fig.add_axes([0.08, 0.02, 0.84, 0.10])
ax_comment.axis("off")

ax_comment.text(
    0.5, 0.78,
    "SCREENING COMMENT",
    ha="center",
    va="center",
    fontsize=17,
    fontweight="bold"
)

ax_comment.text(
    0.5, 0.30,
    screening_comment,
    ha="center",
    va="center",
    fontsize=13,
    wrap=True
)

plt.show()
```

## `BP_Project/final_dashboard.py`

```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt, find_peaks


# ==============================
# LOAD DATA
# ==============================

data = pd.read_csv("live_data.csv")

ecg = data["ECG"].values
ppg = data["PPG_IR"].values

spo2 = np.mean(data["SpO2"].values[-50:])
hr = np.mean(data["HR"].values[-50:])


# ==============================
# FILTER
# ==============================

def bandpass(signal, low, high, fs=1000, order=3):

    nyq = fs / 2

    b, a = butter(
        order,
        [low/nyq, high/nyq],
        btype="band"
    )

    return filtfilt(b, a, signal)



ecg_filtered = bandpass(ecg,5,25)
ppg_filtered = bandpass(ppg,0.5,8)



# ==============================
# PEAK DETECTION
# ==============================

r_peaks,_ = find_peaks(
    ecg_filtered,
    distance=400,
    prominence=100
)


ppg_peaks,_ = find_peaks(
    ppg_filtered,
    distance=400,
    prominence=100
)



# ==============================
# RR CALCULATION
# ==============================

fs = 1000


if len(r_peaks)>1:

    rr = np.diff(r_peaks)/fs

    avg_rr = np.mean(rr)*1000

    rr_variation = (
        np.std(rr)/np.mean(rr)
    )*100


else:

    avg_rr = 0
    rr_variation = 0



if rr_variation < 10:
    rhythm = "Regular"

else:
    rhythm = "Irregular"



# ==============================
# PAT
# ==============================

pat=[]


for r in r_peaks:

    future = ppg_peaks[ppg_peaks > r]

    if len(future):

        value=(future[0]-r)/fs

        if 0.15 < value < 0.6:

            pat.append(value)



if len(pat):

    avg_pat=np.mean(pat)

else:

    avg_pat=0.3



# ==============================
# BP ESTIMATION
# ==============================

SYS = 120 - ((avg_pat-0.3)*55)

DIA = 80 - ((avg_pat-0.3)*30)


SYS=np.clip(SYS,90,160)
DIA=np.clip(DIA,50,110)



# ==============================
# SCREENING COMMENT
# ==============================


if (
    60 <= hr <=100
    and rhythm=="Regular"
    and SYS <130
    and DIA <85
):

    comment = (
        "The screening result looks good.\n"
        "Heart rhythm appears regular and estimated\n"
        "heart rate and blood pressure are within\n"
        "an acceptable range."
    )


elif rhythm=="Irregular":

    comment = (
        "Possible rhythm irregularity detected.\n"
        "Further observation is recommended."
    )


elif SYS>=130:

    comment = (
        "Estimated blood pressure appears elevated.\n"
        "Regular monitoring is recommended."
    )


else:

    comment = (
        "The screening result requires further observation."
    )



# ==============================
# DASHBOARD
# ==============================


fig = plt.figure(figsize=(13,9))

fig.suptitle(
    "AI CUFFLESS BLOOD PRESSURE MONITOR REPORT",
    fontsize=22,
    fontweight="bold"
)



# -------- VALUES --------

ax_info=fig.add_axes(
    [0.08,0.72,0.84,0.18]
)

ax_info.axis("off")


info = f"""

Observed Heart Rate : {hr:.1f} BPM


Average RR Interval : {avg_rr:.1f} ms


Rhythm Regularity : {rhythm}


Estimated Blood Pressure

SYS : {SYS:.0f} mmHg
DIA : {DIA:.0f} mmHg


SpO2 : {spo2:.0f} %

PAT : {avg_pat:.3f} seconds

"""


ax_info.text(
    0.5,
    0.5,
    info,
    ha="center",
    va="center",
    fontsize=14
)



# -------- ECG --------

ax1=fig.add_axes(
    [0.1,0.45,0.8,0.18]
)

ax1.plot(ecg_filtered)

ax1.scatter(
    r_peaks,
    ecg_filtered[r_peaks],
    color="red"
)

ax1.set_title("ECG Signal")

ax1.grid(True)



# -------- PPG --------

ax2=fig.add_axes(
    [0.1,0.22,0.8,0.18]
)


ax2.plot(ppg_filtered)

ax2.scatter(
    ppg_peaks,
    ppg_filtered[ppg_peaks],
    color="red"
)


ax2.set_title("PPG Signal")

ax2.grid(True)



# -------- COMMENT --------

ax3=fig.add_axes(
    [0.1,0.02,0.8,0.12]
)

ax3.axis("off")


ax3.text(
    0.5,
    0.75,
    "SCREENING COMMENT",
    ha="center",
    fontsize=16,
    fontweight="bold"
)


ax3.text(
    0.5,
    0.25,
    comment,
    ha="center",
    fontsize=13
)



plt.show()
```

## `BP_Project/extract_signals.m`

```matlab
clc;
clear;
close all;

%% ===============================
%  LOAD DATASET
% ================================

load('Part_1.mat');

disp('Dataset loaded successfully');

% Check dataset size
disp('Dataset structure:');
disp(size(Part_1));


%% ===============================
%  SELECT FIRST RECORD
% ================================

signal = Part_1{1};

disp('Selected first record');
disp('Signal size:');
disp(size(signal));


% Separate channels

Channel_1 = signal(1,:);
Channel_2 = signal(2,:);
Channel_3 = signal(3,:);


%% ===============================
%  PLOT COMPLETE SIGNALS
% ================================

figure('Name','Complete Raw Signals');

subplot(3,1,1)
plot(Channel_1)
grid on
title('Channel 1 - Complete Signal')


subplot(3,1,2)
plot(Channel_2)
grid on
title('Channel 2 - Complete Signal')


subplot(3,1,3)
plot(Channel_3)
grid on
title('Channel 3 - Complete Signal')



%% ===============================
%  ZOOMED SIGNAL VIEW
% ================================

% Sampling frequency assumption
Fs = 1000;   

% First 10 seconds
samples = 1:(10*Fs);


figure('Name','First 10 Seconds');

subplot(3,1,1)
plot(samples/Fs, Channel_1(samples))
grid on
xlabel('Time (seconds)')
ylabel('Amplitude')
title('Channel 1 - First 10 Seconds')


subplot(3,1,2)
plot(samples/Fs, Channel_2(samples))
grid on
xlabel('Time (seconds)')
ylabel('Amplitude')
title('Channel 2 - First 10 Seconds')


subplot(3,1,3)
plot(samples/Fs, Channel_3(samples))
grid on
xlabel('Time (seconds)')
ylabel('Amplitude')
title('Channel 3 - First 10 Seconds')



%% ===============================
%  SAVE EXTRACTED SIGNALS
% ================================

save('extracted_signals.mat', ...
    'Channel_1', ...
    'Channel_2', ...
    'Channel_3', ...
    'Fs');


disp('Extraction completed successfully');
disp('Saved file: extracted_signals.mat');
```

## `BP_Project/BP_processing.m`

```matlab
clc;
clear;
close all;

% Load extracted signals
load('extracted_signals.mat');

% Assign channels
PPG = Channel_1;
ECG = Channel_2;
BP  = Channel_3;

Fs = 1000;

t = (0:length(ECG)-1)/Fs;


figure;

subplot(3,1,1)
plot(t,PPG)
grid on
title('Raw PPG Signal')
xlabel('Time (s)')
ylabel('Amplitude')


subplot(3,1,2)
plot(t,ECG)
grid on
title('Raw ECG Signal')
xlabel('Time (s)')
ylabel('Amplitude')


subplot(3,1,3)
plot(t,BP)
grid on
title('Reference BP Signal')
xlabel('Time (s)')
ylabel('Amplitude')
```

## `BP_Project/ECG_processing.m`

```matlab
clc;
clear;
close all;

%% Load extracted ECG signal

load('extracted_signals.mat');

Fs = 1000;

ECG = Channel_2;

ECG = ECG(:)';


%% Time vector

t = (0:length(ECG)-1)/Fs;


%% Bandpass filter (5-40 Hz)

low_cutoff = 5;
high_cutoff = 40;

[b,a] = butter(4,...
    [low_cutoff high_cutoff]/(Fs/2),...
    'bandpass');

ECG_filtered = filtfilt(b,a,ECG);


% Remove DC component

ECG_filtered = ECG_filtered - mean(ECG_filtered);



%% Filtered ECG plot

figure;

plot(t,ECG_filtered);

grid on;

title('Filtered ECG Signal');

xlabel('Time (s)');
ylabel('Amplitude');



%% ===============================
% R PEAK DETECTION
% ===============================


ECG_abs = abs(ECG_filtered);


% Smooth ECG envelope

smooth_ECG = movmean(ECG_abs,50);


% Final threshold

threshold = 0.45*max(smooth_ECG);



% Detect candidate peaks

[candidate_peaks,candidate_locs] = findpeaks(...
    smooth_ECG,...
    'MinPeakHeight',threshold,...
    'MinPeakDistance',450);



%% Refine R peak locations

search_window = 80;

R_peaks = zeros(size(candidate_locs));


for i = 1:length(candidate_locs)

    start_point = max(candidate_locs(i)-search_window,1);

    end_point = min(candidate_locs(i)+search_window,...
                    length(ECG_filtered));


    segment = ECG_filtered(start_point:end_point);


    [~,index] = max(segment);


    R_peaks(i)=start_point+index-1;

end



%% Remove invalid and duplicate peaks

R_peaks = unique(R_peaks);


% Remove peaks closer than physiological RR distance

min_RR_samples = 450;


valid_peaks = [];


for i = 1:length(R_peaks)

    if isempty(valid_peaks)

        valid_peaks = R_peaks(i);

    elseif (R_peaks(i)-valid_peaks(end)) > min_RR_samples

        valid_peaks(end+1)=R_peaks(i);

    end

end


R_peaks = valid_peaks;



%% R peak time

R_peak_time = R_peaks/Fs;



%% Heart rate calculation

if length(R_peak_time)>1

    RR = diff(R_peak_time);

    HeartRate = 60/mean(RR);

else

    RR = [];

    HeartRate = NaN;

end


disp('Estimated Heart Rate:')
disp(HeartRate)


disp('Number of detected R peaks:')
disp(length(R_peaks))



%% Full ECG R peak plot


figure;

plot(t,ECG_filtered);

hold on;


plot(R_peak_time,...
     ECG_filtered(R_peaks),...
     'ro',...
     'MarkerSize',8,...
     'LineWidth',1.5);


grid on;


title('Final ECG R Peak Detection');


xlabel('Time (s)');

ylabel('Amplitude');


legend('Filtered ECG','R Peaks');



%% Zoomed ECG plot


figure;


plot(t,ECG_filtered);


hold on;


plot(R_peak_time,...
     ECG_filtered(R_peaks),...
     'ro',...
     'MarkerSize',8,...
     'LineWidth',1.5);


grid on;


title('Zoomed ECG R Peak Detection');


xlabel('Time (s)');

ylabel('Amplitude');


legend('Filtered ECG','R Peaks');


xlim([3 5]);



%% Save ECG features


save('ECG_features.mat',...
    'ECG_filtered',...
    'R_peaks',...
    'R_peak_time',...
    'RR',...
    'HeartRate',...
    'Fs');


disp('ECG processing completed successfully');

disp('ECG features saved to ECG_features.mat');
```

## `BP_Project/ECG_feature_extraction.m`

```matlab
clc;
clear;
close all;


%% ==========================================
% ECG FEATURE EXTRACTION WITH VALID INDEX
% ==========================================


%% Load ECG data

load('Part_1.mat');

Fs = 1000;

num_records = length(Part_1);



%% Storage

ECG_feature_matrix = [];

ECG_valid_index = [];



%% Process all records

for k = 1:num_records

    fprintf('Processing ECG record %d/%d\n',...
        k,num_records);


    data = Part_1{k};


    % ECG channel

    ECG = data(1,:);



    %% ===============================
    % ECG Filtering
    % ===============================

    [b,a] = butter(4,...
        [5 40]/(Fs/2),...
        'bandpass');


    ECG_filtered = filtfilt(b,a,ECG);



    %% ===============================
    % R Peak Detection
    % ===============================

    ECG_abs = abs(ECG_filtered);


    smooth_ECG = movmean(ECG_abs,50);


    threshold = 0.45*max(smooth_ECG);


    [~,R_locs] = findpeaks(...
        smooth_ECG,...
        'MinPeakHeight',threshold,...
        'MinPeakDistance',450);



    % Skip poor signals

    if length(R_locs)<3

        continue

    end



    %% ===============================
    % ECG Features
    % ===============================


    RR = diff(R_locs)/Fs;


    HeartRate = 60/mean(RR);



    features = [

        HeartRate;

        mean(RR);

        min(RR);

        max(RR);

        std(RR);

        mean(R_locs);

        max(R_locs);

        min(R_locs);

        std(R_locs)

    ];



    %% Store features


    ECG_feature_matrix = [

        ECG_feature_matrix;

        features'

    ];


    % Save original record number

    ECG_valid_index(end+1)=k;


end



%% Save ECG features


save('ECG_features.mat',...
    'ECG_feature_matrix',...
    'ECG_valid_index');


disp('=================================')

disp('ECG feature extraction completed')

disp('=================================')



size(ECG_feature_matrix)

length(ECG_valid_index)
```

## `BP_Project/PPG_feature_extraction.m`

```matlab
clc;
clear;
close all;


%% ==========================================
% PPG FEATURE EXTRACTION WITH VALID INDEX
% ==========================================


%% Load Dataset

load('Part_1.mat');

Fs = 1000;

num_records = length(Part_1);


%% Storage

PPG_feature_matrix = [];

PPG_valid_index = [];



%% Process all records

for k = 1:num_records

    fprintf('Processing PPG record %d/%d\n',...
        k,num_records);


    data = Part_1{k};


    ECG = data(1,:);

    PPG = data(3,:);



    %% ===============================
    % ECG R Peak Detection
    % ===============================


    [b,a] = butter(4,...
        [5 40]/(Fs/2),...
        'bandpass');


    ECG_filtered = filtfilt(b,a,ECG);


    ECG_abs = abs(ECG_filtered);


    smooth_ECG = movmean(ECG_abs,50);


    threshold = 0.45*max(smooth_ECG);


    [~,R_locs] = findpeaks(...
        smooth_ECG,...
        'MinPeakHeight',threshold,...
        'MinPeakDistance',450);



    %% ===============================
    % PPG Peak Detection
    % ===============================


    PPG_filtered = smoothdata(PPG,'movmean',50);


    [PPG_peaks,PPG_locs] = findpeaks(...
        PPG_filtered,...
        'MinPeakDistance',450,...
        'MinPeakProminence',0.1);



    if length(R_locs)<2 || length(PPG_locs)<2

        continue

    end



    %% ===============================
    % PAT Calculation
    % ===============================


    PAT = [];


    for i = 1:length(R_locs)


        next_ppg = PPG_locs(PPG_locs > R_locs(i));


        if ~isempty(next_ppg)


            delay = next_ppg(1)-R_locs(i);


            PAT(end+1)=delay/Fs;


        end

    end



    if isempty(PAT)

        continue

    end



    %% ===============================
    % PPG Features
    % ===============================


    features = [

        mean(PAT)
        std(PAT)
        min(PAT)
        max(PAT)

        mean(PPG_filtered)
        std(PPG_filtered)
        max(PPG_filtered)
        min(PPG_filtered)

    ];



    %% Store Features


    PPG_feature_matrix = [

        PPG_feature_matrix;
        features'

    ];


    % Store original record number

    PPG_valid_index(end+1)=k;


end



%% Save Results


save('PPG_features.mat',...
    'PPG_feature_matrix',...
    'PPG_valid_index');


disp('=================================')

disp('PPG feature extraction completed')

disp('=================================')


size(PPG_feature_matrix)

length(PPG_valid_index)
```

## `BP_Project/BP_dataset_generation.m`

```matlab
clc;
clear;
close all;


%% ==========================================
% Generate BP Training Dataset
% ==========================================


load('Part_1.mat');

disp('Dataset loaded');


Fs = 1000;

num_records = length(Part_1);


%% Storage

ECG_feature_matrix = [];

BP_label_matrix = [];



%% ==========================================
% Process all records
% ==========================================

for k = 1:num_records


    fprintf('Processing record %d / %d\n',...
        k,num_records);


    data = Part_1{k};


    % Channels

    ECG = data(1,:);

    ABP = data(2,:);



    %% ECG processing

    [b,a] = butter(4,...
        [5 40]/(Fs/2),...
        'bandpass');


    ECG_filtered = filtfilt(b,a,ECG);



    ECG_abs = abs(ECG_filtered);

    smooth_ECG = movmean(ECG_abs,50);


    threshold = 0.45*max(smooth_ECG);


    [~,locs] = findpeaks(...
        smooth_ECG,...
        'MinPeakHeight',threshold,...
        'MinPeakDistance',450);



    if length(locs)<2
        continue
    end



    RR = diff(locs)/Fs;


    HR = 60/mean(RR);



    ECG_features = [

        HR;
        mean(RR);
        min(RR);
        max(RR);
        std(RR);
        mean(locs);
        max(locs);
        min(locs);
        std(locs)

    ];


    %% ABP processing


    [SBP_peaks,~] = findpeaks(ABP,...
        'MinPeakDistance',400,...
        'MinPeakProminence',10);



    [DBP_points,~] = findpeaks(-ABP,...
        'MinPeakDistance',400,...
        'MinPeakProminence',5);



    DBP_points = -DBP_points;



    if isempty(SBP_peaks) || isempty(DBP_points)

        continue

    end



    SBP = mean(SBP_peaks);

    DBP = mean(DBP_points);

    MAP = DBP+(SBP-DBP)/3;



    %% Store


    ECG_feature_matrix = [
        ECG_feature_matrix;
        ECG_features'
    ];


    BP_label_matrix = [
        BP_label_matrix;
        SBP DBP MAP
    ];


end



%% Save dataset


save('BP_training_dataset.mat',...
    'ECG_feature_matrix',...
    'BP_label_matrix');


disp('================================')
disp('BP dataset generation completed')
disp('================================')


size(ECG_feature_matrix)

size(BP_label_matrix)
```

## `BP_Project/ECG_PPG_feature_fusion.m`

```matlab
clc;
clear;
close all;


%% Load ECG and PPG data

load('ECG_features.mat');

load('PPG_features.mat');

load('BP_training_dataset.mat');


disp('Feature files loaded');


%% Find common records

[common_index, ECG_pos, PPG_pos] = intersect(...
    ECG_valid_index,...
    PPG_valid_index);


disp('Matching records found:')

length(common_index)



%% Select matching features

ECG_features = ECG_feature_matrix(ECG_pos,:);

PPG_features = PPG_feature_matrix(PPG_pos,:);

BP_labels = BP_label_matrix(ECG_pos,:);



%% Combine ECG + PPG

Fusion_features = [

    ECG_features ...
    PPG_features

];


%% Check sizes

disp('Fusion feature size')

size(Fusion_features)


disp('BP label size')

size(BP_labels)



%% Save

save('ECG_PPG_Fusion_Dataset.mat',...
    'Fusion_features',...
    'BP_labels');


disp('ECG + PPG fusion dataset saved successfully');
```

## `BP_Project/BP_feature_extraction.m`

```matlab
clc;
clear;
close all;


%% Load ECG and PPG data

load('ECG_features.mat');

load('PPG_features.mat');

load('BP_training_dataset.mat');


disp('Feature files loaded');


%% Find common records

[common_index, ECG_pos, PPG_pos] = intersect(...
    ECG_valid_index,...
    PPG_valid_index);


disp('Matching records found:')

length(common_index)



%% Select matching features

ECG_features = ECG_feature_matrix(ECG_pos,:);

PPG_features = PPG_feature_matrix(PPG_pos,:);

BP_labels = BP_label_matrix(ECG_pos,:);



%% Combine ECG + PPG

Fusion_features = [

    ECG_features ...
    PPG_features

];


%% Check sizes

disp('Fusion feature size')

size(Fusion_features)


disp('BP label size')

size(BP_labels)



%% Save

save('ECG_PPG_Fusion_Dataset.mat',...
    'Fusion_features',...
    'BP_labels');


disp('ECG + PPG fusion dataset saved successfully');
```

## `BP_Project/BP_model_training.m`

```matlab
clc;
clear;
close all;


%% ==========================================
% BP MODEL TRAINING
% MATLAB R2018a Compatible
% ==========================================


%% Load ECG Features

load('ECG_features.mat');

disp('ECG features loaded successfully');


%% Load BP Labels

load('BP_labels.mat');

disp('BP labels loaded successfully');



%% ==========================================
% Prepare ECG Input Features
% ==========================================

% Available ECG variables:
% HeartRate
% RR
% R_peaks
% R_peak_time
% ECG_filtered


X = [
    HeartRate;
    mean(RR);
    min(RR);
    max(RR);
    std(RR);
    mean(R_peaks);
    max(R_peaks);
    min(R_peaks);
    std(R_peaks)
];


% Convert to row vector

X = X';



%% ==========================================
% Prepare BP Target Values
% ==========================================

Target_SBP = SBP;

Target_DBP = DBP;

Target_MAP = MAP;


Y = [
    Target_SBP Target_DBP Target_MAP
];



%% ==========================================
% Normalize ECG Features
% ==========================================

[X_norm,X_settings] = mapminmax(X');

X_norm = X_norm';



%% ==========================================
% Train Regression Models
% ==========================================


% SBP Model

SBP_model = fitrsvm(...
    X_norm,...
    Y(:,1),...
    'KernelFunction','gaussian',...
    'Standardize',true);



% DBP Model

DBP_model = fitrsvm(...
    X_norm,...
    Y(:,2),...
    'KernelFunction','gaussian',...
    'Standardize',true);



% MAP Model

MAP_model = fitrsvm(...
    X_norm,...
    Y(:,3),...
    'KernelFunction','gaussian',...
    'Standardize',true);



disp('BP regression models trained successfully');



%% ==========================================
% Prediction Test
% ==========================================


SBP_prediction = predict(SBP_model,X_norm);

DBP_prediction = predict(DBP_model,X_norm);

MAP_prediction = predict(MAP_model,X_norm);



disp('=================================')

disp('Predicted BP Values')

disp('=================================')


fprintf('Predicted SBP = %.2f mmHg\n',...
    SBP_prediction);


fprintf('Predicted DBP = %.2f mmHg\n',...
    DBP_prediction);


fprintf('Predicted MAP = %.2f mmHg\n',...
    MAP_prediction);



disp('=================================')

disp('Actual BP Values')

disp('=================================')


fprintf('Actual SBP = %.2f mmHg\n',...
    Target_SBP);


fprintf('Actual DBP = %.2f mmHg\n',...
    Target_DBP);


fprintf('Actual MAP = %.2f mmHg\n',...
    Target_MAP);



%% ==========================================
% Save Model
% ==========================================


save('BP_model.mat',...
    'SBP_model',...
    'DBP_model',...
    'MAP_model',...
    'X_settings');


disp('BP model saved successfully');
```

## `BP_Project/BP_final_model_training.m`

```matlab
clc;
clear;
close all;


%% ==========================================
% FINAL BP MODEL TRAINING
% ==========================================


%% Load Dataset

load('BP_training_dataset.mat');

disp('BP training dataset loaded successfully');


%% Separate Input and Output

X = ECG_feature_matrix;

Y = BP_label_matrix;


%% Remove invalid data

valid_index = all(~isnan(X),2) & all(~isnan(Y),2);

X = X(valid_index,:);
Y = Y(valid_index,:);



%% Normalize Features

mu = mean(X);

sigma = std(X);

X_norm = (X - mu)./sigma;



%% Train-Test Split

rng(1);

N = size(X_norm,1);

random_index = randperm(N);


train_size = round(0.8*N);


train_idx = random_index(1:train_size);

test_idx = random_index(train_size+1:end);



X_train = X_norm(train_idx,:);

Y_train = Y(train_idx,:);


X_test = X_norm(test_idx,:);

Y_test = Y(test_idx,:);



% Save test index for final evaluation

save('test_indices.mat','test_idx');


disp('Training and testing data prepared');



%% ==========================================
% Train Regression Models
% ==========================================


SBP_model = fitrensemble(...
    X_train,...
    Y_train(:,1),...
    'Method','Bag');


DBP_model = fitrensemble(...
    X_train,...
    Y_train(:,2),...
    'Method','Bag');


MAP_model = fitrensemble(...
    X_train,...
    Y_train(:,3),...
    'Method','Bag');



disp('BP regression models trained successfully');



%% ==========================================
% Quick Test Prediction
% ==========================================


SBP_test_prediction = predict(SBP_model,X_test);

DBP_test_prediction = predict(DBP_model,X_test);

MAP_test_prediction = predict(MAP_model,X_test);



%% Calculate Test RMSE


SBP_RMSE = sqrt(mean((SBP_test_prediction-Y_test(:,1)).^2));

DBP_RMSE = sqrt(mean((DBP_test_prediction-Y_test(:,2)).^2));

MAP_RMSE = sqrt(mean((MAP_test_prediction-Y_test(:,3)).^2));



disp('===============================')

disp('Initial Test Performance')

disp('===============================')


fprintf('SBP RMSE = %.2f mmHg\n',SBP_RMSE);

fprintf('DBP RMSE = %.2f mmHg\n',DBP_RMSE);

fprintf('MAP RMSE = %.2f mmHg\n',MAP_RMSE);



%% ==========================================
% Save Final Model
% ==========================================


save('Final_BP_Model.mat',...
    'SBP_model',...
    'DBP_model',...
    'MAP_model',...
    'mu',...
    'sigma');



disp('=================================')

disp('Final BP Model saved successfully')

disp('=================================')
```

## `BP_Project/BP_Testing.m`

```matlab
clc;
clear;
close all;


%% Load trained BP model

load('Final_BP_Model.mat');

disp('Final BP model loaded successfully');


%% Load ECG features

load('ECG_features.mat');

disp('ECG features loaded successfully');



%% Prepare ECG feature vector
% Same features used during training

X_test = [

    HeartRate;

    mean(RR);

    min(RR);

    max(RR);

    std(RR);

    mean(R_peaks);

    max(R_peaks);

    min(R_peaks);

    std(R_peaks)

];


% Convert to row vector

X_test = X_test';



%% Normalize using training parameters

X_test_norm = (X_test - mu)./sigma;



%% BP Prediction

Predicted_SBP = predict(SBP_model,X_test_norm);

Predicted_DBP = predict(DBP_model,X_test_norm);

Predicted_MAP = predict(MAP_model,X_test_norm);



%% Display Result

disp('=============================')

disp('Predicted Blood Pressure')

disp('=============================')


fprintf('Predicted SBP = %.2f mmHg\n',...
    Predicted_SBP);


fprintf('Predicted DBP = %.2f mmHg\n',...
    Predicted_DBP);


fprintf('Predicted MAP = %.2f mmHg\n',...
    Predicted_MAP);
```

## `BP_Project/BP_Model_Evaluation.m`

```matlab
clc;
clear;
close all;


%% ==========================================
% BP MODEL EVALUATION
% ==========================================


%% Load Dataset

load('BP_training_dataset.mat');

disp('Dataset loaded successfully');


%% Load Final Model

load('Final_BP_Model.mat');

disp('Final BP model loaded successfully');



%% Prepare Data

X = ECG_feature_matrix;

Y = BP_label_matrix;



%% Normalize Features

X_norm = (X - mu)./sigma;



%% Prediction

SBP_prediction = predict(SBP_model,X_norm);

DBP_prediction = predict(DBP_model,X_norm);

MAP_prediction = predict(MAP_model,X_norm);



%% ==========================================
% Calculate Performance Metrics
% ==========================================


% SBP

SBP_MAE = mean(abs(SBP_prediction - Y(:,1)));

SBP_RMSE = sqrt(mean((SBP_prediction - Y(:,1)).^2));

SBP_R = corr(SBP_prediction,Y(:,1));


% DBP

DBP_MAE = mean(abs(DBP_prediction - Y(:,2)));

DBP_RMSE = sqrt(mean((DBP_prediction - Y(:,2)).^2));

DBP_R = corr(DBP_prediction,Y(:,2));


% MAP

MAP_MAE = mean(abs(MAP_prediction - Y(:,3)));

MAP_RMSE = sqrt(mean((MAP_prediction - Y(:,3)).^2));

MAP_R = corr(MAP_prediction,Y(:,3));



%% Display Results

disp('=================================')
disp('BP Model Performance')
disp('=================================')


fprintf('SBP MAE = %.2f mmHg\n',SBP_MAE);
fprintf('SBP RMSE = %.2f mmHg\n',SBP_RMSE);
fprintf('SBP Correlation = %.2f\n\n',SBP_R);


fprintf('DBP MAE = %.2f mmHg\n',DBP_MAE);
fprintf('DBP RMSE = %.2f mmHg\n',DBP_RMSE);
fprintf('DBP Correlation = %.2f\n\n',DBP_R);


fprintf('MAP MAE = %.2f mmHg\n',MAP_MAE);
fprintf('MAP RMSE = %.2f mmHg\n',MAP_RMSE);
fprintf('MAP Correlation = %.2f\n',MAP_R);



%% ==========================================
% Plot Results
% ==========================================


figure;

plot(Y(:,1),'b','LineWidth',1.5);

hold on;

plot(SBP_prediction,'r','LineWidth',1.5);

grid on;

title('SBP Prediction');

xlabel('Sample');

ylabel('SBP (mmHg)');

legend('Actual SBP','Predicted SBP');



figure;

plot(Y(:,2),'b','LineWidth',1.5);

hold on;

plot(DBP_prediction,'r','LineWidth',1.5);

grid on;

title('DBP Prediction');

xlabel('Sample');

ylabel('DBP (mmHg)');

legend('Actual DBP','Predicted DBP');



figure;

plot(Y(:,3),'b','LineWidth',1.5);

hold on;

plot(MAP_prediction,'r','LineWidth',1.5);

grid on;

title('MAP Prediction');

xlabel('Sample');

ylabel('MAP (mmHg)');

legend('Actual MAP','Predicted MAP');



%% Save Results

save('BP_Model_Performance.mat',...
    'SBP_MAE',...
    'SBP_RMSE',...
    'SBP_R',...
    'DBP_MAE',...
    'DBP_RMSE',...
    'DBP_R',...
    'MAP_MAE',...
    'MAP_RMSE',...
    'MAP_R');



disp('Performance results saved successfully');
```

## `BP_Project/BP_Final_Test_Evaluation.m`

```matlab
clc;
clear;
close all;


%% Load files

load('BP_training_dataset.mat');
load('Final_BP_Model.mat');
load('test_indices.mat');


disp('Files loaded successfully');


%% Select only unseen test samples

X_test = ECG_feature_matrix(test_idx,:);

Y_test = BP_label_matrix(test_idx,:);



%% Normalize

X_test_norm = (X_test - mu)./sigma;



%% Predict

SBP_pred = predict(SBP_model,X_test_norm);

DBP_pred = predict(DBP_model,X_test_norm);

MAP_pred = predict(MAP_model,X_test_norm);



%% Metrics


SBP_MAE = mean(abs(SBP_pred-Y_test(:,1)));
SBP_RMSE = sqrt(mean((SBP_pred-Y_test(:,1)).^2));
SBP_R = corr(SBP_pred,Y_test(:,1));


DBP_MAE = mean(abs(DBP_pred-Y_test(:,2)));
DBP_RMSE = sqrt(mean((DBP_pred-Y_test(:,2)).^2));
DBP_R = corr(DBP_pred,Y_test(:,2));


MAP_MAE = mean(abs(MAP_pred-Y_test(:,3)));
MAP_RMSE = sqrt(mean((MAP_pred-Y_test(:,3)).^2));
MAP_R = corr(MAP_pred,Y_test(:,3));



%% Display

disp('==============================')
disp('FINAL TEST PERFORMANCE')
disp('==============================')


fprintf('SBP MAE  = %.2f mmHg\n',SBP_MAE);
fprintf('SBP RMSE = %.2f mmHg\n',SBP_RMSE);
fprintf('SBP R    = %.2f\n\n',SBP_R);


fprintf('DBP MAE  = %.2f mmHg\n',DBP_MAE);
fprintf('DBP RMSE = %.2f mmHg\n',DBP_RMSE);
fprintf('DBP R    = %.2f\n\n',DBP_R);


fprintf('MAP MAE  = %.2f mmHg\n',MAP_MAE);
fprintf('MAP RMSE = %.2f mmHg\n',MAP_RMSE);
fprintf('MAP R    = %.2f\n',MAP_R);



%% Save final result

save('Final_Test_Performance.mat',...
'SBP_MAE','SBP_RMSE','SBP_R',...
'DBP_MAE','DBP_RMSE','DBP_R',...
'MAP_MAE','MAP_RMSE','MAP_R');


disp('Final test performance saved');
```

## `BP_Project/Fusion_BP_Model_Training.m`

```matlab
clc;
clear;
close all;


%% ==========================================
% ECG + PPG FUSION BP MODEL TRAINING
% ==========================================


%% Load Fusion Dataset

load('ECG_PPG_Fusion_Dataset.mat');

disp('ECG + PPG fusion dataset loaded successfully');


%% Input and Output

X = Fusion_features;

Y = BP_labels;



%% Remove invalid data

valid_index = all(~isnan(X),2) & all(~isnan(Y),2);

X = X(valid_index,:);

Y = Y(valid_index,:);



%% Normalize Features

mu = mean(X);

sigma = std(X);

X_norm = (X - mu)./sigma;



%% Train-Test Split

rng(1);

N = size(X_norm,1);

index = randperm(N);


train_size = round(0.8*N);


train_index = index(1:train_size);

test_index = index(train_size+1:end);



X_train = X_norm(train_index,:);

Y_train = Y(train_index,:);


X_test = X_norm(test_index,:);

Y_test = Y(test_index,:);



% Save test index for final evaluation

save('Fusion_test_indices.mat','test_index');



disp('Training and testing data prepared');



%% ==========================================
% Train Models
% ==========================================


% SBP model

SBP_model = fitrensemble(...
    X_train,...
    Y_train(:,1),...
    'Method','Bag');



% DBP model

DBP_model = fitrensemble(...
    X_train,...
    Y_train(:,2),...
    'Method','Bag');



% MAP model

MAP_model = fitrensemble(...
    X_train,...
    Y_train(:,3),...
    'Method','Bag');



disp('ECG + PPG BP models trained successfully');



%% ==========================================
% Quick Test
% ==========================================


SBP_prediction = predict(SBP_model,X_test);

DBP_prediction = predict(DBP_model,X_test);

MAP_prediction = predict(MAP_model,X_test);



SBP_RMSE = sqrt(mean((SBP_prediction-Y_test(:,1)).^2));

DBP_RMSE = sqrt(mean((DBP_prediction-Y_test(:,2)).^2));

MAP_RMSE = sqrt(mean((MAP_prediction-Y_test(:,3)).^2));



disp('===============================')

disp('Fusion Model Initial Performance')

disp('===============================')


fprintf('SBP RMSE = %.2f mmHg\n',SBP_RMSE);

fprintf('DBP RMSE = %.2f mmHg\n',DBP_RMSE);

fprintf('MAP RMSE = %.2f mmHg\n',MAP_RMSE);



%% Save Final Fusion Model


save('Fusion_BP_Model.mat',...
    'SBP_model',...
    'DBP_model',...
    'MAP_model',...
    'mu',...
    'sigma');


disp('================================')

disp('Fusion BP Model saved successfully')

disp('================================')
```

## `BP_Project/Fusion_BP_Model_Evaluation.m`

```matlab
clc;
clear;
close all;


%% ==========================================
% ECG + PPG FUSION MODEL EVALUATION
% ==========================================


%% Load files

load('ECG_PPG_Fusion_Dataset.mat');

load('Fusion_BP_Model.mat');

load('Fusion_test_indices.mat');


disp('Fusion dataset and model loaded successfully');



%% Select unseen test samples

X_test = Fusion_features(test_index,:);

Y_test = BP_labels(test_index,:);



%% Normalize using training parameters

X_test_norm = (X_test - mu)./sigma;



%% Prediction

SBP_pred = predict(SBP_model,X_test_norm);

DBP_pred = predict(DBP_model,X_test_norm);

MAP_pred = predict(MAP_model,X_test_norm);



%% ==========================================
% Performance Metrics
% ==========================================


% SBP

SBP_MAE = mean(abs(SBP_pred - Y_test(:,1)));

SBP_RMSE = sqrt(mean((SBP_pred - Y_test(:,1)).^2));

SBP_R = corr(SBP_pred,Y_test(:,1));



% DBP

DBP_MAE = mean(abs(DBP_pred - Y_test(:,2)));

DBP_RMSE = sqrt(mean((DBP_pred - Y_test(:,2)).^2));

DBP_R = corr(DBP_pred,Y_test(:,2));



% MAP

MAP_MAE = mean(abs(MAP_pred - Y_test(:,3)));

MAP_RMSE = sqrt(mean((MAP_pred - Y_test(:,3)).^2));

MAP_R = corr(MAP_pred,Y_test(:,3));



%% Display Results

disp('=================================')

disp('FINAL ECG + PPG FUSION PERFORMANCE')

disp('=================================')


fprintf('SBP MAE  = %.2f mmHg\n',SBP_MAE);
fprintf('SBP RMSE = %.2f mmHg\n',SBP_RMSE);
fprintf('SBP R    = %.2f\n\n',SBP_R);



fprintf('DBP MAE  = %.2f mmHg\n',DBP_MAE);
fprintf('DBP RMSE = %.2f mmHg\n',DBP_RMSE);
fprintf('DBP R    = %.2f\n\n',DBP_R);



fprintf('MAP MAE  = %.2f mmHg\n',MAP_MAE);
fprintf('MAP RMSE = %.2f mmHg\n',MAP_RMSE);
fprintf('MAP R    = %.2f\n',MAP_R);



%% ==========================================
% Plot Results
% ==========================================


figure;

plot(Y_test(:,1),'b','LineWidth',1.5);
hold on;
plot(SBP_pred,'r','LineWidth',1.5);

grid on;

title('ECG + PPG Fusion: SBP Prediction');

xlabel('Test Samples');

ylabel('SBP (mmHg)');

legend('Actual SBP','Predicted SBP');



figure;

plot(Y_test(:,2),'b','LineWidth',1.5);
hold on;
plot(DBP_pred,'r','LineWidth',1.5);

grid on;

title('ECG + PPG Fusion: DBP Prediction');

xlabel('Test Samples');

ylabel('DBP (mmHg)');

legend('Actual DBP','Predicted DBP');



figure;

plot(Y_test(:,3),'b','LineWidth',1.5);
hold on;
plot(MAP_pred,'r','LineWidth',1.5);

grid on;

title('ECG + PPG Fusion: MAP Prediction');

xlabel('Test Samples');

ylabel('MAP (mmHg)');

legend('Actual MAP','Predicted MAP');



%% Save Results

save('Fusion_Model_Performance.mat',...
    'SBP_MAE','SBP_RMSE','SBP_R',...
    'DBP_MAE','DBP_RMSE','DBP_R',...
    'MAP_MAE','MAP_RMSE','MAP_R');



disp('Fusion model performance saved successfully');
```


# Appendix D — project documents

## `BP_Project/FIXES.md`

```markdown
# ECG + cuffless BP — review of flaws and fixes (2026-09-28)

## A. Live hardware diagnosis (captured from COM4 today)

The ESP32 was running a sketch **not in this folder**, at **500000 baud**
(lines `E,...`, `P,...`, `U,...`). At 115200 its output is garbage. Decoded 10 s:

| Signal | Finding | Meaning |
|---|---|---|
| AD8232 LO+/LO− | both trip together, **exactly 50 Hz**, 37 % of samples | mains hum is saturating the AD8232 |
| AD8232 OUTPUT | 2026–4095, often stuck at 4095 | heartbeat buried in hum → **LED can't blink** |
| MAX30102 IR/RED | ≈1730 / 1945 | sensor works (I2C OK) but **no finger** (with a finger it's ~100 000) |

**AD8232 fix, in order:** RL (right-leg, usually green) electrode firmly on skin ·
3.5 mm plug pushed fully into the jack · laptop on battery (charger unplugged) ·
fresh gel electrodes on clean skin, wait 1 min · RA under right collarbone, LA under
left collarbone, RL right lower abdomen · twist the three leads together · sit still.
Then run `python hardware_check.py` until it prints `OK: ... heart rate`.

## B. Firmware flaws

1. **Old combined sketch really ran at 25 Hz, not 250 Hz.** `getIR()` and `getRed()`
   each block until a *new* MAX30102 sample arrives, plus `delay(10)` and the SpO2
   routine → 40 ms per line (checked in `live_data.csv` and `patient_test_01.csv`:
   every row is 40 ms apart). QRS complexes are ~80 ms wide, so R peaks were
   missed and aliased. RED and IR also came from different samples.
2. That sketch was never saved in `arduinocodes/`.
3. `while(1)` when MAX30102 is missing froze the ECG too.
4. **Fix:** `arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino` (compiles for ESP32): fixed
   250 Hz ECG clock, non-blocking FIFO read of the MAX30102 (100 Hz), 115200 baud,
   `t_ms,ecg,ir,red,lo`. SpO2/HR/BP are computed in Python.

## C. Python flaws

1. **Wrong sampling rate everywhere.** Dashboards used `fs = 1000`, other scripts `fs = 100`;
   the data was 25 Hz. With `fs = 1000`, `distance=int(0.45*fs)` = 450 samples = **18 s**, and
   RR/PAT were divided by 1000 instead of 25. The dashboard's "92 BPM, RR 655 ms, PAT 0.332 s,
   118/79" were numbers produced by this mismatch, not measurements
   (real RR would have been 26 s).
2. **PPG polarity inverted.** MAX30102 counts *drop* at each heartbeat; all scripts
   picked maxima of raw IR (diastolic troughs) as "pulse peaks".
3. **Fabricated defaults.** `avg_PAT = 0.3` / `0.25` when no PAT was found → always ~120/80
   "Normal BP"; SpO2 clipped to 90–100; one demo script printed fixed values
   (68 BPM, 99 %, 120/80). Do not present these as measurements.
4. **BP formula is uncalibrated.** A PAT→BP line only works after a cuff reading
   for that person.
5. `sensor_monitor.py` read one line per 20 ms animation frame (max 50 lines/s, growing
   backlog) and re-filtered the window every frame.
6. Blocking `readline()` can hang forever on this CH9102 USB driver.

**Fix:** `bp_core.py` (one shared pipeline: fs measured from timestamps, Pan-Tompkins
R peaks with auto polarity, inverted PPG, PAT to steepest upstroke in a 100–500 ms window,
ratio-of-ratios SpO2, explicit warnings instead of defaults, calibration file).
Checked on a synthetic signal (HR 75.0, PAT 244 ms vs 250 ms true) and on
UCI record 1 (ECG HR 122.7 BPM vs ABP 123.0 BPM).
`live_monitor.py` (background reader, records to `recordings/`), `hardware_check.py`,
`bp_calibrate.py`, rewritten `AI_BP_Dashboard.py` (same layout, reports go to
`BP_Report_v2.csv`, shows a "Checks" list when something is wrong).

Superseded (kept, not deleted): `sensor_monitor.py`, `pat_analysis.py`, `BP_estimation.py`,
`final_BP_system.py`, `AI_BP_monitor.py`, `AI_BP_Final.py`, `PPG_processing.py`,
`simple_report_dashboard.py`, `final_dashboard.py`.

## D. MATLAB flaws (dataset / model)

Verified on `extracted_signals.mat` (record 1): beats are 61 samples apart → 984 BPM at the
assumed 1000 Hz, but 123 BPM at **125 Hz**, which matches the ABP trace.

1. **Fs = 1000 is wrong; the UCI dataset is 125 Hz.** Every cutoff, window and time
   was off by 8×. `MinPeakDistance 450` = 3.6 s → most beats skipped.
2. **Channels swapped.** Correct order: row 1 = PPG, row 2 = ABP, row 3 = ECG.
   Dataset scripts used PPG as "ECG" and ECG as "PPG" (PAT reversed);
   `ECG_processing.m` used the **ABP** channel as "ECG".
3. **Labels mis-aligned in fusion.** `BP_label_matrix` (2986 rows, from one script) was
   indexed with positions from `ECG_valid_index` (2711 rows, another script) → most
   feature rows were paired with another record's BP. This alone explains R ≈ 0.1–0.25.
4. Features `mean/max/min/std(R_locs)` are sample indices (record length), not physiology.
5. Random row split; normalisation over all data; no baseline comparison.
6. `BP_feature_extraction.m` was overwritten by fusion code (ABP label script lost).

**Fix:** `BP_dataset_v2.m` (correct channels and Fs, 30 s windows, features and labels on the
same row, record_id) + `BP_model_training_v2.m` (record-level split, train-only
normalisation, mean-predictor baseline, AAMI mean±SD). Not run here (no MATLAB) — run
them and compare against the baseline line they print. Reported old results
(SBP RMSE 20–24) should not be used.

## E. Repository

`Part_1.mat` (851 MB) is staged **twice** (root and `BP_Project/`) and `__pycache__` is staged.
GitHub rejects files >100 MB. A `.gitignore` was added; to unstage:
`git rm --cached Part_1.mat BP_Project/Part_1.mat -r __pycache__`

## F. How to run now

1. Close Arduino Serial Monitor. Upload `arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino`.
2. `python hardware_check.py` — fix whatever it reports.
3. `python live_monitor.py` — 30 s recording, then the dashboard opens.
4. Optional: cuff reading → `python bp_calibrate.py --sys 118 --dia 76`.
```

## `README.md`

```markdown
Project: AI-Based Smart Preventive Health Screening Kiosk

## Running the live ECG application

Install the Python dependency with `python -m pip install -r requirements.txt`.
Flash `arduinocodes/liveecg/liveecg.ino` for this application.

Windows: `python ecg_live.py --port COM4`

Raspberry Pi desktop (Python with Tk installed):
`python3 ecg_live.py --port /dev/ttyUSB0 --fullscreen`
Replace the port with the actual device; a stable `/dev/serial/by-id/` path is
preferable when available. The desktop user needs access to that serial device.
Escape exits fullscreen. Close the window to close the serial connection.

Results are saved beside the script in `results/`; override with
`--results-dir /path/to/results`. Each completed or failed attempt has a unique
JSON file with RR intervals, timestamps, outcome, and final BPM (null on failure).
An interrupted attempt closed before completion is not saved.

See [VERIFICATION.md](VERIFICATION.md) for inspection findings, remaining bugs,
verification limits, and the next Raspberry Pi/BP integration steps.



My part:

\- ECG

\- Blood Pressure



Current ECG hardware:

\- ESP32

\- AD8232

\- OUTPUT -> GPIO34

\- LO+ -> GPIO18

\- LO- -> GPIO19

\- Sampling: 250 Hz



Current ECG status:

\- Real-time filtering works

\- R-peak detection works

\- Adaptive threshold works

\- RR interval works

\- Moving average BPM works

\- Python live ECG graph works

\- Signal status works

\- 20-second measurement flow works

\- Final BPM is calculated from valid RR intervals



Serial formats:

ECG,<filtered\_value>,<average\_bpm>

BEAT,<rr\_ms>,<instant\_bpm>

STATUS,DISCONNECTED

STATUS,POOR\_SIGNAL,<value>



Python file:

ecg\_live.py



Next goals:

\- Save ECG result properly

\- Improve robustness

\- Prepare Raspberry Pi integration

\- Start Blood Pressure module

\- Later combine ECG + BP into final kiosk UI



Important:

\- Educational/non-diagnostic prototype

\- Do not claim medical-grade accuracy
```

## `VERIFICATION.md`

```markdown
# Inspection and verification — 2026-09-12

All 11 original files were inspected before implementation changes. Source files
were read in full; CSV rows were parsed; both MATLAB v5 files were read and their
compressed elements decompressed and inspected. MATLAB analyses were not rerun.
`inspection_hashes.json` records the original SHA-256 hashes. No Git repository
was present.

## Current implementation

- `arduinocodes/liveecg/liveecg.ino` is the firmware matching `ecg_live.py`.
  ESP32 GPIO34 reads AD8232; GPIO18/19 read lead-off; nominal sampling is 250 Hz.
  Serial is 115200 baud: `ECG,value,averageBPM`, `BEAT,RR_ms,instantBPM`,
  `STATUS,DISCONNECTED`, `STATUS,POOR_SIGNAL,value`.
- Start clears host measurement state; collect for 20 seconds; require good
  final signal and at least five valid RR intervals; calculate 60000 / mean RR.
  Accepted ranges remain 333–1500 ms and 40–180 instant BPM.
- `ecg_record.py` requires `recordingptom.ino` and its `time_ms,ecg` format.
  It cannot record the live firmware stream. Other sketches are historical;
  `secondtwoline` and `thirdrpeak` contain identical implementations.
- `ecg_data.csv`: 15,001 rows, timestamps in seconds, roughly 60 seconds,
  ADC range 0–2430. `ecg_data_relaxed.csv`: 15,753 rows, timestamps in ms,
  exactly 4 ms spacing, 63.008-second span, ADC range 918–4095.
  The latter includes ADC rail values; signal accuracy needs hardware review.
- MATLAB files contain recorded arrays, filtering/peak-analysis outputs and
  serialized MATLAB table state. No reproducible MATLAB source scripts exist.
- No BP driver, protocol specification, or kiosk launcher existed.

## Addressed in this increment

- Hard-coded live COM4 port: added `--port` while retaining COM4 as default.
- No saved result: unique JSON records for completed and failed attempts,
  including UTC timestamps, RR evidence, outcome, and nullable final BPM.
  Temporary-file rename avoids exposing half-written JSON; write errors appear
  in the UI. This is local storage, not a power-loss durability guarantee.
- Wall-clock countdown: now uses monotonic time.
- Partial serial lines: bounded byte reads preserve unfinished records.
- Unbounded serial drain: each GUI callback reads at most 4096 bytes.
- Stale good status: no ECG for over two seconds marks signal stale.
- USB read errors: fail an active measurement and disable restart until app
  restart. Non-finite ECG values are ignored. Start clears buffered input.
- Added optional fullscreen with Escape to leave fullscreen.

## Remaining bugs and limitations

1. Firmware refractory interval is strictly greater than 400 ms, so the stated
   180 BPM upper acceptance range is not fully detectable (ceiling below 150).
   Do not tune this without checking recorded signals and hardware behavior.
2. Firmware initializes its sample clock to zero before a one-second setup
   delay, causing catch-up sampling at startup. Similar catch-up follows stalls.
3. Firmware keeps average BPM after long intervals/poor signal; no beat-age
   timeout clears it. Python final BPM uses RR events, but the live label may
   still show an old average. Quality warmup is based on boot time, not lead
   reconnection time.
4. Final acceptance checks final signal state and total beat count, not signal
   continuity. A recovered signal can pass despite interruptions. First RR can
   straddle Start because firmware streams continuously. No protocol timestamp
   exists for assigning delayed packets precisely to measurement boundaries.
5. Recorder clears input before its three-second preparation delay, then drains
   that backlog during its 60-second recording. The 63.008-second saved span is
   consistent with this. Recorder also overwrites its fixed output filename and
   lacks guaranteed close on errors. It remains unchanged in this increment.
6. Serial open/start-reset errors are not presented in a recovery screen;
   automatic USB reconnection and responsive small-screen layout remain open.
7. Closing mid-measurement does not save an aborted attempt. Saved records have
   no patient/session association or BP result yet.

## Verification performed

`python -m unittest -v`: three tests pass, covering partial serial framing,
unique failed-result storage, and the real Python measurement callbacks with
mocked serial/Tk (75 BPM success, repeat measurement, stale-signal failure).
`python -m py_compile ecg_live.py ecg_record.py ecg_support.py`: passed.
Initial tests were blocked by sandbox temporary-directory permissions; rerun
outside the sandbox passed. No ESP32 compilation tool was available. Actual
serial transport, visual layout, electrodes, BP, and Raspberry Pi remain untested.

## Next integration step

Run the live firmware and Python app on the Pi desktop, verify full 20-second
cycles, unplug USB and electrodes, retry measurements, and check saved JSON.
Then obtain the BP module model, interface/voltage, and manufacturer protocol
before implementing its adapter. Keep BP transport separate from the existing
ESP32 ECG stream and join results through a kiosk session identifier. Desktop
autostart should follow successful manual runs on the actual Pi display.
```

## `.gitignore`

```text
__pycache__/
*.pyc
Part_1.mat
data.zip
BP_Project/Part_1.mat
BP_Project/recordings/
```

*End of handoff README.*
