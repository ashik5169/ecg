"""One-time BP calibration for a person.

1. Measure BP with a normal cuff monitor (e.g. 118/76).
2. Within a minute, record with:  python live_monitor.py --no-dashboard
3. Run:  python bp_calibrate.py --sys 118 --dia 76            (uses newest recording)
    or:  python bp_calibrate.py --sys 118 --dia 76 --csv recordings/rec_....csv

Later BP estimates for this person are relative to this point. Re-calibrate
for every new person and whenever the electrode/finger setup changes.
"""

import argparse
import glob
import os

import bp_core


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sys", type=float, required=True, help="cuff systolic mmHg")
    ap.add_argument("--dia", type=float, required=True, help="cuff diastolic mmHg")
    ap.add_argument("--csv", help="recording to use (default: newest in recordings/)")
    args = ap.parse_args()

    path = args.csv
    if not path:
        files = sorted(glob.glob(os.path.join(bp_core.HERE, "recordings", "rec_*.csv")))
        if not files:
            raise SystemExit("No recordings found. Run live_monitor.py first.")
        path = files[-1]

    res = bp_core.analyse(bp_core.load_recording(path))
    if res["pat_s"] is None:
        for w in res["warnings"]:
            print("!", w)
        raise SystemExit("PAT could not be measured in this recording - record again.")
    # The firmware is stored so later recordings made with the other firmware version
    # are corrected for its different sensor delay (bp_core.FIRMWARE_PAT_DELAY_S).
    cal = bp_core.save_calibration(res["pat_s"], args.sys, args.dia, firmware=res["firmware"])
    print(f"Calibrated from {os.path.basename(path)}: PAT {cal['pat0_s'] * 1000:.0f} ms "
          f"= {cal['sys0']:.0f}/{cal['dia0']:.0f} mmHg ({res['pat_beats']} beats, "
          f"firmware {cal['firmware']})")
    print(f"Saved {bp_core.CALIBRATION_FILE}")


if __name__ == "__main__":
    main()
