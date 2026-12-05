# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Sharing exemptions past n=8

2 generators state a `sharing_exempt` reason under `[catalogue]`:
Monotonic Boolfuck and Piet. Monotonic Boolfuck's is a growth sketch:
without clearing a bit, a pointer index shares only symmetric tables.
Cyclic tag's exemption
held at n=8 and failed from n=14, where a P^2 diagram overtakes an
exponential walk. They grow about 4x per two inputs on narrow tables,
as on random ones. Two have a loop or conditional jump, which can
hold the node id as Minsky Swap, Tubes, kxgxyo (1,455 chars narrow at
n=16), Pilas (557), LaserFuck (6,360), Caballo (1,131), Retrograde (1,352), Emblema
(1,402), !dragon!eater!67!loves!eating!children! (2,041), Unsquare
(2,100), Taglate (2,808), Collatz Multiverse (10,543) and Trml (1,280,
a rewrite state per subtable) do. For each, build the route and race it, or turn the reason
into a growth argument.

## T log T resources

Workspace is T log T in A Painter Ant, B-tapemark, Backstroke, Collatz
Multiverse, Dimensional, Flipscript, Globe, Tubes, Turing Code, Unlambda
and 2D-Reverse; Backstroke's scaling and Flipscript's execution are too.
For each, ship a linear route or prove the log factor is forced.

## Constant folding exceptions

23 generators fold a constant span only locally (`folding_constant_local`):
A Painter Ant, artppeice, B-tapemark, Befunge, bit~, Blindfolded
Arithmetic, Chicken, Circlefuck, Dimensional, EGL, Fargo, Fish, Globe, moar cheese :3, Nybbleist, oBrainfuck, Q-BAL, ROTfuck,
SLOW ACV MAMMALIAN, Sonata, StackFlow, Super SNUSP and Turing Code; 6 give a reason (`folding_constant`): CreativeScript v2, Lorry,
Malbolge, Piet, Shakespeare and Whitespace. Race a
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
