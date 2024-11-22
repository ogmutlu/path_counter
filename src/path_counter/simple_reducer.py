import copy
import rustworkx as rx

from path_counter.instance import Instance
from path_counter.solver import Solver

class SimpleReducer(Solver):
    """
    Applies simple, quick reductions to an instance
    to speed up a subsequent solve.
    Currently, these are:
    1) Deleting all nodes of degree 1 that are not the start or target
    """

    def __init__(self, solver: Solver):
        self.solver = solver

    def solvePaths(self, instance: Instance) -> list[list[int]]:
        return self.solver.solvePaths(self.reduce(instance))

    def solveLengths(self, instance: Instance) -> list[int]:
        return self.solver.solveLengths(self.reduce(instance))

    def reduce(self, instance: Instance) -> Instance:
        graph = copy.deepcopy(instance.graph)
        nodes = list(graph.node_indices())
        i = 0
        while i < len(nodes):
            if graph.has_node(nodes[i]) \
                    and graph.degree(nodes[i]) <= 1 \
                    and nodes[i] not in [instance.start, instance.target]:
                nodes.append(graph.neighbors(nodes[i])[0])
                graph.remove_node(nodes[i])
            i += 1

        return Instance(graph=graph, start=instance.start,
                        target=instance.target, max_length=instance.max_length)
