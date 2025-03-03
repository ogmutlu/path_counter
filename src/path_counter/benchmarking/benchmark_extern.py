import pandas as pd
import subprocess
import time
import os

"""
Benchmark External Solver

This script benchmarks an solver against the public and private instances of the challange.
It reads pathwidth data from CSV files, executes an external solver on each graph,
measures execution time, and records the results.
Input:
- pathwidths.csv: CSV file containing file paths and pathwidth values
- Instance .col files: The instances referenced in pathwidths.csv
Output:
- {SOLVER}_results.csv: CSV file with benchmarking results containing:
    - filepath: Path to the tested graph file
    - time: Execution time in seconds or 'timeout'/'error' if applicable
    - result: Output from the solver
    - pathwidth: Known pathwidth value from the input CSV
    
For each instance file path in pathwidth_df:
     - Skip if already processed
     - Run the solver with a 10-minute timeout
     - Record execution time and results
     - Handle timeouts and errors
     - Save results incrementally 
Note: The script can be resumed if interrupted
"""

pathwidth_df = pd.read_csv("pathwidths.csv")
#treewidth_df = pd.read_csv("treewidths.csv")

SOLVER = "tldc" # Name of the solver being benchmarked (e.g., 'tldc' or 'nstella')
base_directory_col = '/home/oguz/Desktop/' # Base directory for path_counter ('base_directory/path_counter/data' is where the instances are stored)
base_directory_solvers = os.path.join('/home', 'oguz', 'Downloads') # Base directory for the solver executables
solver_dir = os.path.join(base_directory_solvers, SOLVER, 'undirected_singlethreaded') # Directory containing the solver executable
csv_directory = './benchmark_data/' # Directory where results are stored

results = pd.read_csv(csv_directory + f'{SOLVER}_results.csv') if os.path.exists(csv_directory + f'{SOLVER}_results.csv') else pd.DataFrame()
print(results)

for filepath in pathwidth_df['filepath']:
    if os.path.exists(csv_directory + f'{SOLVER}_results.csv'):
        if filepath in results['filepath'].values:
            print(f"Skipping {filepath} - already tested")
            continue
    start_time = time.time()
    try:
        filepath_actual = filepath.replace("../", base_directory_col)
        with open(filepath_actual, 'r') as input_file:
            output = subprocess.run(['./a.out', '-t', '1'], 
              timeout=600, 
              capture_output=True, 
              text=True,
              stdin=input_file,
              cwd=solver_dir)
        print(f"Output for {filepath}:")
        print(output.stdout)
        elapsed_time = time.time() - start_time
        result = output.stdout.strip().split('\n')[-1:]
        results = pd.concat([results, pd.DataFrame([{'filepath': filepath, 'time': elapsed_time, 'result': result, 
                        'pathwidth': pathwidth_df[pathwidth_df['filepath'] == filepath]['pathwidth'].values[0],
                        #'treewidth': treewidth_df[treewidth_df['filepath'] == filepath]['treewidth'].values[0]
                        }])], ignore_index=True)
    except subprocess.TimeoutExpired:
        print(f"Timeout for {filepath}:")
        results = pd.concat([results, pd.DataFrame([{'filepath': filepath, 'time': 'timeout', 'result': None,
                        'pathwidth': pathwidth_df[pathwidth_df['filepath'] == filepath]['pathwidth'].values[0],
                        #'treewidth': treewidth_df[treewidth_df['filepath'] == filepath]['treewidth'].values[0]
                        }])], ignore_index=True)
    except Exception as e:
        print(f"Error for {filepath}:")
        print(e)
        results = pd.concat([results, pd.DataFrame([{'filepath': filepath, 'time': 'error', 'result': None,
                        'pathwidth': pathwidth_df[pathwidth_df['filepath'] == filepath]['pathwidth'].values[0],
                        #'treewidth': treewidth_df[treewidth_df['filepath'] == filepath]['treewidth'].values[0]
                        }])], ignore_index=True)
        
    results.to_csv(csv_directory + f'{SOLVER}_results.csv', index=False)