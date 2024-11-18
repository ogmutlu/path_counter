import pytest

import rustworkx as rx
from path_counter.instance import Instance

"""
Some very simple tests on small instances.
Should cover most, if not all, corner cases.
"""

def test_single_node(solver):
    g = rx.PyGraph()
    v = g.add_node(0);
    inst = Instance(graph=g, start=v, target=v, max_length=0)
    print(type(solver))
    assert solver.solve(inst) == 0

def test_single_edge(solver):
    g = rx.PyGraph()
    [u, v] = g.add_nodes_from([0, 1]);
    g.add_edge(u, v, None)
    inst = Instance(graph=g, start=u, target=v, max_length=1)
    assert solver.solve(inst) == 1

def test_disjoint(solver):
    g = rx.PyGraph()
    [u, v] = g.add_nodes_from([0, 1]);
    inst = Instance(graph=g, start=u, target=v, max_length=1)
    assert solver.solve(inst) == 0

@pytest.mark.parametrize("n,expected", [(1, 1), (5, 5), (10, 10), (100, 100)])
def test_fan(solver, n, expected):
    """
    "Fan" graphs that consist of the start and target nodes,
    separated by a column of nodes they are each fully linked to.
    """
    g = rx.PyGraph()
    l = g.add_nodes_from(range(0, n + 2));
    g.add_edges_from([(l[0], l[i], None) for i in range(1, n + 1)] + [(l[i], l[-1], None) for i in range(1, n + 1)])
    inst = Instance(graph=g, start=l[0], target=l[-1], max_length=2)
    assert solver.solve(inst) == expected

def test_too_short(solver):
    g = rx.PyGraph()
    l = g.add_nodes_from(range(0, 3));
    g.add_edges_from([(l[0], l[1], None), (l[1], l[2], None)])
    inst = Instance(graph=g, start=l[0], target=l[-1], max_length=1)
    assert solver.solve(inst) == 0

def test_dead_ends(solver):
    g = rx.PyGraph()
    l = g.add_nodes_from(range(0, 10));
    g.add_edges_from([(l[0], l[1], None), (l[1], l[2], None)])
    g.add_edges_from([(l[0], l[i], None) for i in range(3, 10)])
    inst = Instance(graph=g, start=l[0], target=l[2], max_length=2)
    assert solver.solve(inst) == 1

def test_cycle(solver):
    g = rx.PyGraph()
    l = g.add_nodes_from(range(0, 10));
    g.add_edges_from([(l[i], l[(i + 1) % 10], None) for i in range(0, 10)])
    inst = Instance(graph=g, start=l[0], target=l[5], max_length=5)
    assert solver.solve(inst) == 2
