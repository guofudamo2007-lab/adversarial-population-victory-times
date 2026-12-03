# Undecidability and intermediate victory times in adversarial population games

Yifan Zhu · Working paper · Revised 2 December 2026 (v1.1.0)

[Paper (PDF)](victory.pdf) · [Zenodo (all versions)](https://doi.org/10.5281/zenodo.24717420) · [LaTeX source](supplement/victory.tex) · [Complete transition table](supplement/counterexample.json)

In each round, a controller broadcasts a letter and an adversary routes each of $N$ tokens through a nondeterministic finite automaton. The controller sees the population counts. How many broadcasts does it take, in the worst case, to gather all tokens at the target? [Corto Mascle's Automata Exchange problem 24.16](https://github.com/michaelcadilhac/automata-exchange/blob/ffb9a16b747a0ecd6d8bc9e4aa8ec180a004f83f/24.16-speed-of-victory-in-adversarial-population-games.org) asks whether polylogarithmic victory time is decidable and whether every slower, everywhere-winnable game has a positive-power lower bound.

## Results

- **Undecidability.** Even under a promise that every finite population is winnable, no algorithm can distinguish $T_A(N)=O_A((1+\log N)^3)$ from $T_A(N)=\Theta_A(N)$. This holds with a binary alphabet, an absorbing target, and at most two successors per state and letter.
- **Intermediate times.** For every fixed integer $j\ge 2$, the paper constructs a fixed binary-alphabet automaton with $T_{A_j}(N)=\exp(\Theta_j((\log N)^{1/j}))$. For each such automaton the time exceeds every fixed power of $\log N$ asymptotically and is $o(N^\varepsilon)$ for every $\varepsilon>0$. The fully tabulated example for $j=2$ has 38 states and eight letters before encoding. Its three-bit encoding exactly triples the optimal time at every population size.

The proof represents a fair transition to $u,v$ by the ordered pairs $[u,v]$ and $[v,u]$. However the adversary splits the tokens, the two public coordinate choices produce count vectors whose average is the prescribed probabilistic update. The controller weights the resulting states by their rejection probabilities on the remaining word, then chooses the reply with the smaller weighted value. Section 2 gives the upper bound and a complementary lower bound using balanced integer splits.

## Academic companion (release v1.2.0, 3 December 2026)

The bilingual brief gives the exact victory time of the unamplified, 15-state game for every population size. The companion derivation prepared by Codex gives matching strategies and the leading term $2N\log_2 N+O(N)$. The 38-state example in the paper also includes the Race construction.

[Bilingual brief](companion/research-brief.pdf) · [Proofs](companion/horizon-note.md) · [Reading guide](companion/reading-guide.md) · [15-state table](companion/inner-d1-game.json) · [English LaTeX proposition](companion/inner-d1-lemma.tex)

Run `python -B companion/check-companion.py` to reproduce the finite calculations for the companion.

## Reproduce the finite calculations

From the repository root, run both commands with Python 3.10 or later and its standard library. The checks use Python assertions.

```sh
python -B supplement/verify.py
python -B supplement/verify_example.py --max-n 8
```

The first command checks the constructions and reads the transition table from the LaTeX source. The second reads the explicit automaton and computes exact minimax times. For population sizes 1 through 8, it returns **5, 15, 21, 37, 43, 59, 65, 87** broadcasts. The supplement lists the expected JSON outputs and explains how to compare them. The bounds for unbounded populations are proved in the paper. [Supplement guide](supplement/README.md)

## Citation and reuse

Yifan Zhu (2026). *Undecidability and intermediate victory times in adversarial population games*, version 1.1.0. Zenodo (all versions). [https://doi.org/10.5281/zenodo.24717420](https://doi.org/10.5281/zenodo.24717420).

The paper, LaTeX source, documentation and data are available under CC BY 4.0. The three Python programs are available under the MIT License. The paper's final section records the author's contribution and the assistance provided by OpenAI Codex. [License terms](LICENSE.md)
