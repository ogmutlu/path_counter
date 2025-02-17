import pytest

import random

import rustworkx as rx
from path_counter.instance import Instance

"""
Tests on common, well-defined graph types with known answers.
"""

@pytest.mark.parametrize("n,k,expected", [(5, 2, 1), (10, 9, 2)])
def test_cycle(solver, n, k, expected):
    g = rx.generators.cycle_graph(n)
    nodes = g.node_indices()
    inst = Instance(graph=g, start=nodes[0], target=g.neighbors(nodes[0])[0], max_length=k)
    assert solver.solve(inst) == expected

@pytest.mark.parametrize("n,k,s,t,expected", [(5, 4, 0, 4, 1), (20, 6, 8, 15, 0), (100, 30, 10, 40, 1)])
def test_path(solver, n, k, s, t, expected):
    g = rx.generators.path_graph(n)
    nodes = g.node_indices()
    inst = Instance(graph=g, start=nodes[s], target=nodes[t], max_length=k)
    assert solver.solve(inst) == expected

@pytest.mark.parametrize("n", [3, 10, 1000])
def test_star(solver, n):
    g = rx.generators.star_graph(n)
    nodes = g.node_indices()
    inst = Instance(graph=g, start=nodes[0], target=nodes[n // 2], max_length=1)
    assert solver.solve(inst) == 1

# In a complete graph, the number of paths of length at most k between two nodes is
# Sum_{i=0}^{k-1}((n-2)!/(n-2-i)!)
@pytest.mark.parametrize("n,k,expected", [(6, 5, 65), (10, 5, 2081)])
def test_complete(solver, n, k, expected):
    g = rx.generators.mesh_graph(n)
    nodes = g.node_indices()
    inst = Instance(graph=g, start=nodes[0], target=nodes[1], max_length=k)
    assert solver.solve(inst) == expected

# In a grid graph, the number of paths of length at most k between
# two opposite corners is 0 if k < r + k - 2 and nonzero otherwise.
@pytest.mark.parametrize("r,c,k,expected", [(3, 3, 4, 6), (10, 5, 12, 0), (10, 5, 13, 715), (10, 5, 16, 8281)])
def test_grid(solver, r, c, k, expected):
    g = rx.generators.grid_graph(r, c)
    nodes = g.node_indices()
    # Start and target are at opposite ends of the grid
    inst = Instance(graph=g, start=nodes[0], target=nodes[-1], max_length=k)
    assert solver.solve(inst) == expected

# Maximum distance in a binomial tree of order n is 2^n - 1
@pytest.mark.parametrize("n,k", [(3, 7), (10, 1023), (12, 4095)])
def test_binomial_tree(solver, n, k):
    g = rx.generators.binomial_tree_graph(n)
    nodes = g.node_indices()
    s, t = random.choice(nodes), random.choice(nodes)
    inst = Instance(graph=g, start=s, target=t, max_length=k)
    assert solver.solve(inst) == (0 if s == t else 1)

@pytest.mark.parametrize("n,m,k,expected", [(6, 10, 15, 65), (7, 5, 11, 326)])
def test_lollipop(solver, n, m, k, expected):
    g = rx.generators.lollipop_graph(n, m)
    nodes = g.node_indices()
    inst = Instance(graph=g, start=nodes[0], target=nodes[-1], max_length=k)
    assert solver.solve(inst) == expected

@pytest.mark.parametrize("n,m,k,expected", [(6, 10, 20, 4225)])
def test_barbell(solver, n, m, k, expected):
    g = rx.generators.barbell_graph(n)
    nodes = g.node_indices()
    inst = Instance(graph=g, start=nodes[0], target=nodes[-1], max_length=k)
    assert solver.solve(inst) == expected

@pytest.mark.parametrize("r,c,k,expected", [(2, 2, 7, 6)])
def test_hexagonal_lattice(solver, r, c, k, expected):
    g = rx.generators.hexagonal_lattice_graph(r, c, multigraph=False)
    nodes = g.node_indices()
    inst = Instance(graph=g, start=nodes[0], target=nodes[-1], max_length=k)
    assert solver.solve(inst) == expected
