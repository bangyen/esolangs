# SStack historical worst-case source size

This proof concerns the default generator at `93897354e`, its last registered revision. Put $K=2^{n-2}$, the number of four-row slots. Commit `056a3e045` proves the maxima through twenty inputs and the middle regime's upper bound.

| Inputs | Worst-case characters |
| --- | ---: |
| 21 | 36,175,848 |
| 22 | 72,351,732 |
| 23 | 144,703,458 |
| 24 | 289,406,952 |
| 25 | 578,813,940 |
| 26 onward | $41K+820$ |

## 21–25 inputs

The upper bound maximizes `min(75K−42c−36,57K+84c+36)` over the two integers
bracketing `(K−4)/7`. Here `c` is the selected four-row mask's multiplicity.
Six other expensive masks and two additional repeated cheap masks fill the
remaining slots. The [witness builder](../../scripts/sstack/witnesses.py)
preserves these counts while reserving six or seven repeated longer blocks.
Thirty-two other blocks repeated twice increase the binary decoder width.
Every sibling pair above the four-row layer is unequal. The bounds in the
table are attained by the emitted winners.

## Upper bound from 26 inputs

Call a four-row mask repeated when it occurs at least twice in the live tree
after equal siblings fold. With two or more repeated masks, the bank of all
repeated masks needs at most four digits. A selected path uses at most four
prologue commands, six per upper level, four digit pushes, twenty decoder
commands and thirteen body commands. The total is at most `6n+29 ≤ 7n+3`,
the generator's admission budget. Unselected paths cost less.

The complete prefix costs at most `21(K−1)` and its slots cost at most `20K`
before singleton surcharges. Constant leaves and folded parents fit this
allowance even when they terminate early. Each nonconstant mask contributes
one definition or at most one singleton surcharge. In numeric mask order
their fourteen body lengths are

    36 54 33 36 12 57 36 54 57 30 54 33 36 54

They sum to 582. The binary decoder without bodies costs at most 237
characters over two through fourteen labels (evaluate the two arms of each
digit as in `_decoder`). Adding the 22-character prologue and references
gives `41K+820`.

If at most one four-row mask repeats, each repeating eight-row block draws
both its children from that mask and the two constants. There are at most
seven nonconstant ordered pairs and their bodies cost at most 87. With at
least two such types, their binary bank has width at most three and costs at
most `4+6(n−3)+3+15+19 ≤ 7n+3` commands. Its prefix and slots cost at most
`21(K/2−1)+15K/2`. Add at most `254·135` for all nonconstant eight-row
bodies and 259 for the decoder and prologue. This is below the target at
$K≥2^{24}$.

Otherwise at most one eight-row type repeats. Charge the singleton eight-row
bodies separately, at most `254·135`. Each sixteen-row block then costs at
most `21+87+12`: two copies of the repeated type fold, and its distinct
sibling contributes at most a constant. The plain tree costs at most
`12+21(K/4−1)+120K/4+254·135`, also below the target. The direct constant
generator is shorter.

## Attainment from 26 inputs

Begin with the fourteen nonconstant masks. For an even alphabet of size $b$,
enumerate all $b(b-1)$ ordered unequal pairs by taking both orientations of
each round of the round-robin tournament. Each batch of $b/2$ pairs contains
every symbol once. The capacities are $b_0=14$, $b_1=182$, $b_2=32942$, then
$b_{h+1}=b_h(b_h-1)$.

At the first layer whose capacity covers its slots, take the required prefix
of distinct symbols. Pair consecutive symbols up to the root. Every sibling
differs above the four-row layer. At the layer immediately below that prefix
every multiplicity is the floor or ceiling of its mean, because full batches
cover every symbol and a partial batch visits each at most once. This puts
frequencies between half and twice uniform. The same bounds propagate down
through each full pair alphabet, since every symbol occurs in exactly
$2(b-1)$ child positions. Thus all fourteen bottom types repeat, and their
bank attains every term of `41K+820`.

The plain program costs at least `21(K−1)+K(582/28+12/2) > 47K−21`. This
charges half the uniform population and values the residual half at the
cheapest body. A single deferral or fixed bank can remove at most two
four-row types at that layer. Even giving away both 57-character types
leaves at least `165K/7` body characters. Allocate frequency 1/28 to each
type, then fill the cheapest types to 1/7 until the remaining half is
assigned. The prefix still costs `21(K−1)`.

A deferred block at height $h≥1$ above the masks costs at most $78·2^h$
characters. The fixed bank selects at most $h+2$ types at one height. Its
savings, even deleting every selected copy, are at most
$156K(h+2)/b_h < 3K$. This also covers single deferral. The bound applies
only where symbols repeat. The higher prefix is distinct.

A larger binary bank admits at most $L_h=2^{3(h+2)-2}$ types. Every full
repeated alphabet exceeds this capacity for $h≥1$, starting with $182>128$.
Only the first layer below the distinct prefix could have some singleton
types. If its bank fits, the mean is below two and each repeated symbol
occurs twice. At $n≥26$ the eight-row alphabet repeats in full, so this
exception has $h≥2$. Deleting even both copies saves at most
$78K·2L_h/b_h ≤ 78K·2048/32942 < 5K$. Every competing program therefore
costs more than the four-row bank.

## Replay

From this checkout, point `PYTHONPATH` at the `src` directory of a separate
checkout of `93897354e`. Run one witness at a time:

```sh
PYTHONPATH=/path/to/historical/src uv run python -m scripts.sstack.replay 26
```

The replay accepts 21 through 26. It emits the complete default program, measures its character count and runs 152 boundary and seeded input rows. To keep parser memory bounded, it interns the historical parser's opcode tuples and stores bracket targets separately. The historical execution kernel consumes that image directly.
