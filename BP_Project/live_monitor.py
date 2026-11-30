"""Live ECG + PPG monitor and recorder (replaces sensor_monitor.py).

Needs arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino on the ESP32.
Close the Arduino Serial Monitor first.

    python live_monitor.py                  (COM4, 30 s recording)
    python live_monitor.py --port COM5 --seconds 45

It shows the live signals and live values, records for the given time to
recordings/, then opens the dashboard with the result. Closing the window
early also saves what was recorded. Values marked * come from a poor signal.
"""

import argparse
import os
import threading
import time
from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np
import serial
from matplotlib.animation import FuncAnimation

import bp_core
from hardware_check import open_port, restart_esp32

HERE = os.path.dirname(os.path.abspath(__file__))
REC_DIR = os.path.join(HERE, "recordings")
FS = 250
VIEW_S = 5
NL = "\n"


class Reader(threading.Thread):
    """Reads the serial port in the background so no samples are lost."""

    def __init__(self, ser):
        super().__init__(daemon=True)
        self.ser = ser
        self.rows = []
        self.lock = threading.Lock()
        self.running = True
        self.error = None
        self.old_format = False

    def run(self):
        # Poll in_waiting rather than blocking readline(): the CH9102 driver can
        # hang on a blocking read.
        pending = b""
        while self.running:
            try:
                n = self.ser.in_waiting
                chunk = self.ser.read(n) if n else b""
            except serial.SerialException as e:
                self.error = str(e)
                break
            if not chunk:
                time.sleep(0.005)
                continue
            pending += chunk
            *lines, pending = pending.split(NL.encode())
            for raw in lines:
                self.handle(raw.decode(errors="replace").strip())

    def handle(self, line):
        if not line:
            return
        if line.startswith("#"):
            print("ESP32:", line)
            return
        parts = line.split(",")
        if len(parts) == 6:
            self.old_format = True
            return
        if len(parts) != 5 or not parts[0].isdigit():
            return
        try:
            row = [int(p) for p in parts]
        except ValueError:
            return
        with self.lock:
            self.rows.append(row)

    def snapshot(self):
        with self.lock:
            return list(self.rows)


