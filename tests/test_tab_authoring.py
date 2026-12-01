# -*- coding: utf-8 -*-
"""test_tab_authoring.py - sub-step 18.5: the tab-authoring rule's detection, and the tab's run properties
(PLAN-2-step-b.md section 3.18, 18.5's own plan).

Invented paragraphs only, through the tree's OWN extraction, per-batch check and apply:

  E  extraction writes `tabs_between` - the rendered tabs with non-blank text on both sides - and nothing on a
     leading or trailing tab, a tab stop, a paragraph with no text, or a table-of-contents entry (step 6's)
  V  `validate_translations.py` names by idx every entry carrying the key whose `en` authors fewer tabs between its
     own text than the key counts (18.7's widening: a tab only at one end counts none, and two source tabs authored
     as one are named), printing `en`'s count or "none"; silent where `en` authors as many, equals its source, or
     carries no key; and its exit code is the exit code of the same notes with the key removed - never a block
  A  apply gives the k-th authored between-text tab the k-th source between-text tab's run properties where the two
     counts agree: an underlined tab keeps its line, two tabs keep their order, a bare source tab gives a bare one,
     a tab stop is not a tab; where the counts differ, and on step 6's table-of-contents entry, as before; a leading
     authored tab takes nothing (Q3 of 2026-11-30)

RED FIRST: against the pin's scripts (668d4ea) E, V and A's carried rows fail - `--scripts` points the suite at them.

    uv run --with lxml python tests/test_tab_authoring.py
    uv run --with lxml python tests/test_tab_authoring.py --variant us
    uv run --with lxml python tests/test_tab_authoring.py --scripts <folder>   # a pinned or mutated copy's scripts
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
# Imported before anything touches stdout: make_fixtures wraps it once, and a second wrapper closes the buffer.
from make_fixtures import docx, p, r  # noqa: E402
from read_receipt import file_receipt  # noqa: E402
from lxml import etree  # noqa: E402

# Run, never imported: a vector or a label outside ASCII must print on any pipe, never crash the report (a planted
# fault was first killed by that crash rather than by an assertion). `reconfigure` mutates stdout in place.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ap = argparse.ArgumentParser()
ap.add_argument("--variant", choices=("uk", "us"), default="uk")
ap.add_argument("--scripts", default=None)
args = ap.parse_args()
SCRIPTS = Path(args.scripts) if args.scripts else ROOT / args.variant / "scripts"
TMP = Path(tempfile.mkdtemp(prefix="s185-tabs-test-"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
TAB = chr(9)
FAIL, CHECKED = [], 0


def ok(label, cond, detail=""):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}" + (f"   ({detail})" if detail and not cond else ""))
    if not cond:
        FAIL.append(label)


TABRUN = "<w:r><w:tab/></w:r>"
U_TAB = '<w:r><w:rPr><w:u w:val="single"/></w:rPr><w:tab/></w:r>'
SHD_TAB = '<w:r><w:rPr><w:shd w:val="clear" w:color="auto" w:fill="D9D9D9"/></w:rPr><w:tab/></w:r>'
HID_TAB = '<w:r><w:rPr><w:webHidden/></w:rPr><w:tab/></w:r>'
STOP = '<w:pPr><w:tabs><w:tab w:val="left" w:pos="4536"/></w:tabs></w:pPr>'
U, SHD, B = frozenset({"u"}), frozenset({"shd"}), frozenset({"b"})

# (key, paragraph XML, the operator's en, tabs_between expected (None = no key), warned?, apply's between tabs)
# apply's between tabs: per delivered between-text tab, the set of its run's rPr children, None for no rPr; None for
# a paragraph apply is not asked about.
CASES = [
    ("grid", p(r("pars alpha"), U_TAB, r("33.33%")), "party alpha" + TAB + "33.33%", 1, False, [U]),
    ("two", p(r("res"), U_TAB, r("beta"), SHD_TAB, r("100")), "item" + TAB + "beta" + TAB + "100", 2, False,
     [U, SHD]),
    ("bare", p(r("nomen"), TABRUN, r("datum")), "name" + TAB + "date", 1, False, [None]),
    ("differ", p(r("gamma"), U_TAB, U_TAB, r("delta")), "gamma en" + TAB + "delta en", 2, True, [None]),
    ("stop", p(r("pars eta"), U_TAB, r("25%"), ppr=STOP), "party eta" + TAB + "25%", 1, False, [U]),
    ("onerun", p('<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">alpha</w:t><w:tab/>'
                 '<w:t xml:space="preserve">beta</w:t></w:r>'), "one" + TAB + "two", 1, False, [B]),
    ("leadbetween", p(U_TAB, r("theta"), SHD_TAB, r("iota")), TAB + "one" + TAB + "two", 1, False, [SHD]),
    ("toc", p(r("1."), HID_TAB, r("Generalia"), HID_TAB, r("4")), "1.General provisions4", 2, False,
     [None, None]),
    ("tocroman", p(r("I."), HID_TAB, r("Prooemium"), HID_TAB, r("iv")), "I.Preamble iv", 2, False, [None, None]),
    ("tocpref", p(r("2."), HID_TAB, r("Annexum"), HID_TAB, r("A-3")), "2.Annex A-3", 2, False, [None, None]),
    ("tocdecl", p(r("res"), TABRUN, r("gamma"), TABRUN, r("12")), "item gamma 12", 2, True, []),
    ("tocdecl2", p(r("3."), TABRUN, r("Finis"), TABRUN, r("9")), "3.End nine", 2, True, []),
    ("blanktail", p(r("pars nu"), TABRUN, r(" ")), "party nu", None, False, []),
    ("blankpiece", p(r("alpha pi"), U_TAB, r("beta pi"), SHD_TAB, r(" ")), "one pi" + TAB + "two pi", 1, False,
     [U]),
    ("rprchange", p(r("xi"), '<w:r><w:rPr><w:u w:val="single"/><w:rPrChange w:id="91" w:author="A" '
                    'w:date="2026-01-01T00:00:00Z"><w:rPr/></w:rPrChange></w:rPr><w:tab/></w:r>', r("omicron")),
     "xi en" + TAB + "omicron en", 1, False, [U]),
    ("tocnl", p(r("5."), TABRUN, r("Exitus"), TABRUN, r("8")), "5.Exit 8" + chr(10), 2, True, []),
    ("notpage", p(r("lambda"), TABRUN, r("mu"), TABRUN, r("civil")), "lambda en mu en civil", 2, True, []),
    ("glued", p(r("pars epsilon"), U_TAB, r("50%")), "party epsilon 50%", 1, True, []),
    ("glued2", p(r("unus"), TABRUN, r("duo"), TABRUN, r("tres")), "one two three", 2, True, []),
    ("same", p(r("ABC-123"), TABRUN, r("XYZ")), "ABC-123XYZ", 1, False, None),
    ("trailen", p(r("pars zeta"), TABRUN, r("10%")), "party zeta 10%" + TAB, 1, True, None),
    ("lead", p('<w:r><w:tab/><w:t xml:space="preserve">textus primus</w:t></w:r>'), "first text", None, False, None),
    ("trail", p('<w:r><w:t xml:space="preserve">nomen ultimum</w:t><w:tab/></w:r>'), "last name", None, False,
     None),
    ("stoponly", p(r("pars kappa"), ppr=STOP), "party kappa", None, False, None),
    # 18.7, the warning widened: a lone leading tab separates nothing; three source tabs authored as two.
    ("leadonly", p(r("pars rho"), TABRUN, r("sigma")), TAB + "party rho sigma", 1, True, None),
    ("threetwo", p(r("unus"), TABRUN, r("duo"), TABRUN, r("tres"), TABRUN, r("quattuor")),
     "one" + TAB + "two" + TAB + "three four", 3, True, None),
    # A blank piece is no text: a tab followed only by a space still separates nothing (a planted fault survived
    # without this case, 2026-12-01).
    ("trailsp", p(r("pars tau"), TABRUN, r("upsilon")), "party tau upsilon" + TAB + " ", 1, True, None),
]
# 18.7: what the warning prints for `en`'s own between-text tabs - "none", or the count where it authors some.
WIDE_K = {"trailen": "none", "leadonly": "none", "differ": "1", "threetwo": "2", "glued": "none", "trailsp": "none"}


def run(script, *a):
    res = subprocess.run(["uv", "run", "--with", "lxml", "python", str(SCRIPTS / script)] + [str(x) for x in a],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(ROOT), env=ENV,
                         timeout=900)
    return res.returncode, res.stdout + res.stderr


LINE = r"^\s+idx (\d+): (\d+) tab\(s\) between text in the source, (none|\d+) in en$"


def warned(out):
    return {int(m.group(1)): int(m.group(2)) for m in re.finditer(LINE, out, re.M)}


def warned_k(out):
    return {int(m.group(1)): m.group(3) for m in re.finditer(LINE, out, re.M)}


def between_tabs(par):
    """Per rendered tab between two pieces of non-blank text: its run's rPr children as a set, or None."""
    seq = []
    for n in par.iter():
        tag = etree.QName(n).localname
        if tag in ("t", "delText") and n.text:
            seq.append(("text", n.text))
        elif tag == "tab" and etree.QName(n.getparent()).localname == "r":
            rpr = n.getparent().find(f"{{{W}}}rPr")
            seq.append(("tab", None if rpr is None else frozenset(etree.QName(k).localname for k in rpr)))
    texts = [i for i, (k, s) in enumerate(seq) if k == "text" and s.strip()]
    if len(texts) < 2:
        return []
    return [v for i, (k, v) in enumerate(seq) if k == "tab" and texts[0] < i < texts[-1]]


