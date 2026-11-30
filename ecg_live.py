import serial
import tkinter as tk
from collections import deque
from datetime import datetime
from pathlib import Path
import csv
import time
import statistics


# ============================================================
# SETTINGS
# ============================================================

PORT = "COM4"
BAUD = 115200

MEASUREMENT_TIME = 20
MAX_POINTS = 500
MIN_VALID_BEATS = 5


# ============================================================
# PROJECT / RESULT FILE
# ============================================================

PROJECT_FOLDER = Path(__file__).resolve().parent
RESULT_FILE = PROJECT_FOLDER / "ecg_results.csv"


# ============================================================
# SERIAL CONNECTION
# ============================================================

try:
    ser = serial.Serial(
        PORT,
        BAUD,
        timeout=0.01
    )

    time.sleep(1)
    ser.reset_input_buffer()

except serial.SerialException as error:
    print("Could not open", PORT)
    print(error)
    raise SystemExit


# ============================================================
# MAIN WINDOW
# ============================================================

root = tk.Tk()

root.title("ECG Screening System")
root.geometry("1100x850")


# ============================================================
# VARIABLES
# ============================================================

ecg_data = deque(maxlen=MAX_POINTS)

measuring = False
measurement_start = 0

rr_values = []

signal_status = "Waiting"

bad_signal_during_measurement = False

last_screening_comment = ""


# ============================================================
# UI
# ============================================================

title_label = tk.Label(
    root,
    text="ECG SCREENING REPORT",
    font=("Arial", 26, "bold")
)

title_label.pack(pady=10)


bpm_label = tk.Label(
    root,
    text="Observed Heart Rate: -- BPM",
    font=("Arial", 24, "bold")
)

bpm_label.pack(pady=4)


rr_label = tk.Label(
    root,
    text="Average RR Interval: -- ms",
    font=("Arial", 17)
)

rr_label.pack(pady=3)


rhythm_label = tk.Label(
    root,
    text="Rhythm Regularity: --",
    font=("Arial", 17)
)

rhythm_label.pack(pady=3)


status_label = tk.Label(
    root,
    text="Signal Quality: Waiting...",
    font=("Arial", 17)
)

status_label.pack(pady=3)


timer_label = tk.Label(
    root,
    text=f"Measurement Duration: {MEASUREMENT_TIME} seconds",
    font=("Arial", 16)
)

timer_label.pack(pady=3)


canvas = tk.Canvas(
    root,
    width=1000,
    height=360,
    bg="white"
)

canvas.pack(pady=12)


comment_title = tk.Label(
    root,
    text="SCREENING COMMENT",
    font=("Arial", 18, "bold")
)

comment_title.pack(pady=(5, 2))


comment_label = tk.Label(
    root,
    text="Press START MEASUREMENT to begin.",
    font=("Arial", 15),
    wraplength=950,
    justify="center"
)

comment_label.pack(pady=5)


# ============================================================
# SCREENING COMMENT
# ============================================================

def generate_screening_comment(
    final_bpm,
    rhythm_regularity,
    signal_quality
):

    if signal_quality != "Good":

        return (
            "Measurement quality was insufficient. "
            "Check electrode contact, remain still, and repeat the measurement."
        )


    # Prototype screening ranges only.
    # These are not diagnostic conclusions.

    if final_bpm < 60:

        if rhythm_regularity == "Regular":

            return (
                "Heart rate was below the configured screening range. "
                "Beat timing appeared regular during this recording. "
                "Repeat the measurement after resting. "
                "If the finding persists or you have symptoms, "
                "consider professional medical evaluation."
            )

        else:

            return (
                "Heart rate was below the configured screening range "
                "and irregular beat timing was observed. "
                "Repeat the measurement while resting. "
                "If this persists or symptoms are present, "
                "seek professional medical evaluation."
            )


    elif final_bpm > 100:

        if rhythm_regularity == "Regular":

            return (
                "Heart rate was above the configured resting screening range. "
                "Beat timing appeared regular during this recording. "
                "Rest quietly and repeat the measurement. "
                "If the elevated rate persists or symptoms are present, "
                "consider professional medical evaluation."
            )

        else:

            return (
                "Heart rate was above the configured resting screening range "
                "and irregular beat timing was observed. "
                "Repeat the measurement after resting. "
                "If this persists or symptoms are present, "
                "seek professional medical evaluation."
            )


    else:

        if rhythm_regularity == "Regular":

            return (
                "Heart rate and beat-to-beat timing were within the "
                "configured screening criteria during this recording. "
                "No major beat-timing irregularity was detected by this "
                "single-lead screening prototype."
            )

        else:

            return (
                "Heart rate was within the configured screening range, "
                "but irregular beat timing was observed. "
                "Repeat the measurement while resting and remaining still. "
                "If the finding persists or symptoms are present, "
                "consider professional medical evaluation."
            )


