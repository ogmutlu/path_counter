from typing import Callable, Set, Dict, List, Tuple, Optional
from path_counter.zdd import ZDD, ZDDNode, construct_canonical_zdd
from array import array

"""
Implementation of the frontier-based approach using an array to store the mate information.
Stores all the vertices in the array, which can be memory-inefficient for large graphs but
has no overhead for adding and removing vertices.
For detailed comments see the very similar frontier_mate_dict.py, which uses dictionary to store mate.
"""

class ZDDNodeInfo:
    """
    Stores mate array and number of edges for a ZDD node.
    """
    mate: array  # vertex -> degree
    noe: int            # number of edges
    zdd_node: ZDDNode       # the actual ZDD node

    def __init__(self, num_vertices: int, noe: int = 0, zdd_node: ZDDNode = ZDDNode()):
        self.mate = array('I', [i for i in range(num_vertices+1)]) 
        self.noe = noe
        self.zdd_node = zdd_node

    def copy(self) -> "ZDDNodeInfo":
        new = ZDDNodeInfo(len(self.mate))
        new.mate = array('I', self.mate)
        new.noe = self.noe
        new.zdd_node = ZDDNode()
        return new
    
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ZDDNodeInfo):
            return False
        return (self.zdd_node.var == other.zdd_node.var and
                self.noe == other.noe and
                self.mate.tobytes() == other.mate.tobytes())
    
    def __hash__(self) -> int:
        return hash((self.zdd_node.var, self.noe, self.mate.tobytes()))


class ZDDConstruction:
    zdd: ZDD
    edge_list: List[Tuple[int,int,int]] 
    s: int
    t: int
    k: int
    m: int
    n: int

    def __init__(self, edge_list: List[Tuple[int,int,int]], s:int, t:int, k:int):
        self.zdd = ZDD()
        self.edge_list = edge_list
        self.k = k
        self.s = s
        self.t = t
        self.m = len(self.edge_list)

        if self.edge_list:
            # Cache for frontier computation
            self.frontier_masks = [None] * (self.m + 1)
            self.normalize_vertices();
            self._init_vertex_caches()
    
    def normalize_vertices(self):
        # Extract vertices
        vertices = {v for e in self.edge_list for v in e[:2]}
        self.n = len(vertices)
        # Create rank mapping (1-based)
        vertex_to_rank = {v: i+1 for i, v in enumerate(sorted(vertices))}
        
        # Map edges
        new_edges = [(vertex_to_rank[u], vertex_to_rank[v], w) 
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
        # Initialize levels, leave N[0] untouched and start from N[1]
        N = [{}, {}]
        if self.m == 0:
            return self.zdd.zero
        zdd_nodes = []
        root = ZDDNodeInfo(self.n, 0, ZDDNode(1, None, None))
        N[1][hash(root)] = [root]

        for i in range(1, self.m + 1):
            print(f"Processing level {i}")
            for node_list in N[i%2].values():
                for current in node_list:
                    for x in (0, 1):
                        new = self.make_new_node(current, i, x)
                        if new is None:
                            new = ZDDNodeInfo(self.n, 0, self.zdd.zero)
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
            N[i%2] = {}
        return construct_canonical_zdd(self.zdd, zdd_nodes)

    def make_new_node(self, current: ZDDNodeInfo, i: int, x: int) -> Optional[ZDDNodeInfo]:
        v, w, weight = self.edge_list[i - 1] # e_i = (v,w,weight)

        if x == 1:
            if current.mate[v] == w and current.mate[w] == v:
                return None
        
        new = current.copy()
        new.zdd_node.var = i+1
        self.update_node_info(new, i, x)

        # Check s-t path and connected components
        if new.mate[self.s] == self.t and new.mate[self.t] == self.s:
            # s-t path exists, check no other endpoints exist
            for u in range(1, self.n + 1):
                if u not in (self.s, self.t) and new.mate[u] > 0 and new.mate[u] != u:
                    # Found another endpoint - invalid
                    return None

        for u in (v,w):
            if u in (self.s, self.t) and new.mate[u] == 0:
                return None
            elif u not in (self.s, self.t) and x == 1 and current.mate[u] == 0:
                return None
        for u in (v,w):
            if not self.frontier_masks[i][u]:
                if u not in (self.s, self.t):
                    if new.mate[u] > 0 and new.mate[u] != u:
                        return None
                elif u in (self.s, self.t) and new.mate[u] == u:
                    return None
                #del new.mate[u]

        if i == self.m:
            if new.noe > self.k:
                return None
            else:
                return ZDDNodeInfo(self.n, 0, self.zdd.one)
        return new


    def update_node_info(self, current: ZDDNodeInfo, i: int, x: int):
        v, w, weight = self.edge_list[i - 1] # e_i = (v,w,weight)

        if x == 1:
            current.noe += weight if weight is not None else 1

            if current.mate[v] == v and current.mate[w] > 0 and current.mate[w] != w:
                current.mate[v] = current.mate[w]
                current.mate[current.mate[w]] = v
                current.mate[w] = 0
            elif current.mate[w] == w and current.mate[v] > 0 and current.mate[v] != v:
                current.mate[w] = current.mate[v]
                current.mate[current.mate[v]] = w
                current.mate[v] = 0
            elif current.mate[v] == v and current.mate[w] == w:
                current.mate[v] = w
                current.mate[w] = v
            elif current.mate[v] > 0 and current.mate[v] != v and current.mate[w] > 0 and current.mate[w] != w:
                current.mate[current.mate[v]], current.mate[current.mate[w]] = current.mate[w], current.mate[v]
                current.mate[v] = 0
                current.mate[w] = 0