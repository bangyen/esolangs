# Thue average-case formulas

Choose the input row uniformly, with one digit and newline per
input. If $H$ is the peak text length on a row, its peak written
workspace is $8H+b(2n)$, where $b$ is bit length. All generated
text is ASCII, is rewritten, and consumes all $n$ lines.

| Unchunked layout | Mean steps | Peak text characters |
| --- | ---: | ---: |
| Constant | $2n+1$ | $n+2$ |
| Explicit rows | $2n$ | $n+1$ |
| Short residual tree | $3n+1$ | 2 |
| Counted | $2n+1$ | $n+3$ |
| Ordinary positional table of $T=2^n$ entries | $2T+3n-2$ | $T+3$ |
| Ordinary queued table of $T$ entries | $2T+3n-1$ | $T+n+3$ |

Constants and counted tables cost one read, one marker restore
per line and one final print. The counted restore can add one
count marker, but only after the read removed a round marker.
An explicit row costs $n$ reads, $n-1$ marker updates and a
print. A short tree costs ready expansion, read and dispatch
per level, then print. These counts and peaks are row-independent.

## Table layout adjustments

Count the startup edits and text peak before the first read.
A chunk chain costs one edit per chunk, tracking each length
change as payload replaces its marker. A shared-table frontier
costs one edit per inline symbol or reference and one to become
the return marker. It expands the referenced block in that same
edit. The return marker crosses the completed table once.
If it is packed, each crossing expands one pair symbol into two
entries, so this sweep takes $T/2$ edits. Otherwise it takes $T$.
A packed table without a frontier also expands in $T/2$ edits.
Include the initial text and all startup boundary lengths.

A halving round on $H$ entries costs $H+2$ after its start
rule. It reads once, rewrites $H/2$ pairs, turns the digit into
the return marker, then crosses $H/2$ survivors. The current
digit chooses which entry survives each pair, keeping the same
edit count and length changes. The start rule costs one edit,
except when the initial plain state already has its read marker.
A packed or chunked plain state starts with a return marker
and therefore pays for its first start. Each ignored queued
round costs three edits. For shortened start rules, count the
extra marker contractions and expansions wherever emitted,
including a final contraction if the print rule uses it.
These rules depend on round and table length. For each stage,
add the right-hand-side length minus the left-hand-side length
per edit, counting reads as one replacement digit and print as
an empty replacement. Keep the largest resulting length.
Constant chunking adds just the startup chain and its peak.

## Folded constant half

Only the digit read by the `Z` round can change the resource
counts within a fixed program. Its position is given by the
reversed round queue. Price two cases and average their step
counts and peaks with equal weights.

The `Z` round costs three edits to introduce the marker,
read the digit and select its path. On the kept half it leaves
all $T$ entries and subsequent `K` rounds halve normally.
On the constant half it erases the $T$ entries, one per edit,
then restores one answer entry. Subsequent `K` rounds then
cost the same three edits as ignored rounds. Include the
one-character growth when the `Z` start replaces `ZR` with
`MWR`. With an ordinary expanded queue and no startup,
the kept and constant paths take $2T+3n-1$ and $T+3n+2$
steps respectively. With startup, use the same edit counts
and the actual startup peak and length changes.

In every layout the generated marker determines the next
action. Startup uses a single frontier or chunk marker.
During a round only its digit or return marker matches a
table edit. A final print matches only with no queued rounds
and a single entry. Thus the interpreter's random match
selection gives the same resource counts as this stage ledger.
