#!/usr/bin/env python3
"""Independent literal audit. Does not import explore.py or its dimension code."""
from itertools import combinations, product
import json


def dimension(table):
    if not table:
        return -1
    n = len(table[0])
    for size in range(min(n, len(table).bit_length()-1), 0, -1):
        for coordinates in combinations(range(n), size):
            patterns = set(tuple(row[c] for c in coordinates) for row in table)
            labels = [set(row[j] for row in patterns) for j in range(size)]
            for pairs in product(*(list(combinations(sorted(s),2)) for s in labels)):
                required = set(product(*pairs))
                if required <= patterns:
                    return size
    return 0


def one_point(table):
    return max(dimension(list(set(row[:c]+row[c+1:] for row in table if row[c] == y)))
               for c in range(len(table[0])) for y in set(row[c] for row in table))


def classes(n):
    rows = list(product([0,1], repeat=n))
    return [tuple(row for i,row in enumerate(rows) if mask & (1<<i))
            for mask in range(1,1<<len(rows))]


def multiply(f,g):
    return tuple(tuple((u,v) for u in fr for v in gr) for fr in f for gr in g)


def main():
    small = classes(1)+classes(2)
    count = 0
    for f in small:
        for g in small:
            h = multiply(f,g)
            a,b = one_point(f),one_point(g)
            actual = dimension(h)
            assert actual == max(dimension(f),dimension(g),a+b)
            assert one_point(h) == a+b
            count += 1
    explicit = []
    full = tuple(product([0,1],repeat=2))
    plus = tuple(row+(0,) for row in full)
    for f,g in [(full,full),(full,plus),(plus,plus)]:
        value = dimension(multiply(f,g))
        explicit.append(value)
    assert explicit == [2,3,4]
    # Regression against the erroneous pre-projection intersection method.
    regression = ((0,0),(0,1))
    assert dimension(multiply(regression,regression)) == 2
    # An edge whose two labels differ in both output coordinates.
    assert dimension(multiply(((0,),(1,)),((0,),(1,)))) == 1
    assert dimension(multiply(((),),full)) == 0
    result = dict(status='all assertions passed', literal_product_pairs=count,
                  literal_punctured_product_checks=count,
                  marginal_dimensions_2_and_2_spectrum=explicit,
                  projection_before_intersection_regression=2,
                  simultaneous_output_variation_singleton=1,
                  empty_domain_product=0,
                  method='literal coordinate-subset, label-pair, and binary-choice enumeration; no explore.py imports')
    with open('audit_checks.json','w') as f:
        json.dump(result,f,indent=2)
        f.write('\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
