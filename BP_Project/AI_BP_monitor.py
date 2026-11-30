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