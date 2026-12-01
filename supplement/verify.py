"""Independent finite checks for the mathematical constructions. Python 3.10+."""
from collections import defaultdict, deque
from fractions import Fraction
from itertools import product
from math import comb, inf
from pathlib import Path
import json

from constructions import (NFA, PFA, binary_encoding, build_pfa, count_heads, hardness_game,
                           initial_choice, intermediate_game, linear_timer,
                           population_game, race)


def words(alphabet, max_length):
    for k in range(max_length + 1):
        yield from product(alphabet, repeat=k)


def exact_time(game, population):
    """Label the tokens, enumerate their joint moves, then solve the reachability game.

    Sorting quotients by permutation after each joint move. A permanent failure
    response makes its broadcast losing. Uses no PFA probabilities or phase rules.
    """
    goal = (game.goal,) * population
    root = (game.start,) * population
    seen = {root}
    queue = deque([root])
    incoming = defaultdict(list)
    remaining, source = [], []
    while queue:
        vertex = queue.popleft()
        if vertex == goal:
            continue
        for a in range(len(game.alphabet)):
            choices = [game.table[q][a] for q in vertex]
            if any(game.trap in row for row in choices):
                continue
            succ = {tuple(sorted(out)) for out in product(*choices)}
            aid = len(remaining)
            remaining.append(len(succ))
            source.append(vertex)
            for dest in succ:
                incoming[dest].append(aid)
                if dest not in seen:
                    seen.add(dest)
                    queue.append(dest)
    rank = {goal: 0}
    queue.append(goal)
    while queue:
        dest = queue.popleft()
        for aid in incoming[dest]:
            remaining[aid] -= 1
            parent = source[aid]
            if remaining[aid] == 0 and parent not in rank:
                rank[parent] = rank[dest] + 1
                queue.append(parent)
    return rank.get(root, inf)


def macro_time(pfa, population):
    """Independent backwards fixed point on ready populations; no NFA graph is used."""
    size = len(pfa.names)
    initial = tuple(population if i == pfa.start else 0 for i in range(size))
    actions = {}
    pending = deque([initial])
    known = {initial}
    won = set()
    while pending:
        counts = pending.popleft()
        if all(v == 0 or q in pfa.accepting for q, v in enumerate(counts)):
            won.add(counts)
            continue
        offers = []
        for a in range(len(pfa.alphabet)):
            base = [0] * size
            flexible = []
            for q, m in enumerate(counts):
                if m:
                    u, v = pfa.table[q][a]
                    if u == v:
                        base[u] += m
                    else:
                        flexible.append((m, u, v))
            pairs = set()
            for allocations in product(*(range(m + 1) for m, _, _ in flexible)):
                first, second = base.copy(), base.copy()
                for k, (m, u, v) in zip(allocations, flexible):
                    first[u] += k
                    first[v] += m - k
                    second[v] += k
                    second[u] += m - k
                pairs.add(tuple(sorted((tuple(first), tuple(second)))))
            offers.append(pairs)
            for pair in pairs:
                for dest in pair:
                    if dest not in known:
                        known.add(dest)
                        pending.append(dest)
        actions[counts] = offers
    rounds = 0
    while initial not in won:
        added = {counts for counts, offers in actions.items() if counts not in won and
                 any(all(x in won or y in won for x, y in pairs) for pairs in offers)}
        if not added:
            return inf
        won.update(added)
        rounds += 1
    return 2 * rounds + 1


def parse_acceptance(payload, text, marker):
    """Parse in whole trials, independently of the generated PFA's transition table."""
    begin, check, end = (marker + "." + suffix for suffix in ("begin", "check", "end"))
    i = 0
    unresolved, accepted = Fraction(1), Fraction(0)
    while i < len(text):
        if text[i] != begin:
            return Fraction(0)
        i += 1
        g = b = Fraction(1, 2)
        block = []
        while i < len(text) and text[i] != end:
            if text[i] == check:
                g *= payload.acceptance(block)
                b /= 2
                block = []
            elif text[i] in payload.alphabet:
                block.append(text[i])
            else:
                return Fraction(0)
            i += 1
        if i == len(text) or block:
            return Fraction(0)
        i += 1
        accepted += unresolved * g
        unresolved *= 1 - g - b
    return accepted


