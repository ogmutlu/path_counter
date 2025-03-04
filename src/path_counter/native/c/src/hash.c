#include "../include/hash.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

// Initial power of 2 for the hash table array size.
#define INITIAL_SIZE_POWER 6

// Fill threshold at which to increase the size of the backing array.
#define UPSIZE_THRESHOLD 0.6f

struct _HashEntry
{
	// Store the hash value of an entry together with it
	// to avoid having to recompute it on every comparison.
	uint64_t hash;
	BDDNode* node;
};

struct _HashIterator
{
	HashTable* table;
	size_t table_size;
	size_t index;
};

struct _HashTable
{
	// Size of the array backing the table. Always a power of 2. 
	size_t table_size;
	// Log of table_size. Stored for convenience.
	size_t table_size_power;
	size_t entry_count;
	uint16_t mate_length;

	// The hash function hashes 64 bits of a mate array at a time,
	// each with their own multiplier (i.e., hash function).

	// Remainder of mate_length modulo 8 bytes.
	uint16_t mate_remainder;
	// Length of hash_multipliers.
	uint16_t hash_number;
	uint64_t* hash_multipliers;
	struct _HashEntry* table;
};

/**
 * Generate count random multipliers for the hash function and store them in multipliers.
 */
static inline void generate_hash_multipliers(uint64_t* multipliers, size_t count);

/**
 * The actual hash function used by the table.
 */
static inline uint64_t hash(HashTable* table, uint16_t* mate);

/**
 * Increase the size of a HashTable to the next power of 2.
 * Note that a HashTable is never shrunk since doing so was not beneficial in benchmarks.
 */
static inline void resize_hash(HashTable* table);

HashTable* new_hash(size_t mate_length)
{
	HashTable* table = (HashTable*)malloc(sizeof(HashTable));
	table->table_size = 1 << INITIAL_SIZE_POWER;
	table->table_size_power = INITIAL_SIZE_POWER;
	table->entry_count = 0;
	table->mate_length = mate_length;
	size_t hash_coverage = (sizeof(uint64_t) / sizeof(uint16_t));
	table->hash_number = ceil((float)mate_length / hash_coverage);
	table->mate_remainder = hash_coverage * table->hash_number - mate_length;
	table->table = (struct _HashEntry*)calloc(table->table_size, sizeof(struct _HashEntry));

	table->hash_multipliers = (uint64_t*)malloc(table->hash_number * sizeof(uint64_t));
	generate_hash_multipliers(table->hash_multipliers, table->hash_number);

	return table;
}

BDDNode* insert_hash(HashTable* table, uint16_t* mate, char* duplicate)
{
	uint64_t h = hash(table, mate);
	size_t i = h;

	// Use linear probing to find a space for the entry or its duplicate.
	while (table->table[i].node != NULL)
	{
		if (h == table->table[i].hash)
		{
			if (!memcmp(mate, table->table[i].node->mate, sizeof(uint16_t) * table->mate_length))
			{
				*duplicate = 1;
				return table->table[i].node;
			}
		}
		++i;
		if (i >= table->table_size)
			i = 0;
	}

	// Found space for the entry and no duplicate - insert the entry.
	// Initializing the members of the BDDNode correctly is critical.

	BDDNode* node = (BDDNode*)malloc(sizeof(BDDNode));
	node->mate = mate;
	node->ref_count = 0;
	node->path_count = UNVISITED;
	node->hi = BDD_ZERO;
	node->min_edges = UINT16_MAX;
	node->max_edges = 0;
	++table->entry_count;
	table->table[i].hash = h;
	table->table[i].node = node;

	if (table->entry_count > UPSIZE_THRESHOLD * table->table_size)
		resize_hash(table);

	*duplicate = 0;
	return node;
}

size_t size_hash(HashTable* table) { return table->entry_count; }

