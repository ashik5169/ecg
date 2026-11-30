import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt, find_peaks


# ==============================
# LOAD DATA
# ==============================

data = pd.read_csv("live_data.csv")

ecg = data["ECG"].values
ppg = data["PPG_IR"].values

spo2 = np.mean(data["SpO2"].values[-50:])
hr = np.mean(data["HR"].values[-50:])


# ==============================
# FILTER
# ==============================

def bandpass(signal, low, high, fs=1000, order=3):

    nyq = fs / 2

    b, a = butter(
        order,
        [low/nyq, high/nyq],
        btype="band"
    )

    return filtfilt(b, a, signal)



ecg_filtered = bandpass(ecg,5,25)
ppg_filtered = bandpass(ppg,0.5,8)



# ==============================
# PEAK DETECTION
# ==============================

r_peaks,_ = find_peaks(
    ecg_filtered,
    distance=400,
    prominence=100
)


ppg_peaks,_ = find_peaks(
    ppg_filtered,
    distance=400,
    prominence=100
)



# ==============================
# RR CALCULATION
# ==============================

fs = 1000


if len(r_peaks)>1:

    rr = np.diff(r_peaks)/fs

    avg_rr = np.mean(rr)*1000

    rr_variation = (
        np.std(rr)/np.mean(rr)
    )*100


else:

    avg_rr = 0
    rr_variation = 0



if rr_variation < 10:
    rhythm = "Regular"

else:
    rhythm = "Irregular"



# ==============================
# PAT
# ==============================

pat=[]


for r in r_peaks:

    future = ppg_peaks[ppg_peaks > r]

    if len(future):

        value=(future[0]-r)/fs

        if 0.15 < value < 0.6:

            pat.append(value)



if len(pat):

    avg_pat=np.mean(pat)

else:

    avg_pat=0.3



# ==============================
# BP ESTIMATION
# ==============================

SYS = 120 - ((avg_pat-0.3)*55)

DIA = 80 - ((avg_pat-0.3)*30)


SYS=np.clip(SYS,90,160)
DIA=np.clip(DIA,50,110)



# ==============================
# SCREENING COMMENT
# ==============================


if (
    60 <= hr <=100
    and rhythm=="Regular"
    and SYS <130
    and DIA <85
):

    comment = (
        "The screening result looks good.\n"
        "Heart rhythm appears regular and estimated\n"
        "heart rate and blood pressure are within\n"
        "an acceptable range."
    )


elif rhythm=="Irregular":

    comment = (
        "Possible rhythm irregularity detected.\n"
        "Further observation is recommended."
    )


elif SYS>=130:

    comment = (
        "Estimated blood pressure appears elevated.\n"
        "Regular monitoring is recommended."
    )


else:

    comment = (
        "The screening result requires further observation."
    )



# ==============================
# DASHBOARD
# ==============================


fig = plt.figure(figsize=(13,9))

fig.suptitle(
    "AI CUFFLESS BLOOD PRESSURE MONITOR REPORT",
    fontsize=22,
    fontweight="bold"
)



# -------- VALUES --------

ax_info=fig.add_axes(
    [0.08,0.72,0.84,0.18]
)

ax_info.axis("off")


info = f"""

Observed Heart Rate : {hr:.1f} BPM


Average RR Interval : {avg_rr:.1f} ms


Rhythm Regularity : {rhythm}


Estimated Blood Pressure

SYS : {SYS:.0f} mmHg
DIA : {DIA:.0f} mmHg


SpO2 : {spo2:.0f} %

PAT : {avg_pat:.3f} seconds

"""


ax_info.text(
    0.5,
    0.5,
    info,
    ha="center",
    va="center",
    fontsize=14
)



# -------- ECG --------

ax1=fig.add_axes(
    [0.1,0.45,0.8,0.18]
)

ax1.plot(ecg_filtered)

ax1.scatter(
    r_peaks,
    ecg_filtered[r_peaks],
    color="red"
)

ax1.set_title("ECG Signal")

ax1.grid(True)



# -------- PPG --------

ax2=fig.add_axes(
    [0.1,0.22,0.8,0.18]
)


ax2.plot(ppg_filtered)

ax2.scatter(
    ppg_peaks,
    ppg_filtered[ppg_peaks],
    color="red"
)


ax2.set_title("PPG Signal")

ax2.grid(True)



# -------- COMMENT --------

ax3=fig.add_axes(
    [0.1,0.02,0.8,0.12]
)

ax3.axis("off")


ax3.text(
    0.5,
    0.75,
    "SCREENING COMMENT",
    ha="center",
    fontsize=16,
    fontweight="bold"
)


ax3.text(
    0.5,
    0.25,
    comment,
    ha="center",
    fontsize=13
)



plt.show()