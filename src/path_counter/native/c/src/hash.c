#include "../include/hash.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

#define INITIAL_SIZE_POWER 3
#define RESIZE_THRESHOLD 0.6f

struct _HashEntry
{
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
	size_t table_size;
	size_t table_size_power;
	size_t entry_count;
	uint64_t detected_duplicates;
	uint16_t mate_length;
	uint16_t mate_remainder;
	uint16_t hash_number;
	uint64_t* hash_multipliers;
	struct _HashEntry* table;
};

static inline void generate_hash_multipliers(uint64_t* multipliers, size_t count);

static inline uint64_t hash(HashTable* table, uint16_t* mate);

static inline void resize_hash(HashTable* table);

HashTable* new_hash(size_t mate_length)
{
	HashTable* table = (HashTable*)malloc(sizeof(HashTable));
	table->table_size = 1 << INITIAL_SIZE_POWER;
	table->table_size_power = INITIAL_SIZE_POWER;
	table->detected_duplicates = 0;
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

BDDNode* insert_hash(HashTable* table, uint16_t* mate)
{
	uint64_t h = hash(table, mate);
	size_t i = h;

	while (table->table[i].node != NULL)
	{
		if (h == table->table[i].hash)
		{
			if (!memcmp(mate, table->table[i].node->mate, sizeof(uint16_t) * table->mate_length))
			//if (edge_count == table->table[i].node->edge_count
			//    && !memcmp(mate, table->table[i].node->mate, sizeof(uint16_t) * table->mate_length))
			{
				++table->detected_duplicates;
				return table->table[i].node;
			}
		}
		++i;
		if (i >= table->table_size)
			i = 0;
	}

	// Inserting entry.

	BDDNode* node = (BDDNode*)malloc(sizeof(BDDNode));
	uint16_t* bdd_mate = (uint16_t*)malloc(table->mate_length * sizeof(uint16_t));
	//node->edge_count = edge_count;
	node->mate = bdd_mate;
	memcpy(node->mate, mate, table->mate_length * sizeof(uint16_t));
	node->ref_count = 0;
	node->path_counts = NULL;
	node->path_count = UINT64_MAX;
	node->hi = BDD_ZERO;
	node->lo = BDD_ZERO;
	node->min_edges = UINT16_MAX;
	node->max_edges = 0;
	++table->entry_count;
	table->table[i].hash = h;
	table->table[i].node = node;

	if ((float)table->entry_count / table->table_size > RESIZE_THRESHOLD)
		resize_hash(table);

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
	printf("Hash table detected %lu total duplicates\n", table->detected_duplicates);
	free(table->hash_multipliers);
	free(table->table);
	free(table);
}

static inline void generate_hash_multipliers(uint64_t* multipliers, size_t count)
{
	for (size_t i = 0; i < count; ++i)
	{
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
	uint64_t hash = 0;

	uint64_t* mate_stride = (uint64_t*)mate;
	for (size_t i = 0; i < table->hash_number; ++i)
	{
		uint64_t key;
		if (i == table->hash_number - 1u)
		{
			uint16_t* mate_end = (uint16_t*)mate_stride;
			switch (table->mate_remainder)
			{
			case 0:
				//key = edge_count;
				key = *mate_stride;
				break;
			case 1:
				//key = edge_count + (*mate_end << 16);
				key = (uint64_t)*mate_end << 16;
				break;
			case 2:
				//key = edge_count + ((uint64_t)*mate_end << 16) + ((uint64_t)*(mate_end + 1) << 32);
				key = (uint64_t)*mate_end + ((uint64_t)*(mate_end + 1) << 16);
				break;
			case 3:
				//key = edge_count + ((uint64_t)*mate_end << 16) + ((uint64_t)*(mate_end + 1) << 32)
				//    + ((uint64_t)*(mate_end + 2) << 48);
				key = ((uint64_t)*mate_end) + ((uint64_t)*(mate_end + 1) << 16)
				    + ((uint64_t)*(mate_end + 2) << 32);
				break;
			default:
				// _Should_ never happen
				key = 0;
			}
		}
		else
		{
			key = *(mate_stride++);
		}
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
