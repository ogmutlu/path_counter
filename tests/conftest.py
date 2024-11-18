import pytest

from path_counter.solver import Solver
from path_counter.dfs_rx import DFSSolver

@pytest.fixture(autouse=True, params=["dfs"])
def solver(request) -> Solver:
    solvers = {
        "dfs": DFSSolver
    }
    return solvers[request.param]()
