#ifndef HASH_H

#define HASH_H

#include <stddef.h>

#include "bdd.h"

typedef struct _HashTable HashTable;
typedef struct _HashIterator HashIterator;

HashTable* new_hash(size_t mate_length);

BDDNode* insert_hash(HashTable* table, uint16_t* mate, uint16_t edge_count);

size_t size_hash(HashTable* table);

HashIterator* begin_hash_iter(HashTable* table);

BDDNode* next_hash_iter(HashIterator* iter);

void clear_hash(HashTable* table);

void free_hash(HashTable* table);

#endif /* end of include guard: HASH_H */
