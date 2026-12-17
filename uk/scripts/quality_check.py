"""Comprehensive quality check for translated legal documents.

Checks (all must pass zero for delivery):
 1. Missing spaces between adjacent w:t elements
 2. Definition boundary spacing ("Xmeans" etc.)
 3. Double punctuation (::, .., ,,)
 4. Terminology/lexicon violations
 5. Standalone "Financing" (not "Project Financing")
 6. Duplicate words (within and across elements)
 7. Missing/broken quotes on defined terms
 8. Italian remnants (words and full paragraphs)
 9. Title/header issues
10. Word order issues ("X existing and future")
11. Spelling violations against the active variant (variant uk flags US spellings, variant us flags UK)
12. Article for internal cross-references (post_process rewrites it to Clause under uk, Section under us)
13. "that precedes"/"that follows" remnants (including plural "that precede")
14. Truncation detection (sentences cut mid-thought)
15. Formatting: bold on definitions, spurious italic, line breaks in definitions
16. Numbering: level jumps, orphaned sub-items
17. Definition alphabetical order verification

Usage:
    python quality_check.py <document.xml> [--verbose] [--with-source <paragraphs.json>]

The --with-source flag enables truncation detection by comparing English length
against the Italian source stored in paragraphs.json. It also lets the spurious-italic
rule (15) read which runs the notes DECLARE italic, as post_process's pass reads them:
a declared run is no finding.
"""
import sys
import os
import json
import re
from collections import Counter
from lxml import etree

# Import the shared per-language marker module from the same scripts/ folder.
# NO .pyc INSIDE A SHIPPED TREE. Python writes bytecode beside the module it imported,
# so the sibling import below would put `scripts/__pycache__/` into the operator's
# INSTALLED skill -- and the release packager zips this tree. The guard must precede the
# import: set afterwards it has already missed its moment. Register I-18's family, found
# on branch 7 slice 3 when a fifth script gained a sibling import and
# tools/precommit_gate.py check 6 caught the .pyc on that very commit. Four other
# scripts had been doing it unguarded for months, which is why the check that guards
# this is tests/test_no_bytecode_in_tree.py -- it DISCOVERS the importers by reading the
# tree, so caller N+1 is covered without anybody adding a row.
sys.dont_write_bytecode = True
_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)


def _sibling_integrity_exit(name, exc):
    """A sibling module this script imports is missing or cut short: a broken install, which SKILL.md rule 6
    answers by re-installing. So the banner and the exit 3 this script prints for its OWN truncation - never a
    raw traceback and exit 1, and never a gate's costume. Only ImportError (deleted, or cut before the names it
    is asked for) and SyntaxError (cut mid-statement) arrive here: a broader class would dress a real defect as
    a broken install - and an ImportError about some OTHER module, raised inside the sibling, is that sibling's
    defect, so it is raised as it is."""
    if isinstance(exc, ImportError) and exc.name not in (None, os.path.splitext(name)[0]):
        raise exc
    bar = "=" * 60
    for line in ("", bar, "[skill] FILE INTEGRITY CHECK FAILED — script truncated.",
                 f"  File: {os.path.join(os.path.dirname(os.path.abspath(__file__)), name)}",
                 f"  Needed by: {os.path.basename(__file__)} ({type(exc).__name__}: {exc})",
                 "  Re-install the skill from the .skill / .zip archive.", bar, ""):
        print(line, file=sys.stderr)
    sys.exit(3)


try:
    from source_language_markers import (  # noqa: E402
        remnant_hits,
        bare_month_hits,
        detect_language,
        TARGET_LANGUAGE,
        UNSPACED_TARGETS,
        declared_target,
        english_only,
        is_supported_language,
        unspaced,
        SUPPORTED_LANGUAGES,
        not_supported,
        resolve_source_language,
    )
except (ImportError, SyntaxError) as _exc:  # deleted, or cut short: a broken install, SKILL.md rule 6
    _sibling_integrity_exit('source_language_markers.py', _exc)

# TWO SIBLINGS ASKED, NEVER COPIED (register G12; sub-step 14.11). The internal-reference rule asks
# lexicon_compliance's own legislation look-ahead - one test, so the two scripts cannot disagree on what cites
# legislation - and the spurious-italic rule asks post_process's own reader of the operator's notes, the question
# register B1's fix put to them. Neither has a fallback: a missing or cut-short sibling is a broken install.
try:
    from lexicon_compliance import ART_LEGISLATION_FOLLOWS  # noqa: E402
except (ImportError, SyntaxError) as _exc:  # deleted, or cut short: a broken install, SKILL.md rule 6
    _sibling_integrity_exit('lexicon_compliance.py', _exc)
try:
    from post_process import (load_declared_notes, _notes_norm, _declared_italic, source_repeats,  # noqa: E402
                              repeat_allowed, repeats_within, repeats_across)
except (ImportError, SyntaxError) as _exc:  # deleted, or cut short: a broken install, SKILL.md rule 6
    _sibling_integrity_exit('post_process.py', _exc)


def _sibling_cut_short(name, exc):
    """True when importing the sibling `name` failed because it is PRESENT BUT CUT SHORT: a SyntaxError (cut
    mid-statement - the whole file is compiled before any of it runs), or an ImportError that is not a
    ModuleNotFoundError and names the sibling itself (cut cleanly before the names asked of it). A sibling that
    is simply MISSING - a ModuleNotFoundError naming it - is not, so a fallback designed for a partial install
    still runs; and an ImportError about some OTHER module, raised inside a whole sibling, is that sibling's
    defect, not an install's."""
    if isinstance(exc, SyntaxError):
        return True
    return (isinstance(exc, ImportError) and not isinstance(exc, ModuleNotFoundError)
            and exc.name == os.path.splitext(name)[0])


# SUB-STEP 17.2: extraction's style resolver, asked only with --styles. A MISSING sibling (a partial install)
# leaves both None and --styles says so; a CUT-SHORT one is a broken install, SKILL.md rule 6.
try:
    from extract_paragraphs import read_style_cascade, styles_give  # noqa: E402
except (ImportError, SyntaxError) as _exc:
    if _sibling_cut_short('extract_paragraphs.py', _exc):
        _sibling_integrity_exit('extract_paragraphs.py', _exc)
    if not (isinstance(_exc, ModuleNotFoundError) and _exc.name == 'extract_paragraphs'):
        raise
    read_style_cascade = styles_give = None


def _check_self_integrity():
    """Detect install-time truncation. Whole-file scan tolerates null-padding."""
    try:
        with open(os.path.abspath(__file__), 'r', encoding='utf-8') as f:
            content = f.read()
    except OSError:
        return
    if '\n# === SKILL FILE COMPLETE ===' not in content:
        msg = (
            "\n" + "=" * 60 + "\n"
            "[skill] FILE INTEGRITY CHECK FAILED — script truncated.\n"
            f"  File: {os.path.abspath(__file__)}\n"
            f"  Size: {len(content):,} bytes (sentinel marker missing).\n"
            "  Re-install the skill from the .skill / .zip archive.\n"
            "  Step 9 is MANDATORY — do not deliver while this script is\n"
            "  truncated. Either re-install or block delivery until\n"
            "  quality_check.py runs cleanly.\n"
            + "=" * 60 + "\n"
        )
        print(msg, file=sys.stderr)
        sys.exit(3)


# Run the integrity check at module-import time so callers (including
# auto-invokers) discover truncation before any work begins.
#
# THIS CALL USED TO SIT AT THE BOTTOM OF THE FILE, BELOW `__main__`, and the
# comment above it made this same claim while the code did the opposite: Python
# executes top to bottom, so the entire quality check ran and printed before the
# guard was reached. It was the only one of the twenty scripts placed that way —
# the other nineteen already call it here, which is why this is a move back to
# the house pattern rather than a new idea.
#
# AND IT REPAIRS THE DOCUMENTED DIAGNOSTIC, WITH ONE MEASURED LIMIT.
# `skill-docs/08-aux-and-quality.md` tells the operator to run this script with
# `--help` to see whether the guard fires. From the bottom of the file that could
# never work: argparse handles `--help` and exits first, so the check looked clean
# however truncated the install was. Measured across every truncation point that
# leaves a file Python can still compile: 0 of 29 fired before this move, 31 of 31
# fire after it.
#
# THE LIMIT IS REAL AND NO PLACEMENT FIXES IT. Python compiles the whole module
# before executing any of it, so where truncation leaves invalid syntax the guard
# is unreachable wherever it sits — the operator gets a SyntaxError traceback
# instead of a diagnosis. Both outcomes are safe, because nothing runs either way;
# they differ only in whether the message names the cause. Deep cuts to this file
# tend not to compile and shallow ones do, which is the OPPOSITE of the pattern
# measured on extract_paragraphs.py — the behaviour is a property of where the cut
# lands in a particular file, not a general rule.
_check_self_integrity()

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

# ======================================================================
# CONFIGURATION
# ======================================================================

TERM_VIOLATIONS = [
    'Financing Agreement', 'Financing Bank', 'Business Register', 'Lien Assets',
    'Partial Invalidity', 'cash line', 'Cash line', 'revolving line', 'credit lines',
    'credit line', 'Domicile Election', 'election of domicile', 'Election of Domicile',
    'which intervenes as', 'who intervenes as', 'intervenes as',
    'by universal or singular title',
    'Deed of Establishment', 'Deed of Creation', 'deed of creation',
    'Deed of Constitution of Pledge', 'deed of constitution',
    'plants and works existing and future',
    'Description of Financing',
    'stipulated',
]

