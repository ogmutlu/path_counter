import pytest

import random
import rustworkx as rx

from path_counter.instance import Instance
from path_counter.dfs_rx import DFSSolver
from path_counter.graphillion_solver import GraphillionSolver

"""
Tests on well-known classes of random graphs.
Results are checked against the basic DFS solver,
so the instances are kept to a manageable size.
"""

@pytest.mark.parametrize("n,p", [(10, 0.5), (10, 0.3), (10, 0.2), (12, 1)])
def test_erdos_renyi(solver, benchmark, n, p):
    g = rx.undirected_gnp_random_graph(n, p, seed=random.randrange(10000000))
    nodes = g.node_indices()
    inst = Instance(graph=g, start=nodes[0], target=nodes[1], max_length=6) # Max length chosen arbitrarily
    assert benchmark(solver.solve, inst) == GraphillionSolver().solve(inst)

@pytest.mark.parametrize("n,m", [(10, 3), (10, 6), (10, 5), (12, 8)])
def test_barabasi_albert(solver, benchmark, n, m):
    g = rx.barabasi_albert_graph(n, m, seed=random.randrange(10000000))
    nodes = g.node_indices()
    inst = Instance(graph=g, start=nodes[0], target=nodes[1], max_length=6) # Max length chosen arbitrarily
    assert benchmark(solver.solve, inst) == GraphillionSolver().solve(inst)
