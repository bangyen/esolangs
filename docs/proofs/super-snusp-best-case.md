# Super SNUSP best-case bounds

Either constant attains all three minima on every row in the default
flat layout: $n+4$ cells, $n+4$ commands and
$9+\operatorname{bl}(n+4)+\operatorname{bl}(n)$ written bits.

Its row contains the start marker, $n$ input commas, the two digits
48 or 49 and the output dot. Every generator route traverses its entire
row once. Each two-input short form and each lookup retains a start
marker, two ASCII-offset digits, every input comma and a final dot.
Their additional arithmetic makes both length and execution larger.

Every row writes a cell containing 48 or 49, costing six value bits
and at least one address bit. The decimal reader and stop flag each
change, the input cursor reaches $n$, and the instruction column reaches
the row length on exit. The constant uses just address zero throughout;
it never writes the pointer, heading, row or value stack. Its two-digit
literal and all input bytes fit in six bits.