US_SPELLINGS = [
    (r'\bauthorize\b', 'authorise'), (r'\bauthorized\b', 'authorised'),
    (r'\bAuthorization\b', 'Authorisation'), (r'\bAUTHORIZATION\b', 'AUTHORISATION'),
    (r'\bauthorization\b', 'authorisation'),
    (r'\brecognize\b', 'recognise'), (r'\brecognized\b', 'recognised'),
    (r'\borganize\b', 'organise'), (r'\borganized\b', 'organised'),
    (r'\borganization\b', 'organisation'),
    (r'\bfavor\b', 'favour'), (r'\bhonor\b', 'honour'), (r'\bcenter\b', 'centre'),
    (r'\bdefense\b', 'defence'), (r'\bfulfill\b', 'fulfil'),
    (r'\bfulfillment\b', 'fulfilment'),
    (r'\bjudgment\b', 'judgement'), (r'\bjudgments\b', 'judgements'),
    (r'\bJudgment\b', 'Judgement'),
    (r'\backnowledgment\b', 'acknowledgement'),
    (r'\butilize\b', 'utilise'), (r'\butilized\b', 'utilised'),
    (r'\bcanceled\b', 'cancelled'), (r'\banalyze\b', 'analyse'),
    # Long-tail US→UK doublets flagged under --variant uk (added rev45b).
    # Limited to truly bidirectional doublets — see post_process.py
    # UK_SPELLING table for the rationale (excludes check, tire, curb, story,
    # while, among, learned, inquire, aging as false-friend or non-flip cases).
    (r'\bplow\b', 'plough'), (r'\bplows\b', 'ploughs'),
    (r'\bplowing\b', 'ploughing'), (r'\bplowings\b', 'ploughings'),
    (r'\bplowed\b', 'ploughed'),
    (r'\baluminum\b', 'aluminium'),
    (r'\bmaneuver\b', 'manoeuvre'), (r'\bmaneuvers\b', 'manoeuvres'),
    (r'\bmaneuvered\b', 'manoeuvred'), (r'\bmaneuvering\b', 'manoeuvring'),
    (r'\bmold\b', 'mould'), (r'\bmolds\b', 'moulds'), (r'\bmolded\b', 'moulded'),
    (r'\bskeptic\b', 'sceptic'), (r'\bskeptical\b', 'sceptical'),
    (r'\bskepticism\b', 'scepticism'),
]

LEGISLATION_KW = [
    'Civil Code', 'Legislative Decree', 'D.P.R.', 'Law No.', 'Law no.',
    'Royal Decree', 'Ministerial Decree', 'Regulation (EU)', 'Banking Act',
    'decreto legislativo', 'Codice Civile', 'D.Lgs.', 'D.L.',
    'T.U.B.', 'T.U.F.', 'Decree No.', 'Decree no.',
    'Consolidated Banking', 'Consolidated Financial', 'Presidential Decree',
]

# Italian words that should not appear (excluding OK-listed contexts)
ITALIAN_WORDS = [
    r'\bdella\b', r'\bdelle\b', r'\bdello\b', r'\bdegli\b',
    r'\bnella\b', r'\bnelle\b', r'\bnello\b', r'\bnegli\b', r'\bnel\b',
    r'\balla\b', r'\balle\b', r'\ballo\b', r'\bagli\b',
    r'\bsulla\b', r'\bsulle\b', r'\bsullo\b', r'\bsugli\b',
    r'\bche\b', r'\bogni\b', r'\bsuo\b', r'\bsua\b',
    r'\bciascun[oa]?\b', r'\bpresente\b', r'\bsecondo\b',
    r'\bai sensi\b', r'\bfermo restando\b',
    r'\bcontratto\b', r'\bsociet[aà]\b', r'\bgaranzia\b',
    r'\bcessione\b', r'\bipoteca\b', r'\bpegno\b',
    r'\bcrediti\b', r'\bconto\b', r'\bbanca\b',
    r'\bcinquanta per cento\b', r'\bcinquanta\b',
    r'\bprecedente\b', r'\bsuccessivo\b',
    r'\bParti\b', r'\bParte\b',
]

# Contexts that are OK even though they contain Italian-looking words
# NOTE: this constant is currently unused (live whitelist lives in
# source_language_markers.WHITESPACE_OK_CONTEXTS). Kept for reference;
# specific bank/institution names removed to avoid signalling.
OK_CONTEXTS = [
    'S.p.A.', 'S.r.l.', 'per cent', 'per annum', 'inter alia', 'pari passu',
    'pro rata', 'bona fide', 'Gazzetta Ufficiale',
    'D.P.R.', 'Codice Civile',
    'Decreto Legislativo', 'decreto legislativo',
    'Agenzia delle Entrate', 'Conservatoria', 'Camera di Commercio',
    'Comune di', 'Provincia di', 'Tribunale di', 'delle Imprese',
    'della Repubblica', 'del Registro', 'Registro delle Imprese',
    'Notaio', 'notaio', 'Repertorio', 'Raccolta',
    'Contratto di Finanziamento',  # sometimes kept in Italian as proper noun
    'the Parties', 'the Party', 'Counterparty', 'Counterparties',
    'Third Party', 'third party',
]

# Dangling endings that suggest truncation
TRUNCATION_ENDINGS = [
    r'\bthe\s*$', r'\bof\s*$', r'\band\s*$', r'\bin\s*$', r'\bto\s*$',
    r'\bfor\s*$', r'\bwith\s*$', r'\bby\s*$', r'\bfrom\s*$', r'\bor\s*$',
    r'\bas\s*$', r'\bat\s*$', r'\bon\s*$', r'\bthat\s*$', r'\bwhich\s*$',
    r'\bunder\s*$', r'\bpursuant\s*$', r'\bwithout\s*$',
    r'\bany\s*$', r'\beach\s*$', r'\bsuch\s*$', r'\bthis\s*$',
    r'\bshall\s*$', r'\bwill\s*$', r'\bmay\s*$',
    r'\ba\s*$', r'\ban\s*$',
]
# A PARAGRAPH WRITTEN IN CAPITALS IS CUT OFF IN CAPITALS (sub-step 14.9.6). The endings above are
# matched in lower case, so "... SHALL NOT BE LIABLE FOR" was never flagged. Folding case for every
# paragraph would flag "Schedule A", "Part A" and "the Will"; so the endings are read in capitals only
# where every cased letter of the paragraph is a capital, and never the lone article, which in
# capitals reads as a label ("SCHEDULE A"), nor "may" and "will", which in capitals are as often the
# month and the noun ("... DAY OF MAY", "... MY LAST WILL"): mixed case tells those apart by the
# capital letter, and capitals cannot.
CAPS_SKIP_ENDINGS = (r'\ba\s*$', r'\bmay\s*$', r'\bwill\s*$')

# List-connective whitelist: "; and", ", and", "; or", ", or" and "; and/or" are
# legal-English list connectives, NOT truncation. Short-circuits the truncation flag
# without weakening detection of genuine truncations (which lack the ;/, prefix).
# `and/or` came last, register G3: the pattern stopped one character short of it, so
# a list item ending "; and/or" read as a sentence cut off on "or".
LIST_CONNECTOR_RE = re.compile(r'(?:[;,]\s*)(?:and\s*/\s*or|and|or)\s*$', re.IGNORECASE)

# Terminal punctuation, for the source-side test the dangling-ending rule needs.
# A source paragraph that itself ends mid-sentence cannot have a faithful English
# rendering that ends on a full stop, so the rule must not read the English's
# dangling ending as damage the translator did. Register G11.
TERMINAL_PUNCT = tuple('.!?:;。！？"\')]}”’')

# EXECUTION-BLOCK LEAD-IN. A formulaic opener whose grammatical object IS the
# signature block below it, so it ends on a preposition BY DESIGN. Register G5.
#
# Both conditions are required, and the second is what keeps the exemption narrow:
# an ordinary sentence that merely ends on "of" is untouched unless it also
# carries an execution keyword. The residual cost is stated rather than hidden --
# a real sentence containing "signed" AND ending on "of" is silenced. The
# alternative would key on the paragraph's POSITION inside an execution block,
# which this check cannot see, and G5 is LOW severity precisely because of that
# trade. Measured on the recorded corpus: silences exactly the three findings on
# the one document the register attests, and nothing on the other twelve workdirs.
SIG_LEADIN_RE = re.compile(
    r'\b(?:sign(?:ed|ature)|execut(?:ed|ion)|on\s+behalf|behalf\s+of|'
    r'witness(?:ed|es)?|duly\s+authoris|duly\s+authoriz|as\s+a\s+deed|'
    r'in\s+the\s+presence)\b', re.IGNORECASE)
SIG_TAIL_RE = re.compile(r'\b(?:of|by|for)\s*$', re.IGNORECASE)

# ======================================================================
# CHECK FUNCTIONS
# ======================================================================

# Elements that RENDER a break between two runs, so no space character is needed
# between them. `w:tab` here means a rendered tab CHARACTER; a `w:tab` inside
# `w:pPr/w:tabs` is a tab STOP and is excluded below, which is the distinction the
# OOXML rules draw and the trap a naive iteration falls into.
BREAK_TAGS = frozenset((f'{{{W}}}tab', f'{{{W}}}br', f'{{{W}}}cr'))


def check_spacing(root, verbose, target=TARGET_LANGUAGE):
    """Check 1: Missing spaces between adjacent w:t elements. Into Chinese or Japanese (`target`,
    phase 5) a seam touching a letter of that script is none: words stand without spaces there.

    WALKS THE PARAGRAPH IN DOCUMENT ORDER, NOT JUST ITS w:t ELEMENTS. Register G10.
    Collecting only the w:t elements makes what sits BETWEEN two runs invisible, so
    a party grid laid out as `Party A` <w:tab/> `Party B` -- entirely ordinary in a
    signature block -- read as two adjacent runs with nothing between them and was
    reported as a missing space. Branch 5 gave `quality_check` an exit code, so that
    false positive stopped being a wasted glance and started stopping the run.

    THIS IS A CONVERGENCE, NOT A WIDENING. `validate_apply._paragraph_applied_text`
    already treats `w:tab` AND `w:br` as whitespace separators when it joins a
    paragraph, and its docstring documents this very mechanism as a false positive
    it had to fix. One check in the package saw what sits between two runs and
    another did not; they now agree. Restricting the fix to tabs alone would leave
    the identical false positive on a manual line break, which is the same defect
    wearing a different element name.
    """
    issues = []
    for p in root.iter(f'{{{W}}}p'):
        # (element, text) for every w:t, with a None entry marking a rendered break.
        t_elems = []
        for el in p.iter():
            if el.tag in BREAK_TAGS:
                # A tab STOP declares a position in w:pPr/w:tabs and renders nothing.
                parent = el.getparent()
                if el.tag == f'{{{W}}}tab' and parent is not None \
                        and parent.tag == f'{{{W}}}tabs':
                    continue
                t_elems.append((None, None))
            elif el.tag == f'{{{W}}}t' and el.text:
                t_elems.append((el, el.text))
        for i in range(1, len(t_elems)):
            prev = t_elems[i-1][1]
            curr = t_elems[i][1]
            if not prev or not curr:
                continue
            pc, cc = prev[-1], curr[0]
            bad = False
            if pc.isalpha() and cc.isalpha(): bad = True
            elif pc.isalpha() and cc == '(': bad = True
            elif pc == ')' and cc.isalpha(): bad = True
            elif pc == ';' and cc.isalpha(): bad = True
            elif pc == ',' and cc.isalpha(): bad = True
            elif pc == ':' and cc.isalpha(): bad = True
            elif pc.isdigit() and cc.isupper(): bad = True
            elif pc == '.' and cc.isupper():
                if not re.search(r'\b[A-Z]\.$', prev) and not any(
                    prev.endswith(s) for s in ['No.', 'no.', 'etc.', 'S.p.A.', 'S.r.l.', '..', 'seq.']):
                    bad = True
            if bad and target in UNSPACED_TARGETS and unspaced(pc + cc):
                bad = False
            if bad:
                issues.append(f"'{prev[-20:]}|{curr[:20]}'")
    return issues

