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

# Extra delay each firmware adds to the measured PAT (seconds), relative to V3.
# Measured 2026-11-30 (V3/V2/V3 comparison, 9 x 30 s, one person): V2 PAT was 15.4 ms
# longer, because V2 averaged 4 MAX30102 samples (100 Hz output) and V3 averages none
# (400 Hz). The default model above and the 29 Sep cuff comparison were made with V2, so
# its pat0_s is in V2 terms. analyse() shifts the reference point when the recording and
# the calibration come from different firmware; reported PAT values are never changed.
FIRMWARE_PAT_DELAY_S = {"V2": 0.0154, "V3": 0.0}
DEFAULT_CALIBRATION_FIRMWARE = "V2"
# V2 updates the IR value ~98 times/s, V3 ~245 times/s (one per 4 ms line)
V3_MIN_PPG_UPDATES_HZ = 170

FINGER_IR_MIN = 50000      # IR DC below this means no finger on MAX30102
MIN_ECG_FS = 100           # below this R-peak timing is not trustworthy
# A live MAX30102 changes its IR value about 95 times a second, even with no finger
# (longest unchanged stretch in every good recording: 0.04 s). If the value stays the
# same for longer than this, the sensor has stopped (e.g. it lost power and reset when a
# wire was moved) and the firmware is repeating its last sample: a frozen, flat PPG.
PPG_FREEZE_S = 0.5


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

def ppg_longest_still_s(ir, fs):
    """Longest stretch (seconds) in which the raw IR value did not change at all."""
    ir = np.asarray(ir)
    if len(ir) < 2 or fs <= 0:
        return 0.0
    changes = np.flatnonzero(np.diff(ir) != 0)
    edges = np.concatenate(([-1], changes, [len(ir) - 1]))
    return float(np.max(np.diff(edges))) / fs


def ppg_sensor_state(ir, fs):
    """'missing' (IR always 0: sensor never found), 'frozen' (value stuck: sensor
    stopped sending new samples) or 'ok'. Returns (state, longest_still_seconds)."""
    ir = np.asarray(ir)
    if len(ir) == 0 or float(np.max(ir)) == 0:
        return "missing", 0.0
    still = ppg_longest_still_s(ir, fs)
    return ("frozen" if still > PPG_FREEZE_S else "ok"), still


PPG_STATE_HELP = {
    "missing": "MAX30102 NOT FOUND (IR is always 0). Check SDA=GPIO21, SCL=GPIO22, VIN=3V3, "
               "GND, then restart the ESP32 (EN button or unplug/replug USB).",
    "frozen": "MAX30102 STOPPED: its value did not change for {still:.1f} s, so the PPG is a "
              "frozen flat line. Restart the ESP32 (press EN, or unplug and replug the USB) "
              "and record again. This happens after a sensor wire is moved.",
}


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


def refine_peaks(signal, idx):
    """Sub-sample position of each local maximum: fit a parabola through the sample at
    the peak and its two neighbours (offset limited to +-0.5 sample). Returns floats.

    Added 2026-11-30: at 250 Hz one sample is 4 ms, so PAT medians could only be
    240 or 244 ms (2 mmHg SYS per step). Interpolating both the R peak and the PPG
    upstroke removes that rounding."""
    y = np.asarray(signal, dtype=float)
    out = np.asarray(idx, dtype=float).copy()
    for k, i in enumerate(np.asarray(idx, dtype=int)):
        if 0 < i < len(y) - 1:
            a, b, c = y[i - 1], y[i], y[i + 1]
            den = a - 2 * b + c
            if den < 0:                         # a real maximum
                out[k] = i + float(np.clip(0.5 * (a - c) / den, -0.5, 0.5))
    return out


def compute_pat(r_peaks, ppg_marks, fs, r_exact=None, marks_exact=None):
    """PAT for each R peak = time to the first PPG upstroke inside the window.

    r_exact / marks_exact: optional sub-sample positions (from refine_peaks) used
    for the time difference; beats are still chosen with the integer positions, and
    `pairs` keeps integer indices for plotting."""
    r_peaks = np.asarray(r_peaks, dtype=int)
    ppg_marks = np.asarray(ppg_marks, dtype=int)
    r_pos = r_peaks.astype(float) if r_exact is None else np.asarray(r_exact, dtype=float)
    m_pos = ppg_marks.astype(float) if marks_exact is None else np.asarray(marks_exact, dtype=float)
    pats = []
    pairs = []
    for r, r_x in zip(r_peaks, r_pos):
        lo = r + int(PAT_MIN_S * fs)
        hi = r + int(PAT_MAX_S * fs)
        sel = np.flatnonzero((ppg_marks >= lo) & (ppg_marks <= hi))
        if len(sel):
            j = sel[0]
            pats.append((m_pos[j] - r_x) / fs)
            pairs.append((r, ppg_marks[j]))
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


