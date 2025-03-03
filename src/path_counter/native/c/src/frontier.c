#include "../include/frontier.h"

#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "../include/bdd.h"
#include "../include/hash.h"
#include "../include/util.h"

#define PATH_MIDDLE (UINT16_MAX)
#define UNPAIRED_TERMINAL (UINT16_MAX - 1)
#define UNCHANGED (UINT16_MAX)

#define START_TERMINAL (1)
#define TARGET_TERMINAL (2)
#define BOTH_TERMINALS (3)

#define NO_HI (0)
#define HI_NODE (1)
#define HI_ONE (2)

#define PATH_COUNT_ARRAY (UINT16_MAX)

typedef struct
{
	uint16_t added[2];
	uint16_t removed[2];
} FrontierDiff;

/**
 * Normalize edge list so vertices are numbered from 0 to n,
 * where n is the number of vertices in the graph.
 * n is returned.
 * start is mapped to 0, target is mapped to 1.
 */
static inline uint16_t normalize_vertices(
    Edge* edge_list, uint32_t edge_count, uint16_t start, uint16_t target);

/**
 * Determines frontiers of the search for every edge.
 *
 * frontier_diffs is set to contain the differences between
 * the current and previous frontiers for every edge.
 *
 * frontier_map is set to a mapping of vertex indices to indices in the mate array.
 * Since the mate array is as long as the size of the largest frontier,
 * these indices can be chosen such that two vertices with the same mate array index
 * never both appear in the same frontier.
 *
 * initial_terminals_bitmap is set to one of:
 *  START_TERMINAL: Only the start terminal is part of the first frontier.
 *  TARGET_TERMINAL: Only the target terminal is part of the first frontier.
 *  BOTH_TERMINALS: Both terminals are part of the first frontier.
 */
static inline uint16_t create_frontier_mapping(Edge* edge_list, uint32_t edge_count,
    uint16_t vertex_count, uint16_t** frontier_map, FrontierDiff** frontier_diffs,
    uint16_t* initial_terminals_bitmap);

/**
 * Adjust a mate array from the previous frontier for the next frontier
 * based on the changes in diff.
 * Returns 0 if the mate array's state becomes invalid in the transition, 1 otherwise.
 */
static inline int adjust_frontier(uint16_t* mate, uint16_t mate_length, uint16_t* frontier_map,
    FrontierDiff* diff, char previously_seen_terminals);

/**
 * Write the indices of the bits set in bitmap into indices starting at index_offset.
 */
static inline uint16_t find_set_bits(uint64_t bitmap, uint16_t* indices, uint16_t index_offset);

/**
 * Check what kind of BDD node a node's HI edge leads to.
 * Returns one of NO_HI, HI_NODE, and HI_ONE.
 */
static inline char valid_hi_node(uint16_t* frontier_map, BDDNode* node, uint16_t* mate,
    uint16_t mate_length, Edge edge, uint16_t max_length, char seen_terminals);

/**
 * Add node's path counts to child's path counts.
 * Only used by count_paths_lowmem.
 */
static inline void add_path_counts(BDDNode *node, BDDNode *child, uint16_t edge_length);

