#include "../include/bdd.h"

#include <stdlib.h>
#include <string.h>
#include <stdio.h>

typedef unsigned __int128 bigint;

/**
 * Determine the number of paths from the root node of a BDD tree to BDD_ONE nodes,
 * respecting max_length as the maximum number of HI edges.
 * Also frees all of the BDD nodes in the tree in the counting process.
 *
 * Only used by count_paths.
 * See definition of BDDNode in bdd.h.
 */
bigint count_and_free(BDDNode* root, uint16_t max_length)
{
	if (root == BDD_ONE)
		return 1;
	else if (root == BDD_ZERO)
		return 0;

	root->ref_count -= 1;
	// This should already be caught in the construction process,
	// but check it again here just to be safe.
	if (root->min_edges > max_length)
		return 0;

	if (root->path_count != UNVISITED)
		return root->path_count;

	BDDNode *lo = root->lo;
	BDDNode *hi = root->hi;
	bigint lo_result = count_and_free(lo, max_length);
	bigint hi_result = count_and_free(hi, max_length);
	// Only use the path_counts array to carry the counts if necessary,
	// just determine one single path_count otherwise.
	int use_array = (root->max_edges > root->min_edges)
	    && ((lo_result == CHECK_ARRAY) || (hi_result == CHECK_ARRAY)
	        || (hi == BDD_ONE && root->max_edges + root->edge_length > max_length));

	if (use_array)
	{
		// Copy in only those paths from the child nodes that correspond to
		// this node's min_edges - max_edges range.
		root->path_counts
		    = (uint64_t*)calloc((root->max_edges - root->min_edges + 1), sizeof(uint64_t));
		if (lo_result == CHECK_ARRAY)
		{
			memcpy(root->path_counts,
			    lo->path_counts + (lo->max_edges - root->max_edges),
			    (root->max_edges - root->min_edges + 1) * sizeof(uint64_t));
		}
		else if (lo_result > 0)
		{
			for (size_t i = 0; i < root->max_edges - root->min_edges + 1u; ++i)
				root->path_counts[i] = lo_result;
		}
		if (hi_result == CHECK_ARRAY)
		{
			for (size_t i = 0; i < root->max_edges - root->min_edges + 1u; ++i)
			{
				root->path_counts[i] += hi->path_counts[i + hi->max_edges
				    - root->max_edges - root->edge_length];
			}
		}
		else if (hi_result > 0)
		{
			if (hi == BDD_ONE && root->max_edges + root->edge_length > max_length)
			{
				for (size_t i = root->max_edges + root->edge_length - max_length;
				    i < root->max_edges - root->min_edges + 1u; ++i)
					root->path_counts[i] += hi_result;
			}
			else
			{
				for (size_t i = 0; i < root->max_edges - root->min_edges + 1u; ++i)
					root->path_counts[i] += hi_result;
			}
		}

		root->path_count = CHECK_ARRAY;
	}
	else
	{
		root->path_count = lo_result == CHECK_ARRAY
		    ? lo->path_counts[lo->max_edges - root->min_edges]
		    : lo_result;
		root->path_count += hi_result == CHECK_ARRAY
		    ? hi->path_counts[hi->max_edges - root->min_edges - root->edge_length]
		    : hi_result;
		root->path_counts = NULL;
	}

	if (lo != BDD_ZERO && lo->ref_count == 0)
	{
		free(lo->path_counts);
		free(lo);
	}
	if (hi != BDD_ZERO && hi != BDD_ONE && hi->ref_count == 0)
	{
		free(hi->path_counts);
		free(hi);
	}

	return root->path_count;
}

/**
 * Determine the number of paths from the root node of a BDD tree to BDD_ONE nodes.
 * Ignores the path length restriction and thus never uses the path_counts array.
 * Also frees all of the BDD nodes in the tree in the counting process.
 *
 * Only used by count_paths.
 * See definition of BDDNode in bdd.h.
 */
unsigned __int128 count_and_free_all(BDDNode* root)
{
	if (root == BDD_ONE)
	{
		return 1;
	}
	else if (root == BDD_ZERO)
	{
		return 0;
	}

	root->ref_count -= 1;
	bigint count;

	if (root->path_count != UNVISITED)
	{
		count = root->path_count;
	}
	else
	{
		count = count_and_free_all(root->lo) + count_and_free_all(root->hi);
		root->path_count = count;
	}
	if (root->ref_count <= 0)
		free(root);
	return count;
}
