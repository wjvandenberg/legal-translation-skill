# -*- coding: utf-8 -*-
"""THE PARITY CHECK — the two trees differ only in the permitted variant layer.

Nothing anywhere claims to keep the two packages in step, and that absence is what permits
the drift: the default tree runs 37 spelling rules where the other runs 60 and 34 where the
other runs 91; a tidy-up function takes a variant argument in one tree and hardcodes the UK
answer in the other; a blocking rule cannot see the other variant's spelling of the phrase it
blocks; a sentence in the always-loaded file has its two verbs swapped, corrected in one tree
and never in the other.

TWO ARMS, and the second is the one that matters most.

  CROSS-TREE   the two trees differ only in the permitted variant layer, reached at all four
               places the drift has actually been measured: dictionary rows, script string
               literals, function signatures, rule-table lengths.
  WITHIN-TREE  run inside EACH tree separately. Two assertions: that a row rendering a
               variant-controlled term carries BOTH forms with markers, and that the two
               dictionary layers do not give different answers for the same term.

WHY THE WITHIN-TREE ARM EXISTS. The one instance that reached a client was not one tree being
behind. A sub-dictionary row hardcoded the UK form with no marker while the cross-language
reference in that same package gave both forms correctly -- IDENTICALLY WRONG IN BOTH TREES,
so a cross-tree comparison passes it as clean. A cross-tree check alone would not have caught
the defect that actually shipped.

TWO SPECIFICATION FACTS, both measured, either of which would make a naive check useless:

  * IT MUST COMPARE PROGRAMS, NOT TEXT. The variant conversion reached local variable names,
    so no textual comparison of the two trees can ever come back clean. Comparing them as
    PARSED PROGRAMS is the only reason it can be said that 7 of the 15 differing scripts
    differ in nothing but comments.
  * THE TERM LIST IS HARVESTED FROM THE PACKAGE'S OWN TABLES, never supplied by us, or the
    check measures our expectations instead of the artefact.

A THIRD ARM IS NAMED IN THE ANALYSIS AND DELIBERATELY NOT BUILT HERE: that a US delivery
contains no "Clause" and a UK delivery no "Section". It inspects a DELIVERED DOCUMENT, so it
is not a parity check at all and belongs with the delivered-document checks being built at
step 11.

WHAT THIS DOES NOT DO: it repairs nothing. The reconciliation is deferred item D1. This
measures, and from here on it makes every NEW divergence visible as it is introduced.

Exit codes:  0 = no divergence outside the recorded baseline · 1 = new divergence · 2 = the
check could not run.

    uv run python tools/parity_check.py
    uv run python tools/parity_check.py --write-baseline
    uv run python tools/parity_check.py --full        # list baselined items too
"""
import ast
import io
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
UK, US = ROOT / "uk", ROOT / "us"
BASELINE = ROOT / "tests" / "baselines" / "known-divergences.json"
WRITE = "--write-baseline" in sys.argv
FULL = "--full" in sys.argv

# The permitted variant layer for the scripts, measured: one default flag value in three
# files, nothing more. Anything else in a script is drift until proved otherwise.
VARIANT_TOKENS = re.compile(r"(?i)\b(?:uk|us|british|american|en-?gb|en-?us)\b")

divergences = []          # (arm, kind, key, detail)


def note(arm, kind, key, detail):
    divergences.append({"arm": arm, "kind": kind, "key": key, "detail": detail})


# ---------------------------------------------------------------------------
# ARM 1 — CROSS-TREE
# ---------------------------------------------------------------------------
def norm(node):
    """An AST dump with positions dropped, so formatting and comments cannot register as a
    difference. Docstrings are dropped too: they are prose, and prose differences belong to
    the dictionary-row comparison rather than the program comparison."""
    class Strip(ast.NodeTransformer):
        def visit_Expr(self, n):
            if isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
                return None
            return self.generic_visit(n)
    node = Strip().visit(node)
    return ast.dump(node, annotate_fields=True, include_attributes=False)


def functions(tree):
    return {f.name: f for f in ast.walk(tree) if isinstance(f, (ast.FunctionDef,
                                                                ast.AsyncFunctionDef))}


