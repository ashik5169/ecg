Project: AI-Based Smart Preventive Health Screening Kiosk

## Running the live ECG application

Install the Python dependency with `python -m pip install -r requirements.txt`.
Flash `arduinocodes/liveecg/liveecg.ino` for this application.

Windows: `python ecg_live.py --port COM4`

Raspberry Pi desktop (Python with Tk installed):
`python3 ecg_live.py --port /dev/ttyUSB0 --fullscreen`
Replace the port with the actual device; a stable `/dev/serial/by-id/` path is
preferable when available. The desktop user needs access to that serial device.
Escape exits fullscreen. Close the window to close the serial connection.

Results are saved beside the script in `results/`; override with
`--results-dir /path/to/results`. Each completed or failed attempt has a unique
JSON file with RR intervals, timestamps, outcome, and final BPM (null on failure).
An interrupted attempt closed before completion is not saved.

See [VERIFICATION.md](VERIFICATION.md) for inspection findings, remaining bugs,
verification limits, and the next Raspberry Pi/BP integration steps.



My part:

\- ECG

\- Blood Pressure



Current ECG hardware:

\- ESP32

\- AD8232

\- OUTPUT -> GPIO34

\- LO+ -> GPIO18

\- LO- -> GPIO19

\- Sampling: 250 Hz



Current ECG status:

\- Real-time filtering works

\- R-peak detection works

\- Adaptive threshold works

\- RR interval works

\- Moving average BPM works

\- Python live ECG graph works

\- Signal status works

\- 20-second measurement flow works

\- Final BPM is calculated from valid RR intervals



Serial formats:

ECG,<filtered\_value>,<average\_bpm>

BEAT,<rr\_ms>,<instant\_bpm>

STATUS,DISCONNECTED

STATUS,POOR\_SIGNAL,<value>



Python file:

ecg\_live.py



Next goals:

\- Save ECG result properly

\- Improve robustness

\- Prepare Raspberry Pi integration

\- Start Blood Pressure module

\- Later combine ECG + BP into final kiosk UI



Important:

\- Educational/non-diagnostic prototype

\- Do not claim medical-grade accuracy

