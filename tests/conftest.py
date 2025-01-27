import pytest

from path_counter.solver import Solver, WeightedSolver
from path_counter.dfs_rx import DFSSolver
from path_counter.simple_reducer import SimpleReducer, SimpleWeightedReducer
from path_counter.cut_reducer import CutReducer
from path_counter.grid_solver import GridSolver
from path_counter.frontier_solver import FrontierSolver
from path_counter.graphillion_solver import GraphillionSolver

@pytest.fixture(autouse=True, params=["dfs", "red-dfs", "cut-dfs", "simple-grid", 
                                      "red-frontier", "graphillion"])
def solver(request) -> Solver:
    solvers = {
        "dfs": DFSSolver(),
        "red-dfs": SimpleWeightedReducer(DFSSolver()),
        "cut-dfs": SimpleWeightedReducer(CutReducer(DFSSolver())),
        "simple-grid": GridSolver(0,0),
        "red-frontier": SimpleWeightedReducer(FrontierSolver()),
        "graphillion": GraphillionSolver()
    }
    return solvers[request.param]
