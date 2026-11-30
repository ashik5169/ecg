import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from scipy.signal import butter, filtfilt, find_peaks, detrend



# ==============================
# LOAD DATA
# ==============================

data = pd.read_csv("live_data.csv")

ppg = data["PPG_IR"].values

fs = 1000

time = np.arange(len(ppg)) / fs



# ==============================
# BANDPASS FILTER
# ==============================

def bandpass(signal, low, high):

    nyq = fs / 2

    b, a = butter(
        3,
        [low/nyq, high/nyq],
        btype="band"
    )

    return filtfilt(
        b,
        a,
        signal
    )



# ==============================
# PPG FILTERING
# ==============================

ppg_filtered = bandpass(
    ppg,
    0.5,
    4
)



# ==============================
# REMOVE BASELINE
# ==============================

ppg_clean = detrend(
    ppg_filtered
)



# ==============================
# NORMALIZATION
# ==============================

ppg_clean = (
    ppg_clean /
    np.std(ppg_clean)
)



# Limit extreme motion artifacts

ppg_clean = np.clip(
    ppg_clean,
    -3,
    3
)



# ==============================
# SMOOTHING
# ==============================

window = 40


ppg_smooth = np.convolve(
    ppg_clean,
    np.ones(window)/window,
    mode="same"
)



# ==============================
# FIRST DERIVATIVE
# ==============================

ppg_derivative = np.diff(
    ppg_smooth
)



# ==============================
# PULSE DETECTION
# ==============================

threshold = (
    np.std(ppg_derivative)
    *
    0.35
)


ppg_peaks, properties = find_peaks(

    ppg_derivative,

    distance=int(0.35*fs),

    prominence=threshold

)


# compensate derivative shift

ppg_peaks = ppg_peaks + 1



# ==============================
# REMOVE WRONG PEAKS
# ==============================

if len(ppg_peaks) > 1:

    intervals = (
        np.diff(ppg_peaks)
        /
        fs
    )


    valid = (
        (intervals > 0.4)
        &
        (intervals < 1.5)
    )


    valid_indices = np.where(valid)[0]


    if len(valid_indices) > 0:

        ppg_peaks = ppg_peaks[
            np.append(valid_indices, valid_indices[-1]+1)
        ]



# ==============================
# HEART RATE
# ==============================

if len(ppg_peaks) > 1:

    pulse_interval = (
        np.diff(ppg_peaks)
        /
        fs
    )


    ppg_hr = (
        60 /
        np.mean(pulse_interval)
    )

else:

    ppg_hr = 0



# ==============================
# DISPLAY
# ==============================

plt.figure(
    figsize=(14,6)
)


plt.plot(

    time,

    ppg_smooth,

    linewidth=1.5,

    label="Processed PPG"

)



plt.scatter(

    time[ppg_peaks],

    ppg_smooth[ppg_peaks],

    color="red",

    s=55,

    label="Pulse Peaks"

)



plt.title(

    "Advanced PPG Pulse Detection",

    fontsize=18,

    fontweight="bold"

)



plt.xlabel(
    "Time (seconds)"
)


plt.ylabel(
    "Normalized Amplitude"
)



plt.grid(
    alpha=0.3
)



plt.legend()



plt.text(

    0.02,

    0.95,

    f"Detected Peaks: {len(ppg_peaks)}\n"
    f"PPG Heart Rate: {ppg_hr:.1f} BPM",

    transform=plt.gca().transAxes,

    fontsize=13,

    verticalalignment="top",

    bbox=dict(

        boxstyle="round",

        facecolor="whitesmoke",

        edgecolor="black"

    )

)



plt.show()



# ==============================
# TERMINAL OUTPUT
# ==============================

print("==============================")
print("ADVANCED PPG ANALYSIS")
print("==============================")

print(
    "Detected Peaks:",
    len(ppg_peaks)
)

print(
    "PPG Heart Rate:",
    round(ppg_hr,2),
    "BPM"
)