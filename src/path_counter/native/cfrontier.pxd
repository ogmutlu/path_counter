cdef extern from *:
    ctypedef int uint128 "unsigned __int128"

cdef extern from "c/include/frontier.h":
    ctypedef struct Edge:
        int u
        int v
        int weight

    uint128 count_paths(Edge* edge_list, int edge_count, int start, int target, int max_length)
