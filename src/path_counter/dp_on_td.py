from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Set, Dict, List, Tuple, Optional, FrozenSet
from enum import Enum
from itertools import combinations
import rustworkx as rx
from path_counter.instance import Instance
from path_counter.frontier import same_part, union


@dataclass
class BagState:
    valid_subsets: Dict[Tuple[FrozenSet[Tuple[int, int]], FrozenSet[Tuple[int, int]]], 
                        (Dict[int, int], List[Set[int]], List[int])]  # partial path, links -> (deg, comp, count_array)
    def count(self):
        return sum(len(count_array) if count_array != [0] else 0 for (_, _, count_array) in self.valid_subsets.values())

class BagType(Enum):
    INTRODUCE = 1
    FORGET = 2
    JOIN = 3

@dataclass
class TreeBag:
    bag_type: BagType
    vertices: List[int]
    difference: Optional[int]
    children: List[TreeBag] 

def vertex_order(a, b):
    if a < b:
        return a, b
    else:
        return b, a

@dataclass
class TreeDecomp:
    inst: Instance
    root: TreeBag

    def visit(self, visitor: Callable[[Instance, TreeBag, List[BagState]], BagState]) -> BagState:
        def post_order_dfs(visitor, bag) -> BagState:
            child_caches = []
            for child in bag.children:
                child_caches.append(post_order_dfs(visitor, child))
            return visitor(self.inst, bag, child_caches)

        return post_order_dfs(visitor, self.root)


def introduce_bag(inst, bag, previous):
    graph = inst.graph
    if previous is None:
        return BagState({(frozenset(), frozenset()): ({}, [], [0])})
    new_edges = {vertex_order(bag.difference, b) for b in bag.vertices if b != bag.difference and graph.has_edge(bag.difference, b)}
    state = previous

    for edge in new_edges:
        buffer = {}
        to_delete = []
        for partial_path, links in state.valid_subsets:
            deg, comp, count_array = add_edge_to_path(inst, state.valid_subsets[(partial_path, links)], edge)
            
            if deg is None:
                continue
            
            weight = inst.graph.get_edge_data(*edge) 
            count_array = [c + (weight if weight is not None else 1) 
                   for c in count_array if c + (weight if weight is not None else 1) <= inst.max_length]
            if len(count_array) == 0:
                #to_delete.append((partial_path, links))
                continue
            
            buffer[(frozenset(partial_path | {edge}), links)] = (deg, comp, count_array)
        
        for key in to_delete:
            del state.valid_subsets[key]
        state.valid_subsets.update(buffer)
    return state
                

def add_edge_to_path(inst, path_info, edge):
    v,w = edge
    de, co, c = path_info
    deg, comp, count_array = de.copy(), co.copy(), c.copy()

    if same_part(comp, v, w):
        return None, None, None

    for u in (v, w):
        if u not in deg:
            deg[u] = 0
            comp.append({u}) 

    deg[v] += 1
    deg[w] += 1
    union(comp, v, w)

    invalid = False
    for u in edge:
        if u in (inst.start, inst.target) and deg[u] > 1:
            invalid = True
            break
        elif u not in (inst.start, inst.target) and deg[u] > 2:
            invalid = True
            break
    if invalid:
        return None, None, None

    return deg, comp, count_array
        