HashIterator* begin_hash_iter(HashTable* table)
{
	HashIterator* iter = malloc(sizeof(HashIterator));
	iter->table = table;
	iter->table_size = table->table_size;
	iter->index = 0;
	return iter;
}

BDDNode* next_hash_iter(HashIterator* iter)
{
	while (iter->table->table[iter->index].node == NULL && iter->index < iter->table_size)
		++iter->index;

	if (iter->index >= iter->table_size)
		return NULL;

	return iter->table->table[iter->index++].node;
}

void clear_hash(HashTable* table)
{
	table->entry_count = 0;
	memset(table->table, 0, sizeof(struct _HashEntry) * table->table_size);
}

void free_hash(HashTable* table)
{
	free(table->hash_multipliers);
	free(table->table);
	free(table);
}

static inline void generate_hash_multipliers(uint64_t* multipliers, size_t count)
{
	// Pseudorandom hash multipliers seeded by the current time.
	srand((int)time(NULL));
	for (size_t i = 0; i < count; ++i)
	{
		// Hash multipliers must be odd (i.e., coprime to all table sizes, which are powers of 2)
		// in order to ensure a good distribution of the entries.
		// rand() only returns int32_t, so run it twice to get 64 bits of randomness
		// (actually 62 since the bits 31 and 63 are always unset).
		uint64_t next;
		do
		{
			next = rand();
		} while ((next & 1) == 0);
		multipliers[i] = (uint64_t)next;
		multipliers[i] |= (uint64_t)rand() << 32;
	}
}

static inline uint64_t hash(HashTable* table, uint16_t* mate)
{
	// Hash function implementation derived from recommendations in
	// The Art of Computer Programming, Volume 2 by Donald Knuth.
	// Multiplicatively hashes mate in 64-bit blocks and XORs the hashes together.
	// This means that reorderings of the 64-bit blocks result in the same hash value,
	// but this is unlikely to occur with mate arrays.
	uint64_t hash = 0;

	uint64_t* mate_stride = (uint64_t*)mate;
	for (size_t i = 0; i < table->hash_number; ++i)
	{
		uint64_t key;
		if (i == table->hash_number - 1u)
		{
			// Special handling for the last part of the mate array (mate_remainder),
			// which may not be 64 bits long.
			uint16_t* mate_end = (uint16_t*)mate_stride;
			switch (table->mate_remainder)
			{
			case 0:
				key = *mate_stride;
				break;
			case 1:
				key = (uint64_t)*mate_end << 16;
				break;
			case 2:
				key = (uint64_t)*mate_end + ((uint64_t)*(mate_end + 1) << 16);
				break;
			case 3:
				key = ((uint64_t)*mate_end) + ((uint64_t)*(mate_end + 1) << 16)
				    + ((uint64_t)*(mate_end + 2) << 32);
				break;
			default:
				key = 0;
			}
		}
		else
		{
			key = *(mate_stride++);
		}
		// XOR upper part of key onto lower part so higher-order bits are not lost in multiplication.
		key ^= key >> (64 - table->table_size_power);
		hash ^= (table->hash_multipliers[i] * key) >> (64 - table->table_size_power);
	}

	return hash;
}

static inline void resize_hash(HashTable* table)
{
	// Create new table and rehash all the elements.
	HashIterator* iter = begin_hash_iter(table);
	table->table_size_power += 1;
	table->table_size *= 2;
	struct _HashEntry* new_table
	    = (struct _HashEntry*)calloc(table->table_size, sizeof(struct _HashEntry));
	for (BDDNode* node = next_hash_iter(iter); node; node = next_hash_iter(iter))
	{
		uint64_t h = hash(table, node->mate);
		size_t i = h;
		while (new_table[i].node != NULL)
		{
			++i;
			if (i >= table->table_size)
				i = 0;
		}

		new_table[i].hash = h;
		new_table[i].node = node;
	}
	free(iter);
	free(table->table);
	table->table = new_table;
}
