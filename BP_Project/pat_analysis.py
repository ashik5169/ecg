import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from scipy.signal import butter, filtfilt, find_peaks


# ==========================
# LOAD CSV DATA
# ==========================

file = "patient_test_01.csv"

data = pd.read_csv(file)

time = data["Time"].values / 1000
ecg = data["ECG"].values
ppg = data["PPG_IR"].values


# ==========================
# FILTER FUNCTION
# ==========================

def bandpass(signal, low, high, fs):

    nyquist = fs / 2

    b, a = butter(
        3,
        [low / nyquist, high / nyquist],
        btype="band"
    )

    return filtfilt(b, a, signal)



# Sampling frequency
fs = 100



# ECG filtering
ecg_clean = bandpass(
    ecg,
    0.5,
    40,
    fs
)


# PPG filtering
ppg_clean = bandpass(
    ppg,
    0.5,
    5,
    fs
)



# ==========================
# ECG R PEAK DETECTION
# ==========================


# Squaring enhances QRS complex

ecg_squared = ecg_clean ** 2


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
    0.5 * np.std(ecg_integrated)
)



r_peaks, _ = find_peaks(

    ecg_integrated,

    distance=int(0.6 * fs),

    height=threshold,

    prominence=np.std(ecg_integrated)*0.3

)



# ==========================
# PPG PEAK DETECTION
# ==========================


ppg_peaks, _ = find_peaks(

    ppg_clean,

    distance=int(0.5 * fs),

    prominence=np.std(ppg_clean)*0.3

)



# ==========================
# PAT CALCULATION
# ==========================


PAT = []

matched_ecg = []

matched_ppg = []



for r in r_peaks:


    # PAT physiological range
    # 100 ms - 500 ms

    start = r + int(0.1 * fs)

    end = r + int(0.5 * fs)



    possible_ppg = ppg_peaks[

        (ppg_peaks >= start)
        &
        (ppg_peaks <= end)

    ]



    if len(possible_ppg) > 0:


        p = possible_ppg[0]


        pat_value = time[p] - time[r]


        PAT.append(pat_value)

        matched_ecg.append(r)

        matched_ppg.append(p)



# ==========================
# DISPLAY RESULTS
# ==========================


print("---------------------------")

print(
    "Detected ECG R peaks:",
    len(r_peaks)
)


print(
    "Detected PPG peaks:",
    len(ppg_peaks)
)


print(
    "Matched beats:",
    len(PAT)
)


print("---------------------------")



if len(PAT) > 0:


    print("PAT values (seconds):")


    for value in PAT:

        print(round(value,3))


    print("---------------------------")


    print(
        "Average PAT:",
        round(np.mean(PAT),3),
        "seconds"
    )


else:

    print("No valid PAT detected")



# ==========================
# GRAPH
# ==========================


plt.figure(figsize=(12,7))



# ECG

plt.subplot(2,1,1)


plt.plot(
    time,
    ecg_clean
)


plt.scatter(

    time[matched_ecg],

    ecg_clean[matched_ecg],

    color="red"

)


plt.title(
    "ECG R Peak Detection"
)



# PPG

plt.subplot(2,1,2)


plt.plot(
    time,
    ppg_clean
)


plt.scatter(

    time[matched_ppg],

    ppg_clean[matched_ppg],

    color="red"

)



plt.title(
    "PPG Peak Detection"
)


plt.xlabel(
    "Time (seconds)"
)



plt.tight_layout()


plt.show()