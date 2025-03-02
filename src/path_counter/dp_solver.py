from path_counter.solver import WeightedSolver
from path_counter.instance import Instance
from path_counter.dp_on_td import visit_bag
from path_counter.tree_decomp import create_tree_decomp
import time

class DPSolver(WeightedSolver):

    def solve(self, instance: Instance) -> int:
        if len(instance.graph.edge_list()) == 0:
            return 0
        td = create_tree_decomp(instance)
        self.end_preprocess = time.time()
        res = td.visit(visit_bag)
        return res.count()
    
    #def get_treewidth(self, instance):
    #    G = Graph(weighted=True)
    #    G.add_edges(list(instance.graph.edge_list()))
    #    decomp = treewidth(G, algorithm='tdlib', certificate=True, nice=True)
    #    return G.treewidth()

    def solveLengths(self, instance):
        raise NotImplementedError
    
    def solvePaths(self, instance):
        raise NotImplementedError
    
    def get_prepocessing_end_time_point(self):
        return self.end_preprocess


if __name__ == "__main__":
    import rustworkx as rx
    from path_counter.frontier_solver import FrontierSolver
    from path_counter.simple_reducer import SimpleWeightedReducer

    
    instance = Instance(graph=rx.generators.generalized_petersen_graph(5, 2), start=2, target=7, max_length=30)

    solver_dp = SimpleWeightedReducer(DPSolver())

    result = solver_dp.solve(instance)
    print(result)

    
    solver_frontier = SimpleWeightedReducer(FrontierSolver())
    result = solver_frontier.solve(instance) 
    print(result)
    print(DPSolver().get_treewidth(instance))   

    print(PathDecompOrderer().sage_path_decomposition(instance.graph)[1])
    print(DPSolver().path_decomp_to_tree_decomp(PathDecompOrderer().sage_path_decomposition(instance.graph)[1], instance))
