from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Callable, Set, Dict, List, Tuple, Optional
from path_counter.zdd import ZDD, ZDDNode, zdd_to_digraph, draw_zdd
from rustworkx.visualization import mpl_draw
import rustworkx as rx
from path_counter.instance import Instance
from path_counter.dfs_rx import DFSSolver
import numpy as np
import matplotlib.pyplot as plt
from path_counter.graphillion_solver import GraphillionSolver


@dataclass
class ZDDNodeInfo:
    mate: defaultdict[int, int]  # vertex -> degree
    noe: int            # number of edges
    zdd_node: ZDDNode       # the actual ZDD node
    _hash = None

    def __init__(self, mate: Optional[Dict[int, int]] = None,
                 noe: int = 0,
                 zdd_node: Optional[ZDDNode] = None):
        self.mate = mate.copy() if mate is not None else defaultdict(int)
        self.noe = noe
        self.zdd_node = zdd_node if zdd_node is not None else ZDDNode()
        self._hash = None

    def copy(self) -> "ZDDNodeInfo":
        copy_obj = ZDDNodeInfo(self.mate.copy(), self.noe, ZDDNode())
        copy_obj._hash = None
        return copy_obj
    
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ZDDNodeInfo):
            return False
        return (self.zdd_node.var == other.zdd_node.var and
                self.noe == other.noe and
                self.mate == other.mate)
    
    def __hash__(self):
        if self._hash is not None:
            return self._hash
        mate_sig = tuple(sorted(self.mate.items()))
        self._hash = hash((self.zdd_node.var, self.noe, mate_sig))
        return self._hash


