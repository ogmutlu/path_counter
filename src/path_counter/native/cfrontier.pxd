cdef extern from "stdint.h":
    ctypedef unsigned long long uint64_t

cdef extern from "c/include/frontier.h":
    ctypedef struct Edge:
        int u
        int v
        int weight

    unsigned long long count_paths(Edge* edge_list, int edge_count, int start, int target, int max_length)
    unsigned long long count_all_paths_lowmem(Edge* edge_list, int edge_count, int start, int target)
    unsigned long long count_paths_lowmem(Edge* edge_list, int edge_count, int start, int target, int max_length)
