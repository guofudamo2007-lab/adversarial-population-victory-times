"""Finite checks for the horizon estimates in horizon-note.md. Standard library only."""
import argparse
import itertools
import json
from fractions import Fraction
from pathlib import Path


def all_errors(letters, limit):
    # A row number is how many of its two equiprobable successors equal state 0.
    # Track both possible initial states for each word, with denominator 2**t.
    frontier = {(1, 0)}
    errors = {(s, f): [] for s in (0, 1) for f in range(4)}
    for t in range(limit + 1):
        denom = 2**t
        for (s, f), history in errors.items():
            def rejected(pair):
                zeros = pair[s]
                return (0 if f & 1 else zeros) + (0 if f & 2 else denom - zeros)
            this = Fraction(min(rejected(pair) for pair in frontier), denom)
            history.append(min(this, history[-1]) if history else this)
        if t < limit:
            frontier = {tuple(left*z + right*(denom-z) for z in pair)
                        for pair in frontier for left, right in letters}
    return errors


def moves(letters, n):
    # For any split, the public answers have d+k and d+m-k tokens at zero.
    # As the adversary varies the split all k from 0 to m are possible.
    result = []
    for zeros in range(n + 1):
        actions = []
        for row in letters:
            d = sum(x for x, r in zip((zeros, n-zeros), row) if r == 2)
            m = sum(x for x, r in zip((zeros, n-zeros), row) if r == 1)
            actions.append((d, m))
        result.append(actions)
    return result