unsigned __int128 count_paths(
    Edge* edge_list, uint32_t edge_count, uint16_t start, uint16_t target, uint16_t max_length)
{
	// See Knuth's description of SimPath for an overview of this algorithm:
	// The Art of Computer Programming, Volume 4A.
	if (edge_count == 0)
		return 0;
	printf("Graph may feature excessively long paths, frontier size is small.\nRunning high-memory BDD constructor...\n");

	uint16_t vertex_count = normalize_vertices(edge_list, edge_count, start, target);
	uint16_t* frontier_map;
	FrontierDiff* frontier_diffs;
	uint16_t initial_terminals_bitmap = 0;
	uint16_t mate_length = create_frontier_mapping(edge_list, edge_count, vertex_count,
	    &frontier_map, &frontier_diffs, &initial_terminals_bitmap);
	printf("Maximum frontier size: %i\n", mate_length);

	HashTable* current_table = new_hash(mate_length);
	HashTable* prev_table = new_hash(mate_length);
	uint16_t* mate_tmp = (uint16_t*)malloc(mate_length * sizeof(uint16_t));
	for (uint16_t i = 0; i < mate_length; ++i)
		mate_tmp[i] = i;
	char seen_terminals = 0;
	char duplicate = 0;
	switch (initial_terminals_bitmap)
	{
	case START_TERMINAL:
		seen_terminals = 1;
		mate_tmp[frontier_map[0]] = UNPAIRED_TERMINAL;
		break;
	case TARGET_TERMINAL:
		seen_terminals = 1;
		mate_tmp[frontier_map[1]] = UNPAIRED_TERMINAL;
		break;
	case BOTH_TERMINALS:
		seen_terminals = 2;
		mate_tmp[frontier_map[0]] = frontier_map[1];
		mate_tmp[frontier_map[1]] = frontier_map[0];
		break;
	}

	BDDNode* root = insert_hash(prev_table, mate_tmp, &duplicate);
	root->ref_count = 1;
	root->min_edges = 0;
	root->max_edges = 0;
	uint16_t longest_path = 0;

	for (size_t i = 0; i < edge_count; ++i)
	{
		printf("Processing edge [%zu/%i] with table size %lu...\n", i + 1, edge_count,
		    size_hash(prev_table));
		char previously_seen_terminals = seen_terminals;
		if (frontier_diffs[i].added[0] <= 1)
			++seen_terminals;
		if (frontier_diffs[i].added[1] <= 1)
			++seen_terminals;
		HashIterator* iter = begin_hash_iter(prev_table);
		for (BDDNode* node = next_hash_iter(iter); node; node = next_hash_iter(iter))
		{
			mate_tmp = node->mate;
			if (!adjust_frontier(mate_tmp, mate_length, frontier_map, &frontier_diffs[i],
			        previously_seen_terminals))
			{
				node->lo = BDD_ZERO;
				free(mate_tmp);
				continue;
			}
			node->edge_length = edge_list[i].weight;

			if (i < edge_count - 1)
			{
				node->lo = insert_hash(current_table, mate_tmp, &duplicate);
				node->lo->ref_count += 1;
				node->lo->min_edges = fast_min(node->lo->min_edges, node->min_edges);
				node->lo->max_edges = fast_max(node->lo->max_edges, node->max_edges);
			}
			else
			{
				node->lo = BDD_ZERO;
			}

			char hi = valid_hi_node(frontier_map, node, mate_tmp, mate_length, edge_list[i],
			    max_length, seen_terminals);
			if (hi == HI_ONE)
			{
				node->hi = BDD_ONE;
				longest_path = fast_max(longest_path, node->max_edges + edge_list[i].weight);
			}
			else if (hi == HI_NODE && i < edge_count - 1)
			{
				uint16_t *hi_mate;
				if (duplicate)
					hi_mate = mate_tmp;
				else
				{
					hi_mate = (uint16_t*)malloc(mate_length * sizeof(uint16_t));
					memcpy(hi_mate, mate_tmp, mate_length * sizeof(uint16_t));
					mate_tmp = hi_mate;
				}
				uint16_t u = frontier_map[edge_list[i].u];
				uint16_t v = frontier_map[edge_list[i].v];
				uint16_t u_end = hi_mate[u];
				uint16_t v_end = hi_mate[v];
				hi_mate[u] = PATH_MIDDLE;
				hi_mate[v] = PATH_MIDDLE;
				if (u_end == UNPAIRED_TERMINAL)
					hi_mate[v_end] = UNPAIRED_TERMINAL;
				else if (v_end == UNPAIRED_TERMINAL)
					hi_mate[u_end] = UNPAIRED_TERMINAL;
				else
				{
					hi_mate[u_end] = v_end;
					hi_mate[v_end] = u_end;
				}
				node->hi = insert_hash(current_table, hi_mate, &duplicate);
				node->hi->ref_count += 1;
				node->hi->min_edges
				    = fast_min(node->hi->min_edges, node->min_edges + edge_list[i].weight);
				node->hi->max_edges
				    = fast_max(node->hi->max_edges, node->max_edges + edge_list[i].weight);
				longest_path = fast_max(longest_path, node->max_edges + edge_list[i].weight);
			}
			if (duplicate)
				free(mate_tmp);
			duplicate = 0;
		}
		free(iter);
		clear_hash(prev_table);
		HashTable* tmp = prev_table;
		prev_table = current_table;
		current_table = tmp;
	}

	free_hash(prev_table);
	free_hash(current_table);
	if (longest_path <= max_length)
	{
		printf("Found no paths exceeding maximum length. Running quick counter...\n");
		return count_and_free_all(root);
	}
	else
	{
		printf("Found paths exceeding maximum length. Running full counter...\n");
		return count_and_free(root, max_length);
	}
}

