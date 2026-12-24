"""Build data/errors.json from the Aptos framework's own Move sources.

Run with --download to fetch the sources first, or point it at a directory of
.move files you already have:

    python3 tools/extract.py --download
    python3 tools/extract.py src_move

Each error constant is a `const E<NAME>: u64 = <value>;` line, optionally with a
`///` doc comment above it. Nothing in the table is typed by hand.
"""
import json
import os
import re
import sys
import urllib.request

BASE = "https://raw.githubusercontent.com/aptos-labs/aptos-core/main/aptos-move/framework"
MODULES = [
    "aptos-framework/sources/aptos_account.move",
    "aptos-framework/sources/aptos_coin.move",
    "aptos-framework/sources/coin.move",
    "aptos-framework/sources/fungible_asset.move",
    "aptos-framework/sources/object.move",
    "aptos-framework/sources/resource_account.move",
    "aptos-framework/sources/staking_contract.move",
]
ERRORS_FILE = "move-stdlib/sources/error.move"

CONST = re.compile(r"^\s*const\s+(E[A-Z0-9_]+)\s*:\s*u64\s*=\s*(0x[0-9a-fA-F]+|\d+)\s*;")
DOC = re.compile(r"^\s*///\s?(.*)$")
MODULE = re.compile(r"^\s*module\s+[^:]+::([A-Za-z0-9_]+)\s*\{")


def parse(text):
    module = None
    errors = {}
    doc = []
    for number, line in enumerate(text.splitlines(), start=1):
        found = MODULE.match(line)
        if found:
            module = found.group(1)
            continue
        comment = DOC.match(line)
        if comment:
            doc.append(comment.group(1).strip())
            continue
        const = CONST.match(line)
        if const:
            errors[str(int(const.group(2), 0))] = {
                "name": const.group(1),
                "doc": " ".join(doc).strip(),
                "line": number,
            }
            doc = []
            continue
        if line.strip():
            doc = []
    return module, errors


def download(path, into):
    url = "%s/%s" % (BASE, path)
    with urllib.request.urlopen(url, timeout=30) as response:
        text = response.read().decode("utf-8")
    target = os.path.join(into, os.path.basename(path))
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(text)
    return text


def main():
    if len(sys.argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2

    if sys.argv[1] == "--download":
        into = "src_move"
        os.makedirs(into, exist_ok=True)
        texts = {path: download(path, into) for path in MODULES}
    else:
        into = sys.argv[1]
        texts = {}
        for path in MODULES:
            local = os.path.join(into, os.path.basename(path))
            if os.path.exists(local):
                texts[path] = open(local, encoding="utf-8").read()

    modules = {}
    for path, text in texts.items():
        module, errors = parse(text)
        if module and errors:
            modules["0x1::" + module] = {"source": os.path.basename(path), "errors": errors}

    with open("data/errors.json", "w", encoding="utf-8") as handle:
        json.dump({"source": {"repo": "aptos-labs/aptos-core", "ref": "main", "framework": "aptos-move/framework"},
                   "modules": modules}, handle, indent=1, sort_keys=True)
        handle.write("\n")

    print("%d modules, %d error constants" % (len(modules), sum(len(m["errors"]) for m in modules.values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
