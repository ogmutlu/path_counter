import pytest

from path_counter.solver import Solver
from path_counter.dfs_rx import DFSSolver
from path_counter.simple_reducer import SimpleReducer
from path_counter.cut_reducer import CutReducer

@pytest.fixture(autouse=True, params=["dfs", "red-dfs", "cut-dfs"])
def solver(request) -> Solver:
    solvers = {
        "dfs": DFSSolver(),
        "red-dfs": SimpleReducer(DFSSolver()),
        "cut-dfs": SimpleReducer(CutReducer(DFSSolver()))
    }
    return solvers[request.param]
