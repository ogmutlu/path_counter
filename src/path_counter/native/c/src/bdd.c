#include "../include/bdd.h"

#include <stdlib.h>
#include <string.h>
#include <stdio.h>

typedef unsigned __int128 bigint;

#define UNVISITED (UINT64_MAX)
#define CHECK_ARRAY (UINT64_MAX - 1)

bigint count_and_free(BDDNode* root, uint16_t max_length)
{
	//static char* empty = "";
	if (root == BDD_ONE)
	{
		//printf("%*sONE\n", indent, empty);
		return 1;
	}
	else if (root == BDD_ZERO)
	{
		//printf("%*sZERO\n", indent, empty);
		return 0;
	}

	root->ref_count -= 1;
	// This should already be caught in the construction process
	if (root->min_edges > max_length)
		return 0;

	if (root->path_count != UNVISITED)
		return root->path_count;

	//printf("%*s%p (%u, %u, %u) -> %p, %p\n", indent, empty, root, root->min_edges, root->max_edges, root->edge_length, root->lo, root->hi);
	BDDNode *lo = root->lo;
	BDDNode *hi = root->hi;
	bigint lo_result = count_and_free(lo, max_length);
	bigint hi_result = count_and_free(hi, max_length);
	int use_array = (root->max_edges > root->min_edges)
	    && ((lo_result == CHECK_ARRAY) || (hi_result == CHECK_ARRAY)
	        || (hi == BDD_ONE && root->max_edges + root->edge_length > max_length));

	if (use_array)
	{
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

	//printf("%*s-> %lu\n", indent, empty, root->path_count);
	return root->path_count;
}

unsigned __int128 count_and_free_all(BDDNode* root)
{
	//static char* empty = "";
	if (root == BDD_ONE)
	{
		//printf("%*sONE\n", indent, empty);
		return 1;
	}
	else if (root == BDD_ZERO)
	{
		//printf("%*sZERO\n", indent, empty);
		return 0;
	}

	root->ref_count -= 1;
	unsigned __int128 count;
	//printf("%*s%p (%u, %u, %u) -> %p, %p\n", indent, empty, root, root->min_edges, root->max_edges, root->edge_length, root->lo, root->hi);
	//printf("%*sM: [", indent, empty);
	//for (size_t i = 0; i < 4; ++i)
	//{
	//	printf("%u, ", root->mate[i]);
	//}
	//printf("\n");
	if (root->path_count != UNVISITED)
	{
		//count = *(unsigned __int128*)&root->path_count;
		count = root->path_count;
	}
	else
	{
		count = count_and_free_all(root->lo) + count_and_free_all(root->hi);
		//*(unsigned __int128*)&root->path_count = count;
		root->path_count = count;
	}
	//printf("%*s-> %lu\n", indent, empty, (uint64_t)count);
	if (root->ref_count <= 0)
		free(root);
	return count;
}
