# -*- coding: utf-8 -*-
"""classify_drift.py - sub-step 20.2 of PLAN-2-step-b.md section 3.20:
EVERY DIVERGENCE GIVEN A CLASS BEFORE ANYONE EDITS.

The two skill trees differ in two populations, and both are classed here, each into ONE of five classes:

  permitted variant layer   the difference IS the UK/US variant layer: equal once the variant is folded away
  missing marker            a row renders a variant-controlled term in one form only, with no marker
  one tree behind           present in one tree and absent from the other, or a non-variant change carrying no words
  substance                 the same line or row in both trees, differing in WORDS the variant does not explain
  cannot classify           the pairing itself is not demonstrable, so no class can be given

The last two are ESCALATED to Wouter at 20.3 and never folded (decision 3 of 2026-08-05; section 3.3's Must not).

POPULATION 1 - THE PARITY ITEMS: every entry of tests/baselines/known-divergences.json (the 493 the parity check
holds), each classed by its kind: a within-tree single-variant row is a missing marker; a rule-table length, a
signature, a row count and a script body are code or count drift held in one tree; a dictionary row present in only
one tree is looked for in the other tree's same file by its FOLDED first cell - one counterpart whose whole row folds
equal is the variant layer (the row was only re-ordered or re-spelt), one counterpart differing in words is
substance, none is one tree behind, more than one is cannot classify.

POPULATION 2 - THE TEXT: every differing file of the two trees, line against line (difflib, the measure section
3.20 records as 1,919 changed line-pairs). Each changed block is paired AFTER folding, so a line the variant explains
finds its twin; each unit is then classed: one side only -> one tree behind; equal folded -> permitted variant layer;
folded similarity under SAME_LINE -> cannot classify; the same words -> one tree behind (punctuation, spacing, markup);
words only ADDED in one tree -> missing marker when they are marker words alone ("UK", "default"...), else one tree
behind; words that differ both ways -> substance. Every changed line of both trees lands in exactly one unit, and
that is asserted.

THE FOLD - taken from the PACKAGE'S OWN TABLES, never supplied here, or the class would measure our expectations:
the UK-vs-US table of each tree's references/general-legal.md (harvested by the parity check's own reader) and the
spelling tables of both trees' post_process.py and quality_check.py; the variant names (uk, us, british, american,
en-gb, en-us) read as one token; a marker like "(UK default)" dropped; a table cell's "/"-separated alternatives
compared as a set. THEN, COUNTED APART because it is ours and not the package's, the ORTHOGRAPHIC fold: the UK/US
spelling correspondences (-ise/-ize, -our/-or, -ence/-ense, -ll-/-l-, -ogue/-og, -tre/-ter, trade mark/trademark,
a short named list), nothing that changes a word's meaning. AND THE FOLD'S OWN SOURCES ARE NEVER READ THROUGH IT:
a row of the UK-vs-US table is compared with its columns swapped, and a rule-table entry as written, or the row A3
found wrong would explain itself.

A PLANTED CONTROL, every run: one unrelated line pair, one variant-only pair and one word-changed pair are classed
beside the real ones, and must land in cannot classify, permitted variant layer and substance; and the UK-vs-US row
A3 found wrong ("Schedule | Exhibit" against "Exhibit / Schedule | Schedule") must be escalated. Else the run is VOID.

Both trees are read from a git revision (--rev, default HEAD) into a temporary folder, removed at the end; nothing is
written to uk/ or us/. The trees are the published skill's own text, so a key or a location may be printed; nothing
from the corpus is read.

    uv run python tools/classify_drift.py                 # the class counts, both populations
    uv run python tools/classify_drift.py --list          # and every escalated unit, by file and line
    uv run python tools/classify_drift.py --json temp/s1209_classes.json

Exit 0: every item and every changed line classed and the control landed. 2: VOID.
"""
import argparse
import ast
import difflib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

