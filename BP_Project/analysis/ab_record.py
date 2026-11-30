"""V3 / V2 / V3 firmware comparison (ABA design), recorded on 2026-11-30.

Runs: N recordings with the firmware already on the ESP32, uploads V2, N recordings,
uploads V3 back, N recordings. Each recording = live_monitor.py, 30 s, no dashboard.
Prints the saved file names with the firmware that produced each one.

    python analysis/ab_record.py --port COM3 --n 3
"""
import argparse
import glob
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BP = os.path.dirname(HERE)
ARD = os.path.join(os.path.dirname(BP), "arduinocodes")
CLI = r"C:\Program Files\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"


def record(port, label, n):
    out = []
    for i in range(1, n + 1):
        before = set(glob.glob(os.path.join(BP, "recordings", "rec_*.csv")))
        print(f"--- {label} recording {i}/{n} starts {time.strftime('%H:%M:%S')}", flush=True)
        p = subprocess.run([sys.executable, "live_monitor.py", "--port", port, "--seconds", "30",
                            "--no-dashboard"], cwd=BP, capture_output=True, text=True, timeout=120)
        print("   " + " | ".join(l for l in (p.stdout + p.stderr).splitlines()
                                  if l.startswith(("ESP32", "Saved", "Only"))), flush=True)
        new = sorted(set(glob.glob(os.path.join(BP, "recordings", "rec_*.csv"))) - before)
        out += [(label, os.path.basename(f)) for f in new]
        time.sleep(10)
    return out


def upload(port, sketch):
    print(f"=== uploading {sketch} ...", flush=True)
    p = subprocess.run([CLI, "upload", "-p", port, "--fqbn", "esp32:esp32:esp32", sketch],
                       cwd=ARD, capture_output=True, text=True, timeout=300)
    ok = p.returncode == 0 and "Hash of data verified" in p.stdout + p.stderr
    print("=== upload", "OK" if ok else "FAILED:\n" + (p.stdout + p.stderr)[-800:], flush=True)
    if not ok:
        sys.exit(1)
    time.sleep(2)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM3")
    ap.add_argument("--n", type=int, default=3)
    a = ap.parse_args()
    files = record(a.port, "V3", a.n)
    upload(a.port, "ecg_ppg_bp")
    files += record(a.port, "V2", a.n)
    upload(a.port, "ecg_ppg_bp_v3")
    files += record(a.port, "V3", a.n)
    print("FILES:")
    for label, f in files:
        print(label, f)