unsigned __int128 count_all_paths_lowmem(Edge *edge_list, uint32_t edge_count, uint16_t start,
                     uint16_t target)
{
	if (edge_count == 0)
		return 0;
	printf("Path length constraint void.\nRunning low-memory direct counter...\n");

	uint16_t vertex_count = normalize_vertices(edge_list, edge_count, start, target);
	uint16_t* frontier_map;
	FrontierDiff* frontier_diffs;
	uint16_t initial_terminals_bitmap = 0;
	uint16_t mate_length = create_frontier_mapping(edge_list, edge_count, vertex_count,
	    &frontier_map, &frontier_diffs, &initial_terminals_bitmap);
	printf("Maximum frontier size: %i\n", mate_length);

	HashTable* current_table = new_hash(mate_length);
	HashTable* prev_table = new_hash(mate_length);
	uint16_t* mate_tmp = (uint16_t*)malloc(mate_length * sizeof(uint16_t));
	for (uint16_t i = 0; i < mate_length; ++i)
		mate_tmp[i] = i;
	char seen_terminals = 0;
	char duplicate = 0;
	switch (initial_terminals_bitmap)
	{
	case START_TERMINAL:
		seen_terminals = 1;
		mate_tmp[frontier_map[0]] = UNPAIRED_TERMINAL;
		break;
	case TARGET_TERMINAL:
		seen_terminals = 1;
		mate_tmp[frontier_map[1]] = UNPAIRED_TERMINAL;
		break;
	case BOTH_TERMINALS:
		seen_terminals = 2;
		mate_tmp[frontier_map[0]] = frontier_map[1];
		mate_tmp[frontier_map[1]] = frontier_map[0];
		break;
	}

	uint64_t result = 0;
	BDDNode* root = insert_hash(prev_table, mate_tmp, &duplicate);
	root->path_count = 1;
	root->min_edges = 0;

	for (size_t i = 0; i < edge_count; ++i)
	{
		printf("Processing edge [%zu/%i] with table size %lu...\n", i + 1, edge_count,
		    size_hash(prev_table));
		char previously_seen_terminals = seen_terminals;
		if (frontier_diffs[i].added[0] <= 1)
			++seen_terminals;
		if (frontier_diffs[i].added[1] <= 1)
			++seen_terminals;
		HashIterator* iter = begin_hash_iter(prev_table);
		for (BDDNode* node = next_hash_iter(iter); node; node = next_hash_iter(iter))
		{
			mate_tmp = node->mate;
			if (!adjust_frontier(mate_tmp, mate_length, frontier_map, &frontier_diffs[i],
			        previously_seen_terminals))
			{
				free(mate_tmp);
				free(node);
				continue;
			}

			if (i < edge_count - 1)
			{
				BDDNode *lo = insert_hash(current_table, mate_tmp, &duplicate);
				lo->path_count = duplicate ? lo->path_count + node->path_count : node->path_count;
				lo->min_edges = 0;
			}

			char hi = valid_hi_node(frontier_map, node, mate_tmp, mate_length, edge_list[i],
			    UINT16_MAX, seen_terminals);
			if (hi == HI_ONE)
			{
				result += node->path_count;
			}
			else if (hi == HI_NODE && i < edge_count - 1)
			{
				uint16_t *hi_mate;
				if (duplicate)
					hi_mate = mate_tmp;
				else
				{
					hi_mate = (uint16_t*)malloc(mate_length * sizeof(uint16_t));
					memcpy(hi_mate, mate_tmp, mate_length * sizeof(uint16_t));
					mate_tmp = hi_mate;
				}
				uint16_t u = frontier_map[edge_list[i].u];
				uint16_t v = frontier_map[edge_list[i].v];
				uint16_t u_end = hi_mate[u];
				uint16_t v_end = hi_mate[v];
				hi_mate[u] = PATH_MIDDLE;
				hi_mate[v] = PATH_MIDDLE;
				if (u_end == UNPAIRED_TERMINAL)
					hi_mate[v_end] = UNPAIRED_TERMINAL;
				else if (v_end == UNPAIRED_TERMINAL)
					hi_mate[u_end] = UNPAIRED_TERMINAL;
				else
				{
					hi_mate[u_end] = v_end;
					hi_mate[v_end] = u_end;
				}
				BDDNode *hi = insert_hash(current_table, hi_mate, &duplicate);
				hi->min_edges = 0;
				hi->path_count = duplicate ? hi->path_count + node->path_count : node->path_count;
			}
			if (duplicate)
				free(mate_tmp);
			free(node);
			duplicate = 0;
		}
		free(iter);
		clear_hash(prev_table);
		HashTable* tmp = prev_table;
		prev_table = current_table;
		current_table = tmp;
	}

	free_hash(prev_table);
	free_hash(current_table);
	return result;
}

