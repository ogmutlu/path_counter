#ifndef BDD_H

#define BDD_H

#include <stdint.h>

/**
 * A node in the BDD tree built by SimPath.
 *
 * This data structure is central to SimPath and is heavily abused in this implementation.
 * It is compressed using unions to fit in exactly 32 bytes to improve cache performance.
 * Members that are combined in the unions are used in different phases of the algorithm.
 */
typedef struct BDDNode
{
	union
	{
		// LO child (edge not chosen)
		struct BDDNode *lo;
		// Prefix-summed array of path counts by path length -
		// only used by count_paths in the counting stage via count_and_free.
		// Has max_edges - min_edges + 1 entries if it is allocated.
		// Each entry i corresponds to how many paths there are
		// from the node to a BDD_ONE node with at most (max_length - max_edges + i) HI edges.
		uint64_t *path_counts;
		// SimPath's mate array - only required until child nodes are known.
		uint16_t *mate;
	};
	union
	{
		// Path count used in count_paths' count_and_free_all and count_all_paths_lowmem
		uint64_t path_count;
		// Array of path counts by path length -
		// only used by count_paths_lowmem, which cannot use path_counts since
		// it still needs lo when the paths to the node are counted.
		// Has max_edges - min_edges + 1 entries if it is allocated.
		// Each entry i corresponds to how many paths there are
		// from the root to the node with (min_edges + i) HI edges.
		uint64_t *direct_path_counts;
	};
	// HI child (edge chosen)
	struct BDDNode *hi;

	// Length of the edge this node corresponds to. Only used by count_paths.
	uint16_t edge_length;
	// Length of the longest path to this node from the root (only counting HI edges).
	uint16_t max_edges;
	// Length of the shortest path to this node from the root (only counting HI edges).
	uint16_t min_edges;
	// Reference count used for memory management by count_paths.
	uint16_t ref_count;
} BDDNode;

// Sentinel values for ZERO and ONE nodes in the BDD tree.
#define BDD_ONE ((BDDNode*)0x1)
#define BDD_ZERO ((BDDNode*)0x0)

// Sentinel for path_count to indicate that a node's path count has not been determined yet.
// Only used by count_paths.
#define UNVISITED (UINT64_MAX)

// Sentinel for path_count to indicate that a node has a path_counts array
// instead of using only the path_count variable.
// Only used by count_paths.
#define CHECK_ARRAY (UINT64_MAX - 1)

/**
 * Determine the number of paths from the root node of a BDD tree to BDD_ONE nodes,
 * respecting max_length as the maximum number of HI edges.
 * Also frees all of the BDD nodes in the tree in the counting process.
 *
 * Only used by count_paths.
 * See definition of BDDNode in bdd.h.
 */
unsigned __int128 count_and_free(BDDNode* root, uint16_t max_length);

/**
 * Determine the number of paths from the root node of a BDD tree to BDD_ONE nodes.
 * Ignores the path length restriction and thus never uses the path_counts array.
 * Also frees all of the BDD nodes in the tree in the counting process.
 *
 * Only used by count_paths.
 * See definition of BDDNode in bdd.h.
 */
unsigned __int128 count_and_free_all(BDDNode* root);

#endif /* end of include guard: BDD_H */