def live_values(rows):
    """Analyse the last 10 s in show-everything mode and format the panel."""
    arr = np.array(rows[-10 * FS:], dtype=float)
    rec = {"t": (arr[:, 0] - arr[0, 0]) / 1000.0, "ecg": arr[:, 1], "ir": arr[:, 2],
           "red": arr[:, 3], "lo": arr[:, 4] > 0}
    rec["fs"] = bp_core.measure_fs(rec["t"])
    try:
        r = bp_core.analyse(rec, force=True)
    except Exception as e:              # filters can fail on odd data; keep running
        return NL.join(["LIVE VALUES", "", "analysis error:", str(e)])
    lq = r["low_quality"]

    def v(key, pattern, scale=1.0):
        if r[key] is None:
            return "--"
        return pattern.format(r[key] * scale) + (" *" if key in lq else "")

    bp = "--" if r["sys"] is None else (f"{r['sys']:.0f}/{r['dia']:.0f} mmHg"
                                       + (" *" if "sys" in lq else ""))
    return NL.join([
        "LIVE VALUES (last 10 s)",
        "",
        f"ECG HR   {v('hr_bpm', '{:.0f} BPM')}",
        f"PPG HR   {v('ppg_hr_bpm', '{:.0f} BPM')}",
        f"SpO2     {v('spo2', '{:.0f} %')}",
        f"PAT      {v('pat_s', '{:.0f} ms', 1000.0)}",
        f"BP       {bp}",
        f"         ({'calibrated' if r['calibrated'] else 'uncalibrated'})",
        "",
        f"ECG clipped {r['ecg_saturation_pct']:.0f} %",
        f"Leads off   {r['leads_off_pct']:.0f} %",
        f"Finger      {'SENSOR STOPPED' if r['ppg_state'] == 'frozen' else 'NO SENSOR' if r['ppg_state'] == 'missing' else 'yes' if r['finger_detected'] else 'NO'}",
        "",
        "* = LOW QUALITY signal",
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM4")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--seconds", type=float, default=30)
    ap.add_argument("--no-dashboard", action="store_true")
    args = ap.parse_args()

    ser = open_port(args.port, args.baud)

    # Opening the port does not restart this ESP32, so restart it here: the firmware then
    # sets up the MAX30102 again, so a sensor that reset (after a wire was moved) cannot
    # leave the PPG frozen. Waits 1.5 s for start-up and prints its messages.
    for line in restart_esp32(ser):
        print("ESP32:", line)
    ser.reset_input_buffer()
    reader = Reader(ser)
    reader.start()
    started = time.monotonic()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 7))
    plt.subplots_adjust(right=0.74, hspace=0.35)
    fig.suptitle("Live ECG + PPG  (recording)", fontsize=15, fontweight="bold")
    ecg_line, = ax1.plot([], [], lw=1)
    ppg_line, = ax2.plot([], [], lw=1, color="tab:red")
    ax1.set_title("ECG (AD8232, raw)")
    ax2.set_title("PPG pulse (MAX30102 IR, inverted)")
    ax2.set_xlabel("Time (s)")
    for ax in (ax1, ax2):
        ax.grid(alpha=0.3)
    status = fig.text(0.01, 0.95, "", fontsize=11, family="monospace")
    values = fig.text(0.76, 0.5, NL.join(["LIVE VALUES", "", "waiting for 4 s of data..."]),
                      fontsize=11, va="center", family="monospace",
                      bbox=dict(boxstyle="round,pad=0.5", facecolor="whitesmoke"))
    last_calc = [0.0]

    def update(_):
        rows = reader.snapshot()
        elapsed = time.monotonic() - started
        if reader.error:
            status.set_text(f"SERIAL ERROR: {reader.error}")
            return ecg_line, ppg_line
        if reader.old_format and not rows:
            status.set_text("OLD FIRMWARE (25 Hz). Upload arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino")
            return ecg_line, ppg_line
        if len(rows) < 20:
            status.set_text("Waiting for data...")
            return ecg_line, ppg_line

        arr = np.array(rows[-VIEW_S * FS:], dtype=float)
        t = (arr[:, 0] - arr[-1, 0]) / 1000.0
        ecg = arr[:, 1]
        ir = arr[:, 2]
        ppg = -(ir - np.mean(ir))
        ecg_line.set_data(t, ecg)
        ppg_line.set_data(t, ppg)
        for ax, y in ((ax1, ecg), (ax2, ppg)):
            ax.set_xlim(-VIEW_S, 0)
            span = max(np.ptp(y), 1)
            ax.set_ylim(y.min() - 0.1 * span, y.max() + 0.1 * span)

        leads_off = arr[-FS:, 4].mean() > 0.5
        finger = np.median(ir[-FS:]) >= bp_core.FINGER_IR_MIN
        all_t = np.array([r[0] for r in rows[-2 * FS:]])
        fs_now = 1000.0 / np.median(np.diff(all_t)) if len(all_t) > 2 else 0
        ppg_state, _ = bp_core.ppg_sensor_state(ir[-FS:], FS)
        if ppg_state == "frozen":
            ppg_msg = "SENSOR STOPPED - press ESP32 EN or replug USB"
        elif ppg_state == "missing":
            ppg_msg = "SENSOR NOT FOUND - check wiring, replug USB"
        else:
            ppg_msg = "NO FINGER" if not finger else "ok"
        status.set_text(f"Rec {elapsed:4.0f}/{args.seconds:.0f}s   fs {fs_now:5.0f} Hz   "
                        f"ECG: {'LEADS OFF' if leads_off else 'ok'}   "
                        f"PPG: {ppg_msg}")
        if len(rows) >= 4 * FS and time.monotonic() - last_calc[0] > 2:
            last_calc[0] = time.monotonic()
            values.set_text(live_values(rows))
        if elapsed >= args.seconds:
            plt.close(fig)
        return ecg_line, ppg_line

    _anim = FuncAnimation(fig, update, interval=100, cache_frame_data=False)
    plt.show()

    reader.running = False
    reader.join(timeout=2)
    ser.close()

    rows = reader.snapshot()
    if len(rows) < FS * 5:
        print(f"Only {len(rows)} samples recorded - nothing saved.")
        if reader.old_format:
            print("The ESP32 is running the old 25 Hz sketch. Upload ecg_ppg_bp.ino.")
        return

    os.makedirs(REC_DIR, exist_ok=True)
    path = os.path.join(REC_DIR, datetime.now().strftime("rec_%Y%m%d_%H%M%S.csv"))
    with open(path, "w") as f:
        f.write("t_ms,ecg,ir,red,lo" + NL)
        for r in rows:
            f.write(",".join(map(str, r)) + NL)
    print(f"Saved {len(rows)} samples ({len(rows) / FS:.1f} s) to {path}")

    if not args.no_dashboard:
        import AI_BP_Dashboard
        AI_BP_Dashboard.show(path)


if __name__ == "__main__":
    main()
