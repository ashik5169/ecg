import serial
import time
import csv

# =========================
# SETTINGS
# =========================

PORT = "COM4"       # তোমার ESP32 COM port
BAUD = 115200
RECORD_SECONDS = 60

OUTPUT_FILE = "ecg_data_relaxed.csv"

# =========================
# CONNECT TO ESP32
# =========================

print("Connecting to ESP32...")

ser = serial.Serial(PORT, BAUD, timeout=1)

time.sleep(2)

# পুরনো serial data clear
ser.reset_input_buffer()

print("ESP32 connected.")
print("Get ready...")

time.sleep(3)

print("Recording ECG for 60 seconds...")
print("Stay relaxed and do not move.")

sample_count = 0

# =========================
# RECORD ECG
# =========================

with open(OUTPUT_FILE, "w", newline="") as file:

    writer = csv.writer(file)

    # CSV header
    writer.writerow(["time_ms", "ecg"])

    start_time = time.time()

    while time.time() - start_time < RECORD_SECONDS:

        try:

            line = ser.readline().decode("utf-8").strip()

            if "," not in line:
                continue

            parts = line.split(",")

            if len(parts) != 2:
                continue

            time_ms = int(parts[0])
            ecg = int(parts[1])

            writer.writerow([time_ms, ecg])

            sample_count += 1

        except (ValueError, UnicodeDecodeError):
            continue

ser.close()

print()
print("Recording finished!")
print("Total samples:", sample_count)
print("Saved as:", OUTPUT_FILE)

if sample_count > 14000:
    print("Sample count looks good.")
else:
    print("WARNING: Sample count is lower than expected.")