unsigned __int128 count_paths_lowmem(Edge *edge_list, uint32_t edge_count, uint16_t start,
                     uint16_t target, uint16_t max_length)
{
	if (edge_count == 0)
		return 0;
	printf("Graph may feature excessively long paths, frontier size is large.\nRunning low-memory direct counter...\n");

	uint16_t vertex_count = normalize_vertices(edge_list, edge_count, start, target);
	uint16_t* frontier_map;
	FrontierDiff* frontier_diffs;
	uint16_t initial_terminals_bitmap = 0;
	uint16_t mate_length = create_frontier_mapping(edge_list, edge_count, vertex_count,
	    &frontier_map, &frontier_diffs, &initial_terminals_bitmap);
	printf("Maximum frontier size: %i\n", mate_length);

	HashTable* current_table = new_hash(mate_length);
	HashTable* prev_table = new_hash(mate_length);
	uint16_t* mate_tmp = (uint16_t*)malloc(mate_length * sizeof(uint16_t));
	for (uint16_t i = 0; i < mate_length; ++i)
		mate_tmp[i] = i;
	char seen_terminals = 0;
	char duplicate = 0;
	switch (initial_terminals_bitmap)
	{
	case START_TERMINAL:
		seen_terminals = 1;
		mate_tmp[frontier_map[0]] = UNPAIRED_TERMINAL;
		break;
	case TARGET_TERMINAL:
		seen_terminals = 1;
		mate_tmp[frontier_map[1]] = UNPAIRED_TERMINAL;
		break;
	case BOTH_TERMINALS:
		seen_terminals = 2;
		mate_tmp[frontier_map[0]] = frontier_map[1];
		mate_tmp[frontier_map[1]] = frontier_map[0];
		break;
	}
	uint64_t result = 0;
	BDDNode* root = insert_hash(prev_table, mate_tmp, &duplicate);
	root->path_count = 1;
	root->min_edges = 0;
	root->max_edges = 0;

	for (size_t i = 0; i < edge_count; ++i)
	{
		printf("Processing edge [%zu/%i] with table size %lu...", i + 1, edge_count,
		    size_hash(prev_table));
		char previously_seen_terminals = seen_terminals;
		if (frontier_diffs[i].added[0] <= 1)
			++seen_terminals;
		if (frontier_diffs[i].added[1] <= 1)
			++seen_terminals;
		HashIterator* iter = begin_hash_iter(prev_table);
		for (BDDNode* node = next_hash_iter(iter); node; node = next_hash_iter(iter))
		{
			mate_tmp = node->mate;
			if (!adjust_frontier(mate_tmp, mate_length, frontier_map, &frontier_diffs[i],
			        previously_seen_terminals))
			{
				node->lo = BDD_ZERO;
				free(mate_tmp);
				continue;
			}

			if (i < edge_count - 1)
			{
				node->lo = insert_hash(current_table, mate_tmp, &duplicate);
				node->lo->min_edges = fast_min(node->lo->min_edges, node->min_edges);
				node->lo->max_edges = fast_max(node->lo->max_edges, node->max_edges);
				node->lo->path_count = 0;
			}
			else
			{
				node->lo = BDD_ZERO;
			}

			char hi = valid_hi_node(frontier_map, node, mate_tmp, mate_length, edge_list[i],
			    max_length, seen_terminals);
			if (hi == HI_ONE)
			{
				node->hi = BDD_ONE;
			}
			else if (hi == HI_NODE && i < edge_count - 1)
			{
				uint16_t *hi_mate;
				if (duplicate)
					hi_mate = mate_tmp;
				else
				{
					hi_mate = (uint16_t*)malloc(mate_length * sizeof(uint16_t));
					memcpy(hi_mate, mate_tmp, mate_length * sizeof(uint16_t));
					mate_tmp = hi_mate;
				}
				uint16_t u = frontier_map[edge_list[i].u];
				uint16_t v = frontier_map[edge_list[i].v];
				uint16_t u_end = hi_mate[u];
				uint16_t v_end = hi_mate[v];
				hi_mate[u] = PATH_MIDDLE;
				hi_mate[v] = PATH_MIDDLE;
				if (u_end == UNPAIRED_TERMINAL)
					hi_mate[v_end] = UNPAIRED_TERMINAL;
				else if (v_end == UNPAIRED_TERMINAL)
					hi_mate[u_end] = UNPAIRED_TERMINAL;
				else
				{
					hi_mate[u_end] = v_end;
					hi_mate[v_end] = u_end;
				}
				node->hi = insert_hash(current_table, hi_mate, &duplicate);
				node->hi->min_edges
				    = fast_min(node->hi->min_edges, node->min_edges + edge_list[i].weight);
				node->hi->max_edges
				    = fast_max(node->hi->max_edges, fast_min(node->max_edges + edge_list[i].weight, max_length));
				node->hi->path_count = 0;
			}
			if (duplicate)
				free(mate_tmp);
			duplicate = 0;
		}
		free(iter);

		printf(" Counting...\n");
		iter = begin_hash_iter(prev_table);
		for (BDDNode* node = next_hash_iter(iter); node; node = next_hash_iter(iter))
		{
			if (node->lo != BDD_ZERO)
			{
				add_path_counts(node, node->lo, 0);
			}
			if (node->hi != BDD_ZERO)
			{
				if (node->hi == BDD_ONE)
				{
					if (node->ref_count == PATH_COUNT_ARRAY)
					{
						size_t end = fast_min(node->max_edges, max_length - edge_list[i].weight);
						for (size_t i = 0; i <= (uint16_t) (end - node->min_edges); ++i)
							result += node->direct_path_counts[i];
					}
					else
						result += node->path_count;
				}
				else
				{
					add_path_counts(node, node->hi, edge_list[i].weight);
				}
			}
			if (node->ref_count == PATH_COUNT_ARRAY)
				free(node->direct_path_counts);
			free(node);
		}
		free(iter);

		clear_hash(prev_table);
		HashTable* tmp = prev_table;
		prev_table = current_table;
		current_table = tmp;
	}

	free_hash(prev_table);
	free_hash(current_table);
	return result;
}

