import csv
import os
import time

LOG_FILE = "flight_data_log.csv"

def init_logger():
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'w', newline='') as f:
            writer = csv.writer(f)
            # timestamp, raw_text, intent, confidence, status (Executed/Blocked)
            writer.writerow(["Timestamp", "Raw_Text", "Intent", "Confidence", "Status"])

def log_command(raw_text, intent, confidence, status):
    with open(LOG_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([time.time(), raw_text, intent, f"{confidence:.2f}", status])