CLASSES = ("permitted variant layer", "missing marker", "one tree behind", "substance", "cannot classify")
PERMITTED, MARKER, BEHIND, SUBSTANCE, CANNOT = CLASSES
ESCALATED = (SUBSTANCE, CANNOT)
SAME_LINE = 0.5            # folded similarity below which two lines are not shown to be one line changed
VTOKEN = re.compile(r"\b(?:uk|us|british|american|en-gb|en-us)\b|\bu\.[ks]\.")
# The MARKER count reads the raw line, case-sensitively, so the pronoun "us" is never counted as a variant name.
MARKER_TOKEN = re.compile(r"\b(?:UK|US|British|American|en-GB|en-US)\b|\bU\.[KS]\.")
MARKERS = (re.compile(r"\(\s*v(?:\s+(?:default|form|spelling|english|only))?\s*\)"), re.compile(r"\bv\s+default\b"),
           re.compile(r"\bv\s*:"))
SPELLING_TABLES = {"post_process.py": ("UK_SPELLING", "US_SPELLING"),
                   "quality_check.py": ("US_SPELLINGS", "UK_SPELLINGS_INV")}
WORD_PATTERN = re.compile(r"^\\b([A-Za-z]+)\\b$")
# Words that, added alone, only mark a variant: a line gaining nothing else has lost (or gained) its MARKER.
MARKER_WORDS = {"v", "default", "variant", "english", "form", "spelling", "only", "s"}
# THE ORTHOGRAPHIC FOLD - the UK/US SPELLING correspondences, and nothing that changes a word's meaning. It is ours,
# not the package's, so every unit it explains is counted apart ("by orthography") for Wouter to see (20.3). Each rule
# folds BOTH sides the same way, so a false merge needs one tree to hold one word and the other a different word that
# the same rule folds to the same key.
ORTHO_RULES = tuple((re.compile(a), b) for a, b in (
    (r"(?<=[a-z]{2})iz(e|es|ed|ing|ation|ations|ational|ationally|er|ers|able)$", r"is\1"),
    (r"(?<=[a-z])yz(e|es|ed|ing|er|ers)$", r"ys\1"),
    (r"^([a-z]{3,})our(s|ed|ing|able|ably|ite|ites|hood|ful|less|er|ers)?$", r"\1or\2"),
    (r"^(off|def|lic|pret)ence(s)?$", r"\1ense\2"),
    (r"([ea])ll(ed|ing|er|ers|or|ors)$", r"\1l\2"),
    (r"^(catal|dial|anal|prol|epil|monol)ogue(s)?$", r"\1og\2"),
    (r"^(cent|met|lit|theat|fib)re(s|d)?$", r"\1er\2"),
))
ORTHO_WORDS = {"instalment": "installment", "instalments": "installments", "wilful": "willful", "wilfully": "willfully",
               "skilful": "skillful", "fulfil": "fulfill", "fulfils": "fulfills", "fulfilment": "fulfillment",
               "enrol": "enroll", "enrols": "enrolls", "enrolment": "enrollment", "judgement": "judgment",
               "judgements": "judgments", "acknowledgement": "acknowledgment", "ageing": "aging",
               "programme": "program", "programmes": "programs", "artefact": "artifact", "artefacts": "artifacts"}
# One correspondence is two words in one variant: the UK "trade mark" against the US "trademark". Joined first.
ORTHO_PHRASES = ((re.compile(r"\btrade\s+(marks?)\b"), r"trade\1"),)


def ortho(word):
    word = ORTHO_WORDS.get(word, word)
    for rx, to in ORTHO_RULES:
        word = rx.sub(to, word)
    return word


# ---------------------------------------------------------------------------------------------- the fold

