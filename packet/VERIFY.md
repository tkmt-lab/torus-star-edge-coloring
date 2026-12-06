# Verify and rebuild

Start in the directory containing `paper.pdf`. Python 3.9 or later suffices for the inventory check. For byte-identical typesetting, use the Python, pdfLaTeX, fonts and Poppler versions listed in [the reproduction notes](REPRODUCE.md). Use a POSIX shell with `mktemp` and `cmp`. Run the commands in order.

```sh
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

The builder reads the four manuscript sources, the files under `inputs/`, the code and the distribution notices and instructions. It generates the three tables, ledger, PDF, finite-check results and inventory. Before writing the inventory, the builder checks the final TeX log for unresolved references and citations, duplicate labels and overfull boxes, then removes the log. Its header records the date on which the local pdfLaTeX format was built. Entry numbers 14 and 15 in the ledger use paths relative to `claims.json`; each opens the enclosed color string and identifies the archived inspection report separately. The inventory check reads the witness at both paths and checks its length, Git blob identifier and SHA-256 using standard Python.

`MANIFEST.json` lists every regular distribution file with its relative path, byte length and SHA-256, in sorted path order. The inventory excludes itself and the top-level Git metadata entry `.git`. The checker rejects extra files and verifies the SHA-256 fingerprints of the four manuscript sources and the nine files under `inputs/` against `results.json`. The builder generates the inventory after typesetting. Maintainers can regenerate it with `python3 -B verify_manifest.py --write`. Use the default command above to check a received copy against its inventory.
