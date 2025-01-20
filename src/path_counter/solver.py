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
        #return sum(self.solveLengths(instance))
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
