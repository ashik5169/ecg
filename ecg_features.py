"""Research features from the existing ESP32 stream, never clinical diagnoses.

Host receive times are not device acquisition times. RR events are threshold
crossings, not reviewed normal-to-normal intervals. See ECG_COMPARISON.md.
"""
from collections import Counter
import math
import statistics

ALGORITHM_VERSION = "ecg-research-1.0"
GAP_SECONDS = 0.5  # Engineering continuity check, not a medical threshold.


def feature(value, unit, method, reason=None):
    return {"value": value, "unit": unit, "method": method,
            "status": "research_only" if value is not None else "unavailable",
            "reason": reason, "clinically_validated": False}


def unavailable_clinical_features():
    fields = {}
    for name in ("p_duration_ms", "pr_interval_ms", "qrs_duration_ms", "qt_ms",
                 "qtc_bazett_ms", "qtc_fridericia_ms", "jt_ms", "t_duration_ms",
                 "atrial_rate_bpm"):
        fields[name] = feature(None, "bpm" if name == "atrial_rate_bpm" else "ms",
                               "not_implemented",
                               "Requires reliable P/QRS/T delineation and acquisition timing validation.")
    for name in ("p_axis_deg", "qrs_axis_deg", "t_axis_deg", "qrs_t_angle_deg"):
        fields[name] = feature(None, "degree", "not_supported",
                               "Requires multiple known ECG lead vectors; one channel is insufficient.")
    for name in ("p_amplitude_mv", "q_amplitude_mv", "r_amplitude_mv",
                 "s_amplitude_mv", "t_amplitude_mv", "st_level_mv"):
        fields[name] = feature(None, "mV", "not_supported",
                               "Unknown electrode-input voltage calibration and unvalidated waveform boundaries/filters.")
    for name in ("rhythm_diagnosis", "ectopic_beat_count", "ischemia_interpretation",
                 "conduction_interpretation", "hypertrophy_interpretation",
                 "pacemaker_detection"):
        fields[name] = feature(None, None, "not_implemented",
                               "No clinically validated detection or interpretation pipeline.")
    for name in ("sdnn_ms", "lf_power_ms2", "hf_power_ms2", "lf_hf_ratio"):
        fields[name] = feature(None, None, "not_implemented",
                               "Requires appropriate duration, normal-beat classification and validated HRV processing.")
    return fields


