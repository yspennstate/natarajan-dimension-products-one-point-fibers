#!/usr/bin/env python3
"""Independent primary hostile audit; standard library, no primary imports.

Dimension oracle: enumerate coordinate subsets; maintain bitsets of all table
rows realizing each partial binary choice. A new coordinate's two labels must
split EVERY cell into two nonempty cells. Labels and pairs vary by coordinate.
No product-specific structural restriction or claimed formula enters the oracle.
A second oracle literally enumerates projected label-pair cubes.

Run from primary_REF: python3 -u hostile_audit_op170.py > hostile_audit_op170.txt 2>&1
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations, product
import hashlib
import json
from pathlib import Path
import random
import time

SEED = 170076920261201
COUNTS = Counter()
SEEN = defaultdict(set)
PROFILES = Counter()
START = time.monotonic()


def table(rows):
    return tuple(sorted(set(map(tuple, rows))))


@lru_cache(maxsize=60000)
def dimension(rows):
    assert rows, 'only nonempty classes have an oracle convention here'
    n, h = len(rows[0]), len(rows)
    columns = []
    for c in range(n):
        masks = defaultdict(int)
        for j, row in enumerate(rows):
            masks[row[c]] |= 1 << j
        columns.append(tuple(masks.values()))

    def possible(coords, cells):
        if not coords:
            return True
        # This necessary bound follows from distinct binary patterns, not primary.
        if min(cell.bit_count() for cell in cells) < (1 << len(coords)):
            return False
        c, rest = coords[0], coords[1:]
        common = [mask for mask in columns[c] if all(mask & cell for cell in cells)]
        for left, right in combinations(common, 2):
            refined = tuple(part for cell in cells for part in (cell & left, cell & right))
            if possible(rest, refined):
                return True
        return False

    for k in range(min(n, h.bit_length()-1), 0, -1):
        for coords in combinations(range(n), k):
            if possible(coords, ((1 << h)-1,)):
                return k
    return 0


def literal_dimension(rows):
    """Slow second oracle: actual labels, all pairs, all 2^k choices."""
    n = len(rows[0])
    for k in range(min(n, len(rows).bit_length()-1), 0, -1):
        for coords in combinations(range(n), k):
            traces = {tuple(row[c] for c in coords) for row in rows}
            # Opposite corners of a realized cube must both occur in traces.
            # This enumerates every feasible label-pair witness, then checks
            # all its choices literally; it does not use bitset splitting.
            candidates = {tuple(tuple(sorted((u[j],v[j]))) for j in range(k))
                          for u,v in combinations(traces,2)
                          if all(u[j] != v[j] for j in range(k))}
            for witness in candidates:
                if all(choice in traces for choice in product(*witness)):
                    return k
    return 0


@lru_cache(maxsize=60000)
def anchor(rows):
    assert rows and rows[0]
    return max(dimension(table(row[:c]+row[c+1:] for row in rows if row[c] == label))
               for c in range(len(rows[0])) for label in {row[c] for row in rows})


def multiply(f, g):
    # Actual ordered-pair labels, including pairs differing in BOTH coordinates.
    return table(tuple((u,v) for u in fr for v in gr) for fr in f for gr in g)


def remember(rows):
    labels = {label for row in rows for label in row}
    SEEN['all_factors'].add(rows)
    if len(labels) >= 3:
        SEEN['uses_at_least_three_labels'].add(rows)
    if any(len({row[c] for row in rows}) >= 3 for c in range(len(rows[0]))):
        SEEN['at_least_three_labels_at_one_input'].add(rows)
    if any(len({row[c] for row in rows}) >= 4 for c in range(len(rows[0]))):
        SEEN['at_least_four_labels_at_one_input'].add(rows)


def check_pair(f, g, category, literal=False):
    remember(f)
    remember(g)
    d, e, a, b = dimension(f), dimension(g), anchor(f), anchor(g)
    h = multiply(f,g)
    actual, actual_a = dimension(h), anchor(h)
    expected, expected_a = max(d,e,a+b), a+b
    if actual != expected or actual_a != expected_a:
        payload = dict(F=f,G=g,d=d,e=e,a=a,b=b,actual=actual,expected=expected,
                       product_anchor=actual_a,expected_anchor=expected_a)
        Path('COUNTEREXAMPLE_primary.json').write_text(json.dumps(payload,indent=2)+'\n')
        raise AssertionError(payload)
    assert max(0,d-1) <= a <= d
    assert max(0,e-1) <= b <= e
    if literal:
        assert literal_dimension(h) == actual
        COUNTS['literal_product_oracle_comparisons'] += 1
    COUNTS[category] += 1
    COUNTS['product_dimension_checks'] += 1
    COUNTS['punctured_product_anchor_checks'] += 1
    PROFILES[(d,e,a,b,actual,actual_a)] += 1
    return actual


def all_classes(n,q):
    universe = tuple(product(range(q),repeat=n))
    for mask in range(1,1 << len(universe)):
        yield tuple(row for i,row in enumerate(universe) if mask >> i & 1)


def cube(d, extra):
    return table(bits + (0,)*max(extra,int(d==0)) for bits in product(range(2),repeat=d))


def random_class(rng,n,q,mode):
    universe = tuple(product(range(q),repeat=n))
    if mode == 0:
        rows = rng.sample(universe,rng.randint(1,min(10,len(universe))))
    elif mode == 1:
        # Dense small tables; larger domains still capped for exact enumeration.
        rows = rng.sample(universe,rng.randint(1,min(18,len(universe))))
    elif mode == 2:
        # Two-label cube with point-dependent pairs, then multiclass noise.
        choices = [rng.sample(range(q),2) for _ in range(n)]
        rows = list(product(*choices))
        rows += rng.sample(universe,rng.randint(0,min(q,len(universe))))
    elif mode == 3:
        # Correlated labels and zero/one-dimensional classes, without a fixed input.
        rows = [tuple((label+rng.randrange(q))%q for _ in range(n)) for label in range(q)]
        rows += rng.sample(universe,rng.randint(0,min(5,len(universe))))
    else:
        # A freely varying input can coexist with a planted constant anchor.
        rows = rng.sample(universe,rng.randint(1,min(12,len(universe))))
        c, value = rng.randrange(n), rng.randrange(q)
        rows = [r[:c]+(value,)+r[c+1:] for r in rows]
    return table(rows)


def validate_oracles():
    count = 0
    for n,q in ((1,3),(2,3),(1,4)):
        for rows in all_classes(n,q):
            assert dimension(rows) == literal_dimension(rows)
            count += 1
    # Unequal label pairs per input; no global pair restriction is permissible.
    nonuniform = table(product((0,1),(1,2),(0,2)))
    assert dimension(nonuniform) == literal_dimension(nonuniform) == 3
    # A known trap for algorithms that intersect before projecting.
    regression = ((0,0),(0,1))
    assert dimension(multiply(regression,regression)) == 2
    COUNTS['factor_oracle_literal_comparisons'] = count+1
    print('oracle validation:', count+1, 'factor tables; projection regression passed',flush=True)


def directed_small_dimension_attack():
    classes=[]
    for q in (3,4):
        for n in range(1,5):
            # Every evaluation is injective on this q-row class. Thus fixing
            # ANY input fixes the entire function, although all inputs vary.
            h=table(tuple((label+c)%q for c in range(n)) for label in range(q))
            assert dimension(h)==1 and anchor(h)==0
            classes.append(h)
            plus=table(row+(0,) for row in h)
            assert dimension(plus)==1 and anchor(plus)==1
            classes.append(plus)
    for f in classes:
        for g in classes:
            check_pair(f,g,'directed_dimension_one_permutation_pairs')
    for q,n in product((3,4),range(1,5)):
        f=(tuple(c%q for c in range(n)),)
        assert dimension(f)==anchor(f)==0
        for g in classes:
            check_pair(f,g,'directed_zero_dimension_pairs')
            check_pair(g,f,'directed_zero_dimension_pairs')
    # Two diagonal/coupled labels at repeated x permit synchronous bits only.
    f=table((i,) for i in range(3))
    g=table(product(range(3),repeat=2))
    h=multiply(f,g)
    pairs=(((0,0),(1,1)),((0,0),(1,1)))
    required=set(product(*pairs))
    realized=required & set(h)
    assert len(required)==4 and len(realized)==2
    assert ((0,0),(1,1)) not in set(h)
    COUNTS['explicit_coupled_repeated_input_rejection']=1
    # Repeated witness labels across distinct inputs are legitimate.
    h=table(product((0,1),repeat=3))
    assert dimension(h)==3
    COUNTS['noninjective_witness_label_maps_checked']=1
    print('directed dimensions zero/one and coupled repeated-input attack passed',flush=True)


def coupled_witness_attack():
    # Enumerate ALL witnesses for the full ternary two-input product.
    # Unlike dimension(), this loop also classifies active-index overlap.
    f = table(product(range(3),repeat=2))
    h = multiply(f,f)
    per_coord = tuple(combinations(tuple(product(range(3),repeat=2)),2))
    totals = Counter()
    examples = {}
    for k in range(1,5):
        for coords in combinations(range(4),k):
            traces = {tuple(row[c] for c in coords) for row in h}
            for pairs in product(per_coord,repeat=k):
                if not all(pattern in traces for pattern in product(*pairs)):
                    continue
                totals['realized_witnesses'] += 1
                active_f = {i for i,(u,v) in enumerate(pairs) if u[0] != v[0]}
                active_g = {i for i,(u,v) in enumerate(pairs) if u[1] != v[1]}
                overlap = active_f & active_g
                if overlap:
                    totals['with_both_output_coordinates_varying'] += 1
                if overlap and active_f != set(range(k)) and active_g != set(range(k)):
                    totals['overlap_and_both_proper'] += 1
                inputs = [divmod(c,2) for c in coords]
                assert all(inputs[i][0] != inputs[j][0] for i in active_f for j in range(k) if i != j)
                assert all(inputs[i][1] != inputs[j][1] for i in active_g for j in range(k) if i != j)
                if active_f != set(range(k)):
                    j = next(i for i in range(k) if i not in active_f)
                    y = pairs[j][0][0]
                    fib = table(r[:inputs[j][0]]+r[inputs[j][0]+1:] for r in f if r[inputs[j][0]]==y)
                    assert dimension(fib) >= len(active_f)
                if active_g != set(range(k)):
                    j = next(i for i in range(k) if i not in active_g)
                    y = pairs[j][0][1]
                    fib = table(r[:inputs[j][1]]+r[inputs[j][1]+1:] for r in f if r[inputs[j][1]]==y)
                    assert dimension(fib) >= len(active_g)
                if overlap:
                    examples.setdefault(str(k),dict(inputs=inputs,pairs=pairs))
    # A three-point witness with F-only, G-only, and coupled indices; q=4.
    f = table(product(range(4),repeat=3))
    coords = (1,3,8)  # (0,1), (1,0), (2,2)
    pairs = (((0,2),(1,2)),((2,0),(2,1)),((0,1),(3,2)))
    traces = {tuple(row[c] for c in coords) for row in multiply(f,f)}
    assert all(p in traces for p in product(*pairs))
    totals['explicit_quaternary_overlap_both_proper_witness'] = 1
    COUNTS.update(totals)
    print('coupled-witness attack:',json.dumps(dict(totals),sort_keys=True),flush=True)
    print('coupled examples:',json.dumps(examples,sort_keys=True),flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--random-pairs',type=int,default=10000)
    parser.add_argument('--skip-witness-enumeration',action='store_true')
    args = parser.parse_args()
    print('Independent hostile audit Natarajan product formula')
    print('seed:',SEED,'script_sha256:',hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    print('No primary imports. Both target quantities computed directly on every product table.',flush=True)
    validate_oracles()
    # 511 two-input ternary classes against all 7 one-input ternary classes,
    # in both orders. This includes singleton domains, d=0, d=1, a=0.
    t1,t2 = list(all_classes(1,3)),list(all_classes(2,3))
    for f in t2:
        for g in t1:
            check_pair(f,g,'exhaustive_ternary_2_by_1_both_orders')
            check_pair(g,f,'exhaustive_ternary_2_by_1_both_orders')
    q1=list(all_classes(1,4))
    for f in q1:
        for g in q1:
            check_pair(f,g,'exhaustive_quaternary_singleton_pairs',literal=True)
    print('exhaustive nonbinary product checks passed:',COUNTS['product_dimension_checks'],flush=True)
    directed_small_dimension_attack()
    rng=random.Random(SEED)
    for i in range(args.random_pairs):
        q,r=((3,3),(3,4),(4,3),(4,4))[i%4]
        n,m=rng.choice(((2,2),(2,3),(3,2),(3,3),(4,2),(2,4),(1,3),(3,1)))
        # Dense planted cubes on 3x3 are expensive; retain dense tests on <=6 inputs.
        mode_f,mode_g=(i//4)%5,(i//20)%5
        if n*m >= 8:
            if mode_f==2: mode_f=0
            if mode_g==2: mode_g=0
        f=random_class(rng,n,q,mode_f)
        g=random_class(rng,m,r,mode_g)
        check_pair(f,g,'random_q%d_q%d'%(q,r),literal=(i<200 and n*m<=4))
        if (i+1)%1000==0:
            print('random pairs passed:',i+1,'elapsed_seconds:',round(time.monotonic()-START,2),flush=True)
    spectrum={}
    for d,e in product(range(4),repeat=2):
        observed=set()
        for s,t in product(range(2),repeat=2):
            f,g=cube(d,s),cube(e,t)
            assert dimension(f)==d and dimension(g)==e
            assert anchor(f)==(d if s or d==0 else d-1)
            assert anchor(g)==(e if t or e==0 else e-1)
            observed.add(check_pair(f,g,'binary_spectrum_construction_checks'))
        expected=set(range(max(d,e,d+e-2),d+e+1))
        assert observed==expected
        spectrum[str((d,e))]=sorted(observed)
    print('binary spectra:',json.dumps(spectrum,sort_keys=True),flush=True)
    for i in range(100):
        factors=[random_class(rng,rng.choice((1,2)),rng.choice((3,4)),i%5) for _ in range(3)]
        h=multiply(multiply(factors[0],factors[1]),factors[2])
        a=sum(anchor(f) for f in factors)
        assert dimension(h)==max(max(dimension(f) for f in factors),a)
        assert anchor(h)==a
        COUNTS['multiclass_three_factor_checks']+=1
    if not args.skip_witness_enumeration:
        coupled_witness_attack()
    # Excluded hypothesis test: empty domains defeat the displayed formula.
    assert dimension(multiply(((),),cube(2,0)))==0
    COUNTS['excluded_empty_domain_failure_mode_checked']=1
    result=dict(status='PASS: no counterexample found',seed=SEED,
                counts=dict(sorted(COUNTS.items())),
                distinct_factors={k:len(v) for k,v in sorted(SEEN.items())},
                dimension_anchor_profiles=[dict(d=p[0],e=p[1],a=p[2],b=p[3],product_d=p[4],product_a=p[5],count=c)
                                           for p,c in sorted(PROFILES.items())],
                binary_spectra=spectrum,dimension_cache=str(dimension.cache_info()),
                elapsed_seconds=round(time.monotonic()-START,3))
    Path('independent_audit_summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':
    main()
