# How few numbers or stacks are enough

The [compilers](turing-completeness.md) use two counters, or two stacks. This is whether one fewer does,
for languages where that has a short answer.

**One of them is never enough if it can only be counted on or stacked on.** If the rest of a program's state has
finitely many values, it is then a machine with one counter or stack, whose halting is
[decidable](weaker-classes.md#one-stack).

| Language | Enough | One fewer |
| --- | --- | --- |
| StackFlow | [three stacks](stackflow-stacks.md) | finite-state |
| INTERCAL | two variables that are stashed | one stack |
| FALSE | the stack, with calls that nest without a limit | one stack |
| Container, EGL, Emblema, Markont, OwO | two numbers that grow | one counter |
| Algebraic Programming Language | functions of one argument | no data |
| Q-BAL | one variable | finite-state, but for the line number |
| Shakespeare | one character with a value | no data |
| Whitespace | one number on the stack, without the heap | no data |

- **INTERCAL.** A variable has 16 or 32 bits and at most 79 `NEXT`s are open. So only what is stashed
  grows, a stack for each variable.
- **FALSE.** Numbers have 32 bits. So `ø` reaches only so far down, and what it can read is part of the top.
  If calls nest to a fixed depth, only the stack grows. If the stack stays below a fixed height, only
  the calls do, which are a stack of places in the source.
- **Those with two numbers.** Each step changes a number by a bounded amount and tells only which of finitely many cases
  holds. The numbers that stay bounded are part of the control.

## One number

The last four multiply and find remainders. So one number `2^a 3^b` holds both counters: an
increment multiplies it by 2 or 3, and a test is whether it divides. No other value is kept from one step to the
next.

Each has a second compiler in its class test that does this. They run the 161 machines of
[the others](turing-completeness.md) that halt within 300 steps, and print or return the same counters.
In Shakespeare Romeo only speaks, and Hamlet holds a digit while it is printed.

How many *bounded* cells or variables are needed besides is not worked out.