class Fold:
    """The variant layer, folded away. `pairs` are (form, form) word or phrase pairs from the package's tables."""

    def __init__(self, pairs):
        parent = {}

        def find(x):
            while parent.setdefault(x, x) != x:
                x = parent[x]
            return x
        for a, b in pairs:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)
        self.canon = {x: find(x) for x in list(parent)}
        self.words = {k: v for k, v in self.canon.items() if " " not in k and k != v}
        phrases = sorted((k for k in self.canon if " " in k and self.canon[k] != k), key=len, reverse=True)
        self.phrase = re.compile(r"\b(?:" + "|".join(map(re.escape, phrases)) + r")\b") if phrases else None

    def __call__(self, line, orthography=False):
        s = VTOKEN.sub("v", line.lower())
        for m in MARKERS:
            s = m.sub(" ", s)
        if self.phrase:
            s = self.phrase.sub(lambda m: self.canon[m.group(0)], s)
        s = re.sub(r"[a-z]+", lambda m: self.words.get(m.group(0), m.group(0)), s)
        if orthography:
            for rx, to in ORTHO_PHRASES:
                s = rx.sub(to, s)
            s = re.sub(r"[a-z]+", lambda m: ortho(m.group(0)), s)
        if s.strip().startswith("|"):
            cells = [" / ".join(sorted({a.strip() for a in c.split("/")})) for c in s.strip().strip("|").split("|")]
            s = "| " + " | ".join(cells) + " |"
        return re.sub(r"\s+", " ", s).strip()


def words(s):
    return Counter(re.findall(r"[a-z0-9]+", s))


def classify_pair(fold, a, b):
    """One unit of the text population: a line of each tree (None where a tree has none). Returns (class, how):
    how is "package" or "orthography" for the variant layer - which fold explained it; for one tree behind, "one side
    only", "markup only" or "words added"; and "" otherwise."""
    if a is None or b is None:
        return BEHIND, "one side only"
    marked = len(MARKER_TOKEN.findall(a)) != len(MARKER_TOKEN.findall(b))
    if fold(a) == fold(b):                     # equal once folded - unless one tree carries a marker the other lacks
        return (MARKER, "") if marked else (PERMITTED, "package")
    fa, fb = fold(a, True), fold(b, True)
    if fa == fb:
        return (MARKER, "") if marked else (PERMITTED, "orthography")
    if difflib.SequenceMatcher(None, fa, fb, autojunk=False).ratio() < SAME_LINE:
        return CANNOT, ""
    wa, wb = words(fa), words(fb)
    if wa == wb:
        return BEHIND, "markup only"           # punctuation, spacing or markup only
    gained = (wb - wa) if not (wa - wb) else (wa - wb) if not (wb - wa) else None
    if gained is not None:                     # a pure addition in one tree
        return (MARKER, "") if set(gained) <= MARKER_WORDS else (BEHIND, "words added")
    return SUBSTANCE, ""


def pair_block(fold, la, lb, raw_a=(), raw_b=()):
    """Pair a changed block after folding: lines the fold makes equal are paired first, the rest zipped in order,
    leftovers one-sided. Returns [(i or None, j or None)] covering every line of both sides exactly once. A line whose
    index is in raw_a / raw_b is the fold's own source and is paired as written, never folded."""
    fa = [x.strip() if k in raw_a else fold(x, True) for k, x in enumerate(la)]
    fb = [x.strip() if k in raw_b else fold(x, True) for k, x in enumerate(lb)]
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, fa, fb, autojunk=False).get_opcodes():
        n = max(i2 - i1, j2 - j1)
        for k in range(n):
            out.append((i1 + k if i1 + k < i2 else None, j1 + k if j1 + k < j2 else None))
    return out


# THE FOLD'S OWN SOURCES ARE NEVER READ THROUGH THE FOLD. The fold is harvested from general-legal.md's UK-vs-US
# table and from the scripts' spelling tables, so a row of either, folded, explains ITSELF: a UK row "Schedule |
# Exhibit" and a US row "Exhibit / Schedule | Schedule" fold equal, and A3's named defect reads as the variant layer.
# So a row of that table is compared with its columns swapped and no word folded, and a rule-table entry with no
# word folded - a second reader, never a changed one (.claude/rules/verification.md, the third of the five).
TABLE_SECTION = re.compile(r"^##\s+(?:UK vs US|US vs UK) English\s*$")
RULE_ENTRY = re.compile(r"""^\s*\(\s*r?['"]""")
NO_FOLD = Fold([])


