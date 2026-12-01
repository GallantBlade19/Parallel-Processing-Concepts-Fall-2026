
import os
import cudf
import cupy as cp
import time
import csv
import psutil
import threading
import rmm
from rmm.statistics import enable_statistics, get_statistics

# -----------------------------
# Configuration
# -----------------------------
input_file = "/home/daigl/MIMIC-IV GPU Research/mimic_style_synthetic_100k.csv"
output_file = "string_gpu_sorted_100k.csv"

sort_by = "medication"

sorttimeTakenfile = "string_gpu_sort_100k.csv"
TotaltimeTakenfile = "string_gpu_total_100k.csv"
memoryUsedfile = "string_gpu_mem_100k.csv"

# -----------------------------
# Configure RMM
# -----------------------------
rmm.reinitialize(pool_allocator=False)
enable_statistics()

# -----------------------------
# Host RAM monitoring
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
df_mem_gib = None
success = False

file_size_gib = os.path.getsize(input_file) / (1024 ** 3)
mem_baseline = process.memory_info().rss / (1024 ** 3)

monitor_thread = threading.Thread(target=monitor_ram)
monitor_thread.start()

execution_time_start = time.perf_counter()

try:
    print("Starting GPU sort")

    # Load dataset
    df = cudf.read_csv(input_file)

    # Clean nulls and enforce matching data type
    df[sort_by] = df[sort_by].fillna("").astype(str)

    # DataFrame memory footprint
    df_mem_gib = df.memory_usage(deep=True).sum() / (1024 ** 3)

    print(f"Rows: {len(df):,}")
    print(f"Sort dtype: {df[sort_by].dtype}")
    print(f"CSV size: {file_size_gib:.4f} GiB")
    print(f"DataFrame size: {df_mem_gib:.4f} GiB")

    # Synchronize before sorting
    cp.cuda.runtime.deviceSynchronize()

    # Sort-only timer
    start_sort = time.perf_counter()

    sorted_df = df.sort_values(
        by=sort_by,
        ascending=True
    )

    # Wait for GPU sorting to finish
    cp.cuda.runtime.deviceSynchronize()

    end_sort = time.perf_counter()
    total_time = end_sort - start_sort

    print(f"GPU sort time: {total_time:.6f} seconds")

    # Write output
    sorted_df.to_csv(
        output_file,
        index=False,
        chunksize=100000
    )

    # Ensure GPU work is finished before ending total timer
    cp.cuda.runtime.deviceSynchronize()

    success = True

except Exception as e:
    print(f"GPU benchmark failed: {e}")

finally:
    total_execution = time.perf_counter() - execution_time_start

    stop_monitor.set()
    monitor_thread.join()

    peak_ram_gib = peak_rss["bytes"] / (1024 ** 3)

    print(f"GPU total time: {total_execution:.6f} seconds")
    print(f"Peak process RAM: {peak_ram_gib:.4f} GiB")
    print(f"Successful run: {success}")

    # Retrieve RMM statistics
    print("\nRMM Memory Statistics:")
    stats = get_statistics()

    print("\nRMM Memory Statistics:")
    print(f"Peak RMM memory: {bytes_to_gib(stats.peak_bytes):.4f} GiB")
    print(f"Current RMM memory: {bytes_to_gib(stats.current_bytes):.4f} GiB")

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
            peak_ram_gib,
            bytes_to_gib(stats.peak_bytes),
            bytes_to_gib(stats.current_bytes)
        ])

import os
import cudf
import cupy as cp
import time
import csv
import psutil
import threading
import rmm
from rmm.statistics import enable_statistics, get_statistics

# -----------------------------
# Configuration
# -----------------------------
input_file = "/home/daigl/MIMIC-IV GPU Research/mimic_style_synthetic_100k.csv"
output_file = "string_gpu_sorted_100k.csv"

sort_by = "medication"

sorttimeTakenfile = "string_gpu_sort_100k.csv"
TotaltimeTakenfile = "string_gpu_total_100k.csv"
memoryUsedfile = "string_gpu_mem_100k.csv"

# -----------------------------
# Configure RMM
# -----------------------------
rmm.reinitialize(pool_allocator=False)
enable_statistics()

# -----------------------------
# Host RAM monitoring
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
df_mem_gib = None
success = False

file_size_gib = os.path.getsize(input_file) / (1024 ** 3)
mem_baseline = process.memory_info().rss / (1024 ** 3)

monitor_thread = threading.Thread(target=monitor_ram)
monitor_thread.start()

execution_time_start = time.perf_counter()

try:
    print("Starting GPU sort")

    # Load dataset
    df = cudf.read_csv(input_file)

    # Clean nulls and enforce matching data type
    df[sort_by] = df[sort_by].fillna("").astype(str)

    # DataFrame memory footprint
    df_mem_gib = df.memory_usage(deep=True).sum() / (1024 ** 3)

    print(f"Rows: {len(df):,}")
    print(f"Sort dtype: {df[sort_by].dtype}")
    print(f"CSV size: {file_size_gib:.4f} GiB")
    print(f"DataFrame size: {df_mem_gib:.4f} GiB")

    # Synchronize before sorting
    cp.cuda.runtime.deviceSynchronize()

    # Sort-only timer
    start_sort = time.perf_counter()

    sorted_df = df.sort_values(
        by=sort_by,
        ascending=True
    )

    # Wait for GPU sorting to finish
    cp.cuda.runtime.deviceSynchronize()

    end_sort = time.perf_counter()
    total_time = end_sort - start_sort

    print(f"GPU sort time: {total_time:.6f} seconds")

    # Write output
    sorted_df.to_csv(
        output_file,
        index=False,
        chunksize=100000
    )

    # Ensure GPU work is finished before ending total timer
    cp.cuda.runtime.deviceSynchronize()

    success = True

except Exception as e:
    print(f"GPU benchmark failed: {e}")

finally:
    total_execution = time.perf_counter() - execution_time_start

    stop_monitor.set()
    monitor_thread.join()

    peak_ram_gib = peak_rss["bytes"] / (1024 ** 3)

    print(f"GPU total time: {total_execution:.6f} seconds")
    print(f"Peak process RAM: {peak_ram_gib:.4f} GiB")
    print(f"Successful run: {success}")

    # Retrieve RMM statistics
    print("\nRMM Memory Statistics:")
    stats = get_statistics()

    print("\nRMM Memory Statistics:")
    print(f"Peak RMM memory: {bytes_to_gib(stats.peak_bytes):.4f} GiB")
    print(f"Current RMM memory: {bytes_to_gib(stats.current_bytes):.4f} GiB")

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
            peak_ram_gib,
            bytes_to_gib(stats.peak_bytes),
            bytes_to_gib(stats.current_bytes)
        ])
