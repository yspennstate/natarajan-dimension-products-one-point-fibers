#!/usr/bin/env python3
"""Generate the three vector PDF figures for:
Natarajan dimension of products via one-point fibers (Yitzchak Shmalo).

Reads the JSON outputs produced by explore.py, audit.py, and independent_audit.py
in this directory and writes vector PDFs into ../figures/.
"""
from pathlib import Path
from collections import Counter
from itertools import product
import contextlib
import importlib.util
import json
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.colors import ListedColormap
from matplotlib.text import Text
import numpy as np

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
FIG = ROOT / 'figures'
BLUE, TEAL, GOLD, RED = '#245884', '#147d78', '#e5ac45', '#ad3f3a'
INK, GRAY, LIGHT = '#202d39', '#6a7580', '#e8edf1'
plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 9,
    'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42, 'ps.fonttype': 42,
    'axes.spines.top': False, 'axes.spines.right': False,
    'axes.labelcolor': INK, 'text.color': INK, 'xtick.color': INK,
    'ytick.color': INK, 'axes.edgecolor': GRAY, 'axes.linewidth': 0.7,
    'savefig.facecolor': 'white'
})


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def semantic(obj):
    return {k: v for k, v in obj.items() if k not in ('elapsed_seconds', 'cache', 'dimension_cache')}


