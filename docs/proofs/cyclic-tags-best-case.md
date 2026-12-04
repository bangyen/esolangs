# Bitwise Cyclic Tag and Cyclic tag best-case bounds

Either constant on any row attains all three minima. At $n$ inputs,
Bitwise Cyclic Tag needs $n+3$ source characters and Cyclic tag needs
$n+2$. Both need $n+1$ commands to halt and $8(n+1)+9$ workspace bits
through output completion.

Every layout seeds the queue with the $n$ one-character input slots and
at least one more bit. The extra bit is the literal answer for constants, the
sentinel for a walk, or the marker between the high and low inputs of a
Cyclic tag block lookup. A shared diagram likewise emits each physical
input slot once, including ignored inputs, then a literal one marking
the root. Phase padding can only lengthen the queue. The bitwise
compiler uses the same queue and emits a delete for each production.
The comma costs one character. Bitwise Cyclic
Tag also needs a program bit. Its constant program is the single delete
command; Cyclic tag's constant has a single empty production, which
takes zero source characters.

Both machines must empty the queue, and a command deletes at most one
bit. The constant deletes one per command and appends nothing. Its head
stays at zero. The post-halt step emits the last deleted bit.

Every run changes the live queue from its initial string to empty, so
its initial characters cost at least $8(n+1)$ workspace bits. The
last deletion writes an eight-bit answer and completion sets a one-bit
flag. Cyclic tag charges both in one component, with both present at
completion. For a constant the queue only shrinks and the head and
runtime input cursor stay fixed, attaining the floor.
