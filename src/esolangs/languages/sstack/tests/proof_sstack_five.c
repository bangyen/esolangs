/* Enumerate only tables whose plain and single-label trees can ship 570 chars. */
#include <stdint.h>
#include <stdio.h>

enum { HALF_PEAK = 291, TARGET = 570 };
static uint16_t halves[HALF_PEAK + 1][65536];
static unsigned counts[HALF_PEAK + 1];

static int chars(int n, unsigned word) {
    if (!word || word == (1u << (1 << n)) - 1)
        return 3 * n + 3;
    if (n == 1 && word == 1)
        return 9;
    unsigned half = 1u << (n - 1);
    unsigned zero = word >> half;
    unsigned one = word & ((1u << half) - 1);
    if (zero == one)
        return 3 + chars(n - 1, zero);
    return 21 + chars(n - 1, zero) + chars(n - 1, one);
}

static int shared(uint32_t word, int plain) {
    int best_saving = 0;
    int picked = plain;

    /* A fold with >= 3 inputs loses >= 75 chars from 615. Every span
       at widths 8 and 4 is therefore live in the remaining tables.
       The first encounter breaks ties, with the shallower level first. */
    for (int width = 8; width >= 4; width /= 2) {
        int copies[256] = {0};
        unsigned mask = (1u << width) - 1;
        for (int shift = 32 - width; shift >= 0; shift -= width)
            ++copies[(word >> shift) & mask];
        for (int shift = 32 - width; shift >= 0; shift -= width) {
            unsigned block = (word >> shift) & mask;
            if (!block || block == mask)
                continue;
            int count = copies[block];
            int saving = (count - 1) * width;
            if (saving > best_saving) {
                best_saving = saving;
                int arity = width == 8 ? 3 : 2;
                picked = plain - (count - 1) * chars(arity, block) + 6 * count + 9;
            }
        }
    }
    return picked;
}

int main(void) {
    for (unsigned word = 0; word < 65536; ++word) {
        int size = chars(4, word);
        if (size > HALF_PEAK)
            return 1;
        halves[size][counts[size]++] = word;
    }
    for (int left = 0; left <= HALF_PEAK; ++left) {
        for (int right = 0; right <= HALF_PEAK; ++right) {
            int plain = 12 + 21 + left + right;
            if (plain < TARGET)
                continue;
            for (unsigned i = 0; i < counts[left]; ++i) {
                for (unsigned j = 0; j < counts[right]; ++j) {
                    uint32_t zero = halves[left][i], one = halves[right][j];
                    if (zero == one)
                        continue;
                    uint32_t word = (zero << 16) | one;
                    int deferred = shared(word, plain);
                    if (deferred >= TARGET)
                        printf("%lu %d %d\n", (unsigned long)word, plain, deferred);
                }
            }
        }
    }
    return 0;
}
