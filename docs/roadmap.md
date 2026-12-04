# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Best-case generator bounds

[1 + i](proofs/one-i-best-case.md), [1-866-025-4037](proofs/phone-profile.md#best-case-bounds),
[2D-Reverse](proofs/two-d-reverse-best-case.md), [6-5](proofs/6-5-best-case.md), [A Painter Ant](proofs/a-painter-ant-best-case.md), [artppeice](proofs/artppeice-best-case.md), [B-tapemark](proofs/b-tapemark-best-case.md),
[Back](proofs/back-best-case.md), [Backstroke](proofs/backstroke-best-case.md), [Befunge and Fish](proofs/befunge-fish-best-case.md), [BFStack](proofs/bfstack-best-case.md), [Bifunge](proofs/bifunge-best-case.md),
[bit~](proofs/bit-tilde-best-case.md), [Bitwise Cyclic Tag and Cyclic tag](proofs/cyclic-tags-best-case.md), [Bitdeque](proofs/bitdeque-size.md#best-case-bounds), [Blindfolded Arithmetic, Chicken and Fargo](proofs/whole-input-best-case.md), [brainfuck](proofs/brainfuck-size.md#best-case-bounds), [Bruijndejx](proofs/bruijndejx-size.md#best-case-bounds), [BrainIf](proofs/brainif-size.md#best-case-bounds), [Caballo](proofs/caballo-best-case.md), [Circlefuck](proofs/circlefuck-best-case.md), [Circuit Diagram](proofs/circuit-diagram-sharing.md#best-case-bounds), [Clockwise](proofs/clockwise-best-case.md), [Collatz Multiverse](proofs/collatz-multiverse-best-case.md), [Combientièm](proofs/combientiem-best-case.md), [Container](proofs/container-size.md#best-case-bounds), [FALSE](proofs/false-best-case.md), [Forbin](proofs/forbin-size.md#best-case-bounds), [CreativeScript v2](proofs/creativescript-v2-best-case.md),
[FRACTRAN](proofs/fractran-size.md#best-case-bounds), [REFRACTRAN](proofs/refractran-size.md#best-case-bounds), [!dragon!eater!67!loves!eating!children!](proofs/dragon-eater-best-case.md), [Dimensional](proofs/dimensional-best-case.md), [EGL](proofs/egl-best-case.md), [Emblema](proofs/emblema-best-case.md), [Eval and Underload](proofs/eval-underload-best-case.md), [Globe](proofs/globe-best-case.md), [Hot](proofs/hot-profile.md#best-case-bounds),
[Inject](proofs/inject-best-case.md), [INTERCAL](proofs/intercal-size.md#best-case-bounds), [IEBEL and Quassaunt](proofs/quassaunt-iebel-best-case.md), [kxgxyo](proofs/kxgxyo-best-case.md), [Kiss](proofs/kiss-profile.md#best-case-bounds),
[Retrograde](proofs/retrograde-best-case.md), [LaserFuck](proofs/laserfuck-race.md#best-case-bounds), [Lorry](proofs/lorry-best-case.md), [Markont](proofs/markont-size.md#best-case-bounds), [Minsky Swap](proofs/minsky-swap-resources.md#best-case-bounds), [moar cheese :3](proofs/moar-cheese-best-case.md),
[Nandypants](proofs/nandypants-best-case.md), [Nybbleist](proofs/nybbleist-best-case.md), [oBrainfuck](proofs/obrainfuck-best-case.md), [Painfuck](proofs/painfuck-size.md#best-case-bounds), [Q-BAL](proofs/q-bal-best-case.md), [Qrain](proofs/qrain-best-case.md), [ROTfuck](proofs/rotfuck-best-case.md), [SendStuff](proofs/sendstuff-best-case.md), [Shakespeare](proofs/shakespeare-best-case.md), [SLOW ACV MAMMALIAN](proofs/slow-acv-best-case.md), [Smallfuck](proofs/smallfuck-size.md#best-case-bounds), [Smu](proofs/smu-size.md#best-case-bounds), [Sonata](proofs/sonata-best-case.md),
[Subleq and S*bleq](proofs/subleq-best-case.md), [/// and Thue](proofs/slashes-thue-best-case.md),
[StackFlow](proofs/stackflow-size.md#best-case-bounds), [Stisp](proofs/stisp-best-case.md), [Suffolk](proofs/suffolk-best-case.md), [Super SNUSP](proofs/super-snusp-best-case.md), [Taglate](proofs/taglate-best-case.md), [Trml](proofs/trml-best-case.md), [Tubes](proofs/tubes-best-case.md), [Turing Code](proofs/turing-code-size.md#best-case-bounds), [Unary](proofs/unary-best-case.md), [Unsquare](proofs/unsquare-best-case.md) and [Whitespace](proofs/whitespace-best-case.md)
have proofs of all three minima for every input count. For the remaining generators, include constants and minimize
source length over admitted tables, and execution steps and peak workspace
over complete runs on valid rows. Exhibit a witness for each minimum.
[Malbolge](proofs/malbolge-best-case.md) has exact size and execution minima at all seventeen arities and exact workspace minima through six inputs.
[Piet](proofs/piet-best-case.md) has linear best-case area, exact through 44 inputs, and workspace of $3\log_2 n+O(1)$ bits, exact through 39 inputs. Execution is exact through 37 inputs and at 39 inputs; best-case execution is $2n+O(\sqrt n)$.
[Unlambda](proofs/unlambda-best-case.md) has exact size and workspace minima and linear best-case execution, exact through 59 inputs.
[Algebraic Programming Language](proofs/algebraic-best-case.md) has exact size and execution minima, with $\Theta(n\log(n+1))$-bit workspace exact through 38 inputs.
[Yayimhere-like esolang II](proofs/yayimhere-profile.md#best-case-bounds) has exact size and execution minima and $\Theta(n\log(n+1))$ bits of best-case workspace, exact at one input.
[Pilas](proofs/pilas-best-case.md) has exact size and execution minima and $4\log_2 n+O(1)$ bits of best-case workspace, exact through five inputs.
[3x](proofs/three-x-best-case.md) has exact size and execution minima.
Its best-case workspace is linear, with exact minima through 205 inputs.
[Bleh](proofs/bleh-size.md#best-case-bounds) has exact size and execution minima and a workspace minimum known within additive $O(\log(n+1))$ bits, exact through 2,097,151 inputs.
[Monotonic Boolfuck](proofs/monotonic-boolfuck-workspace.md#best-case-bounds) and
[Boolfuck](proofs/boolfuck-size.md#best-case-bounds) have exact size and execution minima
and an exact workspace minimum through three inputs.
[Flipscript](proofs/flipscript-size.md#best-case-bounds) has an exact size minimum
and exact execution and workspace minima through 137 inputs.
[Decleq](proofs/decleq-size.md#best-case-bounds) has an exact execution minimum
and exact size and workspace minima through 64 inputs.
[Line](proofs/line-sharing.md#best-case-bounds) has an exact execution minimum
and exact area and workspace minima through three inputs.

## Shared subtables

Two generators give a narrow table, with at most three distinct
subtables per input level and not symmetric, no saving over a random
one. At n=8 narrow tables average at least 0.95x random, and grow at
least 2.5x from n=6: Bitwise Cyclic Tag and Cyclic tag. For
each, race a route that emits each distinct subtable once against the
shipped build, ship it where it is smaller, and update the resource
evidence in the same commit. Where the language cannot reach shared code
in fewer cells than it saves, say why in the generator docstring.
Bifunge's reduced diagram is the template: it cut narrow tables 77% at
n=8, and 2D-Reverse's 64%, where a reversible grid joins paths only
after tagging the spent input cell. /// names each shared subtable with
a rewrite rule: -69% narrow, -53% random at n=8. Minsky Swap holds the
node in a register and jumps from one cascade per input into + ladders:
-75% narrow at n=8. Tubes holds the subtable's id in memory, so each
level merges back to one path: -59% area narrow at n=8. Eval stages each
level group's subtable id beside the inputs and halves a list of child
ids: -44% narrow at n=8. Backstroke keeps one router pair per subtable,
each fetching its child's pair behind the next input: -75% narrow at
n=8. Clockwise rebuilds each subtable's rank in the accumulator from one
lane per child, zeroed before it merges: -83% area narrow at n=8. Bitwise Cyclic Tag and Cyclic tag shrink only symmetric tables (the
counted route). On narrow tables their size grows exponentially:
Cyclic tag 257-433 chars at n=8, 9,617-18,577 at n=14; Bitwise Cyclic Tag
851-1,683 and 53,279-106,527. Phase is additive within a round, so sharing
needs a round per level: input copies of length 0 mod P re-appended at the
front, the node a phase slot. Unbuilt, it is estimated at P^2 chars for
P >= 2n + 2N node slots (about 2x that for Bitwise Cyclic Tag). Levels
share slots only for a level-independent automaton, which the counted
route already covers, so N is the sum of level widths: P ~ 106 at n=14,
~11,200 chars for Cyclic tag and ~22,400 for Bitwise Cyclic Tag. That
loses at n=8 and is estimated to win from n~12 (Bitwise Cyclic Tag) and
n~14 (Cyclic tag). Build it and race it there.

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
