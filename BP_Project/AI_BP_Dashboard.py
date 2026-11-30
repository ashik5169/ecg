"""ECG + cuffless BP dashboard.

    python AI_BP_Dashboard.py                      (newest file in recordings/)
    python AI_BP_Dashboard.py recordings/rec_....csv
    python AI_BP_Dashboard.py live_data.csv        (old 25 Hz file - shows warnings)

All numbers come from bp_core.analyse(). If something could not be measured
the dashboard says so instead of showing a default value.
"""

import glob
import os
import sys
from datetime import datetime

import matplotlib.pyplot as plt

import bp_core

REPORT_CSV = os.path.join(bp_core.HERE, "BP_Report_v2.csv")


def newest_recording():
    files = sorted(glob.glob(os.path.join(bp_core.HERE, "recordings", "rec_*.csv")))
    return files[-1] if files else os.path.join(bp_core.HERE, "live_data.csv")


def fmt(value, pattern, missing="--"):
    return pattern.format(value) if value is not None else missing


def save_report(path, res):
    new = not os.path.exists(REPORT_CSV)
    with open(REPORT_CSV, "a") as f:
        if new:
            f.write("Time,Recording,Heart Rate,Average RR(ms),SpO2,PAT(ms),SYS,DIA,Calibrated\n")
        f.write(",".join([
            datetime.now().isoformat(timespec="seconds"),
            os.path.basename(path),
            fmt(res["hr_bpm"], "{:.0f}", ""),
            fmt(res["rr_ms"], "{:.1f}", ""),
            fmt(res["spo2"], "{:.0f}", ""),
            fmt(res["pat_s"] and res["pat_s"] * 1000, "{:.0f}", ""),
            fmt(res["sys"], "{:.0f}", ""),
            fmt(res["dia"], "{:.0f}", ""),
            str(res["calibrated"]),
        ]) + "\n")


def show(path=None, strict=False):
    """strict=False (default): show every value, marking LOW QUALITY ones.
    strict=True: hide values that failed the quality checks."""
    path = path or newest_recording()
    rec = bp_core.load_recording(path)
    res = bp_core.analyse(rec, force=not strict)
    t = rec["t"]
    lq = res["low_quality"]

    def tag(key):
        return "  [LOW QUALITY]" if key in lq else ""

    hr = res["hr_bpm"]
    hr_status = "--" if hr is None else ("Normal Range" if 60 <= hr <= 100 else "Outside Range")
    pr = res["ppg_hr_bpm"]
    spo2 = res["spo2"]
    spo2_status = "--" if spo2 is None else ("Good Oxygen Level" if spo2 >= 95 else "Low Oxygen Level")
    bp_text = (f"{res['sys']:.0f} / {res['dia']:.0f} mmHg{tag('sys')}" if res["sys"] is not None
               else "Not measured")
    if res["sys"] is not None and not res["calibrated"]:
        bp_text += "\n(uncalibrated estimate)"

    fig, axs = plt.subplots(2, 1, figsize=(16, 9))
    fig.suptitle("AI-BASED ECG AND CUFFLESS BLOOD PRESSURE MONITORING SYSTEM",
                 fontsize=20, fontweight="bold")

    ecg = res["ecg_filtered"]
    axs[0].plot(t, ecg, lw=1)
    axs[0].scatter(t[res["r_peaks"]], ecg[res["r_peaks"]], color="red", s=30, zorder=3,
                   label="R peaks")
    axs[0].set_title("ECG Signal", fontsize=16)
    axs[0].set_ylabel("ECG (ADC units, filtered)")
    axs[0].set_xlabel("Time (s)")

    ppg = res["ppg_filtered"]
    scale = max(abs(ppg).max(), 1e-9)
    ppg_n = ppg / scale
    axs[1].plot(t, ppg_n, lw=1, color="tab:red")
    axs[1].scatter(t[res["ppg_peaks"]], ppg_n[res["ppg_peaks"]], color="black", s=25,
                   zorder=3, label="Pulse peaks")
    pairs = res["pat_pairs"]
    if pairs:
        up = [p for _, p in pairs]
        axs[1].scatter(t[up], ppg_n[up], marker="^", color="green", s=35, zorder=3,
                       label="Upstroke used for PAT")
    axs[1].set_title("PPG Signal", fontsize=16)
    axs[1].set_ylabel("PPG (normalized)")
    axs[1].set_xlabel("Time (s)")
    for ax in axs:
        ax.grid(alpha=0.3)
        ax.legend(loc="upper right", fontsize=9)

    result_text = (
        "MEASUREMENT RESULT\n\n"
        f"Heart Rate (ECG)\n{fmt(hr, '{:.0f} BPM')}{tag('hr_bpm')}\nStatus: {hr_status}\n\n"
        f"Pulse Rate (PPG)\n{fmt(pr, '{:.0f} BPM')}{tag('ppg_hr_bpm')}\n\n"
        f"Average RR\n{fmt(res['rr_ms'], '{:.0f} ms')}{tag('rr_ms')}\n\n"
        f"SpO2\n{fmt(spo2, '{:.0f} %')}{tag('spo2')}\nStatus: {spo2_status}\n\n"
        f"PAT\n{fmt(res['pat_s'] and res['pat_s'] * 1000, '{:.0f} ms')}{tag('pat_s')}"
        f"  ({res['pat_beats']} beats)\n\n"
        f"Blood Pressure\n{bp_text}\nStatus: {res['bp_status']}"
    )
    fig.text(0.765, 0.55, result_text, fontsize=11, va="center",
             bbox=dict(boxstyle="round,pad=0.5", facecolor="whitesmoke", edgecolor="black"))

    if res["warnings"]:
        fig.text(0.01, 0.01, "Checks:\n- " + "\n- ".join(res["warnings"]),
                 fontsize=9, color="darkred", va="bottom")

    plt.subplots_adjust(right=0.75, hspace=0.4, bottom=0.08 + 0.025 * len(res["warnings"]))

    save_report(path, res)
    print(f"Recording: {path}  ({res['duration_s']:.0f} s at {res['fs']:.0f} Hz)")
    print(result_text)
    for w in res["warnings"]:
        print("!", w)
    plt.show()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    show(args[0] if args else None, strict="--strict" in sys.argv)
