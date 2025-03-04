from typing import Callable, Set, Dict, List, Tuple, Optional
from path_counter.zdd import ZDD, ZDDNode, construct_canonical_zdd
from array import array
from path_counter.frontier_mate_dict import ZDDConstruction

"""
Implementation of the frontier-based approach using an array to store the mate information.
Stores all the vertices in the array, which can be memory-inefficient for large graphs but
has no overhead for adding and removing vertices.
For detailed comments see the superclass ZDDConstruction in frontier_mate_dict.py,
which uses dictionary to store mate.
"""

class ZDDNodeInfo:
    """
    Stores mate array and number of edges for a ZDD node.
    mate[v] = v if v isolated 
    mate[v] = 0 if v has degree 2 and not endpoint of a path segment 
    mate[v] = u, if u and v are endpoints of a path segment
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


class ZDDConstructionArray(ZDDConstruction):
    zdd: ZDD
    edge_list: List[Tuple[int,int,int]] 
    s: int
    t: int
    k: int
    m: int
    n: int

    def __init__(self, edge_list: List[Tuple[int,int,int]], s:int, t:int, k:int):
        super().__init__(edge_list, s, t, k)
    
    def normalize_vertices(self, base=1):
        super().normalize_vertices(base)

    def _init_vertex_caches(self):
        super()._init_vertex_caches()
        
    def construct_zdd(self) -> ZDDNode:
        super().construct_zdd()

    def make_new_node(self, current: ZDDNodeInfo, i: int, include: bool, dummy=0, dictionary=False) -> Optional[ZDDNodeInfo]:
        super().make_new_node(current, i, include, dummy, False)

    def update_node_info(self, current: ZDDNodeInfo, i: int, include: bool, dummy=0):
        super().update_node_info(current, i, include, dummy)