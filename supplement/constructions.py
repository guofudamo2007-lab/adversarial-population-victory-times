"""Generators for victory.tex. Standard library only. All state indices are zero-based."""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from fractions import Fraction
from itertools import product


@dataclass(frozen=True)
class PFA:
    alphabet: tuple[str, ...]
    names: tuple[str, ...]
    # table[q][a] lists the two equiprobable destinations, repetitions allowed.
    table: tuple
    accepting: frozenset[int]
    start: int = 0

    def acceptance(self, word):
        mass = [0] * len(self.names)
        mass[self.start] = 1
        denominator = 1
        for a in word:
            column = self.alphabet.index(a)
            nxt = [0] * len(mass)
            for q, count in enumerate(mass):
                u, v = self.table[q][column]
                nxt[u] += count
                nxt[v] += count
            mass = nxt
            denominator *= 2
        return Fraction(sum(mass[q] for q in self.accepting), denominator)


@dataclass(frozen=True)
class NFA:
    alphabet: tuple[str, ...]
    names: tuple[str, ...]
    table: tuple
    start: int
    goal: int
    trap: int

    def json_table(self):
        return {
            "format": "Complete NFA. transitions[state][letter] lists all legal destination indices.",
            "state_names": self.names, "alphabet": self.alphabet, "start": self.start,
            "target": self.goal, "failure": self.trap, "transitions": self.table,
        }


def build_pfa(alphabet, initial, step, accepts):
    """Retain reachable states and preserve the order of the two fair orientations."""
    labels = [initial]
    indices = {initial: 0}
    table = []
    for q in labels:
        row = []
        for a in alphabet:
            successors = step(q, a)
            assert len(successors) == 2
            for r in successors:
                if r not in indices:
                    indices[r] = len(labels)
                    labels.append(r)
            row.append(tuple(indices[r] for r in successors))
        table.append(tuple(row))
    return PFA(tuple(alphabet), tuple(map(str, labels)), tuple(table),
               frozenset(i for i, q in enumerate(labels) if accepts(q)))


def count_heads(degree):
    """The simple PFA D_d. A z ends a block and tests the number of heads."""
    if degree < 1:
        raise ValueError("degree must be at least one")

    def step(q, a):
        if q in ("accepted", "rejected"):
            return q, q
        if a == "a":
            return q, min(q + 1, degree + 1)
        dest = "accepted" if q == degree else "rejected" if q == 0 else 0
        return dest, dest

    return build_pfa(("a", "z"), 0, step, lambda q: q == "accepted")


def race(payload, marker):
    """Wrap a PFA in trials with fresh begin/check/end symbols as in equation (3)."""
    begin, check, end = (marker + "." + suffix for suffix in ("begin", "check", "end"))
    if {begin, check, end}.intersection(payload.alphabet):
        raise ValueError("trial delimiters must be fresh")
    payload_index = {a: i for i, a in enumerate(payload.alphabet)}
    outside, clean, pending = "boundary", "between payloads", "reading payload"
    dead = ("dead", "rejected", -1)

    def step(state, a):
        phase, mode, q = state
        if state == dead:
            return dead, dead
        if phase == outside:
            if a != begin:
                return dead, dead
            if mode == "accepted":
                dest = (clean, "accepted", -1)
                return dest, dest
            return (clean, "good", payload.start), (clean, "bad", -1)
        if a == begin or (a == end and phase == pending):
            return dead, dead
        if a in payload_index:
            if mode == "good":
                u, v = payload.table[q][payload_index[a]]
                return (pending, mode, u), (pending, mode, v)
            dest = (pending, mode, -1)
            return dest, dest
        if a == check:
            if mode == "bad":
                return (clean, "bad", -1), (clean, "inactive", -1)
            if mode == "good":
                dest = ((clean, "good", payload.start) if q in payload.accepting
                        else (clean, "inactive", -1))
            else:
                dest = (clean, mode, -1)
            return dest, dest
        assert a == end and phase == clean
        if mode == "bad":
            return dead, dead
        dest = (outside, "unresolved" if mode == "inactive" else "accepted", -1)
        return dest, dest

    return build_pfa((*payload.alphabet, begin, check, end),
                     (outside, "unresolved", -1), step,
                     lambda state: state[:2] == (outside, "accepted"))


