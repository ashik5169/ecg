"""Analysis of the 2026-11-30 V3/V2/V3 firmware comparison (see ab_record.py)."""
import os
import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")
BP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BP)
import bp_core  # noqa: E402

RUNS = [("V3a", "rec_20261130_103717.csv"), ("V3a", "rec_20261130_103803.csv"),
        ("V3a", "rec_20261130_103849.csv"), ("V2", "rec_20261130_103950.csv"),
        ("V2", "rec_20261130_104036.csv"), ("V2", "rec_20261130_104124.csv"),
        ("V3b", "rec_20261130_104226.csv"), ("V3b", "rec_20261130_104313.csv"),
        ("V3b", "rec_20261130_104358.csv")]

stats = {}
print(f"{'fw':4s} {'recording':24s} {'IRchg/s':>7s} {'HR':>5s} {'PPGHR':>5s} {'PAT':>6s} {'n':>3s} "
      f"{'beatSD':>6s} {'PPG SNR':>7s} {'BP':>7s} gate")
for fw, f in RUNS:
    rec = bp_core.load_recording(os.path.join(BP, "recordings", f))
    r = bp_core.analyse(rec)
    fs = rec["fs"]
    ir = rec["ir"]
    chg = np.count_nonzero(np.diff(ir)) / rec["t"][-1]
    pats, _ = bp_core.compute_pat(r["r_peaks"], r["ppg_upstrokes"], fs,
                                  bp_core.refine_peaks(r["ecg_filtered"], r["r_peaks"]),
                                  bp_core.refine_peaks(np.gradient(r["ppg_filtered"]),
                                                       r["ppg_upstrokes"]))
    sd = float(np.std(pats) * 1000)
    # pulse-band power vs 8-40 Hz noise power in the raw IR (higher = cleaner PPG)
    x = -(ir - ir.mean())
    sig = np.std(bp_core.bandpass(x, 0.5, 8.0, fs))
    noise = np.std(bp_core.bandpass(x, 8.0, 40.0, fs))
    snr = 20 * np.log10(sig / max(noise, 1e-9))
    pat = r["pat_s"] * 1000 if r["pat_s"] else float("nan")
    bp = f"{r['sys']:.0f}/{r['dia']:.0f}" if r["sys"] else "--"
    print(f"{fw:4s} {f:24s} {chg:7.0f} {r['hr_bpm'] or 0:5.0f} {r['ppg_hr_bpm'] or 0:5.0f} {pat:6.1f} "
          f"{len(pats):3d} {sd:6.1f} {snr:6.1f}dB {bp:>7s} {'ok' if r['sys'] else 'WITHHELD'}")
    s = stats.setdefault(fw, {"pat": [], "sd": [], "hr": [], "snr": [], "sys": []})
    s["pat"].append(pat); s["sd"].append(sd); s["hr"].append(r["hr_bpm"] or np.nan)
    s["snr"].append(snr); s["sys"].append(r["sys"] or np.nan)

print()
for fw in ("V3a", "V2", "V3b"):
    s = stats[fw]
    print(f"{fw:4s} PAT {np.nanmean(s['pat']):6.1f} ms (SD between runs {np.nanstd(s['pat'], ddof=1):4.1f})  "
          f"beat-to-beat SD {np.mean(s['sd']):4.1f} ms  HR {np.nanmean(s['hr']):5.1f}  "
          f"PPG SNR {np.mean(s['snr']):5.1f} dB  SYS {np.nanmean(s['sys']):5.1f}")
v3 = (np.nanmean(stats["V3a"]["pat"]) + np.nanmean(stats["V3b"]["pat"])) / 2
print(f"\nPAT offset V3 - V2 (V3 = average of the blocks before and after V2): "
      f"{v3 - np.nanmean(stats['V2']['pat']):+.1f} ms")
print(f"Beat-to-beat PAT SD: V3 {np.mean(stats['V3a']['sd'] + stats['V3b']['sd']):.1f} ms vs "
      f"V2 {np.mean(stats['V2']['sd']):.1f} ms")