src = TMP / "src.docx"
docx(src, "".join(c[1] for c in CASES))
nj = TMP / "paragraphs.json"
rc_x, out_x = run("extract_paragraphs.py", src, nj)

print("=" * 96)
print(f"  18.5 - the tab warning and the tab's run properties, real scripts, {SCRIPTS.parent.name} tree, invented")
print("=" * 96)
if not nj.is_file():   # assert the artefact, not the exit code
    print(f"  VOID - extraction wrote nothing (rc={rc_x})")
    print("  " + out_x[-800:])
    shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(1)
notes = json.loads(nj.read_text(encoding="utf-8"))
ok("every invented paragraph extracted", len(notes) == len(CASES), f"{len(notes)} of {len(CASES)}")
if len(notes) != len(CASES):
    shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(1)

print("\nE  extraction's key")
for (key, _x, _en, want, _w, _a), e in zip(CASES, notes):
    ok(f"{key}: tabs_between {want if want is not None else 'absent'}", e.get("tabs_between") == want,
       f"got {e.get('tabs_between')}")
TOC_ENDS = {"toc": ["1.", "4"], "tocroman": ["I.", "iv"], "tocpref": ["2.", "A-3"], "two": ["res", "100"],
            "tocdecl": ["res", "12"], "tocdecl2": ["3.", "9"], "tocnl": ["5.", "8"]}