def check_definition_boundaries(root, verbose):
    """Check 2: Missing space before definition verbs (Xmeans, Xshall mean, etc.)."""
    issues = []
    for p in root.iter(f'{{{W}}}p'):
        full = ''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))
        for pat in [r'[A-Z\u201d"\)]means\b', r'[A-Z\u201d"\)]shall mean\b',
                    r'[A-Z\u201d"\)]has the meaning\b', r'[A-Z\u201d"\)]indicates\b']:
            for m in re.finditer(pat, full):
                issues.append(f"'{full[max(0,m.start()-10):m.end()+10]}'")
    return issues

# A doubled mark and the whole run of it that it stands in: a dotted signature rule is one
# leader of full stops and ellipses, and the doubling inside it is part of that rule.
_DOUBLED = (('::', re.compile('::'), re.compile('[:：]{2,}')),
            ('..', re.compile(r'\.\.(?!\.)'), re.compile(r'[.…]{2,}')),
            (',,', re.compile(',,'), re.compile('[,，]{2,}')),
            (';;', re.compile(';;'), re.compile('[;；]{2,}')))


def _leaders(text, run):
    return Counter(m.group(0) for m in run.finditer(text))


def _paragraph_texts(root):
    """Each paragraph's own w:t texts, in order - a paragraph inside a text box is its own."""
    out = []
    for p in root.iter(f'{{{W}}}p'):
        out.append([t.text for t in p.iter(f'{{{W}}}t')
                    if t.text and next((a for a in t.iterancestors(f'{{{W}}}p')), None) is p])
    return out


def check_double_punctuation(root, verbose, source_root=None, source_data=None):
    """Check 3: Double colons, periods, commas, semicolons.

    A DOUBLED MARK THE SOURCE CARRIES IS THE SOURCE'S (phase 3, sub-step 3.9, register G15): a
    hand-typed dotted rule, copied faithfully, failed skill Steps 9 and 11a on four documents.
    So with the untranslated body (--original), or failing that the notes' source text
    (--with-source), a doubled mark is reported only where the delivery holds its whole leader
    MORE OFTEN than the source does. A leader of another length, or a doubling the source does
    not have, fires as before - and without either input, so does every one.
    """
    if source_root is not None:
        source = [''.join(ts) for ts in _paragraph_texts(source_root)]
    elif isinstance(source_data, list):
        source = [str(e.get('text') or '') for e in source_data if isinstance(e, dict)]
    else:
        source = None
    paras = _paragraph_texts(root)
    issues = []
    for mark, pair, run in _DOUBLED:
        hits = [(ts, t) for ts in paras for t in ts if pair.search(t)]
        if not hits:
            continue
        if source is not None:
            held = sum((_leaders(s, run) for s in source), Counter())
            ours = sum((_leaders(''.join(ts), run) for ts in paras), Counter())
            extra = {leader for leader, n in ours.items() if n > held[leader]}
            hits = [(ts, t) for ts, t in hits
                    if any(pair.search(leader) and leader in extra for leader in _leaders(''.join(ts), run))]
        issues.extend(f"'{mark}' in '{t[:50]}'" for _ts, t in hits)
    return issues

def check_terminology(root, verbose):
    """Check 4: Terminology/lexicon violations."""
    issues = []
    for t in root.iter(f'{{{W}}}t'):
        if t.text:
            for term in TERM_VIOLATIONS:
                if term in t.text:
                    issues.append(f"'{term}' in '{t.text[:60]}'")
    return issues

def check_standalone_financing(root, verbose):
    """Check 5: Standalone 'Financing' not part of 'Project Financing'."""
    issues = []
    for t in root.iter(f'{{{W}}}t'):
        if t.text and 'Financing' in t.text:
            cleaned = t.text.replace('Project Financing', '')
            if 'Financing' in cleaned:
                issues.append(f"Standalone 'Financing' in '{t.text[:60]}'")
    return issues

def check_duplicates(root, verbose, source_data=None):
    """Check 6: Duplicate words within and across elements, found and excused exactly as Step 6's
    duplicates pass does (register B11): letters only, and never a repetition the source makes."""
    ours = source_repeats(source_data)
    issues = [f"'{m.group(1)} {m.group(1)}' in '{t.text[:50]}'"
              for t, m in repeats_within(root) if not repeat_allowed(m.group(1), ours)]
    issues += [f"'{word}' at boundary" for _el, _first, word in repeats_across(root)
               if not repeat_allowed(word, ours)]
    return issues

def check_quotes(root, verbose):
    """Check 7: Missing/broken quotes on defined terms."""
    issues = []
    OPEN_Q = '\u201c'
    CLOSE_Q = '\u201d'
    for p in root.iter(f'{{{W}}}p'):
        full = ''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))
        if not any(v in full for v in ['means', 'shall mean', 'has the meaning', 'indicates']):
            continue
        # Check for unbalanced smart quotes
        opens = full.count(OPEN_Q) + full.count('\u201e')
        closes = full.count(CLOSE_Q)
        if opens > 0 and opens != closes:
            issues.append(f"Unbalanced quotes ({opens} open, {closes} close): '{full[:80]}'")
        # Check for "Term means" without closing quote
        for m in re.finditer(r'[\u201c"]\s*([^"\u201d\u201c]{2,60}?)\s+(means|shall mean|has the meaning|indicates)\b', full):
            term = m.group(1)
            if not term.rstrip().endswith(CLOSE_Q) and not term.rstrip().endswith('"'):
                issues.append(f"Missing close quote: '{full[m.start():m.end()+5]}'")
    return issues

# A MONTH NAME WITH NO NUMBER BESIDE IT IS A WARNING, NOT AN ISSUE (register C2, branch 12
# slice 12b, Wouter 2026-10-12): it may be a kept name -- a street or a company named after a
# date -- so it is printed under the summary and never counted towards the exit code. A month
# name beside a number is counted like any other remnant. check() collects the warnings in a list
# it owns and passes down; a caller that passes none gets no warnings and nothing kept between calls.
def _note_bare_months(text, lang, where, sink):
    if sink is None:
        return
    for _marker, context in bare_month_hits(text, lang):
        sink.append(f"{where}: '{context.strip()[:100]}'")


# A NAME THE LEXICON KEEPS IN THE SOURCE LANGUAGE IS NO REMNANT (register G13). The skill's own
# lexicons tell the operator to write a few names untranslated -- "Agenzia delle Entrate", a French
# statute by its date -- and each holds a marker word, so this check failed skill Step 9 on a
# translation that followed the lexicon. repack's block already reads those names from
# source_language_markers.LEXICON_KEPT_NAMES through remnant_verdict; this check reads them through
# the same module, so the names live in one list. Only a hit whose own span lies inside such a name is
# dropped: the same marker word beside it still counts, and the CJK and company-form classes,
# advisory in repack, stay issues here. The hits keep scan_remnants' order, so the display cap shows
# the findings it showed before. The helper is the module's remnant_hits, shared with apply since
# sub-step 14.9.7, so the class is dropped in one place; a bare month is this check's own warning.
def _remnant_hits(text, lang):
    """scan_remnants(text, lang, bare_months=False)'s hits, less those inside a kept name."""
    return remnant_hits(text, lang, bare_months=False)[0]


def check_source_remnants(root, verbose, source_language=None, bare_months=None, target=TARGET_LANGUAGE):
    """Check 8: untranslated source-language words and paragraphs.

    Uses the shared `source_language_markers` module so the scanner is specific
    to the actual source language (Dutch, German, French, etc.) — not hardcoded
    to Italian. If `source_language` is None, the check is skipped silently.

    Scans BOTH <w:t> (accept-all view) AND <w:delText> (reject-all / markup
    view). The delText pass catches source-language remnants that live inside
    a tracked-change deletion — including the phantom <w:ins><w:del>SRC</w:del>
    </w:ins> shape that renders as empty under accept-all but is still visible
    with "Show Markup" on. The two views are reported under distinct labels so
    a reviewer knows where to look.

    A name the lexicon keeps in the source language is not a remnant (register
    G13): its hits are dropped by _remnant_hits, in both views and in the dense
    count alike.
    """
    issues = []
    if not source_language:
        return issues
    lang = source_language.lower()
    if not is_supported_language(lang, target):
        # Languages outside SUPPORTED_LANGUAGES skip remnant detection;
        # translator fidelity is the primary safeguard.
        return issues

    label = lang.capitalize()
    extra_filter_italian = (lang == 'italian')

    def _filtered_issues(full_text, view_tag, hits):
        out = []
        _note_bare_months(full_text, lang, f"{label} month name ({view_tag})", bare_months)
        for _marker, context in hits:
            ctx_stripped = context.strip()
            # Italian-specific legacy filters kept for backwards compatibility.
            if extra_filter_italian:
                if re.search(r'\bcome\b|\bCome\b', ctx_stripped):
                    continue
                if re.search(r'non-\w', ctx_stripped):
                    continue
                if any(x in ctx_stripped for x in ('per cent', 'per annum', 'per se')):
                    continue
            out.append(f"{label} remnant ({view_tag}) in '{ctx_stripped[:100]}'")
        return out

    for p in root.iter(f'{{{W}}}p'):
        full_t = ''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))
        full_del = ''.join(dt.text or '' for dt in p.iter(f'{{{W}}}delText'))

        if full_t.strip() and len(full_t.split()) >= 3:
            hits = _remnant_hits(full_t, lang)
            issues.extend(_filtered_issues(full_t, 'accept-all', hits))
            # Full source-language paragraphs (high density of source function words)
            if len(hits) >= 3:
                issues.append(f"FULL {label.upper()} PARAGRAPH (accept-all): '{full_t[:100]}'")

        if full_del.strip() and len(full_del.split()) >= 1:
            # delText is almost always a short strike-through fragment, so the
            # 3-word minimum used for accept-all text would filter out most
            # legitimate remnants. Require only one word.
            hits_del = _remnant_hits(full_del, lang)
            issues.extend(_filtered_issues(full_del, 'reject-all / markup', hits_del))
            if len(hits_del) >= 3:
                issues.append(f"FULL {label.upper()} PARAGRAPH (reject-all / markup): '{full_del[:100]}'")

    return issues

