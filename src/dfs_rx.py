import rustworkx as rx
import instance

def find_all_simple_paths(G, u, v, k):
    paths = []

    def dfs(current_node, target, visited, current_path, current_length):
        if visited[current_node] or current_length > k:
            return

        visited[current_node] = True
        current_path.append(current_node)

        if current_node == target and current_length > 0:
            paths.append(list(current_path))
            visited[current_node] = False
            current_path.pop()
            return

        for neighbor in G.neighbors(current_node):
            dfs(neighbor, target, visited, current_path, current_length + 1)

        current_path.pop()
        visited[current_node] = False

    visited = {node: False for node in G.node_indices()}
    current_path = []
    dfs(u, v, visited, current_path, 0)
    return paths



def find_all_simple_paths2(G, u, v, k):
    paths = []

    def dfs(current_node, current_path):
        # If the path exceeds the allowed length, stop the recursion
        if len(current_path) > k:
            return

        current_path.append(current_node)

        if current_node == v and len(current_path) > 1:
            paths.append(list(current_path))
        else:
            # Explore neighbors if the current node is not the target
            for neighbor in G.neighbors(current_node):
                if neighbor not in current_path:  # Prevent revisiting nodes
                    dfs(neighbor, current_path)

        current_path.pop()

    dfs(u, [])
    return paths

def find_all_simple_paths_inst(inst: instance.Instance):
    return find_all_simple_paths(inst.graph, inst.start, inst.target, inst.max_length)

def find_all_simple_paths2_inst(inst: instance.Instance):
    return find_all_simple_paths2(inst.graph, inst.start, inst.target, inst.max_length)