for (key, *_rest), e in zip(CASES, notes):
    if key in TOC_ENDS or "toc_ends" in e:
        ok(f"{key}: toc_ends {TOC_ENDS.get(key, 'absent')}", e.get("toc_ends") == TOC_ENDS.get(key),
           f"got {e.get('toc_ends')}")
ok("the two keys are the entry's LAST keys wherever written, tabs_between first",
   all([k for k in e if k in ("tabs_between", "toc_ends")] == list(e)[-len([k for k in e if k in
       ("tabs_between", "toc_ends")]):] and list(e).index("tabs_between") < len(e) for e in notes
       if "tabs_between" in e) and all("tabs_between" in e for e in notes if "toc_ends" in e))

print("\nE2  extraction's page-number test is apply's, vector for vector (the copy must not drift)")
VECTORS = ["4", "12", "147", "iv", "IV", "xii", "Iv", "civil", "dill", "mix", "IL", "A-3", "B.12", "AB-7",
           "A" + chr(0x2013) + "3", "A" + chr(0x2011) + "3", "ABC-3", "3a", "", "x", "A-", "-3"]
try:
    import importlib.util as _iu
    sys.path.insert(0, str(SCRIPTS))

    def _load(name):
        spec = _iu.spec_from_file_location(f"s185_{name}", str(SCRIPTS / f"{name}.py"))
        mod = _iu.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    _xp, _apl = _load("extract_paragraphs"), _load("apply_translations_textmatch")
    differ = [v for v in VECTORS if bool(_xp.is_page_number(v)) != bool(_apl._is_page_number(v))]
    ok(f"{len(VECTORS)} vectors, the two tests agree on every one", not differ, f"differ on {differ}")
except (AttributeError, ImportError, SyntaxError) as exc:
    ok("extraction carries the page-number test", False, f"{type(exc).__name__}: {exc}")

