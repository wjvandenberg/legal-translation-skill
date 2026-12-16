# -*- coding: utf-8 -*-
"""THE SIZE DISCIPLINE - no shipped file grows unseen (PLAN-2-step-b.md, section 3.21, sub-step 21.2; option 8, item 1).

WHY A CEILING AND NOT A CAP. The host's install pipeline has been observed cutting a file at byte 55,466, at
"content-deterministic byte positions" (register W1) - the cut cannot be fixed from inside the skill. Until rev30 the
skill kept its largest script under that size; the discipline then lapsed against an unobserved larger figure, and by
2026-12-11 nine files per tree were past 55,466 and three past 126,865. Getting them back under would mean splitting
them, and the tree has one free file slot, spoken for by the manifest (section 3.21's Q19). So the discipline restored
here is the one that can be kept: EVERY SHIPPED FILE HAS A RECORDED CEILING, and a file past its ceiling FAILS until
the same commit raises that ceiling to the new size - growth becomes a deliberate, reviewed act, never a side effect.
The protection against a cut itself is detection (the manifest and the install check, sub-steps 21.3 and 21.4).

THE RULES, each able to fail:
  - a tree of more than 199 files                                  FAIL  (a skill of 200 is not installed; no ceiling
                                                                         buys the 200th in - free a file instead)
  - a tracked file of uk/ or us/ larger than its ceiling            FAIL  (grew unseen)
  - a tracked file of uk/ or us/ with no ceiling                    FAIL  (a new file must be budgeted)
  - a ceiling whose file is not tracked                             FAIL  (a stale ceiling hides a return)
  - a file smaller than its ceiling                                 note  (slack; lowering the ceiling is optional)
  - a file past the only observed cut position (55,466 bytes)       note  (named every run, so it is never forgotten)

THE POPULATION is every tracked file under uk/ and us/, sizes read from git - the INDEX by default (what the next
commit holds, the live inventory), or a commit with --ref. It prints "n of N files sized" and is VOID (exit 2) when
a tree lists nothing, a size cannot be read, or the budget file cannot be read. The budget lives at
tests/baselines/size-budget.json and is edited by hand: this tool never writes it.

    uv run python tools/size_budget.py                 check the index against the ceilings
    uv run python tools/size_budget.py --ref main      read a commit instead of the index

exit 0 green, 1 red, 2 VOID.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
BUDGET = ROOT / "tests" / "baselines" / "size-budget.json"
TREES = ("uk", "us")
LIMIT = 199                     # files a tree may hold: an install takes fewer than 200 (CLAUDE.md 6.3)


def git(args, root=ROOT):
    return subprocess.run(["git", "-c", "core.quotePath=false"] + args, cwd=root, capture_output=True, check=True)


def sizes_of(root=ROOT, ref=None):
    """{path: size} for every tracked file under the trees, from the index or a commit. Raises on a short read."""
    out = {}
    if ref:
        rows = git(["ls-tree", "-r", "-l", "-z", ref, "--"] + [t + "/" for t in TREES], root).stdout.split(b"\0")
        for r in rows:
            if not r:
                continue
            meta, path = r.split(b"\t", 1)
            out[path.decode("utf-8")] = int(meta.split()[3])
        return out
    rows = git(["ls-files", "-s", "-z", "--"] + list(TREES), root).stdout.split(b"\0")
    ids = {}
    for r in rows:
        if not r:
            continue
        meta, path = r.split(b"\t", 1)
        ids[path.decode("utf-8")] = meta.split()[1].decode("ascii")
    if not ids:
        return out
    batch = subprocess.run(["git", "cat-file", "--batch-check=%(objectname) %(objectsize)"], cwd=root,
                           input=("\n".join(ids.values()) + "\n").encode("ascii"), capture_output=True, check=True)
    got = dict(l.split() for l in batch.stdout.decode("ascii").splitlines())
    for path, oid in ids.items():
        out[path] = int(got[oid])
    return out


def judge(sizes, budget):
    """Return (fails, notes, past_cut) for sizes {path: n} against a budget {"observed_cut": n, "ceilings": {...}}."""
    ceilings, cut = budget["ceilings"], budget["observed_cut"]
    fails, notes = [], []
    for tree in TREES:
        n = sum(1 for p in sizes if p.startswith(tree + "/"))
        if n > LIMIT:
            fails.append(f"{tree}/: {n} files, and the limit is {LIMIT} - a skill of 200 files or more is not installed; "
                         f"put the content in an existing file, or free one")
    for path in sorted(sizes):
        n = sizes[path]
        if path not in ceilings:
            fails.append(f"{path}: {n:,} bytes and NO CEILING - a new shipped file must be budgeted in the same commit")
        elif n > ceilings[path]:
            fails.append(f"{path}: {n:,} bytes, past its ceiling {ceilings[path]:,} by {n - ceilings[path]:,} - "
                         f"raise the ceiling to {n:,} in the same commit, deliberately, or do not grow the file")
        elif n < ceilings[path]:
            notes.append(f"{path}: {n:,} bytes, {ceilings[path] - n:,} under its ceiling (slack)")
    for path in sorted(set(ceilings) - set(sizes)):
        fails.append(f"{path}: has a ceiling but is not tracked - a stale ceiling hides a return; delete it")
    past = sorted(p for p, n in sizes.items() if n > cut)
    return fails, notes, past


def main(argv):
    ap = argparse.ArgumentParser(description="the size discipline: every shipped file under its recorded ceiling")
    ap.add_argument("--ref", help="read a commit instead of the index")
    a = ap.parse_args(argv)
    try:
        budget = json.loads(BUDGET.read_bytes().decode("utf-8"))
        budget["ceilings"], budget["observed_cut"]
    except (OSError, ValueError, KeyError) as e:
        print(f"VOID - the budget {BUDGET.relative_to(ROOT).as_posix()} could not be read: {type(e).__name__}")
        return 2
    try:
        sizes = sizes_of(ref=a.ref)
    except (subprocess.CalledProcessError, KeyError, ValueError) as e:
        print(f"VOID - sizes could not be read from git: {e}")
        return 2
    for t in TREES:
        n = sum(1 for p in sizes if p.startswith(t + "/"))
        print(f"  {t}/: {n} of {n} tracked files sized ({'index' if not a.ref else a.ref}); the limit is {LIMIT}")
        if n == 0:
            print(f"VOID - {t}/ lists no tracked file")
            return 2
    fails, notes, past = judge(sizes, budget)
    print(f"  ceilings recorded: {len(budget['ceilings'])}; files sized: {len(sizes)}")
    print(f"  past the only observed cut position ({budget['observed_cut']:,} bytes): {len(past)}")
    for p in past:
        print(f"    {p}  {sizes[p]:,}")
    for n in notes:
        print(f"  note  {n}")
    for f in fails:
        print(f"  FAIL  {f}")
    print(f"SIZE BUDGET: {'PASS' if not fails else 'FAIL'} - {len(fails)} failure(s), {len(notes)} slack note(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
