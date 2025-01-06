import rustworkx as rx
from rustworkx.visualization import mpl_draw
import matplotlib.pyplot as plt
import random
import os
import networkx as nx
from collections import Counter
import csv
import numpy as np
import pandas as pd
import ast
from path_counter.instance import Instance


def load_instances(directory):
    instances = []
    for file in os.listdir(directory):
        if file.endswith(".col"):
            instances.append(Instance(file_path=os.path.join(directory, file)))
    return instances

def plot_degree_distribution(instances):
    degrees = []
    for instance in instances:
        degrees.extend([instance.graph.degree(i) for i in list(instance.graph.node_indices())])
    plt.hist(degrees, bins=range(1, max(degrees) + 2), alpha=0.75)
    plt.xlabel('Degree')
    plt.ylabel('Frequency')
    plt.title('Degree Distribution')
    plt.show()

def plot_node_count_distribution(instances):
    node_counts = [instance.graph.num_nodes() for instance in instances]
    plt.hist(node_counts, bins=20, alpha=0.75)
    plt.xlabel('Number of Nodes')
    plt.ylabel('Frequency')
    plt.title('Node Count Distribution')
    plt.show()

def plot_sorted_node_and_edge_counts(instances):
    # Extract node and edge counts
    data = [(instance.graph.num_nodes(), instance.graph.num_edges(), instance.file_name) for instance in instances]
    
    # Sort by node count in descending order
    data_sorted = sorted(data, key=lambda x: x[0], reverse=True)
    
    # Separate sorted node and edge counts
    node_counts = [item[0] for item in data_sorted]
    edge_counts = [item[1] for item in data_sorted]
    file_names = [item[2] for item in data_sorted]
    indices = np.arange(len(instances))  # X-axis positions
    
    # Plot
    bar_width = 0.4  # Width of each bar
    plt.figure(figsize=(12, 6))
    plt.bar(indices - bar_width / 2, node_counts, bar_width, label='Nodes', color='blue', alpha=0.7)
    plt.bar(indices + bar_width / 2, edge_counts, bar_width, label='Edges', color='orange', alpha=0.7)
    
    # Labels and formatting
    plt.xlabel('Graph Index (Sorted by Nodes)')
    plt.ylabel('Count')
    plt.title('Node and Edge Counts (Sorted by Node Count)')
    plt.xticks(indices, file_names, rotation=90, fontsize=10)
    plt.xticks(rotation=90)
    plt.legend()
    plt.tight_layout()
    plt.show()

def plot_max_length_distribution(instances):
    max_lengths = [instance.max_length for instance in instances]
    plt.hist(max_lengths, bins=20, alpha=0.75)
    plt.xlabel('Max Length')
    plt.ylabel('Frequency')
    plt.title('Max Length Distribution')
    plt.show()

def approximate_pathwidth(G):
    """
    Approximates pathwidth of a networkx graph using minimum degree heuristic.
    Returns tuple (width, path_decomposition).
    
    Algorithm:
    1. Start with lowest degree vertex
    2. Add to path decomposition 
    3. Update neighbors' degrees
    4. Repeat until all vertices processed
    """
    if len(G) == 0:
        return 0, []
        
    H = G.copy()
    
    # Track max bag size 
    width = 0
    
    # Path decomposition as list of bags
    decomp = []
    
    # Current bag
    current_bag = set()

    while H.node_indices():
        # Find minimum degree vertex
        min_deg_node = min(H.node_indices(), key=lambda x: H.degree(x))
        
        # Add vertex and its neighbors to current bag
        neighbors = set(H.neighbors(min_deg_node))
        current_bag.update([min_deg_node])
        current_bag.update(neighbors)
        
        # Track maximum width
        width = max(width, len(current_bag))
        
        # Add bag to path
        decomp.append(set(current_bag))
        
        # Remove processed vertex
        H.remove_node(min_deg_node)
        
        # Remove neighbors that have all their neighbors in current bag
        neighbors_to_remove = set()
        for n in neighbors:
            if set(H.neighbors(n)).issubset(current_bag):
                neighbors_to_remove.add(n)
                
        H.remove_nodes_from(list(neighbors_to_remove))
        
        # Update current bag
        current_bag.difference_update([min_deg_node])
        current_bag.difference_update(neighbors_to_remove)
        
    return width - 1, decomp


