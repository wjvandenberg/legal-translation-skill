# -*- coding: utf-8 -*-
"""THE DRIFT CLASSIFIER'S OWN LOGIC CAN FAIL - sub-step 20.2 of PLAN-2-step-b.md section 3.20, its negative tests.

tools/classify_drift.py gives every divergence between the two trees one of five classes. Its verdicts rest on a
fold and a handful of rules, tested here on SYNTHETIC lines and two synthetic trees in a temporary folder:

  1  the fold: a package pair, the variant names and markers, a cell's alternatives as a set; the orthographic fold
     only when asked for.
  2  classify_pair(): each class reached - variant layer by the package and by orthography, cannot classify,
     substance, one tree behind (one side only, punctuation only, a content word added), missing marker (marker
     words added); and an unrelated pair NEVER reads as the variant layer.
  3  the fold's own sources: a UK-vs-US table row swapped is the variant layer; A3's "Schedule | Exhibit" row is
     ESCALATED, though the fold alone would explain it, and so is any other differing or one-sided row of that table;
     a reversed rule-table entry is not the variant layer, even reversed in variant names alone.
  4  pair_block() and text_units(): every changed line of both sides in exactly one unit.
  5  classify_item(): each parity kind, and a one-tree dictionary row in two synthetic trees - its twin re-spelt
     (variant layer), absent (one tree behind), re-worded (substance), doubled (cannot classify).
  6  THE TESTS CAN FAIL: three mutants - the self-source rule removed, the similarity floor removed, the pure-addition
     rule reading every addition as a marker - are each caught.

    uv run python tests/test_classify_drift.py
"""
import io
import shutil
import sys
import tempfile
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import classify_drift as cd  # noqa: E402
from parity_check import md_tables  # noqa: E402

CHECKS, FAILS = 0, []


def ok(label, cond):
    global CHECKS
    CHECKS += 1
    print(f"  {'PASS' if cond else 'FAIL'}  {label}")
    if not cond:
        FAILS.append(label)


FOLD = cd.Fold([("completion", "closing"), ("authorise", "authorize")])
UNRELATED = ("the parties agree to the following schedule", "an entirely unrelated remark about weather")


def pair_cases(classify):
    """The classify_pair cases against a given function; returns the labels that failed."""
    bad = []
    want = [
        ("package", ("completion shall occur (UK default)", "closing shall occur (US default)"), cd.PERMITTED),
        ("orthography", ("a reorganisation of the offences", "a reorganization of the offenses"), cd.PERMITTED),
        ("unrelated", UNRELATED, cd.CANNOT),
        ("substance", ("the buyer shall pay within ten days", "the buyer shall pay within thirty days"), cd.SUBSTANCE),
        ("one side only", ("a line only one tree holds", None), cd.BEHIND),
        ("punctuation only", ("| notary | a public officer |", "| notary | a public officer. |"), cd.BEHIND),
        ("content word added", ("the agent may act", "the agent may act under a power of attorney"), cd.BEHIND),
        ("marker words added", ("| licence agreement |", "| licence agreement (UK default) |"), cd.MARKER),
    ]
    for label, (a, b), cls in want:
        if classify(FOLD, a, b)[0] != cls:
            bad.append(label)
    return bad


