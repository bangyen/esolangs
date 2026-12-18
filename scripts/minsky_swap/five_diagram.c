/* Minsky Swap n=5: the diagram route's length over every table.

   Ports len(_render(*_diagram(table)).source) from
   src/esolangs/languages/minsky_swap/generator.py.  `check` prints it for
   tables given as 32-character strings, to compare with the generator;
   `scan lo hi` takes the maximum over tables lo..hi-1, a 32-bit int whose
   bit 31-i is row i, with a histogram from 160.  The full scan takes
   about 26 CPU-minutes; split the range across processes:

       cc -O2 -o five_diagram five_diagram.c
       ./five_diagram scan 0 4294967296      # max 163
*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define N 5
#define T 32
#define R 2
static int V(int i) { return 4 * (i / 2) + i % 2; }
static int digits(int x) { int d = 1; while (x >= 10) { x /= 10; d++; } return d; }

static int length_of(const int *rows) {
    int ids[N + 1][T]; int size[N + 1];
    memcpy(ids[N], rows, sizeof(int) * T); size[N] = T;
    int fresh = 2;
    for (int d = N - 1; d >= 0; d--) {
        int s = size[d + 1] / 2, seen0[T], seen1[T], seenid[T], ns = 0;
        for (int k = 0; k < s; k++) {
            int z = ids[d + 1][2 * k], o = ids[d + 1][2 * k + 1];
            if (z == o && z < 2) { ids[d][k] = z; continue; }
            int f = -1;
            for (int j = 0; j < ns; j++) if (seen0[j] == z && seen1[j] == o) { f = seenid[j]; break; }
            if (f < 0) { f = fresh++; seen0[ns] = z; seen1[ns] = o; seenid[ns++] = f; }
            ids[d][k] = f;
        }
        size[d] = s;
    }
    /* targets: digits sum and count; pos = command chars */
    int pos = 6, ndig = 1, ntar = 3, end_refs = 2; /* 6, end, end */
    int val_node[64], val_v[64], nval = 1; val_node[0] = ids[0][0]; val_v[0] = 0;
    for (int d = 0; d < N; d++) {
        int cn[64], c0[64], c1[64], nc = 0;
        for (int k = 0; k < (1 << d); k++) {
            int node = ids[d][k];
            if (node <= 1) continue;
            int dup = 0; for (int j = 0; j < nc; j++) if (cn[j] == node) { dup = 1; break; }
            if (dup) continue;
            cn[nc] = node; c0[nc] = ids[d + 1][2 * k]; c1[nc] = ids[d + 1][2 * k + 1]; nc++;
        }
        if (!nc) { pos += R * (N - d); break; }
        int nx[64], nn = 0;
        for (int j = 0; j < nc; j++) {
            int pr[2] = {c0[j], c1[j]};
            for (int b = 0; b < 2; b++) {
                int c = pr[b]; if (c <= 1) continue;
                int dup = 0; for (int q = 0; q < nn; q++) if (nx[q] == c) { dup = 1; break; }
                if (!dup) nx[nn++] = c;
            }
        }
        /* sums */
        int sum_child[256]; int has[256]; memset(has, 0, sizeof has); int top = -1;
        for (int j = 0; j < nc; j++) {
            int v = -1; for (int q = 0; q < nval; q++) if (val_node[q] == cn[j]) { v = val_v[q]; break; }
            for (int b = 0; b < 2; b++) {
                int sidx = v + 2 * b; sum_child[sidx] = b ? c1[j] : c0[j]; has[sidx] = 1;
                if (sidx > top) top = sidx;
            }
        }
        int order0 = nn ? nx[nn - 1] : -1;
        int jump = sum_child[top] <= 1 || sum_child[top] != order0;
        int cascade = top + jump;
        pos += R + cascade;
        /* ladder entries: order = nexts by value desc = nx reversed */
        int entry_node[64], entry_pos[64], rl = 0;
        for (int i = 0; i < nn; i++) {
            int child = nx[nn - 1 - i];
            entry_node[i] = child; entry_pos[i] = pos + rl + 1;
            int below = (i + 1 < nn) ? V(nn - 2 - i) : 0;
            rl += V(nn - 1 - i) - below;
        }
        for (int m = 0; m < cascade; m++) {
            int t;
            if (!has[m]) t = 1;
            else {
                int c = sum_child[m];
                if (c == 0) t = 2; else if (c == 1) t = 3;
                else { t = -1; for (int i = 0; i < nn; i++) if (entry_node[i] == c) { t = entry_pos[i]; break; } }
            }
            ndig += digits(t); ntar++;
        }
        pos += rl;
        for (int i = 0; i < nn; i++) { val_node[i] = nx[i]; val_v[i] = V(i); }
        nval = nn;
    }
    int end = pos + 1;
    ndig += end_refs * digits(end);
    return pos + 1 + ndig + (ntar - 1);
}

int main(int argc, char **argv) {
    int rows[T];
    if (!strcmp(argv[1], "check")) {
        for (int a = 2; a < argc; a++) {
            for (int i = 0; i < T; i++) rows[i] = argv[a][i] - '0';
            printf("%d\n", length_of(rows));
        }
        return 0;
    }
    uint64_t lo = strtoull(argv[2], 0, 10), hi = strtoull(argv[3], 0, 10);
    int best = 0; uint64_t arg = 0; long hist[400] = {0};
    for (uint64_t x = lo; x < hi; x++) {
        for (int i = 0; i < T; i++) rows[i] = (x >> (31 - i)) & 1;
        int L = length_of(rows); hist[L]++;
        if (L > best) { best = L; arg = x; }
    }
    printf("max %d at %llu\n", best, (unsigned long long)arg);
    for (int L = 0; L < 400; L++) if (hist[L] && L >= 160) printf("  %d: %ld\n", L, hist[L]);
    return 0;
}
