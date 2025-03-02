#ifndef FRONTIER_H

#define FRONTIER_H

#include <stdint.h>

typedef struct
{
	uint16_t u;
	uint16_t v;
	uint16_t weight;
} Edge;

unsigned __int128 count_paths(
    Edge* edge_list, uint32_t edge_count, uint16_t start, uint16_t target, uint16_t max_length);

unsigned __int128 count_all_paths_lowmem(
    Edge* edge_list, uint32_t edge_count, uint16_t start, uint16_t target);

unsigned __int128 count_paths_lowmem(
    Edge* edge_list, uint32_t edge_count, uint16_t start, uint16_t target, uint16_t max_length);

#endif /* end of include guard:  FRONTIER_H */