for (key, _x, en, _k, _w, _a), e in zip(CASES, notes):
    e["en"] = en

print("\nV  the per-batch check: named by idx, never an exit code")
vdir, bare = TMP / "v_key", TMP / "v_bare"
vdir.mkdir()
bare.mkdir()
(vdir / "paragraphs.json").write_bytes(json.dumps(notes, ensure_ascii=False, indent=1).encode("utf-8"))
(bare / "paragraphs.json").write_bytes(json.dumps([{k: v for k, v in e.items() if k != "tabs_between"} for e in notes],
                                                  ensure_ascii=False, indent=1).encode("utf-8"))
rc_v, out_v = run("validate_translations.py", vdir / "paragraphs.json")
rc_b, out_b = run("validate_translations.py", bare / "paragraphs.json")
got = warned(out_v)
want = {e["idx"]: e.get("tabs_between") for c, e in zip(CASES, notes) if c[4]}
ok("the entries named are exactly those authoring fewer between-text tabs, each with its count",
   got == want and len(want) == 11, f"named {got}, expected {want}")
got_k = warned_k(out_v)
for key, k in WIDE_K.items():
    idx = next(e["idx"] for c, e in zip(CASES, notes) if c[0] == key)
    ok(f"{key}: en's own between-text tabs printed as {k}", got_k.get(idx) == k, f"got {got_k.get(idx)}")
for key, _x, _en, _k, w, _a in CASES:
    if not w:
        idx = next(e["idx"] for c, e in zip(CASES, notes) if c[0] == key)
        ok(f"{key}: not named", idx not in got)
ok("the exit code is the one the same notes give without the key", rc_v == rc_b and rc_v in (0, 1),
   f"with {rc_v}, without {rc_b}")
ok("nothing is named from notes without the key", warned(out_b) == {})
ok("the verdict counts the named paragraphs", f"NOTE: {len(want)} paragraph(s) with a source tab" in out_v)

print("\nA  apply: the authored tab takes its source tab's run properties, in order, where the counts agree")
nj.write_bytes(json.dumps(notes, ensure_ascii=False, indent=1).encode("utf-8"))
file_receipt(nj, SCRIPTS.parent)
out = TMP / "out.xml"
rc_a, out_a = run("apply_translations_textmatch.py", src, nj, out)
if not out.is_file():
    ok(f"apply wrote its output (rc={rc_a})", False, out_a[-400:])
else:
    ops = list(etree.fromstring(out.read_bytes()).iter(f"{{{W}}}p"))
    ok("every paragraph delivered", len(ops) == len(CASES), f"{len(ops)} of {len(CASES)}")
    if len(ops) == len(CASES):
        for (key, _x, en, _k, _w, exp), op in zip(CASES, ops):
            if exp is None:
                continue
            ok(f"{key}: between-text tabs {[sorted(s) if s else None for s in exp]}", between_tabs(op) == exp,
               f"got {[sorted(s) if s else None for s in between_tabs(op)]}")
        grid = ops[0]
        ok("grid: the English either side delivered, its text runs not underlined",
           "".join(t.text or "" for t in grid.iter(f"{{{W}}}t")) == "party alpha33.33%"
           and all(rr.find(f"{{{W}}}rPr/{{{W}}}u") is None for rr in grid.iter(f"{{{W}}}r")
                   if rr.find(f"{{{W}}}t") is not None))
        lb = ops[[c[0] for c in CASES].index("leadbetween")]
        lead_runs = [t.getparent() for t in lb.iter(f"{{{W}}}tab")][:1]
        ok("leadbetween: no tab before the text carries the between tab's shading",
           all(rr.find(f"{{{W}}}rPr/{{{W}}}shd") is None for rr in lead_runs))
    m = re.search(r"Authored tabs: (\d+) given their source tab's run properties; (\d+) paragraph", out_a)
    ok("apply says how many it gave and where the counts differed: 8 carried (bare ones carry nothing), 2 differing"
       " (differ, threetwo; a lone leading tab authors none between text, so it is not counted)",
       m is not None and (int(m.group(1)), int(m.group(2))) == (8, 2), m.group(0) if m else "no line")

shutil.rmtree(TMP, ignore_errors=True)
print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for f in FAIL:
    print(f"    XX  {f}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
