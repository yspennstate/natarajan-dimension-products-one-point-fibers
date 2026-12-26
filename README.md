# Natarajan dimension of products via one-point fibers

Zenodo: [doi:10.5281/zenodo.24712736](https://doi.org/10.5281/zenodo.24712736) (all versions).

**Author:** Yitzchak Shmalo (Einstein Institute of Mathematics and the Rachel and Selim Benin School of Computer Science and Engineering, The Hebrew University of Jerusalem)

## Overview

For nonempty classes $F \subseteq Y^X$ and $G \subseteq Z^W$ of total functions on nonempty domains with finite Natarajan dimensions $d = d_{\mathrm{N}}(F)$ and $e = d_{\mathrm{N}}(G)$, Hanneke, Moran, and Waknine proved the two-sided bound
$d + e - 2 \le d_{\mathrm{N}}(F \otimes G) \le d + e$.

Defining the one-point punctured fiber parameter $a(H) = \sup_{x, y} d_{\mathrm{N}}(H_{x=y}^{-x})$, this paper proves:
1. **Exact product formula:** $d_{\mathrm{N}}(F \otimes G) = \max\{d,\, e,\, a(F) + a(G)\}$.
2. **Attainable spectrum:** for any integers $d, e \ge 0$, the exact set of attainable product dimensions is $\{\max\{d,e,d+e-2\}, \dots, d+e\}$, with every value realized by finite binary classes.
3. **Fiber additivity and finite products:** $a(F \otimes G) = a(F) + a(G)$, yielding $d_{\mathrm{N}}(\bigotimes_{i=1}^r H_i) = \max\{\max_i d_{\mathrm{N}}(H_i), \sum_{i=1}^r a(H_i)\}$.

## Repository contents

- `main.tex`, [`main.pdf`](main.pdf) — manuscript source and compiled PDF.
- `figures/` — vector PDF figures (`fig1_natarajan_spectrum_grid.pdf`, `fig2_fiber_additivity_and_kfold.pdf`, `fig3_binary_realization_constructions.pdf`).
- `scripts/` — exact-arithmetic Python verification scripts (`explore.py`, `audit.py`, `independent_audit.py`), figure script (`make_figures.py`), and saved execution outputs (`*.out`).
- `SHA256SUMS`, `LICENSE` — integrity hashes and licenses (CC BY 4.0 for text/figures; MIT for scripts).

## Reproducing the checks and PDF

```bash
cd scripts
python explore.py
python audit.py
python independent_audit.py
cd ..
pdflatex main.tex && pdflatex main.tex
```
