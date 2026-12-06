# The star chromatic index of every product of two cycles

**Tatsuhiko Takimoto**

Version 1.0.0 — 2026-12-07. DOI: —.

A star edge-coloring is a proper edge-coloring in which every simple four-edge path and every four-cycle uses at least three colors. The [paper](packet/paper.pdf) ([LaTeX source](packet/paper.tex)) determines, for every pair of integers `w,n ≥ 3`, whether the torus `C_w □ C_n` has a star edge-coloring with six colors; every other torus needs exactly seven.

Let `a` be the shorter circumference and `b` the longer.

1. When `a < 20`, Table 1 of the paper lists all heights `b` at which six colors suffice.
2. When both circumferences are at least 20, six colors suffice exactly when both are multiples of three, or both are even with at least one divisible by four, or at least one is divisible by twelve. Every other pair needs seven colors.
3. For each integer `k ≥ 2`, the square torus `C_{12k+1} □ C_{12k+1}` needs seven colors. These squares exceed any proposed common threshold, so they are counterexamples to Conjecture 3 of [Holub, Lužar, Mihaliková, Mockovčiaková and Soták](https://arxiv.org/abs/2005.02864v2).

The proof uses the repetition and insertion lemmas and the palette bounds of Holub et al. The classification concerns simple cycles with both axes periodic. Free-ended cylinders and grids with other boundary conditions are outside its scope.

An earlier ProbXiv post gives a six-color construction at height 12 for every width `m ≥ 36`; the paper cites it and states the compatibility condition under which a posted width-13 table yields the same range. Both posted pages returned HTTP 402 on 2026-11-30, so the posted seam colors are unverified. See [`packet/README.md`](packet/README.md) for the details.

## Contents

- [`packet/`](packet/): the distributed packet, unchanged: the paper and its four manuscript sources, the input tables, the source [ledger](packet/claims.json), the [finite-check results and PDF fingerprint](packet/results.json), the builder, the inventory, [reproduction notes](packet/REPRODUCE.md) and a [Japanese README](packet/README.ja.md).

## Reproduce

The commands are in [`packet/VERIFY.md`](packet/VERIFY.md). Run them from `packet/`:

```bash
set -eu
python3 -B verify_manifest.py
work=$(mktemp -d)
python3 -B reproduce.py "$work/rebuilt"
python3 -B "$work/rebuilt/verify_manifest.py"
cmp paper.pdf "$work/rebuilt/paper.pdf"
cmp data.tex "$work/rebuilt/data.tex"
cmp residues.tex "$work/rebuilt/residues.tex"
cmp source-index.tex "$work/rebuilt/source-index.tex"
cmp claims.json "$work/rebuilt/claims.json"
cmp MANIFEST.json "$work/rebuilt/MANIFEST.json"
```

They check every packet file against `packet/MANIFEST.json`, rerun the finite checks, regenerate the tables, ledger and inventory, and rebuild the byte-identical PDF. The inventory check needs only Python 3.9 or later; the byte-identical rebuild needs the pdfTeX, fonts and Poppler versions listed in [`packet/REPRODUCE.md`](packet/REPRODUCE.md) (Debian 13).

[`.github/workflows/verify.yml`](.github/workflows/verify.yml) runs these commands in a Debian 13 container, once with `python3 -B` and once with `python3 -OB`.

## Related work

The companion paper on cylinders, [The sharp circumference threshold for six-colour star edge-colourings of cylindrical grids](https://github.com/tkmt-lab/cylinder-star-edge-coloring) (DOI [10.5281/zenodo.24754287](https://doi.org/10.5281/zenodo.24754287)), treats `C_m □ P_n` and the torus family `C_m □ C_12`.

## Authorship and AI assistance

Tatsuhiko Takimoto takes responsibility for the manuscript and its mathematical claims. AI tools contributed to the computations, proof drafts and manuscript. Claude reviewed the conclusions on the large tori and width 18. Codex prepared this edition, linked the color string to the ledger, and ran the reproduction checks.

## License

Code and CI: Apache-2.0. Manuscript, documentation and verification data: CC BY 4.0. See [LICENSE](LICENSE), [packet/LICENSE](packet/LICENSE) and the full license texts [Apache-2.0.txt](Apache-2.0.txt) and [CC-BY-4.0.txt](CC-BY-4.0.txt). The fonts embedded in the PDF (Latin Modern, GUST Font License; MSAM10 and MSBM10, SIL Open Font License 1.1) keep their respective terms. Cited third-party publications are not redistributed.

## Citation

See [CITATION.cff](CITATION.cff).
