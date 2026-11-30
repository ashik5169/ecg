"""Repeatability test: run live_monitor.py 5 times back to back (30 s each, no dashboard)."""
import glob
import os
import subprocess
import sys
import time

BP = r"C:\Users\Ashik\OneDrive\Documents\ECG_Project\BP_Project"
before = set(glob.glob(os.path.join(BP, "recordings", "rec_*.csv")))
for i in range(1, 6):
    print(f"--- recording {i}/5 starts {time.strftime('%H:%M:%S')}", flush=True)
    p = subprocess.run([sys.executable, "live_monitor.py", "--port", "COM3", "--seconds", "30",
                        "--no-dashboard"], cwd=BP, capture_output=True, text=True, timeout=120)
    print((p.stdout + p.stderr).strip()[-600:], flush=True)
    if i < 5:
        time.sleep(10)
new = sorted(set(glob.glob(os.path.join(BP, "recordings", "rec_*.csv"))) - before)
print("NEW FILES:")
for f in new:
    print(f)