def self_sourced(name, lines):
    """{line index: "swap" | "raw"} for the lines the fold itself is harvested from."""
    out = {}
    if name == "references/general-legal.md":
        inside = False
        for k, line in enumerate(lines):
            if line.startswith("#"):
                inside = bool(TABLE_SECTION.match(line))
            elif inside and line.strip().startswith("|") and set(line.strip()) - set("|-: "):
                if not line.strip().strip("|").strip().lower().startswith(("uk english", "us english")):
                    out[k] = "swap"        # a header row is not a fold source: the harvest skips it too
    if name.startswith("scripts/"):
        out.update({k: "raw" for k, line in enumerate(lines) if RULE_ENTRY.match(line)})
    return out


def classify_self_sourced(a, b, mode):
    """A self-sourced pair: equal with the columns swapped (the table) or as written (a rule entry) is the variant
    layer; anything else is classed as any pair is, with NO word folded."""
    if a is not None and b is not None and mode == "swap":
        ca = [c.strip() for c in a.strip().strip("|").split("|")]
        cb = [c.strip() for c in b.strip().strip("|").split("|")]
        norm = lambda c: frozenset(x.strip().lower() for x in re.split(r"\s*/\s*", c))  # noqa: E731
        if len(ca) == len(cb) == 2 and (norm(ca[0]), norm(ca[1])) == (norm(cb[1]), norm(cb[0])):
            return PERMITTED, "column order"
    if mode == "raw":                          # a rule-table entry: as written, nothing folded
        if a is None or b is None:
            return BEHIND, "one side only"
        return (PERMITTED, "as written") if a.strip() == b.strip() else (SUBSTANCE, "")
    if a is None or b is None:                 # a UK-vs-US table row in one tree only: the fold's own source differs
        return CANNOT, ""
    cls, how = classify_pair(NO_FOLD, a, b)
    return (cls, how) if cls == CANNOT else (SUBSTANCE, "")   # any other difference in the source: always escalated


def text_units(fold, a_lines, b_lines, name=""):
    """Every changed unit of one file: (uk line no. or None, us line no. or None, class, how), 1-based."""
    units = []
    mark_a, mark_b = self_sourced(name, a_lines), self_sourced(name, b_lines)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a_lines, b_lines, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        raw_a = {k - i1 for k in mark_a if i1 <= k < i2}
        raw_b = {k - j1 for k in mark_b if j1 <= k < j2}
        for i, j in pair_block(fold, a_lines[i1:i2], b_lines[j1:j2], raw_a, raw_b):
            a = a_lines[i1 + i] if i is not None else None
            b = b_lines[j1 + j] if j is not None else None
            mode = (mark_a.get(i1 + i) if i is not None else None) or (mark_b.get(j1 + j) if j is not None else None)
            units.append((i1 + i + 1 if i is not None else None, j1 + j + 1 if j is not None else None)
                         + (classify_self_sourced(a, b, mode) if mode else classify_pair(fold, a, b)))
    return units


def line_pairs(a_lines, b_lines):
    """Section 3.20's measure: per changed block, the larger side's line count."""
    return sum(max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in
               difflib.SequenceMatcher(None, a_lines, b_lines, autojunk=False).get_opcodes() if tag != "equal")


# ---------------------------------------------------------------------------------------------- the parity items

def uk_vs_us_firsts(path):
    """The first cells of the rows of a file's UK-vs-US table (none where the file has no such table)."""
    if not path.is_file():
        return set()
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    firsts = {lines[k].strip().strip("|").split("|")[0].strip()
              for k in self_sourced("references/general-legal.md", lines)}
    return {f for f in firsts if not f.lower().startswith(("uk english", "us english")) and set(f) - set("-: ")}


