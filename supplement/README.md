# Undecidability and intermediate victory times in adversarial population games

Yifan Zhu. Computational supplement to the working paper of 1 December 2026.
The formulas, theorem statements and proofs are in victory.tex. The table of
the 15-state probability automaton in that file is also input to verify.py.

## Reproduce the finite calculations

Extract all files to a directory, open a terminal there, and run with Python
3.10 or later and its standard library. Use normal Python mode with assertions
enabled.

    python -B verify.py
    python -B verify_example.py --max-n 8

The first command regenerates the original results in checks.json. It also
reads the printed table and checks it against the constructed automaton.
The second command starts from counterexample.json. It checks all split and
resolution transitions, compares two probability representations on all finite
words by exact rational row-space closure, and performs minimax calculations
using population counts. Its output reproduces example-checks.json after
omitting the originals field, which records this archive's integrity check.
The optimal broadcast counts for N = 1 through 8 are 5, 15, 21, 37, 43,
59, 65, and 87. The asymptotic estimates are proved in Sections 2 and 5 of
the paper.

## Files

- counterexample.json gives the complete NFA as transitions[state][letter].
- constructions.py generates the automata. Run python -B constructions.py --j 2
  to print the 38-state example. The function hardness_game takes a simple PFA
  to the binary-alphabet instance in Theorem 1.1.
- verify.py and verify_example.py implement the two verification workflows.
  The second verifier uses this archive as its data and checksum directory.
- checks.json and example-checks.json give expected outputs.
- victory.tex is the accompanying manuscript source.
- SHA256SUMS lists the SHA-256 digests of the other eight files in this package.