def calculate_graph_statistics(instance):
    """
    Calculates several statistics for a given isntance and return a dictionary containing those.
    """
    file_name = instance.file_name
    graph = instance.graph
    max_length = instance.max_length
    node_count = graph.num_nodes()
    edge_count = graph.num_edges()

    if isinstance(graph, rx.PyGraph):
        degree_sequence = [graph.degree(i) for i in graph.node_indices()]
        nx_graph = nx.from_edgelist(list(graph.edge_list()))
        connected_components = nx.number_connected_components(nx_graph)
    elif isinstance(graph, rx.PyDiGraph):
        degree_sequence = [graph.in_degree(i) + graph.out_degree(i) for i in graph.node_indices()]
        nx_graph = nx.DiGraph()
        nx_graph.add_edges_from(list(graph.edge_list()))
        connected_components = (nx.number_weakly_connected_components(nx_graph), 
                                nx.number_strongly_connected_components(nx_graph))
    
    degree_distribution = dict(Counter(degree_sequence))
    average_degree = sum(degree_sequence) / node_count if node_count > 0 else 0
    density = nx.density(nx_graph)
    max_degree = max(degree_sequence) if degree_sequence else 0
    min_degree = min(degree_sequence) if degree_sequence else 0
    
    try:
        diameter = nx.diameter(nx_graph)
    except nx.NetworkXError:
        diameter = float('inf')

    girth = 0 if nx_graph.is_directed() else nx.girth(nx_graph)
    #solution = len(rx.all_simple_paths(graph, instance.start, instance.target, 0, instance.max_length))

    # Approximate treewidth computation
    try:
        treewidth, _ = nx.approximation.treewidth_min_degree(nx_graph)
        pathwidth, _ = approximate_pathwidth(graph)
    except Exception as e:
        print(f"{e}")
        treewidth = None  # Assign None if computation fails
        pathwidth = None
    try:
        path = rx.dijkstra_shortest_path_lengths(graph, instance.start, lambda _: 1, instance.target)
        shortest = path[instance.target]
    except KeyError:
        shortest = float('inf')  

    return {
        "file_name": file_name,
        "node_count": node_count,
        "edge_count": edge_count,
        "max_length": max_length,
        "shortest": shortest,
        "average_degree": average_degree,
        "density": density,
        "max_degree": max_degree,
        "min_degree": min_degree,
        "connected_components": connected_components,
        "diameter": diameter,
        "treewidth": treewidth,
        "pathwidth": pathwidth,
        "girth": girth,
        "degree_distribution": degree_distribution,
    }

def save_statistics_to_csv(instances, output_csv):

    with open(output_csv, mode='w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=[
            "file_name", "node_count", "edge_count", 
            "max_length", "shortest", "average_degree", "density",
            "max_degree", "min_degree", "connected_components", 
            "diameter", "treewidth", "pathwidth", "girth", "degree_distribution"
        ])
        writer.writeheader()

        for instance in instances:
            stats = calculate_graph_statistics(instance)
            stats["degree_distribution"] = str(stats["degree_distribution"])  # Convert list to string
            writer.writerow(stats)


def draw_graph(instance):
    # Compute node degrees for size scaling
    #node_sizes = [graph.degree(node) for node in graph.node_indexes()]
    graph = instance.graph

    # Create a matplotlib figure
    fig, ax = plt.subplots(figsize=(20, 20))  # Adjust size based on graph complexity
    
    # Visualize the graph
    mpl_draw(
        graph,
        node_size=7,
        node_color='red',
        ax=ax,  # Pass the Matplotlib axis
    )
    
    plt.title(instance.file_name)
    plt.show()

