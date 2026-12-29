"""Exhaust every static placement of six weight words across four banks."""
from collections import Counter
from itertools import product


def excess(words, activations):
    return max(Counter(activations + words).values()) - 1


def frontier():
    pairs = Counter()
    for layout in product(range(4), repeat=6):
        short = sum(excess(layout[i:i+3], (0,)) for i in (0,3))
        tall = sum(excess(layout[i:i+2], (0,1)) for i in (0,2,4))
        assert short + tall >= 2
        pairs[short,tall] += 1
    best = {p: count for p,count in pairs.items()
            if not any(a<=p[0] and b<=p[1] and (a,b)!=p for a,b in pairs)}
    assert set(best) == {(0,2),(1,1),(2,0)}
    print(sum(pairs.values()), 'layouts, Pareto points and counts:', sorted(best.items()))


if __name__ == '__main__':
    frontier()
