# -*- coding: utf-8 -*-
"""STEP 0's ACCEPTANCE TEST — are the two committed trees byte-identical to the published
archives they came from?

"Commit both published trees unmodified" is step 0's entire content, so it is worth proving
rather than asserting. This does not compare the working tree: it asks GIT what it is holding,
because the working tree is what was written and the object store is what will be cloned.
Those are the same thing only if line-ending translation is off, and on Windows it is on by
default -- which is what `.gitattributes` exists to prevent.

The archives live outside the repository. Where they are unavailable this test SKIPS and says
so; it never reports success for a comparison it did not make.

    uv run python tests/test_baseline_unmodified.py
"""
import hashlib
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent

# DELIBERATE divergences from the archive, named one by one. The trees stopped being
# byte-identical the moment a fix branch legitimately edited them, and the choice then was
# to delete this comparison or to keep it and declare what changed. Deleting it would have
# discarded the guarantee to avoid the paperwork: anything NOT named here is still an
# unexplained change and still fails.
_DIV = ROOT / "tests" / "baselines" / "baseline-divergences.json"
DIVERGENCES = (json.loads(_DIV.read_text(encoding="utf-8"))["divergences"]
               if _DIV.exists() else {})
# Found by tools/sibling_dirs.py, which finds them from a git worktree too - where this test
# SKIPPED before (register I-40).
sys.path.insert(0, str(ROOT / "tools"))
from sibling_dirs import publication_versions  # noqa: E402
ARCHIVES = publication_versions()
PAIRS = [("uk", "legal-translation (UK English).skill"),
         ("us", "legal-translation (US English).skill")]


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, cwd=ROOT)
    return r.stdout, r.returncode


print("=" * 92)
print("STEP 0 — are the committed trees byte-identical to the published archives?")
print("=" * 92)

missing = [a for _, a in PAIRS if not (ARCHIVES / a).exists()]
if missing:
    print(f"  SKIPPED — {len(missing)} archive(s) not reachable from this machine.")
    print("  This is a skip, not a pass. The comparison was not made.")
    sys.exit(0)

# What Git is actually holding, staged or committed.
out, rc = git("ls-files", "-s", "uk", "us")
if rc != 0 or not out.strip():
    print("  SKIPPED — nothing staged or committed under uk/ or us/ yet.")
    sys.exit(0)

# SAY WHICH TREE WAS READ, because a PASS over the INDEX looks exactly like a PASS over the
# working tree and this suite can only ever mean the first.
#
# It reads `git ls-files` and `git cat-file`, so an UNSTAGED edit is invisible to it. That is
# correct for the question it asks — "are the COMMITTED trees byte-identical to the published
# archives?" — and it is a trap for the session running it. Measured on sub-step 7.2:
# eight tree files edited, this suite green, because nothing had been staged; the same eight
# reported MOVED AGAIN the moment they were. Nothing in the output said which tree it had
# looked at, so the first PASS was indistinguishable from the second.
#
# CLAUDE.md 5.3's second rule, from the other side: a claim asserting a HISTORICAL DELIVERY
# may read the index; the reader has to be told that is what it did.
_dirty, _rcd = git("diff", "--name-only", "--", "uk", "us")
_unstaged = sorted(x for x in _dirty.decode("utf-8", "replace").split("\n") if x.strip())
print(f"  read from: the GIT INDEX (staged + committed), not the working tree")
if _unstaged:
    print(f"  NOTE — {len(_unstaged)} tree file(s) have UNSTAGED edits, which this suite "
          f"CANNOT see:")
    for _u in _unstaged[:10]:
        print(f"      {_u}")
    if len(_unstaged) > 10:
        print(f"      ... {len(_unstaged) - 10} more")
    print("  A pass below says nothing about those. `git add` them and re-run.")

blobs = {}
for line in out.decode("utf-8", "replace").splitlines():
    meta, path = line.split("\t", 1)
    blobs[path] = meta.split()[1]

