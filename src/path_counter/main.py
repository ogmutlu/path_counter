import time 
start_time = time.time()

import rustworkx as rx
import argparse

from path_counter.instance import Instance
from path_counter.dfs_rx import DFSSolver
from path_counter.graphillion_solver import GraphillionSolver
from path_counter.native.frontier import NativeFrontierSolver
from path_counter.simple_reducer import SimpleReducer, SimpleWeightedReducer
from path_counter.frontier_solver import FrontierSolver
from path_counter.cut_reducer import CutReducer
from path_counter.dp_solver import DPSolver
from path_counter.node_dp_solver import NodeDPSolver

imports_time_point = time.time()

help_str = """choose solver to use:
dfs - Naive depth-first-search solver
cuts-dfs - Prepend cut reducer to dfs solver
frontier - Python implementation of frontier search
dict-frontier - Python implementation of SimPath / frontier search using dicts for state management
array-frontier - Python implementation of SimPath / frontier search using arrays for state management
cuts-frontier - Prepend cut reducer to frontier solver
native - Native C implementation of SimPath
graphillion - Graphillion library solver
dp-on-td - Python implementation of a dynamic programming solver using tree decompositions
node-dp - Python implementation of a dynamic programming solver using tree decompositions based on nodes
"""

def main():

    solvers = {
        "dfs": SimpleWeightedReducer(DFSSolver()),
        "cuts-dfs": SimpleWeightedReducer(CutReducer(DFSSolver())),
        "frontier": SimpleWeightedReducer(FrontierSolver()),
        "dict-frontier": SimpleWeightedReducer(FrontierSolver(optimized="dict")),
        "array-frontier": SimpleWeightedReducer(FrontierSolver(optimized="array")),
        "cuts-frontier": SimpleWeightedReducer(CutReducer(FrontierSolver())),
        "native": SimpleWeightedReducer(NativeFrontierSolver()),
        "graphillion": GraphillionSolver(),
        "dp-on-td": SimpleWeightedReducer(DPSolver()),
        "node-dp": SimpleReducer(NodeDPSolver()),
    }

    parser = argparse.ArgumentParser(formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--solver", help=help_str, default="native", choices=solvers.keys())
    parser.add_argument("instance", help="file with instance in .col format")
    args = parser.parse_args()

    inst = Instance(file_path=args.instance)
    if args.solver not in solvers:
        print("Error: Invalid solver specified.")
        return
    solver = solvers[args.solver]
    result = solver.solve(inst)
    print(f"RESULT_MARKER:{result}")
    preprocessing_end_time_point = solver.get_prepocessing_end_time_point()
    if preprocessing_end_time_point is not None:
        print(f"PREPROCESSING_TIME_MARKER:{preprocessing_end_time_point}")
    else:
        print(f"PREPROCESSING_TIME_MARKER:{imports_time_point}")

if __name__ == "__main__":
    main()