static inline uint16_t normalize_vertices(
    Edge* edge_list, uint32_t edge_count, uint16_t start, uint16_t target)
{
	uint16_t vertex_count = 2;
	uint16_t max_vertex_number = 0;
	for (size_t i = 0; i < edge_count; ++i)
	{
		if (edge_list[i].u > max_vertex_number)
			max_vertex_number = edge_list[i].u;
		if (edge_list[i].v > max_vertex_number)
			max_vertex_number = edge_list[i].v;
	}
	uint16_t* vertex_map = (uint16_t*)calloc(max_vertex_number + 1, sizeof(uint16_t));
	for (size_t i = 0; i < edge_count; ++i)
	{
		if (edge_list[i].u == start)
			edge_list[i].u = 0;
		else if (edge_list[i].u == target)
			edge_list[i].u = 1;
		else
		{
			if (vertex_map[edge_list[i].u] == 0)
				vertex_map[edge_list[i].u] = vertex_count++;
			edge_list[i].u = vertex_map[edge_list[i].u];
		}

		if (edge_list[i].v == start)
			edge_list[i].v = 0;
		else if (edge_list[i].v == target)
			edge_list[i].v = 1;
		else
		{
			if (vertex_map[edge_list[i].v] == 0)
				vertex_map[edge_list[i].v] = vertex_count++;
			edge_list[i].v = vertex_map[edge_list[i].v];
		}
	}

	free(vertex_map);
	return vertex_count;
}

