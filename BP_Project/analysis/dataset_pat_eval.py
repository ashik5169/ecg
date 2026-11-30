"""How well does the prototype's PAT method estimate BP on the UCI hospital dataset?

Input : BP_Project/BP_dataset_v2.mat  (made by BP_dataset_v2.m from Part_1.mat:
        one row per 30 s window; PAT measured with the same method as bp_core.py;
        SBP/DBP from the invasive arterial line = the reference)
Output: printed tables + analysis/results/dataset_pat_eval.json

Questions
  A. Population model, NO calibration (walk-up kiosk case): does PAT predict BP for
     an unseen person better than just guessing the average BP?
  B. Per-person calibration (how the prototype is meant to be used with
     bp_calibrate.py): calibrate on a record's first window, then estimate the later
     windows. Does PAT beat simply repeating the calibration value ("hold")?
  C. Within one person, does PAT go down when SBP goes up?
  D. Data check: how does PAT relate to RR interval (device delay / beat matching)?

Metrics: mean error +/- SD (AAMI: |mean| <= 5 and SD <= 8 mmHg), MAE, and the share
of estimates within 5 / 10 / 15 mmHg (BHS grading: A needs 60/85/95 %).
Splits are by RECORD. UCI records carry no patient IDs, so two records may come from
the same patient: population results are optimistic.

    python analysis/dataset_pat_eval.py
"""
import json
import os

import numpy as np
import scipy.io as sio

HERE = os.path.dirname(os.path.abspath(__file__))
BP = os.path.dirname(HERE)
OUT = os.path.join(HERE, "results")
FS = 125.0
SYS_SLOPE, DIA_SLOPE = -500.0, -250.0   # prototype defaults (mmHg per second of PAT)
RNG_SEED = 1
FOLDS = 5
# Beat-matching gate (fixed before looking at the results of B): a PAT change of more
# than 50 ms since calibration is treated as a measurement error. Published PAT/PTT
# sensitivities are roughly 0.5-2 ms per mmHg, so 50 ms would mean a 25-100 mmHg change
# within minutes; in this data the largest jumps are about one heartbeat (~360 ms at the
# 99th percentile), i.e. the PPG upstroke was matched to the wrong beat. A real device
# can apply this rule without knowing the true BP. It is applied to every method alike.
PAT_JUMP_MAX_S = 0.050


def metrics(err):
    err = np.asarray(err, dtype=float)
    a = np.abs(err)
    if len(err) == 0:
        return {"n": 0}
    return {"n": int(len(err)), "mean": float(err.mean()), "sd": float(err.std(ddof=1)) if len(err) > 1 else 0.0,
            "mae": float(a.mean()), "w5": float(100 * np.mean(a <= 5)),
            "w10": float(100 * np.mean(a <= 10)), "w15": float(100 * np.mean(a <= 15))}


def row(name, m):
    if not m.get("n"):
        return f"  {name:34s} (no data)"
    aami = "yes" if abs(m["mean"]) <= 5 and m["sd"] <= 8 else "no"
    return (f"  {name:34s} n={m['n']:6d}  {m['mean']:+6.1f} +/- {m['sd']:5.1f}  MAE {m['mae']:5.1f}  "
            f"<=5/10/15: {m['w5']:4.0f}/{m['w10']:4.0f}/{m['w15']:4.0f} %  AAMI {aami}")


def folds_by_record(rec_ids):
    recs = np.unique(rec_ids)
    rng = np.random.default_rng(RNG_SEED)
    rng.shuffle(recs)
    return [set(recs[i::FOLDS]) for i in range(FOLDS)]


