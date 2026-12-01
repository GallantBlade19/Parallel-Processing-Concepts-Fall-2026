import csv
import heapq
import io
import math
import multiprocessing as mp
import os
import tempfile
import threading
import time
import pandas as pd
import psutil

input_file = "mimic_style_synthetic_10m.csv"
output_file = "multiprocess_float_sorted_10m.csv"
sorttimeTakenfile = "multiprocess_float_pure_sort_10m.csv"
TotaltimeTakenfile = "multiprocess_float_total_10m.csv"
memoryUsedfile = "multiprocess_float_mem_10m.csv"

sort_by = "lab_value"
NUM_WORKERS = 8
TARGET_CHUNK_MB = 128  # Keeps RAM bounded regardless of worker count


def bytes_to_gib(num_bytes):
    return num_bytes / (1024**3)


def monitor_memory(stop_event, peak_memory):
    parent = psutil.Process(os.getpid())
    while not stop_event.is_set():
        try:
            processes = [parent] + parent.children(recursive=True)
            total_memory = 0
            for process in processes:
                try:
                    total_memory += process.memory_info().rss
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            peak_memory[0] = max(peak_memory[0], total_memory)
        except psutil.NoSuchProcess:
            pass
        stop_event.wait(0.05)


# ==========================================
# BYTE SPLITTER
# ==========================================
def get_safe_byte_chunks(file_path, num_workers, target_chunk_mb=128):
    file_size = os.path.getsize(file_path)
    if file_size == 0:
        return [], []

    with open(file_path, "rb") as f:
        header_bytes = f.readline()
        if not header_bytes:
            return [], []

        header_line = header_bytes.decode("utf-8").strip()
        columns = next(csv.reader([header_line]))
        data_start = f.tell()

        if data_start >= file_size:
            return columns, []

        data_bytes = file_size - data_start
        target_bytes = target_chunk_mb * 1024 * 1024
        num_chunks = max(num_workers, math.ceil(data_bytes / target_bytes))
        step_size = max(1, data_bytes // num_chunks)

        ranges = []
        current_start = data_start

        while current_start < file_size:
            target_end = current_start + step_size
            if target_end >= file_size:
                end_byte = file_size
            else:
                f.seek(target_end)
                f.readline()
                end_byte = f.tell()

            if end_byte > current_start:
                ranges.append((current_start, end_byte))
            current_start = end_byte

    return columns, ranges


# ==========================================
# WORKER
# ==========================================
def sort_byte_slice(args):
    file_path, start_byte, end_byte, columns, sort_column, out_path = args

    # --- A. READ PHASE (Not included in sort_time) ---
    with open(file_path, "rb") as f:
        f.seek(start_byte)
        raw_bytes = f.read(end_byte - start_byte)

    df = pd.read_csv(io.BytesIO(raw_bytes), names=columns, header=None)
    del raw_bytes
    df[sort_column] = df[sort_column].fillna(-1.0).astype("float64")

    # --- B. PURE SORT PHASE (Measured) ---
    t_sort_start = time.perf_counter()
    df.sort_values(by=sort_column, ascending=True, inplace=True)
    t_sort_end = time.perf_counter()

    pure_sort_seconds = t_sort_end - t_sort_start

    # --- C. WRITE PHASE (Not included in sort_time) ---
    df.to_csv(out_path, index=False)

    return out_path, t_sort_start, t_sort_end, pure_sort_seconds


# ==========================================
# 3. STREAMING MERGE HELPER
# ==========================================
def stream_sorted_csv(file_path, sort_index):
    with open(file_path, "r", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader, None)
        for row in reader:
            yield (float(row[sort_index]), row)


# ==========================================
# MAIN PROGRAM
# ==========================================
def main():
    start_total = time.perf_counter()
    file_size_gib = bytes_to_gib(os.path.getsize(input_file))
    mem_baseline = bytes_to_gib(psutil.Process(os.getpid()).memory_info().rss)

    stop_event = threading.Event()
    peak_memory = [psutil.Process(os.getpid()).memory_info().rss]
    monitor_thread = threading.Thread(
        target=monitor_memory, args=(stop_event, peak_memory)
    )
    monitor_thread.start()

    sort_interval_span = None
    total_cpu_sort_time = None
    merge_time = None
    success = False
    total_parallel_time = None

    try:
        columns, byte_ranges = get_safe_byte_chunks(
            input_file, NUM_WORKERS, TARGET_CHUNK_MB
        )
        sort_index = columns.index(sort_by)
        print(f"Workers: {NUM_WORKERS} | Chunks created: {len(byte_ranges)}")

        with tempfile.TemporaryDirectory() as temp_dir:
            worker_args = [
                (
                    input_file,
                    start,
                    end,
                    columns,
                    sort_by,
                    os.path.join(temp_dir, f"sorted_part_{i}.csv"),
                )
                for i, (start, end) in enumerate(byte_ranges)
            ]

            # Run workers
            start_parallel = time.perf_counter()

            with mp.Pool(processes=NUM_WORKERS) as pool:
                results = pool.map(sort_byte_slice, worker_args)

            end_parallel = time.perf_counter()

            # Unpack results and compute pure sort metrics
            sorted_files = [r[0] for r in results]
            sort_starts = [r[1] for r in results]
            sort_ends = [r[2] for r in results]
            worker_durations = [r[3] for r in results]

            # Wall-clock span from earliest sort start to latest sort finish
            sort_interval_span = max(sort_ends) - min(sort_starts)
            # Sum of pure CPU sort seconds across all workers
            total_cpu_sort_time = sum(worker_durations)

            total_parallel_time = end_parallel - start_parallel

            # Global merge
            start_merge = time.perf_counter()
            iterators = [
                stream_sorted_csv(path, sort_index) for path in sorted_files
            ]
            merged = heapq.merge(*iterators, key=lambda item: item[0])

            with open(output_file, "w", newline="", encoding="utf-8") as out:
                writer = csv.writer(out)
                writer.writerow(columns)
                writer.writerows(row for _, row in merged)

            merge_time = time.perf_counter() - start_merge

        success = True

    except Exception as e:
        print(f"Benchmark failed: {e}")

    finally:
        stop_event.set()
        monitor_thread.join()

    total_execution = time.perf_counter() - start_total
    peak_ram_gib = bytes_to_gib(peak_memory[0])

    print("\n========== RESULTS ==========")
    print(f"Workers:               {NUM_WORKERS}")
    print(f"Sort_interval Span (Total time of all workers, not just sort): {sort_interval_span:.6f} seconds")
    print(f"Pure Sort Time (CPU Sum):   {total_cpu_sort_time:.6f} seconds")
    print(f"Total Time in parallel:   {total_parallel_time:.6f} seconds")
    print(f"Merge Time:            {merge_time:.6f} seconds")
    print(f"Total Execution:       {total_execution:.6f} seconds")
    print(f"Peak Process RAM:      {peak_ram_gib:.4f} GiB")

    # Save benchmark logs
    with open(sorttimeTakenfile, "a", newline="") as file:
        csv.writer(file).writerow([
            success,
            NUM_WORKERS,
            TARGET_CHUNK_MB,
            sort_interval_span,
            total_cpu_sort_time,
        ])

    with open(TotaltimeTakenfile, "a", newline="") as file:
        csv.writer(file).writerow([
            success,
            NUM_WORKERS,
            TARGET_CHUNK_MB,
            total_parallel_time,
            merge_time,
            total_execution,
        ])

    with open(memoryUsedfile, "a", newline="") as file:
        csv.writer(file).writerow([
            success,
            NUM_WORKERS,
            TARGET_CHUNK_MB,
            file_size_gib,
            mem_baseline,
            peak_ram_gib,
        ])


if __name__ == "__main__":
    mp.freeze_support()
    main()
