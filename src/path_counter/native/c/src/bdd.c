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
	bigint lo_result = count_and_free(root->lo, max_length);
	bigint hi_result = count_and_free(root->hi, max_length);
	int use_array = (root->max_edges > root->min_edges)
	    && ((lo_result == CHECK_ARRAY) || (hi_result == CHECK_ARRAY)
	        || (root->hi == BDD_ONE && root->max_edges + root->edge_length > max_length));

	if (use_array)
	{
		root->path_counts
		    = (uint64_t*)calloc((root->max_edges - root->min_edges + 1), sizeof(uint64_t));
		if (lo_result == CHECK_ARRAY)
		{
			memcpy(root->path_counts,
			    root->lo->path_counts + (root->lo->max_edges - root->max_edges),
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
				root->path_counts[i] += root->hi->path_counts[i + root->hi->max_edges
				    - root->max_edges - root->edge_length];
			}
		}
		else if (hi_result > 0)
		{
			if (root->hi == BDD_ONE && root->max_edges + root->edge_length > max_length)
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
		    ? root->lo->path_counts[root->lo->max_edges - root->min_edges]
		    : lo_result;
		root->path_count += hi_result == CHECK_ARRAY
		    ? root->hi->path_counts[root->hi->max_edges - root->min_edges - root->edge_length]
		    : hi_result;
	}

	if (root->lo != BDD_ZERO && root->lo->ref_count == 0)
	{
		free(root->lo->path_counts);
		free(root->lo);
	}
	if (root->hi != BDD_ZERO && root->hi != BDD_ONE && root->hi->ref_count == 0)
	{
		free(root->hi->path_counts);
		free(root->hi);
	}

	//printf("%*s-> %lu\n", indent, empty, root->path_count);
	return root->path_count;
	// unsigned __int128 count;
	// if (root->path_count != UINT64_MAX)
	//{
	//	count = *(unsigned __int128*)&root->path_count;
	// }
	// else
	//{
	//	count = count_and_free(root->lo, max_length) + count_and_free(root->hi, max_length);
	//	*(unsigned __int128*)&root->path_count = count;
	// }
	// if (root->ref_count <= 1)
	//	free(root);
	// else
	//	root->ref_count -= 1;
	// return count;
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
		count = *(unsigned __int128*)&root->path_count;
	}
	else
	{
		count = count_and_free_all(root->lo) + count_and_free_all(root->hi);
		*(unsigned __int128*)&root->path_count = count;
	}
	//printf("%*s-> %lu\n", indent, empty, (uint64_t)count);
	if (root->ref_count <= 0)
		free(root);
	return count;
}