def head_formula(degree, word):
    unresolved, accepted = Fraction(1), Fraction(0)
    k = 0
    for a in word:
        if a == "a":
            k += 1
        else:
            g = Fraction(comb(k, degree), 2 ** k)
            b = Fraction(1, 2 ** k)
            accepted += unresolved * g
            unresolved *= 1 - g - b
            k = 0
    return accepted


def encode_trial(marker, payloads):
    result = [marker + ".begin"]
    for text in payloads:
        result.extend(text)
        result.append(marker + ".check")
    result.append(marker + ".end")
    return tuple(result)


def check_language_semantics():
    heads = trials = mixed = 0
    for d in (1, 2, 3):
        pfa = count_heads(d)
        for word in words(pfa.alphabet, 9):
            assert pfa.acceptance(word) == head_formula(d, word)
            heads += 1
        outer = race(pfa, "r")
        for word in words(outer.alphabet, 5):
            assert outer.acceptance(word) == parse_acceptance(pfa, word, "r")
            trials += 1
        blocks = [(), ("a",), ("a", "z"), ("a", "a", "z"), ("z", "a", "z")]
        enc = [encode_trial("r", seq) for count in range(3) for seq in product(blocks, repeat=count)]
        for x, y in product(enc, repeat=2):
            assert outer.acceptance(x + y) == parse_acceptance(pfa, x + y, "r")
            mixed += 1
    return heads, trials, mixed


def exhaustive_transfer():
    row_options = ((0, 0), (0, 1), (1, 1))
    games = implications = upper_hits = lower_hits = 0
    for row_list in product(row_options, repeat=4):
        table = (row_list[:2], row_list[2:])
        for accepting in (frozenset(), frozenset({0}), frozenset({1}), frozenset({0, 1})):
            p = PFA(("a", "b"), ("0", "1"), table, accepting)
            game = population_game(p)
            minima = [min(1 - p.acceptance(w) for w in words(p.alphabet, h)) for h in range(5)]
            for n in range(1, 8):
                tgame = exact_time(game, n)
                games += 1
                for h, delta in enumerate(minima):
                    if n * delta < 1:
                        assert tgame <= 2 * h + 1
                        upper_hits += 1
                    if n * delta > 2 * h:
                        assert tgame > 2 * h + 1
                        lower_hits += 1
                    implications += 1
    return games, implications, upper_hits, lower_hits


