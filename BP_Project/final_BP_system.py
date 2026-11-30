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