def forget_bag(inst, bag, previous):
    state = previous
    buffer = state.valid_subsets.copy()
    to_delete = []
    for partial_path, links in state.valid_subsets:
        deg, comp, count_array = state.valid_subsets[(partial_path, links)]
        if bag.difference not in deg:
            continue

        if bag.difference not in (inst.start, inst.target):
            degree = deg[bag.difference]
            if degree not in (0, 2):
                to_delete.append((partial_path, links))
                continue
            del deg[bag.difference]
            comp = [{vertex for vertex in part if vertex != bag.difference} 
                               for part in comp if part != {bag.difference}]
            
            if degree == 2:
                to_remove = [edge for edge in partial_path if bag.difference in edge]
                to_remove_link = [link for link in links if bag.difference in link]
                vertices_in_edges = [vertex for edge in to_remove for vertex in edge if vertex != bag.difference]
                vertices_in_links = [vertex for link in to_remove_link for vertex in link if vertex != bag.difference]
                new_links = links

                if len(to_remove) == 2 and len(to_remove_link) == 0:    
                    new_links = frozenset(links | {vertex_order(vertices_in_edges[0], vertices_in_edges[1])})
                elif len(to_remove) == 1 and len(to_remove_link) == 1:
                    new_links = frozenset(links | {vertex_order(vertices_in_edges[0], vertices_in_links[0])})
                elif len(to_remove) == 0 and len(to_remove_link) == 2:
                    new_links = frozenset(links | {vertex_order(vertices_in_links[0], vertices_in_links[1])})
                else:
                    raise ValueError("Invalid number of edges to remove")
                
                new_partial_path = partial_path.difference(to_remove)
                new_links = new_links.difference(to_remove_link)

                if (frozenset(new_partial_path), frozenset(new_links)) in buffer:
                    count_array.extend(buffer[(frozenset(new_partial_path), frozenset(new_links))][2])

                buffer[(frozenset(new_partial_path), frozenset(new_links))] = (deg, comp, count_array)
                to_delete.append((partial_path, links))
        
        elif bag.difference in (inst.start, inst.target):
            if deg[bag.difference] != 1:
                to_delete.append((partial_path, links))
                continue
            to_remove = [edge for edge in partial_path if bag.difference in edge]
            if len(to_remove) == 0:
                continue
            other_vertex = [vertex for edge in to_remove for vertex in edge if vertex != bag.difference]
            new_links = frozenset(links | {vertex_order(bag.difference, other_vertex[0])})
            new_partial_path = partial_path.difference(to_remove)
            if (frozenset(new_partial_path), frozenset(new_links)) in buffer:
                    count_array.extend(buffer[(frozenset(new_partial_path), frozenset(new_links))][2])

            buffer[(frozenset(new_partial_path), frozenset(new_links))] = (deg, comp, count_array)
            to_delete.append((partial_path, links))

    state.valid_subsets.update(buffer)
    for key in to_delete:
        del state.valid_subsets[key]
    return state

def join_bag(inst, bag, previous):
    left_paths = previous[0].valid_subsets
    right_paths = previous[1].valid_subsets
    
    state = BagState(left_paths)
    buffer = state.valid_subsets.copy()

    for (right_edges, right_links) in right_paths:
        if len(right_links) == 0 or len(right_edges) != 0:
            continue
        for (left_edges, left_links) in left_paths:
            if left_links.intersection(right_links): # cannot be combined
                continue
            left_deg, left_comp, left_count = left_paths[(left_edges, left_links)]
            right_deg, right_comp, right_count = right_paths[(right_edges, right_links)]
            count_array = [l + r for l in left_count for r in right_count if l+r <= inst.max_length]
            if len(count_array) == 0:
                continue
            
            deg, comp = left_deg.copy(), left_comp.copy()
            invalid = False
            for v,w in right_links:
                if v in deg and w in deg and (deg[v] != 1 or deg[w] != 1):
                    invalid = True
                    break
            if invalid:
                continue   

            for link in right_links:
                deg, comp, _ = add_edge_to_path(inst, (deg, comp, count_array), link)
                if deg is None:
                    invalid = True
                    break
                left_deg, left_comp = deg, comp
            if invalid:
                continue

            new_partial_path = left_edges
            new_links = left_links | right_links

            if (frozenset(new_partial_path), frozenset(new_links)) in buffer:
                count_array.extend(buffer[(frozenset(new_partial_path), frozenset(new_links))][2])

            buffer[(frozenset(new_partial_path), frozenset(new_links))] = (deg, comp, count_array)

    state.valid_subsets.update(buffer) 
    return state
    

