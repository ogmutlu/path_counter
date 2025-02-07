#include "../include/bdd.h"

#include <stdlib.h>

uint64_t count_and_free(BDDNode* root)
{
	if (root == BDD_ONE)
		return 1;
	else if (root == BDD_ZERO)
		return 0;

	uint64_t count;
	if (root->path_count != UINT64_MAX)
	{
		count = root->path_count;
	}
	else
	{
		count = count_and_free(root->lo) + count_and_free(root->hi);
		root->path_count = count;
	}
	if (root->ref_count <= 1)
		free(root);
	else
		root->ref_count -= 1;
	return count;
}
