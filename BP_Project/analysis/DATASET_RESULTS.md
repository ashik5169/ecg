# The prototype's PAT method on the UCI hospital dataset (2026-11-30)

**Short answer.** On 2,043 hospital records with a true (arterial-line) blood pressure:

1. **Without calibration, PAT cannot tell one person's BP from another's.** PAT alone was
   no better than guessing the average BP.
2. **With one calibration per person, PAT moves the right way but only weakly.** Over
   the few minutes in each record it improved only slightly on simply repeating the
   calibration value.
3. **The prototype's default PAT slopes (−500 / −250 mmHg per second) are about 2.5×
   steeper than the data supports.** They help when BP really changes, but they enlarge
   PAT noise when BP is steady.
4. **The hospital PPG is delayed by ~276 ms inside the monitor**, so absolute PAT values
   here cannot be compared with the prototype's; only changes within a record can.

This tests the *method* (R peak → steepest PPG upstroke). It does not test the
prototype's hardware (AD8232 + MAX30102); that still needs a cuff.

---

## What was done

| Step | File | Notes |
|---|---|---|
| Data | `Part_1.mat` (see [`../DATASET.md`](../DATASET.md)) | UCI Cuff-Less BP Estimation, 3000 ICU records (from MIMIC-II), 125 Hz: PPG, arterial BP (ABP), ECG |
| Features + reference BP | [`../BP_dataset_v2.m`](../BP_dataset_v2.m) | 30 s windows. PAT = ECG R peak → steepest PPG upstroke (100 ms … 0.9 × RR), sub-sample timing, beats > 60 ms from the window median rejected — the prototype's method. Reference SBP/DBP = median of ABP peaks / troughs. **16,593 windows from 2,043 records** (the rest were < 30 s or failed the quality checks). Output: `BP_dataset_v2.mat`. |
| No-calibration ML model | [`../BP_model_training_v2.m`](../BP_model_training_v2.m) | Bagged trees on 9 features, 80/20 split by record. Plots in `results/BP_v2_*_unseen_records.png`. |
| PAT evaluation | [`dataset_pat_eval.py`](dataset_pat_eval.py) | Questions A–D below; numbers in `results/dataset_pat_eval.json`. |
| Timing check | [`dataset_timing_check.m`](dataset_timing_check.m) | Every 10th record; `results/dataset_timing_check.csv`. |

Error is reported as **mean ± SD** (AAMI requires |mean| ≤ 5 and SD ≤ 8 mmHg), MAE, and
the share of estimates within 5 / 10 / 15 mmHg.

---

## 1. Data check: the hospital PPG is delayed

Median over 1,981 windows from 238 records:

| Time from the ECG R peak to … | Median | 5–95 % |
|---|---|---|
| arterial pressure upstroke (ABP line) | **280 ms** | 216–336 ms |
| fingertip PPG upstroke | **552 ms** | 80–608 ms |
| PPG upstroke minus ABP upstroke | **276 ms** | — |

The arterial line value (280 ms) is a normal pulse arrival time. The fingertip pulse should
arrive only a few tens of ms later, but here it comes ~276 ms later in 89 % of windows. That
is a signal delay inside the hospital monitor. Consequences:

- Absolute PAT in this dataset (~550 ms) is not comparable to the prototype's (~240 ms), so
  the prototype's default reference point (250 ms ↔ 120/80) cannot be checked here.
- A delay that is constant within a record cancels after calibration, so questions B and C
  remain valid.
- When the heart rate is high, the delayed pulse arrives after the next R peak, and the
  upstroke gets matched to the wrong beat (the 5.7 % of windows with PAT 100–250 ms;
  PAT jumps of about one heartbeat).

## 2. Question A — no calibration (walk-up kiosk case)

| Method (unseen records) | SBP error | SBP MAE | DBP error | DBP MAE |
|---|---|---|---|---|
| Guess the average BP | 0.0 ± 22.3 | 18.5 | 0.0 ± 10.8 | 8.5 |
| Linear PAT model | 0.0 ± 22.2 | 18.2 | 0.0 ± 10.8 | 8.5 |
| 9 features, bagged trees (MATLAB) | 0.8 ± 16.6 | 12.4 | −0.6 ± 9.9 | 7.4 |

