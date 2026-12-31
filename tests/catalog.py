#!/usr/bin/env python3
"""Read two downloaded official Arch sync databases without installing packages."""
from pathlib import Path
import sys
import tarfile
if len(sys.argv) != 3:
    raise SystemExit("Usage: python3 tests/catalog.py core.db extra.db")
db = {}
for repo, path in zip(("core", "extra"), sys.argv[1:]):
    pkgs = {}
    with tarfile.open(path) as catalog:
        for member in catalog:
            if member.name.endswith("/desc") and member.isfile():
                contents = catalog.extractfile(member).read().decode()
                fields = contents.split("\n\n")
                data = dict((f.split("\n", 1)[0], f.split("\n", 1)[1].split("\n", 1)[0])
                            for f in fields if "\n" in f)
                pkgs[data["%NAME%"]] = data["%VERSION%"]
    db[repo] = pkgs
root = Path(__file__).resolve().parents[1]
base = (root / "packages/desktop.candidates").read_text().splitlines()
modules = [line.split("\t") for line in (root / "packages/modules.tsv").read_text().splitlines()
           if line and not line.startswith("#")]
legacy = [line.split("\t") for line in (root / "packages/darkarc.tsv").read_text().splitlines()
          if line and not line.startswith("#")]
headers = [line.split("\t") for line in (root/"packages/virtualization-kernels.tsv").read_text().splitlines() if line and not line.startswith("#")]
missing = []
print("module\trepo\tpackage\tversion")
for pkg in base:
    repo = next((r for r in ("extra", "core") if pkg in db[r]), None)
    if repo is None:
        missing.append(pkg)
    else:
        print(f"desktop\t{repo}\t{pkg}\t{db[repo][pkg]}")
for module, repo, pkg, purpose in modules:
    if pkg not in db[repo]:
        missing.append(f"{repo}/{pkg}")
    else:
        print(f"{module}\t{repo}\t{pkg}\t{db[repo][pkg]}")
for suite, category, repo, pkg, old_version in legacy:
    if pkg not in db[repo]:
        missing.append(f"{repo}/{pkg}")
    else:
        print(f"{suite}\t{repo}\t{pkg}\t{db[repo][pkg]}")
for kernel, repo, pkg in headers:
    if pkg not in db[repo]: missing.append(f"{repo}/{pkg}")
    else: print(f"virtualization-kernel\t{repo}\t{pkg}\t{db[repo][pkg]}")
if missing:
    raise SystemExit(f"Missing packages: {missing}")
print(f"# OK: {len(base)} desktop + {len(modules)} module entries + {len(legacy)} legacy entries + {len(headers)} kernel header alternatives; no missing packages.")
