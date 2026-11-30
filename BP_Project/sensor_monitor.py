import serial
import time
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from collections import deque
import pandas as pd
import numpy as np

from scipy.signal import butter, filtfilt, detrend


# =========================
# ESP32 SETTINGS
# =========================

PORT = "COM4"
BAUD = 115200

ser = serial.Serial(PORT, BAUD)

time.sleep(2)



# =========================
# FILTER FUNCTIONS
# =========================


def bandpass_filter(signal, low, high, fs):

    nyq = fs / 2

    low = low / nyq
    high = high / nyq

    b, a = butter(
        3,
        [low, high],
        btype="band"
    )

    return filtfilt(b, a, signal)



# ECG filter
def clean_ecg(signal):

    return bandpass_filter(
        signal,
        0.5,
        40,
        250
    )



# PPG filter
def clean_ppg(signal):

    signal = detrend(signal)

    return bandpass_filter(
        signal,
        0.5,
        5,
        100
    )



# =========================
# DATA STORAGE
# =========================

MAX_POINTS = 500


raw_ecg = deque(maxlen=MAX_POINTS)
raw_ppg = deque(maxlen=MAX_POINTS)


filtered_ecg = deque(maxlen=MAX_POINTS)
filtered_ppg = deque(maxlen=MAX_POINTS)



save_time=[]
save_ecg=[]
save_ppg=[]
save_red=[]
save_spo2=[]
save_hr=[]


spo2 = 0
hr = 0



# =========================
# GRAPH SETUP
# =========================

fig,(ax1,ax2)=plt.subplots(2,1)


ecg_line, = ax1.plot([])
ppg_line, = ax2.plot([])


ax1.set_title("Filtered ECG")
ax1.set_ylabel("Amplitude")


ax2.set_title("AC PPG Signal")
ax2.set_ylabel("Amplitude")


info = fig.text(
    0.75,
    0.92,
    ""
)



# =========================
# UPDATE
# =========================

def update(frame):

    global spo2,hr


    line = ser.readline().decode().strip()


    if line.startswith("Time"):
        return


    data=line.split(",")


    if len(data)!=6:
        return


    t=int(data[0])
    ecg=int(data[1])
    ir=int(data[2])
    red=int(data[3])


    if data[4]!="NA":
        spo2=int(data[4])


    if data[5]!="NA":
        hr=int(data[5])



    raw_ecg.append(ecg)
    raw_ppg.append(ir)



    if len(raw_ecg)>=100:


        ecg_array=np.array(raw_ecg)

        ppg_array=np.array(raw_ppg)



        ecg_clean=clean_ecg(ecg_array)


        ppg_clean=clean_ppg(ppg_array)



        filtered_ecg.clear()
        filtered_ppg.clear()


        filtered_ecg.extend(ecg_clean)

        filtered_ppg.extend(ppg_clean)



    # save raw data

    save_time.append(t)
    save_ecg.append(ecg)
    save_ppg.append(ir)
    save_red.append(red)
    save_spo2.append(spo2)
    save_hr.append(hr)



    ecg_line.set_data(
        range(len(filtered_ecg)),
        filtered_ecg
    )


    ppg_line.set_data(
        range(len(filtered_ppg)),
        filtered_ppg
    )


    ax1.relim()
    ax1.autoscale_view()


    ax2.relim()
    ax2.autoscale_view()



    info.set_text(
        f"SpO2: {spo2}%\nHR: {hr} BPM"
    )


    return ecg_line,ppg_line




ani=FuncAnimation(
    fig,
    update,
    interval=20
)


plt.show()



# =========================
# SAVE DATA
# =========================

ser.close()


df=pd.DataFrame({

"Time":save_time,
"ECG":save_ecg,
"PPG_IR":save_ppg,
"PPG_RED":save_red,
"SpO2":save_spo2,
"HR":save_hr

})


df.to_csv(
"patient_test_01.csv",
index=False
)


print("CSV saved")