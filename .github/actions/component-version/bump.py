#!/usr/bin/env python3
"""Bump the authoritative component version in a stored Info.plist."""
import json
import os
from pathlib import Path
import plistlib
import re
import sys

SEMVER = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
MODE = {"patch": (0, 0, 1), "minor": (0, 1, 0), "major": (1, 0, 0)}


def fail(message):
    print(f"component-version: {message}", file=sys.stderr)
    raise SystemExit(2)


def output(values):
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with Path(target).open("a", encoding="utf-8") as stream:
            for key, value in values.items():
                stream.write(f"{key}={value}\n")


def main():
    mode = os.environ.get("MODE", "patch")
    if mode not in MODE:
        fail(f"unsupported mode: {mode}")
    info_path = Path(os.environ.get("INFO_PLIST", "Info.plist"))
    if not info_path.is_file():
        fail(f"missing authoritative Info.plist: {info_path}")
    with info_path.open("rb") as stream:
        info = plistlib.load(stream)
    current = info.get("CFBundleShortVersionString")
    if not isinstance(current, str) or not SEMVER.fullmatch(current):
        fail(f"Info.plist CFBundleShortVersionString must be x.y.z, got {current!r}")
    major, minor, patch = map(int, current.split("."))
    bump = MODE[mode]
    version = f"{major + bump[0]}.{minor + bump[1]}.{patch + bump[2]}"
    if not version.startswith("21."):
        fail(f"component releases must remain on major 21; refusing {current} -> {version}")
    info["CFBundleShortVersionString"] = version
    info["CFBundleVersion"] = version
    with info_path.open("wb") as stream:
        plistlib.dump(info, stream, fmt=plistlib.FMT_XML, sort_keys=False)

    package_path = Path(os.environ.get("PACKAGE_JSON", "package.json"))
    if package_path.is_file():
        package = json.loads(package_path.read_text(encoding="utf-8"))
        if isinstance(package, dict):
            package["version"] = version
            package_path.write_text(json.dumps(package, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        lock_path = package_path.with_name("package-lock.json")
        if lock_path.is_file():
            lock = json.loads(lock_path.read_text(encoding="utf-8"))
            if isinstance(lock, dict):
                lock["version"] = version
                if isinstance(lock.get("packages"), dict) and isinstance(lock["packages"].get(""), dict):
                    lock["packages"][""]["version"] = version
                lock_path.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    template_path = package_path.with_name("template.json")
    if template_path.is_file():
        template = json.loads(template_path.read_text(encoding="utf-8"))
        if isinstance(template, dict) and "version" in template:
            template["version"] = version
            template_path.write_text(json.dumps(template, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    output({"version": version, "previous_version": current, "tag": version})
    print(f"Bumped component version {current} -> {version}")


if __name__ == "__main__":
    main()
