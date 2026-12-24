#!/usr/bin/env python3
"""One-way export tool from private repo to a scrubbed public copy.

Standard library only. Reads replacement, exclusion, and forbidden-pattern
rules from an external JSON table, exports git-tracked files, runs
tools/build_index.py AFTER scrubbing, and performs a hard zero-hit scan
that exits with code 1 if any hit remains. Never pushes automatically.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


DEFAULT_TABLE = Path(__file__).resolve().parent / "public-scrub-table.json"


def load_scrub_table(table_path: Path) -> dict:
    data = json.loads(table_path.read_text(encoding="utf-8"))
    return {
        "replacements": data.get("replacements", []),
        "exclude_prefixes": data.get("exclude_prefixes", []),
        "exclude_patterns": data.get("exclude_patterns", []),
        "forbidden_regexes": data.get("forbidden_regexes", []),
    }


def is_excluded(rel_posix: str, table: dict) -> bool:
    for prefix in table["exclude_prefixes"]:
        if rel_posix.startswith(prefix):
            return True
        if prefix.endswith("/") and f"/{prefix}" in f"/{rel_posix}":
            return True
    name = rel_posix.rsplit("/", 1)[-1]
    for pattern in table["exclude_patterns"]:
        if fnmatch.fnmatch(rel_posix, pattern) or fnmatch.fnmatch(name, pattern):
            return True
    return False


def apply_replacements(text: str, replacements: list[dict]) -> str:
    result = text
    for entry in replacements:
        find = entry["find"]
        replace = entry["replace"]
        if find:
            result = result.replace(find, replace)
    return result


def list_tracked_files(source: Path) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(source), "ls-files", "-z"],
        capture_output=True,
        check=True,
    )
    raw = proc.stdout.decode("utf-8")
    return [entry for entry in raw.split("\0") if entry]


def is_likely_text(raw: bytes) -> bool:
    return b"\x00" not in raw


def export_files(source: Path, dest: Path, table: dict) -> list[Path]:
    replacements = table["replacements"]
    written: list[Path] = []
    dest.mkdir(parents=True, exist_ok=True)

    for rel_posix in list_tracked_files(source):
        if is_excluded(rel_posix, table):
            continue
        src_file = source / Path(*rel_posix.split("/"))
        if not src_file.is_file():
            continue

        scrubbed_rel = apply_replacements(rel_posix, replacements)
        dst_file = dest / Path(*scrubbed_rel.split("/"))
        dst_file.parent.mkdir(parents=True, exist_ok=True)

        raw = src_file.read_bytes()
        if is_likely_text(raw):
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                dst_file.write_bytes(raw)
                shutil.copymode(src_file, dst_file)
            else:
                scrubbed_text = apply_replacements(text, replacements)
                dst_file.write_bytes(scrubbed_text.encode("utf-8"))
                shutil.copymode(src_file, dst_file)
        else:
            dst_file.write_bytes(raw)
            shutil.copymode(src_file, dst_file)

        written.append(dst_file)

    return written


def scan_tree(dest: Path, table: dict) -> list[str]:
    literals = [entry["find"] for entry in table["replacements"] if entry.get("find")]
    compiled = [
        (pattern, re.compile(pattern)) for pattern in table["forbidden_regexes"]
    ]
    hits: list[str] = []

    for path in sorted(dest.rglob("*")):
        rel_parts = path.relative_to(dest).parts
        if ".git" in rel_parts or not path.is_file():
            continue
        rel_posix = "/".join(rel_parts)

        for literal in literals:
            if literal in rel_posix:
                hits.append(f"PATH {rel_posix}: literal {literal!r}")
        for pattern, regex in compiled:
            if regex.search(rel_posix):
                hits.append(f"PATH {rel_posix}: regex {pattern!r}")

        raw = path.read_bytes()
        if not is_likely_text(raw):
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue

        for line_no, line in enumerate(text.splitlines(), start=1):
            for literal in literals:
                if literal in line:
                    hits.append(
                        f"CONTENT {rel_posix}:{line_no}: literal {literal!r}"
                    )
            for pattern, regex in compiled:
                if regex.search(line):
                    hits.append(
                        f"CONTENT {rel_posix}:{line_no}: regex {pattern!r}"
                    )

    return hits


def run_build_index(dest: Path) -> None:
    build_script = dest / "tools" / "build_index.py"
    if not build_script.is_file():
        return
    subprocess.run(
        [sys.executable, str(build_script)],
        cwd=dest,
        check=True,
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export a scrubbed one-way public copy of a git repository."
    )
    parser.add_argument(
        "--source",
        type=Path,
        required=True,
        help="Path to the private source git repository.",
    )
    parser.add_argument(
        "--dest",
        type=Path,
        required=True,
        help="Path to the destination directory for the scrubbed public copy.",
    )
    parser.add_argument(
        "--table",
        type=Path,
        default=DEFAULT_TABLE,
        help=f"Path to scrub table JSON (default: {DEFAULT_TABLE}).",
    )
    parser.add_argument(
        "--skip-build-index",
        action="store_true",
        default=False,
        help="Skip running tools/build_index.py after scrubbing.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    source = args.source.resolve()
    dest = args.dest.resolve()
    table_path = args.table.resolve()

    if source == dest:
        print("ERROR: --source and --dest must be different directories.", file=sys.stderr)
        return 2

    table = load_scrub_table(table_path)
    written = export_files(source, dest, table)
    print(f"Exported {len(written)} files to {dest}")

    if not args.skip_build_index:
        run_build_index(dest)

    hits = scan_tree(dest, table)
    if hits:
        print(f"FAIL: {len(hits)} forbidden hit(s) detected:", file=sys.stderr)
        for hit in hits:
            print(f"  {hit}", file=sys.stderr)
        return 1

    print("PASS: zero forbidden hits in exported tree.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