def signature(f):
    a = f.args
    parts = [x.arg for x in a.posonlyargs + a.args]
    if a.vararg:
        parts.append("*" + a.vararg.arg)
    parts += [x.arg for x in a.kwonlyargs]
    if a.kwarg:
        parts.append("**" + a.kwarg.arg)
    # Default VALUES are the variant layer's own mechanism, so the count is compared, not
    # the values -- a differing default flag is the permitted difference, a differing NUMBER
    # of parameters is not.
    return f"{f.name}({', '.join(parts)})[defaults={len(a.defaults)}+{len(a.kw_defaults)}]"


def rule_tables(tree):
    """Module-level collection literals, by name and LENGTH. This is what catches the
    37-versus-60 and 34-versus-91 spelling-rule drift: the tables have the same name in both
    trees and a different number of entries."""
    out = {}
    for n in tree.body:
        if not isinstance(n, (ast.Assign, ast.AnnAssign)):
            continue
        targets = n.targets if isinstance(n, ast.Assign) else [n.target]
        for t in targets:
            if not isinstance(t, ast.Name):
                continue
            v = n.value
            if isinstance(v, (ast.List, ast.Tuple, ast.Set)):
                out[t.id] = len(v.elts)
            elif isinstance(v, ast.Dict):
                out[t.id] = len(v.keys)
    return out


def string_literals(tree):
    return sorted({n.value for n in ast.walk(tree)
                   if isinstance(n, ast.Constant) and isinstance(n.value, str)
                   and len(n.value) > 3})


def cross_tree_scripts():
    uk_s = {p.name for p in (UK / "scripts").glob("*.py")}
    us_s = {p.name for p in (US / "scripts").glob("*.py")}
    for only, side in ((uk_s - us_s, "uk"), (us_s - uk_s, "us")):
        for n in sorted(only):
            note("cross-tree", "script-only-in-one-tree", f"scripts/{n}", f"present only in {side}")

    for name in sorted(uk_s & us_s):
        try:
            a = ast.parse((UK / "scripts" / name).read_text(encoding="utf-8"))
            b = ast.parse((US / "scripts" / name).read_text(encoding="utf-8"))
        except SyntaxError as e:
            note("cross-tree", "unparseable", f"scripts/{name}", str(e))
            continue

        fa, fb = functions(a), functions(b)
        for n in sorted(set(fa) - set(fb)):
            note("cross-tree", "function-missing", f"scripts/{name}::{n}", "absent from us")
        for n in sorted(set(fb) - set(fa)):
            note("cross-tree", "function-missing", f"scripts/{name}::{n}", "absent from uk")

        for n in sorted(set(fa) & set(fb)):
            if signature(fa[n]) != signature(fb[n]):
                note("cross-tree", "signature", f"scripts/{name}::{n}",
                     f"uk {signature(fa[n])} vs us {signature(fb[n])}")

        ta, tb = rule_tables(a), rule_tables(b)
        for n in sorted(set(ta) & set(tb)):
            if ta[n] != tb[n]:
                note("cross-tree", "rule-table-length", f"scripts/{name}::{n}",
                     f"uk {ta[n]} entries vs us {tb[n]}")
        for n in sorted(set(ta) ^ set(tb)):
            note("cross-tree", "rule-table-missing", f"scripts/{name}::{n}",
                 "table present in only one tree")

        # Programs, not text. A body difference that is NOT explained by a variant token is
        # drift; one that is, is the variant layer doing its job.
        for n in sorted(set(fa) & set(fb)):
            if norm(fa[n]) == norm(fb[n]):
                continue
            sa, sb = set(string_literals(fa[n])), set(string_literals(fb[n]))
            only = (sa ^ sb)
            if only and all(VARIANT_TOKENS.search(s) for s in only):
                continue                       # permitted variant layer
            # Say WHAT differs. The first version reported "0 differing literal(s)" whenever
            # the divergence was structural rather than textual, which reads as "nothing is
            # different" next to a finding that says the bodies differ.
            if only:
                why = f"{len(only)} differing string literal(s), none carrying a variant token"
            else:
                why = ("identical string literals — the bodies differ in STRUCTURE or in "
                       "names, which is what comparing programs rather than text is for")
            note("cross-tree", "body-differs", f"scripts/{name}::{n}", why)


def md_tables(path):
    """Every table row in a markdown file, as (first cell, whole row)."""
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s.startswith("|") or set(s) <= set("|-: "):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if cells:
            rows.append((cells[0], tuple(cells)))
    return rows


