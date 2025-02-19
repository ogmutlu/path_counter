from path_counter.solver import Solver
from path_counter.instance import Instance
from path_counter.dp_on_td import *
#import sage.graphs
from sage.graphs.graph import Graph
from sage.graphs.graph_decompositions.tree_decomposition import treewidth
import rustworkx as rx
from path_counter.edge_orderer import PathDecompOrderer
from signal import signal, alarm, SIGALRM

class DPSolver(Solver):

    def solve(self, instance: Instance) -> int:
        if len(instance.graph.edge_list()) == 0:
            return 0
        G = Graph(weighted=True)
        G.add_edges(list(instance.graph.edge_list()))
        try:
            # Try using tdlib with a 10 second timeout
            class TimeoutException(Exception): pass
            def timeout_handler(signum, frame): raise TimeoutException()
            signal(SIGALRM, timeout_handler)
            alarm(10)
            
            decomp = treewidth(G, algorithm='tdlib', certificate=True, nice=True)
            print(f"Created a tree decomposition with width {G.treewidth()}")
            decomp_dict = decomp.to_dictionary()
            td = self.dict_to_tree_decomp(decomp_dict, instance)
            alarm(0)
        except (TimeoutException, Exception):
            # Fallback to a simpler algorithm if tdlib times out or fails
            print("Using path decomposition instead")
            decomp = PathDecompOrderer().sage_path_decomposition(instance.graph)[1]
            td = self.path_decomp_to_tree_decomp(decomp, instance)
        
        res = td.visit(visit_bag)
        return res.count()
    
    def get_treewidth(self, instance):
        G = Graph(weighted=True)
        G.add_edges(list(instance.graph.edge_list()))
        decomp = treewidth(G, algorithm='tdlib', certificate=True, nice=True)
        return G.treewidth()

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
    
    def path_decomp_to_tree_decomp(self, path_decomp, inst):
        """Convert a path decomposition given as a list of bags to a nice tree decomposition."""
        # Create a list to store the nice path decomposition
        nice_path_decomposition = [[]]
        path_decomp = [set(), *path_decomp, set()]
        # Process each pair of consecutive bags
        for i in range(len(path_decomp) - 1):
            current_bag = set(path_decomp[i])
            next_bag = set(path_decomp[i + 1])
            #nice_path_decomposition.append(list(current_bag))
            
            # Find all differences between current and next bag
            symmetric_diff = current_bag.symmetric_difference(next_bag)
            
            if len(symmetric_diff) >= 1:
                # Create and insert intermediate bags
                intermediate_bag = current_bag.copy()
                for vertex in symmetric_diff:
                    if vertex not in next_bag:
                        # Forget vertex
                        intermediate_bag = intermediate_bag - {vertex}
                        nice_path_decomposition.append(list(intermediate_bag))
                    else:
                        # Introduce vertex
                        intermediate_bag = intermediate_bag | {vertex}
                        nice_path_decomposition.append(list(intermediate_bag))

        tbag = TreeBag(BagType.INTRODUCE, vertices=[], difference=None, children=[])
        for i in range(len(nice_path_decomposition) - 2, -1, -1):
            type = BagType.INTRODUCE if len(nice_path_decomposition[i]) > len(nice_path_decomposition[i+1]) else BagType.FORGET
            difference = set(nice_path_decomposition[i + 1]).symmetric_difference(set(nice_path_decomposition[i])).pop() 
            tbag = TreeBag(type, vertices=nice_path_decomposition[i], difference=difference, children=[tbag])
        return TreeDecomp(inst, tbag)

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
    print(DPSolver().get_treewidth(instance))   

    print(PathDecompOrderer().sage_path_decomposition(instance.graph)[1])
    print(DPSolver().path_decomp_to_tree_decomp(PathDecompOrderer().sage_path_decomposition(instance.graph)[1], instance))