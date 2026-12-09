# -*- coding: utf-8 -*-
"""THE DRIFT PROBE'S OWN LOGIC CAN FAIL - sub-step 20.1 of PLAN-2-step-b.md section 3.20, its negative tests.

tools/drift_probe.py runs the mechanical half over the frozen corpus, which no suite may read; what decides its
verdict is pure logic, tested here on SYNTHETIC runs. A fake runner models a tree as a set of components, each
owning one output, plus a hidden difference no component owns:

  1  differing(): identical outputs -> nothing; one byte -> that key; a key on one side only -> that key.
  2  trace() with NO drift asks for nothing beyond the two plain runs and reports nothing.
  3  trace() with drift in ONE component names it alone, untraced 0.
  4  trace() with drift in TWO components names both.
  5  trace() with a HIDDEN difference no component owns reports it UNTRACED - the acceptance's red.
  6  components_from_baseline(): a script item is its script; a cross-tree lexicon item and a within-tree one
     (uk/sub-lexicons/...) both fold into the lexicon folders; the counts add up to the items.
  7  plant(): lands in the ONE spelling table a flag uses, in BOTH trees' real post_process.py (read, never written);
     refuses a text with a table missing or doubled.
  8  paragraphs_differing(): 0 for equal bodies, 1 for one changed paragraph, 1 for one added; a nested one read whole.
  5b trace() with two components each causing the same difference alone says so - never an empty contributor list.
  9  THE TESTS CAN FAIL: each mutant of trace() - the union skipped, the leave-one-out skipped, every component
     named - is caught by the cases above.

    uv run python tests/test_drift_probe.py
"""
import io
import json
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import drift_probe as dp  # noqa: E402

CHECKS, FAILS = 0, []


def ok(label, cond):
    global CHECKS
    CHECKS += 1
    print(f"  {'PASS' if cond else 'FAIL'}  {label}")
    if not cond:
        FAILS.append(label)


def fake(drift, hidden=False):
    """A runner over components a, b, c, each owning output 'out:<c>'. Tree B differs from tree A in the components
    named in `drift`; `hidden` adds a difference in 'out:hidden' that only the true tree B carries."""
    calls = []

    def run(spec):
        calls.append(spec)
        taken = {"A": set(), "B": {"a", "b", "c"}}.get(spec, spec) if isinstance(spec, str) else set(spec)
        out = {f"out:{c}": (b"B" if c in taken and c in drift else b"A") for c in "abc"}
        out["out:hidden"] = b"B" if (hidden and spec == "B") else b"A"
        return out
    return run, calls


def cases(trace):
    """The trace cases, against a given trace function; returns the labels that failed."""
    bad = []
    run, calls = fake(set())
    r = trace(run, ["a", "b", "c"])
    if r["differs"] or r["untraced"] or r["contributors"] or len(calls) != 2:
        bad.append("2 no drift")
    run, _ = fake({"b"})
    r = trace(run, ["a", "b", "c"])
    if r["differs"] != ["out:b"] or r["untraced"] or r["contributors"] != ["b"]:
        bad.append("3 one component")
    run, _ = fake({"a", "c"})
    r = trace(run, ["a", "b", "c"])
    if r["contributors"] != ["a", "c"] or r["untraced"]:
        bad.append("4 two components")
    run, _ = fake({"a"}, hidden=True)
    r = trace(run, ["a", "b", "c"])
    if r["untraced"] != ["out:hidden"] or r["contributors"] != ["a"]:
        bad.append("5 hidden difference untraced")
    return bad