def classify_item(item, fold, trees, md_tables):
    """One parity item -> (class, reason)."""
    arm, kind, key = item["arm"], item["kind"], item["key"]
    if arm == "within-tree" and kind == "single-variant-row":
        other = "OTHER variant's form" in item["detail"]
        return MARKER, "a single-variant row" + (" carrying the other variant's form" if other else "")
    if kind in ("rule-table-length", "signature", "body-differs"):
        return BEHIND, f"code held in one tree's form ({kind})"
    if kind == "dictionary-row-count":
        return BEHIND, "a row count, the sum of its file's one-tree rows"
    if kind == "dictionary-row-missing":
        path, first = key.split("::", 1)
        rows = {t: md_tables(trees[t] / path) for t in ("uk", "us")}
        have = [t for t in ("uk", "us") if any(c[:48] == first for c, _ in rows[t])]
        if len(have) != 1:
            return CANNOT, f"the row's first cell is found in {len(have)} trees, not one"
        here, there = have[0], ("us" if have[0] == "uk" else "uk")
        matching = [r for c, r in rows[here] if c[:48] == first]
        if len(matching) > 1:
            return CANNOT, f"{len(matching)} rows of the {here} tree share the key's 48 characters"
        row = matching[0]
        # A row of the UK-vs-US table is the fold's own source, never read through the fold: its twin is the row
        # whose first cell is this row's SECOND (the trees put their own variant first), matched as written.
        source = row[0] in uk_vs_us_firsts(trees[here] / path)
        if source:
            twins = [r for c, r in rows[there] if len(row) > 1 and len(r) > 1
                     and (NO_FOLD(c) == NO_FOLD(row[1]) or NO_FOLD(r[1]) == NO_FOLD(row[0]))]
        else:
            twins = [r for c, r in rows[there] if fold(c, True) == fold(row[0], True)]
        if not twins:
            if source:                         # the fold's own source differing between the trees: escalated
                return CANNOT, f"a UK-vs-US table row in the {here} tree only, no twin found in the {there} tree"
            return BEHIND, f"the row is in the {here} tree only; no row of the {there} tree folds to its term"
        if len(twins) > 1:
            return CANNOT, f"{len(twins)} rows of the {there} tree fold to its term"
        a, b = "| " + " | ".join(row) + " |", "| " + " | ".join(twins[0]) + " |"
        cls, how = classify_self_sourced(a, b, "swap") if source else classify_pair(fold, a, b)
        if cls == CANNOT or (source and cls != PERMITTED):
            cls = SUBSTANCE                    # one row in both trees, differing - always escalated in the source
        return cls, {PERMITTED: f"its twin differs only by the variant layer ({how})",
                     MARKER: "its twin differs only by a variant marker",
                     BEHIND: "its twin differs only in punctuation, markup or words one tree added",
                     SUBSTANCE: "its twin differs in words the variant does not explain"}[cls]
    return CANNOT, f"a kind this classifier has no rule for: {kind}"


# ---------------------------------------------------------------------------------------------- reading the package

