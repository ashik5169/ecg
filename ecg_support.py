"""Host-side utilities; the ESP32 wire format is unchanged."""
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


class SerialLines:
    """Preserve partial lines and bound work per Tk callback."""

    def __init__(self):
        self.pending = b""

    def read(self, port):
        self.pending += port.read(min(port.in_waiting, 4096))
        lines = self.pending.split(b"\n")
        self.pending = lines.pop()
        if len(self.pending) > 4096:
            self.pending = b""  # Recover from a corrupt, unterminated record.
        return lines


def save_result(directory, *, started_at, duration, rr_values, signal_status,
                final_bpm, outcome, research=None, session_id=None, subject_id=None,
                lead_name="unknown", electrode_placement="unknown"):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    measurement_id = uuid4().hex
    path = directory / (measurement_id + ".json")
    record = {
        "schema_version": 2,
        "measurement_id": measurement_id,
        "module": "ecg",
        "started_at": started_at,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": duration,
        "outcome": outcome,
        "signal_status": signal_status,
        "valid_beat_count": len(rr_values),
        "rr_intervals_ms": list(rr_values),
        "final_bpm": final_bpm,
        "session_id": session_id or uuid4().hex,
        "subject_id": subject_id,
        "lead_name": lead_name,
        "electrode_placement": electrode_placement,
        "clinical_use_ready": False,
        "legacy_result_note": "final_bpm retains original acceptance rules; use research quality flags before analysis.",
        "research": research,
    }
    payload = json.dumps(record, indent=2, allow_nan=False) + "\n"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(payload, encoding="utf-8")
    temporary.replace(path)
    return path
