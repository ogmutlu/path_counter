from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Set, Dict, List, Tuple, Optional
from enum import Enum

import rustworkx as rx

@dataclass
class PathSegmentNode:
    vertices: List[int]
    used_vertices: Set[int]
    count: int
    left: Optional[Tuple[int, int, List[PathSegmentNode]]]
    right: Optional[Tuple[int, int, List[PathSegmentNode]]]
    conflicts: List[Tuple[PathSegmentNode, PathSegmentNode]]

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

@dataclass
class TreeDecomp:
    graph: rx.PyGraph
    root: TreeBag

    def visit[Cache](self, visitor: Callable[[rx.PyGraph, TreeBag, List[Cache]], Cache]) -> Cache:
        def post_order_dfs(visitor, bag) -> Cache:
            child_caches = []
            for child in bag.children:
                child_caches.append(post_order_dfs(visitor, child))
            return visitor(self.graph, bag, child_caches)

        return post_order_dfs(visitor, self.root)

#@dataclass
#class PathCache:
#    paths: Dict[Tuple[int, int], List[PathSegmentNode]]

def visit_bag(graph, bag, children):
    if bag.bag_type == BagType.INTRODUCE:
        if len(children) == 0:
            return introduce_bag(graph, bag, None)
        else:
            return introduce_bag(graph, bag, children[0])
    elif bag.bag_type == BagType.FORGET:
        return forget_bag(graph, bag, children[0])
    elif bag.bag_type == BagType.JOIN:
        return join_bag(graph, bag, children)
    else:
        raise ValueError("Invalid bag type")

def vertex_order(a, b):
    if a < b:
        return a, b
    else:
        return b, a

