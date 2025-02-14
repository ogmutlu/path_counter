import pytest
import time
import rustworkx as rx
from path_counter.instance import Instance
from path_counter.graphillion_solver import GraphillionSolver

"""
Benchmarks for small instances from the challenge test set.
"""

@pytest.mark.parametrize("path",[
    'stanford-feather-lastfm-social-234-114.col', #--PASS for both DP and Frontier
    'topologyzoo-k_o-12.col', #--PASS for both DP and Frontier
    'stanford-ca-CondMat-423-206.col', #--PASS for both DP and Frontier
    'stanford-as-733-610-465.col', #--PASS for both DP and Frontier
    #'topologyzoo-k_o-132.col', #--PASS for Frontier
    #'stanford-as-733-1003-776.col', #--PASS for Frontier
    #'matpower-case_ACTIVSg200-140.col', #--PASS for Frontier

    # The rest is TIMEOUT for Frontier
    #'stanford-ego-Facebook-235-167.col',
    #'matpower-case_ACTIVSg500-392.col',
    #'stanford-Oregon-1-1085-384.col',
    #'matpower-case_ACTIVSg500-127.col',
    #'stanford-feather-lastfm-social-508-178.col',
    #'stanford-musae-wiki_crocodile-1311-1200.col',
    #'stanford-musae-wiki_chameleon-245-92.col',
    #'stanford-ego-Facebook-235-177.col',
    #'matpower-case89pegase-37.col',
    #'stanford-musae-wiki_chameleon-570-325.col',
    #'topologyzoo-k_o-366.col',
    # 'matpower-case300-123.col',
    # 'rocketfuel-k_o-136.col',
    # 'stanford-musae-wiki_crocodile-1311-636.col',
    # 'rocketfuel-k_o-133.col',
    # 'stanford-Oregon-1-1557-629.col',
    # 'stanford-Oregon-1-1557-839.col',
    # 'rsndlib--62.col',
    # 'stanford-Oregon-1-1557-543.col',
    # 'rsndlib--36.col',
    # 'rocketfuel-k_o-99.col',
    # 'stanford-as-733-1492-140.col',
    # 'matpower-case145-34.col',
    # 'stanford-as-733-1492-1156.col',
    # 'matpower-case145-105.col',
    # 'topologyzoo-k_o-169.col',
    # 'stanford-ca-GrQc-357-132.col',
    # 'stanford-ego-Facebook-425-159.col',
    # 'stanford-ego-Facebook-425-131.col',
    # 'stanford-ca-GrQc-695-453.col',
    # 'stanford-ca-GrQc-695-334.col',
    # 'stanford-ca-GrQc-695-483.col',
    # 'stanford-musae-wiki_squirrel-759-252.col',
    # 'matpower-case1888rte-154.col',
    # 'matpower-case1888rte-1420.col',
    # 'matpower-case1888rte-75.col',
    # 'rocketfuel-k_o-375.col',
    # 'stanford-ego-Facebook-1166-162.col',
    # 'matpower-case_ACTIVSg2000-1300.col',
    # 'matpower-case_ACTIVSg2000-901.col',
    # 'stanford-musae-wiki_squirrel-1253-485.col',
    # 'rocketfuel-k_o-550.col',
    # 'rocketfuel-k_o-735.col'
    ])
def test_instance_small_pw(solver, benchmark, path):
    inst = Instance(file_path="data/undirected/public/" + path)
    #expected = GraphillionSolver().solve(inst)
    #if expected != 0:
    print(f"Testing {path}")
    start_solver = time.time()
    #assert benchmark(solver.solve, inst) == expected
    result = solver.solve(inst)
    assert result > 0
    end_solver = time.time()
    print(f"Solver complete in {end_solver - start_solver} seconds with result {result}.")
    print("---------------------------------------------------------")

"""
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
"""