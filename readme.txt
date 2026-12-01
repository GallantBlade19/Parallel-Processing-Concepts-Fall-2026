# GPU-Accelerated Optimization for Large-Scale Clinical Data Analysis

## Overview

This project is part of undergraduate research at Middle Tennessee State University (MTSU). The purpose of this research is to compare the performance of serial CPU sorting, multiprocessing CPU sorting, and GPU sorting when working with large-scale clinical data.

The datasets being used are synthetic datasets based on the structure of MIMIC-IV. Each method of sorting is tested across multiple dataset sizes and data types to determine how they affect sort time, total execution time, and memory usage.

## Sorting Implementations

### Serial CPU

The serial CPU version reads the entire dataset into a pandas dataframe, cleans the data, sorts it using `.sort_values()`, and writes the sorted dataframe to an output csv file. This version is used as the baseline when comparing the performance of the two parallelized versions.

### Multiprocessing CPU

The multiprocessing CPU version splits the dataset into chunks and distributes the chunks amongst multiple worker processes. Each worker independently reads, cleans, and sorts its respective chunk before writing it to a temporary csv file. Once all workers have finished, the temporary files are merged serially using `heapq.merge()` to create a single sorted output file.

The number of workers and the target chunk size can be adjusted within the program.

### GPU

The GPU version uses RAPIDS cuDF rather than pandas, allowing for the reading, manipulation, and sorting of the dataframe using the GPU. CuPy is used to synchronize the GPU before and after sorting to ensure accurate time measurements. RAPIDS Memory Manager (RMM) is used to track GPU memory allocations throughout the execution of the program.

## Datasets

The following dataset sizes are used throughout the research:

- 100,000 rows
- 500,000 rows
- 1 million rows
- 5 million rows
- 10 million rows
- 30 million rows

Each dataset is sorted by three different columns representing three different data types:

| Data Type | Column | Dataset Description |
|---|---|---|
| Integer | `anchor_age` | Patient age |
| Float | `lab_value` | Laboratory measurement |
| String | `medication` | Medication name |

All datasets contain synthetic data and do not contain actual patient information.

## Requirements

### CPU Requirements

- Python 3
- pandas
- psutil

The required external libraries can be installed using:

`pip install pandas psutil`

The CPU versions also make use of several libraries included with Python, such as multiprocessing, heapq, threading, tempfile, csv, os, io, math, and time.

### GPU Requirements

- NVIDIA CUDA-compatible GPU
- Python 3
- RAPIDS cuDF
- CuPy
- RAPIDS Memory Manager (RMM)
- psutil
- Compatible NVIDIA drivers and CUDA environment

For Windows users, the GPU programs are intended to be run through WSL2 (Windows Subsystem for Linux). VS Code with the WSL extension can be used to access and run the programs.

Installation instructions for RAPIDS can be found at:

https://docs.rapids.ai/install/

## Running the Programs

Before running any of the programs, the configuration section at the beginning of the program should be adjusted to match the dataset being used.

The following variables should be checked:

- `input_file`: Path to the input dataset.
- `output_file`: Name of the sorted output file.
- `sort_by`: Column of the dataset being sorted.
- `sorttimeTakenfile`: File in which sorting times are recorded.
- `TotaltimeTakenfile`: File in which total execution times are recorded.
- `memoryUsedfile`: File in which memory measurements are recorded.

Make sure to use the corresponding integer, float, or string version of the program, as the data cleaning and merging operations differ depending on the data type being sorted.

For the multiprocessing version, the following variables can also be adjusted:

- `NUM_WORKERS`: Number of worker processes being used.
- `TARGET_CHUNK_MB`: Target size of each chunk in MiB.

Once the configuration has been adjusted, the program can be run using:

`python filename.py`

Replace `filename.py` with the name of the program being tested.

## Measurements

Each program records measurements in separate csv files. Measurements are appended to these files, allowing for multiple trials to be run without overwriting previous results.

### Serial CPU Measurements

- Sort time
- Total execution time
- Input file size
- Dataframe memory usage
- Baseline process RAM
- Peak process RAM
- Successful execution

### Multiprocessing CPU Measurements

- Wall-clock span between the first worker beginning its sort and the last worker finishing its sort
- Combined individual worker sort times
- Total time spent in the parallel portion of the program
- Merge time
- Total execution time
- Input file size
- Baseline process RAM
- Combined peak process RAM
- Number of workers and target chunk size
- Successful execution

### GPU Measurements

- Sort time
- Total execution time
- Input file size
- Dataframe memory usage
- Baseline process RAM
- Peak process RAM
- Peak RMM memory allocations
- Current RMM memory allocations
- Successful execution

All time measurements are recorded in seconds, and all memory measurements are recorded in GiB unless otherwise specified.

## Results

The results of this research show that GPU sorting provides the greatest speedup when working with larger datasets. While the multiprocessing CPU version did not provide nearly as much of a speedup in total execution time, it did provide benefits in terms of memory usage when working with the largest datasets.

The results also demonstrate the importance of taking into account the overhead associated with parallelization, including memory allocation, data movement, reading and writing files, and merging the results of parallel work.

## Future Work

- Further optimization of the multiprocessing and merging processes.
- Testing with different numbers of workers and chunk sizes.
- Testing using actual MIMIC-IV datasets.
- Further investigation into GPU memory usage and hardware limitations.
- Exploration of additional methods of parallelization.

## Author

JP Daigle

Middle Tennessee State University

Department of Computer Science
