import pandas as pd
import subprocess
import time
import os
import networkx as nx

solvers = {
    "dfs",#
    "cuts-dfs",#
    "dict-frontier",#
    "cuts-frontier",#
    "native",
    "graphillion",#
    "dp-on-td",#
}
pathwidth_df = pd.read_csv("pathwidths.csv")
treewidth_df = pd.read_csv("treewidths.csv")

SOLVER = "graphillion"
python_directory = '/home/oguz/miniforge3/envs/sage/bin/python'
base_directory = '/home/oguz/Desktop/'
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
        output = subprocess.run([python_directory, base_directory + 'path_counter/src/path_counter/main.py', '--solver', SOLVER, filepath_actual], 
              timeout=180, 
              capture_output=True, 
              text=True)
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

# with open('native-benchmark-instances.txt', 'r') as f:
#     filenames = f.read().splitlines()
# filenames = ["../path_counter/" + f for f in filenames]
    
# missing = [f for f in filenames if f not in pathwidth_df['filepath'][:33].values]
# if missing:
#     print("Missing files in pathwidth_df:")
#     for f in missing:
#         print(f)
# else:
#     print("All files are included in pathwidth_df")
# Parameters for random graphs
