# ECG + Cuffless BP Project — Running Project Log (README)

**Owner:** Ashik (EEE, AUST)
**Kept by:** Claude (this account / this Claude Project "ecg bp project")
**Started:** 2026-11-13
**Location on disk:** `ECG_Project\PROJECT_LOG_README.md`

## What this file is

Ashik's standing instruction (2026-11-13): for all remaining work on this project, Claude keeps
one README that records **what was done, why, what changed, where, and why it changed**.
Claude updates it without being asked, and hands it over whenever Ashik asks for it.

Rules Claude follows for this file:

1. Every working session gets a dated entry in section 5 (newest at the bottom).
2. Every file created, edited, moved or deleted is listed with its path and the reason.
3. Measured results are recorded with the recording file they came from. Nothing is invented.
4. Anything not verified is marked **NOT VERIFIED**.
5. This file never replaces the older documents. Those stay as history:
   `PROJECT_HANDOFF_README.md` (full code + history up to 2026-10-03), `CLAUDE.md`,
   `BP_Project/FIXES.md`, `README.md` and `VERIFICATION.md` (ECG-only app).

---

## 1. Project in one paragraph

A low-cost prototype that measures ECG (AD8232) and fingertip PPG (MAX30102) on one ESP32 at
250 Hz, sends both over USB serial to Python, and computes heart rate, RR interval, SpO2,
pulse arrival time (PAT = ECG R peak → PPG upstroke) and a PAT-based cuffless blood-pressure
estimate. It is the ECG + BP module of a larger "AI-Based Smart Preventive Health Screening
Kiosk". Goal from here: finish it, add something new, and make it publishable.
It is an educational prototype, not a medical device.

## 2. History before this account (summary of the six PDFs)

| Phase | Who | What happened |
|---|---|---|
| 1. ECG-only app (to ~12 Sep 2026) | ChatGPT, then Codex | ESP32 + AD8232 → `liveecg.ino` → `ecg_live.py`: live graph, R peaks, 20 s measurement, final BPM from RR, JSON results. Inspected and hardened on 2026-09-12 (`VERIFICATION.md`): `--port`, saved results, monotonic timer, serial framing, 3 unit tests. |
| 2. Dataset model in MATLAB (mid Sep) | ChatGPT | UCI Cuff-Less BP dataset `Part_1.mat`. Many scripts for ECG features, PPG features, fusion, model training. **Later found invalid**: wrong sampling rate (1000 Hz assumed, real 125 Hz), channels swapped (row 1 = PPG, row 2 = ABP, row 3 = ECG), features paired with other records' labels. |
| 3. Hardware BP in Python (to ~27 Sep) | ChatGPT | MAX30102 added. Combined sketch, `sensor_monitor.py`, `pat_analysis.py`, `BP_estimation.py`, `AI_BP_*.py`, dashboards. Under deadline pressure the code used fixed/"demo" values. **Later found invalid**: firmware really ran at 25 Hz, Python assumed 1000/100 Hz, PPG polarity inverted, PAT defaulted to 0.3 s so BP was always ≈120/80. |
| 4. Review and rebuild (28 Sep – 3 Oct) | Claude (other account) | Found the flaws above (`FIXES.md`). Wrote the current system: `ecg_ppg_bp.ino` (true 250 Hz, non-blocking MAX30102 FIFO), `bp_core.py` (one shared pipeline), `live_monitor.py`, `AI_BP_Dashboard.py`, `hardware_check.py`, `bp_calibrate.py`, corrected MATLAB `BP_dataset_v2.m` / `BP_model_training_v2.m` (never run). Diagnosed the "AD8232 not blinking" problem as 50 Hz mains hum (electrodes/RL/charger). Added "show everything" mode. Wrote the handoff files and transfer zips. |
| 5. After handoff (7–14 Oct) | Codex (from `AGENTS.md`, git refs) | `AGENTS.md` copy of `CLAUDE.md` was created. No code change found in the working files (see section 4). |

## 3. Current system (as inherited)

**Hardware:** ESP32 Dev Module (CH9102 USB). AD8232: OUTPUT→GPIO34, LO+→GPIO18, LO−→GPIO19.
MAX30102: SDA→GPIO21, SCL→GPIO22. Electrodes: RA/LA under the collarbones, RL right lower abdomen.

**Firmware:** `arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino` — 115200 baud, one line per 4 ms:
`t_ms,ecg,ir,red,lo`. The MAX30102 produces 100 samples/s; the latest value is held and
repeated in the 250 Hz stream.

**Python (`BP_Project/`):** `bp_core.py` (pipeline), `live_monitor.py` (live view + 30 s
recording), `AI_BP_Dashboard.py` (final screen, appends to `BP_Report_v2.csv`),
`hardware_check.py`, `bp_calibrate.py`.

**Pipeline:** fs from timestamps → ECG R peaks (5–15 Hz, energy envelope, auto polarity) →
RR cleaning → PPG = inverted IR, 0.5–8 Hz → PAT = R peak to first PPG upstroke in 100–500 ms,
median, ±60 ms outlier rejection → BP = linear model around a calibration point
(default PAT0 0.25 s ↔ 120/80, slopes −500 / −250 mmHg per second) → SpO2 ratio-of-ratios
(Maxim curve) → quality gate + warnings.

**Legacy, do not use:** `sensor_monitor.py`, `pat_analysis.py`, `BP_estimation.py`,
`final_BP_system.py`, `AI_BP_monitor.py`, `AI_BP_Final.py`, `PPG_processing.py`,
`simple_report_dashboard.py`, `final_dashboard.py`, all old `*.m` model scripts and their `.mat` outputs.

## 4. State verified by Claude on 2026-11-13

Checked by reading the files in the project folder and re-running the unchanged `bp_core.py`
on a copy of every saved recording.

**4.1 Code is unchanged since the handoff.** `bp_core.py`, `hardware_check.py`,
`live_monitor.py`, `AI_BP_Dashboard.py` on disk are identical to the copies embedded in
`PROJECT_HANDOFF_README.md`.

**4.2 Re-analysis of all 16 recordings** (`BP_Project/recordings/`, show-everything mode):