def spelling_pairs(tree):
    pairs = []
    for name, tables in SPELLING_TABLES.items():
        p = tree / "scripts" / name
        if not p.is_file():
            continue
        for node in ast.parse(p.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", None) in tables for t in node.targets):
                for entry in ast.literal_eval(node.value):
                    m = WORD_PATTERN.match(entry[0])
                    if m and re.fullmatch(r"[A-Za-z]+", entry[1]):
                        pairs.append((m.group(1).lower(), entry[1].lower()))
    return pairs


CONTROL = (("the parties agree to the following schedule", "an entirely unrelated remark about weather", CANNOT),
           ("| authorise (UK default) / authorize (US) | consent |",
            "| authorize (US default) / authorise (UK) | consent |", PERMITTED),
           ("the buyer shall pay within ten days", "the buyer shall pay within thirty days", SUBSTANCE))
# A fourth, for the fold's own source: the UK-vs-US table row A3 found wrong must NOT read as the variant layer.
CONTROL_SELF = ("| Schedule | Exhibit |", "| Exhibit / Schedule | Schedule |")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--list", action="store_true", help="print every escalated unit, by file and line")
    ap.add_argument("--json", help="write every classed item and unit to this file")
    args = ap.parse_args()
    from drift_probe import materialise
    from parity_check import BASELINE, harvest_variant_terms, md_tables

    rev = subprocess.run(["git", "rev-parse", "--short", args.rev], cwd=str(ROOT), capture_output=True,
                         check=True).stdout.decode().strip()
    print(f"SUB-STEP 20.2 - every divergence given one of five classes  [rev {rev}]")
    print("=" * 110)
    tmp = Path(tempfile.mkdtemp(prefix="classify-drift-"))
    void, record = [], {"rev": rev, "items": [], "units": []}
    try:
        trees = {}
        for t in ("uk", "us"):
            trees[t] = tmp / t
            n = materialise(rev, t, trees[t])
            print(f"  tree {t}: {n} files read from {rev}")
        harvested = {t: harvest_variant_terms(trees[t]) for t in trees}
        spelled = {t: spelling_pairs(trees[t]) for t in trees}
        pairs = [(a, b) for t in trees for a, b in harvested[t].items()] + [p for t in trees for p in spelled[t]]
        fold = Fold(pairs)
        print(f"  the fold, from the package's own tables: general-legal.md pairs uk {len(harvested['uk'])} · us "
              f"{len(harvested['us'])}; spelling-table pairs uk {len(spelled['uk'])} · us {len(spelled['us'])}; "
              f"{len(fold.words)} word forms and {len(fold.canon) - len(fold.words)} others folded")
        if not harvested["uk"] or not harvested["us"]:
            void.append("a tree's UK-vs-US table could not be harvested - the fold would be half a fold")

        # the planted control
        got = [classify_pair(fold, a, b)[0] for a, b, _ in CONTROL]
        got.append(classify_self_sourced(*CONTROL_SELF, "swap")[0] in ESCALATED)
        want = [c for _, _, c in CONTROL] + [True]
        print(f"  CONTROL: {sum(g == w for g, w in zip(got, want))} of {len(want)} planted pairs landed where "
              f"planted (cannot classify, permitted variant layer, substance; the table's wrong row escalated)")
        if got != want:
            void.append(f"the planted pairs landed in {got}, not {want}")

        # population 1
        base = json.loads(Path(BASELINE).read_text(encoding="utf-8"))
        by_kind, by_class = defaultdict(Counter), Counter()
        for item in base["divergences"]:
            cls, why = classify_item(item, fold, trees, md_tables)
            by_kind[(item["arm"], item["kind"])][cls] += 1
            by_class[cls] += 1
            record["items"].append({"key": item["key"], "kind": item["kind"], "class": cls, "why": why})
        n_items = len(base["divergences"])
        print("-" * 110)
        print(f"  POPULATION 1 - the parity items: {sum(by_class.values())} of {n_items} classed "
              f"(the baseline says {base['count']})")
        for (arm, kind), c in sorted(by_kind.items()):
            print(f"    {arm:11} {kind:24} {sum(c.values()):4}: " + " · ".join(f"{k} {c[k]}" for k in CLASSES if c[k]))
        print("    by class: " + " · ".join(f"{k} {by_class[k]}" for k in CLASSES))
        if sum(by_class.values()) != n_items or n_items != base["count"]:
            void.append("not every parity item was classed")

        # population 2
        names = sorted(str(p.relative_to(trees["uk"])).replace("\\", "/")
                       for p in trees["uk"].rglob("*") if p.is_file())
        both = [n for n in names if (trees["us"] / n).is_file()]
        measured, by_folder, units_total, lines = 0, defaultdict(Counter), Counter(), {"uk": 0, "us": 0}
        covered, hows = {"uk": 0, "us": 0}, Counter()
        differing = 0
        for name in both:
            a_b, b_b = (trees["uk"] / name).read_bytes(), (trees["us"] / name).read_bytes()
            if a_b == b_b:
                continue
            differing += 1
            la, lb = a_b.decode("utf-8", "replace").splitlines(), b_b.decode("utf-8", "replace").splitlines()
            measured += line_pairs(la, lb)
            for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, la, lb, autojunk=False).get_opcodes():
                if tag != "equal":
                    lines["uk"] += i2 - i1
                    lines["us"] += j2 - j1
            folder = name.split("/")[0] if "/" in name else name
            for i, j, cls, how in text_units(fold, la, lb, name):
                by_folder[folder][cls] += 1
                units_total[cls] += 1
                hows[how] += cls in (PERMITTED, BEHIND)
                covered["uk"] += i is not None
                covered["us"] += j is not None
                record["units"].append({"file": name, "uk": i, "us": j, "class": cls, "how": how})
        print("-" * 110)
        print(f"  POPULATION 2 - the text: {differing} of {len(both)} files differ · {measured} changed line-pairs "
              f"(section 3.20's measure) · {sum(units_total.values())} classed units covering {covered['uk']} of "
              f"{lines['uk']} changed uk lines and {covered['us']} of {lines['us']} changed us lines")
        for folder, c in sorted(by_folder.items()):
            print(f"    {folder:14} {sum(c.values()):5}: " + " · ".join(f"{k} {c[k]}" for k in CLASSES if c[k]))
        print("    by class: " + " · ".join(f"{k} {units_total[k]}" for k in CLASSES))
        print(f"    the variant layer's {units_total[PERMITTED]}, by fold: the package's own tables "
              f"{hows['package']} · the orthographic correspondences {hows['orthography']} · the UK-vs-US table's "
              f"column order {hows['column order']}")
        print(f"    one tree behind's {units_total[BEHIND]}: a line in one tree only {hows['one side only']} · "
              f"punctuation or markup only {hows['markup only']} · words added in one tree {hows['words added']}")
        if covered != lines:
            void.append(f"the units cover {covered} of the changed lines {lines}")

        residue = sum(v for k, v in units_total.items() if k != PERMITTED)
        escalated = sum(units_total[k] for k in ESCALATED) + sum(by_class[k] for k in ESCALATED)
        print("-" * 110)
        print(f"  THE RESIDUE 7c WAITS ON: {residue} of {sum(units_total.values())} text units the variant layer does "
              f"not explain ({units_total[SUBSTANCE] + units_total[CANNOT]} of them escalated)")
        print(f"  ESCALATED TO 20.3 (substance + cannot classify): {escalated} - parity items "
              f"{by_class[SUBSTANCE] + by_class[CANNOT]}, text units {units_total[SUBSTANCE] + units_total[CANNOT]}")
        if args.list:
            print("-" * 110)
            for it in record["items"]:
                if it["class"] in ESCALATED:
                    print(f"    item  {it['class']:16} {it['key']}  - {it['why']}")
            for u in record["units"]:
                if u["class"] in ESCALATED:
                    print(f"    text  {u['class']:16} {u['file']}  uk {u['uk']} · us {u['us']}")
        record.update(by_class=dict(by_class), units_by_class=dict(units_total), residue=residue,
                      measured_line_pairs=measured, void=void)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        print(f"  temporary folder removed: {not tmp.exists()}")
    if args.json:
        Path(args.json).write_text(json.dumps(record, indent=1), encoding="utf-8", newline="\n")
    print("=" * 110)
    if void:
        print("VOID - " + "; ".join(void))
        return 2
    print("RESULT: every parity item and every changed line classed, the control landed")
    print("CLASSIFICATION COMPLETE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