total = bad = 0
for variant, archive in PAIRS:
    z = zipfile.ZipFile(ARCHIVES / archive)
    entries = {i.filename: z.read(i) for i in z.infolist() if not i.is_dir()}
    tracked = {p: h for p, h in blobs.items() if p.startswith(f"{variant}/")}

    only_git = sorted(set(tracked) - {f"{variant}/{n}" for n in entries})
    only_zip = sorted({n for n in entries} - {p[len(variant) + 1:] for p in tracked})

    mismatch, declared, moved_again = [], [], []
    for name, data in entries.items():
        key = f"{variant}/{name}"
        if key not in tracked:
            continue
        total += 1
        # Git's blob id is sha1 over "blob <len>\0<content>". Recompute it from the archive
        # bytes: if the two agree, what Git holds IS the archive, byte for byte.
        want = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        if want == tracked[key]:
            continue
        if key not in DIVERGENCES:
            mismatch.append(name)
            continue
        # A DECLARED DIVERGENCE IS A RECORD OF ONE CHANGE, NOT A PERMANENT EXEMPTION.
        #
        # This block did not exist. `key in DIVERGENCES` was the whole test, so the list was
        # a path whitelist: once a file appeared on it, every LATER edit to that file was
        # accepted in silence. The divergence file's own _rule already said the opposite --
        # "an entry whose sha256 no longer matches is a file that moved AGAIN afterwards,
        # and is reported as a separate failure rather than silently re-blessed" -- so the
        # record described a check that was never written. Found on step 3, whose first
        # edit was to a file already on the list; the run reported "declared change: 2" for
        # a tree it had just been handed two further modifications of.
        recorded = DIVERGENCES[key].get("sha256_now")
        actual, rc_cat = git("cat-file", "blob", tracked[key])
        now = hashlib.sha256(actual).hexdigest() if rc_cat == 0 else None
        if recorded and now and recorded != now:
            moved_again.append(name)
        else:
            declared.append(name)

    # A FILE ADDED TO A TREE (sub-step 21.3, 2026-12-11: the manifest, the tree's 199th file) is held to the same
    # rule as a changed one: it passes only when DECLARED, with "added": true and a sha256_now equal to the staged
    # blob. An undeclared file, or a declared one that moved since, still fails.
    added = []
    for key in list(only_git):
        rec = DIVERGENCES.get(key, {})
        if rec.get("added") is True and rec.get("sha256_now"):
            actual, rc_cat = git("cat-file", "blob", tracked[key])
            if rc_cat == 0 and hashlib.sha256(actual).hexdigest() == rec["sha256_now"]:
                added.append(key)
                only_git.remove(key)
    if added:
        print(f"      declared ADDED file(s), absent from the archive by design: {added}")

    bad += len(mismatch) + len(moved_again) + len(only_git) + len(only_zip)
    print(f"\n  {variant}/   {len(tracked)} tracked · {len(entries)} in archive")
    print(f"      byte-identical : "
          f"{len(tracked) - len(mismatch) - len(declared) - len(moved_again)}")
    if moved_again:
        print(f"      MOVED AGAIN    : {len(moved_again)}  — on the divergence list, but "
              f"changed since it was recorded")
        for m in moved_again:
            print(f"          {m}  — update its sha256_now and changed_by in the SAME "
                  f"commit that moves it")
    if declared:
        print(f"      declared change: {len(declared)}  (recorded in "
              f"tests/baselines/baseline-divergences.json)")
        for d in declared:
            print(f"          {d}  — {DIVERGENCES[f'{variant}/{d}']['commit_subject'][:52]}")
    if mismatch:
        print(f"      UNDECLARED     : {len(mismatch)}")
        for m in mismatch[:8]:
            print(f"          {m}")
    if only_git:
        print(f"      IN GIT, NOT IN THE ARCHIVE: {len(only_git)}")
        for m in only_git[:8]:
            print(f"          {m}")
    if only_zip:
        print(f"      IN THE ARCHIVE, NOT IN GIT: {len(only_zip)}")
        for m in only_zip[:8]:
            print(f"          {m}")

print()
print("=" * 92)
if bad:
    print(f"FAIL — {bad} UNDECLARED discrepancy(ies). A tree changed without being recorded")
    print("       in tests/baselines/baseline-divergences.json. Declare it in the commit that")
    print("       MAKES it, with the reason — adding it afterwards to make this pass is how")
    print("       the guarantee is lost one file at a time.")
    sys.exit(1)
n_dec = len(DIVERGENCES)
print(f"PASS — {total - n_dec} of {total} files byte-identical to the published archives;")
print(f"       the other {n_dec} differ by DECLARED, recorded change.")
print("=" * 92)
