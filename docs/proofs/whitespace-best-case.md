# Whitespace best-case bounds

For $n\ge1$ the minimum source is $\min(7n+11,4n+64)$ characters.
Constant zero is shortest through 17 inputs. From 18, NOR wins: its
set-count table packs into the integer 1 and every read calls the same
subroutine. Operating on the $n+1$ set counts avoids squaring the index.

The constant pushes its answer (four characters for zero, five for one),
then duplicates it and reads a number for seven characters per input,
before output and END (seven characters). A shared lookup with $m\ge2$
essential inputs costs at least $4m+8(n-m)+64$: each call costs four,
each discarded read eight. The fixed terms are the two initial pushes
(at least ten), the divide, modulus and output suffix (21), and the
marked subroutine including return (33). NOR meets each floor.
With just one essential input the lookup inlines its body; even without
squaring, its length is at least $57+8(n-1)$.

Constant zero also attains the least execution, $2n+3$ commands, and
workspace, $3+\operatorname{bl}(2n+3)+\operatorname{bl}(2n)$ bits, on the
all-zero row. A constant pushes once, duplicates and reads per input,
then outputs and ends. Every lookup executes at least two commands per
read plus both initial pushes and the final arithmetic and output.

The constant's instruction cursor reaches $2n+3$, the input consumes
$2n$ characters, END sets one bit, and the stack peaks at two one-bit
zeros. Storing zero at address zero leaves the sparse heap empty.
Every route pays for the input and END. An inline lookup's cursor passes
$2n+3$; a shared lookup's cursor passes $n+2$ and can save at most one
cursor bit. Both retain the table and a power on the stack and duplicate
an address or push an ignored address, reaching at least three stack bits.
