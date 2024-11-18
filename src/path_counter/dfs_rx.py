import rustworkx as rx
from path_counter.instance import Instance
from path_counter.solver import Solver

class DFSSolver(Solver):

    def solvePaths(self, instance: Instance) -> list[list[int]]:
        G = instance.graph
        u = instance.start
        v = instance.target
        k = instance.max_length
        paths = []

        if (u==v):
            return paths

        def dfs(current_node, target, visited, current_path, current_length):
            if visited[current_node] or current_length > k:
                return

            visited[current_node] = True
            current_path.append(current_node)

            if current_node == target:
                paths.append(list(current_path))
                visited[current_node] = False
                current_path.pop()
                return

            for neighbor in G.neighbors(current_node):
                dfs(neighbor, target, visited, current_path, current_length + 1)

            current_path.pop()
            visited[current_node] = False

        visited = {node: False for node in G.node_indices()}
        current_path = []
        dfs(u, v, visited, current_path, 0)
        
        return paths