def balance_checks():
    """Every reachable balanced-count history for each two-state matrix table.

    Try every allocation of the odd excess and both resolution broadcasts. The
    ideal vector is propagated independently with a common integer denominator.
    """
    choices = ((0, 0), (0, 1), (1, 1))
    checked = 0
    for rows in product(choices, repeat=4):
        for n in (2, 3, 5):
            layer = {(n, n)}  # true number at state 0, ideal numerator there
            for length in range(1, 5):
                den = 1 << length
                nxt = set()
                for c, numerator in layer:
                    for a in (0, 1):
                        r0, r1 = rows[a], rows[a + 2]
                        ideal = numerator * r0.count(0) + (n * (den // 2) - numerator) * r1.count(0)
                        splits = []
                        for v in (c, n - c):
                            splits.append(sorted({v // 2, (v + 1) // 2}))
                        for x, y in product(*splits):
                            for b in (0, 1):
                                new_c = (x * int(r0[b] == 0) + (c - x) * int(r0[1-b] == 0)
                                         + y * int(r1[b] == 0) + (n-c-y) * int(r1[1-b] == 0))
                                assert 2 * abs(den * new_c - ideal) <= den * 2 * length
                                nxt.add((new_c, ideal))
                                checked += 1
                layer = nxt
    return checked


def two_toss_source(max_attempts):
    """After enough a's acceptance stabilises at 1/2 (one toss) or 3/4 (two)."""
    def step(q, _):
        if q in ("yes", "no"):
            return q, q
        return "yes", q + 1 if q + 1 < max_attempts else "no"
    return build_pfa(("a",), 0, step, lambda q: q == "yes")


def iterated_checks():
    tested, boundary, repeated_trials = 0, {}, {}
    for attempts in (1, 2):
        p = two_toss_source(attempts)
        w = ("a", "a")
        assert p.acceptance(w) == (Fraction(1, 2) if attempts == 1 else Fraction(3, 4))
        samples = []
        for i in range(1, 4):
            tag = f"layer{i}"
            newer = race(p, tag)
            for seq in ((w,), (w, w), (w, (), w)):
                trial = encode_trial(tag, seq)
                text = trial * 2
                assert newer.acceptance(text) == parse_acceptance(p, text, tag)
                if attempts == 1:
                    assert newer.acceptance(text) <= Fraction(1, 2)
                tested += 1
            w = encode_trial(tag, (w, w)) * 2
            samples.append(str(newer.acceptance(w)))
            p = newer
        boundary[str(attempts)] = samples
        hard = hardness_game(two_toss_source(attempts))
        assert hard.alphabet == ("0", "1")
        assert all(1 <= len(dest) <= 2 for row in hard.table for dest in row)
        # Longer literal words: in the positive case each level's word crosses
        # the cutpoint. Compare full matrix evaluation with scalar absorption.
        machine = two_toss_source(attempts)
        word = ("a", "a")
        current = machine.acceptance(word)
        per_thousand = []
        for i in range(1, 4):
            tag = f"witness{i}"
            machine = race(machine, tag)
            word = encode_trial(tag, (word, word)) * 8
            g, b = current**2 / 2, Fraction(1, 8)
            current = g / (g+b) * (1 - (1-g-b)**8)
            assert machine.acceptance(word) == current
            assert (current > Fraction(1, 2)) == (attempts == 2)
            per_thousand.append([len(word), int(1000 * current)])
            tested += 1
        repeated_trials[str(attempts)] = per_thousand
    # Test equality at the cutpoint under arbitrary repeated, unequal trials.
    base = two_toss_source(1)
    r = race(base, "x")
    choices = [encode_trial("x", seq) for seq in ((), ((),), (("a",),), (("a",), ("a",)))]
    for seq in product(choices, repeat=4):
        w = tuple(a for trial in seq for a in trial)
        assert r.acceptance(w) == parse_acceptance(base, w, "x") <= Fraction(1, 2)
        tested += 1
    return tested, boundary, repeated_trials


def raw_game(d):
    return NFA(tuple(d["alphabet"]), tuple(d["state_names"]),
               tuple(tuple(tuple(dest) for dest in row) for row in d["transitions"]),
               d["start"], d["target"], d["failure"])


def exported_checks():
    raw = json.loads((Path(__file__).parent / "counterexample.json").read_text(encoding="utf-8"))
    actual = raw_game(raw)
    assert actual == intermediate_game(2)
    assert len(set(actual.names)) == len(actual.names)
    for q, row in enumerate(actual.table):
        assert len(row) == len(actual.alphabet)
        for dest in row:
            assert 1 <= len(set(dest)) == len(dest) <= 2
            assert all(0 <= r < len(actual.names) for r in dest)
            if q in (actual.goal, actual.trap):
                assert dest == (q,)
    # No use is made of the representation of the auxiliary PFA in these solves.
    values = [exact_time(actual, n) for n in range(1, 6)]
    assert all(t < inf for t in values) and values == sorted(values)
    assert values == [macro_time(race(count_heads(1), "outer"), n) for n in range(1, 6)]
    encoded = binary_encoding(actual)
    assert all(exact_time(encoded, n) == 3 * values[n-1] for n in (1, 2, 3))
    timer = linear_timer()
    fallback = initial_choice(actual, timer)
    for n, t in enumerate(values, 1):
        assert exact_time(timer, n) == 2 * n
        assert exact_time(fallback, n) == 1 + min(t, 2 * n)
    return len(actual.names), len(actual.alphabet), values


def optimal_witnesses(horizon):
    """Optimize the exact acceptance over every parsed word at each finite horizon."""
    inner = [(Fraction(0), ()) for _ in range(horizon + 1)]
    for t in range(1, horizon + 1):
        for k in range(t):
            g, b = Fraction(k, 2**k), Fraction(1, 2**k)
            rest, suffix = inner[t-k-1]
            candidate = g + (1-g-b) * rest
            if candidate > inner[t][0]:
                inner[t] = candidate, ("a",) * k + ("z",) + suffix
    # Best good-branch survival product for m subtests costing at most s symbols.
    products = [[(Fraction(1), ()) for _ in range(horizon + 1)]]
    for m in range(1, horizon + 1):
        row = [(Fraction(0), ((),) * m) for _ in range(horizon + 1)]
        for s in range(m, horizon + 1):
            for k in range(s-m+1):
                val, tail = products[m-1][s-k-1]
                candidate = inner[k][0] * val
                if candidate > row[s][0]:
                    row[s] = candidate, (inner[k][1],) + tail
        products.append(row)
    outer = [(Fraction(0), ()) for _ in range(horizon + 1)]
    for t in range(2, horizon + 1):
        for s in range(t-1):
            rest, suffix = outer[t-s-2]
            for m in range(s+1):
                g = products[m][s][0] / 2
                b = Fraction(1, 2**(m+1))
                candidate = g + (1-g-b) * rest
                if candidate > outer[t][0]:
                    outer[t] = candidate, encode_trial("outer", products[m][s][1]) + suffix
    pfa = race(count_heads(1), "outer")
    for t, (v, word) in enumerate(outer):
        assert len(word) <= t and pfa.acceptance(word) == v
    for t in range(6):
        assert outer[t][0] == max(pfa.acceptance(w) for w in words(pfa.alphabet, t))
    return {str(t): str(outer[t][0]) for t in (2, 8, 16, 24, 32, horizon)}


def printed_table_check():
    """Read the concrete mathematical table from the TeX manuscript independently."""
    import re
    tex = (Path(__file__).parent / "victory.tex").read_text(encoding="utf-8")
    text = tex.split(r"\begin{array}{r|ccccc}", 1)[1].split(r"\end{array}", 1)[0]
    parsed = []
    for line in text.splitlines():
        if not re.match(r"^\s*\d+\s*&", line):
            continue
        cols = line.strip().rstrip("\\").strip().split("&")
        assert int(cols.pop(0)) == len(parsed)
        row = []
        for col in cols:
            numbers = tuple(map(int, re.findall(r"\d+", col)))
            assert 1 <= len(numbers) <= 2
            row.append(numbers * 2 if len(numbers) == 1 else numbers)
        parsed.append(tuple(row))
    pfa = race(count_heads(1), "outer")
    assert tuple(parsed) == pfa.table and pfa.accepting == {8} and pfa.start == 0
    return len(parsed) * len(pfa.alphabet)


def run():
    heads, trials, mixed = check_language_semantics()
    games, comparisons, upper, lower = exhaustive_transfer()
    schedules = balance_checks()
    iterated, source_examples, repeated = iterated_checks()
    q, a, exact_values = exported_checks()
    optima = optimal_witnesses(48)
    printed = printed_table_check()
    return {
        "counterexample_states": q, "counterexample_letters": a,
        "counterexample_exact_victory_times_N_1_to_5": exact_values,
        "concrete_example_two_independent_minimax_solves": len(exact_values),
        "printed_auxiliary_state_letter_entries_cross_checked": printed,
        "binary_game_exact_time_tripling_checks": 3,
        "optimal_example_PFA_acceptance_up_to_length": optima,
        "binomial_block_checks_on_all_binary_words_through_length_9": heads,
        "amplifier_table_vs_independent_parser_all_words_through_length_5": trials,
        "unequal_complete_trial_pairs": mixed,
        "simple_two_state_two_letter_PFAs_including_all_accepting_sets": 324,
        "exact_population_game_solves_for_transfer": games,
        "population_and_horizon_comparisons": comparisons,
        "nonvacuous_upper_implications": upper, "nonvacuous_lower_implications": lower,
        "balanced_splits_resolutions_and_prefix_checks": schedules,
        "nested_amplifier_and_equality_checks": iterated,
        "finite_sample_acceptance_at_three_layers": source_examples,
        "eight_trial_witnesses_each_pair_is_length_and_floor_1000p": repeated,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
