import pytest

import rustworkx as rx
from path_counter.instance import Instance
from path_counter.graphillion_solver import GraphillionSolver

"""
Benchmarks for small instances from the challenge test set.
"""

@pytest.mark.parametrize("path",[
    #("matpower-case145-105.col", 0),
    #("matpower-case145-34.col", 0),
    #("matpower-case89pegase-37.col", 0),
    #("rocketfuel-k_o-99.col", 0),
    #("rsndlib--36.col", 0),
    #("rsndlib--62.col", 0),
    #("stanford-musae-wiki_chameleon-245-92.col", 0),
    #("topologyzoo-k_o-12.col", 30),
     'topologyzoo-k_o-12.col', 'stanford-ca-CondMat-423-206.col', 'stanford-as-733-610-465.col', 'stanford-feather-lastfm-social-234-114.col', 
    # 'matpower-case_ACTIVSg500-392.col', 'matpower-case_ACTIVSg500-127.col', 'matpower-case_ACTIVSg200-140.col', 'stanford-as-733-1003-776.col', 
     #'matpower-case300-123.col', 'topologyzoo-k_o-132.col', 'stanford-Oregon-1-1085-384.col', 'stanford-feather-lastfm-social-508-178.col', 
    ])
def test_instance_small_pw(solver, benchmark, path):
    inst = Instance(file_path="data/undirected/public/" + path)
    assert benchmark(solver.solve, inst) > 0# == GraphillionSolver().solve(inst)

@pytest.mark.parametrize("path",[
    'topologyzoo-k_o-12.col',
    'stanford-feather-lastfm-social-234-114.col'
    #'topologyzoo-k_o-132.col',
    #'matpower-case_ACTIVSg200-140.col',
    'matpower-case300-123.col',
    #'matpower-case89pegase-37.col',
    #'stanford-ca-CondMat-423-206.col',
    # 'stanford-ego-Facebook-235-177.col',
    # 'stanford-ego-Facebook-235-167.col',
    # 'topologyzoo-k_o-169.col',
    # 'topologyzoo-k_o-366.col',
    # 'rsndlib--62.col',
    # 'matpower-case_ACTIVSg500-392.col',
    # 'matpower-case_ACTIVSg500-127.col',
    # 'stanford-musae-wiki_chameleon-245-92.col',
    # 'rsndlib--36.col',
    # 'matpower-case145-105.col',
    # 'matpower-case145-34.col',
])
def test_instance_small_bfs(solver, benchmark, path):
    inst = Instance(file_path="data/undirected/public/" + path)
    assert benchmark(solver.solve, inst) >0 # == GraphillionSolver().solve(inst)
