import pytest

import rustworkx as rx
from path_counter.instance import Instance

"""
Benchmarks for small instances from the challenge test set.
"""

@pytest.mark.parametrize("path,expected",[
    #("matpower-case145-105.col", 0),
    #("matpower-case145-34.col", 0),
    #("matpower-case89pegase-37.col", 0),
    #("rocketfuel-k_o-99.col", 0),
    ("rsndlib--36.col", 0),
    #("rsndlib--62.col", 0),
    #("stanford-musae-wiki_chameleon-245-92.col", 0),
    ("topologyzoo-k_o-12.col", 30)
    ])
def test_instance(solver, benchmark, path, expected):
    inst = Instance(file_path="data/undirected/public/" + path)
    assert benchmark(solver.solve, inst) == expected
