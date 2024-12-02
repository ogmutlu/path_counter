import pytest

import rustworkx as rx
from path_counter.instance import Instance
from path_counter.dfs_rx import DFSSolver
from path_counter.grid_solver import GridSolver
import time
import random


@pytest.mark.parametrize("rows, cols, k",[(7, 7, 20)])
def test_grid(solver, rows, cols, k):
    if isinstance(solver, GridSolver):
        solver.rows = rows
        solver.cols = cols
    else:
        raise NotImplementedError

    g = rx.generators.grid_graph(rows, cols)
    inst = Instance(graph=g, start=random.randrange(0, rows*cols), 
                    target=random.randrange(0, rows*cols), max_length=k)

    start_solver = time.time()
    result_solver = solver.solve(inst)
    end_solver = time.time()
    print(f"GridSolver1 complete in {end_solver - start_solver} seconds.")

    start_solver_2 = time.time()
    result_solver_2 = sum(solver.solveLengths2(inst))
    end_solver_2 = time.time()
    print(f"GridSolver2 complete in {end_solver_2 - start_solver_2} seconds.")


    start_dfs = time.time()
    result_dfs = DFSSolver().solve(inst)
    end_dfs = time.time()
    print(f"DFSSolver complete in {end_dfs - start_dfs} seconds.")

    assert result_solver == result_solver_2 == result_dfs