# THE VARIANT LAYER, TAUGHT - a permitted difference with its reason, as Wouter ruled (Q3 of 2026-12-04: the
# baseline ends EMPTY, a legitimate difference taught to the checker; Q3 of 2026-12-09: the classifier's fold,
# orthography included, IS the variant layer). Each copy writes a row in its own spelling, its own default first:
# "catalogue (UK default) / catalog (US)" and "catalog (US default) / catalogue (UK)" are ONE row. A row missing
# by its exact first cell is taught only when the classifier, reading both trees, finds exactly one twin whose
# WHOLE row folds equal with as many variant markers - so a twin differing in one word, or one copy carrying a
# marker the other lacks, is still reported. The fold is the classifier's, never a second one written here, and
# the UK-vs-US table, the fold's own source, is never read through it (the classifier's rule).
TAUGHT = {"references": 0, "sub-lexicons": 0}
_FOLD = []


def variant_layer_rows(folder, name, keys):
    """The keys, of those present in one tree only, whose EVERY row has exactly one twin among the other tree's
    unmatched rows - a twin being a row the classifier calls the permitted variant layer AS A WHOLE ROW. Paired by
    the whole row, not the first cell alone: a file may hold a term row and a heading row that fold to one key
    ("completion" and "COMPLETION"), and two rows sharing one key ("LICENCE GRANT" twice, different glosses), and
    only the whole row tells them apart. A row of the UK-vs-US table, the fold's own source, is judged by the
    classifier's own rule for it - columns swapped, nothing folded."""
    if not keys:
        return set()
    from classify_drift import PERMITTED, Fold, classify_item, classify_pair, spelling_pairs, uk_vs_us_firsts
    trees = {"uk": UK, "us": US}
    cache = (str(UK), str(US))                 # the fold belongs to the trees it was harvested from
    if not _FOLD or _FOLD[0][0] != cache:
        pairs = [p for t in trees.values() for p in harvest_variant_terms(t).items()]
        pairs += [p for t in trees.values() for p in spelling_pairs(t)]
        _FOLD[:] = [(cache, Fold(pairs))]
    fold, unmatched = _FOLD[0][1], set(keys)
    rows = {t: md_tables(trees[t] / folder / name) for t in trees}
    line = lambda r: "| " + " | ".join(r) + " |"  # noqa: E731
    taught, claimed = set(), {}               # claimed: (tree, row index) of a twin -> the keys that claimed it
    for k in keys:
        here = "uk" if any(c == k for c, _ in rows["uk"]) else "us"
        there = "us" if here == "uk" else "uk"
        if k in uk_vs_us_firsts(trees[here] / folder / name):
            item = {"arm": "cross-tree", "kind": "dictionary-row-missing", "key": f"{folder}/{name}::{k[:48]}"}
            if classify_item(item, fold, trees, md_tables)[0] == PERMITTED:
                taught.add(k)
            continue
        mine = [r for c, r in rows[here] if c == k]
        twins = [[(there, j) for j, (c2, r2) in enumerate(rows[there]) if c2 in unmatched
                  and classify_pair(fold, line(r), line(r2))[0] == PERMITTED] for r in mine]
        if mine and all(len(t) == 1 for t in twins):
            taught.add(k)
            for t in twins:
                claimed.setdefault(t[0], set()).add(k)
    # ONE TO ONE: a twin claimed by two different keys pairs neither - each is reported again.
    for ks in claimed.values():
        if len(ks) > 1:
            taught -= ks
    return taught


def cross_tree_dictionaries():
    for folder in ("references", "sub-lexicons"):
        uk_f = {p.name for p in (UK / folder).glob("*.md")}
        us_f = {p.name for p in (US / folder).glob("*.md")}
        for only, side in ((uk_f - us_f, "uk"), (us_f - uk_f, "us")):
            for n in sorted(only):
                note("cross-tree", "dictionary-only-in-one-tree", f"{folder}/{n}",
                     f"present only in {side}")
        for name in sorted(uk_f & us_f):
            a = {k: r for k, r in md_tables(UK / folder / name)}
            b = {k: r for k, r in md_tables(US / folder / name)}
            missing = sorted(set(a) - set(b))
            extra = sorted(set(b) - set(a))
            if len(a) != len(b):
                note("cross-tree", "dictionary-row-count", f"{folder}/{name}",
                     f"uk {len(a)} rows vs us {len(b)}")
            taught = variant_layer_rows(folder, name, missing + extra)
            TAUGHT[folder] += len(taught)
            for k in (missing + extra):
                if k in taught:
                    continue
                note("cross-tree", "dictionary-row-missing", f"{folder}/{name}::{k[:48]}",
                     "row present in only one tree")


