# SLOW ACV MAMMALIAN best-case bounds

For the default generator, constant one attains all three minima on every
row: $7n+58$ characters, $n+10$ steps and $159+6n+b(n+10)+b(n)$ written
bits, where $b$ is bit length.

Six SEEDs and a SPRINT select array 6. One further SEED leaves its
head at 49. The $n$ ACCEPTs each append an unmodified ASCII digit to
array 0. DIGEST loads 49 and PRONOUNCE prints it. Each read costs seven
characters including its separator. Constant zero uses one more SEED
overall and costs five more characters. Every nonconstant chain emits
and executes a separate ACCEPT preceded by sixteen SEEDs at each read
node, already exceeding both constant-one floors.

After seven SEEDs the 23 heads contain $7j$ for $1\le j\le23$,
totalling 150 bits. No head wraps, and the appended digits cost six bits
each. The pointer and accumulator peak at 6 and 49 respectively, the
instruction and input cursors reach $n+10$ and $n$, and the stopped
flag stays clear. Constant zero instead seeds eight times, with the
same pointer and accumulator widths and no smaller array charge.

For a nonconstant chain, consider the sum of the cells after the head
of array 0. On the one arm of each input level, the closing trampoline
targets the end of a 254-byte window. Its final EXCRETE appends 254:
any preceding stash chunks each subtract 254 from the distance to
the target, leaving exactly 254 for the closing hop. No arm removes
a cell from array 0; pool CONSUMEs act on other arrays. The merge
requires both arms to leave the same non-head sum. Hence each level
raises that sum by at least 254 on either branch.

Before dispatch, array 0 consequently holds a non-head sum of at
least $254n$. Each print bank also has non-head sum equal to the
shared tail address, at least 8192. These cells are bytes at most
254 and a value $v$ costs at least $8v/254$ bits, since the largest
value per bit width is $2^b-1$ up to seven bits and 254 at eight.
Array 0 and even one print bank therefore cost more than $8n+258$
bits together. The chain consumes all input, visits the shared tail
and finishes past its final PRONOUNCE, so its two cursor widths also
meet the constant-one floors.