def check_italian_remnants(root, verbose):
    """Legacy name kept for backward compatibility with callers that pass
    no source_language. Forwards to check_source_remnants with lang=None,
    which is a no-op. Prefer check_source_remnants(root, verbose, lang)."""
    return check_source_remnants(root, verbose, None)

def check_titles(root, verbose):
    """Check 9: Title/header issues."""
    issues = []
    bad_titles = [
        'Deed of Establishment of Special Lien', 'DEED OF ESTABLISHMENT OF SPECIAL LIEN',
        'Deed of Creation of Mortgage', 'DEED OF CREATION OF MORTGAGE',
        'Deed of Constitution of Pledge', 'DEED OF CONSTITUTION OF PLEDGE',
        'deed of creation of the Pledge', 'deed of creation of the pledge',
        'deed of constitution of the pledge',
    ]
    for t in root.iter(f'{{{W}}}t'):
        if t.text:
            for bt in bad_titles:
                if bt in t.text:
                    issues.append(f"'{bt}' in '{t.text[:60]}'")
    return issues

def check_word_order(root, verbose):
    """Check 10: Word order issues (adjective placement)."""
    issues = []
    pattern = re.compile(r'\b(\w+)\s+existing\s+and\s+future\b', re.IGNORECASE)
    for t in root.iter(f'{{{W}}}t'):
        if t.text:
            for m in pattern.finditer(t.text):
                noun = m.group(1).lower()
                if noun not in ('and', 'the', 'all', 'any', 'of'):
                    issues.append(f"'{m.group()}' should be 'existing and future {m.group(1)}'")
    return issues

def check_us_spelling(root, verbose):
    """Check 11a: US spelling violations, run when the variant is 'uk'. The variant is an argument, 'uk' or 'us';
    the command line defaults --variant to this tree's own, and the other is used ONLY when the
    user's original prompt explicitly asked for it - never on ambiguity."""
    issues = []
    for t in root.iter(f'{{{W}}}t'):
        if t.text:
            for pattern, uk in US_SPELLINGS:
                m = re.search(pattern, t.text)
                if m:
                    issues.append(f"'{m.group()}' -> '{uk}'")
    return issues

# UK spellings flagged when the variant is 'us' (check_uk_spelling); its inverse,
# check_us_spelling above, runs when the variant is 'uk'. Each tree's command line
# defaults --variant to its own variant; the other is used ONLY when the user's
# original prompt explicitly asked for it.
UK_SPELLINGS_INV = [
    (r'\bauthorise\b', 'authorize'), (r'\bauthorised\b', 'authorized'),
    (r'\bAuthorisation\b', 'Authorization'), (r'\bAUTHORISATION\b', 'AUTHORIZATION'),
    (r'\bauthorisation\b', 'authorization'),
    (r'\brecognise\b', 'recognize'), (r'\brecognised\b', 'recognized'),
    (r'\borganise\b', 'organize'), (r'\borganised\b', 'organized'),
    (r'\borganisation\b', 'organization'),
    (r'\bfavour\b', 'favor'), (r'\bhonour\b', 'honor'), (r'\bcentre\b', 'center'),
    (r'\bdefence\b', 'defense'), (r'\bfulfil\b', 'fulfill'),
    (r'\bfulfilment\b', 'fulfillment'),
    (r'\bjudgement\b', 'judgment'), (r'\bjudgements\b', 'judgments'),
    (r'\bJudgement\b', 'Judgment'),
    (r'\backnowledgement\b', 'acknowledgment'),
    (r'\butilise\b', 'utilize'), (r'\butilised\b', 'utilized'),
    (r'\bcancelled\b', 'canceled'), (r'\banalyse\b', 'analyze'),
    # Long-tail UK→US doublets flagged under --variant us (default) — added
    # rev45b after the 'ploughing' post-mortem.
    (r'\bplough\b', 'plow'), (r'\bploughs\b', 'plows'),
    (r'\bploughing\b', 'plowing'), (r'\bploughings\b', 'plowings'),
    (r'\bploughed\b', 'plowed'),
    (r'\bwhilst\b', 'while'), (r'\bamongst\b', 'among'),
    (r'\blearnt\b', 'learned'), (r'\bspelt\b', 'spelled'),
    (r'\bdreamt\b', 'dreamed'), (r'\bburnt\b', 'burned'),
    (r'\bspoilt\b', 'spoiled'),
    (r'\baluminium\b', 'aluminum'),
    (r'\bmanoeuvre\b', 'maneuver'), (r'\bmanoeuvres\b', 'maneuvers'),
    (r'\bmanoeuvred\b', 'maneuvered'), (r'\bmanoeuvring\b', 'maneuvering'),
    (r'\bkerb\b', 'curb'), (r'\bkerbs\b', 'curbs'),
    (r'\btyre\b', 'tire'), (r'\btyres\b', 'tires'),
    (r'\bmould\b', 'mold'), (r'\bmoulds\b', 'molds'), (r'\bmoulded\b', 'molded'),
    (r'\bcheque\b', 'check'), (r'\bcheques\b', 'checks'),
    (r'\bstorey\b', 'story'), (r'\bstoreys\b', 'stories'),
    (r'\bsceptic\b', 'skeptic'), (r'\bsceptical\b', 'skeptical'),
    (r'\bscepticism\b', 'skepticism'),
    (r'\benquire\b', 'inquire'), (r'\benquiry\b', 'inquiry'),
    (r'\benquiries\b', 'inquiries'),
    (r'\bageing\b', 'aging'),
]

def check_uk_spelling(root, verbose):
    """Check 11b: UK spelling violations (used under US variant only)."""
    issues = []
    for t in root.iter(f'{{{W}}}t'):
        if t.text:
            for pattern, us in UK_SPELLINGS_INV:
                m = re.search(pattern, t.text)
                if m:
                    issues.append(f"'{m.group()}' -> '{us}'")
    return issues

def check_article_refs(root, verbose):
    """Check 12: Article for internal cross-refs (should be Clause).

    A reference followed in its sentence by a legislation tail - `of the Sample Act`, `, paragraph 2, of
    the Sample Decree` - cites legislation and is no finding: the tail is lexicon_compliance's own
    look-ahead, asked where the WHOLE number ends (register G12; sub-step 14.11). The number is read whole
    because the pattern once took one or two digits with nothing after them, so a three-digit article was
    cut inside its number and the tail was asked from its last digit. The keyword exemption is unchanged:
    it silences a whole paragraph, internal references included, which G12 records as a follow-up."""
    issues = []
    for p in root.iter(f'{{{W}}}p'):
        full = ''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))
        is_leg = any(kw in full for kw in LEGISLATION_KW)
        if not is_leg:
            for m in re.finditer(r'\bArticles?\s+\d+(?:\.\d+)*', full):
                if ART_LEGISLATION_FOLLOWS.match(full, m.end()):
                    continue
                issues.append(f"'{m.group()}' in '{full[:70]}'")
    return issues

def check_that_precedes(root, verbose):
    """Check 13: 'that precedes/precede/follows/follow' remnants."""
    issues = []
    for p in root.iter(f'{{{W}}}p'):
        full = ''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))
        # "that precede" / "that precedes"
        for m in re.finditer(r'\bthat precede[sd]?\b', full, re.IGNORECASE):
            issues.append(f"'{m.group()}' in '{full[:70]}'")
        # "that follow" / "that follows" (but not "that follows from" which is valid English)
        for m in re.finditer(r'\bthat follows?\b', full, re.IGNORECASE):
            if 'that follows from' not in full[m.start():m.start()+25].lower():
                issues.append(f"'{m.group()}' in '{full[:70]}'")
    return issues

def _norm_text(s):
    """Whitespace-normalised text, for pairing a notes entry to a paragraph.

    COERCES RATHER THAN TRUSTING THE TYPE. paragraphs.json is hand-edited during a run and
    this project has twice recorded quiet errors from that, so a numeric or otherwise
    non-string `en` is a real input. `s or ''` alone let one through: a number is truthy,
    so it reached re.sub and raised TypeError. Found by the property tests, which is also
    where the same probe showed `text: null` and a non-integer `idx` crashing the check
    BEFORE this branch — those are fixed here too, and measured as pre-existing rather
    than claimed as this branch's doing.
    """
    if s is None:
        return ''
    if not isinstance(s, str):
        s = str(s)
    return re.sub(r'\s+', ' ', s).strip()


def _pair_entries_to_paragraphs(root, source_data):
    """Pair each notes entry to the paragraph that holds the English it declared.

    WHY NOT BY POSITION, WHICH IS WHAT THIS USED TO DO. Step 7 (reorder_definitions)
    permutes document.xml, so `all_p[idx]` and `source_data[i]` stop describing the
    same paragraph the moment a document has a definitions section -- which, per
    Step 7's own rationale, is almost all of them. Measured on the recorded corpus:
    127 entries whose all_p[idx] holds text that is not the English that entry
    declared, and 9 of 9 of this check's method-A findings sat on one of them.
    Register L1.

    SO PAIR THE WAY `apply` ITSELF PAIRS -- on the text. That is not a new idea
    imported into this script; it is the property the whole pipeline rests on
    (text-matching, not index-matching), and index-based application was removed
    from `apply` for exactly this class of corruption.

    Returns {id(entry): paragraph_text}. An entry whose declared English cannot be
    located UNIQUELY is absent from the map, and the caller falls back to the
    entry's own declared English rather than guessing at a paragraph -- a wrong
    unique pairing is worse than none, because it would compare two unrelated
    paragraphs, which is the defect being repaired.

    AND THE `idx` IS NOT CONSULTED AT ALL, WHICH IS A CORRECTION TO THIS FUNCTION'S
    FIRST VERSION. That version kept the positional candidate whenever it happened
    to hold the right English, on the reasoning that a document with no definitions
    section would then keep exactly the findings it had before. The reasoning was
    fine and the consequence was not: where the same English appears in TWO
    paragraphs, whether the positional shortcut hits decides whether the entry
    pairs at all -- so the verdict depended on position again, in precisely the
    case the pairing exists to handle. Measured by the property tests at 287 of 320
    random permutations invariant instead of 320. Dropping the shortcut costs
    nothing: where the key is unique it is what the lookup below returns anyway.
    """
    texts = [''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))
             for p in root.iter(f'{{{W}}}p')]
    by_text = {}
    for i, t in enumerate(texts):
        k = _norm_text(t)
        if k:
            by_text.setdefault(k, []).append(i)

    paired = {}
    for entry in source_data:
        if not isinstance(entry, dict):
            continue
        key = _norm_text(entry.get('en'))
        if not key:
            continue
        hits = by_text.get(key, [])
        if len(hits) == 1:
            paired[id(entry)] = texts[hits[0]]
    return paired


