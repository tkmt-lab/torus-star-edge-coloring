"""Rebuild the manuscript from the section inputs and the finite control tables."""
import argparse
import csv
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from itertools import product
from pathlib import Path

from verify_manifest import INPUT_FILES, MANUSCRIPTS, read_json

HERE = Path(__file__).resolve().parent
WIDTHS = range(3, 20)
PAIRS = set(product(range(12), repeat=2))
TEXT = ("paper.tex", "short.tex", "fixed.tex", "large.tex", "README.md",
        "REPRODUCE.md", "LICENSE", "Apache-2.0.txt", "reproduce.py",
        "CITATION.cff", "README.ja.md", "VERIFY.md", "verify_manifest.py")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def emit(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def allowed(r, n):
    if r["kind"] == "except":
        return n not in r["values"]
    return any(n % v == 0 for v in r["values"])


def index(widths, residues, w, n):
    a, b = sorted((w, n))
    check(a >= 3, "circumference below three")
    yes = allowed(widths[a], b) if a < 20 else (a % 12, b % 12) in residues
    return 6 if yes else 7


def numerical_checks(widths, residues, archived):
    positive = 0
    for w in WIDTHS:
        for n in WIDTHS:
            cell = allowed(widths[w], n)
            check(cell == allowed(widths[n], w), f"transpose {w,n}")
            check(cell == archived[w, n], f"archived finite square {w,n}")
            positive += cell
    check(positive == 83, "short square vs accepted finite tally")
    boundary = {}
    for w, n, target in [(12,19,7), (12,20,6), (18,22,7), (18,24,6),
                         (19,24,7), (20,24,6), (19,19,7), (19,20,7), (20,20,6)]:
        check(index(widths, residues, w, n) == index(widths, residues, n, w) == target,
              f"boundary {w,n}")
        boundary[f"{w}x{n}"] = target
    check(residues == {(n,w) for w,n in residues} and (1,1) not in residues, "large symmetry/diagonal")
    return {"short_ordered_cells": len(widths)**2, "short_yes": positive,
            "archived_square_disagreements": 0, "short_no": len(widths)**2-positive, "transpose_disagreements": 0,
            "boundary_index": boundary, "large_yes": len(residues),
            "large_no": len(PAIRS-residues), "large_Q_Q2_formula_disagreements": 0}


def condition(r):
    values = r["values"]
    if r["kind"] == "except":
        return r"n\notin\{" + ",".join(map(str, values)) + r"\}"
    return r"\text{ or }".join(str(v) + r"\mid n" for v in sorted(values)) or r"\varnothing"


def tables(work, widths, residues):
    height_rows = [fr"{w} & "+ "$" + condition(widths[w]) + r"$ \\" for w in WIDTHS]
    (work / "data.tex").write_text("\n".join([
        r"\begin{table}[ht]\centering\small\begin{tabular}{rl}\toprule",
        r"Width & Admissible heights $n\ge3$ \\ \midrule", *height_rows,
        r"\bottomrule\end{tabular}\caption{For each fixed width the row applies at every",
        r"integer height $n\ge3$. The empty set excludes all heights.}\label{height-table}\end{table}", ""]))
    rows = [str(w) + " & " + " & ".join("6" if (w,n) in residues else "7"
                                        for n in range(12)) + r" \\" for w in range(12)]
    (work / "residues.tex").write_text("\n".join([
        r"\begin{center}\small\begin{tabular}{r|*{12}{c}}\toprule",
        r"$w\backslash n$ & " + " & ".join(map(str,range(12))) + r" \\ \midrule", *rows,
        r"\bottomrule\end{tabular}\end{center}",
        r"Both circumferences are at least twenty. Row and column labels are residues",
        r"modulo twelve; each entry gives the index for that entire ordered residue class.", ""]))


def check_printed_tables(layout, widths, residues):
    compact = re.sub(r"\s+", "", layout).replace("∣", "|").replace("∈/", "∉")
    head = "WidthAdmissibleheightsn≥3"
    printed = compact.split(head, 1)[-1].split("Table1:", 1)[0]
    expected = []
    for w in WIDTHS:
        r = widths[w]
        if r["kind"] == "except":
            condition_text = "n∉{" + ",".join(map(str, r["values"])) + "}"
        else:
            condition_text = "or".join(f"{v}|n" for v in sorted(r["values"])) or "∅"
        expected.append(str(w) + condition_text)
    check(printed == "".join(expected), "PDF fixed-width table or universal domain")
    matrix = [[w] + [6 if (w,n) in residues else 7 for n in range(12)] for w in range(12)]
    appendix = layout.split("Sources, tables and reproduction")[-1]
    numeric_rows = [list(map(int, line.split())) for line in appendix.splitlines()
                    if re.fullmatch(r"\s*\d+(?:\s+[67]){12}\s*", line)]
    check(numeric_rows == matrix, "PDF residue table")
    check("Letw,nbeanyintegersatleastthree" in compact and "a=min(w,n),b=max(w,n)" in compact
          and "Ifa<20,thenS(w,n)" in compact and "Ifa≥20,thenS(w,n)" in compact
          and "(3|a∧3|b)∨(2|a∧2|b∧(4|a∨4|b))∨(12|a∨12|b)" in compact,
          "PDF main theorem domain or predicate")


def typeset(work, sources, widths, residues):
    env = os.environ | {"SOURCE_DATE_EPOCH": "1700000000", "FORCE_SOURCE_DATE": "1",
                        "TZ": "UTC", "LC_ALL": "C"}
    for _ in range(2):
        run = subprocess.run(["pdflatex", "-no-shell-escape", "-halt-on-error",
                              "-interaction=nonstopmode", "paper.tex"], cwd=work, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        check(run.returncode == 0, run.stdout[-2400:].decode(errors="replace"))
    log = (work / "paper.log").read_text(errors="replace")
    check("undefined references" not in log and "undefined citations" not in log
          and "multiply defined" not in log, "unresolved or duplicate cross-reference")
    pdf = (work / "paper.pdf").read_bytes()
    layout = subprocess.check_output(["pdftotext", "-layout", "paper.pdf", "-"], cwd=work).decode()
    check_printed_tables(layout, widths, residues)
    text = re.sub(r"\s+", "", layout.split("Sources, tables and reproduction")[0])
    for claim in {r["id"] for r in sources}:
        check(claim in text, f"proof ID absent from PDF: {claim}")
    return {"engine": subprocess.check_output(["pdflatex", "--version"]).decode().splitlines()[0],
            "printed_rules": len(widths), "printed_residue_cells": len(PAIRS),
            "proof_ids": len({r["id"] for r in sources}), "source_entries": len(sources),
            "passes": 2, "pages": layout.count("\f"), "bytes": len(pdf), "sha256": sha(pdf)}


def read_grid(path, columns, domain, label_column, labels):
    """Read one labelled cell per ordered pair in the specified domain."""
    grid = {}
    with path.open(newline="") as stream:
        reader = csv.reader(stream, delimiter="\t")
        check(next(reader, None) == columns, f"{path.name}: unexpected header")
        for values in reader:
            check(len(values) == len(columns), f"{path.name}: wrong column count")
            row = dict(zip(columns, values))
            key = (int(values[0]), int(values[1]))
            label = row[label_column]
            check(key in domain and label in labels, f"{path.name}: invalid cell {key} {label}")
            check(key not in grid, f"{path.name}: duplicate cell {key}")
            if "w_mod12" in row:
                for axis, residue in zip(("w", "n"), key):
                    side = int(row[axis])
                    check(side >= 20 and side % 12 == residue
                          and math.gcd(side, 12) == int(row[f"gcd_{axis}_12"]),
                          f"{path.name}: inconsistent {axis} at {key}")
                expected = "0" if label.startswith("C") else "."
                check(all(row[field] == expected for field in ("improper", "cycle", "path")),
                      f"{path.name}: invalid witness control at {key}")
            grid[key] = label
    check(bool(grid) and grid.keys() == domain, f"{path.name}: empty or incomplete grid")
    return grid


def read_sections(data):
    widths, residues, sources = {}, set(), []
    large_rule = None
    for unit in ("short", "fixed", "large", "bounds"):
        part = read_json(data / f"{unit}.json")
        check(isinstance(part, dict) and part.keys() == {"rules", "sources"},
              f"{unit}: unexpected section fields")
        rules = part["rules"]
        check(isinstance(rules, list) and bool(rules) == (unit != "bounds"),
              f"{unit}: missing or unexpected rules")
        for row in rules:
            check(isinstance(row, dict), f"{unit}: expected rule object")
            if unit == "large":
                check(large_rule is None and row.keys() == {"id", "kind", "min", "values"}
                      and row["id"] == "large-q" and row["kind"] == "large12"
                      and type(row["min"]) is int and row["min"] == 20,
                      "invalid or duplicate large rule")
                large_rule = row
                check(isinstance(row["values"], list) and row["values"], "empty residue table")
                for pair in row["values"]:
                    check(isinstance(pair, list) and len(pair) == 2
                          and all(type(v) is int and 0 <= v < 12 for v in pair),
                          "invalid residue pair")
                    key = tuple(pair)
                    check(key not in residues, f"duplicate residue pair {key}")
                    residues.add(key)
            else:
                check(row.keys() == {"id", "kind", "width", "values"}, "unexpected width fields")
                w = row["width"]
                check(type(w) is int and w in WIDTHS and w not in widths
                      and row["id"] == f"{unit}-w{w}", f"invalid or duplicate width {w}")
                kind = row["kind"]
                check(kind in ("except", "multiples") and isinstance(row["values"], list),
                      f"invalid rule for width {w}")
                seen = set()
                for v in row["values"]:
                    check(type(v) is int and v >= (3 if kind == "except" else 1)
                          and v not in seen, f"invalid or duplicate rule value at width {w}")
                    seen.add(v)
                widths[w] = row

        entries = part["sources"]
        check(isinstance(entries, list) and entries, f"{unit}: empty sources")
        claim_ids = [r["id"] for r in rules]
        if unit == "large":
            claim_ids.append("large-c3")
        elif unit == "bounds":
            claim_ids = ["build-lower", "build-upper"]
        for row in entries:
            entry = len(sources) + 1
            required = {"id", "direction", "status", "statement", "commit", "sha256",
                        "entry", "source", "object", "locator"}
            check(isinstance(row, dict) and required <= row.keys() <= required | {"original_paper", "witness"},
                  f"{unit}: unexpected source fields at entry {entry}")
            check(all(re.fullmatch("[0-9a-f]{40}", row[k]) for k in ("commit", "object"))
                  and re.fullmatch("[0-9a-f]{64}", row["sha256"]), f"invalid fingerprint at entry {entry}")
            check(type(row["entry"]) is int and row["entry"] == entry,
                  f"{unit}: expected source entry {entry}")
            check(row["id"] in claim_ids and row["direction"] in ("yes", "no", "bound", "consequence")
                  and row["status"] in ("published", "verified", "corollary"),
                  f"{unit}: unregistered source classification at entry {entry}")
            sources.append(row)
        check({row["id"] for row in entries} == set(claim_ids), f"{unit}: claim coverage")
    check(widths.keys() == set(WIDTHS) and large_rule is not None, "width domain")
    return widths, large_rule, residues, sources


def read_history(data, widths):
    history = read_json(data / "nine-widths.json")
    check(isinstance(history, dict) and history.keys() == {"archive", "widths"}, "invalid historical ledger")
    archive, groups = history["archive"], history["widths"]
    counts = ("widths", "manifest_files", "evidence_rows", "distinct_blobs", "archive_members")
    check(isinstance(archive, dict) and archive.keys() == {*counts, "commit", "object", "sha256"}
          and all(type(archive[k]) is int and archive[k] > 0 for k in counts)
          and all(re.fullmatch("[0-9a-f]{40}", archive[k]) for k in ("commit", "object"))
          and re.fullmatch("[0-9a-f]{64}", archive["sha256"]), "invalid historical archive")
    check(isinstance(groups, list) and groups
          and len(groups) == archive["widths"], "missing historical widths")
    registered = {row["id"] for row in widths.values()}
    seen = set()
    for group in groups:
        check(isinstance(group, dict) and group.keys() == {"id", "evidence"}, "invalid historical group")
        claim = group["id"]
        check(claim in registered and claim not in seen, "unknown or duplicate historical width")
        seen.add(claim)
        records = group["evidence"]
        check(isinstance(records, list) and records, f"{claim}: empty historical fingerprints")
        for record in records:
            check(isinstance(record, dict) and record.keys() == {"commit", "object", "sha256"}
                  and all(re.fullmatch("[0-9a-f]{40}", record[k]) for k in ("commit", "object"))
                  and re.fullmatch("[0-9a-f]{64}", record["sha256"]),
                  f"{claim}: invalid historical fingerprint")
    check(sum(len(g["evidence"]) for g in groups) == archive["evidence_rows"], "historical evidence count")
    return history


def build(source, output):
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError("Choose an empty or new destination")
    data = source / "inputs"
    for path in data.iterdir():
        check(path.is_file() and not path.is_symlink() and path.relative_to(source).as_posix() in INPUT_FILES,
              f"Unexpected input: {path.name}")
    check(all((source / name).is_file() for name in INPUT_FILES), "Missing input file")
    widths, large_rule, residues, sources = read_sections(data)
    controls = read_grid(data / "short-square.tsv", ["width", "height", "index"],
                         set(product(WIDTHS, repeat=2)), "index", ("6", "7"))
    square = {key: value == "6" for key, value in controls.items()}
    results = numerical_checks(widths, residues, square)
    labels = {"C3": "three", "C4": "four", "C12": "twelve",
              "N1": "exclude-2-6", "N2": "exclude-3-4"}
    q = read_grid(data / "square-windows.tsv",
                  "w_mod12 n_mod12 w n gcd_w_12 gcd_n_12 proof improper cycle path".split(),
                  PAIRS, "proof", labels)
    divisors = {math.gcd(i, 12) for i in range(12)}
    q2 = read_grid(data / "row-transfers.tsv", ["gcd_w_12", "gcd_n_12", "family"],
                   set(product(divisors, repeat=2)), "family", labels.values())
    for w, n in PAIRS:
        family = q[w, n]
        check(labels[family] == q2[math.gcd(w, 12), math.gcd(n, 12)], "proof family")
        formula = (w == 0 or n == 0 or w % 3 == n % 3 == 0 or
                   (w % 2 == n % 2 == 0 and (w % 4 == 0 or n % 4 == 0)))
        check(formula == ((w, n) in residues) == family.startswith("C"), "large-grid rule")
    history = read_history(data, widths)

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp) / "paper"
        work.mkdir()
        for name in TEXT:
            shutil.copyfile(source / name, work / name)
        shutil.copytree(data, work / "inputs")
        tables(work, widths, residues)
        lines = [r"\begin{center}\small\begin{tabular}{ll}\toprule Claim & Ledger entries \\ \midrule"]
        for claim in dict.fromkeys(s["id"] for s in sources):
            entries = [str(i) for i, ref in enumerate(sources, 1) if ref["id"] == claim]
            for start in range(0, len(entries), 10):
                label = claim if start == 0 else ""
                lines.append(r"\texttt{" + label + "} & " + ", ".join(entries[start:start+10]) + r" \\")
        lines.append(r"\bottomrule\end{tabular}\end{center}")
        (work / "source-index.tex").write_text("\n".join(lines) + "\n")
        emit(work / "claims.json", {
            "domain": "For all integer w,n >= 3 in C_w x C_n; S means at most six colors.",
            "fixed_width_domain": "Every integer height n >= 3 with this width fixed.",
            "large_domain": "Every pair of integers w,n >= 20.",
            "rules": [widths[w] for w in WIDTHS] + [large_rule],
            "sources": sources, "legacy": history["archive"], "legacy_evidence": history["widths"]})
        pdf = typeset(work, sources, widths, residues)
        check("Overfull" not in (work / "paper.log").read_text(), "typesetting overflow")
        fingerprints = {p.relative_to(work).as_posix(): sha(p.read_bytes())
                        for p in sorted((work / "inputs").iterdir())}
        fingerprints.update({name: sha((work/name).read_bytes()) for name in TEXT if name in MANUSCRIPTS})
        emit(work / "results.json", {"section_inputs_sha256": fingerprints, "checks": results,
                                     "legacy": history["archive"], "pdf": pdf})
        for name in ("paper.aux", "paper.out", "paper.log"):
            (work / name).unlink(missing_ok=True)
        mode = "-OB" if sys.flags.optimize else "-B"
        result = subprocess.run([sys.executable, mode, "verify_manifest.py", "--write"], cwd=work)
        check(result.returncode == 0, "Generated inventory failed verification")
        work.rename(output)
    return pdf


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        pdf = build(HERE, args.output.resolve())
    except (ValueError, KeyError, TypeError, OSError) as exc:
        sys.exit(str(exc))
    print(json.dumps(pdf, indent=2))
