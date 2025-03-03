import pandas as pd
import subprocess
import time
import os

pathwidth_df = pd.read_csv("pathwidths.csv")
treewidth_df = pd.read_csv("treewidths.csv")

SOLVER = "tldc"
base_directory_col = '/home/oguz/Desktop/'
base_directory_solvers = os.path.join('/home', 'oguz', 'Downloads')
csv_directory = './benchmark_data/'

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
        solver_dir = os.path.join(base_directory_solvers, SOLVER, 'undirected_singlethreaded')
        with open(filepath_actual, 'r') as input_file:
            output = subprocess.run(['./a.out', '-t', '1'], 
              timeout=300, 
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