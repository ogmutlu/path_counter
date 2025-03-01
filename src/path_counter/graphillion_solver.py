import rustworkx as rx
from path_counter.instance import Instance
from path_counter.solver import Solver


class GraphillionSolver(Solver):
    """
    The sample solver from the challange's website. Can only solve undirected graphs.
    """
    def normalize_vertices(self, edge_list, s, t):
        if not edge_list:
            return [], -1, -1
        # Extract vertices
        vertices = {v for e in edge_list for v in e[:2]}
        # Create rank mapping (1-based)
        vertex_to_rank = {v: i+1 for i, v in enumerate(sorted(vertices))}
        
        # Map edges
        new_edges = [(vertex_to_rank[u], vertex_to_rank[v]) 
                    for u, v in edge_list]
        
        # Map start/target
        new_s = vertex_to_rank[s]
        new_t = vertex_to_rank[t]
    
        return new_edges, new_s, new_t


    def solvePaths(self, instance: Instance) -> list[list[int]]:
        from graphillion import GraphSet
        G = instance.graph
        u = instance.start
        v = instance.target
        k = instance.max_length

        E, s, t = self.normalize_vertices(list(G.edge_list()), u, v)
        L = instance.max_length
        T = (s, t)
        if not E:
            return []
        GraphSet.set_universe(E)

        return GraphSet.paths(*T).smaller(L + 1)
    
    def solve(self, instance):
        return len(self.solvePaths(instance))

    def solveLengths(self, instance: Instance) -> list[int]:
        pass

