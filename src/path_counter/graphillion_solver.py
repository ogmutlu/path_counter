import rustworkx as rx
from path_counter.instance import Instance
from path_counter.solver import Solver
from graphillion import GraphSet


class GraphillionSolver(Solver):
    """
    The sample solver from the challange's website. Can only solve undirected graphs.
    """

    def solvePaths(self, instance: Instance) -> list[list[int]]:
        G = instance.graph
        u = instance.start
        v = instance.target
        k = instance.max_length

        E = list(instance.graph.edge_list())
        L = instance.max_length
        T = (instance.start, instance.target)

        GraphSet.set_universe(E)

        return GraphSet.paths(*T).smaller(L + 1)
    
    def solve(self, instance):
        return len(self.solvePaths(instance))