| Recording | ECG | Finger (IR) | ECG HR | PPG HR | PAT ms (beats) | BP est. | SpO2 | Usable? |
|---|---|---|---|---|---|---|---|---|
| 0928_215222 | 73 % clipped, 39 % leads-off | yes | 93* | 92 | 252* (7) | 119/80* | 99 | No (ECG) |
| 0929_011418 | clean | no (851) | 84 | – | – | – | – | ECG only |
| 0929_011928 | clean | no (1171) | 91 | 132* | 308* (11) | 91/66* | 94* | No (no finger) |
| 0929_012103 | clean | no (1140) | 77 | 132* | 264* (9) | 113/77* | 88* | No (no finger) |
| 0929_012510 | clean | no (1144) | 83 | 136* | 318* (8) | 86/63* | 88* | No (no finger) |
| 0929_012633 | clean | no (1116) | 80 | 128* | 246* (12) | 122/81* | 89* | No (no finger) |
| **0929_012723** | clean | yes | 79 | 80 | **240 (39)** | 125/83 | 99 | **Yes** |
| **0929_012908** | clean | yes | 81 | 91 | **236 (30)** | 127/84 | 99 | **Yes** (cuff: 129/91) |
| 0929_140630 | 8 % clipped | yes | 86 | 50* | 270 (14) | 110/75 | 93 | Partly (PPG noisy) |
| **0929_142830** | clean | yes | 89 | 88 | **246 (34)** | 122/81 | 99 | **Yes** |
| 1003_153502 | 61 % clipped, 35 % leads-off | IR = 0 | – | – | – | – | – | No |
| 1003_153618 | 63 % clipped | IR = 0 | 42* | – | – | – | – | No |
| 1003_154340 | 100 % clipped | IR = 0 | – | – | – | – | – | No |
| 1003_154430 | 100 % clipped | IR = 0 | – | – | – | – | – | No |
| 1003_154556 | 100 % clipped | IR = 0 | – | – | – | – | – | No |
| 1003_163100 | 100 % clipped (10 s) | IR = 0 | – | – | – | – | – | No |

`*` = low quality, shown only because of show-everything mode.

**4.3 What this means, stated plainly**

- **Only 3 fully clean recordings exist** (plus 1 partly usable), all from one person on
  28–29 Sep.
- **The hardware was not working in the last session (3 Oct).** All six recordings have
  MAX30102 IR and RED exactly 0, and no usable ECG (details and correction in Session 2,
  section 5). Current hardware state: **NOT VERIFIED**.
- **The cuff agreement is not yet evidence of accuracy.** There is one cuff comparison
  (127/83 vs 129/91). The default model returns ≈120/80 for any PAT near 250 ms, and every
  clean recording had PAT 236–246 ms, so it would output ≈122–127 / 81–84 for almost any
  resting adult. Whether the estimate *follows* a person's real BP when it changes has not
  been tested.
- **PAT timing resolution is limited by the firmware.** The PPG value only changes every
  10 ms (100 samples/s, held). With the −500 mmHg/s slope, 10 ms of PAT = 5 mmHg systolic.
- **No calibration file exists**; `bp_calibrate.py` has never been used.
- **MATLAB v2 scripts have never been run**; there is no valid dataset model.
- **Repository:** `.git` exists, contains two ~0.8–3.4 GB objects (the staged `Part_1.mat`
  copies) and a leftover `tmp_obj` file; `Part_1.mat` (851 MB) is on disk twice.
- `ECG_Cuffless_BP_Project_Report.pdf` (3 Oct) in the project root: **not read yet**.

## 5. Session log

### 2026-11-13 — Session 1: handoff to this account

**Asked:** read the six history PDFs, understand the project, keep this log from now on,
use the granted folders, then finish the project, add something new, and aim for a journal.

**Done**

- Read `README.md.pdf`, `VERIFICATION 1.md.pdf` and `ecg bp claude project.pdf` (handoff
  README) in full.
- The three long chat exports (`claude project.pdf`, `project 3.1.pdf`, `Ecg bp pipeline.pdf`,
  about 1,700 pages together) were text-extracted and the conversation parts read. The pasted
  code blocks inside them were not read line by line; the current code was read from the
  project folder instead. `Ecg bp pipeline.pdf` and `claude project.pdf` are largely the same
  session.
- Read from the project folder: `CLAUDE.md`, `AGENTS.md`, `PROJECT_HANDOFF_README.md`,
  `BP_Project/FIXES.md`, `bp_core.py`, `live_monitor.py`, `AI_BP_Dashboard.py`,
  `hardware_check.py`, `bp_calibrate.py`, `BP_dataset_v2.m`, `BP_model_training_v2.m`,
  `ecg_ppg_bp.ino`, `BP_Report_v2.csv`, `ecg_results.csv`, `.gitignore`.
- Re-ran the unchanged pipeline on copies of all 16 recordings (table in 4.2).

**Files changed in the project folder**

| File | Change | Why |
|---|---|---|
| `PROJECT_LOG_README.md` | **created** | The running log Ashik asked for. |

No existing file was edited, moved or deleted. No code was changed.

**Open questions sent to Ashik:** is the hardware working now; access to a cuff monitor and
volunteers; module-only paper or whole kiosk; deadline.

### 2026-11-13 — Session 2: diagnosis of the 3 Oct failure (no hardware available)

**Ashik's answers and decisions**

- Hardware is not set up now. He will say when it is; hardware work waits until then.
- No own cuff monitor; a friend has one. The single cuff comparison was done on the friend's
  machine. He recalled the cuff value as "129/81 or something"; the handoff file says 129/91.
  **Cuff value NOT VERIFIED** until his evidence (photo) is checked.
- No deadline and no supervisor involved; about one month available.
- Order of work he set: (1) get the prototype working again, (2) then find what makes it
  special, (3) journal/paper work last. Target he stated: cuffless values close to cuff values.

**Correction to Session 1.** Section 4.2 lists the last four 3 Oct recordings as
"100 % clipped". That is the pipeline's clipping measure, which counts both ADC limits.
Looking at the raw values, those four are flat at exactly **0**, not at 4095. Session 1's
wording "stuck at the ADC limit" was imprecise.

**Raw-value findings for 3 Oct** (plot: `ecg_working_vs_failed_3oct.png`, sent in chat)

| Recording(s) | ECG raw | Lead-off flag | MAX30102 IR / RED |
|---|---|---|---|
| 15:35, 15:36 | swings 0 ↔ 4095, dominant frequency 50 Hz | flickers at 50 Hz | exactly 0 / 0 |
| 15:43, 15:44, 15:45, 16:31 | exactly 0 in every sample | always 0 | exactly 0 / 0 |
| 29 Sep 01:29 (working, for comparison) | 1353–3855, 1.3 Hz heartbeat | always 0 | ≈89,000 / ≈77,000 |

**Conclusions**

1. **ESP32, firmware, USB and Python were working.** Every file has the correct
   `t_ms,ecg,ir,red,lo` format at exactly 4 ms per line. No software fault is visible.
2. **MAX30102 was not answering on I2C.** A connected sensor with no finger reads about
   1,000 (seen on 29 Sep), never 0. The firmware keeps IR/RED at 0 only when it never
   receives a sample, i.e. the sensor was not found at start-up (power, GND, SDA or SCL).
3. **AD8232 gave no heart signal.** First pure 50 Hz mains pickup (inputs or the OUTPUT wire
   floating), then a dead-flat 0 with both lead-off pins low, which fits an unpowered or
   disconnected AD8232.
4. **Most likely single cause: sensor wiring/power came loose** (both sensors share the
   ESP32 3V3 and GND), probably when the setup was moved to the other laptop on 3 Oct.
   This is an inference from the data. **NOT VERIFIED on hardware.**

**Check order when the hardware is set up again** (nothing to change in code first)

