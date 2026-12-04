# Unary best-case bounds

For every admitted arity $1\le n\le9$, constant zero on the all-zero
row attains all three minima: $(12\cdot8^n-5)/7$ source characters,
$n$ commands and $2\operatorname{bitlength}(n)$ written bits.

Its decoded program consists of $n$ commas. Starting at one, each
comma multiplies the zero count by eight and adds five, giving the
stated length. Even at nine inputs the 230,087,533 characters fit the
256 Mi-character generation cap. Every other construction emits the
$n$ reads and at least one further command. Its leading octal one
therefore gives at least $8^{n+1}$ source characters.

Each generated run executes all $n$ distinct reads before halting or
entering the answer loop. This takes at least $n$ steps, advances the
input cursor to $n$, and places the decoded instruction cursor at
index at least $n$ immediately after the last read. Both cursors are
written. In the witnessing run each read stores zero in the initially
zero cell; the tape and pointer never change. Only the two cursors
contribute workspace, and halting encodes the required zero answer.