def visualize_instance_info(instance, csv_file=None):
    """
    Visualizes degree distribution and other statistics for a given instance. If a csv file is given, 
    uses the precomputed statistics from there by looking up for the instance.file_name in the file.
    """

    file_name = instance.file_name

    # Load the CSV data if given
    if csv_file is not None:
        data = pd.read_csv(csv_file)
        # Find the row corresponding to the given file name
        graph_data = data[data['file_name'] == file_name]
        if graph_data.empty:
            print(f"File '{file_name}' not found in the CSV.")
            return   
            # Extract degree distribution and other information
        degree_distribution = ast.literal_eval(graph_data['degree_distribution'].values[0])
        node_count = graph_data['node_count'].values[0]
        edge_count = graph_data['edge_count'].values[0]
        density = graph_data['density'].values[0]
        diameter = graph_data['diameter'].values[0]
        treewidth = graph_data['treewidth'].values[0]
        pathwidth = graph_data['pathwidth'].values[0]
        girth = graph_data['girth'].values[0]
        average_degree = graph_data['average_degree'].values[0]
        components = graph_data['connected_components'].values[0]
        max_length = graph_data['max_length'].values[0]
        shortest = graph_data['shortest'].values[0]

    else:
        graph_data = calculate_graph_statistics(instance)
        degree_distribution = graph_data['degree_distribution']
        node_count = graph_data['node_count']
        edge_count = graph_data['edge_count']
        density = graph_data['density']
        diameter = graph_data['diameter']
        treewidth = graph_data['treewidth']
        pathwidth = graph_data['pathwidth']
        girth = graph_data['girth']
        average_degree = graph_data['average_degree']
        components = graph_data['connected_components']
        max_length = graph_data['max_length']
        shortest = graph_data['shortest']


    # Prepare data for the bar chart (degree distribution)
    degrees = list(degree_distribution.keys())
    frequencies = list(degree_distribution.values())
    
    # Plot the degree distribution
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.bar(degrees, frequencies, color='skyblue', edgecolor='black')
    
    # Add text with graph properties
    info_text = (
        f"Node Count: {node_count}\n"
        f"Edge Count: {edge_count}\n"
        f"Density: {density:.6f}\n"
        f"Diameter: {diameter}\n"
        f"Treewidth: {treewidth}\n"
        f"Pathwidth: {pathwidth}\n"
        f"Girth: {girth}\n"
        f"Average Degree: {average_degree}\n"
        f"Connected Components:{components}\n"
        f"At most lenght wanted:{max_length}\n"
        f"Shortest path between terminals:{shortest}" 
    )
    plt.text(
        1.05, 0.5, info_text, 
        transform=ax.transAxes, 
        fontsize=12, 
        verticalalignment='center', 
        bbox=dict(boxstyle="round,pad=0.3", edgecolor="black", facecolor="white")
    )
    
    # Formatting
    ax.set_title(f"Degree Distribution for {file_name}", fontsize=14)
    ax.set_xlabel("Degree", fontsize=12)
    ax.set_ylabel("Frequency", fontsize=12)
    plt.tight_layout()
    plt.show()


def plot_column_across_rows(csv_file, column_name, sort_order=None):
    """
    Plots a specified column from a CSV file across all rows, with the option to sort the data by column value.
    """
    # Load the CSV data into a DataFrame
    data = pd.read_csv(csv_file)

    # Check if the column exists in the DataFrame
    if column_name not in data.columns:
        print(f"Column '{column_name}' not found in the CSV.")
        return

    # Sort the data based on the column values while keeping the row indices
    if sort_order == 'ascending':
        sorted_data = data.sort_values(by=column_name, ascending=True)
    elif sort_order == 'descending':
        sorted_data = data.sort_values(by=column_name, ascending=False)
    else:
        sorted_data = data

    # Extract the sorted column values and the permuted row indices
    sorted_column_values = sorted_data[column_name]

    # Plot the sorted column values against the new row indices
    plt.figure(figsize=(12, 6))
    plt.plot(sorted_data['file_name'], sorted_column_values, marker='o', color='b', linestyle='-', markersize=4)
    
    # Add title and labels
    plt.title(f"{column_name} Across Instances (Sorted: {sort_order})", fontsize=14)
    plt.xlabel("Instance Filename", fontsize=12)
    plt.ylabel(column_name, fontsize=12)
    
    plt.xticks(rotation=90)
    # Show the plot
    plt.tight_layout()
    plt.show()


def plot_value_frequency(csv_file, column_name, sort_order=None):
    """
    Plots a bar chart showing the frequency of unique values in a specified column.
    """
    # Load the CSV data into a DataFrame
    data = pd.read_csv(csv_file)

    # Check if the column exists in the DataFrame
    if column_name not in data.columns:
        print(f"Column '{column_name}' not found in the CSV.")
        return
    
    # Compute the frequency of unique values in the column
    value_counts = data[column_name].value_counts()

    print(value_counts)

    if sort_order == 'ascending':
        value_counts = value_counts.sort_index(ascending=True)
    elif sort_order == 'descending':
        value_counts = value_counts.sort_index(ascending=False)

    # Plot the bar chart
    plt.figure(figsize=(10, 6))
    value_counts.plot(kind='bar', color='skyblue')

    # Add title and labels
    plt.title(f"Frequency of Unique Values in '{column_name}'", fontsize=14)
    plt.xlabel(column_name, fontsize=12)
    plt.ylabel("Frequency", fontsize=12)

    # Show the plot
    plt.tight_layout()
    plt.show()
