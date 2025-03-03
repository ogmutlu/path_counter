# cython: language_level = 3
# distutils: sources = c/src/frontier.c c/src/bdd.c c/src/hash.c
# distutils: include_dirs = c/include/

cimport cython
from cfrontier cimport Edge, count_paths, count_paths_lowmem, count_all_paths_lowmem
from libc.stdlib cimport malloc, free

from path_counter.instance import Instance
from path_counter.solver import WeightedSolver
from path_counter.edge_orderer import EdgeOrderer, BFSOrderer, PathDecompOrderer
import rustworkx as rx
import time

class NativeFrontierSolver(WeightedSolver):
    """
    Solves instances via a native C implementation of Knuth's SimPath algorithm.
    Chooses between three different versions of the algorithm depending on the instance.
    """

    def __init__(self, orderer: EdgeOrderer = PathDecompOrderer(), optimized: str = None):
        self.orderer = orderer
        self.optimized = optimized

    def solve(self, instance: Instance) -> int:
        pw, edge_list = self.orderer.order_edges(instance)
        weighted_edge_list = [(u, v, instance.graph.get_edge_data(u, v)) for (u, v) in edge_list]
        cdef Edge *c_edge_list
        c_edge_list = <Edge *>malloc(len(weighted_edge_list) * cython.sizeof(Edge))
        if c_edge_list is NULL:
            raise MemoryError()

        for i, (u, v, w) in enumerate(weighted_edge_list):
            c_edge_list[i].u = u
            c_edge_list[i].v = v
            c_edge_list[i].weight = w if w is not None else 1

        self.end_preprocess = time.time()
        # A maximum length of 65535 is a sentinel value indicating that
        # the maximum path length is irrelevant for the instance.
        if instance.max_length == (1 << 16) - 1:
            result = count_all_paths_lowmem(c_edge_list, len(weighted_edge_list), instance.start, instance.target)
        elif pw >= 0 and pw <= 16:
            # Quicker counting in exchange for more memory
            result = count_paths(c_edge_list, len(weighted_edge_list), instance.start, instance.target, instance.max_length)
        else:
            # Slower counting in exchange for less memory
            result = count_paths_lowmem(c_edge_list, len(weighted_edge_list), instance.start, instance.target, instance.max_length)
        free(c_edge_list)
        return result

    def get_prepocessing_end_time_point(self):
        return self.end_preprocess

    def supports_hints(self):
        return True
