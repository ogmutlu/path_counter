import rustworkx as rx
from path_counter.instance import Instance
from path_counter.solver import Solver

class CutReducer(Solver):
    """
    Tries to accelerate the solution of an instance
    by finding a min-cut and decomposing the instance across it,
    then using the provided solver to solve the instances individually.
    """

    def __init__(self, solver: Solver):
        self.solver = solver

    def solvePaths(self, instance: Instance) -> list[list[int]]:
        raise NotImplementedError

    def solveLengths(self, instance: Instance) -> list[int]:
        # Only single-edge cuts for now
        # Find min-cut S+, S-
        # If min-cut > 1, give up and just run solveLengths(instance)
        # Else, solveLengths(S+) and solveLengths(S-),
        # Then res[i] = sum([S+[j]*S-[i-j-1] for j in range(0, i)])
        # Special case for cuts containing only one node on one side!
        raise NotImplementedError
