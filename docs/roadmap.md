# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Best-case generator bounds

[1 + i](proofs/one-i-best-case.md), [1-866-025-4037](proofs/phone-profile.md#best-case-bounds),
[2D-Reverse](proofs/two-d-reverse-best-case.md), [6-5](proofs/6-5-best-case.md), [A Painter Ant](proofs/a-painter-ant-best-case.md), [artppeice](proofs/artppeice-best-case.md), [B-tapemark](proofs/b-tapemark-best-case.md),
[Back](proofs/back-best-case.md), [Backstroke](proofs/backstroke-best-case.md), [Befunge and Fish](proofs/befunge-fish-best-case.md), [BFStack](proofs/bfstack-best-case.md), [Bifunge](proofs/bifunge-best-case.md),
[bit~](proofs/bit-tilde-best-case.md), [Bitwise Cyclic Tag and Cyclic tag](proofs/cyclic-tags-best-case.md), [Bitdeque](proofs/bitdeque-size.md#best-case-bounds), [Bleh](proofs/bleh-size.md#best-case-bounds), [Blindfolded Arithmetic, Chicken and Fargo](proofs/whole-input-best-case.md), [brainfuck](proofs/brainfuck-size.md#best-case-bounds), [Bruijndejx](proofs/bruijndejx-size.md#best-case-bounds), [BrainIf](proofs/brainif-size.md#best-case-bounds), [Caballo](proofs/caballo-best-case.md), [Circlefuck](proofs/circlefuck-best-case.md), [Circuit Diagram](proofs/circuit-diagram-sharing.md#best-case-bounds), [Clockwise](proofs/clockwise-best-case.md), [Collatz Multiverse](proofs/collatz-multiverse-best-case.md), [Combientièm](proofs/combientiem-best-case.md), [Container](proofs/container-size.md#best-case-bounds), [FALSE](proofs/false-best-case.md), [Forbin](proofs/forbin-size.md#best-case-bounds), [CreativeScript v2](proofs/creativescript-v2-best-case.md),
[FRACTRAN](proofs/fractran-size.md#best-case-bounds), [REFRACTRAN](proofs/refractran-size.md#best-case-bounds), [!dragon!eater!67!loves!eating!children!](proofs/dragon-eater-best-case.md), [Dimensional](proofs/dimensional-best-case.md), [EGL](proofs/egl-best-case.md), [Emblema](proofs/emblema-best-case.md), [Eval and Underload](proofs/eval-underload-best-case.md), [Globe](proofs/globe-best-case.md), [Hot](proofs/hot-profile.md#best-case-bounds),
[Inject](proofs/inject-best-case.md), [INTERCAL](proofs/intercal-size.md#best-case-bounds), [IEBEL and Quassaunt](proofs/quassaunt-iebel-best-case.md), [kxgxyo](proofs/kxgxyo-best-case.md), [Kiss](proofs/kiss-profile.md#best-case-bounds),
[Retrograde](proofs/retrograde-best-case.md), [LaserFuck](proofs/laserfuck-race.md#best-case-bounds), [Lorry](proofs/lorry-best-case.md), [Markont](proofs/markont-size.md#best-case-bounds), [Minsky Swap](proofs/minsky-swap-resources.md#best-case-bounds), [moar cheese :3](proofs/moar-cheese-best-case.md),
[Nandypants](proofs/nandypants-best-case.md), [Nybbleist](proofs/nybbleist-best-case.md), [oBrainfuck](proofs/obrainfuck-best-case.md), [Painfuck](proofs/painfuck-size.md#best-case-bounds), [Pilas](proofs/pilas-best-case.md), [Q-BAL](proofs/q-bal-best-case.md), [Qrain](proofs/qrain-best-case.md), [ROTfuck](proofs/rotfuck-best-case.md), [SendStuff](proofs/sendstuff-best-case.md), [Shakespeare](proofs/shakespeare-best-case.md), [SLOW ACV MAMMALIAN](proofs/slow-acv-best-case.md), [Smallfuck](proofs/smallfuck-size.md#best-case-bounds), [Smu](proofs/smu-size.md#best-case-bounds), [Sonata](proofs/sonata-best-case.md),
[Subleq and S*bleq](proofs/subleq-best-case.md), [/// and Thue](proofs/slashes-thue-best-case.md),
[StackFlow](proofs/stackflow-size.md#best-case-bounds), [Stisp](proofs/stisp-best-case.md), [Suffolk](proofs/suffolk-best-case.md), [Super SNUSP](proofs/super-snusp-best-case.md), [Taglate](proofs/taglate-best-case.md), [Trml](proofs/trml-best-case.md), [Tubes](proofs/tubes-best-case.md), [Turing Code](proofs/turing-code-size.md#best-case-bounds), [Unary](proofs/unary-best-case.md), [Unlambda](proofs/unlambda-best-case.md), [Unsquare](proofs/unsquare-best-case.md) and [Whitespace](proofs/whitespace-best-case.md)
have proofs of all three minima for every input count. For the remaining generators, include constants and minimize
source length over admitted tables, and execution steps and peak workspace
over complete runs on valid rows. Exhibit a witness for each minimum.
[Malbolge](proofs/malbolge-best-case.md) has exact size and execution minima at all seventeen arities and exact workspace minima through six inputs.
[Piet](proofs/piet-best-case.md) has linear best-case area, exact through 44 inputs, and workspace of $3\log_2 n+O(1)$ bits, exact through 39 inputs. Execution is exact through 37 inputs and at 39 inputs; best-case execution is $2n+O(\sqrt n)$.
[Algebraic Programming Language](proofs/algebraic-best-case.md) has exact size and execution minima, with $\Theta(n\log(n+1))$-bit workspace exact through 38 inputs.
[Yayimhere-like esolang II](proofs/yayimhere-profile.md#best-case-bounds) has exact size and execution minima and $59n\log_2 n+O(n)$ bits of best-case workspace, exact through fifteen inputs.
[3x](proofs/three-x-best-case.md) has exact size and execution minima.
Its best-case workspace is linear and at least $14n/29$ bits from 37,749,720 inputs, with exact minima through 384 and at 398–697 inputs.
[Monotonic Boolfuck](proofs/monotonic-boolfuck-workspace.md#best-case-bounds) and
[Boolfuck](proofs/boolfuck-size.md#best-case-bounds) have exact size and execution minima
and an exact workspace minimum through three inputs.
[Flipscript](proofs/flipscript-size.md#best-case-bounds) has an exact size minimum
and exact execution and workspace minima through 137 inputs.
[Decleq](proofs/decleq-size.md#best-case-bounds) has an exact execution minimum
and exact size and workspace minima through 64 inputs.
[Line](proofs/line-sharing.md#best-case-bounds) has an exact execution minimum
and exact area and workspace minima through three inputs.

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
