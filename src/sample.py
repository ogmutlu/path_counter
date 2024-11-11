# Input
E = [(1, 2), (1, 4), (2, 3), (2, 4), (3, 4)]  # An undirected graph
L = 2  # The maximum path length
T = (1, 3)  # The path terminals

# Initialization
from graphillion import GraphSet


def count_sample(E, L, T):
    GraphSet.set_universe(E)
    
    # Count the paths
    n = len(GraphSet.paths(*T).smaller(L + 1))

    # Output
    return n  # 2 paths


