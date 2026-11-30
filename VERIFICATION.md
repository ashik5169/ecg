# Inspection and verification — 2026-09-12

All 11 original files were inspected before implementation changes. Source files
were read in full; CSV rows were parsed; both MATLAB v5 files were read and their
compressed elements decompressed and inspected. MATLAB analyses were not rerun.
`inspection_hashes.json` records the original SHA-256 hashes. No Git repository
was present.

## Current implementation

- `arduinocodes/liveecg/liveecg.ino` is the firmware matching `ecg_live.py`.
  ESP32 GPIO34 reads AD8232; GPIO18/19 read lead-off; nominal sampling is 250 Hz.
  Serial is 115200 baud: `ECG,value,averageBPM`, `BEAT,RR_ms,instantBPM`,
  `STATUS,DISCONNECTED`, `STATUS,POOR_SIGNAL,value`.
- Start clears host measurement state; collect for 20 seconds; require good
  final signal and at least five valid RR intervals; calculate 60000 / mean RR.
  Accepted ranges remain 333–1500 ms and 40–180 instant BPM.
- `ecg_record.py` requires `recordingptom.ino` and its `time_ms,ecg` format.
  It cannot record the live firmware stream. Other sketches are historical;
  `secondtwoline` and `thirdrpeak` contain identical implementations.
- `ecg_data.csv`: 15,001 rows, timestamps in seconds, roughly 60 seconds,
  ADC range 0–2430. `ecg_data_relaxed.csv`: 15,753 rows, timestamps in ms,
  exactly 4 ms spacing, 63.008-second span, ADC range 918–4095.
  The latter includes ADC rail values; signal accuracy needs hardware review.
- MATLAB files contain recorded arrays, filtering/peak-analysis outputs and
  serialized MATLAB table state. No reproducible MATLAB source scripts exist.
- No BP driver, protocol specification, or kiosk launcher existed.

## Addressed in this increment

- Hard-coded live COM4 port: added `--port` while retaining COM4 as default.
- No saved result: unique JSON records for completed and failed attempts,
  including UTC timestamps, RR evidence, outcome, and nullable final BPM.
  Temporary-file rename avoids exposing half-written JSON; write errors appear
  in the UI. This is local storage, not a power-loss durability guarantee.
- Wall-clock countdown: now uses monotonic time.
- Partial serial lines: bounded byte reads preserve unfinished records.
- Unbounded serial drain: each GUI callback reads at most 4096 bytes.
- Stale good status: no ECG for over two seconds marks signal stale.
- USB read errors: fail an active measurement and disable restart until app
  restart. Non-finite ECG values are ignored. Start clears buffered input.
- Added optional fullscreen with Escape to leave fullscreen.

## Remaining bugs and limitations

1. Firmware refractory interval is strictly greater than 400 ms, so the stated
   180 BPM upper acceptance range is not fully detectable (ceiling below 150).
   Do not tune this without checking recorded signals and hardware behavior.
2. Firmware initializes its sample clock to zero before a one-second setup
   delay, causing catch-up sampling at startup. Similar catch-up follows stalls.
3. Firmware keeps average BPM after long intervals/poor signal; no beat-age
   timeout clears it. Python final BPM uses RR events, but the live label may
   still show an old average. Quality warmup is based on boot time, not lead
   reconnection time.
4. Final acceptance checks final signal state and total beat count, not signal
   continuity. A recovered signal can pass despite interruptions. First RR can
   straddle Start because firmware streams continuously. No protocol timestamp
   exists for assigning delayed packets precisely to measurement boundaries.
5. Recorder clears input before its three-second preparation delay, then drains
   that backlog during its 60-second recording. The 63.008-second saved span is
   consistent with this. Recorder also overwrites its fixed output filename and
   lacks guaranteed close on errors. It remains unchanged in this increment.
6. Serial open/start-reset errors are not presented in a recovery screen;
   automatic USB reconnection and responsive small-screen layout remain open.
7. Closing mid-measurement does not save an aborted attempt. Saved records have
   no patient/session association or BP result yet.

## Verification performed

`python -m unittest -v`: three tests pass, covering partial serial framing,
unique failed-result storage, and the real Python measurement callbacks with
mocked serial/Tk (75 BPM success, repeat measurement, stale-signal failure).
`python -m py_compile ecg_live.py ecg_record.py ecg_support.py`: passed.
Initial tests were blocked by sandbox temporary-directory permissions; rerun
outside the sandbox passed. No ESP32 compilation tool was available. Actual
serial transport, visual layout, electrodes, BP, and Raspberry Pi remain untested.

## Next integration step

Run the live firmware and Python app on the Pi desktop, verify full 20-second
cycles, unplug USB and electrodes, retry measurements, and check saved JSON.
Then obtain the BP module model, interface/voltage, and manufacturer protocol
before implementing its adapter. Keep BP transport separate from the existing
ESP32 ECG stream and join results through a kiosk session identifier. Desktop
autostart should follow successful manual runs on the actual Pi display.
