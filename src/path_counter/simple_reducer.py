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
        start = instance.start
        target = instance.target
        k = instance.max_length
        i = 0
        while i < len(nodes):
            if graph.has_node(nodes[i]):
                if graph.has_edge(nodes[i], nodes[i]):
                    graph.remove_edge(nodes[i], nodes[i])

                if graph.degree(nodes[i]) == 0 \
                        and nodes[i] not in [start, target]:
                    graph.remove_node(nodes[i])
                elif graph.degree(nodes[i]) == 1:
                    n = graph.neighbors(nodes[i])[0]
                    if nodes[i] == start:
                        if n == target:
                            i += 1
                            continue
                        start = n
                        k -= 1
                    elif nodes[i] == target:
                        if n == start:
                            i += 1
                            continue
                        target = n
                        k -= 1
                    nodes.append(n)
                    graph.remove_node(nodes[i])
                # TEMPORARY, PRODUCES INCORRECT RESULTS
                #elif graph.degree(nodes[i]) == 2 \
                #        and nodes[i] not in [start, target]:
                #    [n1,n2] = graph.neighbors(nodes[i])
                #    if not graph.has_edge(n1, n2):
                #        #print(nodes[i], n1, n2)
                #        graph.remove_node(nodes[i])
                #        graph.add_edge(n1, n2, None)
            i += 1

        result = Instance(graph=graph, start=start,
                        target=target, max_length=k)
        result.file_name = instance.file_name
        return result
