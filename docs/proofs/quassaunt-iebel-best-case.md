# Quassaunt and IEBEL best-case bounds

Either constant attains all three default minima on every valid row. Let
$E=n+1$ through seven inputs and $E=n+2$ thereafter.

| Generator | Characters | Commands | Written bits |
| --- | ---: | ---: | ---: |
| Quassaunt | $12n+20$ | $n+2$ | $96n+161+\operatorname{bl}(n+1)+\operatorname{bl}(n)$ |
| IEBEL | $\min(8n+6,7n+13)$ | $E$ | $266+\operatorname{bl}(E)+\operatorname{bl}(n)$ |

## Quassaunt

The constant reads $n$ characters, pushes a literal digit and prints it.
Its words contain $11n+19$ characters; the $n+1$ spaces give the source
length. The frame stores all those word bytes, a one-bit depth and a
word index peaking at $n+1$ before print. The stack peaks at $n+1$
one-byte strings, and the input cursor reaches $n$.

A nonconstant program defines at least one node at every input depth.
Each such body contains the eleven characters of `%%Inputchar`. Another
$2n$ filler words each contain two characters, and the store helper
alone exceeds 30 characters. Thus even its raw frame words exceed
$15n+30$ bytes in total length, enough to exceed both the constant source
and its combined frame and stack bit cost (using
$\operatorname{bl}(n+1)\le n+1$). All routes consume $n$ input bytes.
Nonconstant execution also installs definitions before the reads and
prints the selected leaf.

## IEBEL

Through seven inputs each read initializes register 0 to ASCII 48 or
49 and reads the next byte into the register with that index. One print
line follows. From eight inputs the reads use the shorter `0 0 -3`
and a separate literal assignment precedes the print. At seven the
source lengths tie and the generator uses the shorter execution.
The two spellings give the stated character and command counts.

Both the decision chain and the bank initialize registers 1 and 3,
execute $n$ reads and print. Their source contains distinct read lines:
chains have one per depth and the bank lays out selector, prefix and
suffix levels separately. Two setup lines, $n$ read lines and one print
already cost $7n+20$ characters and at least $n+3$ commands.

Each nonconstant setup leaves both 48 and 49 live. The written register
tuple therefore costs at least $254+2\cdot6=266$ bits. The constants
also peak at two six-bit registers, with the other 254 entries each
costing one bit. At halt the instruction index equals the number of
program lines, at least $E$, and the input cursor reaches $n$. The
straight-line constants attain both cursor floors.
