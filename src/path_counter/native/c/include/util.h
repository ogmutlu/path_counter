#ifndef UTIL_H

#define UTIL_H

#include <stdint.h>

static inline uint16_t fast_min(uint16_t a, uint16_t b)
{
	return a <= b ? a : b;
}

static inline uint16_t fast_max(uint16_t a, uint16_t b)
{
	return a >= b ? a : b;
}


#endif /* end of include guard: UTIL_H */
