# Reproducing the torus classification

**Evidence revision `80badf5de72f270d2cde97f3a729cbdd429be8f5`** contains the original nine-width ledger, witness and exclusion records, the short-square controls, and the two large-grid residue tables. **Manuscript revision `80c75660b2cd4107f8831629cb2a3fd34f1bc9d7`** contains the three proof sections together with the builder that first assembled the full draft. The edited manuscript in this directory uses the first revision for its scientific evidence and preserves the mathematical scopes of the second.

## From the reader inputs

Start in the directory containing this file. Python 3, pdfLaTeX and Poppler's `pdftotext` must be on the search path. Two independent executions read the input records, recompute the finite comparisons, assemble the ledger, generate the three TeX tables and typeset the four manuscript sources. Neither execution uses the enclosed PDF, generated tables, claims or results as inputs.

```sh
work=$(mktemp -d)
python3 -B reproduce.py "$work/a" &&
python3 -B reproduce.py "$work/b" &&
diff -qr "$work/a" "$work/b"
```

The four JSON files for the short widths, fixed widths, large grids and bounds contain the source entries in proof order. `inputs/short-square.tsv` is the archived finite control on the 17 by 17 short square. `square-windows.tsv` and `row-transfers.tsv` give the independent large-grid classifications on ordered residues and gcd pairs. The build pulls the latter back to all 144 residue pairs. The proofs in the text supply the passage to unbounded circumferences. The nine-width supplement identifies the original ledger and its individual records in order, including the version that gives archive-member names and checksums.

The color string for entries 14 and 15 is included under `inputs/`. Each slash separates two rows; within a row the vertical bar separates the horizontal and vertical edge colors. To open it, resolve either ledger entry's `witness.path` from the directory containing the ledger. Running the inventory checker verifies both links.

## Archival sources

The author keeps the original evidence in an archive outside this distribution, and readers can reproduce this edition using only the files and instructions above.

The cited preprint is Holub et al., *Star Edge-Coloring of Square Grids*, arXiv:2005.02864v2. Its PDF was retrieved on 2026-11-29 UTC (1,520,382 bytes, SHA-256 `44a719acc46ef3eb9df072394e26f595f6d7c96f38facfcce3778f2f38a24b40`). The page references are the printed preprint pages. [Original PDF](https://arxiv.org/pdf/2005.02864v2)

## Typesetting environment

The measured toolchain was Python 3.12.14, pdfTeX 3.141592653-2.6-1.40.26 (TeX Live 2025/dev/Debian), kpathsea 6.4.0/dev and Poppler 25.03.0. Debian package versions were `texlive-binaries 2024.20240313.70630+ds-6`, `texlive-latex-base 2024.20250309-1` and `lmodern` / `fonts-lmodern 2.005-1`. The PDF embeds Latin Modern Type 1 subsets and the AMS symbol fonts MSAM10 and MSBM10. The final typesetting pass used the following font programs.

| Family | Type 1 files |
| --- | --- |
| Latin Modern | `lmbx10.pfb`, `lmbx12.pfb`, `lmmi10.pfb`, `lmmi7.pfb`, `lmmi8.pfb`, `lmr10.pfb`, `lmr12.pfb`, `lmr17.pfb`, `lmr8.pfb`, `lmri10.pfb`, `lmsy10.pfb`, `lmsy8.pfb`, `lmtk10.pfb`, `lmtt10.pfb` |
| AMS symbols | `msam10.pfb`, `msbm10.pfb` |

Both passes run `pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode paper.tex` with `SOURCE_DATE_EPOCH=1700000000` (2023-11-14 22:13:20 UTC), `FORCE_SOURCE_DATE=1`, `TZ=UTC` and `LC_ALL=C`. The main TeX source omits variable PDF dates and trailer IDs. To typeset an existing set of generated tables, copy the seven TeX files to a fresh directory and run the same two passes there. Check `results.json` for the expected PDF length and SHA-256.

## Edition identifier

The edition identifier is `Torus-Edition: v1.0.0-height12-seam`. The PDF fingerprint in `results.json` and the checksums in `MANIFEST.json` identify the distributed files.
