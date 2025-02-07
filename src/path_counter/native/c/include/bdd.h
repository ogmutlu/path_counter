#ifndef BDD_H

#define BDD_H

#include <stdint.h>

typedef struct BDDNode
{
	struct BDDNode *lo, *hi;
	uint64_t path_count;
	uint16_t edge_count;
	uint16_t ref_count;
	uint16_t mate[];
} BDDNode;

#define BDD_ONE ((BDDNode*)0x1)
#define BDD_ZERO ((BDDNode*)0x0)

uint64_t count_and_free(BDDNode* root);

#endif /* end of include guard: BDD_H */
