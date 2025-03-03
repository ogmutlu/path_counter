#ifndef FRONTIER_H

#define FRONTIER_H

#include <stdint.h>

typedef struct
{
	uint16_t u;
	uint16_t v;
	uint16_t weight;
} Edge;

/**
 * Count the number of paths from start to target with length at most max_length
 * in a graph given by edge_list.
 * Uses SimPath and constructs the full BDD before counting.
 * This is faster than count_paths_lowmem in many cases, but uses more memory.
 */
unsigned __int128 count_paths(
    Edge* edge_list, uint32_t edge_count, uint16_t start, uint16_t target, uint16_t max_length);

/**
 * Count the number of paths from start to target without a maximum length restriction.
 * Uses SimPath, but counts paths while constructing the BDD so the entire BDD
 * must not be kept in memory at once.
 * This is faster than count_paths and count_paths_lowmem, but does not support length restrictions.
 */
unsigned __int128 count_all_paths_lowmem(
    Edge* edge_list, uint32_t edge_count, uint16_t start, uint16_t target);

/**
 * Count the number of paths from start to target with length at most max_length
 * in a graph given by edge_list.
 * Uses SimPath, but counts paths while constructing the BDD so the entire BDD
 * must not be kept in memory at once.
 * This is slower than count_paths in many cases, but uses less memory.
 */
unsigned __int128 count_paths_lowmem(
    Edge* edge_list, uint32_t edge_count, uint16_t start, uint16_t target, uint16_t max_length);

#endif /* end of include guard:  FRONTIER_H */
