from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Set, Dict, List, Tuple, Optional
from path_counter.zdd import ZDD, ZDDNode, construct_canonical_zdd

"""
Implementation of the frontier-based approach using a dictionary to store the mate information.
That helps to dynamically add and remove vertices so that memory usage is reduced.
This is the prefered version among Python Frontier solvers.
"""

@dataclass
class ZDDNodeInfo:
    """
    Stores mate dictionary and number of edges for a ZDD node.
    mate[v] = v if v isolated 
    mate[v] = -1 if v has degree 2 and not endpoint of a path segment 
    mate[v] = u, if u and v are endpoints of a path segment
    """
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

    def normalize_vertices(self, base=0):
        """Renumber vertices to be 0-based and consecutive."""
        # Extract vertices
        vertices = {v for e in self.edge_list for v in e[:2]}
        self.n = len(vertices)
        # Create rank mapping (0-based)
        vertex_to_rank = {v: i+base for i, v in enumerate(sorted(vertices))}
        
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
        """Precompute frontier masks for each level."""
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
        """
        Construct the ZDD for the given graph. The ZDD is constructed level by level processing the edge list. 
        For every ZDD node at level i, we create two new nodes at level i+1, one with the edge e_i and one without.
        If the inclusion or exlusion of e_i leads to an invalid path, the node is not created.
        The ZDD nodes are stored in a hash table to avoid duplicates.
        """
        N = [{}, {}]  # Current and next level of ZDDInfo nodes
        if self.m == 0:
            return self.zdd.zero
        zdd_nodes = [] # Collect the actual zdd nodes here without mate
        root = ZDDNodeInfo(defaultdict(int), 0, ZDDNode(1, None, None))
        N[1][hash(root)] = [root]
        print(f"Starting construction for a graph with {self.m} edges")

        for i in range(1, self.m + 1):
            #print(f"Processing level {i}")
            for node_list in N[i%2].values():
                for current in node_list:
                    for include in (False, True):
                        new = self.make_new_node(current, i, include)
                        if new is None: # invalid path
                            new = ZDDNodeInfo(defaultdict(int), 0, self.zdd.zero)
                        if new.zdd_node not in (self.zdd.zero, self.zdd.one):
                            # Check for identical NodeInfo in hash table 
                            new_hash = hash(new)
                            if new_hash in N[(i + 1)%2]:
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
                        
                        if not include: # Not include edge, low branch of current ZDD node points to new node
                            current.zdd_node.lo = new.zdd_node
                        else: # Include edge, high branch of current ZDD node points to new node
                            current.zdd_node.hi = new.zdd_node
                        zdd_nodes.append(current.zdd_node)
            N[i%2].clear()
        return construct_canonical_zdd(self.zdd, zdd_nodes) # Construct the final ZDD using the list of zdd nodes created

    def make_new_node(self, current: ZDDNodeInfo, i: int, include: bool, dummy=-1, dictionary=True) -> Optional[ZDDNodeInfo]:
        """
        Create a new ZDD node based on the current node and the edge e_i = (v,w,weight).
        If include = 1, the edge is included, otherwise it is excluded.
        The new node is only created if the resulting path otherwise return None.
        is valid and the number of edges is less than or equal to k.
        """
        v, w, weight = self.edge_list[i-1] # e_i = (v,w,weight)

        if include:
            if v in current.mate and w in current.mate and current.mate[v] == w and current.mate[w] == v: # cycle is created
                return None
        
        new = current.copy()
        new.zdd_node.var = i+1
        self.update_node_info(new, i, include) # update mate information and number of edges for new node

        # Check s-t path and connected components
        if self.s in new.mate and self.t in new.mate and new.mate[self.s] == self.t and new.mate[self.t] == self.s:
            # s-t path exists, check no other endpoints exist
            for u in new.mate:
                if u not in (self.s, self.t) and new.mate[u] > dummy and new.mate[u] != u:
                    # Found another endpoint - invalid
                    return None
                
        for u in (v,w):
            if u in (self.s, self.t) and new.mate[u] == dummy: # start or end vertex exceeds degree 1
                return None
            elif u not in (self.s, self.t) and include and current.mate[u] == dummy: # vertex exceeds degree 2
                return None
        for u in (v,w):
            if not self.frontier_masks[i][u]:
                if u not in (self.s, self.t):
                    if new.mate[u] > dummy and new.mate[u] != u: # non-terminal vertex leaving frontier and still degree 1
                        return None
                    if dictionary:
                        del new.mate[u]
                elif u in (self.s, self.t) and new.mate[u] == u: # start or end vertex leaving frontier and still isolated
                    return None
                
        if i == self.m:
            if new.noe > self.k: # too many edges
                return None
            else:
                return ZDDNodeInfo(defaultdict(int), 0, self.zdd.one) # valid path
        return new


    def update_node_info(self, current: ZDDNodeInfo, i: int, include: bool, dummy=-1):
        """
        Update the mate information and number of edges for the new ZDD node based on the edge e_i
        and whether it is included(include=1) or not(include=0).
        """
        v, w, weight = self.edge_list[i-1] # e_i = (v,w,weight)

        for u in (v, w):
            if not self.frontier_masks[i-1][u]: # vertex entering frontier is at first isolated
                current.mate[u] = u

        if include:
            current.noe += weight if weight is not None else 1 # update number of edges

            if current.mate[v] == v and current.mate[w] > dummy and current.mate[w] != w: # v isolated, w end of path segment
                current.mate[v] = current.mate[w]
                current.mate[current.mate[w]] = v
                current.mate[w] = dummy
            elif current.mate[w] == w and current.mate[v] > dummy and current.mate[v] != v: # w isolated, v end of path segment
                current.mate[w] = current.mate[v]
                current.mate[current.mate[v]] = w
                current.mate[v] = dummy
            elif current.mate[v] == v and current.mate[w] == w: # both isolated
                current.mate[v] = w
                current.mate[w] = v
            elif current.mate[v] > dummy and current.mate[v] != v and current.mate[w] > dummy and current.mate[w] != w: # both ends of path segments
                current.mate[current.mate[v]], current.mate[current.mate[w]] = current.mate[w], current.mate[v]
                current.mate[v] = dummy
                current.mate[w] = dummy