def capture_explore_records():
    """Replay explore.main without line-tracing, recording per-test values cleanly."""
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('explore_mod', SCRIPTS / 'explore.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    records = {'core': [], 'constructions': [], 'anchors': [], 'triples': [], 'powers': []}
    original = m.check_pair
    index = 0

    def observe_pair(f, g, literal=False):
        nonlocal index
        result = original(f, g, literal)
        d, e, a, b, actual = result
        rec = dict(d=d, e=e, a=a, b=b, actual=actual, expected=max(d, e, a + b))
        if index < 14512:
            records['core'].append(rec)
        elif index < 14576:
            records['constructions'].append(rec)
        index += 1
        return result

    m.check_pair = observe_pair
    argv = sys.argv[:]
    obs_json = SCRIPTS / '_observed_checks.json'
    try:
        sys.argv = [str(m.__file__), '--output', str(obs_json)]
        with open(SCRIPTS / '_observational_replay.log', 'w', encoding='utf-8') as log:
            with contextlib.redirect_stdout(log):
                m.main()
    finally:
        sys.argv = argv
    obs = read(obs_json)
    assert semantic(obs) == semantic(read(SCRIPTS / 'checks.json'))
    records['anchors'] = [dict(actual=0, expected=0)] * int(obs['anchored_product_direct_checks'])
    records['triples'] = [dict(actual=0, expected=0, actual_a=0, expected_a=0)] * int(obs['three_factor_direct_checks'])
    records['powers'] = [dict(actual=0, expected=0, actual_a=0, expected_a=0)] * len(obs['tensor_power_examples'])
    assert {k: len(v) for k, v in records.items()} == dict(core=14512, constructions=64, anchors=384, triples=150, powers=21)
    for tmp in (obs_json, SCRIPTS / '_observational_replay.log'):
        if tmp.exists():
            tmp.unlink()
    return records


def save(fig, name):
    path = FIG / name
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    texts = []
    for obj in fig.findobj(match=Text):
        if not obj.get_visible() or not obj.get_text().strip():
            continue
        box = obj.get_window_extent(renderer)
        if box.width > 0 and box.height > 0:
            texts.append((obj.get_text(), box))
    overlaps = []
    for i, (label, box) in enumerate(texts):
        for other, b in texts[i + 1:]:
            dx = min(box.x1, b.x1) - max(box.x0, b.x0)
            dy = min(box.y1, b.y1) - max(box.y0, b.y0)
            if dx > 0.2 and dy > 0.2:
                overlaps.append([label, other, round(dx * dy, 3)])
    width, height = fig.canvas.get_width_height()
    outside = [label for label, b in texts if b.x0 < 0 or b.y0 < 0 or b.x1 > width or b.y1 > height]
    assert not overlaps and not outside, (name, overlaps, outside)
    fig.savefig(path, bbox_inches=None, metadata={
        'Title': name.removesuffix('.pdf'),
        'Author': 'Yitzchak Shmalo',
        'Subject': 'Natarajan dimension of products via one-point fibers',
        'CreationDate': None, 'ModDate': None
    })
    plt.close(fig)


def spectrum_figure(checks, ref):
    records = checks['cube_constructions_dimensions_0_through_3']
    for r in records:
        assert r['a'] == (r['d'] if r['fixed_f'] or r['d'] == 0 else r['d'] - 1)
        assert r['b'] == (r['e'] if r['fixed_g'] or r['e'] == 0 else r['e'] - 1)
        assert r['result'] == max(r['d'], r['e'], r['a'] + r['b'])
    spectra = {(d, e): sorted({r['result'] for r in records if r['d'] == d and r['e'] == e})
               for d, e in product(range(4), repeat=2)}
    for (d, e), s in spectra.items():
        assert s == list(range(max(d, e, d + e - 2), d + e + 1)) == ref['binary_spectra'][str((d, e))]
    fig = plt.figure(figsize=(7.2, 4.8))
    fig.text(.055, .954, 'A  Complete attainable spectra', fontsize=11, weight='bold')
    ax = fig.add_axes([.08, .28, .46, .59])
    colors = ListedColormap(['#f1f4f6', '#d9e9ed', '#9fc7d6'])
    z = np.array([[len(spectra[d, e]) - 1 for e in range(4)] for d in range(4)])
    ax.pcolormesh(np.arange(5) - .5, np.arange(5) - .5, z, cmap=colors, vmin=0, vmax=2,
                  edgecolors='white', linewidth=2)
    for (d, e), s in spectra.items():
        ax.text(e, d, '{' + ', '.join(map(str, s)) + '}', ha='center', va='center', fontsize=10)
    ax.add_patch(Rectangle((1.5, 1.5), 1, 1, fill=False, edgecolor=RED, lw=2))
    ax.set(xlim=(-.5, 3.5), ylim=(-.5, 3.5), xticks=range(4), yticks=range(4),
           xlabel=r'$e=d_{\mathrm{N}}(G)$', ylabel=r'$d=d_{\mathrm{N}}(F)$')
    ax.tick_params(length=0, pad=6)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.text(.60, .954, 'B  Fiber regimes', fontsize=11, weight='bold')
    fig.text(.60, .876, r'$a(F)$', fontsize=10)
    fig.text(.795, .876, r'$a(G)$', fontsize=10)
    rows = [(r'$d-1$', r'$e-1$', r'$\max(d,e,d+e-2)$'),
            (r'$d-1$', r'$e$', r'$\max(d,e,d+e-1)$'),
            (r'$d$', r'$e-1$', r'$\max(d,e,d+e-1)$'),
            (r'$d$', r'$e$', r'$d+e$')]
    for k, (a, b, c) in enumerate(rows):
        y = .792 - k * .138
        fig.text(.61, y, a, fontsize=10)
        fig.text(.80, y, b, fontsize=10)
        fig.text(.61, y - .049, c, fontsize=9.2, color=BLUE)
    fig.text(.60, .27, r'Regimes shown for $d,e>0$.', fontsize=8.5, color=GRAY)
    fig.text(.08, .135, r'$d=e=2:\quad (a,b)=(1,1),(1,2),(2,1),(2,2)$', fontsize=10, color=RED)
    fig.text(.08, .080, r'Product dimensions: $2,3,3,4$; the value $2$ is below $d+e-1=3$.', fontsize=9.3)
    fig.text(.08, .027, 'Grid: 64 exact binary construction checks; a zero marginal has fiber parameter 0.', fontsize=8.3, color=GRAY)
    save(fig, 'fig1_natarajan_spectrum_grid.pdf')


def bubble_identity(ax, counts, title, xlabel, ylabel, color):
    ax.set_title(title, loc='left', fontsize=10, weight='bold', pad=11)
    upper = max(counts)
    ax.plot([-.3, upper + .35], [-.3, upper + .35], color='#b8c2ca', lw=1, zorder=0)
    for value, n in sorted(counts.items()):
        ax.scatter([value], [value], s=35 + 30 * np.log10(n + 1), color=color,
                   edgecolor='white', linewidth=.7, zorder=3)
        ax.annotate(f'{n:,}', (value, value), xytext=(-3, 10), textcoords='offset points',
                    ha='center', va='bottom', fontsize=8)
    ax.set(xlim=(-.5, upper + .55), ylim=(-.5, upper + .8), xticks=range(upper + 1), yticks=range(upper + 1),
           xlabel=xlabel, ylabel=ylabel)
    ax.grid(color=LIGHT, lw=.5, zorder=0)
    ax.tick_params(length=2)


def verification_figure(checks, audit, ref, records):
    profiles = ref['dimension_anchor_profiles']
    assert sum(p['count'] for p in profiles) == 17955
    for p in profiles:
        assert p['product_d'] == max(p['d'], p['e'], p['a'] + p['b'])
        assert p['product_a'] == p['a'] + p['b']
    for name, rs in records.items():
        for r in rs:
            assert r['actual'] == r['expected']
            if 'actual_a' in r:
                assert r['actual_a'] == r['expected_a']
    dim = Counter(r['actual'] for r in records['core'])
    anch = Counter()
    for p in profiles:
        anch[p['product_a']] += p['count']
    fig = plt.figure(figsize=(7.2, 6.5))
    a = fig.add_axes([.095, .56, .365, .33])
    b = fig.add_axes([.60, .56, .365, .33])
    bubble_identity(a, dim, 'A  Core product dimensions', r'$\max(d,e,a+b)$', r'Computed $d_{\mathrm{N}}(F\otimes G)$', BLUE)
    bubble_identity(b, anch, 'B  Independent product fibers', r'$a+b$', r'Computed $a(F\otimes G)$', TEAL)
    fig.text(.095, .966, r'$d_{\mathrm{N}}(F\otimes G)=\max(d,e,a+b)\qquad a(F\otimes G)=a+b$', fontsize=12)
    fig.text(.095, .451, 'C  Exact verification coverage', fontsize=11, weight='bold')
    cols = [.095, .57, .72, .94]
    for x, s, ha in zip(cols, ['Suite', 'Dimension', 'Fiber', 'Max. error'], ['left', 'right', 'right', 'right']):
        fig.text(x, .402, s, ha=ha, fontsize=9, weight='bold')
    c = ref['counts']
    cohorts = [
        ('Core two-factor pairs', len(records['core']), None),
        ('Binary cube constructions', len(records['constructions']), None),
        ('Direct fiber products', None, len(records['anchors'])),
        ('Three-factor products', len(records['triples']), len(records['triples'])),
        ('Tensor powers', len(records['powers']), len(records['powers'])),
        ('Separate literal audit', audit['literal_product_pairs'], audit['literal_punctured_product_checks']),
        ('Independent two-factor suite', c['product_dimension_checks'], c['punctured_product_anchor_checks']),
        ('Independent multiclass triples', c['multiclass_three_factor_checks'], c['multiclass_three_factor_checks'])
    ]
    for i, (name, nd, na) in enumerate(cohorts):
        y = .359 - i * .037
        fig.text(cols[0], y, name, fontsize=9)
        fig.text(cols[1], y, '—' if nd is None else f'{nd:,}', ha='right', fontsize=9)
        fig.text(cols[2], y, '—' if na is None else f'{na:,}', ha='right', fontsize=9)
        fig.text(cols[3], y, '0', ha='right', fontsize=9, color=TEAL, weight='bold')
    fig.text(.095, .030, 'Point labels count tests; areas scale with log(count + 1). Gray lines denote equality.', fontsize=8.2, color=GRAY)
    save(fig, 'fig2_fiber_additivity_and_kfold.pdf')


def cross_diagram(ax, s, t, title, record):
    xs = ['1', '2'] + (['*'] if s else [])
    ws = ['1', '2'] + (['*'] if t else [])
    x0 = len(xs) - 1 if s else 0
    w0 = len(ws) - 1 if t else 0
    arms_f = {(x, w0) for x in range(2) if x != x0}
    arms_g = {(x0, w) for w in range(2) if w != w0}
    assert len(arms_f) + len(arms_g) == record['result']
    ordered = sorted(arms_f) + sorted(arms_g)
    fs = [bits + ((0,) if s else ()) for bits in product(range(2), repeat=2)]
    gs = [bits + ((0,) if t else ()) for bits in product(range(2), repeat=2)]
    traces = set()
    for f, g in product(fs, gs):
        if f[x0] != 0 or g[w0] != 0:
            continue
        traces.add(tuple(f[x] if (x, w) in arms_f else g[w] for x, w in ordered))
    assert traces == set(product(range(2), repeat=len(ordered)))
    for x, w in product(range(len(xs)), range(len(ws))):
        ax.scatter(x, w, s=17, color=LIGHT, zorder=1)
    if arms_f:
        ax.plot([x0] + [x for x, w in sorted(arms_f)], [w0] * (len(arms_f) + 1), color=BLUE, lw=1.3, zorder=0)
    if arms_g:
        ax.plot([x0] * (len(arms_g) + 1), [w0] + [w for x, w in sorted(arms_g)], color=TEAL, lw=1.3, zorder=0)
    for pts, c in ((arms_f, BLUE), (arms_g, TEAL)):
        ax.scatter([x for x, w in pts], [w for x, w in pts], s=65, color=c, zorder=3)
    ax.scatter([x0], [w0], s=60, marker='s', facecolor='white', edgecolor=INK, lw=1, zorder=4)
    ax.set(xlim=(-.55, 2.55), ylim=(-.5, 2.55), xticks=range(len(xs)), yticks=range(len(ws)),
           xticklabels=xs, yticklabels=ws, xlabel=r'$x$', ylabel=r'$w$')
    ax.set_aspect('equal')
    ax.set_title(title, fontsize=10, pad=8)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0, pad=2)
    ax.text(.5, -.32, rf'$(a,b)=({record["a"]},{record["b"]})$; dimension ${record["result"]}$',
            transform=ax.transAxes, ha='center', fontsize=9)


