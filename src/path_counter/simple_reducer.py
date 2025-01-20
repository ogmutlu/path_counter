import copy
import rustworkx as rx

from path_counter.instance import Instance
from path_counter.solver import Solver

class SimpleReducer(Solver):
    """
    Applies simple, quick reductions to an instance
    to speed up a subsequent solve.
    Currently, these are:
    1) Deleting all nodes of degree 0 or 1
    2) Prune parts of the graph that cannot be part
         of a path between s and t (i.e., parts behind an articulation point)
    3) Remove all vertices v such that shortest path from start to v + shortest path from v to target > k
    """

    def __init__(self, solver: Solver):
        self.solver = solver

    def solve(self, instance: Instance) -> int:
        inst = self.reduce(instance)
        if inst.start not in inst.graph.node_indices():
            return 0
        return self.solver.solve(inst)

    def solvePaths(self, instance: Instance) -> list[list[int]]:
        inst = self.reduce(instance)
        if inst.start not in inst.graph.node_indices():
            return []
        return self.solver.solvePaths(inst)

    def solveLengths(self, instance: Instance) -> list[int]:
        inst = self.reduce(instance)
        if inst.start not in inst.graph.node_indices():
            return [0] * inst.max_length
        return self.solver.solveLengths(inst)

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
        print(f"Reduced {instance.graph.num_nodes() - graph.num_nodes()} nodes from graph.")
        self.prune_dangling(result);
        self.remove_unreachable_vertices(result)
        return result

    def prune_dangling(self, instance: Instance):
        graph = instance.graph
        nodes = list(graph.node_indices())
        start = instance.start
        target = instance.target

        def mark_path(dangling, path):
            for node in reversed(path):
                if dangling[node]:
                    dangling[node] = False
                else:
                    break

        def find_articulation_points(current_node, parent, num):
            visited[current_node] = True
            dfsNum[current_node] = num
            min_reachable[current_node] = -1 if current_node == target else num
            num += 1

            for neighbor in graph.neighbors(current_node):
                if visited[neighbor] and neighbor != parent:
                    min_reachable[current_node] = min(min_reachable[current_node], dfsNum[neighbor])
                elif not visited[neighbor]:
                    find_articulation_points(neighbor, current_node, num)
                    min_reachable[current_node] = min(min_reachable[current_node], min_reachable[neighbor])
                    if min_reachable[neighbor] >= dfsNum[current_node]:
                        articulation_points.append((neighbor, current_node))

        def collect_dangling_vertices(current_node, barrier):
            visited[current_node] = True
            dangling_nodes.append(current_node)
            for neighbor in graph.neighbors(current_node):
                if not visited[neighbor] and neighbor != barrier:
                    collect_dangling_vertices(neighbor, barrier)

        visited = {node: False for node in graph.node_indices()}
        dfsNum = {node: -1 for node in graph.node_indices()}
        min_reachable = {node: -1 for node in graph.node_indices()}
        articulation_points = []
        dangling_nodes = []
        find_articulation_points(start, None, 0)
        dangling_nodes.extend([node for node in visited if not visited[node]])
        visited = {node: False for node in graph.node_indices()}
        for node, parent in articulation_points:
            collect_dangling_vertices(node, parent)
        print(f"Pruned {len(dangling_nodes)} nodes from graph.")
        graph.remove_nodes_from(dangling_nodes)


    def remove_unreachable_vertices(self, instance: Instance):
        """
        Perform Dijsktra's algorithm to find the shortest path from start to 
        every other vertex and from every vertex to target. Remove all vertices v
        such that shortest path from start to v + shortest path from v to target > k
        """
        graph = instance.graph
        start = instance.start
        target = instance.target
        k = instance.max_length
        unreachable = []
        
        nodes = list(graph.node_indices())
        try:
            shortest_paths = rx.dijkstra_shortest_path_lengths(graph, start, lambda _: 1)
            shortest_paths_from_target = rx.dijkstra_shortest_path_lengths(graph, target, lambda _: 1)
        except:
            return
        #print(shortest_paths)
        for node in nodes:
            if node not in [start, target] and shortest_paths[node] + shortest_paths_from_target[node] > k:
                unreachable.append(node)

        print(f"Pruned {len(unreachable)} unreachable nodes from graph.") 
        graph.remove_nodes_from(unreachable)

