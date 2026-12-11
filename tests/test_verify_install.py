# -*- coding: utf-8 -*-
"""TESTS FOR THE INSTALL CHECK, _verify_install() in each tree's scripts/extract_paragraphs.py (PLAN-2-step-b.md,
section 3.21, sub-step 21.4; option 8, items 4 and 7 - section 3.6's done-when).

Each tree is written from the git INDEX into a scratch folder - an install as the host would lay it down - and its
own extract_paragraphs.py is run there with no arguments, so the install check runs and then the usage message
exits 1. Then the install is damaged the ways the host's pipeline can damage it and the check must STOP (exit 3),
naming the file: a script, a step document, a reference, a sub-lexicon, SKILL.md and the manifest itself, each cut at
50, 75, 90 and 99 per cent; a cut file NUL-padded back to its length; a listed file missing. And it must NOT stop
where nothing is wrong: the intact install; SKILL.md's front matter rewritten as a listing site does (register Q1 -
the one answer); an intact file NUL-padded; files the manifest does not list. With no manifest at all it warns and
goes on (Q26 of 2026-12-11). No skill tree in the repository is written.

    uv run python tests/test_verify_install.py
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_manifest as bm  # noqa: E402

CHECKED, FAILED = 0, []
BANNER = "FILE INTEGRITY CHECK FAILED"
KINDS = ["scripts/quality_check.py", "skill-docs/04-translate.md", "references/general-legal.md",
         "sub-lexicons/italian-general-legal.md", "SKILL.md", "manifest.json"]


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print("  %s  %s" % ("PASS" if cond else "FAIL", label))
    if not cond:
        FAILED.append(label)
        if detail:
            print("        " + detail.strip().replace("\n", "\n        ")[:1500])


def lay_down(tree, dest):
    blobs = bm.blobs_from_index(tree)
    blobs["manifest.json"] = subprocess.run(["git", "show", f":{tree}/manifest.json"], cwd=ROOT,
                                            capture_output=True, check=True).stdout
    for rel, data in blobs.items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return blobs


def run(dest):
    p = subprocess.run([sys.executable, "-B", str(dest / "scripts" / "extract_paragraphs.py")], cwd=dest,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stderr + p.stdout


TMP = Path(tempfile.mkdtemp(prefix="vi-"))
try:
    for tree in bm.TREES:
        base = TMP / tree / "base"
        blobs = lay_down(tree, base)
        rc, out = run(base)
        ok(f"{tree}: the intact install passes ({len(blobs) - 1} files verified), then usage exits 1",
           rc == 1 and f"install verified: {len(blobs) - 1} of {len(blobs) - 1} files" in out and BANNER not in out, out)

        def variant(name, change):
            d = TMP / tree / name
            shutil.copytree(base, d)
            change(d)
            return run(d)

        for rel in KINDS:
            for pct in (50, 75, 90, 99):
                n = len(blobs[rel]) * pct // 100
                rc, out = variant(f"cut-{rel.replace('/', '_')}-{pct}",
                                  lambda d, rel=rel, n=n: (d / rel).write_bytes(blobs[rel][:n]))
                ok(f"{tree}: {rel} cut at {pct}% STOPS (exit 3), the file named",
                   rc == 3 and BANNER in out and rel in out, out)
        rel = "sub-lexicons/italian-general-legal.md"
        cut = blobs[rel][:len(blobs[rel]) // 2]
        rc, out = variant("padded-cut", lambda d: (d / rel).write_bytes(cut + b"\0" * (len(blobs[rel]) - len(cut))))
        ok(f"{tree}: a file cut and NUL-padded back to its length STOPS", rc == 3 and rel in out, out)
        rc, out = variant("missing", lambda d: (d / "references" / "taxes.md").unlink())
        ok(f"{tree}: a listed file missing STOPS", rc == 3 and "references/taxes.md (missing)" in out, out)
        body = blobs["SKILL.md"].split(b"\n---\n", 1)[1]
        fm = bytes([10]).join([b"---", b"name: legal-translation", b"license: MIT", b"version: 2026.5",
                               b"metadata:", b"  author: a listing site", b"---", b""])
        rc, out = variant("frontmatter", lambda d: (d / "SKILL.md").write_bytes(fm + body))
        ok(f"{tree}: SKILL.md's front matter rewritten as a listing site does PASSES - one answer (register Q1)",
           rc == 1 and "install verified" in out, out)
        rc, out = variant("nul-intact", lambda d: (d / "skill-docs" / "05-apply.md").write_bytes(
            blobs["skill-docs/05-apply.md"] + b"\0" * 100))
        ok(f"{tree}: an intact file NUL-padded PASSES", rc == 1 and "install verified" in out, out)

        def extras(d):
            (d / "temp").mkdir()
            (d / "temp" / "scratch.txt").write_bytes(b"x")
            (d / "scripts" / "__pycache__").mkdir()
            (d / "scripts" / "__pycache__" / "a.pyc").write_bytes(b"x")
        rc, out = variant("extras", extras)
        ok(f"{tree}: files the manifest does not list are ignored", rc == 1 and "install verified" in out, out)
        rc, out = variant("no-manifest", lambda d: (d / "manifest.json").unlink())
        ok(f"{tree}: no manifest at all WARNS and goes on (Q26)", rc == 1 and "WARNING: no manifest.json" in out
           and BANNER not in out, out)
        rc, out = variant("changed", lambda d: (d / "references" / "taxes.md").write_bytes(
            blobs["references/taxes.md"].replace(b"the", b"teh", 1)))
        ok(f"{tree}: a same-length change STOPS, named as changed", rc == 3 and "references/taxes.md (changed)" in out,
           out)
finally:
    shutil.rmtree(TMP, ignore_errors=True)

print(f"VERIFY INSTALL TESTS: {CHECKED} check(s), {len(FAILED)} failure(s)")
sys.exit(1 if FAILED else 0)
