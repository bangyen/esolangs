# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Constant folding exceptions

Nine generators fold a constant span only locally (`folding_constant_local`).
Zero half against random at n=16, in characters (Befunge at its n=13 cap):
B-tapemark 578,826 / 578,826,
artppeice 264,095 / 264,095, bit~ 164,250 / 180,716, moar cheese :3
131,496 / 131,496, EGL 83,422 / 99,797, Circlefuck 66,552 / 66,552, Globe
16,394 / 17,089, Fish 11,049 / 11,049, Befunge 1,545 / 1,545. StackFlow,
Dimensional, Turing Code and A Painter Ant keep native folds (a zero half
0.50-0.65x random). SLOW ACV MAMMALIAN folds either constant half at
cell modulus 256 (3,374,706 / 6,522,496); quarters and cell modulus 255
remain. Two give a reason (`folding_constant`): Lorry (625,739 /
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
