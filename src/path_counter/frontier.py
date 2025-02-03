from collections import defaultdict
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
    deg: defaultdict[int, int]  # vertex -> degree
    #cycle: bool          # has cycle
    #cc: int             # connected components count
    comp: List[Set[int]]  # connected components
    #vset: List[Set[int]]  # vertex set partitions
    noe: int            # number of edges

    zdd_node: ZDDNode       # the actual ZDD node

    def copy(self):
        return ZDDNodeInfo(
            deg=self.deg.copy(),
            #cycle=self.cycle,
            #cc=self.cc,
            comp=[s.copy() for s in self.comp],
            #vset=[s.copy() for s in self.vset],
            noe=self.noe,
            zdd_node=ZDDNode()
        )
    
    def __eq__(self, value):
        if not isinstance(value, ZDDNodeInfo):
            return False
        return (self.zdd_node.var == value.zdd_node.var
                and self.noe == value.noe
                and self.deg == value.deg
                and self.comp == value.comp 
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
    try:
        v_part = next(p for p in parts if v in p)
        w_part = next(p for p in parts if w in p)
    except StopIteration:
        print(f"Vertex {v} or {w} not found in partitions, parts={parts}")
    if v_part != w_part:
        parts.remove(v_part)
        parts.remove(w_part)
        parts.append(v_part | w_part)

# def frontier(i, edge_list: List[Tuple[int, int]]) -> Set[int]:
#     """Compute the i-th frontier of a graph"""
#     if i == 0 or i == len(edge_list):
#         return set()
    
#     frontier_set_1 = {v for edge in edge_list[0:i] for v in edge}
#     frontier_set_2 = {v for edge in edge_list[i:] for v in edge}
#     return frontier_set_1 & frontier_set_2


class ZDDConstruction:
    zdd: ZDD
    edge_list: List[Tuple[int,int,int]] 
    #Q: Set[int] 
    #D: Callable[[int], Set[int]]
    #C: Set[int] 
    #P: List[Set[int]] 
    k: int
    s: int
    t: int

    def __init__(self, edge_list: List[Tuple[int,int,int]], s:int, t:int, k:int):
        self.zdd = ZDD()
        self.edge_list = edge_list
        #self.Q = {0}
        #self.D = lambda v: {1} if v in (s, t) else {0, 2}
        #self.C = {1}
        #self.P = [{s, t}]
        self.k = k
        self.s = s
        self.t = t
        self.m = len(self.edge_list)
        
        # Cache for frontier computation
        self.frontiers = [set() for _ in range(self.m + 1)]
        self._init_vertex_caches()
    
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

        self.frontiers[1:self.m] = [forward_vertices[i-1] & backward_vertices[i] for i in range(1, self.m)]
    
    def frontier(self, i: int) -> Set[int]:
        """Compute i-th frontier using cached vertex sets"""
        return self.frontiers[i]
        
    def construct_zdd(self) -> ZDDNode:
        # Initialize levels, leave N[0] untouched and start from N[1]
        N = [[] for _ in range(self.m + 2)]
        if self.m == 0:
            return self.zdd.zero
        
        root = ZDDNodeInfo(defaultdict(int), [], 0, ZDDNode(1, None, None))
        N[1].append(root)

        for i in range(1, self.m + 1):
            if i==1:
                print(f"Processing level {i}")
            for current in N[i]:
                for x in (0, 1):
                    new = self.make_new_node(current, i, x)
                    if new is None:
                        new = ZDDNodeInfo(defaultdict(int), [], 0, self.zdd.zero)
                    if new.zdd_node not in (self.zdd.zero, self.zdd.one):
                        # Check for identical node
                        found = False
                        for existing in N[i + 1]:
                            if existing == new:
                               new = existing
                               found = True
                               break
                        if not found:
                            N[i + 1].append(new)
                    
                    if x == 0:
                        current.zdd_node.lo = new.zdd_node
                    else:
                        current.zdd_node.hi = new.zdd_node
        
        return self.construct_canonical_zdd(N)

    def make_new_node(self, current: ZDDNodeInfo, i: int, x: int) -> Optional[ZDDNodeInfo]:
        v, w, weight = self.edge_list[i - 1] # e_i = (v,w,weight)
        F = self.frontier(i)

        if x == 1:
            if same_part(current.comp, v, w):
                return None
        #    if 1 not in self.Q and same_part(current.comp, v, w):
        #        return None
        #    if exists(current.vset, v) and exists(current.vset, w) and not same_part(current.vset, v, w):
        #        return None
        
        new = current.copy()
        new.zdd_node.var = i+1
        self.update_node_info(new, i, x)

        #if new.deg[v] > 2 or new.deg[w] > 2:
        #    return None
        for u in (v,w):
            if u in (self.s, self.t) and new.deg[u] > 1:
                return None
            elif u not in (self.s, self.t) and new.deg[u] > 2:
                return None
        for u in (v,w):
            if u not in F:
                if u in (self.s, self.t) and new.deg[u] != 1:
                    return None
                elif u not in (self.s, self.t) and new.deg[u] not in (0, 2):
                    return None
                del new.deg[u]
                new.comp = [{vertex for vertex in part if vertex != u} 
                               for part in new.comp if part != {u}]
        # for u in (v, w):
        #     if u not in F:
        #         if new.deg[u] not in self.D(u):
        #             return None
        #         if singleton(new.comp, u):
        #             new.cc += 1
        #             #if new.cc > max(self.C):
        #             #    return None
        #             if exists(new.vset, u) and not singleton(new.vset, u):
        #                 return None
                 
        #         del new.deg[u]
        #         new.comp = [{vertex for vertex in part if vertex != u} 
        #                 for part in new.comp if part != {u}]
        #         new.vset = [{vertex for vertex in part if vertex != u} 
        #                 for part in new.vset if part != {u}]
            
        if i == self.m:
            #if new.cc not in self.C:
            #    return None
            if new.noe > self.k:
                return None
            #elif 0 not in self.Q and not new.cycle:
            #    return None
            else:
                return ZDDNodeInfo(defaultdict(int), [], 0, self.zdd.one)
        return new


    def update_node_info(self, current: ZDDNodeInfo, i: int, x: int) -> ZDDNodeInfo:
        v, w, weight = self.edge_list[i - 1] # e_i = (v,w,weight)
        F = self.frontier(i - 1) #F_i-1

        for u in (v, w):
            if u not in F:
                current.deg[u] = 0
                current.comp.append({u})
                #print(f"Adding {u} to comp")

        if x == 1:
            current.noe += weight if weight is not None else 1
            current.deg[v] += 1
            current.deg[w] += 1
            union(current.comp, v, w)

            # if same_part(current.comp, v, w):
            #     current.cycle = True
            # else:
            #     union(current.comp, v, w)
            #     if exists(current.vset, v) and exists(current.vset, w):
            #         if not same_part(current.vset, v, w):
            #             union(current.vset, v, w)
            #     elif exists(current.vset, v):
            #         for part in current.vset:
            #             if v in part:
            #                 part.add(w)
            #                 break


    def construct_canonical_zdd(self, N: List[List[ZDDNodeInfo]]) -> ZDDNode:
        """Convert NodeInfo array to canonical ZDD"""
        zdd = self.zdd
            
        # Map old node IDs to new canonical nodes
        node_map = {
            id(zdd.zero): zdd.zero,
            id(zdd.one): zdd.one
        }
        
        # Process levels bottom-up (starting from m+1 to 1)
        for level in N[::-1]:
            for node_info in level:
                old_node = node_info.zdd_node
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
        for level in N:
            if level:
                return node_map[id(level[0].zdd_node)]
        return zdd.zero

# sample_graph = [(1,2,1), (1,3,1), (2,3,1), (2,4,1)] 
# construction = ZDDConstruction(sample_graph, 1, 4, 3)
# root = construction.construct_zdd()
# zdd = construction.zdd
# print(zdd.count(root))
# draw_zdd(zdd, root)
# print(construction.zdd.to_family(root))


# inst = Instance(graph=rx.generators.generalized_petersen_graph(5, 2), start=1, target=4, max_length=10)
# sample_graph = [(u, v, 1) for (u, v) in inst.graph.edge_list()]
# construction = ZDDConstruction(sample_graph, 1, 4, 10)
# root = construction.construct_zdd()
# zdd = construction.zdd
# print(zdd.count(root))
# draw_zdd(zdd, root)
# print(construction.zdd.to_family(root))

# inst = Instance(file_path="./data/undirected/public/topologyzoo-k_o-12.col")
# edge_list = list(inst.graph.edge_list())
# counter = 1
# for u, v in edge_list:
#     inst.graph.update_edge(u, v, counter)
#     counter += 1


# print(edge_list)
# construction = ZDDConstruction(edge_list, inst.start, inst.target, inst.max_length)
# root = construction.construct_zdd()
# zdd = construction.zdd

# print(construction.zdd.to_family(root))

# print(inst)
# mpl_draw(inst.graph, with_labels=True, edge_labels=str)
# plt.show()

# solver = GraphillionSolver()
# print(solver.solve(inst)) 
# print(zdd.count(root))