# ---------------------------------------------------------------------------
# ARM 2 — WITHIN-TREE
# ---------------------------------------------------------------------------
def harvest_variant_terms(tree_root):
    """The variant-controlled term list, taken from the PACKAGE'S OWN table. Supplying our
    own would measure our expectations instead of the artefact."""
    ref = tree_root / "references" / "general-legal.md"
    if not ref.exists():
        return {}
    text = ref.read_text(encoding="utf-8", errors="replace")
    # THE HEADING AND THE COLUMN ORDER BOTH FLIP BETWEEN THE TREES. The UK package says
    # "## UK vs US English" with UK in the first column; the US package says
    # "## US vs UK English" with US first. The first version of this harvester matched only
    # the UK form and assumed UK-first, so it silently returned NOTHING for the US tree and
    # the whole within-tree arm did not run on half the package -- while reporting no
    # failure. Read the header row and normalise, rather than assuming either.
    m = re.search(r"^##\s+(?:UK vs US|US vs UK) English\s*$(.*?)(?=^##\s|\Z)",
                  text, re.S | re.M)
    if not m:
        return {}
    rows, uk_first = [], None
    for line in m.group(1).splitlines():
        s = line.strip()
        if not s.startswith("|") or set(s) <= set("|-: "):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) != 2:
            continue
        head = cells[0].lower()
        if head.startswith(("uk english", "us english")):
            uk_first = head.startswith("uk english")
            continue
        rows.append(cells)
    if uk_first is None:
        return {}
    pairs = {}
    # A FORM IS ITS FIRST "/"-ALTERNATIVE, its gloss dropped. Wouter's ruled row (Q8 of 2026-12-09) gives a word
    # its noun and verb forms - "licence (noun) / license (verb)" - and read whole, that is no single word, so the
    # term the row exists to control silently left the list (sub-step 20.6). The first alternative is the form the
    # row is about; "Exhibit / Schedule" against "Schedule" still pairs schedule with exhibit.
    def form(cell):
        return re.split(r"\s*/\s*", re.sub(r"\s*\(.*?\)\s*", " ", cell))[0].strip().lower()

    for cells in rows:
        left, right = (cells if uk_first else cells[::-1])
        for ukw, usw in zip(re.split(r"\s*,\s*", left), re.split(r"\s*,\s*", right)):
            ukw, usw = form(ukw), form(usw)
            if ukw and usw and ukw != usw and " " not in ukw:
                pairs[ukw] = usw
    return pairs


# A ROW THAT RENDERS ONE FORM BY DESIGN - taught with its reason (Q3 of 2026-12-04), keyed by file and first cell
# in each tree, and filed for Wouter (temp/s1211-questions.md, hop LT - 20.6, Q10). Each is a NAME fixed by a
# standard form, not a variant choice: marking the other variant's form beside it would tell the translator to
# rename a document or a defined term.
# The exemption names the ONE form it permits: any other single-form term in the same row is still reported.
SINGLE_BY_DESIGN = {
    ("references/trading-capital-markets.md", "schedule"): (
        "schedule", "the ISDA Schedule - a document of the ISDA architecture, named so in both variants"),
    ("references/energy-infrastructure.md", "construction schedule / programme"): (
        "programme", "FIDIC's defined term, the Programme - a standard form's name, not a spelling choice"),
    ("references/energy-infrastructure.md", "construction schedule / program"): (
        "program", "the same row in the US copy, which spells FIDIC's term 'program' (filed, Q10)"),
}
INHERITED = []       # header-less rows read through the file's previous table's column - printed, never silent
BOTH_MARKED = []     # single-form alternatives the ROW ITSELF marks "(both variants ...)" - printed every run

