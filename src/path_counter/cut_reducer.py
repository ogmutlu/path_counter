import rustworkx as rx
from path_counter.instance import Instance
from path_counter.solver import Solver
from path_counter.simple_reducer import SimpleReducer, SimpleWeightedReducer

class CutReducer(Solver):
    """
    Tries to accelerate the solution of an instance
    by finding a min-cut and decomposing the instance across it (potentially multiple times),
    then using the provided solver to solve the instances individually.
    """

    def __init__(self, solver: Solver, reject_single_flows: bool = False):
        self.solver = solver
        self.reject_single_flows = reject_single_flows

    def solvePaths(self, instance: Instance) -> list[list[int]]:
        raise NotImplementedError

    def solveLengths(self, instance: Instance) -> list[int]:
        # No point in cutting for graphs this small.
        if instance.graph.num_nodes() < 5 \
                or instance.target in instance.graph.neighbors(instance.start):
            return self.solver.solveLengths(instance)

        flow_inst, node_map, reverse_map = self._createFlowGraph(instance)
        flow = maxFlow(flow_inst.graph, flow_inst.start, flow_inst.target)
        if flow > 2 or flow == 1 and self.reject_single_flows:
            # Give up, no usable cut found in the graph
            return self.solver.solveLengths(instance)

        s_cut, t_cut, boundary = self._findBestCut(instance, flow_inst, node_map, reverse_map)

        # Horrible cut, just solve the original instance
        if min(len(s_cut), len(t_cut)) < 5:
            return self.solver.solveLengths(instance)

        print(f"Found cut and decomposed {instance.graph.num_nodes()}-node instance into two instances of {len(s_cut)} nodes and {len(t_cut)} nodes.")

        return self._solveCutInstances(instance, s_cut, t_cut, boundary)

    def _createFlowGraph(self, instance: Instance) -> tuple[Instance, dict[int, (int, int)], dict[int, int]]:
        """
        Set up a directed max-flow instance with edge capacities on the residual graph
        based on an undirected counting-paths instance with unit vertex capacities.
        """
        g = instance.graph
        gFlow = rx.PyDiGraph()
        node_map = {}
        reverse_map = {}
        for node in g.node_indices():
            if node in [instance.start, instance.target]:
                new = gFlow.add_node(g.get_node_data(node))
                node_map[node] = (new, new)
                reverse_map[new] = node
            else:
                # Split each vertex into two (an "input" vertex and an "output" vertex)
                # connected by a capacity-one edge from input to output.
                # This transforms vertex capacities into edge capacities.
                newIn = gFlow.add_node((g.get_node_data(node), 0))
                newOut = gFlow.add_child(newIn, (g.get_node_data(node), 1), 1)
                gFlow.add_edge(newOut, newIn, 0)
                node_map[node] = (newIn, newOut)
                reverse_map[newIn] = node
                reverse_map[newOut] = node
        for a, b in g.edge_list():
            # Negative capacity indicates infinite capacity.
            gFlow.add_edge(node_map[a][1], node_map[b][0], -1)
            gFlow.add_edge(node_map[a][0], node_map[b][1], 0)
            gFlow.add_edge(node_map[b][1], node_map[a][0], -1)
            gFlow.add_edge(node_map[b][0], node_map[a][1], 0)
        inst = Instance(graph=gFlow, start=node_map[instance.start][0],
                        target=node_map[instance.target][0], max_length=0)
        return inst, node_map, reverse_map

    def _findBestCut(self, instance, flow_instance, node_map, reverse_node_map):
        """
        A simple DFS would identify the minimum cut closest to the start,
        which might be very unbalanced. To make sure we find the best possible cut,
        we use repeated DFS searches each starting at the previous cut and ending at
        the next possible minimum cut, then pick the most balanced one.
        Returns (for `instance`) the list of nodes before the best cut,
        the list of nodes after the best cut, and the nodes on the best cut.
        """
        s_cut = set()
        best_cut = set()
        best_skew = flow_instance.graph.num_nodes() / 2
        best_cut_boundary = []
        starting_nodes = [flow_instance.start]
        while len(s_cut) < flow_instance.graph.num_nodes() / 2:
            next_batch = set()
            for start in starting_nodes:
                self._dfs(start, flow_instance.graph, next_batch, s_cut)

            starting_nodes.clear()
            for node in next_batch:
                orig_node = reverse_node_map[node]
                in_node, out_node = node_map[orig_node]
                if node == in_node and out_node not in next_batch:
                    starting_nodes.append(out_node)

            # Measure of cut quality
            skew = abs(flow_instance.graph.num_nodes() / 2 - len(s_cut))
            if skew < best_skew:
                best_cut = s_cut.copy()
                best_skew = skew
                best_cut_boundary = starting_nodes.copy()

        # Translate the best cut from the flow graph back into the original instance
        orig_s_cut = []
        orig_t_cut = []
        for orig_node in instance.graph.node_indices():
            if node_map[orig_node][0] in best_cut:
                orig_s_cut.append(orig_node)
            if node_map[orig_node][1] not in best_cut:
                orig_t_cut.append(orig_node)
        orig_boundary = [reverse_node_map[flow_node] for flow_node in best_cut_boundary]
        return orig_s_cut, orig_t_cut, orig_boundary

    def _dfs(self, cur, graph, visited, visited_total):
        """
        DFS set up for use in multiple "stages" in a flow graph. Stops at cuts.
        """
        visited.add(cur)
        visited_total.add(cur)
        neighbors = [child for (_, child, cap) in graph.out_edges(cur) if cap != 0]
        for n in neighbors:
            if n not in visited_total:
                self._dfs(n, graph, visited, visited_total)

    def _solveCutInstances(self, instance: Instance, s_cut: list[int],
                           t_cut: list[int], boundary: list[int]):
        """
        Splits an instance into two subgraphs defined by the s_cut and t_cut index lists.
        instance.start must be in s_cut and instance.target must be in t_cut.
        The boundary list contains the indices of the vertices on the cut.
        The boundary vertices must be in both s_cut and t_cut and must be the only vertices
        that are in both lists. There can be at most two boundary vertices.
        Returns the total number of paths of each length as a list indexed by
        the length of the paths plus one.
        """
        total_paths = [0] * instance.max_length
        # We can't use the rustworkx subgraph implementation because it
        # changes the node indices without providing a mapping from the old ones.
        s_graph, s_map = self._subgraph(instance.graph, s_cut)
        t_graph, t_map = self._subgraph(instance.graph, t_cut)
        cut_size = len(boundary)

        # If the boundary vertices are connected in both subgraphs, we have to remove one edge
        # to prevent double-counting.
        if cut_size == 2 \
                and instance.graph.has_edge(boundary[0], boundary[1]):
            t_graph.remove_edge(t_map[boundary[0]], t_map[boundary[1]])
        for boundary_node in boundary:
            s_instance = Instance(graph=s_graph, start=s_map[instance.start],
                                  target=s_map[boundary_node], max_length=instance.max_length)
            print("S:", s_instance)
            t_instance = Instance(graph=t_graph, start=t_map[boundary_node],
                                  target=t_map[instance.target], max_length=instance.max_length)
            print("T:", t_instance)
            s_lengths = []
            t_lengths = []
            is_poor_cut = min(len(s_cut), len(t_cut)) < 10
            if self.solver.is_weighted():
                solver = SimpleWeightedReducer(self.solver)
            else:
                solver = SimpleReducer(self.solver)
            if cut_size == 2 and is_poor_cut:
                # No hope of finding a good cut in the subgraphs
                s_lengths = solver.solveLengths(s_instance)
                t_lengths = solver.solveLengths(t_instance)
            elif cut_size == 1 and is_poor_cut:
                # If there is a good cut in a subgraph, it must have a size of 2.
                reducer = CutReducer(solver, reject_single_flows=True)
                s_lengths = reducer.solveLengths(s_instance)
                t_lengths = reducer.solveLengths(t_instance)
            else:
                # Try finding more cuts in the subgraphs
                s_lengths = self.solveLengths(s_instance)
                t_lengths = self.solveLengths(t_instance)
            s_lengths.extend([0] * (len(total_paths) - len(s_lengths)))
            t_lengths.extend([0] * (len(total_paths) - len(t_lengths)))
            print("S-instance:", s_lengths)
            print("T-instance:", t_lengths)

            if boundary_node == instance.target:
                for i in range(0, len(total_paths)):
                    total_paths[i] += s_lengths[i]
            else:
                for i in range(1, len(total_paths)):
                    total_paths[i] += sum([s_lengths[j] * t_lengths[i - j - 1] for j in range(0, i)])

        return total_paths

    def _subgraph(self, graph: rx.PyGraph, nodes: list[int]):
        """
        Computes the induced subgraph of the `nodes` index list.
        Returns the subgraph and a dictionary with
        dict[<node index in graph>] = <node index in subgraph>
        """
        new = rx.PyGraph(multigraph=False)
        node_map = {}
        for n in nodes:
            new_node = new.add_node(graph[n])
            node_map[n] = new_node
        for u in nodes:
            for v in graph.neighbors(u):
                if v in node_map and not new.has_edge(node_map[u], node_map[v]):
                    new.add_edge(node_map[u], node_map[v], graph.get_edge_data(u, v))
        return new, node_map

