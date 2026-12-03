# Roadmap

This page lists work that is still open. Finished work lives in the git
history; standing rules and proved limits are in [limitations](limitations.md).

## Exact worst-case resource bounds

Close the 16 scaling bounds (16 languages) still
claimed `at most` in their `language.toml`. For each row, prove a tight upper
bound across its stated arity range and run a witness that attains it in each
regime. A proof that covers only some arities leaves the row open.

Track results in the [generator ledger](proofs/index.md#generator-ledger).
Update the owning `language.toml` and run `just docs` as each proof lands.

## Outside-implementation conformance

Run the generated corpus on a canonical outside interpreter and diff the
answers, with a faulted copy as a positive control. Fix any generator form
the interpreter rejects and record differing readings in the Decisions.
Each install is a download: name it and get an OK first.

The corpus, first run at `9cb04f952`, covers every row of every truth table through
three inputs and 64 sampled four-input tables. Each completed comparison
detected a faulted program.

- All 3,144 answers matched for Befunge ([bef 2.25](https://github.com/catseye/Befunge-93)),
  Bitwise Cyclic Tag ([CosmicMan08](https://esolangs.org/wiki/Talk:Bitwise_Cyclic_Tag#Python_Interpreter)),
  Boolfuck ([impl2](https://samuelhughes.com/boof/impl2.cpp)),
  Brainfuck ([bfi](https://aminet.net/package/dev/lang/brainfuck-2)),
  Cyclic tag ([wiki Python runner](https://esolangs.org/wiki/Talk:Bitwise_Cyclic_Tag#CT_in_python_3)),
  FALSE ([Osgood](https://www.quirkster.com/iano/js/false-js.html)),
  Fish ([fishr](https://github.com/noirotm/fishr)),
  FRACTRAN ([Richard Assar](https://github.com/richardassar/FRACTRAN)),
  INTERCAL ([C-INTERCAL 0.25](https://github.com/graue/esofiles/tree/master/intercal/impl), Roman-numeral value),
  Malbolge ([Olmstead](https://github.com/esovm/malbolge-1)),
  Piet ([npiet 1.3f](https://www.bertnase.de/npiet/)),
  Shakespeare ([shakespearelang](https://github.com/zmbc/shakespearelang)),
  /// ([Slashes](https://github.com/CarlosLunaMota/Slashes)),
  Smallfuck ([sf2tab](https://catseye.tc/node/Smallfuck.html)),
  Thue ([esofiles](https://github.com/graue/esofiles/tree/master/thue/impl)),
  Underload ([stringie](https://github.com/graue/esofiles/tree/master/underload/impl)),
  Unlambda ([irori](https://github.com/irori/unlambda)),
  and Whitespace ([Whitespace-JS](https://github.com/susisu/Whitespace-JS)).
- Replacing FALSE's parity mask with a literal resolved all 292 differences.
- Unary matched the halt outcome on all 36 admitted rows through two inputs
  with [Hakerh400's decoder](https://github.com/Hakerh400/esolangs/tree/master/src/langs/unary)
  and Müller's bfi. Nine two-input tables hit the generator's source cap.
- Chicken matched all 3,144 answers with [None1's runner](https://github.com/none-None1/Interpret-Esolangs-Online)
  forced into Chicken mode. Its auto-detection misreads 14 blank programs.
- Subleq matched all 3,144 answers with [howerj's runner](https://github.com/howerj/subleq),
  appending a halt to 28 constant rows that fall off the loaded image.
  [Mazonka's sqrun](https://github.com/davidar/subleq/blob/master/thirdparty/sqrun.cpp)
  differs on 1,234 rows under its additive input rule.

## Canonical rules for lookup generators

At n=8, 10 of the lookup generators emit parity and a one-hot AND within
5% of random seed 1847's size: B-tapemark, Bitwise Cyclic Tag, Clockwise,
Cyclic tag, Inject, LaserFuck, SLOW ACV MAMMALIAN, Super SNUSP, Thue,
Whitespace.
For each, apply the canonical constant- and repeated-subtree rules
([CONTRIBUTING](CONTRIBUTING.md#what-makes-a-generator-optimization-worth-shipping))
or state in its docstring the measurement showing they do not apply.

## Wiki intake

Screen new Category:Languages pages as they appear on the admission grounds
in [limitations](limitations.md#curation), with the outside-implementation
check across every revision. Every page through 2026-12-02 is screened,
uncategorized articles included.
