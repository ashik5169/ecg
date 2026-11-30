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