def check_truncation(root, verbose, source_data=None, target=TARGET_LANGUAGE):
    """Check 14: Truncated translations (sentences cut off mid-thought).

    Two methods:
    A) If source_data (paragraphs.json) is provided, compare English vs source length.
       Flag if English is less than 40% the length of the source (suggests truncation).
       The English is read from the paragraph PAIRED BY TEXT -- see
       _pair_entries_to_paragraphs -- and from the entry's own declared `en` where no
       unique pairing exists, so every eligible entry is judged.
    B) Dangling endings (sentences ending with articles/prepositions), EXCEPT where
       the source paragraph also lacks terminal punctuation, or where the paragraph
       is an execution-block lead-in. The endings are English words, so into another
       language (`target`, phase 5) only method A runs - and into Chinese or Japanese,
       whose text is a third as long as the English, at a quarter of its limit.
    """
    issues = []
    paired = {}
    if source_data:
        paired = _pair_entries_to_paragraphs(root, source_data)

    # Method A: Length comparison with source
    if source_data:
        for entry in source_data:
            if not isinstance(entry, dict):
                continue
            # COERCED, NOT TRUSTED. `entry.get('text', '')` returns None when the key
            # is PRESENT and null, which then crashed on .strip() -- measured as a
            # pre-existing crash, not one this branch introduced, and fixed here
            # because this is the line that reads it. `idx` is now used only in the
            # message, so a non-integer one no longer needs to be comparable.
            idx = entry.get('idx', -1)
            src_text = entry.get('text') or ''
            if not isinstance(src_text, str):
                src_text = str(src_text)
            if not src_text.strip() or len(src_text) < 20:
                continue

            # The English to judge. The paired paragraph where one was found --
            # which also catches an edit made after apply -- otherwise the entry's
            # own declared English, which is what this rule is about: the docstring
            # says "truncated TRANSLATIONS", i.e. damage the translator did. Post-
            # apply loss is branch 8's and branch 11's subject, and validate_apply
            # --strict already re-checks token presence after post-processing.
            en_text = paired.get(id(entry))
            if en_text is None:
                en_text = entry.get('en') or ''
            if not isinstance(en_text, str):
                en_text = str(en_text)

            if not en_text.strip():
                if len(src_text.strip()) > 30:
                    issues.append(f"EMPTY translation for non-empty source (idx={idx}): '{src_text[:60]}'")
                continue

            # Length ratio check (English is typically 0.8-1.2x source length for legal text)
            ratio = len(en_text) / len(src_text) if len(src_text) > 0 else 1
            if ratio < (0.1 if target in UNSPACED_TARGETS else 0.4) and len(src_text) > 50:
                issues.append(f"TRUNCATED? ratio={ratio:.2f} (idx={idx}): EN='{en_text[:50]}' SRC='{src_text[:50]}'")

    if target != TARGET_LANGUAGE:
        return issues

    # The source text for each paragraph, keyed by the paragraph text, so method B
    # can ask whether the SOURCE dangled too. Built from the same pairing, so the
    # two methods cannot disagree about which source paragraph a paragraph came
    # from -- they did before, which is how L1's mispairing reached a rule that
    # never used source_data at all.
    src_by_para = {}
    if source_data:
        for entry in source_data:
            if not isinstance(entry, dict):
                continue
            pt = paired.get(id(entry))
            if pt is None:
                continue
            k = _norm_text(pt)
            src = entry.get('text') or ''
            if not isinstance(src, str):
                src = str(src)
            if k in src_by_para and src_by_para[k] != src:
                src_by_para[k] = None          # ambiguous: refuse to exempt
            else:
                src_by_para.setdefault(k, src)

    # Method B: Dangling endings. Skip drafter placeholder tokens
    # (faithful annotations preserved from source, not truncations).
    _PLACEHOLDER_PREFIXES = (
        'PM', '[PM]', 'TBD', '[TBD]', 'TBC', '[TBC]',
        '[...]', '[…]', '[●]', '[•]',
    )
    for p in root.iter(f'{{{W}}}p'):
        full = ''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))
        if not full.strip() or len(full) < 20:
            continue

        # Skip paragraphs that are drafter placeholder notes.
        stripped = full.strip()
        if any(stripped.startswith(pfx) for pfx in _PLACEHOLDER_PREFIXES):
            continue
        # Skip paragraphs that begin with a run of underscores (e.g. "____").
        if stripped and stripped[0] == '_' and stripped.lstrip('_') != stripped:
            continue

        # Rev34 list-connective whitelist (skip "; and", ", and", "; or", ", or").
        if LIST_CONNECTOR_RE.search(full):
            continue
        # Check if paragraph ends with a dangling preposition/article/auxiliary
        caps = full.isupper()
        for pat in TRUNCATION_ENDINGS:
            if re.search(pat, full) or (caps and pat not in CAPS_SKIP_ENDINGS
                                        and re.search(pat, full, re.IGNORECASE)):
                # Don't flag if it's clearly a heading or short label
                if len(full.split()) < 5:
                    continue

                # G5. An execution-block lead-in ends on its preposition by design:
                # its object is the signature block that follows it.
                if SIG_TAIL_RE.search(stripped) and SIG_LEADIN_RE.search(stripped):
                    break

                # G11. THE DATA THIS RULE NEEDED WAS ALREADY IN THE FUNCTION'S OWN
                # PARAMETER, UNUSED. The docstring's subject is "truncated
                # TRANSLATIONS", but where the SOURCE paragraph itself ends
                # mid-sentence, a faithful English rendering must also end on a
                # preposition or article -- so this rule was reporting fidelity as
                # damage, and no compliant repair existed: rewriting the English to
                # satisfy it would breach the rule that a faithful translation is
                # never altered to satisfy a linter.
                #
                # Exempt ONLY where the paired source paragraph also lacks terminal
                # punctuation. Over-truncation of a dangling source paragraph stays
                # covered by method A's length ratio, so nothing is left unguarded.
                # No pairing means NO exemption: absence of evidence that the source
                # dangled is not evidence that it did.
                src = src_by_para.get(_norm_text(full))
                if src:
                    s = src.strip()
                    if s and not s.endswith(TERMINAL_PUNCT):
                        break

                issues.append(f"Dangling ending '{full[-20:].strip()}' in '{full[:60]}'")
                break

    return issues

# SUB-STEP 17.2: --styles. Bold a STYLE gives - a paragraph style, a character style, the document's defaults - is
# invisible in a run's own properties, and since sub-step 16.3 apply no longer writes it there as a flag. With
# --styles this reader asks extraction's resolver what the styles give a run that names no w:b of its own; without
# it, nothing here runs and nothing new is printed.
class _StylesPart:
    """A styles.xml given on its own, read as extraction's resolver reads a package's styles part."""
    def __init__(self, raw):
        self._raw = raw

    def read(self, name):
        if name == 'word/styles.xml':
            return self._raw
        raise KeyError(name)


def load_styles_cascade(path):
    """(cascade, the line to print) for --styles, a .docx or a styles.xml on its own. The cascade is None where
    extract_paragraphs.py is missing or no styles part can be read, and bold is then read as without --styles."""
    import zipfile
    if read_style_cascade is None:
        return None, ("Styles: extract_paragraphs.py is missing beside this script (a partial install) - bold read "
                      "from each run's own properties, as without --styles")
    try:
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as zf:
                cascade = read_style_cascade(zf)
        else:
            with open(path, 'rb') as f:
                cascade = read_style_cascade(_StylesPart(f.read()))
    except (OSError, zipfile.BadZipFile):
        cascade = None
    if cascade is None:
        return None, ("Styles: no styles part could be read from --styles - bold read from each run's own "
                      "properties, as without --styles")
    return cascade, ("Styles: read from --styles - a run naming no w:b of its own is bold where its paragraph and "
                     "character styles make it so")


def styles_bold(cascade, p, rpr):
    """True where the styles give bold to a run of paragraph `p` whose run properties are `rpr` (sub-step 17.2)."""
    ppr = p.find(f'{{{W}}}pPr')
    ps = ppr.find(f'{{{W}}}pStyle') if ppr is not None else None
    rs = rpr.find(f'{{{W}}}rStyle') if rpr is not None else None
    return bool(styles_give(cascade, ps.get(f'{{{W}}}val') if ps is not None else None,
                            rs.get(f'{{{W}}}val') if rs is not None else None)['bold'])


def _qc_run_bold(p, rpr, cascade):
    """Check 15's bold on one run (sub-step 17.2). The run's own w:b decides where it names one - NOT bold where its
    w:val is 0, false or off, which until 17.2 this check counted as bold; where it names none, the styles decide
    when --styles was read, and otherwise the run is not bold, as before."""
    b = rpr.find(f'{{{W}}}b') if rpr is not None else None
    if b is not None:
        v = b.get(f'{{{W}}}val')
        return v is None or v.strip().lower() not in ('false', '0', 'off')
    return cascade is not None and styles_give is not None and styles_bold(cascade, p, rpr)


