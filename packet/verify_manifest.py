"""Generate or check the inventory from the bytes in the distribution."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path


MANUSCRIPTS = frozenset(("paper.tex", "short.tex", "fixed.tex", "large.tex"))
INPUT_FILES = frozenset("inputs/" + name for name in (
    "bounds.json", "containment-13x12.txt", "fixed.json", "large.json",
    "nine-widths.json", "row-transfers.tsv", "short-square.tsv", "short.json",
    "square-windows.tsv",
))
FINGERPRINTED = MANUSCRIPTS | INPUT_FILES
PACKET_FILES = FINGERPRINTED | {
    "Apache-2.0.txt", "CITATION.cff", "LICENSE", "README.ja.md", "README.md",
    "REPRODUCE.md", "VERIFY.md", "claims.json", "data.tex", "paper.pdf",
    "reproduce.py", "residues.tex", "results.json", "source-index.tex",
    "verify_manifest.py",
}


def read_json(path):
    def unique_fields(pairs):
        fields = {}
        for key, value in pairs:
            if key in fields:
                raise ValueError(f"{path.name}: duplicate JSON key {key}")
            fields[key] = value
        return fields

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)


def inventory(root):
    rows = []
    for directory, folders, files in os.walk(root):
        parent = Path(directory)
        if parent == root:
            folders[:] = [name for name in folders if name != ".git"]
            files = [name for name in files if name != ".git"]
        for name in folders + files:
            if (parent / name).is_symlink():
                raise ValueError(f"Unexpected symbolic link: {parent / name}")
        for name in files:
            path = parent / name
            if path == root / "MANIFEST.json":
                continue
            rel = path.relative_to(root).as_posix()
            if rel not in PACKET_FILES or not path.is_file():
                raise ValueError(f"Unexpected distribution file: {rel}")
            data = path.read_bytes()
            rows.append({"path": rel, "bytes": len(data),
                         "sha256": hashlib.sha256(data).hexdigest()})
    return {"files": sorted(rows, key=lambda row: row["path"])}


def valid_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def check_inventory(manifest):
    if not isinstance(manifest, dict) or manifest.keys() != {"files"}:
        raise ValueError("Invalid inventory fields")
    rows = manifest["files"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("Inventory files must be a nonempty list")
    seen = {}
    for row in rows:
        if not isinstance(row, dict) or row.keys() != {"path", "bytes", "sha256"}:
            raise ValueError("Invalid inventory row")
        name = row["path"]
        if not isinstance(name, str) or name not in PACKET_FILES:
            raise ValueError(f"Unexpected inventory path: {name!r}")
        if name in seen:
            raise ValueError(f"Duplicate inventory path: {name}")
        if type(row["bytes"]) is not int or row["bytes"] < 0 or not valid_digest(row["sha256"]):
            raise ValueError(f"Invalid length or SHA-256: {name}")
        seen[name] = row
    missing = PACKET_FILES - seen.keys()
    if missing:
        raise ValueError(f"Missing distribution files: {', '.join(sorted(missing))}")
    return seen


def check_fingerprints(root, observed):
    results = read_json(root / "results.json")
    table = results["section_inputs_sha256"]
    if not isinstance(table, dict) or not table:
        raise ValueError("Section input fingerprints must be a nonempty object")
    for name, value in table.items():
        if name not in FINGERPRINTED or not valid_digest(value):
            raise ValueError(f"Invalid section input fingerprint: {name}")
    if table.keys() != FINGERPRINTED:
        raise ValueError("Missing section input fingerprint")
    for name, value in table.items():
        if value != observed[name]["sha256"]:
            raise ValueError(f"Section input SHA-256 differs: {name}")


def check_witnesses(root, paths):
    ledger = read_json(root / "claims.json")
    sources = ledger["sources"]
    if not isinstance(sources, list) or len(sources) < 15:
        raise ValueError("Missing witness entries in claims.json")
    for entry in (14, 15):
        row = sources[entry - 1]
        witness = row["witness"]
        if witness["path"] not in paths or witness["path"] != "inputs/containment-13x12.txt":
            raise ValueError(f"Unexpected witness path at entry {entry}")
        data = (root / witness["path"]).read_bytes()
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if type(row["entry"]) is not int or type(witness["bytes"]) is not int or (
                row["entry"], len(data), hashlib.sha256(data).hexdigest(), blob) != (
                entry, witness["bytes"], witness["sha256"], witness["object"]):
            raise ValueError(f"Witness mismatch at entry {entry}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="generate the inventory")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    path = root / "MANIFEST.json"
    expected = inventory(root)
    observed = check_inventory(expected)
    check_fingerprints(root, observed)
    check_witnesses(root, observed)
    encoded = (json.dumps(expected, indent=2, ensure_ascii=False) + "\n").encode()
    if args.write:
        path.write_bytes(encoded)
    else:
        check_inventory(read_json(path))
        if path.read_bytes() != encoded:
            raise ValueError("MANIFEST.json differs from the inventory of distribution files")
    print(f"{len(observed)} files {'listed' if args.write else 'verified'}, witnesses 14 and 15 checked")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(str(error))