def mirrored_layers(options, n, f, limit):
    wins = tuple((z == 0 or bool(f & 1)) and (z == n or bool(f & 2))
                 for z in range(n + 1))
    result = [wins]
    for _ in range(limit):
        wins = tuple(wins[z] or any(all(wins[d+k] or wins[d+m-k]
                                        for k in range(m//2 + 1)) for d,m in actions)
                     for z,actions in enumerate(options))
        result.append(wins)
    return result


def check_mirrored():
    sizes = [*range(1, 13), 16, 32]
    limit = 5
    counts = dict(tested=0, upper_condition=0, rounding_obstruction=0,
                  dyadic_obstruction=0)
    # Two labelled states, two labelled input letters; all fair or deterministic rows,
    # both starts and all four accepting subsets.
    for a,b,c,d in itertools.product(range(3), repeat=4):
        letters = ((a,b),(c,d))
        delta = all_errors(letters, limit)
        for n in sizes:
            options = moves(letters, n)
            for f in range(4):
                layers = mirrored_layers(options, n, f, limit)
                for start in (0,1):
                    for t, winning in enumerate(layers):
                        err = delta[start,f][t]
                        won = winning[n if start == 0 else 0]
                        counts['tested'] += 1
                        if n*err < 1:
                            counts['upper_condition'] += 1
                            assert won, (letters, n, f, start, t)
                        if n*err > 2*t:
                            counts['rounding_obstruction'] += 1
                            assert not won, (letters, n, f, start, t)
                        if err > 0 and n >= 2**t:
                            counts['dyadic_obstruction'] += 1
                            assert not won, (letters, n, f, start, t)
    return dict(automata=648, sizes=sizes, horizons=list(range(limit+1)), **counts)


def support_word(letters, start, target, limit):
    # Enumerate all reachable support masks at each exact depth.
    reachable = {1 << start}
    has_hit = False
    result = []
    for _ in range(limit+1):
        has_hit |= (1 << target) in reachable
        result.append(has_hit)
        reachable = {(r[0] if x & 1 else 0) | (r[1] if x & 2 else 0)
                     for x in reachable for r in letters}
    return result


def check_general_nfa():
    sizes = [*range(1,9),16,32]
    limit = 5
    tested = support_cases = forced_cases = 0
    for entries in itertools.product((1,2,3),repeat=4):
        # Here 1, 2 and 3 are masks for destination sets {0}, {1} and {0,1}.
        letters = (entries[:2], entries[2:])
        branching = 2 if 3 in entries else 1
        words = {(s,f):support_word(letters,s,f,limit) for s in (0,1) for f in (0,1)}
        for n in sizes:
            # On one broadcast the possible zero counts form an integer interval.
            intervals = [[(sum(cnt for r,cnt in zip(row,(z,n-z)) if r == 1),
                           sum(cnt for r,cnt in zip(row,(z,n-z)) if r & 1))
                          for row in letters] for z in range(n+1)]
            for f in (0,1):
                wins = tuple(z == (n if f == 0 else 0) for z in range(n+1))
                for t in range(limit+1):
                    for s in (0,1):
                        win = wins[n if s == 0 else 0]
                        tested += 1
                        if words[s,f][t]:
                            forced_cases += 1
                            assert win
                        elif n >= branching**t:
                            support_cases += 1
                            assert not win
                    wins = tuple(wins[z] or any(all(wins[l:r+1]) for l,r in edges)
                                 for z,edges in enumerate(intervals))
    return dict(automata=324, sizes=sizes, horizons=list(range(limit+1)), tested=tested,
                synchronizing_word_cases=forced_cases, support_obstruction=support_cases)


def unfinished_states(n, dimension):
    if dimension == 0:
        yield ()
        return
    for k in range(n+1):
        for rest in unfinished_states(n-k, dimension-1):
            yield (k,) + rest


def inner_game_times(d, max_n):
    """Independent exact minimax of G(D_d) before the outer Race.

    Already accepted tokens stay in + and can be omitted. Creating any token
    in - makes a win impossible, so z is a losing action when x[0] is positive.
    """
    states = list(unfinished_states(max_n, d+2))
    index = {x:i for i,x in enumerate(states)}
    # Each pair comes from a single adversarial split, before the common bit.
    a_edges = []
    z_edge = []
    for x in states:
        split_pairs = set()
        for stays in itertools.product(*(range(c+1) for c in x[:-1])):
            first = [0]*len(x)
            second = [0]*len(x)
            first[-1] = second[-1] = x[-1]
            for j,k in enumerate(stays):
                first[j] += k
                first[j+1] += x[j]-k
                second[j] += x[j]-k
                second[j+1] += k
            split_pairs.add(tuple(sorted((index[tuple(first)],index[tuple(second)]))))
        a_edges.append(split_pairs)
        restart = (sum(x)-x[d],) + (0,)*(d+1)
        z_edge.append(index[restart] if x[0] == 0 else None)
    rank = {index[(0,)*(d+2)]:0}
    t = 0
    while True:
        new = [i for i in range(len(states)) if i not in rank and
               (z_edge[i] in rank or all(u in rank or v in rank for u,v in a_edges[i]))]
        if not new:
            break
        t += 1
        rank.update((i,t) for i in new)
    answer = {}
    for n in range(1,max_n+1):
        start = index[(n,) + (0,)*(d+1)]
        time = 2*rank[start]+1
        bound = 2*sum(i.bit_length()+d for i in range(1,n+1))+1
        assert time <= bound
        if d == 1:
            assert time == bound
        answer[n] = time
    return answer


def raw_d1():
    """Expand the five-state PFA into the full one-broadcast NFA."""
    pairs = [((0,1),(4,4)), ((1,2),(3,3)), ((2,2),(0,0)),
             ((3,3),(3,3)), ((4,4),(4,4))]
    orders = sorted({p for row in pairs for pair in row for p in (pair,pair[::-1])})
    index = {p:5+i for i,p in enumerate(orders)}
    f = 5+len(orders)
    dead = f+1
    rows = [[sorted({index[p], index[p[::-1]]}) for p in row]+[[dead],[dead],[f if q==3 else dead]]
            for q,row in enumerate(pairs)]
    rows += [[[dead],[dead],[u],[v],[dead]] for u,v in orders]
    rows += [[[q]]*5 for q in (f,dead)]
    return dict(ready_names=['0','1','overflow','+','-'], orders=orders,
                alphabet=['play a','play z','first','second','test'],
                start=0, target=f, failure=dead, transitions=rows)


def raw_minimax(table, n):
    # Build the full graph of count configurations, including all malformed
    # actions and both sinks; only permutations of identical tokens are merged.
    rows = table['transitions']
    start = (table['start'],)*n
    goal = (table['target'],)*n
    states = [start]
    ids = {start:0}
    graph = []
    for x in states:
        actions = []
        for a in range(len(table['alphabet'])):
            dest = {tuple(sorted(choice)) for choice in itertools.product(*(rows[q][a] for q in x))}
            for y in dest:
                if y not in ids:
                    ids[y] = len(states)
                    states.append(y)
            actions.append({ids[y] for y in dest})
        graph.append(actions)
    if goal not in ids:
        return None
    win = {ids[goal]}
    t = 0
    while 0 not in win:
        additional = {i for i,actions in enumerate(graph) if i not in win and
                      any(dest <= win for dest in actions)}
        if not additional:
            return None
        win.update(additional)
        t += 1
    return t


def check_exact_example():
    sample = {}
    for n in range(1,129):
        # State 0 is mixed; state 1 stays at 1. Accept state 1.
        layers = mirrored_layers(moves(((1,0),),n), n, 2, n.bit_length())
        first_t = next(i for i,win in enumerate(layers) if win[n])
        time = 2*first_t+1
        assert time == 2*n.bit_length()+1
        if n in (1,2,3,4,7,8,15,16,31,32,127,128):
            sample[n] = time
    return dict(populations_checked=128, examples=sample)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    parser.add_argument('--export-example', type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Use standard Python mode so the assertions run.')
    report = dict(mirrored=check_mirrored(), general_nfa=check_general_nfa(),
                  exact_example=check_exact_example(),
                  inner_game={d:inner_game_times(d,24 if d == 1 else 8) for d in (1,2,3)})
    game = raw_d1()
    report['raw_d1'] = {n:raw_minimax(game,n) for n in range(1,9)}
    assert report['raw_d1'] == {n:report['inner_game'][1][n] for n in range(1,9)}
    if args.export_example:
        args.export_example.write_text(json.dumps(game,indent=2)+'\n',encoding='utf8')
    result = json.dumps(report, indent=2) + '\n'
    print(result, end='')
    if args.output:
        args.output.write_text(result, encoding='utf8')