def check_formatting(root, verbose, notes=None, cascade=None):
    """Check 15: Formatting issues (bold on definitions, spurious italic).

    `notes` is post_process's `load_declared_notes` mapping, or None: with it, a long italic run the
    operator's notes DECLARE italic, or carry from an italic source run, is no finding - B1's question,
    asked as post_process's italic pass asks it (register G12; sub-step 14.11). Without notes, as before.

    `cascade` is the --styles part read through extraction's resolver, or None (sub-step 17.2); the definition rule's bold is
    `_qc_run_bold`'s."""
    issues = []

    for p in root.iter(f'{{{W}}}p'):
        full = ''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))

        # Check definition paragraphs have bold on the defined term
        if any(v in full for v in ['means', 'shall mean', 'has the meaning']) and \
           ('\u201c' in full or '"' in full):
            has_bold = False
            for r in p.iter(f'{{{W}}}r'):
                rpr = r.find(f'{{{W}}}rPr')
                t = r.find(f'{{{W}}}t')
                if _qc_run_bold(p, rpr, cascade):
                    if t is not None and t.text and len(t.text.strip()) > 2:
                        has_bold = True
                        break
            if not has_bold:
                issues.append(f"No bold term in definition: '{full[:70]}'")

        # Check for line breaks in definition paragraphs (run before heading skip)
        if any(v in full for v in ['means', 'shall mean', 'has the meaning', 'indicates']) and \
           ('\u201c' in full or '"' in full):
            for r in p.iter(f'{{{W}}}r'):
                br = r.find(f'{{{W}}}br')
                if br is not None:
                    issues.append(f"Line break in definition: '{full[:70]}'")
                    break  # One report per paragraph

        # Check for spurious italic on body text — per-run detection
        # Skip headings (all caps + short) for italic check only
        is_heading = full.strip() == full.strip().upper() and len(full.split()) < 10
        if is_heading:
            continue

        # Skip if paragraph-level style sets italic intentionally
        # ST_OnOff falsy set extended to include 'off'.
        _ST_ONOFF_FALSE_QC = {'false', '0', 'off'}

        def _qc_is_off(v):
            return v is not None and v.strip().lower() in _ST_ONOFF_FALSE_QC

        ppr = p.find(f'{{{W}}}pPr')
        p_italic = False
        if ppr is not None:
            p_rpr = ppr.find(f'{{{W}}}rPr')
            if p_rpr is not None:
                i_elem = p_rpr.find(f'{{{W}}}i')
                if i_elem is not None and not _qc_is_off(i_elem.get(f'{{{W}}}val')):
                    p_italic = True

        if not p_italic:
            latin_terms = ['inter alia', 'mutatis mutandis', 'pari passu', 'pro rata',
                           'bona fide', 'de facto', 'de jure', 'prima facie']
            for r in p.iter(f'{{{W}}}r'):
                rpr = r.find(f'{{{W}}}rPr')
                if rpr is None:
                    continue
                i_elem = rpr.find(f'{{{W}}}i')
                if i_elem is None or _qc_is_off(i_elem.get(f'{{{W}}}val')):
                    continue
                t = r.find(f'{{{W}}}t')
                if t is None or not t.text:
                    continue
                text = t.text.strip()
                if not text:
                    continue
                # Allow italic in parentheses (cross-ref headings), Latin terms, numbering labels
                if text.startswith('(') and text.endswith(')'):
                    continue
                if any(lt in text.lower() for lt in latin_terms):
                    continue
                if len(text) <= 5 and re.match(r'^[\d\.\(\)a-z]+$', text):
                    continue
                if len(text.split()) > 2:
                    # PHASE 3, SUB-STEP 3.3 (register B1's twin): post_process's own question. Only a run
                    # the notes COVER and call plain (False) is reported - the one post_process strips. A
                    # run they do not cover (None) and a paragraph they do not reach keep the source's
                    # italic, since apply writes italic from a declaration or the source alone, and
                    # post_process keeps them, so reporting them stopped skill Step 9 on a faithful
                    # italic. Without notes nothing can be decided, and it is reported as before.
                    if notes is not None:
                        entry = notes.get(_notes_norm(full))
                        if entry is None or _declared_italic(entry, t.text) is not False:
                            continue
                    issues.append(f"Spurious italic run: '{text[:50]}' in para: '{full[:50]}'")

    return issues

def _numbering_anomalies(root):
    """Every numbering anomaly in one body, as (structural_signature, message).

    The signature deliberately excludes the paragraph TEXT, because the same
    anomaly has source-language text on one side and English on the other and
    would never compare equal. What it carries is the numId, the level and the
    level it jumped from -- the structure, which the pipeline does not translate.
    """
    out = []
    current_nums = {}  # numId -> last seen ilvl

    for p in root.iter(f'{{{W}}}p'):
        ppr = p.find(f'{{{W}}}pPr')
        if ppr is None:
            continue
        numpr = ppr.find(f'{{{W}}}numPr')
        if numpr is None:
            continue

        numid_elem = numpr.find(f'{{{W}}}numId')
        ilvl_elem = numpr.find(f'{{{W}}}ilvl')
        if numid_elem is None:
            continue

        numid = numid_elem.get(f'{{{W}}}val')
        ilvl = int(ilvl_elem.get(f'{{{W}}}val', '0')) if ilvl_elem is not None else 0

        full = ''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))

        if numid not in current_nums:
            current_nums[numid] = ilvl
            # First occurrence at level > 0 is suspicious (orphaned sub-item)
            if ilvl > 1:
                out.append((('orphan', numid, ilvl),
                            f"Numbering starts at level {ilvl} (numId={numid}): '{full[:60]}'"))
        else:
            prev = current_nums[numid]
            # Jumping down more than 1 level is suspicious
            if ilvl > prev + 1:
                out.append((('jump', numid, prev, ilvl),
                            f"Numbering level jump {prev}->{ilvl} (numId={numid}): '{full[:60]}'"))
            current_nums[numid] = ilvl

    return out


def check_numbering(root, verbose, source_root=None):
    """Check 16: Numbering/structure validation.

    Detects:
    - Paragraphs with numId references that point to numbering definitions
      where the sequence appears broken (e.g., level 0 jumps from 1 to 3)
    - Orphaned sub-items (level 1+ without a preceding level 0 parent)

    WITH source_root, REPORTS ONLY WHAT THE SOURCE DID NOT ALREADY HAVE.
    Register M1. This rule reads the sequence of numPr references, and the
    pipeline does not translate numbering -- so an anomaly present in the source
    body is INHERITED and reporting it says nothing about the translation. Where
    the source arrived as a legacy binary .doc, the converter rewrote the list
    structure wholesale, and every anomaly it left behind was then reported
    against us. Re-measured on the recorded corpus: on both documents that
    produce numbering findings, a body that differs from the delivered one
    yields the SAME anomaly count -- 8 against 8, and 3 against 3 -- so all
    eleven are inherited and none was introduced here.

    A REAL INTRODUCED DEFECT STILL FIRES, which is the point of differencing
    rather than disabling: Step 7 permutes the definitions block, and a
    permutation that breaks a numbering sequence produces an anomaly present in
    the delivered body and absent from the source.

    Without source_root the behaviour is exactly as before -- and `check` then
    says so out loud, because a comparison that silently did not happen is the
    failure shape this branch is repairing elsewhere (F15, C9).
    """
    delivered = _numbering_anomalies(root)
    if source_root is None:
        return [msg for _sig, msg in delivered]

    # Multiset difference, so three identical jumps in the source cancel three in
    # the delivered body and a fourth is still reported.
    inherited = Counter(sig for sig, _msg in _numbering_anomalies(source_root))
    issues = []
    for sig, msg in delivered:
        if inherited.get(sig):
            inherited[sig] -= 1
            continue
        issues.append(msg)
    return issues

def check_definition_order(root, verbose):
    """Check 17: Definitions are in alphabetical order by the English term.

    Groups consecutive definition paragraphs into blocks and checks each block
    independently. A definition paragraph is one containing a quoted term followed
    by "means"/"shall mean"/"has the meaning"/"indicates". A heading or a non-
    definition paragraph breaks the current block — so definitions in separate
    sections (e.g. "Interpretation" vs "Definitions") are checked independently.
    This prevents false positives when a document has definitions in multiple
    sections that are each internally sorted but not globally sorted.
    """
    issues = []

    # Collect consecutive definition blocks
    blocks = []
    current_block = []

    for p in root.iter(f'{{{W}}}p'):
        full = ''.join(t.text or '' for t in p.iter(f'{{{W}}}t'))

        # Check if this is a definition paragraph
        is_def = False
        term = None
        if any(v in full for v in ['means', 'shall mean', 'has the meaning', 'indicates']):
            m = re.search(r'[\u201c"]\s*(.+?)\s*[\u201d"]', full)
            if m:
                is_def = True
                term = m.group(1).strip()

        if is_def:
            current_block.append(term)
        else:
            # Non-definition paragraph breaks the block
            if len(current_block) >= 3:
                blocks.append(list(current_block))
            current_block = []

    # Don't forget the last block
    if len(current_block) >= 3:
        blocks.append(list(current_block))

    # Check each block independently
    for block in blocks:
        sorted_block = sorted(block, key=lambda t: t.lower())
        for i, (actual, expected) in enumerate(zip(block, sorted_block)):
            if actual != expected:
                issues.append(f"Definition out of order: '{actual}' (expected '{expected}' at position {i})")
                if len(issues) >= 5:
                    issues.append(f"... and potentially more.")
                    break

    return issues

# ======================================================================
# AUXILIARY-FILE SCANS # ======================================================================

def _scan_aux_xml_for_remnants(xml_path, source_language, label, bare_months=None, target=TARGET_LANGUAGE):
    """Parse an auxiliary OOXML file and run the source-language-remnant
    scan against every `<w:t>` element it contains. Returns a list of
    issue strings, prefixed with ``label`` (e.g. 'numbering.xml',
    'header1.xml')."""
    # A PART THAT WILL NOT PARSE IS AN ISSUE, whatever the language: it used to return an
    # empty list here, which the summary printed as CLEAN for a file nothing had read
    # (register S1, the blind desk review's wider trigger).
    try:
        tree = etree.parse(xml_path)
    except (OSError, etree.XMLSyntaxError) as exc:
        return [f"{label} could not be parsed ({exc.__class__.__name__}) — nothing in it "
                "was checked"]
    issues = []
    if not source_language:
        return issues
    lang = source_language.lower()
    if not is_supported_language(lang, target):
        return issues
    root = tree.getroot()
    # numbering.xml uses <w:lvlText w:val="..."/> for level format strings.
    # header/footer/comments use <w:t> for text. Cover both.
    label_capped = source_language.capitalize()
    for t_elem in root.iter(f'{{{W}}}t'):
        text = t_elem.text or ''
        if not text.strip():
            continue
        _note_bare_months(text, lang, f"{label_capped} month name in {label}", bare_months)
        for _marker, context in _remnant_hits(text, lang):
            issues.append(
                f"{label_capped} remnant in {label}: '{context.strip()[:100]}'"
            )
    # Also scan w:lvlText for numbering format strings (scanned as plain
    # text — numbering format strings may legitimately reference
    # placeholder tokens like %1, %2 that scan_remnants ignores).
    for lvl_elem in root.iter(f'{{{W}}}lvlText'):
        val = lvl_elem.get(f'{{{W}}}val')
        if not val or not val.strip():
            continue
        _note_bare_months(val, lang, f"{label_capped} month name in {label} lvlText", bare_months)
        for _marker, context in _remnant_hits(val, lang):
            issues.append(
                f"{label_capped} remnant in {label} lvlText: "
                f"'{context.strip()[:100]}'"
            )
    return issues