def main():
    print("THE DRIFT PROBE'S OWN LOGIC - sub-step 20.1, synthetic only")
    print("1  differing()")
    ok("identical -> nothing", dp.differing({"x": b"1"}, {"x": b"1"}) == [])
    ok("one byte -> that key", dp.differing({"x": b"1", "y": b"2"}, {"x": b"1", "y": b"3"}) == ["y"])
    ok("one side only -> that key", dp.differing({"x": b"1"}, {"x": b"1", "z": b"0"}) == ["z"])

    print("2-5  trace()")
    bad = cases(dp.trace)
    for label in ("2 no drift", "3 one component", "4 two components", "5 hidden difference untraced"):
        ok(label, label not in bad)

    def redundant(spec):
        """'a' and 'b' each cause the same difference alone: no ONE component is necessary."""
        taken = {"A": set(), "B": {"a", "b", "c"}}.get(spec, spec) if isinstance(spec, str) else set(spec)
        return {"out:x": b"B" if taken & {"a", "b"} else b"A"}
    r = dp.trace(redundant, ["a", "b", "c"])
    ok("5b redundant causes: traced, said jointly, never an empty contributor list",
       r["differs"] == ["out:x"] and not r["untraced"] and r["contributors"] == ["jointly, no single component"])

    print("6  components_from_baseline()")
    base = {"divergences": [{"key": "scripts/post_process.py::UK_SPELLING"},
                            {"key": "scripts/post_process.py::US_SPELLING"},
                            {"key": "references/general-legal.md::row"},
                            {"key": "uk/sub-lexicons/dutch-general-legal.md::row"},
                            {"key": "us/references/litigation-settlement.md::row"}]}
    comps, per = dp.components_from_baseline(base)
    ok("a script item is its script; every lexicon item folds into the lexicon folders",
       comps == sorted(["scripts/post_process.py", dp.LEXICONS]))
    ok("the counts add up to the items", per == {"scripts/post_process.py": 2, dp.LEXICONS: 3})
    real = json.loads(dp.BASELINE.read_text(encoding="utf-8"))
    comps, per = dp.components_from_baseline(real)
    ok(f"the real baseline: {sum(per.values())} of {len(real['divergences'])} items placed, no component a "
       f"tree-prefixed path", sum(per.values()) == len(real["divergences"])
       and not any(c.startswith(("uk/", "us/")) for c in comps))

    print("7  plant()")
    for tree in ("uk", "us"):
        src = (ROOT / tree / "scripts" / "post_process.py").read_text(encoding="utf-8")
        for flag in ("uk", "us"):
            planted = dp.plant(src, flag)
            other = dp.PLANT_TABLES["us" if flag == "uk" else "uk"]
            ok(f"{tree} tree, flag {flag}: the rule lands once, under {dp.PLANT_TABLES[flag]!r} alone",
               planted.count(dp.PLANT_RULE) == 1 and planted.count(dp.PLANT_TABLES[flag] + "\n" + dp.PLANT_RULE) == 1
               and planted.count(other + "\n" + dp.PLANT_RULE) == 0)
            compile(planted, f"{tree}/post_process.py (planted, {flag})", "exec")
            ok(f"{tree} tree, flag {flag}: the planted text still compiles", True)
    for label, text in (("a table missing", "UK_SPELLING = [\n]\n"),
                        ("a table doubled", "UK_SPELLING = [\n]\nUS_SPELLING = [\n]\nUS_SPELLING = [\n]\n")):
        try:
            dp.plant(text, "uk")
            refused = False
        except ValueError:
            refused = True
        ok(f"refuses {label}", refused)

    print("8  paragraphs_differing()")
    def body(*ps):
        return (b'<w:document xmlns:w="' + dp.W.encode() + b'"><w:body>' + b"".join(ps) + b"</w:body></w:document>")
    p = b'<w:p><w:r><w:t>a</w:t></w:r></w:p>'
    q = b'<w:p><w:r><w:t>b</w:t></w:r></w:p>'
    nest = b'<w:p><w:r><w:txbxContent>' + q + b'</w:txbxContent></w:r></w:p>'
    ok("equal bodies -> 0", dp.paragraphs_differing(body(p, q), body(p, q)) == 0)
    ok("one changed -> 1", dp.paragraphs_differing(body(p, q), body(p, p)) == 1)
    ok("one added -> 1", dp.paragraphs_differing(body(p), body(p, q)) == 1)
    ok("a nested paragraph is read whole, never split across elements",
       dp.paragraphs_differing(body(nest), body(nest)) == 0 and dp.paragraphs_differing(body(nest), body(p)) == 2)

    print("9  the cases catch each mutant of trace()")

    def no_union(run, components):
        r = dp.trace(run, components)
        r["untraced"] = []
        return r

    def no_leave_one_out(run, components):
        r = dp.trace(run, components)
        r["contributors"] = []
        return r

    def every_component(run, components):
        r = dp.trace(run, components)
        if r["differs"]:
            r["contributors"] = sorted(components)
        return r

    for name, mutant in (("union skipped", no_union), ("leave-one-out skipped", no_leave_one_out),
                         ("every component named", every_component)):
        ok(f"mutant '{name}' caught", bool(cases(mutant)))

    print(f"DRIFT PROBE LOGIC: {CHECKS} check(s), {len(FAILS)} failure(s)")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
