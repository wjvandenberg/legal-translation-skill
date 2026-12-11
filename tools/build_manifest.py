# -*- coding: utf-8 -*-
"""THE MANIFEST - each skill tree says what it is and what it holds (PLAN-2-step-b.md, section 3.21, sub-step 21.3;
option 8, items 5 and 6).

WHAT IT IS. `manifest.json` at the root of each tree (uk/, us/) - the tree's 199th file - lists every other tracked
file of that tree with the length and a fingerprint of the content the install check hashes, plus ONE version
identifier for the whole skill and a `tree_id` naming the exact bytes. The install check in the tree's
extract_paragraphs.py (sub-step 21.4) reads it at the start of skill Step 1, so a file cut or padded by the host's
install pipeline - a Markdown file included, which cannot carry its own guard - announces itself instead of
silently degrading a translation. It cannot prevent the cut; it makes it visible.

THE CONTENT THAT IS HASHED (the install check applies the same three rules, written out again in the shipped
script; tests/test_manifest.py proves the two agree on every file):
  1. trailing NUL bytes are dropped - a file cut and NUL-padded back to length still differs, while an intact file a
     host pads does not raise a false alarm;
  2. SKILL.md is hashed from the line after its front matter - the block a distribution channel rewrites (register
     Q1: an author line rewritten, `license:` and `version:` injected) - so the published and the listed copies give
     ONE answer;
  3. the fingerprint is the first 32 hex digits of the SHA-256 (128 bits, ample against an accidental cut) - a full
     64-digit digest is a "base64-shaped run of 60+ characters", the listing site's hidden-content flag
     (tools/lawve_flags.py, class C).

THE SOURCE IS THE GIT INDEX, never the folder on disk (section 3.6's packaging rule: an ignored uk/temp/ sits inside
the tree on this machine). The output is byte-stable: the same index gives the same bytes. `version` is
`unreleased` until phase 4's publication sets it (Q23 of 2026-12-11); `tree_id` changes with any content.

    uv run python tools/build_manifest.py            CHECK: each tree's committed (index) manifest is current - exit 1 if not
    uv run python tools/build_manifest.py --write    WRITES uk/manifest.json and us/manifest.json from the index

exit 0 current (or written), 1 stale, 2 VOID (a tree lists nothing, or a blob cannot be read).
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
TREES = ("uk", "us")
NAME = "manifest.json"
VERSION = "unreleased"
END = "MANIFEST COMPLETE"
FRONT = re.compile(rb"\A---\r?\n.*?\r?\n---\r?\n", re.S)


def hashed_content(rel, data):
    """The bytes the install check hashes for the file at tree-relative path `rel`."""
    data = data.rstrip(b"\0")
    if rel == "SKILL.md":
        m = FRONT.match(data)
        if m:
            data = data[m.end():]
    return data


def fingerprint(rel, data):
    body = hashed_content(rel, data)
    return len(body), hashlib.sha256(body).hexdigest()[:32]


def blobs_from_index(tree, root=ROOT):
    """{tree-relative path: bytes} for every tracked file of a tree but the manifest, read from the index."""
    rows = subprocess.run(["git", "-c", "core.quotePath=false", "ls-files", "-s", "-z", "--", tree], cwd=root,
                          capture_output=True, check=True).stdout.split(b"\0")
    out = {}
    for r in rows:
        if not r:
            continue
        meta, path = r.split(b"\t", 1)
        rel = path.decode("utf-8")[len(tree) + 1:]
        if rel == NAME:
            continue
        oid = meta.split()[1].decode("ascii")
        out[rel] = subprocess.run(["git", "cat-file", "blob", oid], cwd=root, capture_output=True, check=True).stdout
    return out


def build(tree, blobs, version=VERSION):
    """The manifest's bytes for a tree, from {tree-relative path: bytes}. Byte-stable."""
    entries = {}
    for rel in sorted(blobs):
        n, h = fingerprint(rel, blobs[rel])
        entries[rel] = {"bytes": n, "sha256_32": h}
    tree_id = hashlib.sha256("".join(f"{r}\0{e['sha256_32']}\n" for r, e in entries.items())
                             .encode("utf-8")).hexdigest()[:32]
    doc = {
        "skill": "legal-translation",
        "variant": tree,
        "version": version,
        "tree_id": tree_id,
        "files": len(entries),
        "how": "each file's length and the first 32 hex digits of the SHA-256 of its content, trailing NUL bytes "
               "dropped, SKILL.md from the line after its front matter; checked at skill Step 1 by "
               "scripts/extract_paragraphs.py",
        "entries": entries,
        "end": END,
    }
    return (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def main(argv):
    ap = argparse.ArgumentParser(description="build or check each skill tree's manifest.json from the git index")
    ap.add_argument("--write", action="store_true", help="WRITE uk/manifest.json and us/manifest.json")
    a = ap.parse_args(argv)
    stale = 0
    for tree in TREES:
        try:
            blobs = blobs_from_index(tree)
        except subprocess.CalledProcessError as e:
            print(f"VOID - {tree}/ could not be read from the index: {type(e).__name__}")
            return 2
        if not blobs:
            print(f"VOID - {tree}/ lists no tracked file")
            return 2
        want = build(tree, blobs)
        target = ROOT / tree / NAME
        if a.write:
            target.write_bytes(want)
            print(f"  WROTE {tree}/{NAME}: {len(blobs)} files, {len(want):,} bytes - stage it")
            continue
        got = subprocess.run(["git", "show", f":{tree}/{NAME}"], cwd=ROOT, capture_output=True).stdout
        current = got == want
        stale += not current
        print(f"  {tree}/{NAME}: {len(blobs)} of {len(blobs)} files read from the index - "
              f"{'CURRENT' if current else 'STALE - run tools/build_manifest.py --write and stage it'}")
    if not a.write:
        print(f"MANIFEST: {'PASS' if not stale else 'FAIL'} - {stale} stale")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
