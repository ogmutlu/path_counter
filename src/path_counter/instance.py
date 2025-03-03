import rustworkx as rx
import os

class Instance:
    """
    Represents an instance consisting of the graph, start node, target node, and maximum path length.
    Could be initiliazed with a file path to a .col file or with explicit parameters.
    """
    def __init__(self, file_path=None, graph=None, start=None, target=None, max_length=None):
        self.graph = graph
        self.start = start
        self.target = target
        self.max_length = max_length

        self.file_name = None
        if file_path is not None:
            self._parse_col_file_rx(file_path)
            self.file_name = os.path.basename(file_path)
        elif None in [graph, start, target, max_length]:
            raise ValueError("Instance requires either a file path or non-null parameters for initialization.")


    def _parse_col_file_rx(self, file_path):
        """
        Parses a .col file and creates a graph using rustworkx.

        :file_path: The path of the .col file.
        :return: A rustworkx graph object.
        """
        graph = None
        node_map = {}

        with open(file_path, 'r') as file:
            lines = file.readlines()


        for line in lines:
            line = line.strip()

            if line.startswith("e") and graph is None:
                # Create an undirected graph
                graph = rx.PyGraph()
            elif line.startswith("a") and graph is None:
                # Create a directed graph
                graph = rx.PyDiGraph()

            if line.startswith(("e", "a")):
                _, node1, node2 = line.split()
                node1, node2 = int(node1), int(node2)

                # Add nodes if they do not exist
                for node in (node1, node2):
                    if node not in node_map:
                        node_map[node] = graph.add_node(node)

                # Add edge
                graph.add_edge(node_map[node1], node_map[node2], 1)

            if line.startswith("l"):
                _, max_length = line.split()
                self.max_length = int(max_length)

            if line.startswith("t"):
                _, start, target = line.split()
                self.start = node_map[int(start)]
                self.target = node_map[int(target)]

        self.graph = graph

    def __repr__(self):
        return f"Instance(start={self.start}, end={self.target}, max_length={self.max_length}, graph_size={len(self.graph.nodes())})"
