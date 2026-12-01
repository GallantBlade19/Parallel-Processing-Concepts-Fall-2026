
import pandas as pd
import time
import csv
import os
import psutil
import threading

# -----------------------------
# Configuration
# -----------------------------
input_file = "mimic_style_synthetic_100k.csv"
output_file = "serial_string_sorted_100k.csv"

sorttimeTakenfile = "serial_string_cpu_sort_100k.csv"
TotaltimeTakenfile = "serial_string_cpu_total_100k.csv"
memoryUsedfile = "serial_string_mem_use_100k.csv"

sort_by = "medication"

# -----------------------------
# Memory monitoring
# -----------------------------
process = psutil.Process(os.getpid())
peak_rss = {"bytes": process.memory_info().rss}
stop_monitor = threading.Event()

def monitor_ram():
    while not stop_monitor.is_set():
        current = process.memory_info().rss
        peak_rss["bytes"] = max(peak_rss["bytes"], current)
        stop_monitor.wait(0.05)


def bytes_to_gib(num_bytes):
    return num_bytes / (1024 ** 3)
# -----------------------------
# Initialize measurements
# -----------------------------
total_time = None
total_execution = None
mem_baseline = None
df_mem_gib = None
success = False

file_size_gib = os.path.getsize(input_file) / (1024 ** 3)
mem_baseline = process.memory_info().rss / (1024 ** 3)

# Start memory monitor and total timer
monitor_thread = threading.Thread(target=monitor_ram)
monitor_thread.start()

execution_time_start = time.perf_counter()

try:
    print("Starting CPU sort")

    # Load dataset
    df = pd.read_csv(input_file)

    # Clean nulls and enforce matching data type
    df[sort_by] = df[sort_by].fillna("").astype(str)

    # DataFrame memory footprint
    df_mem_gib = df.memory_usage(deep=True).sum() / (1024 ** 3)

    print(f"Rows: {len(df):,}")
    print(f"Sort dtype: {df[sort_by].dtype}")
    print(f"CSV size: {file_size_gib:.4f} GiB")
    print(f"DataFrame size: {df_mem_gib:.4f} GiB")

    # Sort-only timer
    start_sort = time.perf_counter()

    df_sorted = df.sort_values(
        by=sort_by,
        ascending=True
    )

    end_sort = time.perf_counter()
    total_time = end_sort - start_sort

    print(f"CPU sort time: {total_time:.6f} seconds")

    # Write output
    df_sorted.to_csv(
        output_file,
        index=False,
        chunksize=100000
    )

    success = True

except Exception as e:
    print(f"CPU benchmark failed: {e}")

finally:
    # End total timer and memory monitoring
    total_execution = time.perf_counter() - execution_time_start

    stop_monitor.set()
    monitor_thread.join()

    peak_ram_gib = bytes_to_gib(peak_rss["bytes"])

    print(f"CPU total time: {total_execution:.6f} seconds")
    print(f"Peak process RAM: {peak_ram_gib:.4f} GiB")
    print(f"Successful run: {success}")

    # Save results
    with open(sorttimeTakenfile, "a", newline="") as file:
        csv.writer(file).writerow([total_time])

    with open(TotaltimeTakenfile, "a", newline="") as file:
        csv.writer(file).writerow([total_execution])

    with open(memoryUsedfile, "a", newline="") as file:
        csv.writer(file).writerow([
            success,
            file_size_gib,
            mem_baseline,
            df_mem_gib,
            peak_ram_gib
        ])
