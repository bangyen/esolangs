# 2D-Reverse best-case bounds

Constant zero on the all-zero row attains all three minima. At $n$
inputs it uses $2n+2$ characters, takes $2n+3$ steps through output,
and writes $b(2n+1)+b(n)+5$ workspace bits, where $b$ is bit length.

Every layout begins execution at `$` heading east. Each of the $n$
embedded input setters occupies one cell and is followed by `1`,
which advances the first memory pointer one cell east. After these
$2n+1$ commands the program must still execute `@` and take the dump
step. The start, setters, moves and halt also occupy distinct source
characters. For constant zero the halt immediately follows the input row.

The program pointer reaches at least column $2n+1$ on that row,
costing $b(2n+1)$ bits plus at least one for the row coordinate.
The first memory pointer reaches $(n,0)$ while the second stays at
$(0,0)$, so their joint component costs at least $b(n)+3$ bits.
Printing writes a one-bit flag. In the witness every setter is a
no-op, both memories stay empty, and the heading stays east. Its
one-line traversal attains both pointer floors.
