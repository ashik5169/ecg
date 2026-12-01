# ECG + Cuffless BP project — handoff notes for Claude

Read this first. It describes the working state as of 2026-09-29. The user
(a student, beginner with command lines) has verified that ECG heart rate and
the PAT-based BP estimate agree closely with a digital cuff BP machine.
**Do not rewrite the working pipeline; set it up and run it.**

Full details, the cuff comparison result (prototype 127/83 vs cuff 129/91) and the complete
source code of every working file are in `PROJECT_HANDOFF_README.md`.

## Hardware
- ESP32 Dev Module (USB chip CH9102 → Windows needs the WCH CH9102/CH343 driver).
- AD8232 ECG: OUTPUT → GPIO34, LO+ → GPIO18, LO− → GPIO19, 3.3V, GND.
  Electrodes: RA under right collarbone, LA under left collarbone, RL (green) right lower abdomen.
- MAX30102 PPG: VIN → 3.3V, GND, SDA → GPIO21, SCL → GPIO22.

## Firmware (already flashed on the user's ESP32 — re-flash only if a different board is used)
- `arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino` — 250 Hz ECG clock, non-blocking MAX30102 FIFO
  read (100 Hz, sample-and-hold into the 250 Hz stream). Library: "SparkFun MAX3010x Pulse and
  Proximity Sensor Library". Board: esp32:esp32:esp32.
- Serial 115200 baud, one line per 4 ms: `t_ms,ecg,ir,red,lo` (lo=1 → electrode off).
  Lines starting with `#` are info (`# MAX30102 OK`, `# ECG_PPG_V2 fs=250`).
- `arduinocodes/firmware_backup/*.bin` is a full 4 MB flash dump of an older unknown sketch
  (500000 baud, `E,`/`P,`/`U,` lines). Only for restoring; not used.
- Other sketches in `arduinocodes/` are historical (ECG-only), not for the BP system.

## Python setup (Windows)
```
pip install pyserial numpy scipy pandas matplotlib
cd /d "<path>\ECG_Project\BP_Project"
python hardware_check.py          # 15 s self-test: firmware, sample rate, leads, finger
python live_monitor.py            # live graphs + live values, records 30 s, opens dashboard
python live_monitor.py --port COM5 --seconds 60
python AI_BP_Dashboard.py         # re-open newest recording (--strict hides low-quality values)
python bp_calibrate.py --sys 118 --dia 76   # optional per-person cuff calibration
```
COM port default is COM4; on another laptop check Arduino IDE → Tools → Port and pass `--port`.
The Arduino Serial Monitor/Plotter must be closed (it locks the port).

## Code map (BP_Project/)
- `bp_core.py` — the ONE shared pipeline. Every script uses it.
  - fs measured from timestamps (never assumed).
  - ECG: Pan-Tompkins style R peaks (5–15 Hz band, energy envelope, auto polarity).
  - PPG: MAX30102 IR is **inverted** (counts drop at each heartbeat); 0.5–8 Hz band.
  - PAT = R peak → steepest PPG upstroke, window 100–500 ms, median, outliers >60 ms rejected.
  - SpO2 = ratio-of-ratios over 4 s windows, Maxim curve −45.060R²+30.354R+94.845.
  - BP = linear PAT model around a calibration point. Default (no `bp_calibration.json`):
    PAT0 0.25 s ↔ 120/80, slopes −500 (SYS) / −250 (DIA) mmHg per second of PAT.
    The user's cuff comparison was done with these defaults.
  - Quality gate: ECG clipped >20 % or leads-off >20 % or irregular RR → HR/PAT/BP withheld.
    `analyse(rec, force=True)` ("show everything" mode, default in the dashboard and live
    panel) still shows them, tagged LOW QUALITY / `*`. The user explicitly wants this mode.
- `live_monitor.py` — background serial reader, live plot, LIVE VALUES panel, saves
  `recordings/rec_YYYYmmdd_HHMMSS.csv`, then calls `AI_BP_Dashboard.show()`.
- `AI_BP_Dashboard.py` — final dashboard (ECG + PPG graphs, result box, red "Checks" list),
  appends to `BP_Report_v2.csv`.
- `hardware_check.py` — diagnostics; also defines `open_port()` (5 s open timeout).
- `bp_calibrate.py` — writes `bp_calibration.json` from newest recording + cuff values.
- `FIXES.md` — full list of flaws found in the earlier code and why things are done this way.

Legacy/superseded (do not use; kept for history): `sensor_monitor.py`, `pat_analysis.py`,
`BP_estimation.py`, `final_BP_system.py`, `AI_BP_monitor.py`, `AI_BP_Final.py`,
`PPG_processing.py`, `simple_report_dashboard.py`, `final_dashboard.py`. They assume wrong
sampling rates (1000/100 Hz vs real data) and non-inverted PPG.

## Known pitfalls (learned the hard way)
- CH9102 driver: a blocking `serial.readline()` can hang forever. Always poll `in_waiting`
  and `read(n)` (already done in all current scripts).
- If `open_port` hangs/fails → Arduino IDE Serial Monitor or another script holds the port.
- ECG problems are almost always physical: lead-off flag flickering at 50 Hz / ADC stuck at
  4095 = mains hum → fresh gel pads, RL electrode attached, 3.5 mm plug fully inserted,
  laptop charger unplugged. The AD8232 LED only blinks with a clean ECG.
- MAX30102 IR below ~50 000 = no finger.
- When editing Python via bash heredocs on this Windows setup, `\n` inside strings got turned
  into real newlines and broke files. Prefer the Edit/Write tools.

## MATLAB side (dataset work, optional)
- `Part_1.mat` = UCI Cuff-Less BP dataset, cell array; each cell 3×L, **125 Hz**,
  row 1 = PPG, row 2 = ABP (mmHg), row 3 = ECG. Old scripts used Fs=1000 and wrong rows.
- Use `BP_dataset_v2.m` then `BP_model_training_v2.m` (record-level split, baseline).
  Not yet run in MATLAB (R2018a). Old `*_model*.mat` results are invalid.
- `Part_1.mat` (851 MB) exists twice (root and BP_Project) — never commit it to git
  (`.gitignore` covers it).

## How to help this user
- Give exact copy-paste commands for Windows cmd, one command per block.
- When changing code, give/produce complete files, not line-replacement snippets
  (the user finds partial edits hard to apply).
- Be honest about signal quality; label uncalibrated/low-quality values rather than hiding
  or inventing numbers. This is a prototype, not a medical device.

## Repository and log rules (Ashik's decisions, added 2026-12-01)
- After each piece of work, add an entry to `PROJECT_LOG_README.md` and push all necessary
  files to https://github.com/ashik5169/ecg (branch `main`).
- **Never add `Co-Authored-By: Claude` or any other Claude credit to commit messages.**
  Ashik had it removed from the whole history on 2026-12-01.
- `PROJECT_LOG_README.md` is the full project history: re-read it right before editing,
  append a new entry, and never save an older copy over it (that deleted entries twice).
- The project is ESP32-only (no Arduino Uno / MCU-lab material). Raw personal
  recordings stay out of GitHub (`.gitignore`).
