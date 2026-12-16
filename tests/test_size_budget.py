# -*- coding: utf-8 -*-
"""TESTS FOR THE SIZE DISCIPLINE, tools/size_budget.py (PLAN-2-step-b.md, section 3.21, sub-step 21.2).

THE REAL TREES: the check on this repository's index against tests/baselines/size-budget.json must be green - so a
shipped file that grows without its ceiling being raised fails this suite, which is in the fast check's always-list -
and its denominator must equal an independent listing of the index. RED FIRST ON REAL DATA: the same index judged
against the budget with uk/SKILL.md's ceiling put back to its size on main e8392d8 (before Q15's four lines) fails
by exactly those lines' bytes. Then every rule is proved able to fail on planted sizes: a growth, a new file with no
ceiling, a stale ceiling, a 200th file; a growth with its ceiling raised passes; slack is a note, never a failure; and an
unreadable budget is VOID.

    uv run python tests/test_size_budget.py
"""
import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import size_budget as sb  # noqa: E402

CHECKED, FAILED = 0, []


def ok(label, cond):
    global CHECKED
    CHECKED += 1
    print("  %s  %s" % ("PASS" if cond else "FAIL", label))
    if not cond:
        FAILED.append(label)


budget = json.loads(sb.BUDGET.read_bytes().decode("utf-8"))
sizes = sb.sizes_of()
listed = subprocess.run(["git", "-c", "core.quotePath=false", "ls-files", "-z", "--", "uk", "us"], cwd=ROOT,
                        capture_output=True, check=True).stdout.split(b"\0")
listed = sorted(p.decode("utf-8") for p in listed if p)
ok(f"the denominator: {len(sizes)} sized, an independent listing of the index holds {len(listed)}",
   sorted(sizes) == listed and len(listed) > 0)
fails, notes, past = sb.judge(sizes, budget)
ok(f"the real index against the budget: {len(fails)} failure(s)", fails == [])
ok(f"the files past the observed cut are named: {len(past)}", all(sizes[p] > budget["observed_cut"] for p in past)
   and sum(1 for n in sizes.values() if n > budget["observed_cut"]) == len(past))
rc = subprocess.run([sys.executable, str(ROOT / "tools" / "size_budget.py")], cwd=ROOT, capture_output=True).returncode
ok(f"the tool's own run on the index exits 0 (got {rc})", rc == 0)

# red first on real data: uk/SKILL.md's ceiling put back to its size on main e8392d8, before Q15's four lines
before = sb.sizes_of(ref="e8392d8")["uk/SKILL.md"]
old = dict(budget, ceilings=dict(budget["ceilings"], **{"uk/SKILL.md": before}))
f2, _, _ = sb.judge(sizes, old)
grew = sizes["uk/SKILL.md"] - before
ok(f"RED FIRST: with the ceiling at main's {before:,}, uk/SKILL.md fails by exactly {grew:,} bytes",
   len(f2) == 1 and f2[0].startswith("uk/SKILL.md:") and f"by {grew:,}" in f2[0] and grew > 0)

# planted sizes: every rule able to fail
B = {"observed_cut": 100, "ceilings": {"uk/a.md": 50, "uk/b.py": 200, "us/a.md": 50}}
S = {"uk/a.md": 50, "uk/b.py": 200, "us/a.md": 50}
ok("planted: all at their ceilings is green", sb.judge(S, B)[0] == [])
f, _, _ = sb.judge(dict(S, **{"uk/a.md": 51}), B)
ok("planted: one byte of growth fails, naming the file", len(f) == 1 and f[0].startswith("uk/a.md:"))
B2 = dict(B, ceilings=dict(B["ceilings"], **{"uk/a.md": 51}))
ok("planted: the same growth with its ceiling raised in the same commit passes",
   sb.judge(dict(S, **{"uk/a.md": 51}), B2)[0] == [])
f, _, _ = sb.judge(dict(S, **{"us/new.md": 10}), B)
ok("planted: a new file with no ceiling fails", len(f) == 1 and "NO CEILING" in f[0])
f, _, _ = sb.judge({k: v for k, v in S.items() if k != "us/a.md"}, B)
ok("planted: a stale ceiling (file gone) fails", len(f) == 1 and "not tracked" in f[0])
f, n, _ = sb.judge(dict(S, **{"uk/a.md": 40}), B)
ok("planted: slack is a note, never a failure", f == [] and len(n) == 1 and "slack" in n[0])
ok("planted: a file past the observed cut is named", sb.judge(S, B)[2] == ["uk/b.py"])

# the file limit (phase 4, Wouter 2026-12-15): a 200th file fails even where the same commit budgets it
full = {f"{t}/f{i:03}.md": 10 for t in sb.TREES for i in range(199)}
ok("planted: 199 files a tree is green - the limit is the limit",
   sb.judge(full, {"observed_cut": 100, "ceilings": dict(full)})[0] == [])
more = dict(full, **{"us/f199.md": 10})
f, _, _ = sb.judge(more, {"observed_cut": 100, "ceilings": dict(more)})
ok("planted: a 200th file in one tree fails although it has its ceiling, naming the tree and the limit",
   len(f) == 1 and f[0].startswith("us/: 200 files") and "199" in f[0])

# an unreadable budget is VOID
real = sb.BUDGET
sb.BUDGET = ROOT / "tests" / "baselines" / "no-such-size-budget.json"
try:
    ok("an unreadable budget is VOID (exit 2)", sb.main([]) == 2)
finally:
    sb.BUDGET = real

print(f"SIZE BUDGET TESTS: {CHECKED} check(s), {len(FAILED)} failure(s)")
sys.exit(1 if FAILED else 0)
