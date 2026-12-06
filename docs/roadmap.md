# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Constant folding exceptions

Three generators fold a constant span only locally (`folding_constant_local`).
Zero half against random at n=16, in characters (Befunge at its n=13 cap):
Globe 16,394 / 17,089, Fish 11,049 / 11,049, Befunge 1,545 / 1,545.
StackFlow, Dimensional, Turing Code and A Painter Ant keep native folds (a
zero half 0.50-0.65x random). SLOW ACV MAMMALIAN races either constant half
and each constant quarter (3,374,706 and 6,229,008 / 6,522,496 at the
default). Two give a reason (`folding_constant`): Lorry (625,739 / 790,765;
skipping a run needs a counter built at run time) and Malbolge (a constant
half costs what random does, 15,260 at n=12; from n=16 every table fills the
59,049-word store). Chicken, oBrainfuck, ROTfuck, B-tapemark (301,562 / 578,826), Circlefuck (33,824 /
66,552), artppeice (133,361 / 264,095), moar cheese :3 (66,026 / 131,496), EGL
(50,440 / 99,837) and bit~ (90,558 / 180,582)
fold a leading half but not a quarter. Race a fold on tables with a constant half or
quarter, ship it where smaller, and drop the exception.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Every page through 2026-12-04 is screened,
uncategorized articles included.