def introduce_bag(graph, bag, previous):
    if previous is None:
        return {}
    new_cache = {}
    new_vertex = bag.difference
    for i, v in enumerate(bag.vertices):
        for w in bag.vertices[i + 1:]:
            new_cache[vertex_order(v, w)] = []
    neighbors = graph.neighbors(new_vertex)
    bag_neighbors = [vertex for vertex in bag.vertices if vertex in neighbors]
    for i, v in enumerate(bag_neighbors):
        # v_i - v_n
        a, b = vertex_order(new_vertex, v)
        seg = PathSegmentNode([a, b], {a, b}, 1, None, None, [])
        new_cache[(a, b)].append(seg)
        for x in bag.vertices:
            if x in [v, new_vertex]:
                continue
            # v_i -/- v_j - v_n
            a, b = vertex_order(v, x)
            if len(previous[(a, b)]) == 0:
                continue
            c, d = vertex_order(x, new_vertex)
            union = {c, v, d}.union(*[seg.used_vertices for seg in previous[(a, b)]])
            count = sum([seg.count for seg in previous[(a, b)]])
            if count == 0:
                continue
            left = (v, x, previous[(a, b)]) if x == d else (x, v, previous[(a, b)])
            seg = PathSegmentNode([c, v, d], union, count, left, None, [])
            new_cache[(c, d)].append(seg)
            for w in bag_neighbors:
                if w in [v, x]:
                    continue
                # v_i -/- v_j - v_n - v_k
                e, f = vertex_order(x, w)
                path = [x, v, new_vertex, w] if x == e else [w, new_vertex, v, x]
                filtered = filter_segments(previous[(a, b)], w)
                union = {x, v, new_vertex, w}.union(*[seg.used_vertices for seg in filtered])
                count = sum([seg.count for seg in filtered])
                if count > 0:
                    left = (x, v, filtered) if x == e else (v, x, filtered)
                    seg = PathSegmentNode(path, union, count, left, None, [])
                    new_cache[(e, f)].append(seg)
        for w in bag_neighbors[i+1:]:
            if v == w:
                continue
            # v_i - v_n - v_j
            a, b = vertex_order(v, w)
            seg = PathSegmentNode([a, new_vertex, b], {a, new_vertex, b}, 1, None, None, [])
            new_cache[(a, b)].append(seg)
    # v_i -/- v_j - v_n - v_k -/- v_l
    for i, v in enumerate(bag.vertices):
        if v == new_vertex or v in bag_neighbors:
            continue
        for w in bag.vertices[i+1:]:
            if w == new_vertex or w in bag_neighbors:
                continue
            for x in bag_neighbors:
                for y in bag_neighbors:
                    if x == y:
                        continue
                    a, b = vertex_order(v, x)
                    c, d = vertex_order(y, w)
                    if len(previous[(a,b)]) == 0 or len(previous[(c,d)]) == 0:
                        continue
                    e, f = vertex_order(v, w)
                    filtered_left = filter_segments(filter_segments(previous[(a,b)],y),w)
                    filtered_right = filter_segments(filter_segments(previous[(c,d)],x),v)
                    all_used_left = set().union(*[s.used_vertices for s in filtered_left])
                    all_used_right = set().union(*[s.used_vertices for s in filtered_right])
                    conflicts = all_used_left.intersection(all_used_right)
                    clean_left, clean_right = filtered_left, filtered_right
                    for conflict in conflicts:
                        clean_left = filter_segments(clean_left, conflict)
                        clean_right = filter_segments(clean_right, conflict)
                    union = set([v, x, new_vertex, y, w]).union(*[s.used_vertices for s in clean_left]).union(*[s.used_vertices for s in clean_right])
                    count = sum([s.count for s in filtered_left]) * sum([s.count for s in filtered_right])
                    if count > 0:
                        seg = PathSegmentNode([v,x,new_vertex,y,w] if v == e else [w, y, new_vertex, x, v],
                                              union, count, (v, x, clean_left), (y, w, clean_right), [])
                        new_cache[(e,f)].append(seg)
                    for conflict in conflicts:
                        left_without = filter_segments(filtered_left, conflict)
                        left_with = filter_with(filtered_left, conflict)
                        right_without = filter_segments(filtered_right, conflict)
                        right_with = filter_with(filtered_right, conflict)
                        union = set([v, x, new_vertex, y, w]).union(*[s.used_vertices for s in left_without]).union(*[s.used_vertices for s in right_with])
                        count = sum([s.count for s in left_without]) * sum([s.count for s in right_with])
                        if count > 0:
                            seg = PathSegmentNode([v,x,new_vertex,y,w] if v == e else [w, y, new_vertex, x, v],
                                                  union, count, (v, x, left_without), (y, w, right_with), [])
                            new_cache[(e,f)].append(seg)
                        union = set([v, x, new_vertex, y, w]).union(*[s.used_vertices for s in left_with]).union(*[s.used_vertices for s in right_without])
                        count = sum([s.count for s in left_with]) * sum([s.count for s in right_without])
                        if count > 0:
                            seg = PathSegmentNode([v,x,new_vertex,y,w] if v == e else [w, y, new_vertex, x, v],
                                                  union, count, (v, x, left_with), (y, w, right_without), [])
                            new_cache[(e,f)].append(seg)
    for a, b in new_cache:
        if new_vertex not in [a, b]:
            new_cache[(a, b)].extend(previous[(a, b)])
    return new_cache

def forget_bag(graph, bag, previous):
    forgotten = bag.difference
    for vertex in bag.vertices:
        a, b = vertex_order(vertex, forgotten)
        del previous[(a, b)]
    return previous

def join_bag(graph, bag, previous):
    cache = previous[0]
    for a, b in cache:
        cache[(a, b)].extend(filter_only(previous[1][(a, b)]))

