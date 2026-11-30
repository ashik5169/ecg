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