# A FORM THE ROW ITSELF SAYS IS THE SAME IN BOTH VARIANTS (sub-step 20.7; filed for Wouter, temp/s1211-questions.md,
# hop LT - 20.7, Q14). Some rows render a variant-controlled WORD in a sense the variant choice does not govern: a
# statute's "Section" (never a "Clause", in either variant), an insurer's "indemnity" (never "indemnification"), a
# timetable's "schedule" (never an "exhibit"). Adding the other form there would tell the translator something false.
# The marker lives IN THE ROW, where the translating model reads it, never in a list here - and it covers only the
# ALTERNATIVE it glosses: "Article / Section (both variants)" permits "section"; "Section / Article (both variants)"
# does not. It must OPEN its parenthesis, so a gloss that merely mentions both variants is not a marker.
BOTH_VARIANTS = re.compile(r"\(\s*both variants\b[^()]*\)", re.I)


def alternatives(cell):
    """A rendering cell's alternatives, each compared WHOLE: (the forms, those the row marks as both variants').
    PARENTHESES ARE DROPPED BEFORE THE CELL IS SPLIT on "/" and ";" (sub-step 20.7). Until then the split came
    first, so a marker holding a slash - "Schedule (US/UK) / Annex" - was cut into "Schedule (US" and "UK)", the
    gloss was never removed, and the row was never read: 8 single-form rows hid that way, 6 of them a US copy's
    "Schedule" with no "Exhibit"."""
    c = BOTH_VARIANTS.sub(" \x00 ", cell)
    while re.search(r"\([^()]*\)", c):     # innermost first, until none is left: "(Directive (EU) 2016/943)"
        c = re.sub(r"\([^()]*\)", " ", c)   # stripped once would leave "(Directive  2016/943)" behind
    forms, marked = [], set()
    for a in re.split(r"\s*/\s*|\s*;\s*", c):
        both = "\x00" in a
        a = re.sub(r"\s+", " ", a.replace("\x00", " ")).strip().lower()
        if a:
            forms.append(a)
            if both:
                marked.add(a)
    return forms, marked
EXEMPT = []          # the single-form rows SINGLE_BY_DESIGN exempted, printed every run
UNREAD = []          # tables the within-tree arm could not read: (tree, path, header) - printed, never silent


def rendering_rows(path):
    """Each table row as (first cell, (first cell, THE RENDERING CELL, ...the rest)) - the rendering cell being the
    column whose HEADER names the English, wherever it stands. Until sub-step 20.6 the arm read the SECOND column
    of every table: right in a sub-lexicon ("Dutch | English"), wrong in a reference, whose English is the FIRST
    column ("Correct English term | Usage / meaning") - so in the references it read the meaning text and the
    "Avoid" column, flagged "Infringement by Third Parties; Indemnification" (what NOT to write) as a rendering,
    and never read the term the row renders. A table with no column headed "English" is not read, and is
    reported in UNREAD rather than skipped in silence."""
    out, col, last = [], None, None
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for k, line in enumerate(lines):
        s = line.strip()
        if not s.startswith("|"):
            if s:                       # a blank line does not end a table: one lexicon resumes its rows after one
                col = None
            continue
        if set(s) <= set("|-: "):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        nxt = lines[k + 1].strip() if k + 1 < len(lines) else ""
        if nxt.startswith("|") and set(nxt) <= set("|-: "):           # a header row
            heads = [c.lower() for c in cells]
            found = [i for i, h in enumerate(heads)
                     if ("english" in h or h == "output") and not h.startswith("avoid")]
            col = last = found[0] if found else -1
            if col == -1:
                UNREAD.append((path.parent.parent.name, f"{path.parent.name}/{path.name}", " | ".join(cells)))
            continue
        if col is None:              # rows with no header row: one lexicon resumes a table after a note - the
            col = last               # file's previous table's column; with none before it, reported, not read
            if col is None:
                UNREAD.append((path.parent.parent.name, f"{path.parent.name}/{path.name}", "(no header row)"))
                col = -1
            else:
                INHERITED.append((path.parent.parent.name, f"{path.parent.name}/{path.name}", k + 1, col + 1))
        if col < 0 or col >= len(cells):
            continue
        out.append((cells[0], (cells[0], cells[col]) + tuple(cells[1:col] + cells[col + 1:])))
    return out


