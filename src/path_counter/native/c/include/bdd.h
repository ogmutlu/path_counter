#ifndef BDD_H

#define BDD_H

#include <stdint.h>

typedef struct BDDNode
{
	union
	{
		struct BDDNode *lo;
		uint64_t *path_counts;
		uint16_t *mate;
	};
	uint64_t path_count;
	struct BDDNode *hi;

	uint16_t edge_length;
	uint16_t max_edges;
	uint16_t min_edges;
	uint16_t ref_count;
} BDDNode;

#define BDD_ONE ((BDDNode*)0x1)
#define BDD_ZERO ((BDDNode*)0x0)

unsigned __int128 count_and_free(BDDNode* root, uint16_t max_length);
unsigned __int128 count_and_free_all(BDDNode* root);

#endif /* end of include guard: BDD_H */
