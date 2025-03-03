import pandas as pd
import subprocess
import time
import os

"""
Benchmark Internal Solvers
This script benchmarks various internal solvers against the public and private instances of the challenge.
It reads pathwidth data from CSV file, executes different Python-based solvers on each graph, (also the C-based 
Native Simpath solver through cython interface), measures execution time (total and without preprocessing),
and records the results.
Input:
- pathwidths.csv: CSV file containing file paths and pathwidth values
- Instance files: The graph instances referenced in pathwidths.csv
Output:
- {SOLVER}_results.csv: CSV file with benchmarking results containing:
    - filepath: Path to the tested graph file
    - time: Total execution time in seconds or 'timeout'/'error' if applicable
    - time_wout_prep: Execution time excluding preprocessing time
    - result: Output from the solver
    - pathwidth: Known pathwidth value from the input CSV

For each instance file path in pathwidth_df:
    - Skip if already processed
    - Run the selected solver with a 10-minute timeout
    - Record total execution time and time without preprocessing
    - Extract results using markers in the output
    - Handle timeouts and errors
    - Save results incrementally
Note: The script can be resumed if interrupted
"""

pathwidth_df = pd.read_csv("pathwidths.csv")
#treewidth_df = pd.read_csv("treewidths.csv")

SOLVER = "array-frontier" # see avalilable solver names in main.py
python_directory = '/home/oguz/miniforge3/envs/sage/bin/python'
base_directory = '/home/oguz/Desktop/' # Base directory for path_counter
csv_directory = './benchmark_data/'

results = pd.read_csv(csv_directory + f'{SOLVER}_results.csv') if os.path.exists(csv_directory + f'{SOLVER}_results.csv') else pd.DataFrame()

for filepath in pathwidth_df['filepath']:
    if os.path.exists(csv_directory + f'{SOLVER}_results.csv'):
        if filepath in results['filepath'].values:
            print(f"Skipping {filepath} - already tested")
            continue
    start_time = time.time()
    try:
        filepath_actual = filepath.replace("../", base_directory)
        output = subprocess.run(
            [python_directory, base_directory + 'path_counter/src/path_counter/main.py', '--solver', SOLVER, filepath_actual],
            timeout=100,
            capture_output=True,
            text=True,
            env=dict(os.environ, OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', NUMEXPR_NUM_THREADS='1')
        )
        print(f"Output for {filepath}:")
        print(output.stdout)
        finish_time = time.time()
        elapsed_time = finish_time - start_time

        result, prepocessing_time_point = None, None
        # Extract result using the marker
        for line in reversed(output.stdout.strip().split('\n')):
            if line.startswith("RESULT_MARKER:"):
                result = line.replace("RESULT_MARKER:", "")
            elif line.startswith("PREPROCESSING_TIME_MARKER:"):
                prepocessing_time_point = line.replace("PREPROCESSING_TIME_MARKER:", "")
            if result is not None and prepocessing_time_point is not None:
                break
        if result is None:
            raise Exception("No result found.")
        if prepocessing_time_point is None:
            prepocessing_time_point = start_time
 
        time_wout_prep = finish_time - float(prepocessing_time_point) 

        results = pd.concat([results, pd.DataFrame([{'filepath': filepath, 'time': elapsed_time, 
                        'time_wout_prep': time_wout_prep, 'result': result, 
                        'pathwidth': pathwidth_df[pathwidth_df['filepath'] == filepath]['pathwidth'].values[0],
                        #'treewidth': treewidth_df[treewidth_df['filepath'] == filepath]['treewidth'].values[0]
                        }])], ignore_index=True)
    except subprocess.TimeoutExpired:
        print(f"Timeout for {filepath}:")
        results = pd.concat([results, pd.DataFrame([{'filepath': filepath, 'time': 'timeout', 
                        'time_wout_prep': 'timeout', 'result': None,
                        'pathwidth': pathwidth_df[pathwidth_df['filepath'] == filepath]['pathwidth'].values[0],
                        #'treewidth': treewidth_df[treewidth_df['filepath'] == filepath]['treewidth'].values[0]
                        }])], ignore_index=True)
    except Exception as e:
        print(f"Error for {filepath}:")
        print(e)
        results = pd.concat([results, pd.DataFrame([{'filepath': filepath, 'time': 'error', 
                        'time_wout_prep': 'error', 'result': None,
                        'pathwidth': pathwidth_df[pathwidth_df['filepath'] == filepath]['pathwidth'].values[0],
                        #'treewidth': treewidth_df[treewidth_df['filepath'] == filepath]['treewidth'].values[0]
                        }])], ignore_index=True)
        
    results.to_csv(csv_directory + f'{SOLVER}_results.csv', index=False)