class ZDDConstruction:
    zdd: ZDD
    edge_list: List[Tuple[int,int,int]] 
    s: int
    t: int
    k: int
    m: int
    n: int
    frontier_masks: List[List[bool]]
    shortest_paths_from_start: Dict[int, int] = defaultdict(int)
    shortest_paths_from_target: Dict[int, int] = defaultdict(int)

    def __init__(self, edge_list: List[Tuple[int,int,int]], s:int, t:int, k:int):
        self.zdd = ZDD()
        self.edge_list = edge_list
        self.k = k
        self.s = s
        self.t = t
        self.m = len(self.edge_list)

        if self.edge_list:
            # Cache for frontier computation
            self.normalize_vertices();
            self.frontier_masks = [None] * (self.m + 1)
            self._init_vertex_caches()
            #self.dijsktra()

    def normalize_vertices(self):
        # Extract vertices
        vertices = {v for e in self.edge_list for v in e[:2]}
        self.n = len(vertices)
        # Create rank mapping (0-based)
        vertex_to_rank = {v: i for i, v in enumerate(sorted(vertices))}
        
        # Map edges
        new_edges = [(vertex_to_rank[u], vertex_to_rank[v], w) if w is not None 
                    else (vertex_to_rank[u], vertex_to_rank[v], 1) 
                    for u, v, w in self.edge_list]
        
        # Map start/target
        new_s = vertex_to_rank[self.s]
        new_t = vertex_to_rank[self.t]
    
        self.edge_list = new_edges
        self.s = new_s
        self.t = new_t
    
    def _init_vertex_caches(self):

        forward_vertices = [set() for _ in range(self.m)]
        backward_vertices = [set() for _ in range(self.m)]
        
        current = set()
        for i, edge in enumerate(self.edge_list):
            current.update(edge[:2])
            forward_vertices[i] = current.copy()
            
        # Build backward cache
        current = set()
        for i in range(len(self.edge_list)-1, -1, -1):
            current.update(self.edge_list[i][:2])
            backward_vertices[i] = current.copy()

        frontiers = [set() for _ in range(self.m + 1)]
        frontiers[1:self.m] = [forward_vertices[i-1] & backward_vertices[i] for i in range(1, self.m)]

        # Precompute boolean masks for each frontier.
        # Compute maximum vertex index (assuming vertices are ints and 0-indexed)
        max_vertex_number = max(max(edge[:2]) for edge in self.edge_list) + 1
        for i in range(self.m +1):
            mask = [False] * max_vertex_number
            for v in frontiers[i]:
                mask[v] = True
            self.frontier_masks[i] = mask


    def construct_zdd(self) -> ZDDNode:
        # Initialize levels as dictionaries with list values
        N = [{}, {}]
        if self.m == 0:
            return self.zdd.zero
        zdd_nodes = []
        root = ZDDNodeInfo(defaultdict(int), 0, ZDDNode(1, None, None))
        N[1][hash(root)] = [root]
        print(f"Starting construction for a graph with {self.m} edges")

        for i in range(1, self.m + 1):
            #print(f"Processing level {i}")
            for node_list in N[i%2].values():
                for current in node_list:
                    for x in (0, 1):
                        new = self.make_new_node(current, i, x)
                        if new is None:
                            new = ZDDNodeInfo(defaultdict(int), 0, self.zdd.zero)
                        if new.zdd_node not in (self.zdd.zero, self.zdd.one):
                            # Check for identical node using hash
                            new_hash = hash(new)
                            if new_hash in N[(i + 1)%2]:
                                # Find matching node in list
                                found = False
                                for existing in N[(i + 1)%2][new_hash]:
                                    if existing == new:
                                        new = existing
                                        found = True
                                        #print("Found existing node")
                                        break
                                if not found:
                                    N[(i + 1)%2][new_hash].append(new)
                            else:
                                N[(i + 1)%2][new_hash] = [new]
                        
                        if x == 0:
                            current.zdd_node.lo = new.zdd_node
                        else:
                            current.zdd_node.hi = new.zdd_node
                        zdd_nodes.append(current.zdd_node)
            N[i%2].clear()
        return self.construct_canonical_zdd(zdd_nodes)

    def make_new_node(self, current: ZDDNodeInfo, i: int, x: int) -> Optional[ZDDNodeInfo]:
        v, w, weight = self.edge_list[i - 1] # e_i = (v,w,weight)

        if x == 1:
            if v in current.mate.keys() and w in current.mate.keys() and current.mate[v] == w and current.mate[w] == v:
                return None
        
        new = current.copy()
        new.zdd_node.var = i+1
        self.update_node_info(new, i, x)

        #if self.cannot_complete(new):
        #    return None

        # Check s-t path and connected components
        if self.s in new.mate.keys() and self.t in new.mate.keys() and new.mate[self.s] == self.t and new.mate[self.t] == self.s:
            # s-t path exists, check no other endpoints exist
            for u in new.mate.keys():
                if u not in (self.s, self.t) and new.mate[u] > -1 and new.mate[u] != u:
                    # Found another endpoint - invalid
                    return None
                

        for u in (v,w):
            if u in (self.s, self.t) and new.mate[u] == -1:
                return None
            elif u not in (self.s, self.t) and x == 1 and current.mate[u] == -1:
                return None
        for u in (v,w):
            if not self.frontier_masks[i][u]:
                if u not in (self.s, self.t):
                    if new.mate[u] > -1 and new.mate[u] != u:
                        return None
                    del new.mate[u]
                elif u in (self.s, self.t) and new.mate[u] == u:
                    return None
                
                
        # if current.mate[self.s] == self.t and current.mate[self.t] == self.s:
        #     return ZDDNodeInfo(defaultdict(int), 0, self.zdd.one)

        if i == self.m:
            if new.noe > self.k:
                return None
            else:
                return ZDDNodeInfo(defaultdict(int), 0, self.zdd.one)
        return new


    def update_node_info(self, current: ZDDNodeInfo, i: int, x: int):
        v, w, weight = self.edge_list[i - 1] # e_i = (v,w,weight)
        #F = self.frontier(i - 1) #F_i-1

        for u in (v, w):
            if not self.frontier_masks[i-1][u]:
                current.mate[u] = u

        if x == 1:
            current.noe += weight if weight is not None else 1

            if current.mate[v] == v and current.mate[w] > -1 and current.mate[w] != w:
                current.mate[v] = current.mate[w]
                current.mate[current.mate[w]] = v
                current.mate[w] = -1
            elif current.mate[w] == w and current.mate[v] > -1 and current.mate[v] != v:
                current.mate[w] = current.mate[v]
                current.mate[current.mate[v]] = w
                current.mate[v] = -1
            elif current.mate[v] == v and current.mate[w] == w:
                current.mate[v] = w
                current.mate[w] = v
            elif current.mate[v] > -1 and current.mate[v] != v and current.mate[w] > -1 and current.mate[w] != w:
                current.mate[current.mate[v]], current.mate[current.mate[w]] = current.mate[w], current.mate[v]
                current.mate[v] = -1
                current.mate[w] = -1
            # elif current.mate[v] == -1 or current.mate[w] == -1:
            #     current.mate[v] = -2
            #     current.mate[w] = -2


    def construct_canonical_zdd(self, N: List[ZDDNode]) -> ZDDNode:
        """Convert NodeInfo array to canonical ZDD"""
        zdd = self.zdd
            
        # Map old node IDs to new canonical nodes
        node_map = {
            id(zdd.zero): zdd.zero,
            id(zdd.one): zdd.one
        }
        
        # Process levels bottom-up (starting from m+1 to 1)
        for node in N[::-1]:
            old_node = node
            #print(old_node)
            
            #if id(old_node) in node_map:
            #    continue
                
            # Get canonical children
            try:
                lo = node_map[id(old_node.lo)]
                hi = node_map[id(old_node.hi)]
            except KeyError as e:
                print(f"Missing child node: {e}")
                print(f"Node: var={old_node.var}, lo_id={id(old_node.lo)}, hi_id={id(old_node.hi)}")
                print(f"Available nodes: {list(node_map.keys())}")
                raise
                
            # Create canonical node
            new_node = zdd.get_node(old_node.var, lo, hi)
            node_map[id(old_node)] = new_node
                
        # Return root node (first node in first non-empty level)
        print(f"Constructed ZDD with {len(node_map)} nodes.")
        if N:
            return node_map[id(N[0])]
        return zdd.zero

    # def dijsktra(self):
    #     """
    #     Perform Dijsktra's algorithm to find the shortest path from start to 
    #     every other vertex and from every vertex to target. Remove all vertices v
    #     such that shortest path from start to v + shortest path from v to target > k
    #     """
    #     graph = rx.PyGraph(multigraph=False)
    #     graph.add_nodes_from(range(self.n))
    #     graph.add_edges_from(self.edge_list)
    #     print(self.edge_list)
        
    #     start = self.s
    #     target = self.t
    #     k = self.k

    #     nodes = list(graph.node_indices())
    #     try:
    #         print(graph.get_edge_data(0, 1))
    #         self.shortest_paths_from_start = rx.dijkstra_shortest_path_lengths(graph, start, int)
    #         self.shortest_paths_from_target = rx.dijkstra_shortest_path_lengths(graph, target, int)
    #     except Exception as e:
    #         print(e)
    #         print("Error in Dijsktra's algorithm")
    #         return
       

    # def cannot_complete(self, current: ZDDNodeInfo) -> bool:
    #     if self.s not in current.mate.keys(): 
    #         return False
    #     last_vertex = current.mate[self.s]
    #     if dict(self.shortest_paths_from_target).get(last_vertex, 0) + current.noe > self.k:
    #         return True
    #     return False


# sample_graph = [(1,2,1), (1,3,1), (2,3,1), (2,4,1)] 
# construction = ZDDConstruction(sample_graph, 1, 4, 3)
# root = construction.construct_zdd()
# zdd = construction.zdd
# print(zdd.count(root))
# draw_zdd(zdd, root)
# print(construction.zdd.to_family(root))
#print(ZDDNodeInfo({1: 1, 2: 2, 3: 3}, 3, ZDDNode(1, None, None)).__hash__())

# inst = Instance(graph=rx.generators.generalized_petersen_graph(5, 2), start=1, target=4, max_length=20)
# sample_graph = [(u, v, 1) for (u, v) in inst.graph.edge_list()]
# print(sample_graph)
# mpl_draw(inst.graph, with_labels=True, edge_labels=str)
# plt.show()
# construction = ZDDConstruction(sample_graph, 1, 4, 10)
# root = construction.construct_zdd()
# zdd = construction.zdd
# print(zdd.count(root))
# draw_zdd(zdd, root)
# print(construction.zdd.to_family(root))
