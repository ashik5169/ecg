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