1. 3V3 and GND from the ESP32 reach both sensor boards (MAX30102 red LED glows when powered).
2. MAX30102: SDA→GPIO21, SCL→GPIO22. Run `python hardware_check.py`; the firmware prints
   `# MAX30102 OK` or `# MAX30102 NOT FOUND` at start.
3. AD8232: OUTPUT→GPIO34, LO+→GPIO18, LO−→GPIO19, 3.5 mm electrode plug fully in.
4. Fresh gel pads, RL electrode on, laptop charger unplugged, sit still.
5. `python live_monitor.py`; expect IR near 90,000 with a finger and one ECG spike per beat.

**Files changed in the project folder**

| File | Change | Why |
|---|---|---|
| `PROJECT_LOG_README.md` | updated | This session's entry and the correction above. |

No code was changed.

### 2026-11-30 — Session 3: hardware re-wired by Ashik

Ashik reported his wiring. Checked against the required pinout; no code changed.

- AD8232: GND→GND, 3.3V→3V3, OUTPUT→GPIO34, LO−→GPIO19 (OK). He wrote LO+→GPIO34;
  it must be **GPIO18** (GPIO34 is the ECG OUTPUT). Asked him to confirm/fix.
- MAX30102: SDA→21, SCL→22, GND→GND (OK). VIN was put on the ESP32 **VIN (5 V)** pin;
  the tested setup used **3V3**. Advised moving it to 3V3.
- Electrodes: red right arm, yellow/left left arm, green right lower body (acceptable).
- Told him to run `hardware_check.py` first, then `live_monitor.py`. Results: pending.

### 2026-11-30 — Session 4: "Cannot open COM4" on first run

**What happened:** `python hardware_check.py` stopped with
`could not open port 'COM4': FileNotFoundError(2, 'The system cannot find the file specified.')`.

**Meaning:** `FileNotFoundError` means Windows has **no port called COM4** right now. It is not
the "port busy" case (that gives `PermissionError ... Access is denied`). So either the ESP32
got another COM number on this laptop/USB socket, or Windows does not see the ESP32 at all
(charge-only cable, wrong socket, missing CH9102/CH343 driver). The script's old advice
("close the Serial Monitor") was wrong for this error and would have misled him.

**Change made**

| File | Change | Why |
|---|---|---|
| `BP_Project/hardware_check.py` | `open_port()` failure branch only: if the port does not exist, it now lists the serial ports Windows can see, marks the one with an ESP32 USB chip (WCH CH9102/CH340, CP210x, FTDI, Espressif) and prints the exact command with that port; if no port is seen, it prints the USB cable / socket / driver checks. The "busy" case keeps the old message. Added `import os`, `ESP32_USB_VIDS`, `list_serial_ports()`, `_port_missing()`, `_print_usb_checks()`. | Wrong advice for the most common new-laptop error; a beginner should not have to find the COM number by hand. |

`live_monitor.py` uses the same `open_port()`, so it gets the same help automatically
(it prints `python live_monitor.py --port COMx`). Successful opening, reading and all
analysis code are unchanged (verified: everything from `read_lines()` down is identical).

