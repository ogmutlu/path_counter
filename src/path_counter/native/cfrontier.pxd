cdef extern from "c/include/frontier.h":
	ctypedef struct Edge:
		int u
		int v
		int weight

	int count_paths(Edge* edge_list, int edge_count, int start, int target, int max_length)
