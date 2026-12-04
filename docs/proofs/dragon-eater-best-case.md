# !dragon!eater!67!loves!eating!children! best-case bounds

The last input projection on the all-zero row attains all three minima:
$21n-2$ source characters, $20n-4$ steps and $128n+1+b(21n-2)$ written
bits, where $b$ is bit length.

All templates start with the same $17n-3$ commands constructing a chain
of $n$ queues. Each input slot substitutes one command. For the last
projection, the tree suffix is $n-1$ copies of `,,v`, then an opening
bracket, $n$ climbs and `!,]`. On last input zero the opening bracket
skips directly to the final dump. This costs $3(n-1)+2$ steps after setup.

Every tree must reach the last queue for that bracket test. Each of the
$n-1$ preceding queues starts with two flags before its child. Both
must be removed and the child entered. Each level has its own removals
and descent in the unrolled source; cancelling a descent and climb at
an empty leaf leaves the required descent in the final walk. Thus the
tree requires at least $3(n-1)$ commands before the test, the test and
dump at runtime, and the full bracketed tail in source. The counted
layout instead builds $n+1$ output entries and executes a distinct
round per input. Each round climbs to the outer queue, enters the
output queue, removes an entry and leaves that queue. These four
commands per round and the entry builds exceed both suffix floors.

On row zero each input setter empties its marker M. At the end of setup
the first queue contains the whole chain: $n$ level queues, $n$ empty
markers, $n$ flags each holding an empty queue, and one terminal empty
queue. Rendering costs two bracket characters per queue, or $64n+16$
bits. This is the largest focus during setup: the marker's temporary
child is removed before its flag is built. Subsequent projection commands
only remove flags and descend. At the deepest flag fill the saved parents
render to $8(n-1)+6$ characters: eight per earlier level (its wrapper,
empty marker and filled flag), four for the current level with its empty
marker, and two for the outer queue. Earlier fills have fewer parents;
the subsequent descents leave only empty parents. The parent peak is
therefore $64n-16$ bits.

These two setup states also give universal floors: substituting a one
retains an additional empty queue in its marker, and the rotations and
descents of setup follow the same positions. Every completed run writes
the dump flag and reaches its source length in the instruction cursor.
Those components add one bit and at least $b(21n-2)$ bits respectively.
