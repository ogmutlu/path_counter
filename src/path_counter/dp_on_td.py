from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Set, Dict, List, Tuple, Optional, FrozenSet
from itertools import combinations
import rustworkx as rx
from path_counter.tree_decomp import *
from path_counter.instance import Instance
from path_counter.frontier import same_part, union

"""
Implementation of dynamic programming on tree decompositions for path counting.
"""

@dataclass
class BagState:
    """
    Every bag has a dictionary. The keys are tuples of two sets:
    1. A subset of edges in the current bag
    2. A subset of links between the vertices in the current bag (that are connected via vertices that are forgotten)
    The values saved in the dictionary for every key to keep track of its status are the following:
    1. The degree of every vertex in the current bag
    2. The connected components of the current bag
    3. The count array that keeps track of the lengths of partial paths that can be formed with the subsets of edges and links,
        e.g. a count array of [2, 2, 3] means that there are two partial paths have length 2 and one partial path has length 3. 
    """
    valid_subsets: Dict[Tuple[FrozenSet[Tuple[int, int]], FrozenSet[Tuple[int, int]]], 
                        (Dict[int, int], List[Set[int]], List[int])]  # edges, links -> (deg, comp, count_array)
    def count(self):
        return sum(len(count_array) if count_array != [0] else 0 for (_, _, count_array) in self.valid_subsets.values())


def introduce_bag(inst, bag, previous):
    """
    Add new edges appeared in the current bag one by one to the current valid subsets, whenever valid.
    """
    graph = inst.graph
    if previous is None:
        return BagState({(frozenset(), frozenset()): ({}, [], [0])})
    new_edges = {vertex_order(bag.difference, b) for b in bag.vertices if b != bag.difference and graph.has_edge(bag.difference, b)}
    state = previous

    for edge in new_edges:
        buffer = {}
        for partial_path, links in state.valid_subsets:
            # check if the edge can be added to the partial path
            deg, comp, count_array = add_edge_to_path(inst, state.valid_subsets[(partial_path, links)], edge) 
            
            if deg is None: # edge cannot be added
                continue
            
            weight = inst.graph.get_edge_data(*edge) 
            count_array = [c + (weight if weight is not None else 1) 
                   for c in count_array if c + (weight if weight is not None else 1) <= inst.max_length] # update count array
            if len(count_array) == 0: # do not add edge otherwise max length is exceeded
                continue
            
            buffer[(frozenset(partial_path | {edge}), links)] = (deg, comp, count_array)
    
        state.valid_subsets.update(buffer)
    return state
                

def add_edge_to_path(inst, path_info, edge):
    """
    Try adding the edge to the partial path. If it is not possible, return None,None,None ,
    otherwise return the updated degree, components and count array
    """
    v,w = edge
    de, co, c = path_info
    deg, comp, count_array = de.copy(), co.copy(), c.copy()

    if same_part(comp, v, w): # cycle is formed
        return None, None, None

    for u in (v, w): # introduce vertex to degree array and components
        if u not in deg:
            deg[u] = 0
            comp.append({u}) 

    deg[v] += 1
    deg[w] += 1
    union(comp, v, w) # merge components of v and w

    invalid = False
    for u in edge:
        if u in (inst.start, inst.target) and deg[u] > 1: # start or target vertex exceeds degree 1
            invalid = True
            break
        elif u not in (inst.start, inst.target) and deg[u] > 2: # other vertex exceeds degree 2
            invalid = True
            break
    if invalid:
        return None, None, None

    return deg, comp, count_array
        