def maxFlow(graph: rx.PyDiGraph, s: int, t: int) -> int:
    """
    A simple implementation of the Ford-Fulkerson max-flow algorithm in O(nm) time.
    Ford-Fulkerson is the best choice for our application since all of our edges
    have either unit capacity or infinite capacity (indicated by a negative capacity).
    Note that this implementation uses edge capacities and assumes the residual graph
    is already set up correctly.
    """

    def findFlow(cur, flow, visited, path):
        if cur == t:
            return flow
        visited.add(cur)
        for _, child, cap in graph.out_edges(cur):
            if cap == 0 or child in visited:
                continue
            path.append(child)
            f = findFlow(child, flow if cap < 0 else min(flow, cap), visited, path)
            if f > 0:
                return f
            path.pop()
        return 0

    # Infinite flow from s to t. Catch that here to prevent an infinite loop.
    if t in graph.neighbors(s) and graph.get_edge_data(s, t) < 0:
        return -1

    total_flow = 0
    while True:
        path = [s]
        flow = findFlow(s, 1, set(), path)
        if flow == 0:
            break
        total_flow += flow
        for a, b in zip(path, path[1:]):
            cap = graph.get_edge_data(a, b)
            rcap = graph.get_edge_data(b, a)
            graph.update_edge(a, b, cap - flow)
            graph.update_edge(b, a, rcap + flow)
    return total_flow
