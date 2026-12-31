#!/usr/bin/env python3
"""Installs Info.plist and converts a legacy .4dbase into the Contents layout."""
import os
from pathlib import Path
import shutil
import sys


def fail(message):
    print(f"component-layout: {message}", file=sys.stderr)
    raise SystemExit(2)


def main():
    product = Path(os.environ.get("PRODUCT_PATH", "")).resolve()
    source = Path(os.environ.get("INFO_PLIST", "Info.plist")).resolve()
    if not product.is_dir():
        fail(f"missing built component: {product}")
    if product.is_symlink():
        fail(f"component must not be a symlink: {product}")
    if not source.is_file():
        fail(f"missing authoritative Info.plist: {source}")
    contents = product / "Contents"
    contents.mkdir(exist_ok=True)
    if contents.is_symlink():
        fail(f"Contents must not be a symlink: {contents}")
    for child in sorted(product.iterdir()):
        if child.name == "Contents":
            continue
        destination = contents / child.name
        if child.name == "Info.plist":
            child.unlink()
            continue
        if destination.exists():
            fail(f"both legacy and new layout paths exist: {child.name}")
        shutil.move(str(child), str(destination))
    shutil.copy2(source, contents / "Info.plist")
    compiled = list(contents.glob("*.4DZ"))
    if not compiled:
        fail(f"no .4DZ found in {contents}")
    for path in (product, contents, contents / "Info.plist"):
        if path.is_symlink():
            fail(f"unsafe symlink in generated component: {path}")
    print(f"Converted {product.name} to Contents layout ({len(compiled)} .4DZ file(s)).")


if __name__ == "__main__":
    main()