class MeasurementCapture:
    """Retain the full 20-second stream instead of only the 500 display points."""

    def __init__(self):
        self.events = []
        self.counts = Counter()
        self.segment = 0
        self.last_good = None
        self.last_arrival = None
        self.bad_signal = False
        self.first_beat = True

    def ingest(self, raw_line, elapsed):
        if not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("elapsed must be finite and nonnegative")
        if self.last_arrival is not None and elapsed < self.last_arrival:
            raise ValueError("receive timestamps must be nondecreasing")
        gap = self.last_arrival is not None and elapsed - self.last_arrival > GAP_SECONDS
        if gap:
            self.counts["host_receive_gaps"] += 1
            self.segment += 1
            self.first_beat = True
        self.last_arrival = elapsed
        event = {"received_elapsed_s": elapsed, "segment": self.segment}
        try:
            parts = raw_line.decode("utf-8").strip().split(",")
            if parts[0] in ("ECG", "BEAT") and len(parts) == 3:
                first, second = float(parts[1]), float(parts[2])
                if not all(math.isfinite(v) for v in (first, second)):
                    raise ValueError("non-finite")
                event["kind"] = parts[0]
                if parts[0] == "ECG":
                    event.update(filtered_adc_counts=first, firmware_average_bpm=second)
                    self.last_good = elapsed
                    self.bad_signal = False
                else:
                    valid = 333 <= first <= 1500 and 40 <= second <= 180
                    consistent = valid and abs(second - 60000 / first) <= 0.11
                    event.update(rr_ms=first, firmware_instant_bpm=second,
                                 accepted_by_legacy_flow=valid,
                                 bpm_consistent=consistent,
                                 boundary_interval=self.first_beat,
                                 signal_recent=(self.last_good is not None and
                                                elapsed - self.last_good <= GAP_SECONDS and
                                                not self.bad_signal))
                    self.first_beat = False
                    if not valid:
                        self.counts["rejected_beats"] += 1
                    if valid and not consistent:
                        self.counts["inconsistent_beats"] += 1
            elif parts == ["STATUS", "DISCONNECTED"]:
                event.update(kind="STATUS", status="DISCONNECTED")
            elif len(parts) == 3 and parts[:2] == ["STATUS", "POOR_SIGNAL"]:
                value = float(parts[2])
                if not math.isfinite(value):
                    raise ValueError("non-finite")
                event.update(kind="STATUS", status="POOR_SIGNAL", filtered_adc_counts=value)
            else:
                raise ValueError("unknown or malformed record")
        except (ValueError, UnicodeDecodeError):
            event.update(kind="INVALID", raw_hex=raw_line[:256].hex())
            self.counts["invalid_records"] += 1
            self.segment += 1
            self.first_beat = True
        if event["kind"] == "STATUS":
            self.counts[event["status"]] += 1
            if not self.bad_signal:
                self.segment += 1
            self.bad_signal = True
            self.first_beat = True
        self.events.append(event)

    def export(self, duration, outcome):
        good = [e for e in self.events if e["kind"] == "ECG"]
        samples = [e["filtered_adc_counts"] for e in good]
        beats = [e for e in self.events if e["kind"] == "BEAT"]
        rr = [e["rr_ms"] for e in beats if e["accepted_by_legacy_flow"]]
        flags = ["single_channel", "amplitude_uncalibrated", "device_timestamps_absent",
                 "firmware_detector_range_limited", "not_normal_to_normal_intervals",
                 "short_recording"]
        if self.counts["host_receive_gaps"]:
            flags.append("host_receive_gaps")
        if self.counts["DISCONNECTED"] or self.counts["POOR_SIGNAL"]:
            flags.append("signal_interrupted")
        if self.counts["invalid_records"]:
            flags.append("invalid_records")
        if self.counts["rejected_beats"] or self.counts["inconsistent_beats"]:
            flags.append("beat_records_rejected_or_inconsistent")
        if self.last_good is None or duration - self.last_good > GAP_SECONDS:
            flags.append("no_recent_waveform")
        # Count ratio is evidence, not an estimate of packet loss or medical SQI.
        ratio = len(samples) / (duration * 250) if duration > 0 else None
        if ratio is None or not 0.9 <= ratio <= 1.1:
            flags.append("sample_count_mismatch")
        blocked = outcome != "completed" or len(rr) < 5 or any(flag in flags for flag in (
            "host_receive_gaps", "signal_interrupted", "invalid_records",
            "beat_records_rejected_or_inconsistent", "no_recent_waveform", "sample_count_mismatch"))
        reason = "Failed acquisition/engineering quality checks; inspect evidence." if blocked else None
        stats = {}

        def add(name, value, unit, method):
            stats[name] = feature(None if blocked else value, unit, method, reason)

        if rr:
            mean = statistics.mean(rr)
            add("mean_rr_ms", mean, "ms", "arithmetic mean of legacy-accepted firmware RR")
            add("median_rr_ms", statistics.median(rr), "ms", "median firmware RR")
            add("min_rr_ms", min(rr), "ms", "minimum firmware RR")
            add("max_rr_ms", max(rr), "ms", "maximum firmware RR")
            add("heart_rate_bpm", 60000 / mean, "bpm", "60000 / mean RR")
            add("min_instant_rate_bpm", 60000 / max(rr), "bpm", "60000 / maximum RR")
            add("max_instant_rate_bpm", 60000 / min(rr), "bpm", "60000 / minimum RR")
        else:
            for name, unit in (("mean_rr_ms", "ms"), ("median_rr_ms", "ms"),
                               ("min_rr_ms", "ms"), ("max_rr_ms", "ms"),
                               ("heart_rate_bpm", "bpm"), ("min_instant_rate_bpm", "bpm"),
                               ("max_instant_rate_bpm", "bpm")):
                add(name, None, unit, "no accepted RR")
        sd = statistics.stdev(rr) if len(rr) > 1 else None
        add("sdrr_ms", sd, "ms", "sample SD of accepted RR; not SDNN")
        add("rr_cv_percent", 100 * sd / statistics.mean(rr) if sd is not None else None,
            "%", "100 * sample SD(RR) / mean(RR)")
        differences = []
        for a, b in zip(beats, beats[1:]):
            if (a["segment"] == b["segment"] and all(
                    e["accepted_by_legacy_flow"] and e["bpm_consistent"] and
                    e["signal_recent"] and not e["boundary_interval"] for e in (a, b))):
                differences.append(b["rr_ms"] - a["rr_ms"])
        add("rr_rmssd_ms", math.sqrt(statistics.mean(d*d for d in differences)) if differences else None,
            "ms", "successive RR differences within observed segments; not validated NN-HRV")
        add("prr50_percent", 100 * sum(abs(d) > 50 for d in differences) / len(differences) if differences else None,
            "%", "successive RR differences >50 ms / eligible pairs; not pNN50")
        for name in ("rr_rmssd_ms", "prr50_percent"):
            if not differences and not blocked:
                stats[name]["reason"] = "No eligible consecutive RR pairs."
        return {
            "algorithm_version": ALGORITHM_VERSION,
            "intended_use": "research_features_only",
            "clinical_use_ready": False,
            "quality": {"flags": flags, "engineering_checks_passed": not blocked,
                        "counts": dict(self.counts), "received_good_samples": len(samples),
                        "received_beat_events": len(beats), "eligible_rr_pairs": len(differences),
                        "good_sample_count_ratio_to_nominal": ratio,
                        "ratio_is_packet_loss_estimate": False,
                        "medical_signal_quality_score": None},
            "features": stats,
            "waveform_summary": {
                "unit": "filtered_adc_counts", "sample_count": len(samples),
                "minimum": min(samples) if samples else None,
                "maximum": max(samples) if samples else None,
                "peak_to_peak": max(samples) - min(samples) if samples else None,
                "mean": statistics.mean(samples) if samples else None,
                "standard_deviation": statistics.pstdev(samples) if samples else None,
                "is_electrode_voltage": False},
            "clinical_features": unavailable_clinical_features(),
            "acquisition": {
                "nominal_sample_rate_hz": 250, "device_timestamps_available": False,
                "time_basis": "host_monotonic_receive_elapsed_seconds",
                "timing_note": "USB/Tk batching; do not use receive times for wave intervals or pulse transit time.",
                "amplitude_unit": "filtered_adc_counts", "electrode_mv_per_count": None,
                "raw_adc_available": False, "lead_count": 1,
                "digital_filter": {"high_pass_alpha": 0.9876, "low_pass_alpha": 0.501},
                "firmware_reference": "arduinocodes/liveecg/liveecg.ino",
                "firmware_reference_is_verified_device_version": False,
                "adc_bits": 12, "baud": 115200},
            "events": list(self.events),
        }
