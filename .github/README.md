# ECG + Cuffless Blood Pressure Prototype

A low-cost prototype that records a single-lead **ECG** (AD8232) and a fingertip **PPG**
(MAX30102) on one **ESP32**, and computes heart rate, RR interval, SpO2, **pulse arrival
time (PAT)** and a PAT-based **cuffless blood-pressure estimate** in Python.

It is the ECG + BP module of an "AI-Based Smart Preventive Health Screening Kiosk"
student project (EEE, AUST). **It is an educational prototype, not a medical device.**

## Status (2026-11-30)

| | |
|---|---|
| Hardware | Working (ESP32 + AD8232 + MAX30102), firmware **V3** |
| Repeatability at rest | 5 × 30 s: HR 83.5 ± 0.7 BPM, PAT 241.6 ± 2.2 ms, BP ±1 mmHg |
| Accuracy | **One** cuff comparison on one person: 127/83 vs cuff 129/91 mmHg. Not validated. |
| BP model | Uncalibrated population default unless `bp_calibrate.py` was run with a cuff reading |
| Method on hospital data | UCI dataset (2,043 ICU records, arterial-line reference): PAT needs per-person calibration; after calibration it tracks BP changes in the right direction but weakly (r ≈ −0.26); the default PAT slopes look ~2.5× too steep. Details: [`BP_Project/analysis/DATASET_RESULTS.md`](../BP_Project/analysis/DATASET_RESULTS.md) |

The full, dated history of what was done, why, and what changed is in
[`PROJECT_LOG_README.md`](../PROJECT_LOG_README.md). Older history (with the full source of
every earlier file) is in [`PROJECT_HANDOFF_README.md`](../PROJECT_HANDOFF_README.md); the
list of flaws found in the first versions is in [`BP_Project/FIXES.md`](../BP_Project/FIXES.md).

## How it works

```
Electrodes -> AD8232 -> ESP32 GPIO34 --+
                                       +-- 250 lines/s over USB: t_ms,ecg,ir,red,lo
Fingertip -> MAX30102 -> I2C -> ESP32 -+
                                       |
          Python (BP_Project/bp_core.py, one shared pipeline)
            ECG  -> R peaks (Pan-Tompkins style) -> heart rate, RR
            PPG  -> inverted IR, 0.5-8 Hz -> steepest upstroke of each pulse
            PAT  = R peak -> next PPG upstroke (100-500 ms), sub-sample timing, median
            BP   = linear PAT model around a calibration point
            SpO2 = red/IR ratio of ratios (Maxim curve, uncalibrated)
```

Shorter PAT means stiffer arteries and higher blood pressure.

## Hardware and wiring

| Part | Pin | ESP32 |
|---|---|---|
| AD8232 | OUTPUT / LO+ / LO− | GPIO34 / GPIO18 / GPIO19 |
| AD8232 | 3.3V / GND | **3V3** / GND |
| MAX30102 | SDA / SCL | GPIO21 / GPIO22 |
| MAX30102 | VIN / GND | **3V3** / GND (not the 5 V VIN pin) |

Electrodes: RA (red) below the right collarbone, LA below the left collarbone, RL (green)
on the right lower abdomen.

Firmware: [`arduinocodes/ecg_ppg_bp_v3/ecg_ppg_bp_v3.ino`](../arduinocodes/ecg_ppg_bp_v3/ecg_ppg_bp_v3.ino)
(board "ESP32 Dev Module", library "SparkFun MAX3010x Pulse and Proximity Sensor Library").
V2 (`arduinocodes/ecg_ppg_bp/`) is kept for comparison; V3 removes a 15 ms sensor delay
that V2 added to every PAT (measured, see the log, Session 11).

## Run it (Windows)

```
pip install pyserial numpy scipy pandas matplotlib
cd BP_Project
python hardware_check.py --port COM3      # 15 s self-test (use your ESP32's COM port)
python live_monitor.py --port COM3        # live graphs, 30 s recording, then the dashboard
python AI_BP_Dashboard.py                 # re-open the newest recording
python bp_calibrate.py --sys 118 --dia 76 # optional: calibrate with a cuff reading
```

Close the Arduino IDE Serial Monitor first. The scripts restart the ESP32 at start-up.

## Repository layout

| Path | What it is |
|---|---|
| `BP_Project/bp_core.py` | The shared signal-processing pipeline |
| `BP_Project/live_monitor.py`, `AI_BP_Dashboard.py` | Live view + recording, final dashboard |
| `BP_Project/hardware_check.py`, `bp_calibrate.py` | Self-test, per-person calibration |
| `BP_Project/analysis/` | Scripts behind the measured results in the log |
| `BP_Project/BP_dataset_v2.m`, `BP_model_training_v2.m` | Corrected MATLAB dataset work (UCI Cuff-Less BP, not yet run) |
| `arduinocodes/` | ESP32 firmware (V3 current, V2 previous) and early ECG-only sketches |
| `ecg_live.py` and helpers, `README.md`, `VERIFICATION.md` | Earlier ECG-only screening app |
| Other `BP_Project/*.py`, `*.m`, `*.mat` | **Legacy**, superseded, known bugs (kept for history) |

## Not in this repository

- Raw physiological recordings (`BP_Project/recordings/` and older raw ECG files): kept
  private. Summaries are in the log and `BP_Project/BP_Report_v2.csv`.
- `Part_1.mat` (851 MB, over GitHub's 100 MB limit and already compressed): the public UCI
  Cuff-Less Blood Pressure Estimation dataset. Download link, licence, citation and checksum:
  [`BP_Project/DATASET.md`](../BP_Project/DATASET.md).
