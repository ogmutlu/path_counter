from path_counter.solver import Solver
from path_counter.instance import Instance
from path_counter.node_dp import visit_bag
from path_counter.tree_decomp import *

class NodeDPSolver(Solver):
    """
    Solves instances using a node-based DP on a tree decomposition.
    """

    def solve(self, instance: Instance) -> int:
        if instance.graph.num_edges() == 0:
            return 0
        td = create_tree_decomp(instance)
        NodeDPSolver._adapt_tree_decomp(td)
        res = td.visit(visit_bag)
        return sum([s.count for s in res[vertex_order(instance.start, instance.target)]])

    def _adapt_tree_decomp(td : TreeDecomp):
        def force_into_bags(vertex, bag):
            if bag.bag_type == BagType.INTRODUCE and bag.difference == vertex:
                return bag
            elif bag.bag_type == BagType.FORGET and bag.difference == vertex:
                return bag.children[0]
            else:
                if vertex not in bag.vertices:
                    bag.vertices.append(vertex)
                for i in range(len(bag.children)):
                    bag.children[i] = force_into_bags(vertex, child)
                return bag
        td.root = force_into_bags(td.inst.target, force_into_bags(td.inst.start, td.root))