def ppg_firmware(ir, t):
    """Which firmware made this recording, told from how often the IR value changes:
    'V3' (~245 updates/s), 'V2' (~98/s). Returns (name, updates_per_second)."""
    ir = np.asarray(ir)
    dur = float(t[-1] - t[0]) if len(t) > 1 else 0.0
    if dur <= 0:
        return DEFAULT_CALIBRATION_FIRMWARE, 0.0
    rate = np.count_nonzero(np.diff(ir)) / dur
    return ("V3" if rate >= V3_MIN_PPG_UPDATES_HZ else "V2"), float(rate)


def firmware_adjusted(cal, rec_fw):
    """Copy of `cal` whose pat0_s is expressed for recordings made with `rec_fw`."""
    cal_fw = cal.get("firmware", DEFAULT_CALIBRATION_FIRMWARE)
    shift = FIRMWARE_PAT_DELAY_S.get(rec_fw, 0.0) - FIRMWARE_PAT_DELAY_S.get(cal_fw, 0.0)
    out = dict(cal)
    out["pat0_s"] = cal["pat0_s"] + shift
    return out, shift


def save_calibration(pat_s, sys_mmhg, dia_mmhg, firmware=DEFAULT_CALIBRATION_FIRMWARE):
    cal = dict(DEFAULT_CALIBRATION)
    cal.update({"pat0_s": float(pat_s), "sys0": float(sys_mmhg),
                "dia0": float(dia_mmhg), "calibrated": True, "firmware": firmware})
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
    state, still = ppg_sensor_state(rec["ir"], fs)
    res["ppg_state"], res["ppg_still_s"] = state, still
    if state != "ok":
        # Say what is really wrong instead of "no finger"
        warnings.append(PPG_STATE_HELP[state].format(still=still))
        if state == "missing" or still > 0.5 * max(res["duration_s"], 1e-9):
            res["finger_detected"] = False      # no live PPG to measure from
    elif not res["finger_detected"]:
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

    # Sub-sample timing: R apex on the displayed ECG, upstroke on the PPG slope
    pats, pairs = compute_pat(r_peaks, up, fs,
                              r_exact=refine_peaks(ecg_f, r_peaks),
                              marks_exact=refine_peaks(np.gradient(ppg), up))
    res["pat_pairs"] = pairs
    res["pat_beats"] = len(pats)
    cal = load_calibration()
    res["calibrated"] = bool(cal["calibrated"])
    # Firmware delay correction (see FIRMWARE_PAT_DELAY_S)
    res["firmware"], res["ppg_updates_hz"] = ppg_firmware(rec["ir"], rec["t"])
    cal, res["pat0_shift_s"] = firmware_adjusted(cal, res["firmware"])
    if len(pats) >= 5 and ecg_ok and res["finger_detected"]:
        res["pat_s"] = float(np.median(pats))
        res["sys"], res["dia"] = estimate_bp(res["pat_s"], cal)
        res["bp_status"] = bp_category(res["sys"], res["dia"])
        if not cal["calibrated"]:
            warnings.append("BP is UNCALIBRATED (population default). Run bp_calibrate.py "
                            "with a cuff reading for this person.")
        if res["pat0_shift_s"]:
            warnings.append(f"Firmware {res['firmware']}: BP reference shifted by "
                            f"{1000 * res['pat0_shift_s']:+.1f} ms for the sensor-delay "
                            "difference between firmware versions.")
    else:
        res["pat_s"] = res["sys"] = res["dia"] = None
        res["bp_status"] = "Not measured"
        if fs < MIN_ECG_FS:
            warnings.append("BP not estimated: PAT timing is meaningless at this sampling rate.")
        elif not ecg_ok:
            warnings.append("BP not estimated: PAT needs a clean ECG R peak.")
        elif not res["finger_detected"] and res["ppg_state"] != "ok":
            warnings.append("BP not estimated: no live PPG signal (MAX30102 problem above).")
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
