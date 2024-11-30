import rustworkx as rx
from path_counter.instance import Instance
from path_counter.solver import Solver
import numpy as np
from math import comb

class GridSolver(Solver):
    """
    Solves a given grid graph. Uses the fact that min. distance between points on a grid is
    already known and the number of shortest paths between two points with distance (x, y) is 
    x+y over x.
    """

    def __init__(self, rows: int, cols: int):
        self.rows = rows
        self.cols = cols

    def solvePaths(self, instance: Instance) -> list[list[int]]:
        raise NotImplementedError
    
    def solveLengths(self, instance: Instance) -> list[int]:
        """
        Expects the input graph to be isomorphic to rx.generators.grid_graph(rows, cols)
        """
        G = rx.generators.grid_graph(self.rows, self.cols)

        if not rx.is_isomorphic(instance.graph, G):
            raise ValueError("Input graph is not a grid graph with correct dimensions")

        u = instance.start
        v = instance.target
        k = instance.max_length
    
        end_loc = self.index_to_loc(v, self.cols)

        def manhattan_distance(x1, y1, x2, y2):
            """Calculate Manhattan distance between two points."""
            return abs(x2 - x1) + abs(y2 - y1)

        def dfs(node, remaining_length, visited):
            """
            DFS to count simple paths from `node` to `end` with at most `remaining_length`.
            """
            (x, y) = self.index_to_loc(node, self.cols)
            distance_to_target = manhattan_distance(x, y, end_loc[0], end_loc[1])

            if remaining_length < distance_to_target:
                return 0

            if node == v and remaining_length == 0:
                return 1

            if node == v:
                return 0

            # Use combinatorial equality
            if distance_to_target == remaining_length and (
                not (set(self.get_subgrid(node, v, self.rows, self.cols)) &  set(visited))):
                
                dx = abs(end_loc[0] - x)
                return comb(remaining_length, dx)  # binomial coefficient

            # Otherwise, continue DFS
            total_paths = 0
            visited.add(node)
            for neighbor in G.neighbors(node):
                if neighbor not in visited:
                    total_paths += dfs(neighbor, remaining_length - 1, visited)
            visited.remove(node)

            return total_paths

        return [dfs(u, length, set()) for length in range(1, k + 1)]

        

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
