"""15-second hardware self-test for ESP32 + AD8232 + MAX30102.

Close the Arduino Serial Monitor / Serial Plotter first, then run:
    python hardware_check.py            (uses COM4)
    python hardware_check.py --port COM5
"""

import argparse
import os
import sys
import threading
import time

import numpy as np
import serial

import bp_core

# USB-to-serial chips used on ESP32 boards (USB vendor IDs). The user's board has a
# WCH CH9102. Used only to point at the likely ESP32 port in error messages.
ESP32_USB_VIDS = {0x1A86: "WCH CH9102/CH340", 0x10C4: "Silicon Labs CP210x",
                  0x0403: "FTDI", 0x303A: "Espressif USB"}


def list_serial_ports():
    """Serial ports the computer can see now: list of (name, description, likely_esp32)."""
    try:
        from serial.tools import list_ports
        found = list_ports.comports()
    except Exception:
        return []
    return [(p.device, p.description or "", p.vid in ESP32_USB_VIDS) for p in found]


def _port_missing(err):
    """True when the error means the port name does not exist (not that it is busy)."""
    text = str(err)
    return ("FileNotFoundError" in text or "cannot find the file" in text
            or "No such file" in text or "Errno 2" in text)


def open_port(port, baud, wait_s=5):
    """Open the serial port, giving up if Windows blocks (port held elsewhere)."""
    box = {}

    def worker():
        try:
            box["ser"] = serial.Serial(port, baud, timeout=0.5, write_timeout=1)
        except serial.SerialException as e:
            box["err"] = e

    th = threading.Thread(target=worker, daemon=True)
    th.start()
    th.join(wait_s)
    if "ser" in box:
        return box["ser"]
    err = box.get("err")
    print(f"Cannot open {port}: {err if err is not None else 'port is busy (open blocked)'}")

    if err is not None and _port_missing(err):
        # The port name does not exist on this computer: wrong COM number or ESP32 not seen.
        script = os.path.basename(sys.argv[0]) or "hardware_check.py"
        ports = list_serial_ports()
        if ports:
            print(f"-> {port} does not exist on this computer. Serial ports it can see now:")
            for name, desc, likely in ports:
                mark = "   <- probably the ESP32" if likely else ""
                print(f"     {name}   {desc}{mark}")
            best = next((n for n, _, likely in ports if likely), None)
            if best:
                print("   Run again with the ESP32's port:")
                print(f"     python {script} --port {best}")
            else:
                print("   None of these looks like the ESP32's USB chip (Bluetooth ports are not it).")
                print("   Unplug the ESP32 and run again: the port that disappears is the ESP32,")
                print(f"   then use  python {script} --port COMx  with that name.")
                print("   If no port belongs to the ESP32:")
                _print_usb_checks()
        else:
            print("-> The computer sees no serial port at all, so the ESP32 is not detected.")
            _print_usb_checks()
    else:
        print("-> Close the Arduino IDE Serial Monitor/Plotter (or the whole IDE) and any other")
        print("   Python window using the port, then run this again.")
    sys.exit(1)


def _print_usb_checks():
    print("   Checks: 1) the USB cable must be a data cable, not charge-only (try another one);")
    print("   2) try another USB socket; 3) in Device Manager, if the ESP32 shows as an unknown")
    print("   'USB Serial' device with a yellow mark, install the WCH CH9102/CH343 driver (CH343SER).")


def restart_esp32(ser, wait_s=1.5, attempts=3):
    """Restart the ESP32 (see _restart_once) and, if the firmware then reports
    '# MAX30102 NOT FOUND', try again up to `attempts` times.

    Measured on 2026-11-30: right after a restart the sensor was not found in 3 of 12
    tries, and was found on the next try every time (most likely the restart cut an I2C
    transfer and the bus needed a moment to clear). A real wiring fault fails every try,
    so it is still reported."""
    banner = []
    for _ in range(max(1, attempts)):
        banner = _restart_once(ser, wait_s)
        if not any("NOT FOUND" in l for l in banner):
            break
    return banner


