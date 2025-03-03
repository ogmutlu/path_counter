#ifndef HASH_H

#define HASH_H

#include <stddef.h>

#include "bdd.h"

/**
 * Specialized hash table for holding BDDNodes in one SimPath iteration.
 * Only supports the operations required by SimPath.
 */
typedef struct _HashTable HashTable;

/**
 * One-time iterator over all of the entries of a HashTable. 
 */
typedef struct _HashIterator HashIterator;

/**
 * Create a new HashTable for BDDNodes with the given length of mate arrays.
 */
HashTable* new_hash(size_t mate_length);

/**
 * Insert a BDDNode into the HashTable.
 * The node is allocated and initialized using the given mate array and a pointer to it is returned.
 * The node is stored outside of the hash table and its memory must be managed by the caller.
 *
 * The out-parameter duplicate is set to 0 if the mate array does not match an existing entry.
 * In this case, the mate array is set as the new node's mate member.
 * Duplicate is set to 1 if mate matches an existing entry.
 * The mate array is not touched and can be reused if this happens.
 */
BDDNode* insert_hash(HashTable* table, uint16_t* mate, char* duplicate);

/**
 * Return the number of entries in the HashTable.
 */
size_t size_hash(HashTable* table);

/**
 * Create an iterator over all of the entries of the HashTable.
 * The iterator must be freed by the caller.
 * Modifications to the HashTable invalidate the iterator.
 */
HashIterator* begin_hash_iter(HashTable* table);

/**
 * Advance the HashIterator and return the next entry in the HashTable.
 * Returns NULL at the end of the table.
 */
BDDNode* next_hash_iter(HashIterator* iter);

/**
 * Clear all of the entries of the HashTable.
 * Does not affect the BDDNode entries of the table.
 */
void clear_hash(HashTable* table);

/**
 * Free the HashTable.
 * Does not affect the BDDNode entries of the table.
 */
void free_hash(HashTable* table);

#endif /* end of include guard: HASH_H */
