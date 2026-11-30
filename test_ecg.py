import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from ecg_support import SerialLines, save_result


class ECGTests(unittest.TestCase):
    def test_fragmented_serial_records(self):
        reader = SerialLines()
        port = MagicMock(in_waiting=100)
        port.read.side_effect = [b"ECG,12", b",75\nBEAT,800,75\n"]
        self.assertEqual(reader.read(port), [])
        self.assertEqual(reader.read(port), [b"ECG,12,75", b"BEAT,800,75"])

    def test_results_are_unique_and_include_failed_attempts(self):
        with tempfile.TemporaryDirectory() as directory:
            kwargs = dict(started_at="2026-09-12T00:00:00+00:00", duration=20,
                          rr_values=[], signal_status="Poor", final_bpm=None,
                          outcome="signal_failed")
            first = save_result(directory, **kwargs)
            second = save_result(directory, **kwargs)
            self.assertNotEqual(first, second)
            self.assertIsNone(json.loads(first.read_text())["final_bpm"])
            self.assertEqual(len(list(Path(directory).glob("*.json"))), 2)

    def test_measurement_flow_and_stale_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            serial = MagicMock()
            serial.SerialException = OSError
            serial.Serial.return_value.read.return_value = b""
            serial.Serial.return_value.in_waiting = 0
            with patch.dict(sys.modules, {"serial": serial, "tkinter": MagicMock()}), \
                    patch.object(sys, "argv", ["ecg_live.py", "--results-dir", directory]), \
                    patch("time.sleep"), patch("time.monotonic", return_value=100):
                app = runpy.run_path("ecg_live.py")
                state = app["update"].__globals__
                app["start_measurement"]()
                serial.Serial.return_value.read.return_value = (
                    b"ECG,10,75\n" + b"BEAT,800,75\n" * 5)
                app["update"]()
                self.assertEqual(len(state["rr_values"]), 5)
                app["finish_measurement"]()
                result = json.loads(next(Path(directory).glob("*.json")).read_text())
                self.assertEqual(result["final_bpm"], 75)
                app["start_measurement"]()
                app["update"]()
                serial.Serial.return_value.read.return_value = b""
                with patch("time.monotonic", return_value=121):
                    app["update"]()
                results = [json.loads(p.read_text()) for p in Path(directory).glob("*.json")]
                self.assertTrue(any(r["outcome"] == "signal_failed" for r in results))
                self.assertFalse(state["measuring"])


if __name__ == "__main__":
    unittest.main()
