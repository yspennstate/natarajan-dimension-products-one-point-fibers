#!/usr/bin/env python3
"""Exact finite checks for OP170. Standard library only; no theorem used by ndim.
Run: python3 explore.py --output checks.json
"""
import argparse
from collections import defaultdict
from functools import lru_cache
from itertools import combinations, product
import json
import random
import time


def canonical(rows):
    return tuple(sorted(set(tuple(r) for r in rows)))


@lru_cache(maxsize=150000)
def contains_full_cube(rows):
    """Whether a table contains a two-label cube on ALL of its coordinates."""
    if not rows:
        return False
    if not rows[0]:
        return True
    if len(rows) < 2**len(rows[0]):
        return False
    fibers = defaultdict(set)
    for r in rows:
        fibers[r[0]].add(r[1:])
    return any(contains_full_cube(canonical(fibers[a] & fibers[b]))
               for a, b in combinations(fibers, 2))


@lru_cache(maxsize=150000)
def ndim(rows):
    """Enumerate coordinate subsets, then test full cubes by intersecting fibers.

    Projection must precede intersection: taking intersections on the original
    full domain can destroy a cube on a smaller subset.
    """
    if not rows:
        return -1
    n = len(rows[0])
    for k in range(min(n, len(rows).bit_length()-1), 0, -1):
        for coords in combinations(range(n), k):
            projected = canonical(tuple(r[i] for i in coords) for r in rows)
            if contains_full_cube(projected):
                return k
    return 0


def brute_ndim(rows):
    """Independent literal enumeration of subsets, label pairs, and all choices."""
    if not rows:
        return -1
    n = len(rows[0])
    for k in range(min(n, len(rows).bit_length()-1), 0, -1):
        for coords in combinations(range(n), k):
            traces = {tuple(r[i] for i in coords) for r in rows}
            options = [list(combinations(sorted({r[i] for r in rows}), 2))
                       for i in coords]
            for pairs in product(*options):
                if all(choice in traces for choice in product(*pairs)):
                    return k
    return 0


def anchored(rows):
    assert rows and rows[0]  # nonempty class and domain
    return max(ndim(canonical(r[:i]+r[i+1:] for r in rows if r[i] == y))
               for i in range(len(rows[0])) for y in {r[i] for r in rows})


def tensor(f, g):
    return canonical(tuple((a, b) for a in u for b in v) for u in f for v in g)


def all_classes(n, q):
    universe = list(product(range(q), repeat=n))
    return [tuple(universe[i] for i in range(len(universe)) if mask >> i & 1)
            for mask in range(1, 1 << len(universe))]


def cube(d, fixed):
    # A nonempty zero-dimensional domain is supplied for d=0.
    return canonical(bits + (0,)*max(fixed, int(d == 0))
                     for bits in product(range(2), repeat=d))


def check_pair(f, g, literal=False):
    d, e = ndim(f), ndim(g)
    a, b = anchored(f), anchored(g)
    actual = ndim(tensor(f, g))
    expected = max(d, e, a+b)
    assert actual == expected, (f, g, d, e, a, b, actual, expected)
    assert max(d, e, d+e-2) <= actual <= d+e
    assert max(0, d-1) <= a <= d
    assert max(0, e-1) <= b <= e
    if literal:
        assert actual == brute_ndim(tensor(f, g))
    return d, e, a, b, actual


