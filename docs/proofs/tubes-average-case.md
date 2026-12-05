# Tubes average-case formulas

For a lookup with $N$ entries, $u$ one entries and input weights
$w_i$, the exact mean step count is
$$N+u+n+7+\sum_{i:w_i>0}(w_i+3).$$
The top row takes $N+u$ steps from the start marker through its
right turn. The descent, middle route and exit take $n+7$ steps
before weighted gadgets. Each positive weight adds $w_i+2$ steps
along the middle route and two more on a zero bit, which detours
down and back up. This covers binary and popcount weights.

For exact workspace on either lookup and for both means on a
diagram, use a recurrence on the emitted grid. Its state is the
program coordinate, heading, memory coordinate, sparse nonzero
memory map and count of consumed bits. Advance into the next
grid cell, charging one step. At a mover, exclude the incoming
arm and choose the exit by the current memory value modulo the
number of exits, in east, south, west, north order. A double
exit also moves the memory coordinate. An increment stores
the value plus one modulo four, dropping zero from the map.
A read has two equally weighted successors that store 0 or 1
and advance the bit count. All other successors are deterministic.
Printing leaves the state intact apart from movement. Entering
the halt cell finishes the path. The step recurrence is one
plus the mean successor cost, with zero continuation at halt.

Let $b(z)=\max(1,\mathrm{bitlength}(|z|))+[z<0]$. Use one
peak histogram per workspace component, with a Boolean flag
for whether it ever differed from its initial value. A coordinate
pair has width $b(x)+b(y)$, the heading has width $b(h)$, and
memory has width $\sum_{(x,y)\mapsto v}(b(x)+b(y)+b(v))$.
At each transition, combine the successor histogram with the new
boundary by taking the larger width and OR-ing its flag with
the boundary's change from the initial value. Mix successor
histograms with the same weights as the step recurrence. At halt
the continuation has width zero and a false flag.

At the start, include the initial width in each peak, then average
the peaks with true flags and sum those expectations. Add
$b(2n-1)$ for the input cursor, since the benchmark row uses
one separator between digits. This counts the peak of each
written component, including sparse memory as a single component.
