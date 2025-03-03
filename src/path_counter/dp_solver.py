from path_counter.solver import WeightedSolver
from path_counter.instance import Instance
from path_counter.dp_on_td import visit_bag
from path_counter.tree_decomp import create_tree_decomp
import time

class DPSolver(WeightedSolver):
    """
    Solves instances through dynamic programming on a tree decomposition.
    For more information see dp_on_td.py and tree_decomp.py.
    """

    def solve(self, instance: Instance) -> int:
        if len(instance.graph.edge_list()) == 0:
            return 0
        td = create_tree_decomp(instance)
        self.end_preprocess = time.time()
        res = td.visit(visit_bag)
        return res.count()

    def solveLengths(self, instance):
        raise NotImplementedError

    def solvePaths(self, instance):
        raise NotImplementedError

    def get_prepocessing_end_time_point(self):
        return self.end_preprocess

