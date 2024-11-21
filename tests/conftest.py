import pytest

from path_counter.solver import Solver
from path_counter.dfs_rx import DFSSolver
from path_counter.simple_reducer import SimpleReducer

@pytest.fixture(autouse=True, params=["dfs", "red-dfs"])
def solver(request) -> Solver:
    solvers = {
        "dfs": DFSSolver(),
        "red-dfs": SimpleReducer(DFSSolver())
    }
    return solvers[request.param]