def within_tree(tree_root, label):
    terms = harvest_variant_terms(tree_root)
    if not terms:
        note("within-tree", "no-term-list", f"{label}/references/general-legal.md",
             "the UK vs US table could not be harvested — this arm has NOT run")
        return 0

    # (a) a row rendering a variant-controlled term must carry BOTH forms.
    single = 0
    for folder in ("references", "sub-lexicons"):
        for p in sorted((tree_root / folder).glob("*.md")):
            if p.name == "general-legal.md" and folder == "references":
                continue
            for first, row in rendering_rows(p):
                # THE RENDERING COLUMN ONLY, not the whole row. Searching the whole row
                # fired 1,521 times, overwhelmingly on commentary that merely mentions a
                # term -- and a control with that false-positive rate is one a reviewer
                # starts skimming, which is the failure mode this project has already
                # diagnosed in the skill's own validators. The defect that shipped was in
                # what a row RENDERS, so that is what is asserted.
                if len(row) < 2:
                    continue
                # EXACT ALTERNATIVES ONLY. Substring matching on the rendering column still
                # fired 1,344 times and was ~99% wrong, because the variant mapping governs
                # the STRUCTURAL use of a word, not every compound term of art containing
                # it: "non-compete clause", "warranty and indemnity insurance" and
                # "completion accounts" are the same in both variants. So the rendering is
                # split into its alternatives and each is compared WHOLE.
                alts, marked = alternatives(row[1])
                # SYMMETRIC, IN BOTH DIRECTIONS. The assertion is that a row rendering a
                # variant-controlled term carries BOTH forms -- so a US-only rendering is a
                # defect exactly as a UK-only one is.
                #
                # The first version tested one direction only, and that is not a
                # near-miss: THE INSTANCE THAT ACTUALLY SHIPPED IS THE OTHER DIRECTION. The
                # Polish general-legal row for the continental section symbol renders
                # "section / paragraph" -- the US word, no UK word, no marker -- inside the
                # UK tree. A one-directional check flagged two other rows in that very file
                # and walked straight past the one that reached a client.
                for ukw, usw in terms.items():
                    has_uk, has_us = ukw in alts, usw in alts
                    if has_uk == has_us:
                        continue
                    present, absent = (ukw, usw) if has_uk else (usw, ukw)
                    by_design = SINGLE_BY_DESIGN.get((f"{folder}/{p.name}", first))
                    if by_design and by_design[0] == present:
                        EXEMPT.append(f"{label}/{folder}/{p.name}::{first} ({present})")
                        continue
                    if present in marked:
                        BOTH_MARKED.append(f"{label}/{folder}/{p.name}::{first} ({present})")
                        continue
                    wrong_tree = (label == "uk" and has_us) or (label == "us" and has_uk)
                    note("within-tree", "single-variant-row",
                         f"{label}/{folder}/{p.name}::{first[:40]}",
                         f"renders {present!r} as a whole alternative without {absent!r}"
                         + ("  — and it is the OTHER variant's form, in this tree"
                            if wrong_tree else ""))
                    single += 1
                    break

    # (b) the two dictionary layers must not give DIFFERENT ANSWERS for the same term.
    ref_rows = {}
    for p in (tree_root / "references").glob("*.md"):
        for first, row in md_tables(p):
            ref_rows.setdefault(first.strip().lower(), set()).add(" | ".join(row[1:]).lower())
    for p in sorted((tree_root / "sub-lexicons").glob("*.md")):
        for first, row in md_tables(p):
            k = first.strip().lower()
            if k not in ref_rows:
                continue
            sub = " | ".join(row[1:]).lower()
            for ukw, usw in terms.items():
                sub_uk = re.search(rf"\b{re.escape(ukw)}\b", sub)
                sub_us = re.search(rf"\b{re.escape(usw)}\b", sub)
                ref_has_both = any(re.search(rf"\b{re.escape(ukw)}\b", r)
                                   and re.search(rf"\b{re.escape(usw)}\b", r)
                                   for r in ref_rows[k])
                if ref_has_both and (bool(sub_uk) != bool(sub_us)):
                    note("within-tree", "layers-disagree",
                         f"{label}/sub-lexicons/{p.name}::{first[:40]}",
                         "the sub-dictionary gives one form where the reference gives both")
                    break
    return len(terms)


