# Algebraic Programming Language best-case bounds

Constant zero on the all-zero row attains the shortest source, $2n+1$
characters, and the fastest execution, $2n+3$ commands. Its one line
joins the $n$ input names and a final zero with AND. Evaluation starts
the line, descends through all $n$ left operands, resolves the first
variable, short-circuits each AND and finishes the frame.

Every diagram retains this entire reads prefix, including when repeated
groups become definitions. The descent to the first variable is mandatory
on every row, and each AND must resume at least once. Constant one also
retains the prefix.

A mask lookup with $m$ essential lookup inputs (or $m=n$ for the full
layout) has $n-m$ ignored-variable ANDs and $k$ low inputs in its Horner
index. Each of the $m-k$ high levels emits a variable and an AND, and
the index spells all $k$ low variables separated by arithmetic, inside
the extractor call. Counting these tokens, the ignored-variable pairs
and the call punctuation gives at least $2n+1$ characters. At runtime
each ignored AND and each high-level guard enters and resumes a binary
operator. At least one mask path reaches full depth since both branches
are positive masks. The index evaluates $k$ variables and at least $k-1$
additions. The exponentiation, line start and frame completion already
supply the remaining steps for the $2n+3$ floor.

Let $b$ denote bit length. Through four inputs the minimum workspace is
$$9n+b(2n-1)+7+\sum_{j=1}^n b(2j).$$
The same formula is an attained upper bound at every admitted arity.
Every run binds the $n$ one-letter globals to one-bit values, consuming
$9n$ bits and advancing the input cursor to $2n-1$. Constant zero
charges one bit for the line cursor and five fixed bits in the printing
frame. Postorder numbering places the first variable at zero and the
successive ANDs at $2,4,\ldots,2n$. The initial descent holds all these
locations simultaneously. Resolving the first variable replaces its
one-bit location by a one-bit result; unwinding then shortens the stack.
Every diagram makes the same descent: the prefix is the leftmost subtree
in the printing frame and its locations are numbered first. Through four
inputs there is no mask lookup. For larger arities the exact workspace
comparison with the lookup layouts remains open.
