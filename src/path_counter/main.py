import rustworkx as rx
from rustworkx.visualization import mpl_draw
import matplotlib.pyplot as plt
import random

from path_counter.instance import Instance
from path_counter.dfs_rx import DFSSolver
from path_counter.graphillion_solver import GraphillionSolver

def main():
    # Read and visualize an instance from a .col file
    inst = Instance(file_path="./data/directed/public/topologyzoo-k_o-132.col")
    print(inst)
    print(f"Number of nodes: {inst.graph.num_nodes()}")
    print(f"Number of edges: {inst.graph.num_edges()}")
    mpl_draw(inst.graph, with_labels=False, node_size=100)
    plt.axis("off")
    plt.show()
    print()

    # Create a simple instance to test DFS
    inst_simple = Instance(graph=rx.generators.generalized_petersen_graph(5, 2), start=1, target=2, max_length=3) 
    print(inst_simple)
    graph = inst_simple.graph
    print("Paths found by the solver:")
    print(DFSSolver().solvePaths(inst_simple))

    # Visualize the simple instance
    layout = rx.shell_layout(graph, nlist=[[0, 1, 2, 3, 4], [6, 7, 8, 9, 5]])
    mpl_draw(graph, pos= layout, with_labels=True)
    plt.axis("off")
    plt.show()
    print()

    # Make sure that DFS finds the same solution as the sample solver.
    assert(GraphillionSolver().solve(inst_simple) == DFSSolver().solve(inst_simple))

    # Generate random Erdős-Rényi graphs
    num_nodes = 20  
    probability = 0.3  
    n_samples = 10
    random_graphs = [rx.undirected_gnp_random_graph(num_nodes, probability, seed=i) for i in range(n_samples)]
    random_instances = [Instance(graph=G, 
                                start=random.sample(list(G.node_indices()), 1)[0], 
                                target=random.sample(list(G.node_indices()), 1)[0], 
                                max_length=random.sample(range(1, 5), 1)[0]) for G in random_graphs]
    # Visualize the first random graph 
    mpl_draw(random_graphs[0], with_labels=True)
    plt.show()

    # Make sure that DFS finds the same solution as the sample solver.
    for i in range(n_samples):
        print(random_instances[i])
        solution_dfs = DFSSolver().solve(random_instances[i])
        print(f"Solution by DFS:{solution_dfs}")
        assert (DFSSolver().solve(random_instances[i]) == GraphillionSolver().solve(random_instances[i]))
        print(f"instance {i} successfull")

if __name__ == "__main__":
    main()
