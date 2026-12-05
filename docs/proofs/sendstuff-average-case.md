# SendStuff average-case formulas

Choose a valid input row uniformly. Parse the fixed generated
program and retain the parser's node indices. Let $E_v$ be the
mean sends from the frame at node $v$ through its completion.
Let $W_v$ be the maximum total frame bits in that same interval,
excluding ancestors already pending on entry. The exact means are
$E_{\rm root}$ and $b(n)+\mathbb E[W_{\rm root}]$, where
$b(i)=\max(1,\operatorname{bitlength}(i))$. Every row consumes
all $n$ inputs, so its input cursor peaks at $b(n)$.

A frame sending a value of width $w$ costs $f(v,w)=b(v)+4+w$.
Generated frames send one result and have stride zero; the
result index and target index each fit one bit even when the
second target is pending. An Output node adds no frame. Set
$E_v=W_v=0$ there. At a single-target node with child $a$,
$$E_v=1+E_a,\qquad W_v=\max(f(v,w),W_a).$$
Use $w=1$ for root and the unary negation's Divide, and $w=6$
for Input, Constant and Add. The parent frame disappears on
the send.

At a split Input $v$, let $a$ be its first target (Subtract 49),
$d$ its second target (Divide 48), and $s$ the target of $d$
(Subtract 1). Let $v_1$ and $v_0$ be the targets of $a$ and $s$.
The split always sends to $a$, $d$ and $s$, and precisely one
of $a,s$ sends on to a child. Thus
$$E_v=4+(E_{v_0}+E_{v_1})/2.$$
Put $u=f(v,6)$. Conditional on the next bit, the frame peak is
$$
\begin{aligned}
W_v\mid 0 &=\max(u,f(d,1),f(s,1),W_{v_0}),\\
W_v\mid 1 &=\max(u+f(a,1),f(d,1),u+W_{v_1}).
\end{aligned}
$$
On a one, the Input frame remains pending throughout the one
subtree and later sends to Divide. On a zero the Input frame
has popped before the zero subtree begins. Each suffix is
uniform conditional on the current bit.

Evaluate the peak distributions from the leaves upward. A
single-target node maps each child peak by its displayed maximum.
A split maps both distributions by their respective maxima and
gives each half weight. Reuse the distribution at shared nodes.
The resulting weighted sum gives the mean without expanding
every input row.