def check_aux_files(aux_dir, source_language, verbose=False, bare_months=None, target=TARGET_LANGUAGE):
    """Scan every auxiliary XML part under ``aux_dir`` (typically the
    workdir's ``final/`` directory containing ``word/``) for source-
    language remnants. Returns a dict mapping aux-file basename to the
    list of issue strings.

    Auxiliary files covered:
      * word/numbering.xml
      * word/headerN.xml (all N)
      * word/footerN.xml (all N)
      * word/comments.xml
      * word/footnotes.xml
      * word/endnotes.xml

    The full quality_check rule set runs only on document.xml because
    most rules (italic, line breaks, definition formatting, truncation)
    are paragraph-shape rules that don't apply to numbering format
    strings or comments. This function adds the source-remnant scan to
    auxiliary files so calques and untranslated source-language text in
    headers / footers / numbering / comments are detected before
    repack rather than after."""
    results = {}
    word_dir = os.path.join(aux_dir, 'word')
    if not os.path.isdir(word_dir):
        # Allow callers to pass either the parent of word/ or word/
        # itself.
        if os.path.basename(aux_dir.rstrip(os.sep)) == 'word':
            word_dir = aux_dir
        else:
            return results
    candidates = [
        ('numbering.xml', 'word/numbering.xml'),
        ('comments.xml', 'word/comments.xml'),
        ('footnotes.xml', 'word/footnotes.xml'),
        ('endnotes.xml', 'word/endnotes.xml'),
    ]
    for label, rel in candidates:
        path = os.path.join(word_dir, os.path.basename(rel))
        if os.path.exists(path):
            issues = _scan_aux_xml_for_remnants(path, source_language, label, bare_months, target)
            results[label] = issues
    # Headers and footers: pick up any headerN.xml / footerN.xml
    for fname in sorted(os.listdir(word_dir)):
        if (fname.startswith('header') or fname.startswith('footer')) \
                and fname.endswith('.xml'):
            path = os.path.join(word_dir, fname)
            issues = _scan_aux_xml_for_remnants(path, source_language, fname, bare_months, target)
            results[fname] = issues
    return results

# ======================================================================
# MAIN
# ======================================================================

# Numeric-token report (sub-step 19.7; register F17's report half). A REPORT, NEVER A CHECK: it adds
# nothing to the total, changes neither the verdict nor the exit code, writes no file and converts no
# number. The numeric-locale convention in references/general-legal.md is the rule; this only makes a
# figure left in its source locale visible before delivery. A list of figures such as "1,2" is shaped
# like a comma decimal too, which is why each listed token is read, never changed by a script.
_NUM_SHAPES = (
    ('comma decimal', re.compile(r'(?<![\d.,])(?:\d{1,3}(?:\.\d{3})+,\d+|\d+,\d{1,2})(?![\d,])')),
    ('point decimal', re.compile(r'(?<![\d.,])(?:\d{1,3}(?:,\d{3})+\.\d+|\d+\.\d{1,2})(?![\d.])')),
    ('space grouping', re.compile('(?<![\\d.,])\\d{1,3}(?:[   ]\\d{3})+(?!\\d)')),
)


# The review of 19.7, its four findings fixed in a pull request of their own (2026-12-12), none touching the
# verdict, the total or the exit code: (1) a paragraph reads only its OWN text, never a text box nested inside it,
# and a text box's mc:Fallback copy is skipped, so each word is read once; (2) source entries are counted one by
# one, so two neighbouring figures cannot join into one space-grouped number; (3) a clause number - a point-decimal
# shape opening its paragraph, or after the section sign or a reference word - is not counted as a decimal; a word
# missing from the list only over-counts, as before; (4) an empty source file is reported, not taken for a missing
# --with-source (the caller's change).
_MC_FALLBACK = '{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback'
_CLAUSE_BEFORE = re.compile(
    r'(?:[\u00a7\u7b2c]\s*|(?:^|[\s(\[\x27\u2019])(?:clauses?|articles?|art|sections?|paragraphs?|paras?|schedules?|annex(?:es)?|'
    r'appendix|points?|items?|articol[oi]|punto|paragrafo|allegato|artyku\u0142u?|ust|pkt|punkt(?:et)?|paragraf|'
    r'artikel|lid|bijlage|artikkel|ledd|cikk|pont|kohta|kohdan|art\u00edculos?|articulos?|cl\u00e1usulas?|apartado|'
    r'anexo)\.?\s*)$', re.IGNORECASE)


def _own_paragraph_texts(root):
    """Each paragraph's own text, in document order: a w:t counts for the nearest paragraph that holds it, and a
    paragraph inside an mc:Fallback copy is not read at all."""
    P = f'{{{W}}}p'
    texts = []
    for p in root.iter(P):
        a = p.getparent()
        while a is not None and a.tag != _MC_FALLBACK:
            a = a.getparent()
        if a is not None:
            continue
        parts = []
        for t in p.iter(f'{{{W}}}t'):
            a = t.getparent()
            while a is not p and a.tag != P and a.tag != _MC_FALLBACK:
                a = a.getparent()
            if a is p:
                parts.append(t.text or '')
        texts.append(''.join(parts))
    return texts


def _shape_count(name, rx, text):
    if name != 'point decimal':
        return len(rx.findall(text))
    return len(_point_decimals(rx, text))


def _point_decimals(rx, text):
    """The point-decimal matches that are no clause number."""
    out = []
    for m in rx.finditer(text):
        before = text[:m.start()]
        if ',' not in m.group(0) and (not before.strip(' \t\u00a0([') or _CLAUSE_BEFORE.search(before)):
            continue
        out.append(m)
    return out


def numeric_report(root, source_data, target=TARGET_LANGUAGE):
    """(counts by shape, source against output; every output token still in a comma-decimal shape). Out of English
    (`target`, phase 5) the shape left behind is the other one, the point decimal - but for Chinese and Japanese,
    which write figures as English does, so nothing is listed there."""
    src = [(e.get('text') or '') for e in source_data if isinstance(e, dict)]
    out = _own_paragraph_texts(root)
    counts = [(name, sum(_shape_count(name, rx, t) for t in src), sum(_shape_count(name, rx, t) for t in out))
              for name, rx in _NUM_SHAPES]
    left = []
    for t in out if target not in UNSPACED_TARGETS else ():
        for m in (_NUM_SHAPES[0][1].finditer(t) if target == TARGET_LANGUAGE else _point_decimals(_NUM_SHAPES[1][1], t)):
            a, b = max(0, m.start() - 30), min(len(t), m.end() + 30)
            left.append(f"{m.group(0)!r} in ...{t[a:b]}...")
    return counts, left


# PHASE 5: the checks that read English words - see the note in check().
ENGLISH_CHECKS = frozenset((
    'definition_boundaries', 'terminology', 'standalone_financing', 'missing_quotes', 'titles_headers', 'word_order',
    'internal_article_refs', 'that_precedes_follows', 'formatting', 'definition_order', 'us_spelling', 'uk_spelling'))


def _original_body(path):
    """The untranslated body's root from --original: the source .docx, or its word/document.xml."""
    import zipfile
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as zf:
            return etree.fromstring(zf.read('word/document.xml'))
    return etree.parse(path).getroot()


