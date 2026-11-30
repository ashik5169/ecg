"""Repeatability analysis of the 5 back-to-back recordings (plus the 10:00 one for context)."""
import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")
BP = r"C:\Users\Ashik\OneDrive\Documents\ECG_Project\BP_Project"
sys.path.insert(0, BP)
import bp_core  # noqa: E402

files = ["rec_20261130_102230.csv", "rec_20261130_102317.csv", "rec_20261130_102405.csv",
         "rec_20261130_102450.csv", "rec_20261130_102537.csv"]
rows = []
print(f"{'recording':22s} {'ok':>3s} {'HR':>5s} {'PPGHR':>5s} {'SpO2':>5s} {'PAT':>5s} {'beats':>5s} "
      f"{'beatSD':>6s} {'SYS':>4s} {'DIA':>4s} {'IR':>7s} {'still':>5s}  warnings")
for f in files + ["rec_20261130_100015.csv"]:
    rec = bp_core.load_recording(BP + "\\recordings\\" + f)
    r = bp_core.analyse(rec)
    pats, _ = bp_core.compute_pat(r["r_peaks"], r["ppg_upstrokes"], rec["fs"])
    pats = np.asarray(pats) * 1000
    beat_sd = float(np.std(pats)) if len(pats) > 1 else float("nan")
    fmt = lambda v, p="{:.0f}": "--" if v is None else p.format(v)
    print(f"{f:22s} {'Y' if r['ecg_ok'] else 'N':>3s} {fmt(r['hr_bpm']):>5s} {fmt(r['ppg_hr_bpm']):>5s} "
          f"{fmt(r['spo2']):>5s} {fmt(r['pat_s'] and r['pat_s'] * 1000):>5s} {r['pat_beats']:>5d} "
          f"{beat_sd:6.1f} {fmt(r['sys']):>4s} {fmt(r['dia']):>4s} {np.median(rec['ir']):7.0f} "
          f"{r['ppg_still_s']:5.2f}  "
          + "; ".join(w[:45] for w in r["warnings"] if not w.startswith("BP is UNCAL")))
    if f in files:
        rows.append(r)

def summary(name, vals, unit):
    v = np.array([x for x in vals if x is not None], dtype=float)
    if len(v) < 2:
        print(f"{name:10s} not enough values"); return
    print(f"{name:10s} n={len(v)}  mean {v.mean():7.1f}  SD {v.std(ddof=1):5.1f}  "
          f"range {v.min():.0f}-{v.max():.0f} ({np.ptp(v):.0f} {unit})")

print("\nBetween the 5 back-to-back recordings:")
summary("ECG HR", [r["hr_bpm"] for r in rows], "BPM")
summary("PPG HR", [r["ppg_hr_bpm"] for r in rows], "BPM")
summary("SpO2", [r["spo2"] for r in rows], "%")
summary("PAT", [r["pat_s"] and r["pat_s"] * 1000 for r in rows], "ms")
summary("SYS", [r["sys"] for r in rows], "mmHg")
summary("DIA", [r["dia"] for r in rows], "mmHg")
hr = np.array([r["hr_bpm"] for r in rows if r["hr_bpm"] and r["pat_s"]])
pat = np.array([r["pat_s"] * 1000 for r in rows if r["hr_bpm"] and r["pat_s"]])
if len(hr) >= 3:
    print(f"corr(HR, PAT) across recordings: {np.corrcoef(hr, pat)[0, 1]:.2f}")
