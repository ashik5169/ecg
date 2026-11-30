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
