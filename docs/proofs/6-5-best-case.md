# 6-5 best-case bounds

For every admitted input count `n ≥ 1`, the shortest generated source has
`n+11` characters. The fastest complete run takes `n+9` commands. The
least peak workspace is `6 + bl(n) + bl(n+16)` bits, where `bl` is bit
length. Minimize over all truth tables and, for run costs, all valid rows.

Constant zero emits `B` repeated `n` times followed by `166666666A0`.
Constant one adds one character. Both execute their entire source.

Every nonconstant tree reads all `n` inputs. Its first executed test needs
three normalization commands and a comparison. Every path ends by adding
16, 17 or 18 to the tested cell and executing `A0`, at least five more
commands. The source contains both output leaves, at least one marker and
a jump as well as the comparison. Counting tokens gives at least
`n + 3 + 2 + 1 + 2·5 = n+16`, even with shared subtrees. Each token takes
at least one character. The specialized AND has the same normalization,
comparison, jump, marker and two leaves. Both walk forms also exceed these
floors. Beyond the reads, they normalize at least one essential input,
compare and print with at least eight additions and `A0`. The positional
walk emits seven normalization tokens alone; the guarded walk also emits
its initial preload and two moves before the output additions.

The last-input projection stores just the final read, in cell zero. Its
tree skips every other level and emits `B` repeated `n` times followed by
`9927V81665A04665A0` (also the one-input AND). At seven inputs the walk
cannot win the size race: its preload and read strides alone take at least
fourteen moves, before the essential test and output suffix. On a final
zero the comparison skips the jump and the first leaf halts after exactly
`n+9` commands.

At halt the input cursor is `n`, the instruction cursor is the source's
token count, and the output cell holds ASCII 48 or 49. These written
components therefore cost at least `bl(n) + bl(n+16) + 6` bits on every
nonconstant run. Constants halt at token `n+11` or `n+12`, saving at most
one cursor bit, but also write the tape pointer to 2. The projection never
moves the pointer; its sole tape cell stays within six bits and both cursors
peak at halt on the zero row. It attains the lower bound.
