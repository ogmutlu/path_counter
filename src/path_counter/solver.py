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
        return len(self.solvePaths(instance))

    def solvePaths(self, instance: Instance) -> list[list[int]]:
        """
        Find all of the paths in an instance,
        returning the list of paths.
        """
        raise NotImplementedError
