import rustworkx as rx
import random
import argparse

from path_counter.instance import Instance
from path_counter.dfs_rx import DFSSolver
from path_counter.graphillion_solver import GraphillionSolver
from path_counter.native.frontier import NativeFrontierSolver
from path_counter.simple_reducer import SimpleWeightedReducer
from path_counter.grid_solver import GridSolver
from path_counter.frontier_solver import FrontierSolver
from path_counter.cut_reducer import CutReducer
from path_counter.dp_solver import DPSolver

def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--solver", help="choose solver to use", default="native")
    parser.add_argument("instance", help="file with instance in .col format")
    args = parser.parse_args()

    solvers = {
        "dfs": SimpleWeightedReducer(DFSSolver()),
        "cuts-dfs": SimpleWeightedReducer(CutReducer(DFSSolver())),
        "grids": GridSolver(0, 0),
        "frontier": SimpleWeightedReducer(FrontierSolver()),
        "dict-frontier": SimpleWeightedReducer(FrontierSolver(optimized="dict")),
        "array-frontier": SimpleWeightedReducer(FrontierSolver(optimized="array")),
        "native": SimpleWeightedReducer(NativeFrontierSolver()),
        "graphillion": GraphillionSolver(),
        "dp-on-td": SimpleWeightedReducer(DPSolver()),
    }

    inst = Instance(file_path=args.instance)
    if args.solver not in solvers:
        print("Error: Invalid solver specified.")
        return
    solver = solvers[args.solver]
    result = solver.solve(inst)
    print(result)

if __name__ == "__main__":
    main()