def graph_check(n, m, dummy_x=False, dummy_w=False):
    """Full binary tables: an active coordinate must occur in just one edge.
    A fixed dummy coordinate can never supply variation.
    Enumerate every edge subset, independently of the fiber formula.
    """
    nx, nw = n+dummy_x, m+dummy_w
    best = 0
    for mask in range(1 << (nx*nw)):
        size = mask.bit_count()
        if size <= best:
            continue
        edges = [(i, j) for i in range(nx) for j in range(nw)
                 if mask >> (i*nw+j) & 1]
        dx = [sum(i == u for u, v in edges) for i in range(nx)]
        dw = [sum(j == v for u, v in edges) for j in range(nw)]
        if all((i < n and dx[i] == 1) or (j < m and dw[j] == 1)
               for i, j in edges):
            best = size
    expected = max(n, m, n-int(not dummy_x)+m-int(not dummy_w))
    assert best == expected, (n, m, dummy_x, dummy_w, best, expected)
    return best


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', default='checks.json')
    args = p.parse_args()
    start = time.monotonic()
    stats = {}
    bsmall = all_classes(1, 2)+all_classes(2, 2)
    for f in bsmall:
        assert ndim(f) == brute_ndim(f)
        for g in bsmall:
            check_pair(f, g, literal=True)
    stats['all_binary_domains_1_or_2_ordered_pairs_literal_audit'] = len(bsmall)**2
    print('binary small and literal audit passed', flush=True)
    b3 = all_classes(3, 2)
    for f in b3:
        assert ndim(f) == brute_ndim(f)
        for g in bsmall:
            check_pair(f, g)
    stats['all_binary_domain_3_against_domains_1_or_2'] = len(b3)*len(bsmall)
    print('binary 3 vs small passed', flush=True)
    t2 = all_classes(2, 3)
    for f in t2:
        assert ndim(f) == brute_ndim(f)
        for g in bsmall:
            check_pair(f, g)
    stats['all_ternary_domain_2_against_binary_domains_1_or_2'] = len(t2)*len(bsmall)
    print('ternary exhaustive passed', flush=True)
    rng = random.Random(170769)
    for k in range(400):
        n, m = rng.choice([2, 3]), rng.choice([2, 3])
        uf, ug = list(product(range(3), repeat=n)), list(product(range(3), repeat=m))
        f = canonical(rng.sample(uf, rng.randint(1, len(uf))))
        g = canonical(rng.sample(ug, rng.randint(1, len(ug))))
        check_pair(f, g, literal=False)
    stats['seeded_ternary_random_pairs'] = 400
    stats['random_seed'] = 170769
    print('random ternary passed', flush=True)
    construction_records = []
    for d in range(4):
        for e in range(4):
            observed = set()
            for s, t in product(range(2), repeat=2):
                f, g = cube(d, s), cube(e, t)
                record = check_pair(f, g)
                observed.add(record[-1])
                construction_records.append(dict(d=d, e=e, fixed_f=s, fixed_g=t,
                                                 a=record[2], b=record[3], result=record[4]))
            wanted = set(range(max(d, e, d+e-2), d+e+1))
            assert observed == wanted, (d, e, observed, wanted)
    stats['cube_constructions_dimensions_0_through_3'] = construction_records
    print('cube constructions passed', flush=True)
    graph_records = []
    for n in range(1, 4):
        for m in range(1, 4):
            for s, t in product(range(2), repeat=2):
                graph_records.append([n, m, s, t, graph_check(n, m, bool(s), bool(t))])
    stats['exhaustive_grid_graphs'] = graph_records
    anchored_count = 0
    for f in bsmall:
        for g in bsmall:
            assert anchored(tensor(f,g)) == anchored(f)+anchored(g)
            anchored_count += 1
    for k in range(60):
        uf = list(product(range(3), repeat=2))
        f = canonical(rng.sample(uf, rng.randint(1,len(uf))))
        g = canonical(rng.sample(uf, rng.randint(1,len(uf))))
        assert anchored(tensor(f,g)) == anchored(f)+anchored(g)
        anchored_count += 1
    stats['anchored_product_direct_checks'] = anchored_count
    multiple_count = 0
    for k in range(150):
        factors = [rng.choice(bsmall) for _ in range(3)]
        combined = tensor(tensor(factors[0],factors[1]),factors[2])
        expected_a = sum(anchored(f) for f in factors)
        assert ndim(combined) == max(max(ndim(f) for f in factors), expected_a)
        assert anchored(combined) == expected_a
        multiple_count += 1
    stats['three_factor_direct_checks'] = multiple_count
    # Explicit repeated-class examples, including d=0, a=0, and both a=d-1,d.
    power_records = []
    for d in range(3):
        for fixed in range(2):
            for r in range(1,5):
                # d=2 with a dummy would produce up to 81 domain points;
                # use up to two factors there and four in the smaller cases.
                if d == 2 and (r > 3 or (fixed and r > 2)):
                    continue
                h = cube(d, fixed)
                combined = h
                for _ in range(r-1):
                    combined = tensor(combined,h)
                value = ndim(combined)
                assert value == max(d,r*anchored(h))
                assert anchored(combined) == r*anchored(h)
                power_records.append(dict(d=d,fixed=fixed,r=r,result=value))
    stats['tensor_power_examples'] = power_records
    print('anchored products and several factors passed', flush=True)
    stats['counterexamples'] = {
        'sum_minus_one_lower_bound_false': dict(d=2, e=2, actual=check_pair(cube(2,0), cube(2,0))[-1]),
        'additivity_false': dict(d=1, e=1, actual=check_pair(cube(1,0), cube(1,0))[-1]),
        'dimensions_alone_do_not_determine_answer': [check_pair(cube(2,s),cube(2,t))[-1]
                                                    for s,t in [(0,0),(0,1),(1,1)]],
        'variable_anchor_can_preserve_dimension': dict(rows=[[0,0],[0,1],[1,0]], dimension=1, anchored=1),
    }
    variable_anchor = canonical([(0,0),(0,1),(1,0)])
    assert ndim(variable_anchor) == anchored(variable_anchor) == 1
    assert all(len({r[i] for r in variable_anchor}) == 2 for i in range(2))
    # Empty domains are excluded by the theorem; record their actual failure mode.
    assert ndim(tensor(((),), cube(2,0))) == 0
    stats['empty_domain_nonempty_other_dimension_2_product_dimension'] = 0
    stats['cache'] = str(ndim.cache_info())
    stats['elapsed_seconds'] = round(time.monotonic()-start,3)
    stats['status'] = 'all assertions passed'
    with open(args.output, 'w') as out:
        json.dump(stats, out, indent=2)
        out.write('\n')
    print(json.dumps({k:v for k,v in stats.items() if not isinstance(v,list)}, indent=2))


if __name__ == '__main__':
    main()
