from math import comb
import numpy as np
import rustworkx as rx
from path_counter.instance import Instance
from path_counter.solver import Solver

class GridSolver(Solver):
    """
    Solves a given grid graph. Uses the fact that min. distance between points on a grid is
    already known and the number of shortest paths between two points with distance (x, y) is 
    x+y over x.
    """

    def __init__(self, rows=0, cols=0):
        import numpy as np
        from math import comb
        from collections import defaultdict
        self.rows = rows
        self.cols = cols
        

    def solvePaths(self, instance: Instance) -> list[list[int]]:
        raise NotImplementedError
    
    def solveLengths(self, instance: Instance) -> list[int]:
        """
        Expects the input graph to be isomorphic to rx.generators.grid_graph(rows, cols)

        Counts iteratively paths of length i from 1 to k. DFS stops if the the remaining_length
        is equal to the shortest distance and the combinatorial equality is used.  
        """
        G = rx.generators.grid_graph(self.rows, self.cols)

        if not rx.is_isomorphic(instance.graph, G):
            raise ValueError("Input graph is not a grid graph with correct dimensions")

        u = instance.start
        v = instance.target
        k = instance.max_length
    
        subgrids = [self.get_subgrid(node, v, self.rows, self.cols) for node in list(G.node_indices())]

        end_loc = self.index_to_loc(v, self.cols)

        def dfs(node, remaining_length, visited):
            """
            DFS to count simple paths from `node` to `end` with at most `remaining_length`.
            """
            (x, y) = self.index_to_loc(node, self.cols)
            distance_to_target = self.manhattan_distance(x, y, end_loc[0], end_loc[1])

            if distance_to_target%2 != remaining_length%2: #Check parity
                return 0

            if remaining_length < distance_to_target or remaining_length == distance_to_target+1:
                return 0

            if node == v and remaining_length == 0:
                return 1

            if node == v:
                return 0

            # Use combinatorial equality
            if remaining_length > 5 and remaining_length == distance_to_target:

                blocked = set(subgrids[node]) &  set(visited)
                if not blocked:
                    dx = abs(end_loc[0] - x)
                    return comb(distance_to_target, dx)  # binomial coefficient
                elif len(blocked & {node+1, node-1, node+self.cols, node-self.cols}) == 2: # If shortest path is blocked
                    return 0

            # Otherwise, continue DFS
            total_paths = 0
            visited.add(node)
            for neighbor in G.neighbors(node):
                if neighbor not in visited:
                    total_paths += dfs(neighbor, remaining_length - 1, visited)
            visited.remove(node)

            return total_paths

        return [dfs(u, length, set()) for length in range(1, k + 1)]

        

    def solveLengths_greedy(self, instance: Instance) -> list[int]:
        """
        Expects the input graph to be isomorphic to rx.generators.grid_graph(rows, cols)

        Uses the combinatorial equality greedyly, i.e. if the subgrid between current node and the 
        target consists of all non-visited nodes, count using binomail coefficient. Set a "shortcut" 
        flag to not double count these paths later. 
        """
        G = rx.generators.grid_graph(self.rows, self.cols)

        if not rx.is_isomorphic(instance.graph, G):
            raise ValueError("Input graph is not a grid graph with correct dimensions")

        u = instance.start
        v = instance.target
        k = instance.max_length

        subgrids = [self.get_subgrid(node, v, self.rows, self.cols) for node in list(G.node_indices())]
        counts = [0 for i in range(k)]
        if u==v:
            return counts

        end_loc = self.index_to_loc(v, self.cols)

        def dfs(node, remaining_length, visited, shortcut):
            """
            DFS to count simple paths from `node` to `end` with at most `remaining_length`.
            """
            (x, y) = self.index_to_loc(node, self.cols)
            distance_to_target = self.manhattan_distance(x, y, end_loc[0], end_loc[1])

            if remaining_length < distance_to_target:
                return

            if node == v and shortcut: # if shortcut already used do not double count 
                return

            if node == v:
                counts[k-remaining_length-1] += 1

            # Use combinatorial equality
            if not shortcut:
                blocked = (set(subgrids[node]) &  set(visited))
                if not blocked:
                    shortcut = True
                    dx = abs(end_loc[0] - x)
                    counts[k-remaining_length-1+distance_to_target] += comb(distance_to_target, dx)  # binomial coefficient
                    if distance_to_target >= remaining_length -1:
                        return
                elif distance_to_target >= remaining_length -1 and (
                    len(blocked & {node+1, node-1, node+self.cols, node-self.cols}) == 2):
                    return

            # Otherwise, continue DFS
            visited.add(node)
            for neighbor in G.neighbors(node):
                if neighbor not in visited:
                    if neighbor not in subgrids[node]: # If not one of the moves on a "shortest path" 
                        new_shortcut = False
                    else:
                        new_shortcut = shortcut
                    
                    dfs(neighbor, remaining_length - 1, visited, new_shortcut)
            visited.remove(node)

        dfs(u, k, set(), False)
        return counts


    @staticmethod
    def manhattan_distance(x1, y1, x2, y2):
        return abs(x2 - x1) + abs(y2 - y1)

    @staticmethod
    def index_to_loc(index, cols):
        row = index // cols
        col = index % cols
        return row, col
    
    @staticmethod
    def get_subgrid(start_number, end_number, rows, cols):
        """
        Returns a list of numbers in the subgrid between start_number and end_number, inclusive.
        """
        start = min(start_number, end_number)
        end = max(start_number, end_number)

        # Create the full grid as a 2D NumPy array
        grid = np.arange(rows * cols).reshape(rows, cols)

        # Calculate the starting and ending indices
        start_row, start_col = divmod(start, cols)
        end_row, end_col = divmod(end, cols)

        # Determine the subgrid based on the relative positions of start and end numbers
        subgrid = grid[start_row:end_row+1, min(start_col, end_col):max(start_col, end_col)+1]
        return subgrid.flatten().tolist()