def evaluate_calibrated(c_rec, dpat, dsbp, ddbp):
    """Calibrated estimates of the change since calibration, three ways:
    hold (assume no change), PAT with the prototype's default slopes, and PAT with a
    slope fitted on the OTHER records' changes (5-fold split by record, no intercept)."""
    from scipy.stats import spearmanr
    out = {}
    fit_sbp = np.empty_like(dsbp)
    fit_dbp = np.empty_like(ddbp)
    slopes = []
    for test in folds_by_record(c_rec):
        te = np.isin(c_rec, list(test))
        tr = ~te
        bs = np.sum(dpat[tr] * dsbp[tr]) / np.sum(dpat[tr] ** 2)
        bd = np.sum(dpat[tr] * ddbp[tr]) / np.sum(dpat[tr] ** 2)
        slopes.append((bs, bd))
        fit_sbp[te] = bs * dpat[te]
        fit_dbp[te] = bd * dpat[te]
    out["fitted_slopes_mmHg_per_s"] = [[float(a), float(b)] for a, b in slopes]

    models = {
        "hold_sbp": 0 * dsbp - dsbp, "default_sbp": SYS_SLOPE * dpat - dsbp, "fitted_sbp": fit_sbp - dsbp,
        "hold_dbp": 0 * ddbp - ddbp, "default_dbp": DIA_SLOPE * dpat - ddbp, "fitted_dbp": fit_dbp - ddbp,
    }
    titles = {"hold_sbp": "SBP: repeat calibration value", "default_sbp": "SBP: PAT, prototype slope -500",
              "fitted_sbp": "SBP: PAT, slope from other recs",
              "hold_dbp": "DBP: repeat calibration value", "default_dbp": "DBP: PAT, prototype slope -250",
              "fitted_dbp": "DBP: PAT, slope from other recs"}
    big = np.abs(dsbp) >= 10
    out["all"], out["big_change"] = {}, {}
    for k, err in models.items():
        out["all"][k] = metrics(err)
        out["big_change"][k] = metrics(err[big])
        print(row(titles[k], out["all"][k]))
    print(f"    only windows where SBP really changed by >= 10 mmHg ({int(big.sum())} windows):")
    for k in models:
        print(row(titles[k], out["big_change"][k]))
    r = np.corrcoef(dpat, dsbp)[0, 1]
    rho = spearmanr(dpat, dsbp).correlation
    out["corr_dPAT_dSBP"], out["spearman_dPAT_dSBP"] = float(r), float(rho)
    print(f"    PAT change vs SBP change: r = {r:+.2f}, Spearman {rho:+.2f}  "
          f"(a working PAT method gives a clearly negative value)")
    print(f"    fitted SBP slope (mean of folds): {np.mean([s[0] for s in slopes]):+.0f} mmHg/s "
          f"(prototype default {SYS_SLOPE:+.0f}); DBP {np.mean([s[1] for s in slopes]):+.0f} "
          f"(default {DIA_SLOPE:+.0f})")
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--mat", default=os.path.join(BP, "BP_dataset_v2.mat"))
    ap.add_argument("--no-save", action="store_true", help="do not write the JSON (tests)")
    args = ap.parse_args()
    d = sio.loadmat(args.mat)
    X, Y = d["X"], d["Y"]
    rid = d["record_id"].ravel().astype(int)
    ws = d["win_start"].ravel().astype(float)
    names = [str(n[0]) for n in d["feature_names"].ravel()]
    ok = np.all(np.isfinite(X), axis=1) & np.all(np.isfinite(Y), axis=1)
    X, Y, rid, ws = X[ok], Y[ok], rid[ok], ws[ok]
    order = np.lexsort((ws, rid))
    X, Y, rid, ws = X[order], Y[order], rid[order], ws[order]
    pat = X[:, names.index("PAT_median")]
    rr = X[:, names.index("RR_mean")]
    sbp, dbp = Y[:, 0], Y[:, 1]
    res = {"windows": int(len(pat)), "records": int(len(np.unique(rid)))}

    print(f"Dataset: {res['windows']} windows of 30 s from {res['records']} records")
    print(f"PAT  median {1000*np.median(pat):.0f} ms (5-95 %: {1000*np.percentile(pat,5):.0f}-"
          f"{1000*np.percentile(pat,95):.0f})")
    print(f"SBP  median {np.median(sbp):.0f} (5-95 %: {np.percentile(sbp,5):.0f}-{np.percentile(sbp,95):.0f}),"
          f"  DBP median {np.median(dbp):.0f}")

    # ---------------- A. population, no calibration ----------------
    print("\nA. Unseen records, no calibration (5-fold split by record)")
    folds = folds_by_record(rid)
    err = {k: [] for k in ("mean_sbp", "pat_sbp", "mean_dbp", "pat_dbp")}
    for test in folds:
        te = np.isin(rid, list(test))
        tr = ~te
        for lab, y in (("sbp", sbp), ("dbp", dbp)):
            err[f"mean_{lab}"] += list(y[tr].mean() - y[te])
            b, a = np.polyfit(pat[tr], y[tr], 1)
            err[f"pat_{lab}"] += list(a + b * pat[te] - y[te])
    res["A"] = {k: metrics(v) for k, v in err.items()}
    for k, title in (("mean_sbp", "SBP: guess the average"), ("pat_sbp", "SBP: linear PAT model"),
                     ("mean_dbp", "DBP: guess the average"), ("pat_dbp", "DBP: linear PAT model")):
        print(row(title, res["A"][k]))
    r_all = np.corrcoef(pat, sbp)[0, 1]
    res["A"]["corr_pat_sbp_all_windows"] = float(r_all)
    print(f"  correlation PAT vs SBP over all windows: r = {r_all:+.2f}")

    # ---------------- B. per-record calibration ----------------
    print("\nB. Calibrate on each record's first window, estimate its later windows")
    cal_rows = []   # (record, dPAT, dSBP, dDBP, elapsed_s, SBP0, DBP0)
    for r in np.unique(rid):
        idx = np.flatnonzero(rid == r)
        if len(idx) < 2:
            continue
        i0 = idx[0]
        for i in idx[1:]:
            cal_rows.append((r, pat[i] - pat[i0], sbp[i] - sbp[i0], dbp[i] - dbp[i0],
                             (ws[i] - ws[i0]) / FS))
    c = np.array(cal_rows)
    c_rec, dpat, dsbp, ddbp, elapsed = c[:, 0].astype(int), c[:, 1], c[:, 2], c[:, 3], c[:, 4]
    res["B_records"] = int(len(np.unique(c_rec)))
    print(f"  {res['B_records']} records with >= 2 windows, {len(dpat)} later windows; "
          f"time after calibration median {np.median(elapsed)/60:.1f} min (max {elapsed.max()/60:.0f} min)")
    print(f"  true SBP change after calibration: |dSBP| median {np.median(np.abs(dsbp)):.1f} mmHg, "
          f">= 10 mmHg in {100*np.mean(np.abs(dsbp) >= 10):.0f} % of windows")

    print("\n  B1. All later windows (no measurement gate)")
    res["B_all"] = evaluate_calibrated(c_rec, dpat, dsbp, ddbp)
    gate = np.abs(dpat) <= PAT_JUMP_MAX_S
    res["B_gate_rejected_pct"] = float(100 * np.mean(~gate))
    print(f"\n  B2. With the beat-matching gate (|PAT change| <= {1000*PAT_JUMP_MAX_S:.0f} ms; "
          f"rejects {res['B_gate_rejected_pct']:.1f} % of windows as measurement errors)")
    res["B_gated"] = evaluate_calibrated(c_rec[gate], dpat[gate], dsbp[gate], ddbp[gate])

    # ---------------- C. within-record correlation ----------------
    print("\nC. Within one record: does PAT fall when SBP rises?")
    from scipy.stats import spearmanr
    rs, rhos = [], []
    for r in np.unique(rid):
        idx = np.flatnonzero(rid == r)
        if len(idx) >= 6 and np.ptp(sbp[idx]) >= 10 and np.ptp(pat[idx]) > 0:
            rs.append(np.corrcoef(pat[idx], sbp[idx])[0, 1])
            rhos.append(spearmanr(pat[idx], sbp[idx]).correlation)
    rs, rhos = np.array(rs), np.array(rhos)
    res["C"] = {"records": int(len(rs))}
    if len(rs):
        res["C"].update({"median_r": float(np.median(rs)), "share_negative": float(np.mean(rs < 0)),
                         "share_r_below_-0.5": float(np.mean(rs < -0.5)),
                         "median_spearman": float(np.nanmedian(rhos))})
        print(f"  {len(rs)} records with >= 6 windows (3 min) and an SBP range >= 10 mmHg")
        print(f"  median r(PAT, SBP) = {np.median(rs):+.2f} (Spearman {np.nanmedian(rhos):+.2f}); "
              f"negative in {100*np.mean(rs < 0):.0f} %, below -0.5 in {100*np.mean(rs < -0.5):.0f} % of records")

    # ---------------- D. PAT vs RR ----------------
    print("\nD. Data check: PAT vs RR interval")
    b, a = np.polyfit(rr, pat, 1)
    res["D"] = {"slope_pat_per_rr": float(b), "corr": float(np.corrcoef(rr, pat)[0, 1]),
                "pat_over_rr_median": float(np.median(pat / rr))}
    print(f"  PAT = {a*1000:.0f} ms + {b:.2f} x RR;  r = {res['D']['corr']:+.2f};  "
          f"PAT is {100*res['D']['pat_over_rr_median']:.0f} % of RR (median)")
    print("  (a slope near 1 or PAT close to RR would suggest a fixed device delay between the")
    print("   ECG and PPG channels or upstrokes matched to the wrong beat)")

    if args.no_save:
        return
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "dataset_pat_eval.json"), "w") as f:
        json.dump(res, f, indent=2)
    print(f"\nSaved {os.path.join(OUT, 'dataset_pat_eval.json')}")


if __name__ == "__main__":
    main()
