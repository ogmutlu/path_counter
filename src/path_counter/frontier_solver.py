from path_counter.instance import Instance
from path_counter.solver import WeightedSolver
from path_counter.frontier_mate_array import ZDDConstruction as MateArrayConstruction
from path_counter.frontier_mate_dict import ZDDConstruction as MateDictConstruction
from path_counter.frontier import ZDDConstruction
from path_counter.edge_orderer import EdgeOrderer
from path_counter.edge_orderer import PathDecompOrderer
import rustworkx as rx
import time

class FrontierSolver(WeightedSolver):
    """
    Common interface for solvers that use the frontier-based approach. The 'optimized' parameter
    can be set to 'dict' or 'array' to choose between the two implementations of the frontier.
    For any other value, the naive implementation will be used. Default is 'dict'.
    """
    def __init__(self, orderer: EdgeOrderer = PathDecompOrderer(), optimized: str = "dict"):
        self.orderer = orderer
        self.optimized = optimized

    def solve(self, instance: Instance) -> int:
        pw, edge_list = self.orderer.order_edges(instance)
        weighted_edge_list = [(u, v, instance.graph.get_edge_data(u, v)) for (u, v) in edge_list]
        #print(edge_list)
        if self.optimized == "dict":
            construction = MateDictConstruction(weighted_edge_list, instance.start, instance.target, instance.max_length)
        elif self.optimized == "array":
            construction = MateArrayConstruction(weighted_edge_list, instance.start, instance.target, instance.max_length)
        else:
            construction = ZDDConstruction(weighted_edge_list, instance.start, instance.target, instance.max_length)

        self.end_preprocess = time.time()

        root = construction.construct_zdd()
        zdd = construction.zdd
        return zdd.count(root)

    def solvePaths(self, instance: Instance) -> list[list[int]]:
        edge_list = list(instance.graph.edge_list())
        weighted_edge_list = [(u, v, instance.graph.get_edge_data(u, v)) for (u, v) in edge_list]
        construction = ZDDConstruction(weighted_edge_list, instance.start, instance.target, instance.max_length)
        root = construction.construct_zdd()
        zdd = construction.zdd
        paths = zdd.to_family(root)
        return [[edge_list[i-1] for i in path] for path in paths]

    def solveLengths(self, instance: Instance) -> list[int]:
        edge_list = list(instance.graph.edge_list())
        weighted_edge_list = [(u, v, instance.graph.get_edge_data(u, v)) for (u, v) in edge_list]
        construction = ZDDConstruction(weighted_edge_list, instance.start, instance.target, instance.max_length)
        root = construction.construct_zdd()
        zdd = construction.zdd
        paths = zdd.to_family(root)
        
        lengths = [0] * instance.max_length
        for path in paths:
            if len(path) <= instance.max_length:
                lengths[len(path)-1] += 1
                
        return lengths
    
    def get_prepocessing_end_time_point(self):
        return self.end_preprocess
    

