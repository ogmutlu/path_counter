from functools import cache
from typing import List
import rustworkx as rx
from rustworkx.visualization import mpl_draw

class ZDDNode:
    """ 
    A node in a ZDD (Zero-Suppressed Binary Decision Diagram) represents a family F of sets of integers. 
    It has an integer variable var, a low child lo, and a high child hi. It holds that 
    var < lo.var and var < hi.var. Furthermore, lo is defined as the node representing
    the family of such sets in F that do not contain var, and hi is the node 
    representing the family of those sets A such that A U {var} is a set contained in F.
    """

    def __init__(self, var=None, lo=None, hi=None):
        self.var = var         # Variable 
        self.lo = lo           # Low child (0-edge)
        self.hi = hi           # High child (1-edge)
        self.id = None         # Unique ID for node
        
    def __str__(self):
        if self.var == -1 and self.lo is None and self.hi is None:
            return "ONE"
        if self.var == 0 and self.lo is None and self.hi is None:
            return "ZERO"
        return f"Node(var={self.var}, lo={self.lo.var}, hi={self.hi.var}, id={self.id})"
        
    def __repr__(self):
         return self.__str__()
    
    def __hash__(self):
        return hash((self.var, id(self.lo), id(self.hi)))

    def __eq__(self, other):
        if not isinstance(other, ZDDNode):
            return False
        return (self.var == other.var and 
                self.lo is other.lo and 
                self.hi is other.hi)

class ZDD:
    def __init__(self):
        self.zero = ZDDNode(var=0)   # Terminal 0 node, represents the empty set
        self.one = ZDDNode(var=-1)    # Terminal 1 node, represents the set containing the empty set
        self.zero.id = 0
        self.one.id = -1
        self.nodes: dict[tuple[int, int, int], ZDDNode] = {}         # Node cache for unique table
        self.next_id = 1        # Counter for generating unique IDs
        
    def get_node(self, var:int, lo:ZDDNode, hi:ZDDNode) -> ZDDNode:
        """Create or retrieve a ZDD node with given variable and children."""

        if var==0 and lo is None and hi is None:
            return self.zero
        if var==-1 and lo is None and hi is None:
            return self.one

        # Zero-suppress rule: if hi child is 0, return lo child
        if hi == self.zero:
            return lo
            
        # Check if node already exists
        key = (var, id(lo), id(hi))
        if key in self.nodes:
            return self.nodes[key]
            
        # Create new node
        node = ZDDNode(var, lo, hi)
        node.id = self.next_id
        self.next_id += 1
        self.nodes[key] = node
        return node


    def from_family(self, family: set[frozenset[int]]) -> ZDDNode:
        """Construct ZDD from a family of sets."""

        if not family:
            return self.zero
        if len(family) == 1 and all(len(s) == 0 for s in family):
            return self.one
        
        universe = set().union(*family)
        min_var = min(universe)           # the least element the family supports
        lo = self.from_family({frozenset(s) for s in family if min_var not in s})
        hi = self.from_family({frozenset(set(s) - {min_var}) for s in family if min_var in s})

        return self.get_node(min_var, lo, hi)


    def to_family(self, root: ZDDNode) -> set[frozenset[int]]:
        """Convert a ZDD to the family of sets it represents."""
        def traverse(node: ZDDNode, path: set[int]) -> set[frozenset[int]]:
            # Base cases
            if node == self.zero:
                return set()
            if node == self.one:
                return {frozenset(path)}
                
            # Recursive cases
            # Low edge: don't add current var
            lo_sets = traverse(node.lo, path)
            
            # High edge: add current var to path
            path.add(node.var)
            hi_sets = traverse(node.hi, path)
            path.remove(node.var)
            
            # Combine results
            return lo_sets | hi_sets
        
        return traverse(root, set())
        
    
    @cache
    def count(self, root: ZDDNode) -> int:
        """Count the number of sets in the family represented by a ZDD."""
        # def traverse(node):
        #     if node.var == 0:
        #         return 0
        #     if node.var == -1:
        #         return 1
        #     return traverse(node.lo) + traverse(node.hi)
        # return traverse(root)
        memo = {}
    
        def traverse(node):
            if node.id in memo:
                return memo[node.id]
            if node.var == 0:
                return 0
            if node.var == -1:
                return 1
            result = traverse(node.lo) + traverse(node.hi)
            memo[node.id] = result
            return result
            
        return traverse(root)
        

    def subset1(self, root: ZDDNode, var: int) -> ZDDNode:
        """Return the family of sets in a ZDD that contain a given element."""
        if root == self.zero or root == self.one or root.var > var:
            return self.zero
        if root.var == var:
            return self.get_node(var, self.zero, root.hi)
        if root.var < var:
            return self.get_node(root.var, self.subset1(root.lo, var), self.subset1(root.hi, var))
        

    def subset0(self, root: ZDDNode, var: int) -> ZDDNode:
        """Return the family of sets in a ZDD that do not contain a given element."""
        if root == self.zero or root == self.one or root.var > var:
            return root
        if root.var == var:
            return root.lo
        if root.var < var:
            return self.get_node(root.var, self.subset0(root.lo, var), self.subset0(root.hi, var))  
           

