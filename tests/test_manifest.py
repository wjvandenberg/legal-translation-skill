# -*- coding: utf-8 -*-
"""TESTS FOR THE MANIFEST, tools/build_manifest.py and uk/manifest.json, us/manifest.json (PLAN-2-step-b.md, section
3.21, sub-step 21.3).

THE REAL TREES: each tree's committed manifest (read from the INDEX, the live inventory) must be current - so an edit
to either skill tree without a regenerated manifest fails this suite, which is in the fast check's always-list. Its
denominator must equal an independent listing of the index, and every fingerprint and the tree_id are re-derived
here by a SECOND reader written independently of the tool's (.claude/rules/verification.md, the third of the five).
Then every property is proved on planted content: byte-stable; one changed byte changes exactly that entry; a cut
file NUL-padded back to length still differs; an intact file NUL-padded does not; SKILL.md's front matter rewritten
as a distribution channel does (register Q1) leaves the manifest identical, while a change below it does not; and no
run in the manifest is long enough to be the listing site's hidden-content flag.

    uv run python tests/test_manifest.py
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_manifest as bm  # noqa: E402

CHECKED, FAILED = 0, []


def ok(label, cond):
    global CHECKED
    CHECKED += 1
    print("  %s  %s" % ("PASS" if cond else "FAIL", label))
    if not cond:
        FAILED.append(label)


def second_reader(rel, data):
    """Independent of build_manifest.hashed_content: NULs off the end, then SKILL.md cut after its 2nd '---' line."""
    while data.endswith(b"\x00"):
        data = data[:-1]
    if rel == "SKILL.md" and data.startswith(b"---"):
        lines = data.splitlines(keepends=True)
        for i, line in enumerate(lines[1:], start=1):
            if line.rstrip(b"\r\n") == b"---":
                data = b"".join(lines[i + 1:])
                break
    return len(data), hashlib.sha256(data).hexdigest()[:32]


rc = subprocess.run([sys.executable, str(ROOT / "tools" / "build_manifest.py")], cwd=ROOT,
                    capture_output=True).returncode
ok(f"tools/build_manifest.py: both committed manifests CURRENT against the index (rc {rc})", rc == 0)

for tree in bm.TREES:
    raw = subprocess.run(["git", "show", f":{tree}/manifest.json"], cwd=ROOT, capture_output=True).stdout
    try:
        doc = json.loads(raw.decode("utf-8"))
    except ValueError:
        doc = {}
    ok(f"{tree}/manifest.json is in the index and parses", bool(doc))
    if not doc:
        continue
    ok(f"{tree}: the end key is last and closes it", list(doc)[-1] == "end" and doc["end"] == bm.END)
    ok(f"{tree}: variant {doc.get('variant')!r}, version {doc.get('version')!r}",
       doc["variant"] == tree and doc["version"] == "unreleased")
    listed = subprocess.run(["git", "-c", "core.quotePath=false", "ls-files", "-z", "--", tree], cwd=ROOT,
                            capture_output=True, check=True).stdout.split(b"\0")
    listed = sorted(p.decode("utf-8")[len(tree) + 1:] for p in listed if p)
    others = [p for p in listed if p != "manifest.json"]
    ok(f"{tree}: the denominator - {doc['files']} entries; the index lists {len(listed)} files, the manifest and "
       f"{len(others)} others", sorted(doc["entries"]) == others and doc["files"] == len(others) == 198)
    wrong = []
    for rel in others:
        data = subprocess.run(["git", "show", f":{tree}/{rel}"], cwd=ROOT, capture_output=True, check=True).stdout
        n, h = second_reader(rel, data)
        e = doc["entries"][rel]
        if (e["bytes"], e["sha256_32"]) != (n, h):
            wrong.append(rel)
    ok(f"{tree}: every fingerprint re-derived by a second reader ({len(others) - len(wrong)} of {len(others)})",
       not wrong)
    tid = hashlib.sha256("".join(f"{r}\0{doc['entries'][r]['sha256_32']}\n" for r in sorted(doc["entries"]))
                         .encode("utf-8")).hexdigest()[:32]
    ok(f"{tree}: tree_id re-derived", tid == doc["tree_id"])
    long_runs = re.findall(rb"[A-Za-z0-9+/]{60,}", raw)
    ok(f"{tree}: no 60+ character base64-shaped run (lawve class C): {len(long_runs)}", not long_runs)

# planted content
NL = bytes([10])
FM = NL.join([b"---", b"name: demo", b"metadata:", b"  author: someone", b"---", b""])
B = {"SKILL.md": FM + b"# Body\nrule one\n", "scripts/a.py": b"print(1)\n# === SKILL FILE COMPLETE ===\n",
     "sub-lexicons/b.md": b"| a | b |\n| c | d |\n"}
m1 = bm.build("uk", B)
ok("planted: byte-stable - two builds of the same content are identical", m1 == bm.build("uk", dict(B)))
d1 = json.loads(m1)
B2 = dict(B, **{"sub-lexicons/b.md": b"| a | b |\n| c | e |\n"})
d2 = json.loads(bm.build("uk", B2))
ok("planted: one changed byte changes exactly that entry, and the tree_id",
   [r for r in d1["entries"] if d1["entries"][r] != d2["entries"][r]] == ["sub-lexicons/b.md"]
   and d1["tree_id"] != d2["tree_id"])
cut = B["sub-lexicons/b.md"][:10]
B3 = dict(B, **{"sub-lexicons/b.md": cut + b"\0" * (len(B["sub-lexicons/b.md"]) - len(cut))})
ok("planted: a file cut and NUL-padded back to its length still differs",
   json.loads(bm.build("uk", B3))["entries"]["sub-lexicons/b.md"] != d1["entries"]["sub-lexicons/b.md"])
B4 = dict(B, **{"scripts/a.py": B["scripts/a.py"] + b"\0" * 40})
ok("planted: an intact file NUL-padded gives the same manifest", bm.build("uk", B4) == m1)
FM2 = NL.join([b"---", b"name: demo", b"license: MIT", b"version: 9.9", b"metadata:", b"  author: a listing site",
                b"---", b""])
B5 = dict(B, **{"SKILL.md": FM2 + b"# Body\nrule one\n"})
ok("planted: SKILL.md's front matter rewritten as a channel does (Q1) gives the SAME manifest - one answer",
   bm.build("uk", B5) == m1)
B6 = dict(B, **{"SKILL.md": FM + b"# Body\nrule on\n"})
ok("planted: a change below SKILL.md's front matter is seen", bm.build("uk", B6) != m1)
ok("planted: the tool's reader and the second reader agree on every planted file",
   all(bm.fingerprint(r, d) == second_reader(r, d) for bb in (B, B2, B3, B4, B5, B6) for r, d in bb.items()))

print(f"MANIFEST TESTS: {CHECKED} check(s), {len(FAILED)} failure(s)")
sys.exit(1 if FAILED else 0)
