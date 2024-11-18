import rustworkx as rx
from rustworkx.visualization import mpl_draw
import matplotlib.pyplot as plt

from path_counter.instance import Instance
from path_counter.dfs_rx import DFSSolver

def main():
    inst = Instance("./data/directed/public/topologyzoo-k_o-132.col")
    print(inst)

    print(f"Number of nodes: {inst.graph.num_nodes()}")
    print(f"Number of edges: {inst.graph.num_edges()}")
    mpl_draw(inst.graph, with_labels=False, node_size=100)
    plt.axis("off")
    plt.show()


    inst_simple = Instance()
    inst_simple.graph = rx.generators.generalized_petersen_graph(5, 2)
    inst_simple.start = 1
    inst_simple.target = 4
    inst_simple.max_length = 5

    print(inst_simple)

    graph = inst_simple.graph
    start = inst_simple.start
    target = inst_simple.target
    max_length = inst_simple.max_length

    print(DFSSolver().solvePaths(inst_simple))

    print(f"Number of nodes: {graph.num_nodes()}")
    print(f"Number of edges: {graph.num_edges()}")
    layout = rx.shell_layout(graph, nlist=[[0, 1, 2, 3, 4], [6, 7, 8, 9, 5]])
    mpl_draw(graph, pos= layout, with_labels=True)
    plt.axis("off")
    plt.show()



if __name__ == "__main__":
    main()
