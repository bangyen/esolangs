# Esolang Interpreters

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://python.org)
[![CI](https://github.com/bangyen/esolangs/actions/workflows/ci.yml/badge.svg)](https://github.com/bangyen/esolangs/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/esolangs.svg)](https://pypi.org/project/esolangs/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)

<!-- PACKAGE-COUNT:START -->

Interpreters and Boolean generators for 111 esoteric languages: 109 text and 2 raster.

<!-- PACKAGE-COUNT:END -->

Give the package a truth table and a language to generate a program that
computes the table. Then run the program on any input row.

## Try it

### Install

| Use case | Install |
| --- | --- |
| Text programs and in-memory raster programs | `pip install esolangs` |
| Load or save PNG programs | `pip install 'esolangs[image]'` |

### Command line

Generate a brainfuck program for XOR, then run it on all four input rows.

```sh
esolangs generate brainfuck 0110 > xor.bf
for row in 00 01 10 11; do
    printf '%s' "$row" | esolangs run --execution-timeout 5 brainfuck xor.bf
    printf ' <- %s\n' "$row"
done
```

```text
0 <- 00
1 <- 01
1 <- 10
0 <- 11
```

The truth table `0110` gives the outputs in row order. Use `esolangs --help`
to find commands and `esolangs list --details` to see which languages have
generators, templates, and examples.

### Python

Evaluate one row of the same XOR table.

```python
import esolangs

program = esolangs.generate("brainfuck", "0110")
row = program.evaluate([0, 1], limits=esolangs.ExecutionLimits(max_steps=10_000))
assert row.answer == "1"
```

The [usage guide](https://github.com/bangyen/esolangs/blob/main/docs/usage.md)
covers CLI options, [input encoding](https://github.com/bangyen/esolangs/blob/main/docs/usage.md#feeding-a-program),
templates, execution limits, debugging, and benchmarking. The
[migration guide](https://github.com/bangyen/esolangs/blob/main/docs/usage.md#compatibility)
covers the 2.5 execution and planning changes.

## Examples

<!-- XOR-EXAMPLE:START -->

`esolangs generate 'bit~' 0110` emits 114 characters computing XOR:

```
~<<<<~<~<<<<<<<<~<~<<<<~<<<~<<<<<<~<~<<~<<<~<~<<<<<<<<)>>>>>>>~{>>>}<<<<<<<)>>>>>>>{>>>}>{>{>>>}~<}>{>>>}>>>>>>>>(
```

Feeding it the two adjacent input characters prints their XOR.

<!-- XOR-EXAMPLE:END -->

<!-- EXAMPLES:START -->

Ready-to-run programs for each of the 108
languages with a boolean generator live in
each language's [directory](https://github.com/bangyen/esolangs/tree/main/src/esolangs/languages).

<!-- EXAMPLES:END -->

## Languages

<!-- WELL-KNOWN:START -->

The 24 best known, by esolangs wiki backlinks:
[///](https://esolangs.org/wiki/%2F%2F%2F),
[Befunge](https://esolangs.org/wiki/Befunge),
[Bitwise Cyclic Tag](https://esolangs.org/wiki/Bitwise_Cyclic_Tag),
[Boolfuck](https://esolangs.org/wiki/Boolfuck),
[Chicken](https://esolangs.org/wiki/Chicken),
[Cyclic tag](https://esolangs.org/wiki/Cyclic_tag),
[Deadfish](https://esolangs.org/wiki/Deadfish),
[FALSE](https://esolangs.org/wiki/FALSE),
[FRACTRAN](https://esolangs.org/wiki/FRACTRAN),
[Fish](https://esolangs.org/wiki/Fish),
[HQ9+](https://esolangs.org/wiki/HQ9+),
[INTERCAL](https://esolangs.org/wiki/INTERCAL),
[Malbolge](https://esolangs.org/wiki/Malbolge),
[Nope.](https://esolangs.org/wiki/Nope.),
[Piet](https://esolangs.org/wiki/Piet),
[Shakespeare](https://esolangs.org/wiki/Shakespeare),
[Smallfuck](https://esolangs.org/wiki/Smallfuck),
[Subleq](https://esolangs.org/wiki/Subleq),
[Thue](https://esolangs.org/wiki/Thue),
[Unary](https://esolangs.org/wiki/Unary),
[Underload](https://esolangs.org/wiki/Underload),
[Unlambda](https://esolangs.org/wiki/Unlambda),
[Whitespace](https://esolangs.org/wiki/Whitespace) and
[brainfuck](https://esolangs.org/wiki/brainfuck).

<!-- WELL-KNOWN:END -->

The [catalog](https://github.com/bangyen/esolangs/blob/main/docs/languages.md)
lists all of them.

<!-- BOOLEAN-COUNT:START -->

The truth table is a binary string of length `2**n`, most-significant input
first; its length implies `n`, so it isn't passed separately.  108 of the
languages have such a generator, some covering only a documented subset of
tables.

<!-- BOOLEAN-COUNT:END -->

[Limitations](https://github.com/bangyen/esolangs/blob/main/docs/limitations.md)
lists those subsets and other known limits; the
[roadmap](https://github.com/bangyen/esolangs/blob/main/docs/roadmap.md)
tracks open work.

## Contributing

See [CONTRIBUTING](https://github.com/bangyen/esolangs/blob/main/docs/CONTRIBUTING.md)
for setup and checks. Licensed GPL v3; see
[LICENSE](https://github.com/bangyen/esolangs/blob/main/LICENSE).