def _restart_once(ser, wait_s=1.5):
    """Restart the ESP32 through the USB auto-reset line (RTS -> EN), like the
    Arduino IDE does before an upload, and return its start-up '#' messages.

    Opening the port does NOT restart this board. Without a restart, a MAX30102 that
    reset (e.g. after a wire was moved) stays in standby and the PPG freezes. After a
    restart the firmware sets the sensor up again and reports '# MAX30102 OK' or
    '# MAX30102 NOT FOUND'. DTR stays off so the ESP32 boots normally (not into
    upload mode)."""
    try:
        ser.dtr = False
        ser.rts = True           # EN low: ESP32 held in reset
        time.sleep(0.2)
        ser.rts = False          # EN high: ESP32 starts
    except (serial.SerialException, OSError):
        return []                # cannot drive the reset line; carry on without it
    buf = b""
    start = time.monotonic()
    while time.monotonic() - start < wait_s:
        n = ser.in_waiting
        if n:
            buf += ser.read(n)
        else:
            time.sleep(0.01)
    return [l.strip() for l in buf.decode(errors="replace").splitlines()
            if l.strip().startswith("#")]


def read_lines(port, baud, seconds):
    """Poll in_waiting instead of blocking readline(): the CH9102 USB driver can
    block forever on a read when no complete line arrives."""
    ser = open_port(port, baud)
    banner = restart_esp32(ser)
    buf = b""
    start = time.monotonic()
    try:
        while time.monotonic() - start < seconds:
            n = ser.in_waiting
            if n:
                buf += ser.read(n)
            else:
                time.sleep(0.01)
    finally:
        ser.close()
    printable = sum(32 <= c < 127 or c in (10, 13) for c in buf) / max(1, len(buf))
    if len(buf) > 500 and printable < 0.8:
        print(f"Received {len(buf)} bytes but they are unreadable at {baud} baud.")
        print("-> The ESP32 sketch uses another baud rate (try --baud 500000) or is a different")
        print("   program. Upload arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino (115200 baud).")
        sys.exit(1)
    return [(0.0, l) for l in banner] + \
        [(0.0, l.strip()) for l in buf.decode(errors="replace").splitlines()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="COM4")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--seconds", type=float, default=15)
    args = ap.parse_args()

    print(f"Reading {args.port} for {args.seconds:.0f} s - sit still, electrodes on, finger on sensor...")
    lines = read_lines(args.port, args.baud, args.seconds)
    if not lines:
        print("NO DATA. Wrong port/baud, ESP32 not running a sketch, or USB cable is charge-only.")
        return

    info = [l for _, l in lines if l.startswith("#")]
    for l in info:
        print("  ESP32 says:", l)

    rows = [l.split(",") for _, l in lines if l and l[0].isdigit()]
    five = [r for r in rows if len(r) == 5]
    six = [r for r in rows if len(r) == 6]
    single = [r for r in rows if len(r) == 1]
    leads_msgs = sum(1 for _, l in lines if "LEADS_OFF" in l or "DISCONNECTED" in l)
    print(f"Lines received: {len(lines)} ({len(lines) / args.seconds:.0f} per second)")

    if six and not five:
        print("FIRMWARE: old combined sketch (Time,ECG,IR,RED,SpO2,HR). It only runs at ~25 Hz.")
        print("-> Upload arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino")
    elif single or leads_msgs and not five:
        print("FIRMWARE: ECG-only sketch (arduinocodes/ecg/ecg.ino). MAX30102 is not being read.")
        print("-> Upload arduinocodes/ecg_ppg_bp/ecg_ppg_bp.ino for ECG + PPG.")
    if not five:
        if single:
            ecg = np.array([float(r[0]) for r in single])
            print(f"ECG ADC: min {ecg.min():.0f} max {ecg.max():.0f} std {ecg.std():.0f}")
        if leads_msgs:
            print(f"Leads-off messages: {leads_msgs} of {len(lines)} lines")
        return

    arr = np.array([[float(v) for v in r] for r in five])
    rec = {"t": (arr[:, 0] - arr[0, 0]) / 1000.0, "ecg": arr[:, 1], "ir": arr[:, 2],
           "red": arr[:, 3], "lo": arr[:, 4] > 0}
    rec["fs"] = bp_core.measure_fs(rec["t"])
    print(f"FIRMWARE: ecg_ppg_bp (new). Measured sampling rate: {rec['fs']:.0f} Hz")

    # ---------------- AD8232 ----------------
    print("\n--- AD8232 (ECG) ---")
    lo = 100 * rec["lo"].mean()
    ecg = rec["ecg"]
    sat = 100 * np.mean((ecg >= 4090) | (ecg <= 5))
    print(f"Leads off: {lo:.0f}% of samples   ADC min {ecg.min():.0f} max {ecg.max():.0f} "
          f"std {ecg.std():.0f}   saturated {sat:.0f}%")
    flips = np.flatnonzero(np.diff(rec["lo"].astype(int)))
    flip_hz = len(flips) / 2 / max(rec["t"][-1], 1e-9)
    if 10 < lo < 90 and 40 <= flip_hz <= 65:
        print(f"PROBLEM: lead-off flag flickers at ~{flip_hz:.0f} Hz = MAINS HUM swamping the AD8232.")
        print("  -> RL (right-leg, usually green) electrode must be stuck on skin - it cancels hum.")
        print("  -> Push the 3.5 mm cable fully into the AD8232 jack.")
        print("  -> Unplug the laptop charger (run on battery); keep away from mains cables/fans.")
        print("  -> Fresh gel electrodes on clean dry skin; wait 1 minute; twist the 3 leads together.")
    elif lo > 50:
        print("PROBLEM: AD8232 says electrodes are OFF (LO+/LO- high).")
        print("  -> Push the 3.5 mm electrode cable fully into the AD8232 jack (most common fault).")
        print("  -> Use fresh gel electrodes; RA=right chest/arm, LA=left, RL=right lower abdomen/leg.")
        print("  -> Check LO+ -> GPIO18 and LO- -> GPIO19 are not swapped with OUTPUT.")
    elif ecg.std() < 5:
        print("PROBLEM: ECG output is flat. AD8232 is probably not powered or SDN is pulled LOW.")
        print("  -> Measure 3.3 V between 3.3V and GND on the AD8232. Leave SDN unconnected.")
        print("  -> OUTPUT must go to GPIO34.")
    elif sat > 5:
        print("PROBLEM: ECG hits the ADC rail often - loose electrode, movement or mains noise.")
        print("  -> Sit still, keep cables away from the laptop charger, press electrodes firmly.")
    else:
        ecg_f, r = bp_core.detect_r_peaks(ecg, rec["fs"])
        rr = bp_core.clean_rr(r, rec["fs"])
        if len(rr) >= 3:
            print(f"OK: {len(r)} R peaks, heart rate {60 / rr.mean():.0f} BPM")
        else:
            print("ECG signal present but no regular heartbeat found - check electrode placement.")
    print("Note: the AD8232 on-board LED only blinks with a clean, strong ECG. A dark LED")
    print("with 'OK' above is not a fault; a dark LED with a flat signal means no power.")

    # ---------------- MAX30102 ----------------
    print("\n--- MAX30102 (PPG) ---")
    ir = rec["ir"]
    state, still = bp_core.ppg_sensor_state(ir, rec["fs"])
    if state == "missing":
        print("PROBLEM: no PPG data. Sensor not found - check SDA=GPIO21, SCL=GPIO22, VIN=3.3V, GND.")
        print("  -> Then restart the ESP32 (press EN, or unplug and replug the USB).")
        return
    print(f"IR level median {np.median(ir):.0f}  RED median {np.median(rec['red']):.0f}")
    if state == "frozen":
        print(f"PROBLEM: MAX30102 STOPPED - its value did not change for {still:.1f} s")
        print("  (a working sensor changes about 95 times a second, even with no finger).")
        print("  It usually happens after a sensor wire is moved: the sensor resets to standby")
        print("  (its LED goes dark) and the ESP32 keeps repeating the last value.")
        print("  -> Restart the ESP32: press its EN button, or unplug and replug the USB.")
        print("  -> Then run this check again. The MAX30102 LED should be on.")
        return
    if np.median(ir) < bp_core.FINGER_IR_MIN:
        print("PROBLEM: no finger detected. Rest a fingertip lightly on the sensor, cover it from light.")
        return
    ppg = bp_core.ppg_pulse_signal(ir, rec["fs"])
    _, pk = bp_core.detect_ppg_upstrokes(ppg, rec["fs"])
    prr = bp_core.clean_rr(pk, rec["fs"])
    print(f"OK: pulse rate {60 / prr.mean():.0f} BPM" if len(prr) >= 3
          else "Finger present but pulse not clear - press more lightly and keep still.")


if __name__ == "__main__":
    main()