# ---------------------------------------------------------------------------
def main():
    if not UK.exists() or not US.exists():
        print("CANNOT RUN — one of the variant trees is missing.")
        return 2

    print("=" * 100)
    print("PARITY CHECK — the two trees differ only in the permitted variant layer")
    print("=" * 100)

    cross_tree_scripts()
    cross_tree_dictionaries()
    n_uk = within_tree(UK, "uk")
    n_us = within_tree(US, "us")
    print(f"  variant-controlled terms harvested from the package's own table: "
          f"uk {n_uk} · us {n_us}")
    print(f"  rows paired through the variant layer (taught, Q3 of 2026-12-04 and of 2026-12-09): "
          f"references {TAUGHT['references']} · sub-lexicons {TAUGHT['sub-lexicons']}")
    print(f"  single-form rows permitted by design, each with its reason in SINGLE_BY_DESIGN: {len(EXEMPT)}")
    for x in EXEMPT:
        print(f"      {x}")
    print(f"  single-form alternatives the row itself marks '(both variants)' - a sense, not a variant choice: "
          f"{len(BOTH_MARKED)}")
    for x in BOTH_MARKED:
        print(f"      {x}")
    print(f"  header-less tables read through the file's previous table's column: {len(INHERITED)}")
    for tree, where, at, col in INHERITED:
        print(f"      {tree}/{where}: from line {at}, column {col}")
    print(f"  tables the within-tree arm cannot read (no column headed English): {len(UNREAD)}")
    for tree, where, head in UNREAD:
        print(f"      {tree}/{where}: {head}")

    # THE BASELINE KEY INCLUDES THE DETAIL, and that is not fussiness. Keying on
    # key+kind alone meant a divergence that got WORSE still matched its baseline entry
    # and was silently suppressed: a rule table drifting from 34-vs-91 to 34-vs-92 is the
    # same key and the same kind. A baseline that hides a known divergence deepening is
    # worse than no baseline, because it reads as "no new drift".
    def ident(d):
        return d["key"] + "|" + d["kind"] + "|" + d["detail"]

    known = set()
    if BASELINE.exists():
        known = {ident(d)
                 for d in json.loads(BASELINE.read_text(encoding="utf-8"))["divergences"]}

    fresh = [d for d in divergences if ident(d) not in known]
    baselined = [d for d in divergences if ident(d) in known]

    by_kind = {}
    for d in divergences:
        by_kind.setdefault((d["arm"], d["kind"]), []).append(d)
    print()
    for (arm, kind), items in sorted(by_kind.items()):
        new = sum(1 for d in items if ident(d) not in known)
        print(f"  {arm:<12} {kind:<28} {len(items):>4} total · {new:>4} NEW")

    if WRITE:
        BASELINE.parent.mkdir(parents=True, exist_ok=True)
        BASELINE.write_text(json.dumps({
            "_what": "Divergences between the two trees that were already present when the "
                     "parity check was built. The check fails only on divergences NOT in "
                     "this list, which is what makes 'the drift cannot grow while the "
                     "repair waits' true rather than aspirational.",
            "_repair": "Deferred item D1 reconciles these. As it lands, entries come OUT of "
                       "this file. When the file is empty the check has teeth with no "
                       "baseline at all.",
            "_not_an_excuse": "A divergence is baselined only because it EXISTS today, never "
                              "because it is acceptable. Anything the check cannot "
                              "positively classify is reported, never folded on a guess.",
            "count": len(divergences),
            "divergences": sorted(divergences, key=lambda d: (d["arm"], d["kind"], d["key"])),
        }, indent=1), encoding="utf-8")
        print(f"\n  baseline written: {BASELINE.relative_to(ROOT)} ({len(divergences)} entries)")
        return 0

    print()
    print("=" * 100)
    if fresh:
        print(f"  FAIL — {len(fresh)} divergence(s) NOT in the recorded baseline:")
        for d in fresh[:30]:
            print(f"      [{d['arm']}/{d['kind']}] {d['key']}")
            print(f"          {d['detail']}")
        if len(fresh) > 30:
            print(f"      ... and {len(fresh) - 30} more")
        print()
        print("  A new divergence means the two trees have moved apart since the baseline.")
        print("  Fix it in the branch that introduced it — do not add it to the baseline.")
        return 1
    print(f"  PASS — no divergence outside the recorded baseline "
          f"({len(baselined)} known, awaiting D1).")
    if FULL:
        for d in baselined:
            print(f"      [{d['arm']}/{d['kind']}] {d['key']}")
    print("=" * 100)
    return 0


if __name__ == "__main__":
    sys.exit(main())
