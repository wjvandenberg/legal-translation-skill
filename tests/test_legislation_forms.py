"""test_legislation_forms.py - sub-step 3.4 of phase 3: two more forms of a citation of legislation (PLAN-3-cowork-test.md
section 3; register G12; PLAN-2-step-b.md section 3.23, item 4).

ON INVENTED SENTENCES ONLY - the SHAPE of the 2026-12-09 Cowork run's citations, never its text. Each sentence is put
to both readers of the shared legislation tail: lexicon_compliance's 'Article N' warning and quality_check's
internal-reference rule (`check_article_refs`). What each arm asserts:

  1  the post-positive form, an abbreviation after the number - `Article 6 GDPR` - silent in both
  2  the range form - `Articles 15 to 22 of the GDPR`, and `through` - silent in both
  3  the forms already silent stay silent: `Article 6 of the GDPR`, `Articles 15 and 22 of the GDPR`
  5  sub-step 3.23, 'et seq.' and a subdivision in brackets: `Article 13(2)(b) of the GDPR`, `Article 15 et seq. of the
     GDPR` - silent in both; the same two forms of this Agreement's own articles still fire
  4  the controls: an internal reference still fires in both - a bare `Article 7`, `Article 7 of this Agreement`, a
     range ending on this Agreement, and a range that is not a citation at all (`Articles 7 to the Client`)

RED FIRST: against main before 3.4 (--scripts, a copy of main's scripts), arms 1 and 2 fail. Prints the invented
sentences only.

    uv run --with lxml python tests/test_legislation_forms.py
    uv run --with lxml python tests/test_legislation_forms.py --variant us
    uv run --with lxml python tests/test_legislation_forms.py --scripts <folder>   # e.g. main's, for RED
"""
import argparse
import importlib.util
import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--variant", choices=("uk", "us"), default="uk")
ap.add_argument("--scripts", default=None)
args = ap.parse_args()
SCRIPTS = Path(args.scripts) if args.scripts else ROOT / args.variant / "scripts"
from lxml import etree  # noqa: E402

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
FAIL, CHECKED = [], 0


def load(name):
    sys.path.insert(0, str(SCRIPTS))
    try:
        spec = importlib.util.spec_from_file_location(f"s34_{name}", SCRIPTS / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.path.remove(str(SCRIPTS))


LC = load("lexicon_compliance")
QC = load("quality_check")
ARTICLE_N = LC._HAND_KEPT["article-n"][1]


def doc(text):
    root = etree.fromstring(f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t xml:space="preserve">'
                            f'</w:t></w:r></w:p></w:body></w:document>'.encode("utf-8"))
    next(root.iter(f"{{{W}}}t")).text = text
    return root


def lc_fires(text):
    return ARTICLE_N.search(text) is not None


def qc_fires(text):
    return bool(QC.check_article_refs(doc(text), False))


def ok(label, cond):
    global CHECKED
    CHECKED += 1
    print(f"  {'OK  ' if cond else 'XX  '} {label}")
    if not cond:
        FAIL.append(label)


print("=" * 96)
print(f"SUB-STEP 3.4 - two more forms of a citation of legislation  [{args.variant}]"
      + (f"  scripts: {args.scripts}" if args.scripts else ""))
print("=" * 96)
SILENT = {
    "1": ("Personal data is processed under Article 6 GDPR.", "Transfers follow Article 46 GDPR and Article 102 TFEU."),
    "2": ("The data subject has the rights in Articles 15 to 22 of the GDPR.",
          "The rights in Articles 15 through 22 of the GDPR apply."),
    "3": ("Personal data is processed under Article 6 of the GDPR.",
          "The data subject has the rights in Articles 15 and 22 of the GDPR."),
    "5": ("The notice holds the points of Article 13(2)(b) of the GDPR.", "The rights in Article 15 et seq. of the GDPR apply.",
          "Processing rests on Article 6(1)(f) GDPR."),
}
NAMES = {"1": "the post-positive form", "2": "the range form", "3": "the forms already silent",
         "5": "a subdivision in brackets, and et seq."}
for arm in ("1", "2", "3", "5"):
    print(f"\n{arm}  {NAMES[arm]}: silent in both")
    for s in SILENT[arm]:
        if arm != "2":
            ok(f"lexicon_compliance silent: {s}", not lc_fires(s))
        ok(f"quality_check silent: {s}", not qc_fires(s))
print("\n4  the controls: an internal reference fires in both")
for s in ("The Contractor acts under Article 7.", "The Contractor acts under Article 7 of this Agreement.",
          "Notice follows Article 7(2)(b) of this Agreement.", "The duties in Article 7 et seq. of this Agreement apply."):
    ok(f"lexicon_compliance fires: {s}", lc_fires(s))
    ok(f"quality_check fires: {s}", qc_fires(s))
for s in ("The duties in Articles 7 to 9 of this Agreement apply.", "Notice under Articles 7 to the Client is due."):
    ok(f"quality_check fires: {s}", qc_fires(s))

print("\n" + "=" * 96)
print(f"  {CHECKED} check(s), {len(FAIL)} failure(s)")
for f in FAIL:
    print(f"    XX  {f}")
print("=" * 96)
sys.exit(1 if FAIL else 0)
