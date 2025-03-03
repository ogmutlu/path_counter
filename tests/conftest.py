import pytest

from path_counter.solver import Solver, WeightedSolver
from path_counter.dfs_rx import DFSSolver
from path_counter.simple_reducer import SimpleReducer, SimpleWeightedReducer
from path_counter.cut_reducer import CutReducer
from path_counter.grid_solver import GridSolver
from path_counter.frontier_solver import FrontierSolver
from path_counter.native.frontier import NativeFrontierSolver
from path_counter.graphillion_solver import GraphillionSolver
from path_counter.edge_orderer import PathDecompOrderer
from path_counter.edge_orderer import BFSOrderer
from path_counter.dp_solver import DPSolver

@pytest.fixture(autouse=True, params=["dfs", "red-dfs", "cut-dfs",# "simple-grid", 
                                      "red-w-frontier", "red-frontier", "mate-dict-bfs-frontier", "mate-dict-pw-frontier",
                                      "mate-array-frontier", "native-frontier", "graphillion", "weightless-mate-dict-pw", "dp-on-td"])
def solver(request) -> Solver:
    solvers = {
        "dfs": DFSSolver(),
        "red-dfs": SimpleWeightedReducer(DFSSolver()),
        "cut-dfs": SimpleWeightedReducer(CutReducer(DFSSolver())),
        "simple-grid": GridSolver(0,0),
        "red-w-frontier": SimpleWeightedReducer(FrontierSolver()),
        "red-frontier": SimpleReducer(FrontierSolver()),
        "weightless-mate-dict-pw": SimpleReducer(FrontierSolver(orderer=PathDecompOrderer(), optimized="dict")),
        "mate-dict-bfs-frontier": SimpleWeightedReducer(FrontierSolver(orderer=BFSOrderer(), optimized="dict")),
        "mate-dict-pw-frontier": SimpleWeightedReducer(FrontierSolver(orderer=PathDecompOrderer(), optimized="dict")),
        "mate-array-frontier": SimpleWeightedReducer(FrontierSolver(optimized="array")),
        "graphillion": GraphillionSolver(),
        "dp-on-td": SimpleWeightedReducer(DPSolver()),
        "native-frontier": SimpleWeightedReducer(NativeFrontierSolver()),
    }
    return solvers[request.param]
