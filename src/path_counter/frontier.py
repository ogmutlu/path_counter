from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Set, Dict, List, Tuple, Optional
from zdd import ZDD, ZDDNode

@dataclass
class ZDDNodeInfo:
    deg: Dict[int, int]  # vertex -> degree
    cycle: bool          # has cycle
    cc: int             # connected components count
    comp: List[Set[int]]  # connected components
    vset: List[Set[int]]  # vertex set partitions
    noe: int            # number of edges

    zdd_node: ZDDNode       # the actual ZDD node

    def copy(self):
        return ZDDNodeInfo(
            deg=self.deg.copy(),
            cycle=self.cycle,
            cc=self.cc,
            comp=[s.copy() for s in self.comp],
            vset=[s.copy() for s in self.vset],
            noe=self.noe,
            zdd_node=ZDDNode()
        )
    

def same_part(parts: List[Set[int]], v: int, w: int) -> bool:
    """Check if vertices v,w are in same partition"""
    for part in parts:
        if v in part and w in part:
            return True
    return False

def exists(parts: List[Set[int]], v: int) -> bool:
    """Check if vertex exists in any partition"""
    return any(v in part for part in parts)

def singleton(parts: List[Set[int]], v: int) -> bool:
    """Check if vertex is in a singleton partition"""
    return any(part == {v} for part in parts)

def union(parts: List[Set[int]], v: int, w: int):
    """Merge partitions containing v and w"""
    v_part = next(p for p in parts if v in p)
    w_part = next(p for p in parts if w in p)
    if v_part != w_part:
        parts.remove(v_part)
        parts.remove(w_part)
        parts.append(v_part | w_part)

def frontier(i, edge_list: List[Tuple[int, int]]) -> Set[int]:
    """Compute the i-th frontier of a graph"""
    if i == 0 or i == len(edge_list):
        return set()
    
    frontier_set_1 = {v for edge in edge_list[0:i] for v in edge}
    frontier_set_2 = {v for edge in edge_list[i:] for v in edge}
    return frontier_set_1 & frontier_set_2





class ZDDConstruction:
    zdd: ZDD
    edge_list: List[Tuple[int,int]] 
    Q: Set[int] 
    D: Callable[[int], Set[int]]
    C: Set[int] 
    P: List[Set[int]] 
    k: int
    s: int
    t: int

    def __init__(self, edge_list: List[Tuple[int,int]], k: int, s:int, t:int):
        self.zdd = ZDD()
        self.edge_list = edge_list
        self.Q = {0}
        self.D = lambda v: {1} if v in (s, t) else {0, 2}
        self.C = {1}
        self.P = [{s, t}]
        self.k = k
        self.s = s
        self.t = t
        self.m = len(self.edge_list)
        
    def construct_zdd(self):
        # Initialize levels, leave N[0] untouched and start from N[1]
        N = [[] for _ in range(self.m + 2)]
        root = ZDDNodeInfo(defaultdict(int), False, 0, [], self.P, 0, ZDDNode(1, None, None))
        N[1].append(root)

        for i in range(1, self.m + 1):
            for current in N[i]:
                if current.zdd_node.id == 3:
                    pass

                for x in (0, 1):
                    new = self.make_new_node(current, i, x)
                    if new is None:
                        new = ZDDNodeInfo(defaultdict(int), False, 0, [], [], 0, self.zdd.zero)
                    if new.zdd_node not in (self.zdd.zero, self.zdd.one):
                        # Check for identical node
                        found = False
                        for existing in N[i + 1]:
                            if existing.zdd_node == new.zdd_node:
                                new = existing
                                found = True
                                break
                        if not found:
                            N[i + 1].append(new)
                    
                    if x == 0:
                        current.zdd_node.lo = new.zdd_node
                    else:
                        current.zdd_node.hi = new.zdd_node

                #current.zdd_node = self.zdd.get_node(current.zdd_node.var, current.zdd_node.lo, current.zdd_node.hi)
        
        return N, root

    def make_new_node(self, current: ZDDNodeInfo, i: int, x: int) -> Optional[ZDDNodeInfo]:
        v, w = self.edge_list[i - 1] # e_i = (v,w)
        F = frontier(i, self.edge_list)

        if x == 1:
            if 1 not in self.Q and same_part(current.comp, v, w):
                return None
            if exists(current.vset, v) and exists(current.vset, w) and not same_part(current.vset, v, w):
                return None
        
        new = current.copy()
        new.zdd_node.var = i+1
        self.update_node_info(new, i, x)

        if new.deg[v] > 2 or new.deg[w] > 2:
            return None

        forget = []

        for u in (v, w):
            if u not in F:
                if new.deg[u] not in self.D(u):
                    return None
                if singleton(new.comp, u):
                    new.cc += 1
                    #if new.cc > max(self.C):
                    #    return None
                    if exists(new.vset, u) and not singleton(new.vset, u):
                        return None
                #forget.append(u) 
                del new.deg[u]
                new.comp = [{vertex for vertex in part if vertex != u} 
                        for part in new.comp if part != {u}]
                new.vset = [{vertex for vertex in part if vertex != u} 
                        for part in new.vset if part != {u}]
        #for u in forget:
            
            
        if i == self.m:
            #if new.cc not in self.C:
            #    return None
            if new.noe > self.k:
                return None
            elif 0 not in self.Q and not new.cycle:
                return None
            else:
                return ZDDNodeInfo(defaultdict(int), False, 0, [], [], 0, self.zdd.one)
        return new


    def update_node_info(self, current: ZDDNodeInfo, i: int, x: int) -> ZDDNodeInfo:
        v, w = self.edge_list[i - 1] # e_i = (v,w)
        F = frontier(i - 1, self.edge_list) #F_i-1

        for u in (v, w):
            if u not in F:
                current.deg[u] = 0
                current.comp.append({u})

        if x == 1:
            current.noe += 1
            current.deg[v] += 1
            current.deg[w] += 1

            if same_part(current.comp, v, w):
                current.cycle = True
            else:
                union(current.comp, v, w)
                if exists(current.vset, v) and exists(current.vset, w):
                    if not same_part(current.vset, v, w):
                        union(current.vset, v, w)
                elif exists(current.vset, v):
                    for part in current.vset:
                        if v in part:
                            part.add(w)
                            break






sample_graph = [(1,2), (1,3), (2,3), (3,4)] 
construction = ZDDConstruction(sample_graph, 3, 1, 4)
N, root = construction.construct_zdd()
#print(zdd.nodes.keys())
zdd = ZDD()
print(len(N))
for n in N[::-1]:
    for node in n:
        print(node.zdd_node)
        #node.zdd_node = zdd.get_node(
        #                            node.zdd_node.var, 
        #                            zdd.get_node(node.zdd_node.lo.var, node.zdd_node.lo.lo, node.zdd_node.lo.hi), 
        #                            zdd.get_node(node.zdd_node.hi.var, node.zdd_node.hi.lo, node.zdd_node.hi.hi)
        #                            )
        #print(node.zdd_node)
        
print(N[1][0].zdd_node.lo.hi.lo.hi)
print(N[1][0].zdd_node.hi.lo.hi.hi)
  