static inline uint16_t create_frontier_mapping(Edge* edge_list, uint32_t edge_count,
    uint16_t vertex_count, uint16_t** frontier_map, FrontierDiff** frontier_diffs,
    uint16_t* initial_terminals_bitmap)
{
	uint16_t bitmap_length = vertex_count / 64 + 1;
	uint64_t* past_vertices = (uint64_t*)malloc(sizeof(uint64_t) * bitmap_length * edge_count);
	uint64_t* future_vertices = (uint64_t*)malloc(sizeof(uint64_t) * bitmap_length * edge_count);
	uint64_t* frontier_vertices = (uint64_t*)malloc(sizeof(uint64_t) * bitmap_length * edge_count);
	memset(past_vertices, 0, sizeof(uint64_t) * bitmap_length);
	memset(&future_vertices[(edge_count - 1) * bitmap_length], 0, sizeof(uint64_t) * bitmap_length);

	for (size_t i = 0; i < edge_count; ++i)
	{
		if (i > 0)
		{
			memcpy(past_vertices + i * bitmap_length, past_vertices + (i - 1) * bitmap_length,
			    sizeof(uint64_t) * bitmap_length);
		}
		past_vertices[i * bitmap_length + (edge_list[i].u / 64)] |= ((uint64_t)1)
		    << (edge_list[i].u & 63);
		past_vertices[i * bitmap_length + (edge_list[i].v / 64)] |= ((uint64_t)1)
		    << (edge_list[i].v & 63);
	}

	for (size_t i = edge_count - 1; i < edge_count; --i)
	{
		if (i < edge_count - 1)
		{
			memcpy(future_vertices + i * bitmap_length, future_vertices + (i + 1) * bitmap_length,
			    sizeof(uint64_t) * bitmap_length);
		}
		future_vertices[i * bitmap_length + (edge_list[i].u / 64)] |= ((uint64_t)1)
		    << (edge_list[i].u & 63);
		future_vertices[i * bitmap_length + (edge_list[i].v / 64)] |= ((uint64_t)1)
		    << (edge_list[i].v & 63);
	}

	for (size_t i = 0; i < edge_count; ++i)
	{
		// Slightly different from the usual frontier definition -
		// ensures that the current edge's vertices are always included in the frontier.
		for (size_t b = 0; b < bitmap_length; ++b)
		{
			frontier_vertices[i * bitmap_length + b]
			    = past_vertices[i * bitmap_length + b] & future_vertices[i * bitmap_length + b];
		}
	}

	uint16_t max_frontier_size = 0;
	for (size_t i = 0; i < edge_count; ++i)
	{
		uint16_t current_frontier_size = 0;
		for (uint32_t b = 0; b < bitmap_length; ++b)
		{
			current_frontier_size += __builtin_popcountll(frontier_vertices[i * bitmap_length + b]);
		}
		if (current_frontier_size > max_frontier_size)
			max_frontier_size = current_frontier_size;
	}

	uint16_t* first_frontier_vertices = (uint16_t*)malloc(sizeof(uint16_t) * max_frontier_size);
	uint16_t next_index = 0;
	for (size_t b = 0; b < bitmap_length; ++b)
	{
		next_index
		    += find_set_bits(frontier_vertices[b], first_frontier_vertices + next_index, b * 64);
	}

	*frontier_diffs = (FrontierDiff*)malloc(sizeof(FrontierDiff) * edge_count);
	memset(*frontier_diffs, 0xff, sizeof(FrontierDiff) * edge_count);
	for (size_t i = 1; i < edge_count; ++i)
	{
		uint64_t* new_frontier = frontier_vertices + (i * bitmap_length);
		uint64_t* old_frontier = frontier_vertices + ((i - 1) * bitmap_length);
		uint16_t add_index = 0;
		uint16_t removed_index = 0;
		for (size_t b = 0; b < bitmap_length; ++b)
		{
			uint64_t added = (new_frontier[b] | old_frontier[b]) - old_frontier[b];
			add_index += find_set_bits(added, (*frontier_diffs + i)->added + add_index, b * 64);

			uint64_t removed = (new_frontier[b] | old_frontier[b]) - new_frontier[b];
			removed_index
			    += find_set_bits(removed, (*frontier_diffs + i)->removed + removed_index, b * 64);
		}
	}

	*frontier_map = (uint16_t*)malloc(sizeof(uint16_t) * vertex_count);
	uint16_t* free_indices = (uint16_t*)malloc(sizeof(uint16_t) * max_frontier_size);
	for (size_t i = 0; i < max_frontier_size; ++i)
		free_indices[i] = i;
	size_t start_of_free = 0;

	for (size_t i = 0; i < next_index; ++i)
	{
		(*frontier_map)[first_frontier_vertices[i]] = free_indices[start_of_free++];
		if (first_frontier_vertices[i] == 0)
			*initial_terminals_bitmap |= START_TERMINAL;
		else if (first_frontier_vertices[i] == 1)
			*initial_terminals_bitmap |= TARGET_TERMINAL;
	}

	for (size_t i = 1; i < edge_count; ++i)
	{
		for (size_t j = 0; j < 2; ++j)
		{
			if ((*frontier_diffs)[i].removed[j] != UNCHANGED)
				free_indices[--start_of_free] = (*frontier_map)[(*frontier_diffs)[i].removed[j]];
		}

		for (size_t j = 0; j < 2; ++j)
		{
			if ((*frontier_diffs)[i].added[j] != UNCHANGED)
				(*frontier_map)[(*frontier_diffs)[i].added[j]] = free_indices[start_of_free++];
		}
	}

	free(past_vertices);
	free(future_vertices);
	free(frontier_vertices);
	free(first_frontier_vertices);
	free(free_indices);

	return max_frontier_size;
}

