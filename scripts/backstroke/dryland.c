/* Dryland Backstroke: the longest halting run over every program of N instructions.

   What an instruction does is chosen when it first runs.  Only the places it
   changes matter, so there are at most N! choices.  N=5 takes 14 CPU-seconds:

       cc -O3 -DN=5 -o dryland dryland.c
       ./dryland      # longest 33, 330314524 halting runs, 1478707200 choices

   The control, N=1 to 4, gives 1, 3, 7 and 15, as on the wiki page.  A run that
   goes on for longer than there are states would be an endless loop, and aborts.
*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifndef N
#define N 5
#endif
#define ORDERS 5040   /* 7! */
#define EFFECTS 4000

static int orders;
static unsigned char order[ORDERS][N];  /* new place j gets the cell at order[j] */
static int after[N][ORDERS];            /* where the instruction at p ends up */
static int effects;                     /* the distinct effects, relative to p */
static signed char effect[EFFECTS][2 * N + 1];
static int effect_of[N][ORDERS];
static int order_of[EFFECTS][N];        /* -1 where it leaves the program */

static int chosen[N], best_choice[N], best;
static long long choices, halts;

static void permute(unsigned char *row, int k) {
    if (k == N) { memcpy(order[orders++], row, N); return; }
    for (int i = k; i < N; i++) {
        unsigned char t = row[k]; row[k] = row[i]; row[i] = t;
        permute(row, k + 1);
        t = row[k]; row[k] = row[i]; row[i] = t;
    }
}

static void prepare(void) {
    unsigned char row[N];
    for (int i = 0; i < N; i++) row[i] = i;
    permute(row, 0);
    memset(order_of, -1, sizeof order_of);
    for (int p = 0; p < N; p++)
        for (int k = 0; k < orders; k++) {
            signed char e[2 * N + 1];
            memset(e, 100, sizeof e);   /* a place that does not change */
            for (int j = 0; j < N; j++) {
                if (order[k][j] != j) e[j - p + N] = order[k][j] - p;
                if (order[k][j] == p) after[p][k] = j;
            }
            int q = 0;
            while (q < effects && memcmp(effect[q], e, sizeof e)) q++;
            if (q == effects) memcpy(effect[effects++], e, sizeof e);
            effect_of[p][k] = q;
            order_of[q][p] = k;
        }
}

static void halted(int steps) {
    halts++;
    if (steps > best) { best = steps; memcpy(best_choice, chosen, sizeof chosen); }
}

static void run(const unsigned char *start, int p, int steps) {
    unsigned char cells[N], next[N];
    memcpy(cells, start, N);
    for (;;) {
        int own = cells[p];
        if (chosen[own] < 0) {
            for (int k = 0; k < orders; k++) {
                int q = after[p][k];
                choices++;
                chosen[own] = effect_of[p][k];
                if (q == N - 1) { halted(steps + 1); continue; }
                for (int j = 0; j < N; j++) next[j] = cells[order[k][j]];
                run(next, q + 1, steps + 1);
            }
            chosen[own] = -1;
            return;
        }
        int k = order_of[chosen[own]][p];
        if (k < 0) return;
        int q = after[p][k];
        steps++;
        if (q == N - 1) { halted(steps); return; }
        if (steps > N * orders) { puts("endless"); exit(1); }
        for (int j = 0; j < N; j++) next[j] = cells[order[k][j]];
        memcpy(cells, next, N);
        p = q + 1;
    }
}

int main(void) {
    unsigned char start[N];
    prepare();
    for (int i = 0; i < N; i++) { start[i] = i; chosen[i] = -1; }
    run(start, 0, 0);
    printf("longest %d, %lld halting runs, %lld choices\n", best, halts, choices);
    for (int i = 0; i < N; i++) {
        printf("  instruction %d:", i);
        for (int j = 0; best_choice[i] >= 0 && j < 2 * N + 1; j++)
            if (effect[best_choice[i]][j] != 100)
                printf(" %+d gets %+d", j - N, effect[best_choice[i]][j]);
        puts("");
    }
}