def visit_bag(inst, bag, children):

    if bag.bag_type == BagType.INTRODUCE:
        if len(children) == 0:
            return introduce_bag(inst, bag, None)
        else:
            return introduce_bag(inst, bag, children[0])
    elif bag.bag_type == BagType.FORGET:
        return forget_bag(inst, bag, children[0])
    elif bag.bag_type == BagType.JOIN:
        return join_bag(inst, bag, children)
    else:
        raise ValueError("Invalid bag type") 


if __name__ == "__main__":
    # G = rx.PyGraph(multigraph=False)
    # G.add_nodes_from(range(8))
    # G.add_edges_from([(a, b, 1) for (a, b) in [(0, 1), (1, 2), (1, 4), (1, 5), (2, 3), (3, 7), (4, 6), (5, 6), (6, 7)]])
    
    # r = TreeBag(BagType.FORGET, [0], 2, [TreeBag(BagType.FORGET, [0, 2], 3, [TreeBag(BagType.FORGET, [0, 2, 3], 6, [TreeBag(BagType.FORGET, [0, 2, 3, 6], 7, 
    #             [TreeBag(BagType.INTRODUCE, [0, 2, 3, 6, 7], 3, [TreeBag(BagType.FORGET, [0, 2, 6, 7], 1, [TreeBag(BagType.INTRODUCE, [0, 1, 2, 6, 7], 2, [TreeBag(BagType.FORGET, [0, 1, 6, 7], 5,
    #             [TreeBag(BagType.INTRODUCE, [0, 1, 5, 6, 7], 5, [TreeBag(BagType.FORGET, [0, 1, 6, 7], 4, [TreeBag(BagType.INTRODUCE, [0, 1, 4, 6, 7], 6, [TreeBag(BagType.INTRODUCE, [0, 1, 4, 7], 4,
    #             [TreeBag(BagType.INTRODUCE, [0, 1, 7], 1, [TreeBag(BagType.INTRODUCE, [0, 7], 7, [TreeBag(BagType.INTRODUCE, [0], 0, [])])])])])])])])])])])])])])])
    # inst = Instance(None, G, 0, 7, 10) 
    # decomp = TreeDecomp(inst, r)
    # res = decomp.visit(visit_bag)
    # print(res.counter)
    # print(res.valid_subsets)

    # Create the Petersen graph

    G = rx.PyGraph(multigraph=False)
    G.add_nodes_from(range(10))
    # Outer cycle
    outer_edges = [(0, 1, 1), (1, 2, 1), (2, 3, 1), (3, 4, 1), (4, 0, 1)]
    # Inner star
    inner_edges = [(5, 7, 1), (7, 9, 1), (9, 6, 1), (6, 8, 1), (8, 5, 1)]
    # Spokes connecting outer and inner vertices
    spoke_edges = [(0, 5, 1), (1, 6, 1), (2, 7, 1), (3, 8, 1), (4, 9, 1)]
    G.add_edges_from(outer_edges + inner_edges + spoke_edges)

    left_branch = TreeBag(BagType.INTRODUCE, vertices=[0], difference=0, children=[])
    left_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 1], difference=1, children=[left_branch])
    left_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 1, 2], difference=2, children=[left_branch])
    left_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 1, 2, 3], difference=3, children=[left_branch])
    left_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 1, 2, 3, 6], difference=6, children=[left_branch])
    left_branch = TreeBag(BagType.FORGET, vertices=[0, 2, 3, 6], difference=1, children=[left_branch])
    left_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 2, 3, 6, 7], difference=7, children=[left_branch])
    left_branch = TreeBag(BagType.FORGET, vertices=[0, 3, 6, 7], difference=2, children=[left_branch])
    left_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 3, 6, 7, 8], difference=8, children=[left_branch])

    right_branch = TreeBag(BagType.INTRODUCE, vertices=[0], difference=0, children=[])
    right_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 3], difference=3, children=[right_branch])
    right_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 3, 4], difference=4, children=[right_branch])
    right_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 3, 4, 9], difference=9, children=[right_branch])
    right_branch = TreeBag(BagType.FORGET, vertices=[0, 3, 9], difference=4, children=[right_branch])
    right_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 3, 7, 9], difference=7, children=[right_branch])
    right_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 3, 6, 7, 9], difference=6, children=[right_branch])
    right_branch = TreeBag(BagType.FORGET, vertices=[0, 3, 6, 7], difference=9, children=[right_branch])
    right_branch = TreeBag(BagType.INTRODUCE, vertices=[0, 3, 6, 7, 8], difference=8, children=[right_branch])

    join = TreeBag(BagType.JOIN, vertices=[0, 3, 6, 7, 8], difference=None, children=[left_branch, right_branch])
    join = TreeBag(BagType.FORGET, vertices=[0, 3, 7, 8], difference=6, children=[join])
    join = TreeBag(BagType.FORGET, vertices=[0, 7, 8], difference=3, children=[join])  
    join = TreeBag(BagType.INTRODUCE, vertices=[0, 5, 7, 8], difference=5, children=[join])
    join = TreeBag(BagType.FORGET, vertices=[0, 5, 7], difference=8, children=[join])
    join = TreeBag(BagType.FORGET, vertices=[0, 5], difference=7, children=[join])
    join = TreeBag(BagType.FORGET, vertices=[0], difference=5, children=[join])
    join = TreeBag(BagType.FORGET, vertices=[], difference=0, children=[join])
    #root = join
    
    
    # left_branch = TreeBag(BagType.FORGET, vertices=[0, 3, 6, 7], difference=8, children=[left_branch])
    # left_branch = TreeBag(BagType.FORGET, vertices=[0, 3, 6], difference=7, children=[left_branch])
    # left_branch = TreeBag(BagType.FORGET, vertices=[0, 3], difference=6, children=[left_branch])
    # left_branch = TreeBag(BagType.FORGET, vertices=[0], difference=3, children=[left_branch])
    
    root = join

    inst = Instance(None, G, 4, 7, 13)
    decomp = TreeDecomp(inst, root)
    res = decomp.visit(visit_bag)
    print("Petersen graph result by DP:", res.count())
    print("Petersen graph valid_subsets:")
    for key, value in res.valid_subsets.items():
        print(key, ":", value)


    from path_counter.frontier_solver import FrontierSolver
    solver = FrontierSolver(optimized="dict")
    print("Frontier result:", solver.solve(inst))
    print(solver.solvePaths(inst))
    
    import random
    for i in range(10):
        start = random.randint(0, 9)
        target = random.randint(0, 9)
        if start == target:
            continue
        length = random.randint(1, 20)
        print("Start:", start, "Target:", target, "Length:", length)
        inst = Instance(None, G, start, target, length)
        decomp = TreeDecomp(inst, root)
        res = decomp.visit(visit_bag)
        assert solver.solve(inst) == res.count()
    

    # G = rx.PyGraph(multigraph=False)
    # G.add_nodes_from(range(5))  # Nodes 1,2,3,4
    # G.remove_node(0)
    # G.add_edges_from([(1, 2, 1), (1, 3, 1), (2, 3, 1), (2, 4, 1), (3, 4, 1)])
    # inst = Instance(None, G, 1, 4, 3) 
    
    # # Path decomposition
    # r = TreeBag(BagType.INTRODUCE, [1, 2, 3], 1, [
    #     TreeBag(BagType.FORGET, [2, 3], 4, [
    #     TreeBag(BagType.INTRODUCE, [2, 3, 4], 3, [
    #     TreeBag(BagType.INTRODUCE, [2, 4], 2, [
    #     TreeBag(BagType.INTRODUCE, [4], 4, [])])])])])    
    # decomp = TreeDecomp(inst, r)
    # res = decomp.visit(visit_bag)
    # print(res.counter)