def filter_segments(segments: List[PathSegmentNode], vertex):
    filtered = []
    for seg in segments:
        if vertex in seg.vertices:
            continue
        elif vertex not in seg.used_vertices:
            filtered.append(seg)
        else:
            filtered_left = filter_segments(seg.left[2], vertex) if seg.left is not None else None
            filtered_right = filter_segments(seg.right[2], vertex) if seg.right is not None else None
            union = set(seg.vertices).union(*[s.used_vertices for s in (filtered_left if filtered_left is not None else [])]).union(*[s.used_vertices for s in (filtered_right if filtered_right is not None else [])])
            count = (sum([s.count for s in filtered_left]) if filtered_left is not None else 1) * (sum([s.count for s in filtered_right]) if filtered_right is not None else 1)
            if count == 0:
                continue
            new_seg = PathSegmentNode(seg.vertices, union, count, filtered_left, filtered_right, seg.conflicts)
            filtered.append(new_seg)
    return filtered

def filter_with(segments: List[PathSegmentNode], vertex):
    filtered = []
    for seg in segments:
        if vertex in seg.vertices:
            filtered.append(seg)
        elif vertex not in seg.used_vertices:
            continue
        else:
            filtered_left = filter_without(seg.left[2], vertex) if seg.left is not None else None
            filtered_right = filter_without(seg.right[2], vertex) if seg.right is not None else None
            union = set(seg.vertices).union(*[s.used_vertices for s in (filtered_left if filtered_left is not None else [])]).union(*[s.used_vertices for s in (filtered_right if filtered_right is not None else [])])
            count = (sum([s.count for s in filtered_left]) if filtered_left is not None else 1) * (sum([s.count for s in filtered_right]) if filtered_right is not None else 1)
            if count == 0:
                continue
            new_seg = PathSegmentNode(seg.vertices, union, count, filtered_left, filtered_right, seg.conflicts)
            filtered.append(new_seg)
    return filtered

def filter_only(segments: List[PathSegmentNode], vertices):
    filtered = []
    v_set = set(vertices)
    for seg in segments:
        if seg.used_vertices.issubset(v_set):
            continue
        elif seg.used_vertices.isdisjoint(v_set):
            filtered.append(seg)
        else:
            filtered_left = filter_only(seg.left[2], vertex) if seg.left is not None else None
            filtered_right = filter_only(seg.right[2], vertex) if seg.right is not None else None
            filtered_count = (filtered_left)
            union = set(seg.vertices).union(*[s.used_vertices for s in filtered_left]).union(*[s.used_vertices for s in filtered_right])
            count = (sum([s.count for s in filtered_left]) if filtered_left is not None else 1) * (sum([s.count for s in filtered_right]) if filtered_right is not None else 1)
            if count == 0:
                continue
            new_seg = PathSegmentNode(seg.vertices, union, count, filtered_left, filtered_right, seg.conflicts)
            filtered.append(new_seg)
    return filtered

if __name__ == "__main__":
    G = rx.PyGraph(multigraph=False)
    G.add_nodes_from(range(8))
    G.add_edges_from([(a, b, 1) for (a, b) in [(0, 1), (1, 2), (1, 4), (1, 5), (2, 3), (3, 7), (4, 6), (5, 6), (6, 7)]])
    
    r = TreeBag(BagType.INTRODUCE, [0, 2, 3, 6, 7], 3, [TreeBag(BagType.FORGET, [0, 2, 6, 7], 1, [TreeBag(BagType.INTRODUCE, [0, 1, 2, 6, 7], 2, [TreeBag(BagType.FORGET, [0, 1, 6, 7], 5,
                [TreeBag(BagType.INTRODUCE, [0, 1, 5, 6, 7], 5, [TreeBag(BagType.FORGET, [0, 1, 6, 7], 4, [TreeBag(BagType.INTRODUCE, [0, 1, 4, 6, 7], 6, [TreeBag(BagType.INTRODUCE, [0, 1, 4, 7], 4,
                [TreeBag(BagType.INTRODUCE, [0, 1, 7], 1, [TreeBag(BagType.INTRODUCE, [0, 7], 7, [TreeBag(BagType.INTRODUCE, [0], 0, [])])])])])])])])])])])
    decomp = TreeDecomp(G, r)
    res = decomp.visit(visit_bag)
    print(sum([s.count for s in res[(0, 7)]]))