def main():
    print("THE DRIFT CLASSIFIER'S OWN LOGIC - sub-step 20.2, synthetic only")
    print("1  the fold")
    ok("a package pair folds both ways", FOLD("completion") == FOLD("closing"))
    ok("variant names and markers fold", FOLD("UK form (UK default)") == FOLD("US form (US default)"))
    ok("a cell's alternatives compare as a set", FOLD("| colour / color | x |") == FOLD("| color / colour | x |"))
    ok("orthography folds only when asked", FOLD("organisation") != FOLD("organization")
       and FOLD("organisation", True) == FOLD("organization", True))
    ok("the three forms the first run missed fold: -isational, artefact, trade mark",
       FOLD("organisational measures", True) == FOLD("organizational measures", True)
       and FOLD("build artefacts", True) == FOLD("build artifacts", True)
       and FOLD("a registered trade mark", True) == FOLD("a registered trademark", True)
       and FOLD("trade marks", True) == FOLD("trademarks", True)
       and FOLD("a trade  mark", True) == FOLD("a trademark", True))
    ok("a cell giving both forms equals one giving either, once folded",
       FOLD("| trade mark / trademark | x |", True) == FOLD("| trademark | x |", True))
    ok("the dotted forms fold too", FOLD("registered in the U.K. only") == FOLD("registered in the U.S. only"))
    ok("the pronoun 'us' is never counted as a variant marker", not cd.MARKER_TOKEN.findall("let us agree")
       and len(cd.MARKER_TOKEN.findall("the US form, the U.K. form")) == 2)
    ok("orthography never folds a different word", FOLD("four", True) != FOLD("for", True)
       and FOLD("filled", True) != FOLD("filed", True))

    print("2  classify_pair()")
    bad = pair_cases(cd.classify_pair)
    for label in ("package", "orthography", "unrelated", "substance", "one side only", "punctuation only",
                  "content word added", "marker words added"):
        ok(f"{label}", label not in bad)
    ok("the variant layer is reported with the fold that explained it",
       cd.classify_pair(FOLD, "completion", "closing") == (cd.PERMITTED, "package")
       and cd.classify_pair(FOLD, "behaviour", "behavior") == (cd.PERMITTED, "orthography"))

    print("3  the fold's own sources")
    swapped = cd.classify_self_sourced("| Clause | Section |", "| Section | Clause |", "swap")
    ok("a UK-vs-US row with its columns swapped is the variant layer", swapped == (cd.PERMITTED, "column order"))
    a3 = cd.classify_self_sourced("| Schedule | Exhibit |", "| Exhibit / Schedule | Schedule |", "swap")
    ok("A3's Schedule | Exhibit row is escalated", a3[0] in cd.ESCALATED)
    real = cd.Fold([("schedule", "exhibit"), ("schedule", "exhibit / schedule")])   # the pairs the harvest yields
    ok("... though the package fold alone, from the pairs the harvest yields, would call it the variant layer",
       cd.classify_pair(real, "| Schedule | Exhibit |", "| Exhibit / Schedule | Schedule |")[0] == cd.PERMITTED)
    rev = cd.classify_self_sourced("    (r'\\bcolor\\b', 'colour'),", "    (r'\\bcolour\\b', 'color'),", "raw")
    ok("a reversed rule-table entry is not the variant layer", rev[0] != cd.PERMITTED)
    names = cd.classify_self_sourced("    (r'\\bUS\\b', 'UK'),", "    (r'\\bUK\\b', 'US'),", "raw")
    ok("... nor one reversed in variant names alone, which the fold would equate", names[0] != cd.PERMITTED)
    added = cd.classify_self_sourced("| indemnity | indemnification |",
                                     "| indemnification / indemnity | indemnity |", "swap")
    ok("a UK-vs-US row differing by a word one tree added is escalated, never one tree behind",
       added[0] in cd.ESCALATED)
    ok("a UK-vs-US row in one tree only is escalated", cd.classify_self_sourced("| a | b |", None, "swap")[0]
       in cd.ESCALATED)
    gl = ["# x", "## UK vs US English", "| UK English | US English |", "| Clause | Section |", "## other", "| a | b |"]
    marks = cd.self_sourced("references/general-legal.md", gl)
    ok("only the UK-vs-US table's rows are self-sourced, its header row not", marks == {3: "swap"})
    ok("a rule-table entry in a script is self-sourced, its other lines not",
       cd.self_sourced("scripts/x.py", ["X = [", "    (r'\\ba\\b', 'b'),", "]"]) == {1: "raw"})

    print("4  every changed line in exactly one unit")
    la = ["same", "completion occurs", "a line only uk holds", "same too", "the buyer pays ten"]
    lb = ["same", "closing occurs", "same too", "the buyer pays thirty", "a line only us holds", "and another"]
    units = cd.text_units(FOLD, la, lb)
    import difflib
    ops = [o for o in difflib.SequenceMatcher(None, la, lb).get_opcodes() if o[0] != "equal"]
    changed_a, changed_b = sum(o[2] - o[1] for o in ops), sum(o[4] - o[3] for o in ops)
    cov_a, cov_b = sum(u[0] is not None for u in units), sum(u[1] is not None for u in units)
    ok(f"uk lines covered {cov_a} of {changed_a}, us {cov_b} of {changed_b}, none twice",
       cov_a == changed_a and cov_b == changed_b
       and len({u[0] for u in units if u[0]}) == changed_a and len({u[1] for u in units if u[1]}) == changed_b)
    ok("the folded twin is paired with its twin, not by position",
       any(u[0] == 2 and u[1] == 2 and u[2] == cd.PERMITTED for u in units))

    print("5  classify_item()")
    ok("a within-tree single-variant row is a missing marker",
       cd.classify_item({"arm": "within-tree", "kind": "single-variant-row", "key": "k", "detail": "d"},
                        FOLD, {}, md_tables)[0] == cd.MARKER)
    for kind in ("rule-table-length", "signature", "body-differs", "dictionary-row-count"):
        ok(f"{kind} is one tree behind", cd.classify_item({"arm": "cross-tree", "kind": kind, "key": "k",
                                                           "detail": "d"}, FOLD, {}, md_tables)[0] == cd.BEHIND)
    ok("an unknown kind cannot be classified", cd.classify_item({"arm": "x", "kind": "new-kind", "key": "k",
                                                                 "detail": "d"}, FOLD, {}, md_tables)[0] == cd.CANNOT)
    tmp = Path(tempfile.mkdtemp(prefix="test-classify-"))
    try:
        trees = {t: tmp / t for t in ("uk", "us")}
        uk_rows = ["| term | rendering |", "| --- | --- |", "| authorise (UK default) / authorize (US) | to permit |",
                   "| only-uk term | x |", "| reworded term (UK) | to pay within ten days |", "| doubled (UK) | y |"]
        us_rows = ["| term | rendering |", "| --- | --- |", "| authorize (US default) / authorise (UK) | to permit |",
                   "| reworded term (US) | to pay within thirty days |", "| doubled (US) | y |", "| doubled | y |"]
        for t, rows in (("uk", uk_rows), ("us", us_rows)):
            (trees[t] / "references").mkdir(parents=True)
            (trees[t] / "references" / "a.md").write_text("\n".join(rows) + "\n", encoding="utf-8")

        def item(first):
            return {"arm": "cross-tree", "kind": "dictionary-row-missing", "key": f"references/a.md::{first[:48]}",
                    "detail": "row present in only one tree"}
        got = {name: cd.classify_item(item(first), FOLD, trees, md_tables)[0] for name, first in (
            ("re-spelt", "authorise (UK default) / authorize (US)"), ("absent", "only-uk term"),
            ("re-worded", "reworded term (UK)"), ("doubled", "doubled (UK)"))}
        ok("its twin re-spelt -> the variant layer", got["re-spelt"] == cd.PERMITTED)
        ok("no twin -> one tree behind", got["absent"] == cd.BEHIND)
        ok("its twin re-worded -> substance", got["re-worded"] == cd.SUBSTANCE)
        ok("two twins -> cannot classify", got["doubled"] == cd.CANNOT)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("6  the cases catch each mutant")

    def no_self_source(a, b, mode):
        return cd.classify_pair(real, a, b)

    ok("mutant 'self-source rule removed' caught (it would wave A3's row through)",
       no_self_source("| Schedule | Exhibit |", "| Exhibit / Schedule | Schedule |", "swap")[0] not in cd.ESCALATED)
    ok("the marker rule: a marker one tree lacks is never the variant layer",
       cd.classify_pair(FOLD, "| licence agreement |", "| licence agreement (UK default) |")[0] == cd.MARKER
       and cd.classify_pair(FOLD, "| a (UK) / b (US) |", "| b (US) / a (UK) |")[0] == cd.PERMITTED)

    def no_floor(fold, a, b):
        cls, how = cd.classify_pair(fold, a, b)
        return (cd.SUBSTANCE, "") if cls == cd.CANNOT else (cls, how)

    def every_addition_a_marker(fold, a, b):
        cls, how = cd.classify_pair(fold, a, b)
        return (cd.MARKER, "") if cls == cd.BEHIND and a is not None and b is not None else (cls, how)

    ok("mutant 'similarity floor removed' caught", "unrelated" in pair_cases(no_floor))
    ok("mutant 'every addition a marker' caught", "content word added" in pair_cases(every_addition_a_marker))

    print(f"DRIFT CLASSIFIER LOGIC: {CHECKS} check(s), {len(FAILS)} failure(s)")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