def check(xml_path, verbose=False, source_json=None, variant='uk',
          source_language=None, aux_dir=None, original_xml=None, styles=None):
    bare_months = []
    tree = etree.parse(xml_path)
    root = tree.getroot()

    source_data = None
    if source_json:
        with open(source_json, 'r', encoding='utf-8') as f:
            source_data = json.load(f)
    # The operator's notes as post_process's italic pass reads them: None without --with-source or when
    # they cannot be read, and then the spurious-italic rule behaves exactly as before.
    declared_notes = load_declared_notes(source_json) if source_json else None
    # --styles (sub-step 17.2): read once, said in one line; without it nothing is printed and check 15
    # reads each run's own properties, as before.
    cascade = None
    if styles:
        cascade, styles_line = load_styles_cascade(styles)
        print(f"  {styles_line}")

    # The UNTRANSLATED body, for the checks that must not report an anomaly the
    # document arrived with. Optional: without it those checks behave exactly as
    # before and say below that they could not tell inherited from introduced.
    source_root = None
    if original_xml:
        source_root = _original_body(original_xml)

    # THE SOURCE LANGUAGE (branch 12 slice 12a): an explicit --language, else the one
    # DECLARED at Step 1c beside --with-source, read through the shared reader. A language
    # the skill does not support cannot be scanned; nothing declared, the check guesses as
    # it always did and keeps every issue the guess finds — but neither may print CLEAN or
    # PASSED (registers S1, H1), so `cannot_rule` turns those words into NOT SUPPORTED.
    def _guess_from_notes():
        if not source_data:
            return None
        return detect_language(' '.join((p.get('text') or '') for p in source_data[:60]))

    _resolved = resolve_source_language(source_json, explicit=source_language,
                                        guess=_guess_from_notes)
    if _resolved.warning:
        print(f"  WARNING — {_resolved.warning}")
    source_language, cannot_rule = _resolved.language, _resolved.cannot_rule
    # PHASE 5: the language translated INTO, declared at Step 1c beside --with-source; English where none was.
    target = declared_target(source_json)

    source_lang_label = (source_language or 'source').lower() + '_remnants'

    checks = [
        ('spacing', lambda r, v: check_spacing(r, v, target)),
        ('definition_boundaries', check_definition_boundaries),
        ('double_punctuation', lambda r, v: check_double_punctuation(r, v, source_root, source_data)),
        ('terminology', check_terminology),
        ('standalone_financing', check_standalone_financing),
        ('duplicates', lambda r, v: check_duplicates(r, v, source_data)),
        ('missing_quotes', check_quotes),
        (source_lang_label, lambda r, v: check_source_remnants(r, v, source_language, bare_months, target)),
        ('titles_headers', check_titles),
        ('word_order', check_word_order),
        ('internal_article_refs', check_article_refs),
        ('that_precedes_follows', check_that_precedes),
        ('formatting', lambda r, v: check_formatting(r, v, declared_notes, cascade)),
        ('numbering', lambda r, v: check_numbering(r, v, source_root)),
        ('definition_order', check_definition_order),
    ]

    # Spelling check is variant-dependent: variant uk flags US spellings, variant us
    # flags UK spellings (the command line defaults --variant to this tree's own).
    if variant == 'uk':
        checks.append(('us_spelling', check_us_spelling))
    else:
        checks.append(('uk_spelling', check_uk_spelling))

    results = {}
    total = 0
    # INTO ANOTHER LANGUAGE (phase 5) a check that reads English words does not run, and its row says NOT SUPPORTED; a
    # word said twice is printed below and not counted, since it may be right there ("die die", "nous nous").
    doubled = []
    for name, fn in checks:
        if target != TARGET_LANGUAGE and name in ENGLISH_CHECKS:
            results[name] = []
            continue
        issues = fn(root, verbose)
        if target != TARGET_LANGUAGE and name == 'duplicates':
            doubled, issues = issues, []
        results[name] = issues
        total += len(issues)

    # Truncation check (needs different signature)
    trunc_issues = check_truncation(root, verbose, source_data, target)
    results['truncation'] = trunc_issues
    total += len(trunc_issues)

    # scan auxiliary XML files for source-language remnants if
    # --aux-dir was supplied. The full quality_check rule set runs only
    # on document.xml; this catches calques and untranslated source-
    # language text in headers/footers/numbering/comments that
    # previously slipped past quality_check entirely.
    aux_results = {}
    language_rows = {source_lang_label}
    if aux_dir:
        aux_results = check_aux_files(aux_dir, source_language, verbose, bare_months, target)
        for aux_label, aux_issues in aux_results.items():
            key = f'aux_{aux_label}'
            results[key] = aux_issues
            language_rows.add(key)
            total += len(aux_issues)

    # Print summary
    print(f"\nQuality Check: {xml_path}")
    print(f"{'='*60}")
    for name, issues in results.items():
        status = 'CLEAN' if not issues else f'{len(issues)} issues'
        if not issues and cannot_rule and name in language_rows:
            status = 'NOT SUPPORTED'
        if target != TARGET_LANGUAGE and name in ENGLISH_CHECKS:
            status = 'NOT SUPPORTED'
        print(f"  {name:30s} {status}")
        if verbose and issues:
            for iss in issues[:5]:
                print(f"    -> {iss}")
            if len(issues) > 5:
                print(f"    ... and {len(issues)-5} more")
    print(f"{'='*60}")
    print(f"  {'TOTAL':30s} {total} issues")

    # SAY WHEN A COMPARISON DID NOT HAPPEN. The numbering rule reads structure the
    # pipeline never translates, so without the untranslated body it cannot tell an
    # anomaly the document ARRIVED with from one introduced here -- and on the
    # recorded corpus every such anomaly was inherited. A check that silently does
    # nothing is the failure shape this branch repairs twice over (F15, C9), so this
    # one announces the gap instead of leaving the operator to infer it.
    if results.get('numbering') and source_root is None:
        print(f"\n  NOTE: numbering reported {len(results['numbering'])} issue(s) and "
              "--original was not\n        supplied, so it cannot tell an anomaly "
              "INHERITED from the source document\n        from one introduced by the "
              "pipeline. Re-run with --original <original>.docx\n        before "
              "treating these as ours.")

    if bare_months:
        print(f"\n  WARNING (not counted) — {len(bare_months)} source-language month name(s) with "
              "no number beside them. Each may be a kept name, such as a street or a company named "
              "after a date: read each, and translate any that is not.")
        for line in bare_months[:10]:
            print(f"    -> {line}")
        if len(bare_months) > 10:
            print(f"    ... and {len(bare_months) - 10} more")

    if doubled:
        print(f"\n  WARNING (not counted) — {len(doubled)} word(s) said twice. That may be right in {target}: read "
              "each, and correct an error in paragraphs.json.")
        for line in doubled[:10]:
            print(f"    -> {line}")
        if len(doubled) > 10:
            print(f"    ... and {len(doubled) - 10} more")

    if source_data is not None:
        num_counts, num_left = numeric_report(root, source_data, target)
        print("\n  NUMERIC TOKENS (report, not counted) - source against output, by locale shape:")
        if not source_data:
            print("    the source file holds no entries, so every source count is 0")
        for name, n_src, n_out in num_counts:
            print(f"    {name:16s} source {n_src:4d}   output {n_out:4d}")
        if num_left and target != TARGET_LANGUAGE:
            print(f"  {len(num_left)} output figure(s) still in the English shape, a point before the decimals. Read "
                  f"each; write a quantity as {target} does, never change an identifier:")
        elif num_left:
            print(f"  {len(num_left)} output figure(s) still in a comma-decimal shape. Read each; convert a "
                  "quantity by hand (references/general-legal.md, Numeric locale), never an identifier:")
        if num_left:
            for line in num_left[:10]:
                print(f"    -> {line}")
            if len(num_left) > 10:
                print(f"    ... and {len(num_left) - 10} more")
    else:
        print("\n  NUMERIC TOKENS - not run: the report needs --with-source <paragraphs.json>.")

    if cannot_rule:
        print("\n  " + not_supported("the source-language remnant check", cannot_rule))
    if target != TARGET_LANGUAGE:
        print("\n  " + english_only(f"{sum(n in ENGLISH_CHECKS for n in results)} checks, marked above,", target))
    if total == 0 and cannot_rule:
        print("\n  *** NO ISSUES FOUND — but the source-language remnant check is NOT SUPPORTED "
              "here: no script looked for source-language text left in this document. Read it "
              "yourself before delivery. ***")
    elif total == 0 and target != TARGET_LANGUAGE:
        print("\n  *** NO ISSUES FOUND by the checks that ran. The wording itself was judged by no script: read the "
              "document before delivery. ***")
    elif total == 0:
        print("\n  *** PASSED: Document is ready for delivery ***")
    else:
        print(f"\n  *** FAILED: {total} issues must be resolved ***")

    return results

if __name__ == '__main__':
    # C29: a character the console cannot show prints as an escape, never as a crash.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(errors='backslashreplace')
        except (AttributeError, ValueError):
            pass
    import argparse
    ap = argparse.ArgumentParser(
        description='Quality check for a translated legal document.xml.',
        epilog=(
            "Note: --variant defaults to 'uk'. Only pass --variant us if the "
            "user's original prompt explicitly requested US English.\n"
            "Note: --language overrides auto-detection from paragraphs.json. "
            f"Supported: {', '.join(sorted(SUPPORTED_LANGUAGES))}"
        ),
    )
    ap.add_argument('xml_path', help='Path to the translated document.xml')
    ap.add_argument('--verbose', action='store_true',
                    help='Print the first few issues per check.')
    ap.add_argument('--with-source', dest='source_json', default=None,
                    help='paragraphs.json (enables truncation check by length comparison).')
    ap.add_argument('--variant', choices=('uk', 'us'), default='uk',
                    help='English variant for the spelling check (default: uk).')
    # --language is the canonical flag name across the skill. --source-language
    # is kept as a backward-compatible alias for older scripts and docs.
    ap.add_argument('--language', '--source-language', dest='source_language',
                    default=None,
                    help='Source language (overrides auto-detection from paragraphs.json).')
    ap.add_argument('--original', dest='original_xml', default=None,
                    help='The ORIGINAL .docx, or its word/document.xml. Lets the '
                         'doubled-mark and numbering checks report only what the source '
                         'did not already have — a legacy .doc conversion rewrites list structure '
                         'wholesale, and those anomalies are not the translation\'s. '
                         'Strongly recommended whenever numbering is reported.')
    ap.add_argument('--aux-dir', dest='aux_dir', default=None,
                    help='Rev12+: directory containing translated auxiliary XML '
                         '(numbering.xml, headerN.xml, footerN.xml, comments.xml, '
                         'footnotes.xml, endnotes.xml). Pass either the parent of '
                         'word/ or word/ itself. Auxiliary files are scanned for '
                         'source-language remnants. Strongly recommended.')
    ap.add_argument('--styles', dest='styles', default=None,
                    help='Sub-step 17.2: the document\'s styles part - the .docx, or its '
                         'word/styles.xml - so check 15 sees bold a paragraph or character '
                         'style gives. Without it, each run\'s own properties only.')
    args = ap.parse_args()
    if args.styles is not None and not os.path.isfile(args.styles):
        ap.error('--styles: no such file')

    source_language = args.source_language.lower() if args.source_language else None

    results = check(args.xml_path, verbose=args.verbose,
                    source_json=args.source_json,
                    variant=args.variant, source_language=source_language,
                    aux_dir=args.aux_dir, original_xml=args.original_xml,
                    styles=args.styles)

    # STEP 9's VERDICT HAS TO BE ABLE TO LEAVE THIS SCRIPT, and until now it
    # could not. There was no sys.exit for the issues case, so this script
    # exited 0 whatever it found — and verify_diligence.check_step_9, which
    # branches on `returncode == 0`, therefore reported PASS on documents
    # carrying 8 and 32 unresolved issues. Its comment said "quality_check
    # exits non-zero when issues are reported", which was the opposite of true.
    #
    # TWO MANDATORY STEPS DEPENDED ON THIS VERDICT AND NEITHER COULD SEE IT.
    # Step 7's only cover anywhere in the tree is the definition_order check
    # above; it reported into a return value nobody read. Step 6 has no check
    # at all. So one missing exit code silently removed two steps from the
    # end-of-pipeline audit.
    #
    # The total is recomputed the way check() computes it, over the same dict.
    # The loop raises rather than asserting, because `assert` is stripped under
    # `python -O` and because a value that is not a list would otherwise be
    # summed by character count — a wrong exit code instead of a loud failure.
    total = 0
    for _name, _issues in results.items():
        if not isinstance(_issues, list):
            raise TypeError(
                f'quality_check: results[{_name!r}] is '
                f'{type(_issues).__name__}, not a list of issues — the exit '
                'code below cannot be trusted'
            )
        total += len(_issues)

    # 2 = FAIL, matching the 0/1/2 contract verify_diligence documents. Nothing
    # is printed here: the summary above already ends with either
    # "*** PASSED: Document is ready for delivery ***" or
    # "*** FAILED: N issues must be resolved ***", and stdout is deliberately
    # left byte-identical so the change is provably an exit code and nothing
    # else. Step 9's own doc routes what happens next — five attempts, then
    # rule 5a if the finding is a false positive, rule 5b if it is real and no
    # compliant repair exists.
    sys.exit(2 if total else 0)

# === SKILL FILE COMPLETE ===
