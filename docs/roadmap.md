# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## T log T resources

Workspace is T log T in A Painter Ant, B-tapemark, Backstroke, Collatz
Multiverse, Dimensional, Flipscript, Globe, Monotonic Boolfuck (shared
route), Tubes, Turing Code, Unlambda and 2D-Reverse; Backstroke's scaling
and Flipscript's execution are too.
For each, ship a linear route or prove the log factor is forced.

## Constant folding exceptions

23 generators fold a constant span only locally (`folding_constant_local`):
A Painter Ant, artppeice, B-tapemark, Befunge, bit~, Blindfolded
Arithmetic, Chicken, Circlefuck, Dimensional, EGL, Fargo, Fish, Globe, moar cheese :3, Nybbleist, oBrainfuck, Q-BAL, ROTfuck,
SLOW ACV MAMMALIAN, Sonata, StackFlow, Super SNUSP and Turing Code; 5 give a reason (`folding_constant`): CreativeScript v2, Lorry,
Malbolge, Shakespeare and Whitespace. Race a
`subtree_ids` or `constant_span_test` fold on tables with a constant half
or quarter, ship it where smaller, and drop the exception.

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