def total_game(alphabet, names, transitions, start, goal, trap):
    """Fill omitted moves with permanent failure; both distinguished sinks absorb."""
    index = {q: i for i, q in enumerate(names)}
    assert len(index) == len(names) and len(set(alphabet)) == len(alphabet)
    table = []
    for q in names:
        row = []
        for a in alphabet:
            choices = (q,) if q in (goal, trap) else transitions.get((q, a), (trap,))
            row.append(tuple(dict.fromkeys(index[r] for r in choices)))
        table.append(tuple(row))
    return NFA(tuple(alphabet), tuple(names), tuple(table), index[start], index[goal], index[trap])


def population_game(pfa):
    ready = tuple(f"ready {q}" for q in range(len(pfa.names)))
    ordered = set()
    transitions = {}
    for q, row in enumerate(pfa.table):
        transitions[ready[q], "test"] = ("target" if q in pfa.accepting else "failure",)
        for a, (u, v) in zip(pfa.alphabet, row):
            ordered.update(((u, v), (v, u)))
            transitions[ready[q], "play " + a] = (f"order {u},{v}", f"order {v},{u}")
    orientations = []
    for u, v in sorted(ordered):
        name = f"order {u},{v}"
        orientations.append(name)
        transitions[name, "first"] = (ready[u],)
        transitions[name, "second"] = (ready[v],)
    return total_game(tuple("play " + a for a in pfa.alphabet) + ("first", "second", "test"),
                      (*ready, *orientations, "target", "failure"), transitions,
                      ready[pfa.start], "target", "failure")


def linear_timer():
    moves = {("p", "split"): ("x", "y"),
             ("x", "continue"): ("p",), ("y", "continue"): ("target",),
             ("x", "finish"): ("target",), ("y", "finish"): ("failure",)}
    return total_game(("split", "continue", "finish"), ("p", "x", "y", "target", "failure"),
                      moves, "p", "target", "failure")


def initial_choice(left, right):
    alphabet = []
    names = ["start", "target", "failure"]
    transitions = {}
    for tag, game in (("simulation/", left), ("timer/", right)):
        def local(q):
            if q == game.goal:
                return "target"
            if q == game.trap:
                return "failure"
            return tag + game.names[q]

        enter = tag + "enter"
        alphabet.extend([enter] + [tag + a for a in game.alphabet])
        transitions["start", enter] = (local(game.start),)
        for q, row in enumerate(game.table):
            if q not in (game.goal, game.trap):
                names.append(local(q))
                for a, targets in zip(game.alphabet, row):
                    transitions[local(q), tag + a] = tuple(local(r) for r in targets)
    return total_game(alphabet, names, transitions, "start", "target", "failure")


def binary_encoding(game):
    """Fixed-length code for a game with an absorbing target and failure state."""
    length = max(1, (len(game.alphabet) - 1).bit_length())
    names = ["target", "failure"]
    transitions = {}

    def label(q, prefix):
        if q == game.goal:
            return "target"
        if q == game.trap:
            return "failure"
        return f"q{q}/{prefix}"

    for q, row in enumerate(game.table):
        if q in (game.goal, game.trap):
            assert all(dest == (q,) for dest in row)
            continue
        for k in range(length):
            for digits in product("01", repeat=k):
                prefix = "".join(digits)
                source = label(q, prefix)
                names.append(source)
                for bit in "01":
                    code = prefix + bit
                    if len(code) < length:
                        transitions[source, bit] = (label(q, code),)
                    elif int(code, 2) < len(row):
                        transitions[source, bit] = tuple(label(r, "") for r in row[int(code, 2)])
    return total_game(("0", "1"), names, transitions, label(game.start, ""), "target", "failure")


def hardness_game(pfa):
    for i in range(3):
        marker = f"layer{i+1}"
        while any(marker + "." + s in pfa.alphabet for s in ("begin", "check", "end")):
            marker += "_"
        pfa = race(pfa, marker)
    return binary_encoding(initial_choice(population_game(pfa), linear_timer()))


def intermediate_game(j):
    if j < 2:
        raise ValueError("j must be at least two")
    return population_game(race(count_heads(j - 1), "outer"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Print the complete transition table for A_j.")
    parser.add_argument("--j", type=int, default=2)
    args = parser.parse_args()
    print(json.dumps(intermediate_game(args.j).json_table(), indent=2, ensure_ascii=False))