# ============================================================
# SAVE RESULT
# ============================================================

def save_result(
    final_bpm,
    average_rr,
    rhythm_regularity,
    rr_variability,
    screening_comment
):

    file_exists = RESULT_FILE.exists()

    now = datetime.now()

    with open(
        RESULT_FILE,
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        if (
            not file_exists
            or RESULT_FILE.stat().st_size == 0
        ):

            writer.writerow([
                "date",
                "time",
                "final_bpm",
                "beats_used",
                "average_rr_ms",
                "rr_variability_percent",
                "rhythm_regularity",
                "signal_quality",
                "measurement_duration_sec",
                "screening_comment"
            ])

        writer.writerow([
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M:%S"),
            round(final_bpm, 1),
            len(rr_values),
            round(average_rr, 1),
            round(rr_variability, 2),
            rhythm_regularity,
            signal_status,
            MEASUREMENT_TIME,
            screening_comment
        ])

    print("Result saved to:")
    print(RESULT_FILE)


# ============================================================
# START MEASUREMENT
# ============================================================

def start_measurement():

    global measuring
    global measurement_start
    global rr_values
    global bad_signal_during_measurement
    global signal_status

    measuring = True

    measurement_start = time.time()

    rr_values = []

    bad_signal_during_measurement = False

    ecg_data.clear()


    bpm_label.config(
        text="Observed Heart Rate: -- BPM"
    )

    rr_label.config(
        text="Average RR Interval: -- ms"
    )

    rhythm_label.config(
        text="Rhythm Regularity: --"
    )

    comment_label.config(
        text="Measurement in progress..."
    )

    timer_label.config(
        text=f"Measuring... {MEASUREMENT_TIME} seconds"
    )

    start_button.config(
        state="disabled"
    )


# ============================================================
# FINISH MEASUREMENT
# ============================================================

def finish_measurement():

    global measuring
    global last_screening_comment

    measuring = False


    timer_label.config(
        text=f"Measurement Duration: {MEASUREMENT_TIME} seconds"
    )

    start_button.config(
        state="normal",
        text="START NEW MEASUREMENT"
    )


    # --------------------------------------------------------
    # BAD SIGNAL
    # --------------------------------------------------------

    if bad_signal_during_measurement:

        bpm_label.config(
            text="Observed Heart Rate: -- BPM"
        )

        rr_label.config(
            text="Average RR Interval: -- ms"
        )

        rhythm_label.config(
            text="Rhythm Regularity: Not Available"
        )

        comment_label.config(
            text=(
                "Measurement failed because poor signal or electrode "
                "disconnection was detected. Check the electrodes, "
                "remain still, and repeat the measurement."
            )
        )

        return


    # --------------------------------------------------------
    # FINAL SIGNAL NOT GOOD
    # --------------------------------------------------------

    if signal_status != "Good":

        comment_label.config(
            text=(
                "Measurement quality was insufficient. "
                "Check electrode contact and repeat the measurement."
            )
        )

        return


    # --------------------------------------------------------
    # NOT ENOUGH HEARTBEATS
    # --------------------------------------------------------

    if len(rr_values) < MIN_VALID_BEATS:

        comment_label.config(
            text=(
                "Not enough valid heartbeats were detected. "
                "Please repeat the measurement."
            )
        )

        return


    # ========================================================
    # FINAL CALCULATIONS
    # ========================================================

    average_rr = (
        sum(rr_values)
        /
        len(rr_values)
    )


    final_bpm = (
        60000.0
        /
        average_rr
    )


    # RR standard deviation
    if len(rr_values) >= 2:

        rr_std = statistics.stdev(rr_values)

    else:

        rr_std = 0


    # Coefficient of variation of RR intervals
    rr_variability = (
        rr_std
        /
        average_rr
    ) * 100


    # ========================================================
    # BASIC RHYTHM REGULARITY
    # ========================================================

    # This is a prototype screening threshold.
    # It is NOT a clinical arrhythmia diagnosis.

    if rr_variability < 10:

        rhythm_regularity = "Regular"

    else:

        rhythm_regularity = "Irregular"


    # ========================================================
    # SCREENING COMMENT
    # ========================================================

    screening_comment = generate_screening_comment(
        final_bpm,
        rhythm_regularity,
        signal_status
    )

    last_screening_comment = screening_comment


    # ========================================================
    # DISPLAY FINAL REPORT
    # ========================================================

    bpm_label.config(
        text=f"Observed Heart Rate: {final_bpm:.1f} BPM"
    )

    rr_label.config(
        text=f"Average RR Interval: {average_rr:.1f} ms"
    )

    rhythm_label.config(
        text=(
            f"Rhythm Regularity: "
            f"{rhythm_regularity} "
            f"(RR variability {rr_variability:.1f}%)"
        )
    )

    status_label.config(
        text=f"Signal Quality: {signal_status}"
    )

    comment_label.config(
        text=screening_comment
    )


    # ========================================================
    # SAVE REPORT
    # ========================================================

    save_result(
        final_bpm,
        average_rr,
        rhythm_regularity,
        rr_variability,
        screening_comment
    )


# ============================================================
# DRAW ECG WAVEFORM
# ============================================================

def draw_ecg():

    canvas.delete("all")

    width = 1000
    height = 360


    # center baseline
    canvas.create_line(
        0,
        height / 2,
        width,
        height / 2,
        fill="gray"
    )


    if len(ecg_data) < 2:
        return


    values = list(ecg_data)


    maximum = max(
        abs(max(values)),
        abs(min(values))
    )


    if maximum < 1:
        maximum = 1


    points = []


    for i, value in enumerate(values):

        x = (
            i
            *
            width
            /
            MAX_POINTS
        )

        y = (
            height / 2
            -
            (value / maximum)
            *
            (height * 0.40)
        )

        points.extend(
            [x, y]
        )


    canvas.create_line(
        points,
        fill="blue",
        width=2
    )


# ============================================================
# MAIN UPDATE LOOP
# ============================================================

def update():

    global signal_status
    global bad_signal_during_measurement


    while ser.in_waiting:

        try:

            line = (
                ser.readline()
                .decode(
                    "utf-8",
                    errors="ignore"
                )
                .strip()
            )


            # =================================================
            # ECG DATA
            #
            # ECG,<filtered_ecg>,<average_bpm>
            # =================================================

            if line.startswith("ECG,"):

                parts = line.split(",")

                if len(parts) == 3:

                    ecg = float(parts[1])

                    displayed_bpm = float(parts[2])


                    signal_status = "Good"

                    status_label.config(
                        text="Signal Quality: Good"
                    )


                    if measuring:

                        ecg_data.append(ecg)


                        if displayed_bpm > 0:

                            bpm_label.config(
                                text=(
                                    f"Observed Heart Rate: "
                                    f"{displayed_bpm:.1f} BPM"
                                )
                            )


            # =================================================
            # BEAT DATA
            #
            # BEAT,<RR_ms>,<instant_bpm>
            # =================================================

            elif line.startswith("BEAT,"):

                parts = line.split(",")

                if len(parts) == 3:

                    rr_ms = float(parts[1])

                    instant_bpm = float(parts[2])


                    if measuring:

                        if (
                            333 <= rr_ms <= 1500
                            and
                            40 <= instant_bpm <= 180
                        ):

                            rr_values.append(rr_ms)


            # =================================================
            # ELECTRODES DISCONNECTED
            # =================================================

            elif line.startswith(
                "STATUS,DISCONNECTED"
            ):

                signal_status = "Disconnected"

                status_label.config(
                    text="Signal Quality: Electrodes Disconnected"
                )

                bpm_label.config(
                    text="Observed Heart Rate: -- BPM"
                )


                if measuring:

                    bad_signal_during_measurement = True


            # =================================================
            # POOR SIGNAL
            # =================================================

            elif line.startswith(
                "STATUS,POOR_SIGNAL"
            ):

                signal_status = "Poor"

                status_label.config(
                    text="Signal Quality: Poor"
                )

                bpm_label.config(
                    text="Observed Heart Rate: -- BPM"
                )


                if measuring:

                    bad_signal_during_measurement = True


        except (
            ValueError,
            UnicodeDecodeError
        ):

            pass


    # ========================================================
    # TIMER
    # ========================================================

    if measuring:

        elapsed = (
            time.time()
            -
            measurement_start
        )

        remaining = (
            MEASUREMENT_TIME
            -
            elapsed
        )


        if remaining < 0:
            remaining = 0


        timer_label.config(
            text=(
                f"Measuring... "
                f"{int(remaining)} seconds"
            )
        )


        if elapsed >= MEASUREMENT_TIME:

            finish_measurement()


    # ========================================================
    # DRAW WAVEFORM
    # ========================================================

    draw_ecg()


    root.after(
        20,
        update
    )


# ============================================================
# START BUTTON
# ============================================================

start_button = tk.Button(
    root,
    text="START MEASUREMENT",
    font=("Arial", 18, "bold"),
    width=24,
    height=2,
    command=start_measurement
)

start_button.pack(pady=10)


# ============================================================
# DISCLAIMER
# ============================================================

disclaimer_label = tk.Label(
    root,
    text=(
        "Single-lead ECG screening prototype. "
        "Not intended for diagnosis or as a replacement "
        "for a clinical 12-lead ECG."
    ),
    font=("Arial", 11),
    wraplength=950
)

disclaimer_label.pack(pady=5)


# ============================================================
# CLOSE PROGRAM
# ============================================================

def close_program():

    if ser.is_open:

        ser.close()

    root.destroy()


root.protocol(
    "WM_DELETE_WINDOW",
    close_program
)


# ============================================================
# START APP
# ============================================================

update()

root.mainloop()