def forget_bag(inst, bag, previous):
    """
    The forgotten vertex is eliminated from the valid subsets to keep runtime FPT. 
    The partial path is pruned if the removal does not comply with degree constraints.
    Otherwise links are added to the partial path to keep track of the connections.
    """
    state = previous
    buffer = state.valid_subsets.copy()
    to_delete = []
    for partial_path, links in state.valid_subsets:
        deg, comp, count_array = state.valid_subsets[(partial_path, links)]
        if bag.difference not in deg: # forgotten vertex is not in the partial path
            continue

        if bag.difference not in (inst.start, inst.target):
            degree = deg[bag.difference]
            if degree not in (0, 2): # non-terminal vertex has degree different than 0 or 2, prune
                to_delete.append((partial_path, links))
                continue
            del deg[bag.difference]
            comp = [{vertex for vertex in part if vertex != bag.difference} 
                               for part in comp if part != {bag.difference}] # update connected components
            
            if degree == 2:
                to_remove = [edge for edge in partial_path if bag.difference in edge]
                to_remove_link = [link for link in links if bag.difference in link]
                vertices_in_edges = [vertex for edge in to_remove for vertex in edge if vertex != bag.difference]
                vertices_in_links = [vertex for link in to_remove_link for vertex in link if vertex != bag.difference]
                new_links = links

                if len(to_remove) == 2 and len(to_remove_link) == 0: 
                    # remove two edges incident to the forgotten vertex and add a link between the remining two vertices in those edges   
                    new_links = frozenset(links | {vertex_order(vertices_in_edges[0], vertices_in_edges[1])})
                elif len(to_remove) == 1 and len(to_remove_link) == 1:
                    # remove an edge and a link incident to the forgotten vertex and add a link between the remaining vertex in the edge and the vertex in the link
                    new_links = frozenset(links | {vertex_order(vertices_in_edges[0], vertices_in_links[0])})
                elif len(to_remove) == 0 and len(to_remove_link) == 2: 
                    # remove two links incident to the forgotten vertex and add a link between the remaining two vertices in those links
                    new_links = frozenset(links | {vertex_order(vertices_in_links[0], vertices_in_links[1])})
                else:
                    raise ValueError("Invalid number of edges to remove")
                
                new_partial_path = partial_path.difference(to_remove)
                new_links = new_links.difference(to_remove_link)

                if (frozenset(new_partial_path), frozenset(new_links)) in buffer: # store the identical valid subsets together, update count array
                    count_array.extend(buffer[(frozenset(new_partial_path), frozenset(new_links))][2])

                buffer[(frozenset(new_partial_path), frozenset(new_links))] = (deg, comp, count_array)
                to_delete.append((partial_path, links))
        
        elif bag.difference in (inst.start, inst.target):
            if deg[bag.difference] != 1: # terminal vertex has degree different than 1, prune
                to_delete.append((partial_path, links))
                continue
            to_remove = [edge for edge in partial_path if bag.difference in edge]
            if len(to_remove) == 0:
                continue
            other_vertex = [vertex for edge in to_remove for vertex in edge if vertex != bag.difference]
            # do not forget terminal vertex, add a link between the terminal vertex and the other vertex in the edge to be removed
            new_links = frozenset(links | {vertex_order(bag.difference, other_vertex[0])}) 
            new_partial_path = partial_path.difference(to_remove)
            if (frozenset(new_partial_path), frozenset(new_links)) in buffer: # store the identical valid subsets together, update count array
                    count_array.extend(buffer[(frozenset(new_partial_path), frozenset(new_links))][2])

            buffer[(frozenset(new_partial_path), frozenset(new_links))] = (deg, comp, count_array)
            to_delete.append((partial_path, links))

    state.valid_subsets = buffer
    for key in to_delete:
        del state.valid_subsets[key]
    return state

def join_bag(inst, bag, previous):
    """
    Created new versions of the partial paths in the left branch updated with the links found in the right branch if possible.
    """
    left_paths = previous[0].valid_subsets
    right_paths = previous[1].valid_subsets
    
    state = BagState(left_paths)
    buffer = state.valid_subsets.copy()

    for (right_edges, right_links) in right_paths:
        # if no links in the right branch no need to combine, edges already present in the left branch having the same bag
        # only from the right branch only those partial paths with no edges between vertices in current bag can be considered
        if len(right_links) == 0 or len(right_edges) != 0: 
            continue
        for (left_edges, left_links) in left_paths:
            if left_links.intersection(right_links): # cannot be combined, different vertices must be forgotten to have the same link -> cycle
                continue
            left_deg, left_comp, left_count = left_paths[(left_edges, left_links)]
            right_deg, right_comp, right_count = right_paths[(right_edges, right_links)]
            count_array = [l + r for l in left_count for r in right_count if l+r <= inst.max_length] # update count array
            if len(count_array) == 0: 
                continue
            
            deg, comp = left_deg.copy(), left_comp.copy()
            invalid = False
            for v,w in right_links:
                if v in deg and w in deg and (deg[v] != 1 or deg[w] != 1): # link must connect two vertices with degrees 1 
                    invalid = True
                    break
            if invalid:
                continue   

            for link in right_links:
                # try to add link to the partial path, same logic as adding an edge can be used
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

    state.valid_subsets = buffer 
    return state
    

def visit_bag(inst, bag, children):
    """
    Visit function to be used in the tree decomposition traversal from bottom to top. 
    For TreeDecomp.visit see tree_decomp.py.
    """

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
    graph=rx.generators.generalized_petersen_graph(5, 2)

    from path_counter.frontier_solver import FrontierSolver
    solver = FrontierSolver(optimized="dict")
    import random
    for i in range(10):
        start = random.randint(0, 9)
        target = random.randint(0, 9)
        if start == target:
            continue
        length = random.randint(1, 20)
        print("Start:", start, "Target:", target, "Length:", length)
        inst = Instance(None, graph, start, target, length)
        
        td = create_tree_decomp(inst)
        res = td.visit(visit_bag)
        print(res.count())
        #assert solver.solve(inst) == res.count()


