import pytest
import time
import rustworkx as rx
from path_counter.instance import Instance
from path_counter.graphillion_solver import GraphillionSolver

"""
Benchmarks for small instances from the challenge test set.
"""

"""
The following benchmarks are for the instances with pathwidth at most 7 (approximation by SageMath). In this regime, 
even python frontier solvers (e.g. 'dict-frontier'), DP ('dp-on-td') and DFS ('red-dfs') can solve almost all instances.
"""
@pytest.mark.parametrize("path,expected",[
('private/stanford-ca-GrQc-4-3.col', '1'), ('private/stanford-ca-CondMat-26-18.col', '1'), ('private/feature_test_handles_cut.col', '4'), 
('private/stanford-ca-CondMat-423-232.col', '48'), ('public/topologyzoo-k_o-12.col', '30'), ('public/stanford-ca-CondMat-423-206.col', '48'), 
('private/topologyzoo-k_o-23.col', '816'), ('public/stanford-feather-lastfm-social-234-114.col', '46'), 
('private/stanford-Oregon-1-601-585.col', '423'), ('public/stanford-as-733-610-465.col', '11444'), 
('public/topologyzoo-k_o-132.col', '1819624272'), ('public/stanford-as-733-1003-776.col', '534873956') # DP and DFS are too slow for these 2 last instances and might cause memory overload
])
def test_instance_smallpw(solver, benchmark, path, expected):
    inst = Instance(file_path="data/undirected/" + path)
    solver_result = benchmark(solver.solve, inst)
    assert str(solver_result) == expected


"""
The following benchmarks are for the instances with pathwidth larger than 7 but at most 14. In this regime, Native SimPath 
('native') can solve almost all instances.
"""
@pytest.mark.parametrize("path,expected", [
('private/rocketfuel-k_o-160.col', '98749440517056464'), ('private/benchmark2.col', '3266598486981642'), 
('private/rocketfuel-k_o-119.col', '98749440517056464'), ('private/rocketfuel-k_o-162.col', '98749440517056464'), 
('private/matpower-case_ACTIVSg500-429.col', '621988394012439396'), ('private/stanford-Oregon-1-1085-956.col', '1899118652'), 
('private/stanford-feather-lastfm-social-508-90.col', '226786778549'), ('private/stanford-musae-wiki_chameleon-245-72.col', '7125405649'), 
('public/matpower-case300-123.col', '1175876559001741595915'), ('public/stanford-musae-wiki_chameleon-245-92.col', '7136422660'), 
('public/matpower-case_ACTIVSg500-127.col', '227689183254166383'), ('public/stanford-Oregon-1-1085-384.col', '1899118652'), 
('public/matpower-case_ACTIVSg500-392.col', '621988394012439396'), ('private/stanford-feather-lastfm-social-508-368.col', '236601987776'), 
('public/stanford-musae-wiki_crocodile-1311-636.col', '30996060910929464'), ('public/stanford-musae-wiki_crocodile-1311-1200.col', '30996060910929464'), 
('public/stanford-feather-lastfm-social-508-178.col', '236601987776'), ('public/stanford-ego-Facebook-235-167.col', '46890411'), 
('public/matpower-case_ACTIVSg200-140.col', '20996701614'), ('private/stanford-ego-Facebook-235-165.col', '46890411'), 
('public/topologyzoo-k_o-366.col', '10507847000284147764710478567643'), ('public/matpower-case89pegase-37.col', '8386583318483269'), 
('private/benchmark1.col', '64528039343270018963357185158482118'), ('private/rocketfuel-k_o-41.col', '891535480648498538616'), 
('private/matpower-case89pegase-82.col', '299034162828442104'), ('private/rocketfuel-k_o-168.col', '67646179177826253786921995672078342'), 
('private/stanford-musae-wiki_chameleon-570-199.col', '65695741820329'), ('private/stanford-musae-wiki_chameleon-570-482.col', '65695741820329'), 
('public/stanford-ego-Facebook-235-177.col', '46890411'), ('public/stanford-musae-wiki_chameleon-570-325.col', '65695741820329'), 
('public/rocketfuel-k_o-136.col', '67646179177826253786921995672078342'), ('private/stanford-musae-wiki_crocodile-1311-454.col', '30996060910929464'), 
('private/rsndlib--50.col', '659696774060'), ('private/rocketfuel-k_o-180.col', '3155185935514051970992994663866172402'), 
('private/rsndlib--27.col', '71335120'), ('private/rocketfuel-k_o-280.col', '32904676313505888141670442718902038'), 
('private/rocketfuel-k_o-190.col', '3155185935514051970992994663866172402'), ('private/rocketfuel-k_o-154.col', '32904676313505888141670442718902038'), 
('public/topologyzoo-k_o-169.col', '1617692729365794867643'), ('public/rocketfuel-k_o-133.col', '32904676313505888141670442718902038'), 
('public/rsndlib--62.col', '2775579929475')
])
def test_instance_largepw(solver, benchmark, path, expected):
    inst = Instance(file_path="data/undirected/" + path)
    solver_result = benchmark(solver.solve, inst)
    assert str(solver_result) == expected