static inline uint16_t find_set_bits(uint64_t bitmap, uint16_t* indices, uint16_t index_offset)
{
	if (bitmap == 0)
		return 0;

	uint16_t* ptr = indices;
	for (uint16_t i = 0; i < 64; ++i)
	{
		if (bitmap & 1)
			*(ptr++) = i + index_offset;
		bitmap >>= 1;
	}

	return ptr - indices;
}

static inline int adjust_frontier(uint16_t* mate, uint16_t mate_length, uint16_t* frontier_map,
    FrontierDiff* diff, char seen_terminals)
{
	for (size_t j = 0; j < 2; ++j)
	{
		if (diff->removed[j] != UNCHANGED)
		{
			uint16_t rem = frontier_map[diff->removed[j]];
			if (mate[rem] != PATH_MIDDLE && mate[rem] != rem)
				return 0;
			mate[rem] = rem;
		}
	}
	for (size_t j = 0; j < 2; ++j)
	{
		if (diff->added[j] <= 1)
		{
			uint16_t add = frontier_map[diff->added[j]];
			if (seen_terminals == 0)
			{
				mate[add] = UNPAIRED_TERMINAL;
			}
			else
			{
				for (size_t i = 0; i < mate_length; ++i)
				{
					if (mate[i] == UNPAIRED_TERMINAL)
					{
						mate[i] = add;
						mate[add] = i;
						break;
					}
				}
			}
			++seen_terminals;
		}
	}
	return 1;
}

static inline char valid_hi_node(uint16_t* frontier_map, BDDNode* node, uint16_t* mate,
    uint16_t mate_length, Edge edge, uint16_t max_length, char seen_terminals)
{
	if (node->min_edges + edge.weight > max_length)
		return NO_HI;

	uint16_t u = frontier_map[edge.u];
	uint16_t v = frontier_map[edge.v];
	if (mate[u] == PATH_MIDDLE || mate[v] == PATH_MIDDLE)
		return NO_HI;
	else if (mate[u] == v && mate[v] == u)
	{
		if (seen_terminals < 2)
			return NO_HI;

		for (uint16_t i = 0; i < mate_length; ++i)
		{
			if (i != u && i != v && mate[i] != PATH_MIDDLE && mate[i] != i)
				return NO_HI;
		}
		return HI_ONE;
	}
	else
	{
		return HI_NODE;
	}
}

static inline void add_path_counts(BDDNode *node, BDDNode *child, uint16_t edge_length)
{
	if (child->min_edges == child->max_edges)
		child->path_count += (node->min_edges == node->max_edges) ? node->path_count : node->direct_path_counts[0];
	else
	{
		if (child->ref_count == 0)
		{
			child->ref_count = PATH_COUNT_ARRAY;
			child->direct_path_counts = calloc(child->max_edges - child->min_edges + 1, sizeof(uint64_t));
		}
		if (node->ref_count != PATH_COUNT_ARRAY)
		{
			child->direct_path_counts[node->min_edges + edge_length - child->min_edges] += node->path_count;
		}
		else
		{
			size_t s = node->min_edges + edge_length - child->min_edges;
			size_t l = fast_min(node->max_edges - node->min_edges, child->max_edges - node->min_edges - edge_length);
			for (size_t i = 0; i <= l; ++i)
				child->direct_path_counts[i + s] += node->direct_path_counts[i];
		}
	}
}