(Rows 1–2: 5-fold split by record. Row 3: one 80/20 split by record; its own "guess the
average" baseline had SBP MAE 17.2 and DBP MAE 9.3.)
Across all windows PAT and SBP were not related (r = +0.13). Adding PPG shape and heart
rate features helps, but the error stays far outside AAMI limits, and it is optimistic
because UCI records have no patient IDs, so one patient may be in both training and test.

## 3. Question B — one calibration per person (how the prototype is used)

Calibrate on each record's first 30 s window, then estimate every later window (1,682
records, 14,287 windows, up to 9 minutes after calibration). A beat-matching check, fixed
in advance, rejects PAT changes of more than 50 ms since calibration as measurement
errors (1.8 % of windows). It applies to every method alike, and a device can use it
without knowing the true BP.

| Method | SBP error | SBP MAE | ≤5/10/15 mmHg | DBP error | DBP MAE |
|---|---|---|---|---|---|
| Repeat the calibration value | 0.8 ± 8.9 | 5.3 | 67/86/93 % | 0.4 ± 5.1 | 2.8 |
| PAT, prototype slopes (−500 / −250) | 0.7 ± 9.4 | 6.5 | 51/82/92 % | 0.4 ± 5.3 | 3.5 |
| PAT, slope fitted on other records | 0.8 ± 8.6 | 5.3 | 67/87/93 % | 0.4 ± 5.0 | 2.8 |

Only the windows where SBP really changed by ≥ 10 mmHg (2,011 windows):

| Method | SBP MAE | DBP MAE |
|---|---|---|
| Repeat the calibration value | 19.1 | 8.4 |
| PAT, prototype slopes | **15.4** | **7.2** |
| PAT, fitted slopes | 17.6 | 7.8 |

- BP changed little within these short records (median |ΔSBP| 2.9 mmHg), so repeating the
  calibration value is hard to beat.
- PAT change vs SBP change: r = −0.26 (Spearman −0.24). The direction is right, but the
  relation is weak.
- Slopes fitted from the data: **SBP −193 mmHg/s, DBP −88 mmHg/s**, about 2.5× flatter
  than the prototype defaults. Steep slopes track real changes better but enlarge PAT noise
  when BP is steady; a flatter slope is safer overall.
- **Without the beat-matching check**, wrong-beat errors multiplied by the steep default
  slope give SBP 0.8 ± 26.0 mmHg. The check matters.

## 4. Question C — within one record, does PAT fall when SBP rises?

In the 515 records with ≥ 3 minutes of data and an SBP range ≥ 10 mmHg: median r(PAT, SBP)
= −0.28 (Spearman −0.27). The correlation was negative (the expected direction) in 74 % of
records and strong (r < −0.5) in 30 %.

---

## What this means for the prototype

1. **Keep per-person calibration.** A walk-up kiosk BP from PAT alone is not supported by
   this data.
2. **The default slopes (−500 / −250) are probably too steep.** They were **not changed**
   in `bp_core.py`: hospital PPG is not the MAX30102, and ICU patients are not healthy
   students. The right slopes for the prototype should come from its own data, e.g. an
   exercise test with a cuff (rest → exercise → recovery).
3. **Add a "PAT jump since calibration" check** to the prototype (proposed, not yet done).
   It currently rejects beats > 60 ms from the recording's median, but nothing compares
   PAT with the calibration recording.
4. **The prototype's own PAT is cleaner**: no monitor delay (~240 ms) and beat-to-beat SD
   2–3 ms at rest (Session 10), against a median of 7.6 ms per window here. This dataset
   is therefore a pessimistic test of the method on noisier data.

## Limitations

- ICU patients (medication, ventilation), not healthy people; records of at most 9
  minutes with small BP changes.
- No patient IDs: the no-calibration results are optimistic.
- Reference = invasive arterial pressure (usually radial), which differs from a brachial
  cuff reading.
- One pipeline, 30 s windows, one beat-matching threshold (chosen in advance, reported
  with and without).

## Reproduce

```
cd BP_Project
matlab -r "run('BP_dataset_v2.m'); exit"          (about 2 min; needs Part_1.mat)
matlab -r "run('BP_model_training_v2.m'); exit"
matlab -r "run(fullfile('analysis','dataset_timing_check.m')); exit"
python analysis/dataset_pat_eval.py
```
