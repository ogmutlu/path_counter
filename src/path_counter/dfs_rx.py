import rustworkx as rx
from path_counter.instance import Instance
from path_counter.solver import WeightedSolver

class DFSSolver(WeightedSolver):
    """
    A solver that uses Depth-First Search to find paths in an instance.
    The algorithm uses recursive DFS with backtracking to explore all possible paths
    and a path is pruned as soon as it exceeds the maximum length.
    """

    def solve(self, instance: Instance) -> int:
        return len(self.solvePaths(instance))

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
                l = G.get_edge_data(current_node, neighbor)
                if l is None:
                    l = 1
                dfs(neighbor, target, visited, current_path, current_length + l)

            current_path.pop()
            visited[current_node] = False

        visited = {node: False for node in G.node_indices()}
        dfs(u, v, visited, [], 0)

        return paths

    def solveLengths(self, instance: Instance) -> list[int]:
        G = instance.graph
        u = instance.start
        v = instance.target
        k = instance.max_length
        counts = [0] * k

        if (u==v):
            return counts

        def dfs(current_node, target, visited, current_length):
            if visited[current_node] or current_length > k:
                return

            visited[current_node] = True

            if current_node == target:
                counts[current_length - 1] += 1
                visited[current_node] = False
                return

            for neighbor in G.neighbors(current_node):
                l = G.get_edge_data(current_node, neighbor)
                if l is None:
                    l = 1
                dfs(neighbor, target, visited, current_length + l)

            visited[current_node] = False

        visited = {node: False for node in G.node_indices()}
        dfs(u, v, visited, 0)

        return counts
