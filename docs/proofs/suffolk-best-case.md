# Suffolk best-case bounds

Constant zero attains all three minima on every row. Write $L=2n+158$
and let $b$ denote bit length. Minimum source length is $L$ characters.
Execution takes $L+2$ commands for $n>1$ and $L+7$ at one input.
Minimum workspace is $15+b(L-1)+b(n)$ written bits.

The constant's read prefix has one initial write, $n$ read/write
pairs and five commands to reset the EOF flag before the last pair.
The zero-output tail sets cell one to 48, reads cell zero 49 times,
then writes and reads cell one and prints. This tail costs 152
characters. Constant one's tail costs three more. Every character
executes once before the cursor wraps. On the next pass the first
read takes EOF; this is command two, or seven when the flag reset
precedes the only read.

Each competing layout executes $n$ distinct read/write pairs. On the
circuit route, in addition to those pairs, one essential input costs
47 offset writes, and the output mask reads cell two 48 times at three
characters each. On the sweep route, one essential input likewise
costs at least 47 offset writes. The tail adds 46 writes to cell one
(two characters each) and 48 reads of the mask cell (one each).
Both lower bounds exceed $2n+165$ even before the next pass. Suffolk
executes these programs straight through, giving the same floors for
source and execution.

Constant zero visits cells zero and one; cell zero stays binary and
cell one reaches 49. The tape therefore peaks at seven bits and the
pointer at one. The accumulator reaches 49 and fits in six bits,
and EOF changes one flag. The instruction cursor visits $L-1$ and
the input cursor reaches $n$. Every competing program likewise visits
its last command, consumes the full record and takes EOF. Printing
either digit needs an accumulator of at least 49. Its EOF check
addresses cell seven or higher, so the allocated tape alone costs
at least eight bits and the pointer is written. These component
floors also cover the constant's workspace.
