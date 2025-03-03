import rustworkx as rx
from path_counter.instance import Instance
from sage.graphs.graph import Graph
from sage.graphs.graph_decompositions.vertex_separation import path_decomposition, pathwidth, linear_ordering_to_path_decomposition


class EdgeOrderer:
    """Base class for edge orderers."""

    def order_edges(self, instance: Instance) -> tuple[int,list[tuple[int, int]]]:
        """Order edges based on some heuristic. Return a tuple (pathwidth, edge_list)"""
        raise NotImplementedError
    
    def measure_max_frontier_size(self, instance: Instance) -> int:
        """Measure the maximum frontier size of the instance"""
        pw, edge_list = self.order_edges(instance)
        m = len(edge_list)
        forward_vertices = [set() for _ in range(m)]
        backward_vertices = [set() for _ in range(m)]
        
        current = set()
        for i, edge in enumerate(edge_list):
            current.update(edge[:2])
            forward_vertices[i] = current.copy()
            
        # Build backward cache
        current = set()
        for i in range(len(edge_list)-1, -1, -1):
            current.update(edge_list[i][:2])
            backward_vertices[i] = current.copy()
        frontiers = []
        frontiers[1:m] = [forward_vertices[i-1] & backward_vertices[i] for i in range(1, m)]
        return max(len(frontier) for frontier in frontiers)
            

class DefaultOrderer(EdgeOrderer):
    def order_edges(self, instance):
        """Return the original edge list."""
        return -1, list(instance.graph.edge_list())


class PathDecompOrderer(EdgeOrderer):
    def __init__(self, algorithm='sage'):
        """Algorithm can be 'sage' or 'mindeg'."""
        self.algorithm = algorithm

    def sage_path_decomposition(self, G):
        """
        Compute path decomposition using the Branch and Bound algorithm from SageMath.
        Returns tuple (width, path_decomposition).
        """
        rx_graph = G
        G = Graph(weighted=True)
        G.add_edges(set([(u,v) for (u,v) in rx_graph.edge_list() if u != v]))
        mindeg_pw, decomp_mindeg = self.approximate_pathwidth_mindeg(rx_graph) 
        best_pw, best_decomp = mindeg_pw, decomp_mindeg

        # Run the sagemath algorithm multiple times to get a better estimate.
        # Use the the upper bound found using mindeg heuristic as a cutoff for the algorithm
        for i in range(5):
            pw, L = path_decomposition(G, algorithm='BAB', verbose=True, 
                                    upper_bound=mindeg_pw,
                                    cut_off=mindeg_pw)
            print(f"Found upper bound on pathwidth: {pw}, the upper bound from mindeg was {mindeg_pw}")
            if pw >= best_pw or pw < 1:
                print("Using previous best instead")
            else:
                best_decomp = linear_ordering_to_path_decomposition(G, L)
                best_pw = pw

        return best_pw, best_decomp
    
    def approximate_pathwidth_mindeg(self, G):
        """
        Approximates pathwidth of a graph using minimum degree heuristic.
        Returns tuple (width, path_decomposition).
        
        1. Start with lowest degree vertex
        2. Remove it and add to path decomposition 
        3. Update neighbors' degrees
        4. Repeat until all vertices processed
        """
        if len(G) == 0:
            return 0, []
            
        H = G.copy()
        width = 0
        decomp = []
        current_bag = set()

        while H.node_indices():
            # Find minimum degree vertex
            next = min(H.node_indices(), key=lambda x: H.degree(x))
            
            # Add vertex and its neighbors to current bag
            neighbors = set(H.neighbors(next))
            current_bag.update([next])
            current_bag.update(neighbors)
            
            # Track maximum width
            width = max(width, len(current_bag))
            
            # Add bag to path
            decomp.append(set(current_bag))
            
            # Remove processed vertex
            H.remove_node(next)
            
            # Remove neighbors that have all their neighbors in current bag
            neighbors_to_remove = set()
            for n in neighbors:
                if set(H.neighbors(n)).issubset(current_bag):
                    neighbors_to_remove.add(n)
                    
            H.remove_nodes_from(list(neighbors_to_remove))
            
            # Update current bag
            current_bag.difference_update([next])
            current_bag.difference_update(neighbors_to_remove)
            
        return width - 1, decomp


    def create_edge_ordering(self, G:rx.PyGraph, start, target, path_decomp) -> list[tuple[int, int]]:
        """Create an edge ordering based on the given graph and path decomposition."""
        edge_ordering = []
        seen_edges = set()
        #path_decomp = [set(bag) | set({start, target}) for bag in path_decomp]
        path_decomp = [set(bag) for bag in path_decomp]
        print("Max bag size in decomp: ", max([len(bag) for bag in path_decomp] if path_decomp else [0]))
        for bag in path_decomp:
            for u in bag:
                for v in bag:
                    if u < v and G.has_edge(u, v) and (u, v) not in seen_edges:
                        edge_ordering.append((u, v))
                        seen_edges.add((u, v))
        return edge_ordering


    def order_edges(self, instance):
        """Order edges based on path decomposition."""
        if self.algorithm == 'sage':
            pw, decomp = self.sage_path_decomposition(instance.graph)
        elif self.algorithm == 'mindeg':
            pw, decomp = self.approximate_pathwidth_mindeg(instance.graph)
            
        return pw, self.create_edge_ordering(instance.graph, instance.start, instance.target, decomp) 
    
class BFSOrderer(EdgeOrderer):
    def order_edges(self, instance):
        """Order edges based on BFS traversal."""
        edges = []
        visited = set()
        queue = [instance.start]
        visited.add(instance.start)

        # BFS traversal
        while queue:
            current = queue.pop(0)
            for neighbor in instance.graph.neighbors(current):
                if (current, neighbor) not in edges and (neighbor, current) not in edges:
                    edges.append((min(current, neighbor), max(current, neighbor)))
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)

        return -1, edges
