# Stisp best-case bounds

Constant zero on the all-zero row attains all three minima. Source length
is 15 characters at one input and $2n+15$ thereafter. Execution takes
one rewrite, followed by one output step. Minimum written workspace,
including that output, is 9 bits at one input and $8n+9$ thereafter.

The constant uses one nine-character equation and the frame `->s[]`.
Its head is a single input digit or a parenthesized list of $n$ digits
separated by spaces. Row rules keep the same head and frame and add
at least one minority equation to the default. The diagram has $n$
six-character frames, a drain equation and a nonempty head. Every
packed lookup has an opening delimiter, space or comma immediately
before each input digit. These occupy $2n$ distinct characters, and
its selector equations alone exceed fifteen more. Every layout starts
with at least one frame, which requires a rewrite before output.

Removing the constant's frame charges eight bits for its block name.
The output flag adds one. At one input the head already equals the
answer and never changes. At larger arities the list changes to an
atom, charging its initial $8n$ bits. Row rules have the same workspace
floor. Diagram frames alone contain $n$ input atoms and $n$ block
names. In both packed layouts the initial list head eventually becomes
an answer atom and all frames disappear. The two written components
therefore charge every initial input atom and at least one block name.
