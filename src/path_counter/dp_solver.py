from path_counter.solver import Solver
from path_counter.instance import Instance
from path_counter.dp_on_td import *
from sage.all import graphs
from sage.all import Graph
from sage.all import Integer
from sage.graphs.graph_decompositions.vertex_separation import path_decomposition, pathwidth
from sage.graphs.graph_decompositions.tree_decomposition import treewidth
import rustworkx as rx

class DPSolver(Solver):

    def solve(self, instance: Instance) -> int:
        if len(instance.graph.edge_list()) == 0:
            return 0
        G = Graph(weighted=True)
        G.add_edges(list(instance.graph.edge_list()))
        decomp = treewidth(G, algorithm='tdlib', certificate=True, nice=True)
        print(f"Created a tree decomposition with width {G.treewidth()}")
        decomp_dict = decomp.to_dictionary()
        td = self.dict_to_tree_decomp(decomp_dict, instance)
        res = td.visit(visit_bag)
        return res.count()

    def solveLengths(self, instance):
        raise NotImplementedError
    
    def solvePaths(self, instance):
        raise NotImplementedError

    def dict_to_tree_decomp(self, decomp_dict, inst):
        bag_vertices_dict = {bag: vertices for (bag, vertices) in decomp_dict}
        bag_children_dict = {}
        for (bag, _) in decomp_dict:
            children = []
            for child, _ in decomp_dict[(bag, bag_vertices_dict[bag])]:
                if child > bag:  
                    children.append(child)
            bag_children_dict[bag] = frozenset(children)
        root = 0

        def build_tree(bag_idx):
            children = [build_tree(child) for child in bag_children_dict.get(bag_idx, [])]
            current_vertices = bag_vertices_dict[bag_idx]
            if children:
                child_vertices = set(children[0].vertices)
                diff_set = set(current_vertices).symmetric_difference(child_vertices)
                if diff_set:
                    difference = diff_set.pop()
                    # Use the subset relation to decide bag type:
                    if child_vertices.issubset(current_vertices):
                        bag_type = BagType.INTRODUCE
                    else:
                        bag_type = BagType.FORGET
                elif len(children) == 2:
                    bag_type = BagType.JOIN
                    difference = None
                else:
                    bag_type = BagType.INTRODUCE
                    difference = None
            else:
                bag_type = BagType.INTRODUCE
                difference = None
            return TreeBag(bag_type, vertices=current_vertices, difference=difference, children=children)

        tree_root = build_tree(root)
        return TreeDecomp(inst, tree_root)

if __name__ == "__main__":
    from path_counter.frontier_solver import FrontierSolver
    from path_counter.simple_reducer import SimpleWeightedReducer
    instance = Instance(graph=rx.generators.generalized_petersen_graph(5, 2), start=2, target=7, max_length=30)

    solver_dp = SimpleWeightedReducer(DPSolver())

    result = solver_dp.solve(instance)
    print(result)

    
    solver_frontier = SimpleWeightedReducer(FrontierSolver())
    result = solver_frontier.solve(instance) 
    print(result)