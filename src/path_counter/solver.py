from path_counter.instance import Instance

class Solver:
    """
    General solver interface.
    """
    def __init__(self):
        pass

    def solve(self, instance: Instance) -> int:
        """
        Count the number of paths in an instance,
        returning the total count.
        """
        #return len(self.solvePaths(instance))
        return sum(self.solveLengths(instance))
        raise NotImplementedError

    def solvePaths(self, instance: Instance) -> list[list[int]]:
        """
        Find all of the paths in an instance,
        returning the list of paths.
        """
        raise NotImplementedError

    def solveLengths(self, instance: Instance) -> list[int]:
        """
        Count the number of paths of each length in an instance,
        returning a list of counts for each length starting at 1 up to the maximum.
        """
        raise NotImplementedError

    def is_weighted(self) -> bool:
        return False
    
    def get_prepocessing_end_time_point(self):
        """
        Returns the time point at which the preprocessing is complete.
        """
        return None

class WeightedSolver(Solver):
    """
    Interface for solvers that support weighted edges,
    where the weights represent the "virtual length" of an edge.
    """

    def __init__(self):
        Solver.__init__(self)

    def is_weighted(self) -> bool:
        return True