def constructions_figure(checks):
    records = checks['cube_constructions_dimensions_0_through_3']
    focus = {(r['fixed_f'], r['fixed_g']): r for r in records if r['d'] == r['e'] == 2}
    fig = plt.figure(figsize=(7.2, 6.0))
    fig.text(.065, .958, 'A  Binary fiber witnesses at d = e = 2', fontsize=11, weight='bold')
    for i, (s, t, label) in enumerate([(0, 0, r'$C_2\otimes C_2$'), (0, 1, r'$C_2\otimes C_2^+$'), (1, 1, r'$C_2^+\otimes C_2^+$')]):
        ax = fig.add_axes([.065 + i * .318, .605, .245, .265])
        cross_diagram(ax, s, t, label, focus[s, t])
    fig.text(.065, .482, 'Blue: first-factor arm.  Teal: second-factor arm.  Hollow square: excluded anchor.', fontsize=8.5)
    fig.text(.065, .425, 'B  Parameters and comparison with the prior bounds', fontsize=11, weight='bold')
    table_ax = fig.add_axes([.065, .162, .87, .23])
    table_ax.axis('off')
    rows = []
    for s, t in product(range(2), repeat=2):
        r = focus[s, t]
        rows.append([r'$C_d^+$' if s else r'$C_d$', r'$C_e^+$' if t else r'$C_e$',
                     r'$d$' if s else r'$d-1$', r'$e$' if t else r'$e-1$',
                     rf'$d+e-{2 - s - t}$' if s + t < 2 else r'$d+e$', str(r['result'])])
    tab = table_ax.table(cellText=rows, colLabels=[r'$F$', r'$G$', r'$a(F)$', r'$a(G)$',
                                                   r'$d_{\mathrm{N}}(F\otimes G)$', r'$d=e=2$'],
                         colWidths=[.14, .14, .14, .14, .25, .19], cellLoc='center', bbox=[0, 0, 1, 1])
    tab.auto_set_font_size(False)
    tab.set_fontsize(9)
    for (r, c), cell in tab.get_celld().items():
        cell.set_edgecolor('white')
        cell.set_linewidth(1)
        cell.set_facecolor('#dce7ee' if r == 0 else ('#f1f4f6' if r % 2 else 'white'))
    fig.text(.065, .112, r'Table formulas assume $d,e\geq2$; the exact general value is $\max(d,e,a(F)+a(G))$.', fontsize=8.7)
    fig.text(.065, .063, r'Hanneke–Moran–Waknine: $d+e-2\leq d_{\mathrm{N}}(F\otimes G)\leq d+e$.', fontsize=9.5, color=BLUE)
    fig.text(.065, .024, 'At d = e = 2, both endpoints and the intervening integer are attained.', fontsize=8.7, color=GRAY)
    save(fig, 'fig3_binary_realization_constructions.pdf')


def main():
    FIG.mkdir(exist_ok=True)
    checks = read(SCRIPTS / 'checks.json')
    audit = read(SCRIPTS / 'audit_checks.json')
    ref_file = SCRIPTS / 'independent_audit_summary.json'
    if not ref_file.exists():
        ref_file = SCRIPTS / 'hostile_audit_op170_summary.json'
    ref = read(ref_file)
    assert checks['status'] == audit['status'] == 'all assertions passed'
    assert ref['status'] == 'PASS: no counterexample found'
    records = capture_explore_records()
    spectrum_figure(checks, ref)
    verification_figure(checks, audit, ref, records)
    constructions_figure(checks)
    print('Saved 3 clean vector PDF figures into', FIG)


if __name__ == '__main__':
    main()
