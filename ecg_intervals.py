"""Optional offline interval arithmetic from explicitly reviewed wave boundaries.

This does NOT find P/QRS/T waves. It keeps manually annotated research intervals
separate from automatic results, and never changes the original acquisition.
"""
import argparse
import json
import math
from pathlib import Path

from ecg_features import feature


def reviewed_intervals(record, annotations):
    research = record.get("research") or {}
    if not research.get("quality", {}).get("engineering_checks_passed"):
        raise ValueError("Acquisition must pass engineering quality checks before interval annotation")
    if (annotations.get("measurement_id") != record.get("measurement_id") or
            not annotations.get("measurement_id")):
        raise ValueError("Annotations must identify this measurement")
    if annotations.get("reviewed") is not True or not annotations.get("reviewer_id"):
        raise ValueError("Explicit reviewed=true and reviewer_id are required")
    samples = [e for e in research["events"] if e["kind"] == "ECG"]
    fs = research["acquisition"]["nominal_sample_rate_hz"]
    if isinstance(fs, bool) or not isinstance(fs, (int, float)) or not math.isfinite(fs) or fs <= 0:
        raise ValueError("Invalid sample rate")
    results = []
    previous_r = -1
    beats = annotations.get("beats")
    if not isinstance(beats, list) or not beats:
        raise ValueError("Provide a nonempty list of reviewed beats")
    allowed = {"p_onset", "p_offset", "qrs_onset", "r_peak", "qrs_offset",
               "t_onset", "t_offset", "previous_r_peak"}
    for beat in beats:
        if not isinstance(beat, dict) or set(beat) - allowed:
            raise ValueError("Unknown annotation field")
        for index in beat.values():
            if type(index) is not int or not 0 <= index < len(samples):
                raise ValueError("Boundaries must be integer indices into received ECG samples")
        if not {"qrs_onset", "r_peak", "qrs_offset"} <= beat.keys():
            raise ValueError("QRS onset, R peak and QRS offset are required")
        q, r, s = (beat[k] for k in ("qrs_onset", "r_peak", "qrs_offset"))
        if not q <= r <= s or q == s or r <= previous_r:
            raise ValueError("Invalid QRS ordering or repeated/out-of-order beat")
        previous_r = r
        if ("p_onset" in beat) != ("p_offset" in beat):
            raise ValueError("Supply both P boundaries or neither")
        if "p_onset" in beat and not beat["p_onset"] < beat["p_offset"] <= q:
            raise ValueError("Invalid P boundary ordering")
        if "t_offset" in beat and beat["t_offset"] <= s:
            raise ValueError("T offset must follow QRS offset")
        if "t_onset" in beat and ("t_offset" not in beat or not s <= beat["t_onset"] < beat["t_offset"]):
            raise ValueError("Invalid T boundary ordering")
        if "previous_r_peak" in beat and beat["previous_r_peak"] >= q:
            raise ValueError("Previous R peak must precede QRS onset")
        ms = lambda distance: distance * 1000 / fs
        qt = ms(beat["t_offset"] - q) if "t_offset" in beat else None
        rr_s = (r - beat["previous_r_peak"]) / fs if "previous_r_peak" in beat else None
        values = {
            "p_duration_ms": ms(beat["p_offset"] - beat["p_onset"]) if "p_onset" in beat else None,
            "pr_interval_ms": ms(q - beat["p_onset"]) if "p_onset" in beat else None,
            "qrs_duration_ms": ms(s - q),
            "qt_ms": qt,
            "jt_ms": ms(beat["t_offset"] - s) if qt is not None else None,
            "t_duration_ms": ms(beat["t_offset"] - beat["t_onset"]) if "t_onset" in beat else None,
            "qtc_bazett_ms": qt / math.sqrt(rr_s) if qt is not None and rr_s else None,
            "qtc_fridericia_ms": qt / rr_s ** (1/3) if qt is not None and rr_s else None,
        }
        results.append({"boundaries": dict(beat), "features": {
            name: feature(value, "ms", "reviewed boundaries; nominal sample clock",
                          "Required reviewed boundaries absent" if value is None else None)
            for name, value in values.items()}})
    return {"measurement_id": record["measurement_id"], "reviewer_id": annotations["reviewer_id"],
            "algorithm_version": "reviewed-interval-arithmetic-1.0", "clinical_use_ready": False,
            "is_automatic_delineation": False, "lead_name": record.get("lead_name", "unknown"),
            "nominal_sample_rate_hz": fs, "nominal_sample_period_ms": 1000/fs,
            "limitations": ["Nominal sample clock; device timing and loss are unverified",
                            "Human-supplied boundaries are not independently validated",
                            "Single-channel intervals are not global 12-lead measurements",
                            "No normal/abnormal classification"], "beats": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("annotations", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = reviewed_intervals(json.loads(args.record.read_text(encoding="utf-8")),
                                json.loads(args.annotations.read_text(encoding="utf-8")))
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2, allow_nan=False)
        output.write("\n")