**Tested (in Claude's workspace with a simulated serial port, no real hardware):** port
missing with a CH9102 present, with only a Bluetooth port, with no ports, Linux-style
missing port, access denied, open blocking, successful open, and the call from
`live_monitor.py`. All gave the intended message. **On the real laptop: NOT VERIFIED yet.**

**Next for Ashik:** run `python hardware_check.py` again; use the `--port` it prints.

### 2026-11-30 — Session 5 (Claude Code, desktop app): ESP32 found on COM3, wiring re-check

**Checked on the real laptop (read-only, nothing opened on the ESP32's port)**

- Windows sees exactly one serial port: **COM3 = "USB-Enhanced-SERIAL CH9102"**
  (USB VID:PID 1A86:55D4, status OK). So the ESP32, its USB cable and the CH9102 driver are
  fine; on this laptop the ESP32 is **COM3**, not COM4. The 2026-11-30 error was only the
  wrong port number. **VERIFIED.**
- Session 4's change to `hardware_check.py`: compiles, and a run with `--port COM4` on this
  laptop printed "COM4 does not exist … COM3 USB-Enhanced-SERIAL CH9102 <- probably the
  ESP32 … python hardware_check.py --port COM3". The new message works on the real laptop.
  **VERIFIED.** (COM3 itself was not opened.)

**Wiring as Ashik described it, compared with the working 29 Sep setup** (not seen; based
on his message only)

| Wire | Described | Must be | Status |
|---|---|---|---|
| AD8232 LO+ | GPIO34 | **GPIO18** | Wrong as written: GPIO34 is the ECG OUTPUT. Asked to fix. |
| AD8232 3.3V | "with V in" | **3V3** | Unclear. If it is on the ESP32 VIN pin (≈5 V from USB), move it: the AD8232 is a 3.3 V part (datasheet absolute maximum supply 3.6 V), and at 5 V its OUTPUT/LO pins can push more than 3.3 V into the ESP32. |
| MAX30102 VIN | ESP32 VIN | **3V3** | Move to 3V3 (the tested setup). |
| AD8232 GND, OUTPUT→GPIO34, LO−→GPIO19 | as required | — | OK |
| MAX30102 GND, SDA→21, SCL→22 | as required | — | OK |
| Electrodes | red right arm, left arm, green right lower body | — | Acceptable; 29 Sep used under the collarbones, which gives less arm-muscle noise. |

**Commands given:** `python hardware_check.py --port COM3`, then
`python live_monitor.py --port COM3` (with the USB unplugged while re-wiring, Arduino IDE
closed, laptop on battery). Results: **pending**.

**Facts from the 2026-11-13 Claude Code session that are not in this log any more**

This file was rewritten between 13 and 30 Nov (Sessions 2–4), and three entries written on
13 Nov by Claude Code (desktop app) were dropped. Nothing is removed here; these are
re-recorded so they are not lost:

1. **Cuff value VERIFIED from Ashik's photos** (8 photos + 2 videos in
   `D:\EEE\EEE 3.1\sbp\previous record\`, sent 13 Nov): "Classic" cuff monitor showed
   **SYS 129, DIA 91, pulse 82**, next to the dashboard for `rec_20260929_012908`
   (127/83, HR 81, SpO2 99 %, PAT 236 ms). "129/81" was a memory slip. Differences:
   SYS 2, DIA 8 mmHg, HR 1 BPM. Session 2's "Cuff value NOT VERIFIED" is now resolved.
   The two videos were not viewed (no video tool on this laptop).
2. **A separate Arduino Uno version exists** in
   `D:\EEE\EEE 3.1\MCU lab EEE 3110\mcu project\` (`ECG_Arduino_BP_Monitor.py` + `.ino`,
   report, slides, demo video; all 3 Oct 2026). Uno, ECG on A0, LO on pins 10/11, `ecg,ppg`
   lines, COM3. It did **not** produce the 127/83 screen; Ashik confirmed that came from
   `live_monitor.py` with the ESP32. Its code has a non-physiological "PAT" (last ECG peak
   to last PPG peak in the buffer), an assumed 200 Hz rate the sketch cannot reach, and a
   BP formula that stays near 100–120 / 70–80. The MCU report describes the Uno hardware but
   quotes the ESP32's 127/83 result; keep the two apart in any write-up.
   The Uno sketch was written 15:21–17:40 on 3 Oct, overlapping the failed ESP32 recordings
   (15:35–16:31), so the sensors may have been on the Uno at the time. **NOT VERIFIED.**
3. **Decision (Ashik, 13 Nov): continue with the ESP32 system.** The Uno version stays as
   the MCU lab submission and is not developed further.

**Process note:** two assistants now edit this folder (Claude Chat project and Claude Code).
Each should re-read this file before writing and add a new entry rather than rewrite it.

**Files changed:** `PROJECT_LOG_README.md` (this entry only). No code changed.

### 2026-11-30 — Session 6 (Claude Code): Ashik's corrected wiring

Ashik confirmed his actual wiring (earlier description had slips); Arduino IDE also shows
"ESP32 Dev Module, COM3".

- AD8232: GND→GND, 3.3V→**3V3**, OUTPUT→GPIO34, LO−→GPIO19, LO+→**GPIO18**. All correct.
- MAX30102: SDA→21, SCL→22, GND→GND correct; VIN still on the ESP32 **VIN (≈5 V)** pin.
  Asked him to move it to **3V3** (the tested 29 Sep wiring; on some modules 5 V on VIN
  pulls SDA/SCL above 3.3 V into the ESP32). Not done yet: **NOT VERIFIED**.
- Electrodes placed as before (red right, yellow left, green right lower body).

**Next:** close the Arduino IDE, `python hardware_check.py --port COM3`. Results pending.

**Update, same day:** Ashik moved MAX30102 VIN to 3V3 and saw the sensor's LED go dark.
Claude ran `python hardware_check.py --port COM3 --seconds 8` from this laptop:

- Firmware **ecg_ppg_bp**, **250 lines/s** (250 Hz). ESP32 + firmware **VERIFIED working**.
- AD8232: leads-off 0 %, ADC 729–3750, saturated 0 %, **11 R peaks, HR 83 BPM**. ECG
  **VERIFIED working** for the first time since 29 Sep.
- MAX30102: IR median 2267, RED 2412 (not 0), so the sensor **is found and answering on
  I2C** after the move to 3V3. "No finger" only because no finger was on it during the test.
- Dark LED explained: moving the wire cut the sensor's power, which resets it to standby; its
  LEDs only light after the ESP32 sets it up at start-up. Opening the port restarts the ESP32,
  which set it up again.

The 3 Oct fault is gone with the corrected wiring. Remaining: a full test with a finger on
the sensor, then `live_monitor.py --port COM3`.

**Correction (later the same day).** Ashik ran `live_monitor.py --port COM3`
(`recordings/rec_20261130_095731.csv`): ECG excellent (85 BPM, RR 709 ms, clean R peaks),
but the PPG was a flat line and the MAX30102 LED stayed dark. The CSV shows **IR = 2267 and
RED = 2412 in every one of 7,521 rows**, the same numbers as in the self-test above. So the
sensor was **not** answering then: the firmware was repeating its last stored sample.
The statement above ("found and answering on I2C … opening the port restarts the ESP32") was
**wrong**. `t_ms` = 2,101,145 shows the ESP32 had been running 35 min without a restart;
opening the port does not reset this board.

**Cause:** the MAX30102 lost power while its wire was moved, so it reset to standby (LEDs
off, no new samples). The firmware only sets the sensor up once at ESP32 start-up, so it kept
sending the frozen value.

**Fix, VERIFIED:** Claude restarted the ESP32 through the USB reset line (scratch script, no
project file changed). Start-up messages: `# MAX30102 OK`, `# ECG_PPG_V2 fs=250`. IR then
varied 897–923 (23 different values in 4 s, no finger), i.e. live samples again.
**Rule for the future:** after changing any wire, press the ESP32's EN/RST button or unplug
and replug the USB before measuring.

**Gap found in the tools:** `hardware_check.py` reported a frozen PPG as "no finger", and
the dashboard just drew a flat line. Neither checks whether IR ever changes. Not changed yet;
proposed to Ashik.

**Files changed:** `PROJECT_LOG_README.md` (this entry only). No code changed.

### 2026-11-30 — Session 7 (Claude Code): prototype working again

After the ESP32 restart, Ashik ran `python live_monitor.py --port COM3`.
Recording `recordings/rec_20261130_100015.csv` (row in `BP_Report_v2.csv`, quality OK, no
low-quality flags), read from his dashboard screenshot and the report row:

| Quantity | Value |
|---|---|
| Heart rate (ECG) | 85 BPM, RR 703 ms, clean R peaks all 30 s |
| Pulse rate (PPG) | 85 BPM (matches the ECG exactly) |
| SpO2 | 100 % (uncalibrated Maxim curve; reads at the top of its range) |
| PAT | 244 ms, 43 beats |
| BP | 123/81 mmHg, **uncalibrated** population default, "Elevated / Stage 1" |

**Status: the prototype is working again (VERIFIED on hardware).** The 3 Oct failure is
closed: causes were wrong wiring (LO+ on GPIO34, MAX30102 on 5 V VIN) and a MAX30102 that
reset while its wire was moved.

Honest note: no cuff reading was taken with this recording, so 123/81 is not checked against
anything. With the default model, PAT 244 ms always gives ≈123/81; it says nothing yet about
accuracy. This is now the first open item (section 6, items 2–3).

**Files changed:** `PROJECT_LOG_README.md` (this entry only). No code changed.

### 2026-11-30 — Session 8 (Claude Code): frozen-sensor warning

**Asked:** Ashik has no cuff yet, so he picked "number 1": make the tools say clearly when
the MAX30102 has stopped, instead of showing a flat line or "no finger" (the problem of
Sessions 6–7).

**Why this test works (measured on all 19 recordings):** a live MAX30102 changes its IR
value 93–99 times a second, with or without a finger; the longest unchanged stretch in any
good recording is 0.04 s. Every failed recording has an unchanged value for the whole file
(IR = 0 on 3 Oct; IR frozen at 2267 on 30 Nov). The threshold is 0.5 s, more than 10× the
longest normal stretch. Side finding: `rec_20260929_011418` (29 Sep) was also frozen
(IR 851 the whole time), so this fault happened once before, unnoticed.

**Changes**

| File | Change | Why |
|---|---|---|
| `BP_Project/bp_core.py` | Added `PPG_FREEZE_S = 0.5`, `ppg_longest_still_s()`, `ppg_sensor_state()` (returns `missing` / `frozen` / `ok`) and `PPG_STATE_HELP` messages. In `analyse()`: sets `res["ppg_state"]` and `res["ppg_still_s"]`; for `missing`/`frozen` it gives a "MAX30102 NOT FOUND" or "MAX30102 STOPPED … restart the ESP32" warning instead of "No finger", and "BP not estimated: no live PPG signal" instead of "no finger". If the freeze covers over half the recording, the PPG counts as absent. | One shared check, so the dashboard's red Checks list, the live panel and the self-test all agree. |
| `BP_Project/hardware_check.py` | MAX30102 section: uses `ppg_sensor_state()`; a frozen sensor now prints "PROBLEM: MAX30102 STOPPED" with the restart steps; "not found" also says to restart. | On 30 Nov it wrongly said "no finger" for a frozen sensor. |
| `BP_Project/live_monitor.py` | Status line shows `PPG: SENSOR STOPPED - press ESP32 EN or replug USB` (or `SENSOR NOT FOUND`) from the last 1 s; LIVE VALUES "Finger" line shows `SENSOR STOPPED` / `NO SENSOR`. | Warns during the recording, not only afterwards. |

`AI_BP_Dashboard.py` is unchanged; it already lists `analyse()` warnings in red.

**Tested (no hardware needed, all on the saved recordings)**

- Old `bp_core.py` (from `PROJECT_HANDOFF_README.md` Appendix A) vs new, on all 19
  recordings, normal and show-everything mode: **all 38 value sets identical** (HR, PPG HR,
  SpO2, PAT, SYS, DIA, finger). Only the warning text changed, and only for the 9 failed
  recordings (2 frozen on 30 Nov, 1 frozen on 29 Sep, 6 missing on 3 Oct).
- `hardware_check.py` fed 15 s of saved data: frozen → "MAX30102 STOPPED"; missing → "Sensor
  not found … restart"; good (`rec_20261130_100015`) → "OK: pulse rate 86 BPM".
- `live_monitor.live_values()`: frozen → "SENSOR STOPPED", missing → "NO SENSOR", good → "yes".
- All four scripts compile. **Not yet seen live on the hardware.**

**Noticed, not changed:** the comment in `live_monitor.py` "ESP32 resets when the port opens"
is not true for this board (Session 6). Making the scripts restart the ESP32 through the USB
reset line at start-up (tested by hand in Session 6) would stop the freeze from happening at
all; proposed to Ashik as the next small step.

### 2026-11-30 — Session 9 (Claude Code): self-test with finger, automatic ESP32 restart

**Self-test with Ashik's finger on the sensor** (run by Claude from this laptop,
`hardware_check.py --port COM3`, 15 s): 250 Hz, ECG leads-off 0 %, saturated 0 %,
22 R peaks, **HR 88 BPM**; MAX30102 IR median 103,960, **pulse rate 95 BPM**. Both sensors
**VERIFIED** working with a finger.

**Asked:** yes to the automatic restart proposed in Session 8.

**Change**

| File | Change | Why |
|---|---|---|
| `BP_Project/hardware_check.py` | New `restart_esp32(ser, wait_s=1.5, attempts=3)` + `_restart_once()`: pulls RTS (wired to the ESP32's EN pin) low for 0.2 s with DTR off, waits 1.5 s and returns the firmware's `#` start-up lines; if they say `# MAX30102 NOT FOUND`, restarts again (up to 3 tries). `read_lines()` calls it after opening the port, so the self-test now prints `ESP32 says: # MAX30102 OK` / `NOT FOUND`. | Opening the port does not restart this board. Without a restart, a MAX30102 that reset stays in standby and the PPG freezes (Sessions 6–7). |
| `BP_Project/live_monitor.py` | Imports `restart_esp32`; at start it restarts the ESP32 and prints its start-up lines, replacing the old `time.sleep(1.5)` and the incorrect comment "ESP32 resets when the port opens". | Every recording now starts with a freshly set-up sensor. |

**Tested on the hardware**

- One restart only: the MAX30102 was found in **9 of 12** restarts; the 3 failures were each
  followed by a success on the next restart. Most likely the restart cuts an I2C transfer
  and the bus is not ready for the firmware's single setup try. **Cause NOT VERIFIED**;
  an intermittent SDA/SCL jumper would look similar.
- With 3 tries: sensor found in **15 of 15** restarts.
- Self-test after the change: `# MAX30102 OK`, 250 Hz, ECG 11 R peaks 85 BPM, PPG pulse rate
  85 BPM (finger on).
- `live_monitor.py` start-up path tested without the window: `# MAX30102 OK`, 499 rows in
  2 s, IR changing (192 values), state `ok`. The full live window was not run (it would
  have saved a test recording).
- Measurement code is untouched by this change (only port opening).

**Possible firmware improvement (not done, needs re-flashing):** retry
`particleSensor.begin()` a few times and clear the I2C bus first in `ecg_ppg_bp.ino`, so
the firmware itself never gives up on the first failed try.

### 2026-11-30 — Session 10 (Claude Code): repeatability test, 5 recordings at rest

**Asked:** start the repeatability test (no cuff needed).

**Protocol:** Ashik seated, still, electrodes on, fingertip resting on the MAX30102 the whole
time. Claude ran `live_monitor.py --port COM3 --seconds 30 --no-dashboard` five times with
10 s pauses (10:21–10:26), finger not lifted between runs. Every run started with
`# MAX30102 OK` (Session 9 restart). Analysis with the unchanged pipeline (`analyse()`,
normal mode, no low-quality values involved: every recording passed the quality gate).

| Recording | ECG HR | PPG HR | SpO2 | PAT ms (beats) | beat-to-beat PAT SD | BP (uncal.) |
|---|---|---|---|---|---|---|
| rec_20261130_102230 | 83 | 83 | 100 | 244 (41) | 2.5 ms | 123/81 |
| rec_20261130_102317 | 84 | 84 | 100 | 244 (42) | 3.2 ms | 123/81 |
| rec_20261130_102405 | 83 | 83 | 100 | 240 (41) | 3.6 ms | 125/82 |
| rec_20261130_102450 | 84 | 84 | 100 | 240 (42) | 3.3 ms | 125/82 |
| rec_20261130_102537 | 84 | 85 | 100 | 240 (42) | 2.5 ms | 125/82 |
| (10:00, rec_20261130_100015) | 85 | 85 | 100 | 244 (43) | 4.0 ms | 123/81 |

Between the 5 runs: ECG HR 83.5 ± 0.7 BPM, PPG HR 83.6 ± 0.8, PAT 241.6 ± 2.2 ms
(range 4 ms), SYS 124.2 ± 1.1 (range 2), DIA 82.1 ± 0.5 (range 1) mmHg.

**What this shows (and does not show)**

1. **Precision at rest is good:** under the same conditions the prototype repeats itself
   within ±1–2 mmHg, and ECG HR and PPG HR agree within 1 BPM in every run.
2. **PAT resolution is visible in the data:** the five medians are only **240 or 244 ms**,
   i.e. one 4 ms sample step (250 Hz) apart; with the −500 mmHg/s slope one step = 2 mmHg
   SYS. On top, the PPG value only updates every 10 ms (100 Hz, held). The SYS spread here
   is that step, not a change in the person. This is direct evidence for open issue 4 and
   candidate direction C (timing accuracy).
3. **SpO2 sits at 100 % in every run** (ceiling of the uncalibrated curve), so this test
   says nothing about SpO2 precision.
4. **Not tested:** accuracy (no cuff), finger/electrode re-placement between runs, other
   days, other people, BP changes. Low spread here does not mean the BP is correct.

**Files changed**

| File | Change | Why |
|---|---|---|
| `BP_Project/analysis/repeatability_record.py` | **new**: runs `live_monitor.py` 5× (30 s, 10 s pauses, no dashboard) | Repeat the same protocol later (other days, after calibration) |
| `BP_Project/analysis/repeatability_20261130.py` | **new**: the analysis that produced the table above | Results must be reproducible for a paper |
| `BP_Project/recordings/rec_20261130_1022*–1025*.csv` | 5 new recordings | Test data |
| `PROJECT_LOG_README.md` | this entry | — |

No pipeline code changed. `BP_Report_v2.csv` has no rows for these runs (dashboard skipped).

### 2026-11-30 — Session 11 (Claude Code): sharper PAT timing — firmware V3 + sub-sample PAT

**Asked:** start option 2 (sharper PAT timing, including re-uploading the ESP32 code).

**Two changes**

| File | Change | Why |
|---|---|---|
| `arduinocodes/ecg_ppg_bp_v3/ecg_ppg_bp_v3.ino` | **new** firmware V3. Same wiring, baud, line format and 250 Hz ECG clock as V2. MAX30102 FIFO averaging 4 → **1** (sensor already runs at 400 Hz, so a new PPG value every 2.5 ms instead of 10 ms); `particleSensor.begin()` retried up to 5×; banner `# ECG_PPG_V3 fs=250 ppg=400`. | Remove the 10 ms PPG step and the averaging delay; fix the intermittent "NOT FOUND" at start-up inside the firmware. V2 (`arduinocodes/ecg_ppg_bp/`) is unchanged and kept for rollback. |
| `BP_Project/bp_core.py` | New `refine_peaks()` (parabolic sub-sample peak position). `compute_pat()` takes optional `r_exact` / `marks_exact` and uses them for the time difference; beat selection and the integer `pairs` used for plotting are unchanged. `analyse()` passes refined R apexes (displayed ECG) and refined upstrokes (PPG slope). | At 250 Hz, PAT medians could only be 240 or 244 ms (Session 10), i.e. 2 mmHg SYS steps. |

**Effect of sub-sample PAT on all old recordings** (old vs new `bp_core.py`, show-everything
mode): PAT changed by −1.7 … +1.2 ms; BP by at most 1 mmHg. HR, PPG HR, SpO2, RR
unchanged. The cuff-comparison recording `rec_20260929_012908` stays **127/83**
(PAT 236.0 → 236.2 ms). Today's 5 repeat runs: PATs 242.4/244.1/240.9/240.3/241.2 ms
(no longer only two values).

**Firmware upload:** compiled and uploaded with the Arduino IDE's bundled `arduino-cli`
(`esp32:esp32:esp32`, COM3), hash verified. Self-test on V3: `# MAX30102 OK`,
`# ECG_PPG_V3 fs=250 ppg=400`, 250 Hz, ECG 87 BPM, PPG 87 BPM.

**V3 / V2 / V3 comparison on Ashik** (10:36–10:44, seated, finger on throughout, 3 × 30 s
per block, firmware switched by upload between blocks; scripts
`BP_Project/analysis/ab_record.py`, `ab_analyse.py`; recordings
`rec_20261130_103717 … 104358`):

| Block | IR updates/s | PAT mean (SD between runs) | beat-to-beat PAT SD | HR | SYS/DIA (default model) |
|---|---|---|---|---|---|
| V3 (before) | 245 | 224.2 ms (2.0) | 2.3 ms | 83.0 | 133/86 |
| V2 | 98 | 239.9 ms (1.3) | 2.2 ms | 84.0 | 125/82 |
| V3 (after) | 245 | 224.8 ms (0.6) | 2.2 ms | 82.2 | 133/86 |

All 9 runs passed the quality gate; ECG HR = PPG HR in every run.

**Findings, stated plainly**

1. **V3 delivers a fresh PPG value on almost every 4 ms line** (245 changes/s vs 98).
2. **V2 added about 15 ms of delay to every PAT** (V3 − V2 = **−15.4 ms**, same in the
   block before and after V2, so not drift). This delay comes from the sensor's 4-sample
   averaging and the held value, not from the body. It is a property of the device, so it
   should be the same for every person. **NOT VERIFIED on other people.**
3. **Beat-to-beat precision did not improve** (2.2–2.3 ms both). With sub-sample timing,
   V2 data were already that precise; the remaining scatter is the person's real
   beat-to-beat variation plus noise. So the "240 or 244 ms" rounding of Session 10 is
   fixed by the software change alone.
4. **Consequence for BP:** the default model (PAT0 = 250 ms ↔ 120/80) was set and
   compared with the cuff on V2. With V3 the same person reads about **+8/+4 mmHg higher**
   (133/86 vs 125/82). A per-person cuff calibration made on V3 would absorb this offset;
   without one, V3 + default model is **not comparable** to the 29 Sep cuff result.
5. Recordings do not store the firmware version, but it can be told from the IR update
   rate (≈98/s V2, ≈245/s V3).

**State left on the hardware:** ESP32 runs **V3**. Python defaults unchanged, so
`live_monitor.py` now shows ≈8 mmHg higher SYS than before for the same person.
**Decision needed from Ashik:** keep V3 and correct the default model for the 15 ms (only
when no cuff calibration exists), or go back to V2 until the cuff is available.

**Files changed:** `arduinocodes/ecg_ppg_bp_v3/ecg_ppg_bp_v3.ino` (new),
`BP_Project/bp_core.py` (sub-sample PAT), `BP_Project/analysis/ab_record.py` and
`ab_analyse.py` (new), 9 new recordings, this entry.

### 2026-11-30 — Session 12 (Claude Code): keep V3 with firmware correction; GitHub repository

**Ashik's decisions**

1. **Keep firmware V3** and correct the default BP model for the V2/V3 sensor delay.
2. **Standing instruction:** upload all necessary project files to
   **https://github.com/ashik5169/ecg** and keep doing so for the rest of the project,
   together with this log.

**Change 1 — firmware delay correction**

| File | Change | Why |
|---|---|---|
| `BP_Project/bp_core.py` | `FIRMWARE_PAT_DELAY_S = {"V2": 0.0154, "V3": 0.0}`, `DEFAULT_CALIBRATION_FIRMWARE = "V2"`, `V3_MIN_PPG_UPDATES_HZ = 170`. New `ppg_firmware()` tells V2/V3 from the IR update rate (≈98 vs ≈245 per s); new `firmware_adjusted()` shifts the model's reference PAT (`pat0_s`) by the delay difference between the recording's firmware and the calibration's firmware. `analyse()` stores `firmware`, `ppg_updates_hz`, `pat0_shift_s` and adds a note to the warnings when a shift is applied. `save_calibration()` stores `firmware`. Reported PAT values are never changed. | V3 removes ~15 ms of sensor delay, which made the V2-based default read ~+8/+4 mmHg high. The correction keeps V3 readings comparable with the 29 Sep cuff comparison until a cuff calibration exists. |
| `BP_Project/bp_calibrate.py` | Saves the recording's firmware in `bp_calibration.json`. | A calibration made with one firmware stays valid for recordings made with the other. |

**Tested:** all 30 Nov recordings detected correctly (V2: 98–99 updates/s, V3: 244–245/s).
V3 recordings now read 124–126 / 82–83 mmHg, the same as the V2 recordings of the same
session (123–126 / 81–83). V2 recordings and the cuff recording `rec_20260929_012908`
unchanged (127/83). Calibration round trip in a temporary file (real calibration file not
touched): calibrated on a V3 recording at 130/85 → that recording 130/85, a V2 recording
of the same session 129/85. The 15.4 ms value is from one person in one session:
**NOT VERIFIED on other people.**

**Change 2 — GitHub repository**

- The local repository already pointed to `https://github.com/ashik5169/ecg.git` but had
  no commits; its index still held the two 851 MB `Part_1.mat` copies (which made `.git`
  4 GB). The index was rebuilt from scratch with a new `.gitignore`; no file on disk was
  changed or deleted. (The 4 GB of unused objects inside `.git` are left as they are; they
  are not uploaded.)
- `.gitignore` now leaves out: `Part_1.mat` (too large; public UCI dataset), all `.zip`
  transfer copies, `__pycache__`, the stray `python` file, the 4 MB firmware backup, the
  local calibration file, and **raw personal recordings** (`BP_Project/recordings/`,
  `live_data.csv`, `patient_test_01.csv`, `ecg_data*.csv`, `results/`, `matlab*.mat`).
  Raw ECG/PPG of Ashik's body stays private by default; summaries are in this log and in
  `BP_Report_v2.csv`. He can choose to publish the raw data later (e.g. for a paper).
- `ECG_Cuffless_BP_Project_Report.pdf` (3 Oct MCU-lab report) is **left out for now**: it
  names another person and describes the Arduino Uno version while quoting the ESP32
  result (see the 13 Nov notes). Ashik decides whether it goes public.
- New `.github/README.md`: the repository's front page (GitHub shows it instead of the
  root `README.md`, which stays the ECG-only app's document). Overview, status, wiring,
  commands, layout, what is not included.
- Commits are made with a repository-only git identity `ashik5169` /
  `ashik5169@users.noreply.github.com` (no personal e-mail published).
- First upload: 78 files, about 20 MB.

### 2026-11-30 — Session 13 (Claude Code): ESP32 only, Uno report removed, dataset note

**Ashik's decisions**

1. Raw personal recordings stay **private** (not on GitHub).
2. **The project is ESP32-based only.** Everything made for the Arduino Uno (the MCU-lab
   work) is his other course work, not part of this project, and must not be in it.
3. Make the large file small enough to upload, if possible.

**Done**

- `ECG_Cuffless_BP_Project_Report.pdf` (the 3 Oct MCU-lab report describing the Arduino
  Uno version) **deleted from the project folder**. It was byte-identical (SHA-256
  `51e4a478…2321`) to `2_ProjectReport.pdf` and `ddddd.pdf` in
  `D:\EEE\EEE 3.1\MCU lab EEE 3110\mcu project\`, so no content was lost. Its
  `.gitignore` rule was removed since the file is gone. It was never uploaded to GitHub.
- Checked the repository for other Arduino Uno material: none. All sketches in
  `arduinocodes/` are ESP32 sketches (GPIO34/18/19, GPIO21/22). The MCU-lab folder on
  `D:` was not touched. The Uno version is still mentioned in this log's 13 Nov notes as
  history of how the 127/83 result was traced to the ESP32 system.
- **`Part_1.mat` cannot be made small enough for GitHub without changing the data.** It
  is a MATLAB 7.3 (HDF5) file that is already compressed: zlib level 9 on a 20 MB slice
  kept 98.9 % of the size, so the 851 MB file would stay far above GitHub's 100 MB limit.
  Shrinking it further would mean converting the numbers to lower precision, i.e. a
  different dataset. Instead, new `BP_Project/DATASET.md` gives the official UCI source,
  DOI 10.24432/C5B602, licence CC BY 4.0, download link, citation, and the SHA-256 of our
  copy (`c065c97a…7281`, 851,344,467 bytes), so anyone can get the identical file.
  `.github/README.md` links to it.

**Files changed:** `ECG_Cuffless_BP_Project_Report.pdf` (deleted, duplicate),
`.gitignore`, `.github/README.md`, `BP_Project/DATASET.md` (new), this entry.

### 2026-11-30 — Session 14 (Claude Code): repository to be private

**Ashik's decision:** the GitHub repository must be **private**, visible only to him and to
people he invites. Changing visibility is a GitHub account setting, which Claude cannot
change from this laptop (no GitHub CLI or API access), so Ashik does it himself:
Settings → General → Danger Zone → Change repository visibility → Make private.
Uploads keep working the same way once it is private. Until it is switched, the repository
is still public; it was public from about 11:00 on 30 Nov and never contained raw
recordings. **Update (11:10, 30 Nov): VERIFIED private.** After Ashik's second try,
an anonymous request to https://github.com/ashik5169/ecg returns HTTP 404 (it returned
200 with the "Public" label after the first try, which had not gone through), and
`git ls-remote` from this laptop still reaches the repository, so uploads keep working.

### 2026-11-30 — Session 15 (Claude Code): the PAT method on the UCI hospital dataset

**Asked:** Ashik is far from the cuff and asked whether the working prototype is enough.
Answer given: enough for a working prototype/demo; not enough for a journal paper, which
must show accuracy against a reference and tracking of BP changes. He chose the MATLAB
dataset work first (needs no cuff and no hardware; the dataset has invasive arterial BP).

**Runs (MATLAB R2018a from the command line, `matlab -nodesktop -r ...`; Signal and
Statistics toolboxes licensed)**

1. `BP_Project/BP_dataset_v2.m` — **first ever run.** Before it, two changes (documented
   in the file header as fix 6): PAT now uses sub-sample timing (`refine_peaks`, the same
   parabola method as `bp_core.py`), and each window's start sample (`win_start`) is
   saved. Tested on the first 50 records (4 s, plausible values), then all 3000 records in
   about 2 min: **16,593 windows of 30 s from 2,043 records** → `BP_dataset_v2.mat`
   (1.3 MB).
2. `BP_Project/BP_model_training_v2.m` — **first ever run.** Only change: plots are also
   saved as PNG files (`analysis/results/BP_v2_*_unseen_records.png`), so it runs without
   a screen. Result on unseen records (80/20 split by record): SBP MAE 12.35, 0.81 ±
   16.59 mmHg, R 0.64 (baseline MAE 17.21); DBP MAE 7.39, −0.61 ± 9.88 (baseline 9.32);
   MAP MAE 7.45 (baseline 9.84). Model file `BP_model_v2.mat` is 47 MB and regenerable,
   so it is git-ignored.
3. New `BP_Project/analysis/dataset_timing_check.m` (every 10th record): ECG→arterial
   upstroke 280 ms, ECG→finger PPG 552 ms, so **the hospital PPG lags the arterial pulse by
   ~276 ms** (89 % of windows), a delay inside the monitor. First run failed only because
   MATLAB's `run` changes folder; fixed by building paths from `mfilename('fullpath')`.
4. New `BP_Project/analysis/dataset_pat_eval.py`: questions A (no calibration),
   B (calibrate on the first window, estimate later ones; hold vs prototype slopes vs slope
   fitted on other records, 5-fold split by record), C (within-record correlation),
   D (PAT vs RR).

**How the analysis was decided (for honesty).** The first run of B showed a pooled slope
of ~0 because 1–2 % of windows had PAT jumps of about one heartbeat (wrong-beat
matching, caused by the monitor delay at high heart rates). A beat-matching check was
then added: PAT changes > 50 ms since calibration are rejected as measurement errors,
for every method alike (reason in the script: published sensitivities 0.5–2 ms/mmHg, so
> 50 ms would mean a 25–100 mmHg change within minutes). Both versions, with and
without the check, are reported. No other variants were tried.

**Results** (full tables: `BP_Project/analysis/DATASET_RESULTS.md`; numbers:
`analysis/results/dataset_pat_eval.json`)

| | SBP error (mean ± SD) | SBP MAE | DBP error | DBP MAE |
|---|---|---|---|---|
| A. No calibration, guess the average | 0.0 ± 22.3 | 18.5 | 0.0 ± 10.8 | 8.5 |
| A. No calibration, linear PAT | 0.0 ± 22.2 | 18.2 | 0.0 ± 10.8 | 8.5 |
| B. Calibrated, repeat calibration value | 0.8 ± 8.9 | 5.3 | 0.4 ± 5.1 | 2.8 |
| B. Calibrated, PAT with prototype slopes −500/−250 | 0.7 ± 9.4 | 6.5 | 0.4 ± 5.3 | 3.5 |
| B. Calibrated, PAT with fitted slopes −193/−88 | 0.8 ± 8.6 | 5.3 | 0.4 ± 5.0 | 2.8 |

(B with the beat-matching check: 14,287 windows; it rejected 1.8 %. Without the check,
the prototype slopes give SBP 0.8 ± 26.0.) When SBP really changed by ≥ 10 mmHg, SBP MAE
was 19.1 (hold), 15.4 (prototype slopes), 17.6 (fitted). PAT change vs SBP change
r = −0.26. Within 515 records with real BP changes: median r(PAT, SBP) −0.28, negative
in 74 %.

**Conclusions (stated plainly)**

1. PAT cannot rank different people's BP without calibration (r = +0.13 across windows).
   Per-person calibration stays essential; candidate direction A (kiosk without
   calibration) looks hard: even 9 features with ML reach only SBP ± 16.6 mmHg.
2. After calibration PAT moves the right way but weakly. Over these short records (median
   BP change 2.9 mmHg), it beats "repeat the calibration value" only slightly.
3. The prototype's default slopes look ~2.5× too steep for this data. **Not changed** in
   `bp_core.py`: the hospital PPG and ICU patients differ from the MAX30102 and healthy
   people. The prototype's slopes should come from its own cuff data.
4. Proposed (not done): a "PAT jump since calibration" check in `bp_core.py`.

**Files changed:** `BP_Project/BP_dataset_v2.m`, `BP_Project/BP_model_training_v2.m`
(edited as above); new `BP_Project/BP_dataset_v2.mat`,
`BP_Project/analysis/dataset_pat_eval.py`, `dataset_timing_check.m`,
`DATASET_RESULTS.md`, `analysis/results/` (JSON, CSV, 3 PNG); `.gitignore` (+
`BP_model_v2.mat`); `.github/README.md` (status row); this entry; section 6 updated.
(A follow-up commit narrowed the `.gitignore` rule `results/` to `/results/`: it had also
hidden `BP_Project/analysis/results/`. The old ECG-app raw results stay private.)

**Next steps discussed after Session 15 — both deferred by Ashik ("not now")**

1. *"PAT jump since calibration" check.* Claude advised waiting: no calibration file exists
   yet (checked), so there is nothing to compare with, and the wrong-beat matching it
   guards against came from the hospital monitor's ~276 ms delay. The prototype's PAT
   (~230 ms) sits well inside its 100–500 ms window, and it already rejects single beats
   > 60 ms from the recording median. Add it together with the first cuff calibration.
2. *Exercise test without a cuff* (rest → 2 min squats/stairs → a recording every minute
   during recovery). It would show whether the prototype follows a real BP rise on a
   healthy person; without a cuff it gives direction and timing, not mmHg. Not prepared.

Advice recorded: getting access to any cuff (pharmacy, university medical centre, a basic
home cuff) unlocks calibration, the prototype's own PAT slopes, and the jump check.

## 6. Open issues (carried forward)

1. ~~Hardware state unknown since the failed 3 Oct session.~~ Resolved 2026-11-30 (Session 7): working again.
2. One subject, three clean recordings, one cuff reading. Not enough for any accuracy claim.
3. BP model is an uncalibrated population default; tracking of BP changes untested on the
   prototype. On hospital data (Session 15) PAT tracks changes only weakly after
   calibration, and the default slopes look ~2.5× too steep.
4. ~~PPG held at 100 samples/s inside a 250 Hz stream (10 ms PAT steps).~~ Resolved
   2026-11-30 (Session 11): firmware V3 + sub-sample PAT.
5. PAT includes the pre-ejection period, which changes independently of BP.
6. SpO2 uses a generic curve, not calibrated for this sensor.
7. ~~MATLAB v2 dataset scripts never run.~~ Run 2026-11-30 (Session 15). `Part_1.mat`
   still duplicated on disk; `.git` still holds ~4 GB of unused objects (not uploaded).
8. ECG-only app (`ecg_live.py`) open bugs listed in `VERIFICATION.md` remain.
9. No "PAT jump since calibration" check in the prototype yet (Session 15).

## 7. Candidate directions for the "new" contribution (not decided, literature check pending)

These are starting points only. Whether any of them is actually new must be checked against
published work before it is claimed.

- **A. Walk-up (kiosk) cuffless BP without per-person cuff calibration** — the kiosk use case
  cannot calibrate each visitor with a cuff; study how far demographic + PPG-shape + PAT
  features get on this low-cost hardware, and report honestly against a cuff.
- **B. Signal-quality-gated measurement with a confidence score** — the device says how much
  to trust each reading and refuses bad ones; evaluate how much error this removes.
- **C. Timing accuracy on ultra-low-cost parts** — fix the 10 ms PPG timing limit
  (timestamped FIFO samples, interpolation), quantify PAT error before/after.
- **D. A small local dataset** — synchronized ECG/PPG with cuff readings from Bangladeshi
  volunteers, with rest / after-exercise conditions so BP actually changes.

Any human-subject data collection for publication needs supervisor approval and the
university's ethics process first.