def zdd_to_digraph(zdd, root):
    """Convert ZDD to a directed graph using rustworkx."""
    graph = rx.PyDiGraph()
    node_map = {}  # Maps ZDD node IDs to graph node indices
    
    def add_node(node):
        if node is None:
            return None
        if node.id in node_map:
            return node_map[node.id]
            
        # Add node to graph
        label = "ONE" if node == zdd.one else "ZERO" if node == zdd.zero else str(node.var)
        idx = graph.add_node(label)
        node_map[node.id] = idx
        
        # Add edges for non-terminal nodes
        if node not in (zdd.zero, zdd.one):
            lo_idx = add_node(node.lo)
            hi_idx = add_node(node.hi)
            if lo_idx is not None:
                graph.add_edge(idx, lo_idx, "0")
            if hi_idx is not None:
                graph.add_edge(idx, hi_idx, "1")
                
        return idx
    
    add_node(root)
    return graph

def draw_zdd(zdd, root):
    import matplotlib.pyplot as plt
    """Draw ZDD using matplotlib."""
    graph = zdd_to_digraph(zdd, root)
    plt.figure(figsize=(8, 8))
    mpl_draw(graph, with_labels=True, labels=str, edge_labels=str)
    plt.show()

def construct_canonical_zdd(zdd:ZDD, N: List[ZDDNode]) -> ZDDNode:
    """Convert ZDDNode array to canonical ZDD"""
        
    # Map old node IDs to new canonical nodes
    node_map = {
        id(zdd.zero): zdd.zero,
        id(zdd.one): zdd.one
    }

    # Process levels bottom-up (starting from m+1 to 1)
    for node in N[::-1]:
        old_node = node
            
        # Get canonical children
        try:
            lo = node_map[id(old_node.lo)]
            hi = node_map[id(old_node.hi)]
        except KeyError as e:
            print(f"Missing child node: {e}")
            print(f"Node: var={old_node.var}, lo_id={id(old_node.lo)}, hi_id={id(old_node.hi)}")
            print(f"Available nodes: {list(node_map.keys())}")
            raise
            
        # Create canonical node
        new_node = zdd.get_node(old_node.var, lo, hi)
        node_map[id(old_node)] = new_node
            
    # Return root node (first node in first non-empty level)
    print(f"Constructed ZDD with {len(node_map)} nodes.")
    if N:
        return node_map[id(N[0])]
    return zdd.zero
    
if __name__=="__main__":    
    # turn a family of sets into a ZDD
    zdd = ZDD()
    family = {frozenset({1, 2}), frozenset({2, 3}), frozenset({1, 3})}
    root = zdd.from_family(family)
    print(zdd.to_family(root))
    draw_zdd(zdd, root)
    print(zdd.count(root))  # 3
    print(zdd.to_family(zdd.subset1(root, 1)))      # {1, 2}, {1, 3}
    print(zdd.to_family(zdd.subset0(root, 1)))      # {2, 3}


   
