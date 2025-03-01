from path_counter.edge_orderer import PathDecompOrderer
import os
from path_counter.dp_solver import DPSolver
import timeout_decorator
from path_counter.instance import Instance  
from path_counter.frontier_solver import FrontierSolver
from path_counter.graphillion_solver import GraphillionSolver
import time
import random
from path_counter.simple_reducer import SimpleReducer
from path_counter.simple_reducer import SimpleWeightedReducer
import sys
import rustworkx as rx
import pandas as pd

save_filename = 'pathwidths.csv'
if os.path.exists(save_filename):
    sys.exit("File already exists.")

file_names_private = [f for f in os.listdir("../path_counter/data/undirected/private/") if f.endswith('.col')] 
file_names_public = [f for f in os.listdir("../path_counter/data/undirected/public/") if f.endswith('.col')]


test_files = [ "../path_counter/data/undirected/private/" + file_name for file_name in file_names_private] + [ "../path_counter/data/undirected/public/" + file_name for file_name in file_names_public]
reducer = SimpleWeightedReducer(FrontierSolver())

sorted_files = {}
excluded = ['../path_counter/data/undirected/public/matpower-case_ACTIVSg2000-901.col', '../path_counter/data/undirected/private/feature_test_handles_low_length_delta.col']
for file_path in test_files:
    try:
        @timeout_decorator.timeout(30)
        def process_instance(file_path):
            print(file_path)
            inst = Instance(file_path=file_path)
            reduced_inst = reducer.reduce(inst)
            return [
                PathDecompOrderer(algorithm='sage').sage_path_decomposition(G=reduced_inst.graph)[0],
                #DPSolver().get_treewidth(reduced_inst)
            ]
        try:
            if file_path not in excluded:
                sorted_files[file_path] = process_instance(file_path)
        except timeout_decorator.TimeoutError:
            print(f"Skipping {file_path} due to timeout (>30s)")
            continue

    except Exception as e:
        print(f"Skipping {file_path} due to error: {str(e)}")
        continue
sorted_files = {k: v for k, v in sorted(sorted_files.items(), key=lambda item: item[1][0])}

import csv
import pandas as pd

with open(save_filename, 'w', newline='') as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(['Filename', 'Pathwidth'])  # Write header
    
    for filepath, values in sorted_files.items():
        filename = filepath
        pathwidth = values[0]  # The first value is the pathwidth
        writer.writerow([filename, pathwidth])

print("Results have been written to ", save_filename)

