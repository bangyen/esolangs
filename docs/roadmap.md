# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## T log T resources

Workspace is T log T in Backstroke, Collatz Multiverse, Dimensional,
Flipscript, Globe, Tubes, Turing Code, Unlambda and 2D-Reverse.
Backstroke's scaling and Flipscript's execution are too.
For each, ship a linear route or prove the log factor is forced.

## Constant folding exceptions

Ten generators fold a constant span only locally (`folding_constant_local`).
Zero half against random at n=16, in characters (Befunge at its n=13 cap):
SLOW ACV MAMMALIAN 6,522,496 / 6,522,496, B-tapemark 578,826 / 578,826,
artppeice 264,095 / 264,095, bit~ 164,250 / 180,716, moar cheese :3
131,496 / 131,496, EGL 83,422 / 99,797, Circlefuck 66,552 / 66,552, Globe
16,394 / 17,089, Fish 11,049 / 11,049, Befunge 1,545 / 1,545. StackFlow,
Dimensional, Turing Code and A Painter Ant keep native folds (a zero half
0.50-0.65x random). Two give a reason (`folding_constant`): Lorry (625,739 /
790,765; skipping a run needs a counter built at run time) and Malbolge (a
constant half costs what random does, 15,260 at n=12; from n=16 every table
fills the 59,049-word store). Chicken, oBrainfuck and ROTfuck fold a leading
half but not a quarter. Race a fold on tables with a constant half or
quarter, ship it where smaller, and drop the exception.

## Unmeasured execution

Befunge, Malbolge and Unary declare execution `unmeasured`. Replace each
with a measured worst over the witnesses or a proved bound.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Every page through 2026-12-04 is screened,
uncategorized articles included.

## Wiki shortlist

*Admission:* refresh the public-implementation check and apply the
[curation rules](limitations.md#curation). Verify the complete interpreter
and generator before adding each language.

- [Very logical esolang](https://esolangs.org/w/index.php?oldid=205875):
  combinatory logic on {C,G,I,L,O} (no K, no S; G, L, O as in the linked
  Combinatory logic table), leftmost reduction, bit I/O by `1`/`0` (print)
  and `?` (read a bit, pick one of two arguments). Generator: a `?` decision
  tree ending in `1I` or `0I`.
