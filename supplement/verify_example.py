"""Independent verification from the delivered NFA. Only the standard library is used."""

import argparse
import hashlib
import json
from collections import Counter, deque
from fractions import Fraction
from itertools import product
from math import gcd
from pathlib import Path


HERE = Path(__file__).resolve().parent
PHASE = HERE
LETTERS = "azBCE"


def verify_manifest():
    manifest = PHASE / "SHA256SUMS"
    files = manifest.read_text(encoding="utf-8").splitlines()
    for entry in files:
        digest, filename = entry.split("  ", 1)
        assert hashlib.sha256((PHASE / filename).read_bytes()).hexdigest() == digest, filename
    return {"files": len(files), "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest()}


def read_game():
    game = json.loads((PHASE / "counterexample.json").read_text(encoding="utf-8"))
    edges, alphabet = game["transitions"], game["alphabet"]
    assert alphabet == ["play a", "play z", "play outer.begin", "play outer.check",
                        "play outer.end", "first", "second", "test"]
    count = len(edges)
    for row in edges:
        assert len(row) == len(alphabet)
        for successors in row:
            assert 1 <= len(set(successors)) == len(successors) <= 2
            assert all(0 <= dest < count for dest in successors)
    f, bad = game["target"], game["failure"]
    for sink in (f, bad):
        assert all(out == [sink] for out in edges[sink])
    return game


def extract_coin_machine(game):
    edges = game["transitions"]
    f, bad = game["target"], game["failure"]
    ready = {game["start"]}
    queue = deque(ready)
    pairs = set()
    rows = {}
    while queue:
        q = queue.popleft()
        assert edges[q][5] == edges[q][6] == [bad]
        assert edges[q][7] in ([f], [bad])
        row = []
        for a in range(5):
            orders = edges[q][a]
            views = set()
            for order in orders:
                pairs.add(order)
                assert all(edges[order][i] == [bad] for i in (0, 1, 2, 3, 4, 7))
                left, right = edges[order][5:7]
                assert len(left) == len(right) == 1
                pair = left[0], right[0]
                views.add(pair)
                for dest in pair:
                    assert dest not in (f, bad)
                    if dest not in ready:
                        ready.add(dest)
                        queue.append(dest)
            u, v = min(views)
            assert views == {(u, v), (v, u)} and len(orders) == len(views)
            row.append((u, v))
        rows[q] = row
    assert ready.isdisjoint(pairs)
    assert ready | pairs | {f, bad} == set(range(len(edges)))
    keys = sorted(ready)
    pos = {q: i for i, q in enumerate(keys)}
    matrices = [{pos[q]: tuple(pos[y] for y in rows[q][a]) for q in keys} for a in range(5)]
    final = [pos[q] for q in keys if edges[q][7] == [f]]
    return matrices, pos[game["start"]], final, len(pairs)


def semantic_machine():
    # This is a substochastic register system. Missing summands discard rejected mass.
    # At word boundaries U is unresolved and W is the cumulative accepted mass.
    # Inside each trial, flag 0 admits an end delimiter, while flag 1 requires a check.
    states = ["U", "W"] + [(flag, name) for flag in (0, 1) for name in
                           ("prior", "coin", "wait", "g0", "g1", "g2+", "gwon", "glost")]
    ix = {state: i for i, state in enumerate(states)}
    columns = [dict() for _ in LETTERS]

    def transition(a, origin, *destinations):
        assert len(destinations) == 2
        columns[LETTERS.index(a)][ix[origin]] = tuple(
            ix[dest] for dest in destinations if dest is not None)

    transition("B", "U", (0, "coin"), (0, "g0"))
    transition("B", "W", (0, "prior"), (0, "prior"))
    heads = {"g0": "g1", "g1": "g2+", "g2+": "g2+", "gwon": "gwon", "glost": "glost"}
    test = {"g0": "glost", "g1": "gwon", "g2+": "g0", "gwon": "gwon", "glost": "glost"}
    for flag, name in states[2:]:
        origin = (flag, name)
        transition("a", origin, (1, name), (1, heads.get(name, name)))
        z_dest = (1, test.get(name, name))
        transition("z", origin, z_dest, z_dest)
        if name == "coin":
            transition("C", origin, (0, "coin"), (0, "wait"))
        else:
            after = name if name in ("prior", "wait") else ("g0" if name == "gwon" else "wait")
            transition("C", origin, (0, after), (0, after))
        if flag == 0:
            after_end = {"prior": "W", "coin": None, "wait": "U"}.get(name, "W")
            transition("E", origin, after_end, after_end)
    return columns, ix["U"], [ix["W"]], states


def apply_twice_matrix(vector, rows):
    ans = [0] * len(vector)
    for q, val in enumerate(vector):
        for dest in rows.get(q, ()):
            ans[dest] += val
    return tuple(ans)


def primitive(row):
    divisor = gcd(*row)
    return tuple(x // divisor for x in row) if divisor > 1 else row


def insert_basis(vector, pivots):
    row = primitive(vector)
    for pivot, base in sorted(pivots.items()):
        coefficient = row[pivot]
        if coefficient:
            row = primitive(tuple(base[pivot] * x - coefficient * b for x, b in zip(row, base)))
    for i, x in enumerate(row):
        if x:
            pivots[i] = row if x > 0 else tuple(-a for a in row)
            return True
    return False


def all_word_equivalence(actual, a_start, a_final):
    reference, r_start, r_final, states = semantic_machine()
    r_size = len(states)
    a_size = len(actual[0])
    left0 = tuple(int(i == a_start) for i in range(a_size))
    right0 = tuple(int(i == r_start) for i in range(r_size))
    queue = deque([("", left0, right0)])
    pivots = {}
    basis_words = []
    examined = 0
    while queue:
        word, left, right = queue.popleft()
        examined += 1
        l_num, r_num = sum(left[q] for q in a_final), sum(right[q] for q in r_final)
        if l_num != r_num:
            denominator = 1 << len(word)
            return {"counterword": word, "actual": str(Fraction(l_num, denominator)),
                    "reference": str(Fraction(r_num, denominator))}
        if insert_basis(left + right, pivots):
            basis_words.append(word)
            for a, char in enumerate(LETTERS):
                queue.append((word + char, apply_twice_matrix(left, actual[a]),
                              apply_twice_matrix(right, reference[a])))
    assert examined == 1 + len(LETTERS) * len(pivots)
    return {"actual_dimension": a_size, "reference_dimension": r_size,
            "joint_reachable_rank": len(pivots), "vectors_examined": examined,
            "basis_words": basis_words}


def verify_state_map(actual, start, final):
    reference, r_start, r_final, states = semantic_machine()
    ids = {"U": 0, "W": 8, (0, "prior"): 13, (0, "coin"): 3,
           (0, "wait"): 7, (0, "g0"): 2, (1, "prior"): 14, (1, "coin"): 9,
           (1, "wait"): 12, (1, "g0"): 4, (1, "g1"): 5, (1, "g2+"): 10,
           (1, "gwon"): 11, (1, "glost"): 6}
    dead = 1
    assert start == ids[states[r_start]] and final == [ids[states[r_final[0]]]]
    assert set(ids.values()) | {dead} == set(actual[0])
    rows_checked = 0
    for a in range(len(LETTERS)):
        assert actual[a][dead] == (dead, dead)
        rows_checked += 1
        for i, state in enumerate(states):
            if state not in ids:
                continue
            dest = [ids[states[j]] for j in reference[a].get(i, ())]
            dest += [dead] * (2 - len(dest))
            assert sorted(dest) == sorted(actual[a][ids[state]])
            rows_checked += 1
    return rows_checked


def live_states(edges, target):
    # An individual without a graph path to the target is a certificate of population loss.
    live = {target}
    while True:
        old = len(live)
        live.update(q for q, row in enumerate(edges)
                    if any(dest in live for out in row for dest in out))
        if len(live) == old:
            return live


def safe_actions(population, edges, live):
    groups = list(Counter(population).items())
    for a in range(len(edges[0])):
        if any(dest not in live for q, _ in groups for dest in edges[q][a]):
            continue  # Agents can put one token in a state with no path to the target.
        parts = []
        for q, n in groups:
            moves = edges[q][a]
            if len(moves) == 1:
                parts.append([(moves[0],) * n])
            else:
                x, y = moves
                parts.append([(x,) * k + (y,) * (n-k) for k in range(n+1)])
        outcomes = {tuple(sorted(v for group in choices for v in group)) for choices in product(*parts)}
        yield outcomes


def minmax_certificate(game, n):
    edges = game["transitions"]
    target = (game["target"],) * n
    start = (game["start"],) * n
    live = live_states(edges, game["target"])
    populations = [start]
    index = {start: 0}
    actions = []
    parents = []
    pending = []
    per_position = []
    # Lists are deliberately grown during traversal to enumerate the entire retained arena.
    for x, population in enumerate(populations):
        moves = []
        if population != target:
            for outcomes in safe_actions(population, edges, live):
                successors = []
                for y_pop in sorted(outcomes):
                    if y_pop not in index:
                        index[y_pop] = len(populations)
                        populations.append(y_pop)
                    successors.append(index[y_pop])
                moves.append(len(actions))
                actions.append(successors)
                parents.append(x)
                pending.append(len(successors))
        per_position.append(moves)
    incoming = [[] for _ in populations]
    for action, successors in enumerate(actions):
        for y in successors:
            incoming[y].append(action)
    ranks = [None] * len(populations)
    if target in index:
        goal = index[target]
        ranks[goal] = 0
        solved = deque([goal])
        while solved:
            y = solved.popleft()
            for action in incoming[y]:
                pending[action] -= 1
                x = parents[action]
                if pending[action] == 0 and ranks[x] is None:
                    ranks[x] = ranks[y] + 1
                    solved.append(x)
    # Verify every Bellman equality and the closure of the infinite-rank region.
    for x, moves in enumerate(per_position):
        if populations[x] == target:
            assert ranks[x] == 0
            continue
        costs = [1 + max(ranks[y] for y in actions[a]) for a in moves
                 if all(ranks[y] is not None for y in actions[a])]
        assert ranks[x] == min(costs, default=None), (populations[x], ranks[x], costs)
    return {"N": n, "time": ranks[0], "positions_checked": len(populations),
            "actions_checked": len(actions), "losing_positions": ranks.count(None)}


def run(max_n):
    integrity = verify_manifest()
    game = read_game()
    matrices, start, final, pair_count = extract_coin_machine(game)
    equivalence = all_word_equivalence(matrices, start, final)
    assert "counterword" not in equivalence, equivalence
    mutant = [dict(m) for m in matrices]
    good, _ = mutant[LETTERS.index("B")][start]
    mutant[LETTERS.index("B")][start] = (good, good)
    detects_fault = all_word_equivalence(mutant, start, final)
    assert detects_fault == {"counterword": "BE", "actual": "1", "reference": "1/2"}
    return {
        "originals": integrity,
        "nfa": {"states": len(game["transitions"]), "alphabet": len(game["alphabet"]),
                "edges": sum(len(e) for row in game["transitions"] for e in row),
                "ready": len(matrices[0]), "ordered_pairs": pair_count, "accepting_ready_indices": final},
        "all_words": equivalence, "semantic_state_map_rows": verify_state_map(matrices, start, final),
        "deliberate_fault_on_copy": detects_fault,
        "minmax": [minmax_certificate(game, n) for n in range(1, max_n + 1)]
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-n", type=int, default=8)
    args = parser.parse_args()
    print(json.dumps(run(args.max_n), indent=2, ensure_ascii=False))
