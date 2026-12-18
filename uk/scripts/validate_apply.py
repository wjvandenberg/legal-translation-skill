"""Post-apply lost-content validator.

Runs AFTER `apply_translations_textmatch.py` (and optionally after
`strip_noop_tracked_changes.py` + `post_process.py`) and compares the
translation declared in `paragraphs.json` (fields `en`, `en_deleted`,
`en_segments`) against what actually landed in the translated `document.xml`.

The check catches the "clause 5 dropped dates" class of defect, where a
translator wrote e.g.

    {"en_segments": [
      {"type": "regular", "en": "shall commence on "},
      {"type": "ins", "en": "[1 May 2020]"},
      {"type": "regular", "en": ". The road use fee ..."}
    ]}

but the produced document.xml ends up reading `shall commence on []. The road
use fee ...` — the bracket-contained date tokens were lost during text
distribution.

Implementation strategy:

1. Load `paragraphs.json`. For each paragraph with a non-empty `en`,
   `en_deleted`, or `en_segments`, build a set of "required tokens" — all
   words and dates of length >= 3 that the translator declared.
2. Parse the translated `document.xml`. For each paragraph, extract its
   combined text (both `<w:t>` and `<w:delText>`).
3. Compare per-paragraph: flag any required token that does not appear in
   the applied output.

The default run is advisory — the script prints a summary and any missing
tokens, and returns exit code 0. Pass `--strict` to return non-zero on any
miss, which blocks repack.

============================================================================
USAGE
============================================================================

    python validate_apply.py <workdir>/paragraphs.json <workdir>/final/word/document.xml
    python validate_apply.py <workdir>/paragraphs.json <workdir>/final/word/document.xml --strict

There is also an EXTRACTION COMPLETENESS mode, which runs at Step 2 and asks
the opposite question: not "did the declared translation land" but "did the
reading-apart step capture everything the ORIGINAL document has". It is the
only check in the skill that reads the original, and it needs no
document.xml because at Step 2 there is not one yet:

    python validate_apply.py <workdir>/paragraphs.json \
        --extraction-completeness <original>.docx
    python validate_apply.py <workdir>/paragraphs.json \
        --extraction-completeness <original>.docx --strict

Exit codes:
    0 - no misses (always returned in advisory mode)
    1 - misses detected (only in --strict mode); in extraction-completeness
        mode, body text uncaptured (always) or auxiliary text uncaptured
        (only with --strict)
    2 - input/IO error
    3 - extraction-completeness only: VOID, nothing was examined
"""
import argparse
import json
import os
import re
import sys
import zipfile
from collections import defaultdict

from lxml import etree

# rev42: shared predicate with post_process.fix_spacing.
# `_collect_required_tokens` joins en_segments with whitespace
# inserted at every segment boundary where fix_spacing's predicate
# would fire. Mirrors fix_spacing's element-boundary space-insertion
# on the applied side, so declared and applied tokenise identically
# across the post-strip drift gate.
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


try:
    from post_process import will_fix_spacing_fire  # noqa: E402
except (ImportError, SyntaxError) as _exc:
    if _sibling_cut_short('post_process.py', _exc):  # present but cut short: a broken install, SKILL.md rule 6
        _sibling_integrity_exit('post_process.py', _exc)
    # Fallback for environments where post_process isn't importable
    # (e.g. partial install). Inline the rule so validate_apply still
    # works; the post_process version remains the canonical source.
    _DOT_UPPER_ABBR_EXC = (
        'No.', 'no.', 'etc.', 'art.', 'S.p.A.', 'S.r.l.', '..', 'seq.',
    )
    _DOT_SINGLE_RE = re.compile(r'\b[A-Z]\.$')

    def will_fix_spacing_fire(prev_text, curr_text):  # type: ignore[no-redef]
        if not prev_text or not curr_text:
            return False
        pc, cc = prev_text[-1], curr_text[0]
        if pc.isalpha() and cc.isalpha():
            return True
        if pc.isalpha() and cc == '(':
            return True
        if pc == ')' and cc.isalpha():
            return True
        if pc == ';' and cc.isalpha():
            return True
        if pc == ',' and cc.isalpha():
            return True
        if pc == ':' and cc.isalpha():
            return True
        if pc == '.' and cc.isupper():
            if (not _DOT_SINGLE_RE.search(prev_text)
                    and not any(prev_text.endswith(s)
                                for s in _DOT_UPPER_ABBR_EXC)):
                return True
        if pc.isdigit() and cc.isupper():
            return True
        return False

try:
    from source_language_markers import TARGET_LANGUAGE, declared_target, unspaced  # noqa: E402
except (ImportError, SyntaxError) as _exc:  # deleted, or cut short: a broken install, SKILL.md rule 6
    _sibling_integrity_exit('source_language_markers.py', _exc)

def _emit_error(message):
    """Rev27: error helper at top of file (byte position shifted from
    where install pipeline was observed truncating)."""
    print(message, file=sys.stderr)

def _check_self_integrity():
    """Rev27: detect install-time truncation"""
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
            + "=" * 60 + "\n"
        )
        print(msg, file=sys.stderr)
        sys.exit(3)


_check_self_integrity()

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

# Minimum token length to check. Short tokens (< 3 chars) produce too many
# false positives — "a", "to", "of" etc. appear everywhere.
_MIN_TOKEN_LEN = 3

# A "content-bearing" token is an alphanumeric run that may contain an
# embedded period or hyphen (for dates, hyphenated words, abbreviations).
_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.\-]*[A-Za-z0-9]|[A-Za-z0-9]+")

# sentence-boundary glue. An ``ins_then_del`` phantom segment
# ending in ``"...project."`` joined with the next regular segment
# starting in ``"hereinafter ..."`` produces the JSON joined string
# ``"project.hereinafter"`` — which ``_TOKEN_RE`` tokenises as ONE
# token because it allows internal periods (needed for
# ``S.p.A.``, ``art.1234``, ``v.2.3``, ``1234.50``). The applied XML
# keeps the two segments as adjacent ``<w:t>`` runs ``"project."``
# and ``"hereinafter"``; tokenising the joined element-text gives the
# same one-token result, but only because the runs happen to abut
# directly — once ``fix_spacing`` or ``strip_noop`` mutates the XML
# (inserting a space, or removing the phantom wrapper entirely), the
# applied side splits and the declared side does not. The result is a
# false-positive ``"project.hereinafter is missing"`` at the repack
# gate.
#
# The rule that distinguishes a sentence-boundary period from an
# abbreviation period is the *length of the lowercase run preceding
# the period*. ``S.p.A.``, ``i.e.``, ``e.g.``, ``a.m.``, ``p.m.``,
# ``S.r.l.`` all have 1-letter runs before each period (or an
# uppercase letter, which the lookbehind doesn't match). Sentence
# ends like ``project.hereinafter``, ``terminated.thereafter`` have
# 2+ lowercase letters preceding the period. Splitting on
# 2+-lowercase + ``.`` + lowercase preserves every legitimate Latin
# abbreviation pattern while breaking the phantom-glue case.
#
# Implemented as a pre-tokenise normalisation rather than a regex
# change so that the abbreviation token shape (``S.p.A``, ``v.2.3``,
# ``1234.50``) is left exactly as it stands. The substitution
# applies symmetrically to both declared and applied text, so domain
# names (``github.com``) and version numbers (``v.2.3``) tokenise
# consistently and produce no false negatives.
_SENTENCE_GLUE_RE = re.compile(r'(?<=[a-z])(?<=[a-z]{2})\.(?=[a-z])')

# structural words that post_process.py legitimately rewrites
# during Step 6 (Article ↔ Clause for internal cross-references). These
# tokens carry no content value — they're just legal-English structural
# vocabulary. Excluding them from the required-token set means
# validate_apply does not flag a paragraph as "missing Article" merely
# because post_process correctly rewrote it to "Clause" (or vice versa
# for an external reference the operator translated as "Clause" but
# post_process kept as "Article"). The actual content tokens (numbers,
# defined terms, named acts) are still required and still checked.
_STRUCTURAL_WORDS = frozenset({
    'article', 'articles', 'clause', 'clauses',
    'section', 'sections', 'paragraph', 'paragraphs',
    'sub-paragraph', 'subparagraph', 'sub-paragraphs', 'subparagraphs',
})

# PHASE 5: THE SAME CHECK WITH EVERY ALPHABET'S LETTERS. The pattern above knows A to Z, so into Polish it cut
# "miesięcznie" at the accent and asked for "miesi" alone; into another language than English a token is a run of any
# letters and figures. A word of Chinese or Japanese has no space round it, so there each character counts by itself - a
# phrase taken whole would be missed the moment a tracked change or a zero-width space parts it. No word is left out
# as structural: only English has the pass that rewrites one ("Article", "Clause").
_TOKEN_ANY_RE = re.compile(r'[^\W_](?:[\w.\-]*[^\W_])?')
_GLUE_ANY_RE = re.compile(r'(?<=[^\W\d_A-Z]{2})\.(?=[^\W\d_A-Z])')


def _extract_tokens_any(text):
    text = _GLUE_ANY_RE.sub('. ', text.replace('\t', '').replace('\n', '').replace('\r', ''))
    tokens = set()
    for m in _TOKEN_ANY_RE.finditer(text):
        tok = m.group(0)
        if unspaced(tok):
            tokens.update(c for c in tok if unspaced(c))
            tok = ''.join(' ' if unspaced(c) else c for c in tok)
        tokens.update(t.lower() for t in (x.strip('.,;:!?()[]{}\'"-') for x in tok.split()) if len(t) >= _MIN_TOKEN_LEN)
    return tokens


def _extract_tokens(text, target=TARGET_LANGUAGE):
    if not text:
        return set()
    if target != TARGET_LANGUAGE:
        return _extract_tokens_any(text)
    # A TAB OR NEWLINE CONTRIBUTES NO CHARACTER ON EITHER SIDE, and this is the declared
    # half of that rule — `_paragraph_applied_text` is the applied half, and its docstring
    # carries the reasoning for both. Dropped rather than turned into a space, because a
    # space cannot be symmetric: apply may PLACE a tab that the declared `en` never had
    # (extraction emits nothing for a tab, so the operator cannot declare one), and there is
    # then nothing on the declared side to substitute. Removing on both sides is symmetric
    # whether the separator was authored, placed, or absent.
    text = text.replace('\t', '').replace('\n', '').replace('\r', '')
    # pre-split sentence-boundary glue so phantom-segment-plus-
    # regular-segment joins like ``project.hereinafter`` tokenise as
    # two tokens. Symmetric on declared and applied → no false
    # negatives. Preserves Latin abbreviations whose internal periods
    # are preceded by single letters (``S.p.A.``, ``i.e.``, ``e.g.``).
    text = _SENTENCE_GLUE_RE.sub('. ', text)
    tokens = set()
    for m in _TOKEN_RE.finditer(text):
        tok = m.group(0)
        # Strip trailing punctuation that may have been caught.
        tok = tok.strip('.,;:!?()[]{}\'"-')
        if len(tok) < _MIN_TOKEN_LEN:
            continue
        low = tok.lower()
        # skip structural Article/Clause/Section/Paragraph
        # words — they're not content and post_process may rewrite
        # one to the other.
        if low in _STRUCTURAL_WORDS:
            continue
        tokens.add(low)
    return tokens

def _ortho_key(text):
    """Case-fold and collapse whitespace+ZWSP+zero-width-joiners.

    Two segments that produce the same key are orthographic variants of
    one another: the only differences are whitespace/punctuation-class
    noise. `strip_noop_tracked_changes._is_noise_only` collapses such
    (del, ins) pairs in the final XML, so they must collapse here too —
    otherwise `_collect_required_tokens` over-counts and validate_apply
    reports phantom missing tokens like ``particularin`` from
    [del: "in particular"][ins: "in particular"].
    """
    if text is None:
        return ''
    # Collapse any run of unicode whitespace or zero-width characters.
    return re.sub(r'[\s\u200b\u200c\u200d\ufeff]+', ' ', text).strip().lower()

def _dedupe_ortho_pairs(segments):
    """Mirror strip_noop_tracked_changes: a (del, ins) pair whose stripped
    English text is identical contributes only one copy of its tokens.

    The forward-pair case (del then ins) is what strip_noop actually
    unwraps; the reverse-pair case (ins then del of the same text) is
    rare but has the same net effect on the applied document. Both are
    collapsed to a single segment so `_collect_required_tokens` sees
    exactly what the reader sees after strip_noop has run.

    Returns a new list of segments. The original list is unchanged.
    """
    if not segments:
        return segments
    result = []
    i = 0
    n = len(segments)
    while i < n:
        a = segments[i]
        b = segments[i + 1] if i + 1 < n else None
        if (isinstance(a, dict) and isinstance(b, dict)
                and {a.get('type'), b.get('type')} == {'ins', 'del'}):
            key_a = _ortho_key(a.get('en') or '')
            key_b = _ortho_key(b.get('en') or '')
            if key_a and key_a == key_b:
                # Collapse to one copy (prefer the ins, since it's what
                # survives in the reader-visible output).
                keeper = a if a.get('type') == 'ins' else b
                result.append(keeper)
                i += 2
                continue
        result.append(a)
        i += 1
    return result

def _collect_required_tokens(paragraph_entry):
    """Return set_of_required_tokens for this paragraph.

    When the paragraph is represented by ``en_segments`` (one segment per
    tracked-change, comment-reference, or proofing-error boundary), the
    segments are joined before tokenising. Otherwise a word that straddles
    a segment boundary produces fragmented required tokens that will never
    appear in the concatenated applied output — a false positive.

    Examples of the failure mode we are avoiding:

      * A word like ``direction`` split by a ``w:commentReference`` into
        two w:t runs reads as one segment ``dir`` followed by one segment
        ``ection``. Tokenising each segment separately declares ``dir``
        and ``ection`` as required; the applied output has ``direction``;
        neither fragment matches.
      * A hyphenated compound like ``XY-coordinate`` split across an
        ``ins``/``del`` boundary reads as segments ``XY-`` and
        ``coordinate``. After per-segment stripping of trailing
        punctuation the required tokens become ``xy`` and ``coordinate``,
        neither of which matches ``xy-coordinate`` in the applied output.

    Concatenating the segments first makes the check see the same text
    the reader sees. This is a fix to what the validator *sees*, not a
    relaxation of what it requires.

    ORTHO-COLLAPSE: a (del, ins) pair with identical stripped English
    text is collapsed to a single copy before concatenation. Otherwise
    [del: "in particular"][ins: "in particular"] joins to
    ``in particularin particular`` and tokenises to include
    ``particularin`` — a phantom required token that cannot appear in
    the applied output, because ``strip_noop_tracked_changes`` unwraps
    the orthographic-no-op pair and the reader only sees
    ``in particular``. See ``_dedupe_ortho_pairs``.
    """
    return _collect_required_tokens_with_options(paragraph_entry,
                                                  post_spacing_fix=False)


JOURNAL_NAME = 'post_process_journal.json'


def load_spacing_record(paragraphs_json_path):
    """Return the set of texts `fix_spacing` ACTUALLY prepended a space to on
    this run, read from the change journal beside the notes — or None when there
    is no journal to read.

    WHY THIS REPLACED A SIMULATION, AND IT IS THE DEFECT C15 MEASURES. The
    post-strip gate used to PREDICT what `fix_spacing` would do, by importing
    that pass's own per-boundary predicate and re-running it over `en_segments`.
    A prediction is only as good as what the predictor can see, and **`en_segments`
    carry `type` and `en` and nothing else** — measured across the frozen corpus:
    412 segments, two keys. They hold no structural information at all, so the
    simulation cannot know that a rendered tab sits between two segments. The
    moment `fix_spacing` learned to skip such a seam, the prediction and the
    document parted company and this gate would have fired on exactly the seams
    B4 is about — a FALSE POSITIVE at a mandatory gate, which blocks a real run.

    So the declared side now reads the RECORD instead. `post_process` writes the
    journal BEFORE this gate runs — measured on branch 9, and asserted by
    `tests/test_change_journal.py` arm 8 — so the file is on disk by the time we
    are asked. One validator gave two opinions about one file because it was
    guessing; it now reads what happened.

    NO NEW FLAG, NO OPERATOR SWITCH — decision 2c. The journal is found beside
    the notes or it is not found, and when it is not found the caller falls back
    to the prediction, so every existing caller behaves exactly as before.

    MEMBERSHIP, NOT CONSUMPTION, AND THE CHOICE IS DELIBERATE. The record is
    keyed by the moved text rather than by an ordinal, because the declared side
    is a list of segments and the journal a list of document elements, and no
    honest mapping between the two exists at this point in the run. Testing
    membership degrades, in the one ambiguous case — the same string at both a
    bridged and an unbridged seam — to exactly what the prediction did before.
    Consuming from a multiset would instead invent a NEW failure, silently
    dropping an insertion in a paragraph the walk reached second.
    """
    try:
        d = os.path.dirname(os.path.abspath(paragraphs_json_path))
        path = os.path.join(d, JOURNAL_NAME)
        if not os.path.exists(path):
            return None
        with open(path, 'r', encoding='utf-8') as handle:
            journal = json.load(handle)
    except (OSError, ValueError):
        return None
    moved = set()
    for stage in journal.get('stages') or []:
        if stage.get('stage') != 'passes':
            continue
        for edit in stage.get('edits') or []:
            if edit.get('pass') != 'spacing':
                continue
            before, after = edit.get('before'), edit.get('after')
            # Only a LEADING-SPACE insertion is this pass's signature. Anything
            # else under the same pass name is not what the declared side is
            # being asked to mirror, and is left alone rather than guessed at.
            if isinstance(before, str) and after == ' ' + before:
                moved.add(before)
    return moved


def _collect_required_tokens_with_options(paragraph_entry, post_spacing_fix,
                                          spacing_record=None, target=TARGET_LANGUAGE):
    """Underlying token collector with the rev42 fix_spacing flag.

    When `post_spacing_fix=False` (the default, used by the apply-time gate where
    the document has NOT yet been through post_process.fix_spacing), join
    en_segments as-is and tokenise — preserves rev41 behaviour byte-for-byte.

    When `post_spacing_fix=True` (used by the post-strip gate inside
    post_process.py, where fix_spacing has already inserted spaces at element
    boundaries), mirror that insertion on the declared side so declared and
    applied tokenise identically across the gate. TWO ROUTES REACH THAT MIRROR
    and the first is preferred:

      * `spacing_record` supplied — the set of texts the pass RECORDED moving,
        read from the change journal. Insert where the record says it inserted.
      * `spacing_record` None — fall back to PREDICTING with
        `will_fix_spacing_fire`, the rev42 behaviour, for any caller with no
        journal to read.

    `load_spacing_record` above says why the record beats the prediction.
    """
    required = set()
    segments = paragraph_entry.get('en_segments')
    if segments:
        segments = _dedupe_ortho_pairs(segments)
        pieces = []
        prev_text = ''
        for seg in segments:
            if not isinstance(seg, dict):
                continue
            en = seg.get('en') or ''
            # Skip translator placeholder markers.
            if '<<TRANSLATE' in en:
                continue
            if not en:
                continue
            # REGISTER F1, phase 5 step 4: words one author inserted and another struck are NOT required here, on
            # either side (`_paragraph_applied_text` leaves them out too). The tidy-up removes such an insertion whole
            # when it holds nothing else, so requiring them stopped a correct run; where they stay, the delivered-
            # document check and the remnant block judge them.
            if seg.get('type') == 'ins_then_del':
                continue
            if post_spacing_fix and prev_text:
                if spacing_record is not None:
                    inserted = en in spacing_record
                else:
                    inserted = will_fix_spacing_fire(prev_text, en)
                if inserted:
                    pieces.append(' ')
            pieces.append(en)
            prev_text = en
        required |= _extract_tokens(''.join(pieces), target)
    else:
        for field in ('en', 'en_deleted'):
            val = paragraph_entry.get(field)
            if val:
                required |= _extract_tokens(val, target)
    return required

def _struck_inside_insertion(node, p_element):
    """True when a w:delText sits inside a w:ins of this paragraph: words one author inserted and another struck."""
    up = node.getparent()
    while up is not None and up is not p_element:
        if etree.QName(up).localname == 'ins':
            return True
        up = up.getparent()
    return False


def _paragraph_applied_text(p_element):
    """Concatenate all w:t and w:delText in document order (Accept+Reject union).

    A ``<w:tab/>`` OR ``<w:br/>`` CONTRIBUTES NO CHARACTER, and neither does a tab
    STOP. Both halves of that sentence are corrections, made 2026-09-02; the reasoning
    for each is below, because the previous version's reasoning was sound for the case
    it was written for and this is not a case of carelessness.

    IT USED TO APPEND A SPACE at every ``<w:tab/>`` / ``<w:br/>``, to keep the applied
    side tokenising like a declared ``en`` that carries a literal U+0009: declared
    ``"Alpha\\tBeta"`` gives ``{"Alpha", "Beta"}`` via the ``\\t`` boundary, so an
    applied ``"AlphaBeta"`` would read as one token and report a phantom miss. That is
    real, and it is why the space was introduced.

    WHAT IT DID NOT ANTICIPATE IS APPLY *PLACING* A TAB THE DECLARED SIDE CANNOT
    CONTAIN. Extraction emits nothing for a ``<w:tab/>`` (finding F18), so an operator
    translating a table-of-contents entry sees and declares ``"1General provisions4"``
    with no tab in it at all; the tab's position is recoverable only from the source,
    which is what ``apply_translations_textmatch._toc_tab_offsets`` now does. The
    applied text then read ``"1 General provisions EN 4"`` against a declared
    ``"1General provisions EN4"``, and the tokens ``1general`` and ``en4`` were
    reported MISSING although not one character was lost -- 8 phantom misses over 4
    paragraphs, exit 1, and ``repack_docx.py`` aborting with no ``.docx`` written.

    SUBSTITUTING A SPACE ON BOTH SIDES CANNOT FIX THAT, which is worth stating because
    it is the obvious repair: the declared side has no tab to substitute, so the
    asymmetry survives. REMOVAL is the only symmetric choice, and it is also the
    convention the rest of the package already keeps -- extraction emits nothing for a
    tab, and ``apply_translations_textmatch.get_paragraph_text`` inserts no space at
    one, so a party grid deliberately matches as ``"Party AParty B"``. This function
    was the only place in the tree that disagreed. The declared side drops ``\\t`` and
    ``\\n`` in ``_extract_tokens`` for the same reason, so the two remain symmetric
    whether the tab was authored, placed, or absent.

    IT ALSO COUNTED TAB STOPS AS TABS, and its own claim to be "symmetric on documents
    that have no tab/br elements" was therefore false for any paragraph with a ruler:
    ``p_element.iter()`` reaches ``w:pPr/w:tabs/w:tab``, which declares a POSITION and
    renders nothing. A table-of-contents entry with a left stop and a right dot-leader
    stop gained two spaces at the head of its text. Harmless in effect -- leading
    whitespace splits no token -- but it meant this check measured text the document
    does not contain. ``quality_check._missing_space_issues`` excludes stops with this
    exact test and its docstring names THIS function as the check it converged with:
    one of the two handled the ruler and the other did not.
    """
    pieces = []
    for node in p_element.iter():
        tag = etree.QName(node).localname
        if tag == 'delText' and _struck_inside_insertion(node, p_element):
            continue                # register F1: struck inside an insertion, left out on the declared side too
        if tag in ('t', 'delText') and node.text:
            pieces.append(node.text)
        # A rendered tab and a line break contribute nothing; a tab STOP is not even a
        # rendered tab. Nothing is appended for any of the three, so the branch is kept
        # only to document that they were considered rather than overlooked.
    return ''.join(pieces)

def _normalise_paragraph_text(text):
    """Return the paragraph's source text for matching. Matches the normalisation
    used by apply_translations_textmatch.py (which joins all w:t text)."""
    return re.sub(r'\s+', ' ', text or '').strip()

def validate(paragraphs_json_path, document_xml_path, post_spacing_fix=False):
    """Return (misses_by_paragraph, total_required, total_present).

    matching is **content-based** rather than positional. Each
    paragraphs.json entry is paired with the applied document.xml
    paragraph that has the highest token-set overlap with the entry's
    declared en-text, using a greedy claim-and-lock assignment in
    descending order of token-set distinctiveness. This eliminates the
    false-positive misses that the positional matcher produced after
    Step 7 (`reorder_definitions`) shuffled the definitions section in
    document.xml — paragraphs.json is still in source order, but
    document.xml has the alphabetically-reordered definitions, so
    positional alignment broke for every reordered paragraph.

    Falls back to positional matching when content-based matching
    finds no high-confidence pair (e.g. for very short en strings
    with no distinctive tokens).
    """
    with open(paragraphs_json_path, 'r', encoding='utf-8') as f:
        entries = json.load(f)

    tree = etree.parse(document_xml_path)
    root = tree.getroot()

    target = declared_target(paragraphs_json_path)      # phase 5: the language translated into
    # Collect applied paragraphs from document.xml.
    applied_paragraphs = []  # list of (paragraph_idx, applied_text, applied_tokens)
    for ai, p in enumerate(root.iter(f'{{{W}}}p')):
        atext = _paragraph_applied_text(p)
        if atext.strip():
            applied_paragraphs.append((ai, atext, _extract_tokens(atext, target)))

    # Index json entries with non-empty required tokens.
    # rev42: when called with `post_spacing_fix=True` (from the post-strip
    # gate inside post_process.py, after fix_spacing has inserted spaces
    # at element boundaries on the applied side), the declared-side
    # required tokens are built so the comparison is symmetric. When called
    # without the flag (apply-time gate, before fix_spacing runs), declared
    # tokens match the raw post-distribute applied text — rev41 behaviour.
    #
    # WHICH ROUTE WAS TAKEN IS PRINTED, NEVER INFERRED. A gate that reads a
    # record on one run and guesses on the next, reporting the same way for
    # both, is a gate whose verdict cannot be interpreted — and the fallback
    # is silent by construction, because a missing file looks like nothing.
    spacing_record = None
    if post_spacing_fix:
        spacing_record = load_spacing_record(paragraphs_json_path)
        if spacing_record is None:
            print(f'  [spacing] no {JOURNAL_NAME} beside the notes — '
                  f'PREDICTING fix_spacing rather than reading it')
        else:
            print(f'  [spacing] read {JOURNAL_NAME}: '
                  f'{len(spacing_record)} text(s) the pass recorded moving')
    indexed_entries = []  # list of (json_idx, entry, required_tokens)
    for ji, entry in enumerate(entries):
        req = _collect_required_tokens_with_options(
            entry, post_spacing_fix=post_spacing_fix,
            spacing_record=spacing_record, target=target)
        if req:
            indexed_entries.append((ji, entry, req))

    # Content-based greedy matching. Process entries in descending
    # order of token-set size (most distinctive first) so they claim
    # their best-overlap doc paragraph before less distinctive
    # entries get a chance to collide on the same target.
    indexed_entries_by_dist = sorted(
        indexed_entries, key=lambda x: len(x[2]), reverse=True)

    matched = {}  # json_idx -> (applied_idx, applied_text, applied_tokens)
    used_applied = set()
    for ji, entry, required in indexed_entries_by_dist:
        best_overlap = -1
        best_choice = None
        for ai, atext, atokens in applied_paragraphs:
            if ai in used_applied:
                continue
            overlap = len(required & atokens)
            if overlap > best_overlap:
                best_overlap = overlap
                best_choice = (ai, atext, atokens)
        if best_choice is None:
            continue
        # Confidence threshold: at least 50% of required tokens
        # must be covered by the chosen paragraph for content match
        # to be considered reliable. Below threshold, leave unmatched
        # so the positional fallback can try (some paragraphs have
        # very few distinctive tokens).
        if best_overlap / max(len(required), 1) >= 0.50:
            matched[ji] = best_choice
            used_applied.add(best_choice[0])

    # Positional fallback for entries that did not get a high-
    # confidence content match. Rare in practice; covers very short
    # en strings (single-word definitions, headings, etc.).
    for pos_i, (ji, entry, required) in enumerate(indexed_entries):
        if ji in matched:
            continue
        if pos_i < len(applied_paragraphs):
            ai, atext, atokens = applied_paragraphs[pos_i]
            if ai not in used_applied:
                matched[ji] = (ai, atext, atokens)
                used_applied.add(ai)

    misses_by_paragraph = []
    total_required = 0
    total_present = 0
    for ji, entry, required in indexed_entries:
        choice = matched.get(ji)
        if choice is None:
            # No match found at all — nothing to validate against.
            continue
        applied_idx, applied_text, applied_tokens = choice
        missing = required - applied_tokens
        total_required += len(required)
        total_present += len(required & applied_tokens)
        if missing:
            hints = _diagnose_miss(entry, missing, applied_text)
            miss_record = {
                'idx': entry.get('idx', ji),
                'missing_tokens': sorted(missing),
                'sample_en': (entry.get('en') or '')[:120],
                'sample_applied': applied_text[:120],
            }
            if hints:
                miss_record['hints'] = hints
            misses_by_paragraph.append(miss_record)

    return misses_by_paragraph, total_required, total_present

def _diagnose_miss(entry, missing, applied_text):
    """Return a list of human-readable hints for why this paragraph's
    required tokens are reported missing. Every hint is advisory — the
    translator still checks the actual output.

    Pattern 1: consecutive same-type TC cluster.
    ``extract_paragraphs`` flagged this paragraph as having 2+ adjacent
    <w:ins> / <w:del> wrappers. The defect class is the "PS → P S"
    seam-split. Route to the Scrambled-whole-word-edits fix.

    Pattern 2: ortho-collapse phantom.
    A word like ``particularin`` is flagged missing even though ``in``
    and ``particular`` both appear. This smells like a (del, ins) pair
    with identical English text where _collect_required_tokens was
    still double-counting. This indicates a latent bug if it still
    appears after Lever 2 lands.

    Pattern 3: short upper-case acronym missing.
    Tokens that are all uppercase and short (2-4 chars, e.g. ``USA``,
    ``VAT``) are typically protected by digit/alpha rules but can still
    be lost when the surrounding XML is heavily fragmented.
    """
    hints = []

    # Pattern 1
    if entry.get('tc_cluster_hits'):
        cluster_types = ', '.join(
            sorted({h.get('type') for h in entry['tc_cluster_hits']
                    if isinstance(h, dict) and h.get('type')})
        )
        hints.append(
            f"This paragraph was flagged at extract time as containing "
            f"consecutive same-type TC cluster(s) (type={cluster_types}). "
            f"See `skill-docs/04-translate.md` ('Scrambled / character-fragmented "
            f"whole-word edits', or run "
            f"'python scripts/validate_apply.py <paragraphs.json> "
            f"--report-clusters --apply-zwsp' for belt-and-suspenders "
            f"protection. Note: apply_translations_textmatch.py already "
            f"inserts ZWSP at wrapper boundaries automatically since "
            f"so usually no action is required."
        )

    # Pattern 2
    phantom_like = [
        tok for tok in missing
        if len(tok) >= 8 and any(
            tok.startswith(p) and tok.endswith(s)
            for p in ['in', 'the', 'of', 'to', 'on', 'at', 'by']
            for s in ['in', 'the', 'of', 'to', 'on', 'at', 'by']
        ) and tok != f"{tok[:2]}{tok[2:]}"  # heuristic only
    ]
    if phantom_like:
        hints.append(
            "One or more missing tokens look like concatenations of two "
            "function words (e.g. 'particularin', 'ofthe'). This is the "
            "signature of an ortho-collapse del/ins pair — the del and "
            "ins carry the same English text and strip_noop unwraps one "
            "copy. Since  validate_apply de-duplicates these at "
            "token-collection time; if you see this hint it indicates a "
            "new shape of ortho-collapse that _dedupe_ortho_pairs does "
            "not yet cover."
        )

    # Pattern 3
    short_acronyms = [tok for tok in missing
                      if 2 <= len(tok) <= 4 and tok.isupper()]
    if short_acronyms:
        hints.append(
            f"Short acronym(s) missing: {sorted(short_acronyms)!r}. "
            "Check whether the source wraps each letter in a separate "
            "<w:ins> or <w:r> element — if so, treat it as a TC cluster "
            "(see Pattern 1 hint) or as the 'Scrambled / character-"
            "fragmented whole-word edits' case) in `skill-docs/04-translate.md`."
        )

    return hints

ZWSP = '\u200b'

def _inject_zwsp(en_text):
    """Insert one ZWSP between pairs of adjacent alpha characters in
    short (1-3 char) runs inside a cluster-flagged en string.

    The 1-3 char window is the signature of a real cluster fragment
    (single-letter / 2-letter / short-acronym wrappers). Longer runs
    are real words that already distribute cleanly and should not get
    ZWSPs sprinkled through them.
    """
    if not en_text:
        return en_text
    out = []
    for i, ch in enumerate(en_text):
        if (i > 0 and ch.isalpha()
                and en_text[i - 1].isalpha()
                and i < 4):
            out.append(ZWSP)
        out.append(ch)
    return ''.join(out)

def report_and_fix_clusters(paragraphs_json_path, apply_zwsp=False):
    """Inspect paragraphs.json for cluster-flagged paragraphs.

    Default (apply_zwsp=False): print a report naming each flagged
    paragraph, the cluster type+count, and the source/en text of the
    affected segments. Used for diagnostic pre-apply sanity.

    apply_zwsp=True: rewrite paragraphs.json in place, injecting a ZWSP
    between short alpha-alpha runs inside each cluster-flagged en
    string. Belt-and-suspenders layer behind the apply-time auto-ZWSP
    that ``apply_translations_textmatch.py`` performs.

    Returns (report_lines, changes_made).
    """
    with open(paragraphs_json_path, 'r', encoding='utf-8') as f:
        entries = json.load(f)

    flagged = [e for e in entries if e.get('tc_cluster_hits')]
    report = [
        f'paragraphs.json: {len(entries)} paragraphs, '
        f'{len(flagged)} flagged with consecutive-same-type TC clusters.'
    ]
    if not flagged:
        report.append('  No action required. (Cluster-merge ZWSP protection '
                      'in apply_translations_textmatch.py also runs '
                      'automatically.)')
        return report, 0

    changes = 0
    for entry in flagged:
        idx = entry.get('idx')
        hits = entry.get('tc_cluster_hits') or []
        cluster_types = {
            h.get('type') for h in hits if isinstance(h, dict)
        }
        summary = ', '.join(
            f"{h.get('count')}× <w:{h.get('type')}>"
            for h in hits if isinstance(h, dict)
        )
        report.append(f'  idx={idx}: {summary}')
        segs = entry.get('en_segments') or entry.get('tc_segments') or []
        for i, seg in enumerate(segs):
            if not isinstance(seg, dict):
                continue
            if seg.get('type') not in cluster_types:
                continue
            src_text = (seg.get('text') or '').strip()
            en_text = (seg.get('en') or '').strip()
            report.append(
                f'      seg[{i}] type={seg["type"]}: '
                f'src={src_text[:60]!r} en={en_text[:60]!r}'
            )
            if apply_zwsp and en_text:
                new_en = _inject_zwsp(seg['en'])
                if new_en != seg['en']:
                    seg['en'] = new_en
                    changes += 1

    if apply_zwsp and changes:
        with open(paragraphs_json_path, 'w', encoding='utf-8') as f:
            json.dump(entries, f, ensure_ascii=False, indent=1)
        report.append(f'Rewrote {paragraphs_json_path}: '
                      f'{changes} segment(s) updated with ZWSP protection.')

    return report, changes

# ==========================================================================
# EXTRACTION COMPLETENESS — registers C28, C12 and M1.
# ==========================================================================
# WHAT IT ASSERTS, AND WHY NO OTHER CHECK IN THIS TREE CAN. Every
# post-production check compares the run's output against paragraphs.json --
# WHICH THE RUN ITSELF WROTE AT STEP 2. So if extraction never captured a
# span, nothing downstream can know it existed: validate_apply's own token
# comparison, quality_check --with-source, lexicon_compliance and both drift
# gates would each faithfully confirm that the run applied whatever the JSON
# said. This mode is the only comparison in the skill that reads the ORIGINAL
# DOCUMENT and asks what is missing from the capture.
#
# WHY IT IS A MODE HERE RATHER THAN A SCRIPT OF ITS OWN. A Cowork skill that
# holds more than 200 files will not install; the publisher adds a README to
# each published skill's root; and this tree is already 198 files. Exactly one
# slot remains and the packaging manifest is its declared claimant. This check
# compares what was DECLARED against what the document HAS, which is this
# script's existing job with a different pair of inputs.
#
# IT READS THE ORIGINAL INDEPENDENTLY BUT HONOURS THE SAME TEXT CONTRACT, and
# that distinction is the design. Importing extract_paragraphs' reader would
# share extract_paragraphs' blind spots, which is the defect being closed. But
# APPROXIMATING its contract is worse than sharing it: the first version of
# this comparison collected w:t elements and nothing else, and reported four
# paragraphs lost on real documents that were not lost at all --
# extract_paragraphs walks the paragraph in document order and emits a newline
# at every PLAIN <w:br/> (a page break emits nothing, being structural), so a
# paragraph holding a line break reads "A\nB" in the notes and "AB" to a
# w:t-only reader. Same contract, different code, and a test asserts the two
# agree on a fixture built for it.
#
# IT PRINTS PARAGRAPH INDICES AND LENGTHS, NEVER DOCUMENT TEXT. A completeness
# report is exactly the artefact somebody pastes into an email, and this one
# names positions rather than content so that doing so is safe.
#
# THE PARTS IT EXAMINES ARE DISCOVERED BY GLOBBING THE ARCHIVE, never listed.
# A control whose file list is hardcoded quietly stops covering whatever the
# list forgot -- and unreadable members are REPORTED, never skipped, because a
# scan whose denominator can shrink in silence is not a scan.

_COMPLETENESS_WS = re.compile(r'\s+')
# A paragraph carrying no letter at all -- a bare page number, a rule of
# dashes -- is not translatable content. Counting one as uncaptured is the
# count-not-content trap that made an earlier conversion probe overstate its
# loss by an order of magnitude.
_COMPLETENESS_LETTER = re.compile(r'[^\W\d_]', re.UNICODE)
# Below this fraction of a paragraph's characters, the longest capture that
# sits inside it is a coincidental short word rather than evidence of capture.
_COMPLETENESS_COVERED = 0.60


def _completeness_norm(text):
    """Collapse whitespace runs to one space and strip. Stated because it is
    the only normalisation applied: the comparison is otherwise character
    exact, and a token-set comparison here would inherit the very blindness
    this mode exists to escape."""
    return _COMPLETENESS_WS.sub(' ', text or '').strip()


def _completeness_para_texts(root):
    """extract_paragraphs.py's full_text contract, restated (see the block
    above). Returns [(paragraph_index, text)] for paragraphs carrying text."""
    out = []
    for idx, p in enumerate(root.iter(f'{{{W}}}p')):
        pieces = []
        for child in p.iter():
            if child.tag == f'{{{W}}}t' and child.text:
                pieces.append(child.text)
            elif child.tag == f'{{{W}}}br':
                if child.get(f'{{{W}}}type', '') != 'page':
                    pieces.append('\n')
        text = ''.join(pieces).strip()
        if text:
            out.append((idx, text))
    return out


def _completeness_parts(zf):
    """Every archive member that actually carries paragraph text, found by
    globbing. Returns (parts, unreadable) where parts maps member name to the
    list this reader produced."""
    parts, unreadable = {}, []
    for name in sorted(zf.namelist()):
        if not name.startswith('word/') or not name.endswith('.xml'):
            continue
        try:
            root = etree.fromstring(zf.read(name))
        except Exception as exc:
            unreadable.append((name, type(exc).__name__))
            continue
        found = _completeness_para_texts(root)
        if found and _side_kind(name) in ('header', 'footer'):
            found = _completeness_hf_texts(root)
        if found:
            parts[name] = found
    return parts, unreadable


class _HfText(str):
    """A header or footer paragraph as Step 8b's capture writes it, a field as
    <<PAGE>> (register G18), with its text as Word shows it in `shown`."""
    shown = ''


def _completeness_hf_texts(root):
    """What the header and footer script writes, read here again and not imported, so
    that a text its reader skips is still missed here: a paragraph's own w:t texts
    in order, each cached result of a field read as <<TYPE>>."""
    out, shown, p_tag = [], dict(_completeness_para_texts(root)), f'{{{W}}}p'
    for idx, p in enumerate(root.iter(p_tag)):
        pieces, state, kind = [], '', None       # state: '' | 'begin' | 'separate'
        for el in p.iter(f'{{{W}}}t', f'{{{W}}}br', f'{{{W}}}tab', f'{{{W}}}ptab', f'{{{W}}}cr',
                         f'{{{W}}}fldChar', f'{{{W}}}instrText'):
            up = el.getparent()
            while up is not p and up.tag != p_tag:
                up = up.getparent()
            if up is not p:                      # a text box's paragraph is read as its own
                continue
            if el.tag == f'{{{W}}}fldChar':
                state = el.get(f'{{{W}}}fldCharType', '').replace('end', '')
                kind = kind if state == 'separate' else None
            elif el.tag == f'{{{W}}}instrText':
                kind = kind or ((el.text or '').split() or [None])[0]
            elif state == 'separate':
                if el.text:
                    pieces.append(f"<<{(kind or 'FIELD').upper()}>>")
            elif not state and el.tag == f'{{{W}}}t':
                pieces.append(el.text or '')
            elif (not state and el.getparent().tag == f'{{{W}}}r'
                  and el.get(f'{{{W}}}type', '') not in ('page', 'column')):
                pieces.append(' ')               # a tab or a line break, by whitespace (A31)
        text = _HfText(''.join(pieces).strip())
        if text:
            text.shown = shown.get(idx, '')
            out.append((idx, text))
    return out


def _completeness_fragments(zf, name, directory):
    """Indices of the paragraphs of a footnote, endnote or glossary part whose
    every letter-bearing w:t is a key of that part's own file, saved at Step 8d
    or 8e fragment by fragment, so no whole paragraph stands in it (F54)."""
    fname = _SIDE_NOTE_DECL.get(_side_kind(name))
    if not fname:
        return set()
    try:
        with open(os.path.join(directory, fname), 'r', encoding='utf-8') as handle:
            kept, translated = _side_table(json.load(handle))
    except (OSError, ValueError, TypeError, AttributeError):
        return set()              # absent or unreadable: the glob above has already said which
    keys, out = kept | translated, set()
    for idx, p in enumerate(etree.fromstring(zf.read(name)).iter(f'{{{W}}}p')):
        texts = [t.text for t in p.iter(f'{{{W}}}t') if _side_letters(t.text)]
        if texts and all(t in keys for t in texts):
            out.add(idx)
    return out


# The pipeline's own records beside the notes: none is a capture, so none is read or listed as one (register G16).
_NOT_CAPTURES = ('source_language.json', 'lexicon_read_receipt.json', JOURNAL_NAME, '.validate-state.json',
                 'accepted_consequences.json')


def _completeness_captures(directory):
    """Every string value in every JSON beside the notes file, at any depth.

    DISCOVERED BY GLOB AND NOT BY A LIST OF FILENAMES, because a capture under
    a name nobody predicted is still a capture -- and a check that demanded
    'footnotes.json' would report a loss wherever the operator chose another
    name. Returns (normalised strings, files read, files that would not
    parse)."""
    strings, read, failed = [], [], []

    def walk(obj):
        if isinstance(obj, str):
            strings.append(obj)
        elif isinstance(obj, dict):
            for value in obj.values():
                walk(value)
        elif isinstance(obj, list):
            for value in obj:
                walk(value)

    try:
        names = sorted(os.listdir(directory))
    except OSError as exc:
        return set(), [], [(directory, type(exc).__name__)]
    for name in names:
        if not name.endswith('.json') or name in _NOT_CAPTURES:
            continue
        path = os.path.join(directory, name)
        try:
            with open(path, 'r', encoding='utf-8') as handle:
                walk(json.load(handle))
        except Exception as exc:
            failed.append((name, type(exc).__name__))
            continue
        read.append(name)
    normalised = [_completeness_norm(s) for s in strings]
    return set(n for n in normalised if n), read, failed


def _completeness_accounted(text, captured_set, captured_list):
    """(is it accounted for, coverage fraction). Exact match, or the paragraph
    sits inside a capture, or a capture accounts for most of it."""
    norm = _completeness_norm(text)
    if not norm:
        return True, 1.0
    if norm in captured_set:
        return True, 1.0
    for cap in captured_list:
        if norm in cap:
            return True, 1.0
    longest = 0
    for cap in captured_list:
        if len(cap) > longest and cap in norm:
            longest = len(cap)
    fraction = longest / len(norm)
    return fraction >= _COMPLETENESS_COVERED, fraction


def _completeness_producer(zf):
    """The producing application from docProps/app.xml. NEVER docProps/
    core.xml, which names the author."""
    if 'docProps/app.xml' not in zf.namelist():
        return '(no app.xml)'
    try:
        root = etree.fromstring(zf.read('docProps/app.xml'))
    except Exception as exc:
        return f'(unreadable: {type(exc).__name__})'
    for el in root.iter():
        if etree.QName(el).localname == 'Application':
            return (el.text or '').strip() or '(empty)'
    return '(no Application element)'


def check_extraction_completeness(original_docx, paragraphs_json, strict=False):
    """Compare the ORIGINAL document's text against what Step 2 captured.

    Returns an exit code: 0 complete, 1 text unaccounted for, 2 IO error,
    3 VOID (nothing was examined, which is never the same as clean).
    """
    try:
        with open(paragraphs_json, 'r', encoding='utf-8') as handle:
            notes = json.load(handle)
    except Exception as exc:
        print(f'validate_apply: cannot read {paragraphs_json}: {exc}',
              file=sys.stderr)
        return 2
    try:
        archive = zipfile.ZipFile(original_docx)
    except Exception as exc:
        print(f'validate_apply: cannot open {original_docx}: {exc}',
              file=sys.stderr)
        return 2

    with archive as zf:
        parts, unreadable = _completeness_parts(zf)
        producer = _completeness_producer(zf)
        by_fragment = {n: _completeness_fragments(zf, n, os.path.dirname(os.path.abspath(paragraphs_json)))
                       for n in parts}

    print('=' * 76)
    print('EXTRACTION COMPLETENESS — the ORIGINAL document against what was captured')
    print('=' * 76)
    print('  This is the only check in the skill that reads the original document.')
    print('  Every other one compares the run against notes the run itself wrote, so')
    print('  a span extraction never captured is invisible to all of them.')
    print('  It prints paragraph INDICES and LENGTHS, never document text.')

    captured, read, failed = _completeness_captures(
        os.path.dirname(os.path.abspath(paragraphs_json)))
    captured_list = sorted(captured, key=len, reverse=True)

    print(f'\n  WHAT WAS READ')
    print(f'    archive members carrying paragraph text : {len(parts)}')
    print(f'    capture files read                      : {len(read)} {read}')
    if failed:
        print(f'    capture files that would NOT parse      : {failed}')
        print('    Those files were NOT searched. Treat every result below as')
        print('    provisional until they parse.')
    if unreadable:
        print(f'    archive members that would NOT parse    : {unreadable}')
    if not parts:
        print('\n  VOID — no part of this archive carries paragraph text. Nothing was')
        print('  compared, which is never the same as nothing being wrong.')
        return 3

    print(f'\n  THE LIMIT OF THIS ANSWER, stated because it cannot be measured from here')
    print(f'    producing application: {producer!r}')
    print('    This speaks for the .docx it was given and for nothing before it. If')
    print('    that file is the output of a .doc conversion, whatever the conversion')
    print('    dropped was never in it, so no comparison made here can see the loss.')
    print('    Compare the aux inventory before and after conversion to close that.')

    body_name = 'word/document.xml'
    body = parts.get(body_name, [])
    declared = set()
    for entry in notes:
        if isinstance(entry, dict):
            norm = _completeness_norm(entry.get('text'))
            if norm:
                declared.add(norm)

    # THE BODY ARM IS STRICT AGAINST THE `text` FIELD AND NOTHING ELSE, AND THE FIRST
    # VERSION WAS NOT -- IT PASSED FOR THE WRONG REASON, WHICH IS THIS PROJECT'S COMMONEST
    # DEFECT AND WAS CAUGHT BY ITS OWN NEGATIVE INPUT.
    #
    # The generous search below -- every string at any depth in every JSON beside the notes
    # -- is right for AUXILIARY parts, where the operator may capture footnotes under any
    # filename in any shape. Applied to the BODY it is wrong twice over. `paragraphs.json`
    # entries carry a `runs` array whose every element holds a `text` key REPEATING the
    # paragraph's own text, so a body paragraph deleted from the `text` field is still found
    # in the same file's `runs` and cleared. Measured: with the two-w:t paragraph truncated
    # to its first w:t, the check printed `captured in paragraphs.json : 7` one line above
    # `NOT captured : 0` -- the two numbers disagreeing inside one report, which is the
    # tell.
    #
    # And it is wrong on the merits, not merely on this input: the `text` field IS
    # extraction's product. It is what the operator translates and what every later gate
    # baselines against, so a paragraph absent from it is uncaptured however much of it
    # survives elsewhere in the file. The coverage fraction is kept and PRINTED because it
    # tells the operator whether they are looking at a split paragraph or at nothing at all
    # -- but it decides nothing here.
    print(f'\n  BODY — {body_name}, the one part extract_paragraphs.py reads')
    hard = []
    for idx, text in body:
        if _completeness_norm(text) in declared:
            continue
        _accounted, fraction = _completeness_accounted(text, captured, captured_list)
        hard.append((idx, len(text), fraction))
    print(f'    paragraphs carrying text : {len(body)}')
    print(f'    captured in paragraphs.json : {len(body) - len(hard)}')
    print(f'    NOT captured             : {len(hard)}')
    for idx, length, fraction in hard[:25]:
        print(f'      paragraph index {idx}: {length} chars, '
              f'{fraction:.0%} of it found elsewhere in the workdir (diagnostic only)')
    if len(hard) > 25:
        print(f'      ... {len(hard) - 25} more (suppressed)')

    print(f'\n  AUXILIARY PARTS — by CONTENT, not by membership of the archive')
    print('    Asking whether the part EXISTS is the question Step 2 used to ask, and')
    print('    a part can exist, be empty, and pass. These are its text paragraphs.')
    aux_missing = 0
    aux_parts = 0
    for name in sorted(parts):
        if name == body_name:
            continue
        aux_parts += 1
        texts = parts[name]
        letters = [(i, t) for i, t in texts if _side_letters(_SIDE_FIELD.sub('', t))]
        unaccounted = []
        for idx, text in letters:
            if idx in by_fragment[name]:
                continue
            ok, fraction = _completeness_accounted(text, captured, captured_list)
            if not ok and getattr(text, 'shown', ''):
                ok, fraction = _completeness_accounted(text.shown, captured, captured_list)
            if not ok:
                unaccounted.append((idx, len(text), fraction))
        aux_missing += len(unaccounted)
        flag = '   <-- NOT ACCOUNTED FOR' if unaccounted else ''
        print(f'    {name:<34s} {len(texts):3d} text para(s), '
              f'{len(letters):3d} carrying letters, '
              f'{len(unaccounted):3d} unaccounted{flag}')
        for idx, length, fraction in unaccounted[:10]:
            print(f'        paragraph index {idx}: {length} chars, '
                  f'{fraction:.0%} accounted for')

    print('\n' + '=' * 76)
    if hard:
        print(f'  FAIL — {len(hard)} body paragraph(s) exist in the original and in no')
        print('  capture. Extraction did not read them, so nothing downstream can.')
        return 1
    print('  BODY COMPLETE — every text-bearing body paragraph is captured.')
    if aux_missing:
        print(f'  {aux_missing} auxiliary paragraph(s) across {aux_parts} part(s) are not')
        print('  accounted for by any capture.')
        if strict:
            print('  FAIL (--strict): auxiliary text must be captured before delivery.')
            return 1
        print('  This is a WORK LIST, not a verdict: at Step 2 the auxiliary')
        print('  translators have not run yet. Re-run with --strict before repacking,')
        print('  when a capture is supposed to exist for every one of them.')
    elif aux_parts:
        print('  AUXILIARY COMPLETE — every auxiliary paragraph is accounted for.')
    return 0


# ==========================================================================
# DELIVERED-DOCUMENT CHECK — branch 11 slice 1: registers C1 and C18, and the
# anchor half of A1 and A2.
# ==========================================================================
# WHAT IT ASSERTS, AND WHY NO OTHER CHECK HERE CAN. Every other post-apply
# check reads either the notes the run wrote -- so it cannot see what apply,
# post_process and the reorder did -- or word TOKENS, which carry neither order
# nor punctuation nor whitespace. C1 is the cost: a token-set comparison passed
# a deleted word because the same word occurred elsewhere in the paragraph.
# This mode rebuilds BOTH readings of every body paragraph from the DELIVERED
# document -- every tracked change accepted, every one rejected -- and asks for
# each declared paragraph there CHARACTER FOR CHARACTER, once the change
# journal's recorded edits are applied to the declared side. It also counts
# footnote, endnote and comment anchors against the ORIGINAL, because an anchor
# is not text and no text comparison can see one go.
#
# ONE TEXT CONTRACT, THE JOURNAL'S: text and deleted text in document order,
# each element owned by its NEAREST paragraph, a tab and a line break adding
# nothing -- exactly _paragraph_applied_text above and post_process's
# journal_paragraph_texts. A declared tab or newline is therefore dropped on
# the declared side too. What that gives up is seeing a lost line break as
# TEXT, which is a layout question and branch 18's.
#
# MATCHED BY TEXT, NEVER BY POSITION. Step 7 permutes the definitions, and a
# positional pairing mispaired 127 entries across the corpus (L1). A delivered
# paragraph can satisfy one declared entry at most.
#
# IT PRINTS INDICES, CLASSES AND LENGTHS, NEVER DOCUMENT TEXT, for the reason
# the extraction-completeness block gives: a report like this gets pasted.
# It judges nothing about the English. Every test here is an equality.
#
# TWO THINGS APPLY DOES THAT A MIXED-STRING EQUALITY MISREADS, fixed 2026-09-24
# (4) after both were measured on the corpus as the check's OWN defects:
# (a) apply collapses an adjacent del/ins pair of the same English into plain
# text, so the delivered mixed string holds one copy where the notes hold two
# -- such a declaration is matched by its two READINGS instead; and (b) the
# journal's `before` is what post_process SAW, which is apply's output, so on a
# paragraph apply had already changed an exact-text lookup misses it -- the
# journal's edit is then REBASED onto the declaration where the two agree, and
# what is left is apply's own change, judged like any other.
#
# SLICE 2a, 2026-09-25 -- U+200B (C8) AND BRACKETS (B3 and A15 on D08). A
# U+200B the notes declare is operator scaffolding (J1: the device is right,
# its survival the defect), so it is dropped from the declared side -- and from
# the delivered readings too, for the TEXT comparison only, because every one a
# delivered reading carries is its own finding, class zwsp. Kept in the text
# comparison it would be reported twice, the second time as 'punctuation'. One
# that replaced a visible space still shows as a lost space.
# Brackets ( ) [ ] { }, full-width forms folded, per paired paragraph: the
# declared readings the text comparison used against the delivered ones, a
# FINDING; with --original, against the SOURCE paragraph found by extraction's
# text: a delivered reading unbalanced where the same reading of the source
# balances, a FINDING (a naive balance test raised 15 alarms on the corpus,
# list markers among them, and this none); A15's signature -- accept as the
# source's, reject not -- COUNTED, being a repair the notes declare (Wouter,
# 2026-09-25); any other difference from the source, a count only.

_DELIV_ANCHORS = ('footnoteReference', 'endnoteReference', 'commentReference',
                  'commentRangeStart', 'commentRangeEnd')
_DELIV_SIMILAR = 0.60
# A journal record is rebased onto a declaration only when its `before` is this
# close to it: apply's own change is a character or two, and a looser match
# could replay one paragraph's edit onto another.
_DELIV_REBASE = 0.90
_DELIV_ZWSP = '\u200b'
_DELIV_DONE = object()                             # a pending entry the rebase settled
_DELIV_FOLD = str.maketrans('（）［］｛｝【】〔〕', '()[]{}[][]')


def _deliv_brackets(text):
    """Counts of ( ) [ ] { } in `text`, full-width and CJK lenticular forms
    folded, so a translation that swaps the form is no bracket change."""
    t = (text or '').translate(_DELIV_FOLD)
    return tuple(t.count(c) for c in '()[]{}')


def _deliv_unbalanced(c):
    return c[0] != c[1] or c[2] != c[3] or c[4] != c[5]


def _deliv_readings(root):
    """[(index, mixed, accept, reject)] for every body paragraph carrying text.

    mixed is the journal's contract (w:t and w:delText); accept drops text
    inside w:del and keeps text inside w:ins; reject is the reverse."""
    t_tag, dt_tag, p_tag = f'{{{W}}}t', f'{{{W}}}delText', f'{{{W}}}p'
    del_tag, ins_tag = f'{{{W}}}del', f'{{{W}}}ins'
    paragraphs = list(root.iter(p_tag))
    owner = {id(p): i for i, p in enumerate(paragraphs)}
    parts = [([], [], []) for _ in paragraphs]
    for el in root.iter(t_tag, dt_tag):
        a, in_del, in_ins = el.getparent(), False, False
        while a is not None and a.tag != p_tag:
            in_del = in_del or a.tag == del_tag
            in_ins = in_ins or a.tag == ins_tag
            a = a.getparent()
        if a is None:
            continue
        mixed, acc, rej = parts[owner[id(a)]]
        text = el.text or ''
        mixed.append(text)
        if el.tag == t_tag and not in_del:
            acc.append(text)
        # register F1: words struck INSIDE an insertion go with the insertion when it is rejected
        if (el.tag == t_tag and not in_ins) or (el.tag == dt_tag and in_del and not in_ins):
            rej.append(text)
    out = []
    for i, (m, a, r) in enumerate(parts):
        m = ''.join(m)
        if m.strip():
            out.append((i, m, ''.join(a), ''.join(r)))
    return out


def _deliv_segments(entry):
    """([(type, text)], reject_expressible) as the notes declare them, or
    (None, False) when the entry declares nothing. A plain `en` is one regular
    segment; an `en_deleted` beside it cannot express a reject reading."""
    def clean(s):                                  # a declared U+200B is scaffolding
        return (s or '').replace('\t', '').replace('\n', '').replace(_DELIV_ZWSP, '')
    segs = entry.get('en_segments')
    if isinstance(segs, list) and segs and all(isinstance(s, dict) for s in segs):
        return [(s.get('type'), clean(s.get('en'))) for s in segs], True
    en = entry.get('en')
    if not isinstance(en, str) or not en.strip():
        return None, False
    if entry.get('en_deleted'):
        return [('regular', clean(en)), ('deleted', clean(entry['en_deleted']))], False
    return [('regular', clean(en))], True


def _deliv_join(segs, rej_ok):
    """(mixed, accept, reject) from declared segments; reject None when the
    declaration cannot express it."""
    mixed = ''.join(t for _, t in segs)
    acc = ''.join(t for k, t in segs if k in ('regular', 'ins'))
    rej = ''.join(t for k, t in segs if k in ('regular', 'del')) if rej_ok else None
    return mixed, acc, rej


def _deliv_declared(entry):
    """(mixed, accept, reject) as the notes declare them, or None when the entry
    declares nothing. reject is None when the declaration cannot express it."""
    segs, rej_ok = _deliv_segments(entry)
    if segs is None:
        return None
    mixed, acc, rej = _deliv_join(segs, rej_ok)
    return (mixed, acc, rej) if mixed.strip() else None


def _deliv_noop_pair(segs):
    """True when the declaration carries an adjacent del/ins pair of the same
    English -- APPLY'S OWN criterion (_collapse_orthographic_tc_pairs): U+200B
    removed, edges stripped, non-empty. Apply collapses such a pair into plain
    text, so the delivered mixed string holds one copy where the notes hold two."""
    for (k1, t1), (k2, t2) in zip(segs, segs[1:]):
        if {k1, k2} == {'del', 'ins'}:
            n1 = t1.replace(_DELIV_ZWSP, '').strip()
            if n1 and n1 == t2.replace(_DELIV_ZWSP, '').strip():
                return True
    return False


def _deliv_zwsp_dropped(want, got):
    """True when `got` is `want` with zero or more U+200B removed, and nothing
    else changed. Never the other way round: a GAINED U+200B is J1's defect."""
    i = 0
    for ch in want:
        if i < len(got) and got[i] == ch:
            i += 1
        elif ch != _DELIV_ZWSP:
            return False
    return i == len(got)


def _deliv_rebase(segs, before, after):
    """Replay one journal edit (before -> after) on the declared segments, at the
    places where the declaration and `before` agree. `before` is what post_process
    SAW -- apply's output -- so it can differ from the declaration by apply's own
    change, and that change is exactly what must survive the replay to be judged.

    Returns the new segments, or None when an edit falls on a character the two do
    not share, or across a segment boundary: an edit that cannot be placed is not
    guessed at, and the paragraph is then judged without it."""
    import difflib
    decl = ''.join(t for _, t in segs)
    pos = {}
    for bl in difflib.SequenceMatcher(None, before, decl, autojunk=False).get_matching_blocks():
        for k in range(bl.size):
            pos[bl.a + k] = bl.b + k
    bounds, p = [], 0
    for _, t in segs:
        bounds.append((p, p + len(t)))
        p += len(t)

    def seg_of(c):
        for k, (s, e) in enumerate(bounds):
            if s <= c < e:
                return k
        return None

    edits = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(
            None, before, after, autojunk=False).get_opcodes():
        if op == 'equal':
            continue
        if i2 > i1:
            if any(k not in pos for k in range(i1, i2)):
                return None
            d1, d2 = pos[i1], pos[i2 - 1] + 1
            k = seg_of(d1)
            if d2 - d1 != i2 - i1 or k is None or d2 > bounds[k][1]:
                return None
        elif i1 - 1 in pos:                        # an insertion, after the character before it
            d1 = d2 = pos[i1 - 1] + 1
            k = seg_of(d1 - 1)
        elif i1 in pos:                            # ... or before the character after it
            d1 = d2 = pos[i1]
            k = seg_of(d1)
        else:
            return None
        if k is None:
            return None
        edits.append((d1, d2, k, after[j1:j2]))
    out = [[kind, t] for kind, t in segs]
    for d1, d2, k, new in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        s = bounds[k][0]
        out[k][1] = out[k][1][:d1 - s] + new + out[k][1][d2 - s:]
    return [(kind, t) for kind, t in out]


def _deliv_journal_map(journal_path):
    """before -> after for every paragraph record in the journal, U+200B-free
    as the text comparison is, or ({}, why)."""
    if not journal_path:
        return {}, 'no journal given'
    try:
        with open(journal_path, 'r', encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        return {}, f'journal unreadable ({type(exc).__name__})'
    mapping = {}
    for stage in data.get('stages', []):
        for rec in stage.get('paragraphs', []):
            b, a = rec.get('before'), rec.get('after')
            if isinstance(b, str) and isinstance(a, str):
                b, a = b.replace(_DELIV_ZWSP, ''), a.replace(_DELIV_ZWSP, '')
                if b != a:
                    mapping[b] = a
    return mapping, f"read, schema {data.get('schema', '?')}, {len(mapping)} record(s)"


def _deliv_journal_passes(journal_path):
    """before -> the Step 6 passes that made that paragraph's edit; strip_noop's own stage, whose
    edits only take away tracked-change wrappers, as 'strip_noop_tracked_changes'."""
    out = defaultdict(set)
    try:
        with open(journal_path or '', 'r', encoding='utf-8') as fh:
            stages = json.load(fh).get('stages', [])
    except (OSError, ValueError):
        return out
    for stage in stages:
        by_para = defaultdict(set)
        for e in stage.get('edits') or ():
            by_para[e.get('para')].add(e.get('pass'))
        for rec in stage.get('paragraphs') or ():
            if isinstance(rec.get('before'), str):
                out[rec['before'].replace(_DELIV_ZWSP, '')] |= (
                    by_para.get(rec.get('para')) or {str(stage.get('stage'))})
    return out


# What an edit may never take from a text that holds it in the source: a fill-in blank, a figure.
_DELIV_BLANK = re.compile(r'_{2,}|\.{4,}|\u2026{2,}')
_DELIV_FIGURE = re.compile(r'\d+')
_DELIV_REPEAT = re.compile(r'\b([^\W\d_]{3,})\s+\1\b', re.IGNORECASE)


def _deliv_unsupported(source, before, after):
    """True when a journalled edit took away something the SOURCE paragraph holds: a blank, a
    figure, or the second of a word the source says twice (register C33). The journal proves
    that a pass made an edit, never that it was right, so such an edit is not carried over to
    the declaration and the paragraph is reported as changed."""
    if not isinstance(source, str):
        return False
    from collections import Counter
    for what in (lambda x: Counter(len(_DELIV_BLANK.findall(x)) * ['blank']),
                 lambda x: Counter(_DELIV_FIGURE.findall(x)),
                 lambda x: Counter(w.lower() for w in _DELIV_REPEAT.findall(x))):
        held, left = what(source), what(after)
        if any(held[k] > left[k] for k in what(before) - left):
            return True
    return False


def _deliv_shape(want, got):
    """What differs, by character class: space, punctuation or word."""
    import difflib
    changed = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(
            None, want, got, autojunk=False).get_opcodes():
        if op != 'equal':
            changed.append(want[i1:i2] + got[j1:j2])
    chars = ''.join(changed)
    if chars and not chars.strip():
        return 'space'
    if chars and all(not c.isalnum() for c in chars):
        return 'punctuation'
    return 'word'


def _deliv_edge(want, got):
    """Which edge's whitespace moved, and which way: lead/trail, lost/gained."""
    out = []
    for name, strip in (('lead', str.lstrip), ('trail', str.rstrip)):
        w, g = len(want) - len(strip(want)), len(got) - len(strip(got))
        if w != g:
            out.append(f"{name}-{'lost' if w > g else 'gained'}")
    return '+'.join(out)


def _deliv_trail_counted(source, acc, rej, cand):
    """WOUTER'S RULING, 2026-09-24: COUNTED, NEVER BLOCKING. Asked only of an
    edge-space / trail-lost finding. True when the SOURCE paragraph ends in
    whitespace, the declaration mirrors it and the delivery drops it -- the
    class that made up most of this check's findings on the corpus rebuilt
    through today's pipeline. A paragraph's end renders nothing, so the loss
    is reported and counted and never stops a run.

    NARROWED TO THE POPULATION THE RULING WAS MADE ON, and each boundary is a
    test: a source with no trailing whitespace, a leading loss beside the
    trailing one, and readings that differ by more than the trailing
    whitespace all still block. A wider exemption is his to grant, not this
    function's to infer."""
    if not (isinstance(source, str) and source[-1:].isspace()):
        return False
    _m, a, r = cand
    return ((acc is None or acc.rstrip() == a.rstrip())
            and (rej is None or rej.rstrip() == r.rstrip()))


def _deliv_gain_counted(source, mixed, acc, rej, cand):
    """THE RULING WIDENED, 2026-09-24 (3): COUNTED, NEVER BLOCKING. Asked only of
    an edge-space, inner-space or readings finding -- the classes whose mixed
    strings differ by whitespace alone. True when each delivered READING is the
    declared one or that reading with whitespace APPENDED, at least one gains,
    and either the SOURCE paragraph ends in whitespace (the space is the
    source's own) or the mixed string is unchanged (the space was only moved
    from one reading to the other). The six findings the ruling names: three
    gained in both readings, three moved into the other one.

    Narrowed like the first ruling, each boundary a test: a gain where the
    source has none and the text grew, a space moved or gained MID-reading,
    and one reading gaining while the other changes all still block."""
    if acc is None or rej is None:
        return False
    m, a, r = cand

    def gained(want, got):
        return got.startswith(want) and not got[len(want):].strip()

    pairs = ((acc, a), (rej, r))
    if not all(gained(w, g) for w, g in pairs) or all(w == g for w, g in pairs):
        return False
    return (isinstance(source, str) and source[-1:].isspace()) or m == mixed


def _deliv_lead_counted(source, shape, acc, rej, cand):
    """THE RULING WIDENED, 2026-09-24 (3): COUNTED, NEVER BLOCKING. Asked only of
    an edge-space finding whose shape is lead-lost or lead-lost+trail-lost. True
    when the SOURCE paragraph begins with whitespace -- and ends in it too when
    the trailing whitespace went as well, the first ruling's own condition --
    and each delivered reading is the declared one with edge whitespace removed
    and nothing else. D08 idx 30's one-space indent is the finding it names.
    Just outside, and still blocking: a source with no leading whitespace, and
    a trailing loss beside the leading one that the source does not share."""
    if not (isinstance(source, str) and source[:1].isspace()):
        return False
    if 'trail-lost' in shape and not source[-1:].isspace():
        return False
    _m, a, r = cand

    def trimmed(want, got):
        i = want.find(got) if got else -1
        return (i >= 0 and want.strip() == got.strip() and not want[:i].strip()
                and not want[i + len(got):].strip())

    return ((acc is None or trimmed(acc, a)) and (rej is None or trimmed(rej, r)))


def _deliv_c16_counted(source, mixed, acc, rej, cand, segs, tcs):
    """WOUTER'S RULING, 2026-09-30, IN THE THREE PLACES HE COUNTED: COUNTED, NEVER
    BLOCKING. Asked only of an inner-space or changed / space finding no earlier
    ruling took -- register C16's class. True when every difference between the
    declared and the delivered string is plain spaces ADDED, and each added space
    sits in one of the three places measured on the corpus rebuilt through today's
    pipeline, where all fourteen of the class's findings fall:
      (a) beside whitespace already there -- a doubled space;
      (b) at a tracked-change segment boundary where the SOURCE has whitespace --
          the source's own space, whatever its neighbours;
      (c) at the paragraph's end, where the SOURCE paragraph ends in whitespace.
    Each reading the declaration expresses must differ from its delivered reading
    by added plain spaces alone. An added space never glues two words; one between
    two letters can split a word, which is why (b) asks the source.

    Just outside, and still blocking, each boundary a test: a space LOST anywhere;
    a space added between two letters inside a segment; one at a boundary the
    source does not space; the end addition the source does not share; any
    whitespace but U+0020; a reading that differs by more. POSITION IS JUDGED ON
    THE WHITESPACE RUN the added space joins, never on difflib's index: difflib
    puts a space added beside another on either side of it. The boundaries are
    read only where the segments join to the compared string and the notes carry
    one source segment per segment; otherwise (b) cannot hold."""
    import difflib

    def added(want, have):
        ops = [o for o in difflib.SequenceMatcher(None, want, have, autojunk=False).get_opcodes()
               if o[0] != 'equal']
        for _op, i1, i2, j1, j2 in ops:
            a, b = want[i1:i2], have[j1:j2]
            if set(a + b) - {' '} or len(b) <= len(a):
                return None
        return ops or None

    ops = added(mixed, cand[0])
    if ops is None:
        return False
    for want, have in ((acc, cand[1]), (rej, cand[2])):
        if want is not None and want != have and added(want, have) is None:
            return False
    bounds = set()
    if (segs and len(segs) > 1 and ''.join(t for _, t in segs) == mixed
            and isinstance(tcs, list) and len(tcs) == len(segs)
            and all(isinstance(s, dict) for s in tcs)):
        pos = 0
        for k in range(len(segs) - 1):
            pos += len(segs[k][1])
            a, b = tcs[k].get('text') or '', tcs[k + 1].get('text') or ''
            if a[-1:].isspace() or b[:1].isspace():
                bounds.add(pos)
    src_end = isinstance(source, str) and source[-1:].isspace()
    for _op, i1, i2, _j1, _j2 in ops:
        s, e = i1, i2
        while s > 0 and mixed[s - 1].isspace():
            s -= 1
        while e < len(mixed) and mixed[e].isspace():
            e += 1
        if e > s:                                  # (a) whitespace already there
            continue
        if any(s <= p <= e for p in bounds):       # (b) a boundary the source spaces
            continue
        if e == len(mixed) and src_end:            # (c) the end, the source's own
            continue
        return False
    return True


# SLICE 3a, 2026-09-28 -- THE SIDE PARTS: C6, C19's glossary, the reference half
# of A1 and A2, B10's orphans, and how the side-part scripts treat a tracked
# deletion. With --original and a delivered .docx, every part of the ORIGINAL
# but the body that carries letters -- in a w:p, or in DrawingML text where no
# w:p is -- is found by GLOB and paired with the delivery's part of that name.
# C6 is why: an operator who skipped Step 8 shipped foreign side-part text with
# exit 0 on seven deliveries, and quality_check --aux-dir, reading only the
# files the operator produced, could see none of it.
#
# EACH KIND IS READ WITH THE READER OF THE SCRIPT THAT WRITES IT, so one text
# contract serves both sides:
#   headers and footers -- translate_headers_footers.py's own field-aware text,
#     each scaffold entry at its p_idx (the key --apply writes by) and by text
#     anywhere in the part, the two reported apart. A field placeholder such as
#     <<PAGE>> is not prose, so the letter test strips it first: an earlier
#     probe and this slice's own instrument both read a page-number footer as
#     untranslated text before that was known.
#   comments -- translate_comments.py's contract, per id: every w:t of the
#     comment concatenated, as the reviewer reads it. Its own function is NOT
#     used, deliberately: parse_source_comments is a regex over the raw XML and
#     returns character data still escaped, so it misread the script's own
#     correct output on D02's comment 150, whose English carries a '>'. And
#     its --list shows the operator that escaped form -- so a declaration that
#     IS the source once unescaped is a keep, copied as Step 8c says, and the
#     script escaping it a second time is then a finding (moved).
#     SLICE 4c, 2026-09-29 (4) -- A23: wherever a comment's declaration carries
#     a line break, the script writes one piece per TEXT PARAGRAPH, a w:p whose
#     own w:t text holds anything but whitespace, so BOTH readings are then
#     those paragraphs joined by a line break; everywhere else as above. And
#     F47: the script's --list now shows Word's text, so a keep is copied
#     unescaped -- the escaped form is still read, and still a finding.
#   footnotes, endnotes, the glossary -- no script writes them: Step 8d's and
#     8e's template does, from the file SLICE 3b has it save beside the notes
#     (below), and without that file they are read against the SOURCE only.
# The header/footer reader is imported only when this arm runs, and a partial
# install that lacks it is a NAMED finding, never a silent skip.
#
# SLICE 3b, 2026-09-28 (2) -- THE DECLARATION ROUTE FOR NOTES AND THE GLOSSARY.
# Step 8d and 8e save footnotes_translations.json, endnotes_translations.json
# and glossary_translations.json beside the notes: the dict the template
# already builds, exact source w:t text -> English, a text mapped to itself
# kept on purpose (Wouter, one file per part). A note, or a glossary
# paragraph, whose EVERY letter-bearing w:t and w:delText is declared kept is
# quiet; one declared with other English and delivered as the source's is
# declared-source; one declared kept that changed is moved; anything else
# delivered as the source's is kept-source, as before. The template's regex
# reads the raw XML, so its keys are ESCAPED character data -- F47's shape --
# and a key is matched in that form and as Word shows it.
# AND A U+200B IS DROPPED FROM BOTH SIDES OF EVERY TEXT COMPARISON IN THIS
# ARM, as the body arm drops it (register I-32): repack scrubs every one from
# every side part, so a paragraph kept in the source's words arrived without
# the source's U+200B and read as changed -- a keep this arm could not see,
# and, once a keep can be declared, a declared keep reported as moved.
#
# THE RULE, Wouter's, 2026-09-25 (4): a letter-bearing side paragraph delivered
# in the source's own words is a FINDING unless a declaration keeps it -- a
# scaffold entry whose en is null, empty or the text; a comment whose en is the
# text; a note or glossary paragraph whose every letter-bearing text its part's
# file maps to itself (slice 3b). BOTH READINGS: the accept reading against
# the declaration, the deleted text against the source's -- kept in the
# source's words where nothing declared the paragraph kept, or emptied, each a
# finding. References BY ID in
# every part: a footnote, endnote or comment held and pointed at by nothing
# (orphaned), or pointed at and held by nothing (dangling), is a finding where
# the original has no such defect of its own. A multi-paragraph comment
# delivered with fewer paragraphs is COUNTED, never blocking (Wouter, 2026-09-25
# (4)); slice 4c's fix is the line break above, and a declaration with none is
# still counted. Like the body arm it prints part names, ids,
# classes and lengths, never document text.

_SIDE_FIELD = re.compile(r'<<[A-Z][A-Z0-9_]*>>')
# What divides a header or footer's text: a field, and the tab or line break between two
# columns or lines, which Step 8b's script writes into the text (register A31).
_SIDE_DIVIDE = re.compile(r'(<<[A-Z][A-Z0-9_]*>>)|[\t\n]')
_SIDE_A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
_SIDE_SEP = ('separator', 'continuationSeparator', 'continuationNotice')
_SIDE_KINDS = (('header', re.compile(r'word/header\d*\.xml$')),
               ('footer', re.compile(r'word/footer\d*\.xml$')),
               ('comments', re.compile(r'word/comments\.xml$')),
               ('footnotes', re.compile(r'word/footnotes\.xml$')),
               ('endnotes', re.compile(r'word/endnotes\.xml$')),
               ('glossary', re.compile(r'word/glossary/document\.xml$')))
_SIDE_REFS = (('footnote', 'footnoteReference', 'word/footnotes.xml'),
              ('endnote', 'endnoteReference', 'word/endnotes.xml'),
              ('comment', 'commentReference', 'word/comments.xml'))
_SIDE_DECL = ('headers_footers.json', 'comments_translations.json', 'footnotes_translations.json',
              'endnotes_translations.json', 'glossary_translations.json')
_SIDE_NOTE_DECL = dict(zip(('footnotes', 'endnotes', 'glossary'), _SIDE_DECL[2:]))
_SIDE_ENTITY = re.compile(r'&(amp|lt|gt|quot|apos|#[0-9]+|#x[0-9a-fA-F]+);')
_SIDE_NAMED = {'amp': '&', 'lt': '<', 'gt': '>', 'quot': '"', 'apos': "'"}


def _side_z(text):
    """A reading without U+200B -- repack scrubs every one from every side part."""
    return (text or '').replace(_DELIV_ZWSP, '')


def _side_cols(text, flat=False):
    """A header or footer text as its columns, the empty ones left out; with `flat`,
    as one string without its tabs, for a scaffold written before it showed them."""
    if flat:
        return (text or '').replace('\t', '').replace('\n', '')
    return [x for x in _SIDE_DIVIDE.split(text or '') if x and x.strip()]


def _side_unescape(text):
    """XML character data as a regex over the raw XML leaves it -- the form
    translate_comments.py --list shows the operator -- unescaped."""
    def one(m):
        e = m.group(1)
        if e in _SIDE_NAMED:
            return _SIDE_NAMED[e]
        try:
            return chr(int(e[2:], 16) if e[1] in 'xX' else int(e[1:]))
        except (ValueError, OverflowError):
            return m.group(0)
    return _SIDE_ENTITY.sub(one, text)


def _side_comment_text(el):
    """translate_comments.py's contract: every w:t of the comment, in order."""
    return ''.join(t.text or '' for t in el.iter(f'{{{W}}}t'))


_SIDE_BREAK = chr(10)


def _side_comment_paras(el):
    """SLICE 4c (A23): a comment read paragraph by paragraph -- the own w:t text of
    each paragraph holding anything but whitespace, joined by a line break -- the
    contract translate_comments.py writes to when the declaration carries one."""
    p_tag, out = f'{{{W}}}p', []
    for p in el.iter(p_tag):
        own = []
        for t in p.iter(f'{{{W}}}t'):
            up = t.getparent()
            while up is not None and up.tag != p_tag:
                up = up.getparent()
            if up is p:
                own.append(t.text or '')
        if ''.join(own).strip():
            out.append(''.join(own))
    return _SIDE_BREAK.join(out)


def _side_letters(text):
    return bool(_COMPLETENESS_LETTER.search(text or ''))


def _side_kind(name):
    return next((k for k, rx in _SIDE_KINDS if rx.match(name)), None)


def _side_id_key(x):
    return (len(str(x)), str(x))


def _side_readings(p):
    """(accept, reject, deleted) of ONE paragraph, extraction's contract: text in
    document order, a plain line break a newline, a tab nothing; its own text
    only, never a nested paragraph's."""
    p_tag, ins_tag, del_tag = f'{{{W}}}p', f'{{{W}}}ins', f'{{{W}}}del'
    dt_tag, br_tag = f'{{{W}}}delText', f'{{{W}}}br'
    acc, rej, dl = [], [], []
    for el in p.iter(f'{{{W}}}t', dt_tag, br_tag):
        up, ins, dele = el.getparent(), False, False
        while up is not None and up is not p and up.tag != p_tag:
            ins = ins or up.tag == ins_tag
            dele = dele or up.tag == del_tag
            up = up.getparent()
        if up is not p:
            continue
        if el.tag == br_tag:
            if el.get(f'{{{W}}}type', '') == 'page':
                continue
            text = '\n'
        else:
            text = el.text or ''
        if el.tag == dt_tag or dele:
            rej.append(text)
            if el.tag == dt_tag:
                dl.append(text)
        else:
            acc.append(text)
            if not ins:
                rej.append(text)
    return ''.join(acc), ''.join(rej), ''.join(dl)


def _side_box(el):
    """(accept, reject, deleted, paragraphs carrying text) of a comment or a note."""
    ps = [_side_readings(p) for p in el.iter(f'{{{W}}}p')]
    return (''.join(a for a, _r, _d in ps), ''.join(r for _a, r, _d in ps),
            ''.join(d for _a, _r, d in ps), sum(1 for a, r, _d in ps if a.strip() or r.strip()))


def _side_nodes(el, own=False):
    """The letter-bearing w:t and w:delText texts Step 8d's and 8e's template
    rewrites one by one -- of a whole note, or with own=True of ONE paragraph's
    own text, never a nested paragraph's."""
    p_tag, out = f'{{{W}}}p', []
    for t in el.iter(f'{{{W}}}t', f'{{{W}}}delText'):
        if own:
            up = t.getparent()
            while up is not None and up is not el and up.tag != p_tag:
                up = up.getparent()
            if up is not el:
                continue
        if _side_letters(t.text):
            out.append(t.text)
    return out


def _side_table(table):
    """(kept, translated) from one notes declaration, each key in both forms a
    text can take -- as the template's regex sees it, escaped, and as Word
    shows it: kept where it maps to itself, translated where to other English."""
    kept, translated = set(), set()
    for k, v in (table.items() if isinstance(table, dict) else ()):
        uk = _side_unescape(k)
        (kept if v == k or _side_unescape(v) == uk else translated).update((k, uk))
    return kept, translated


def _side_declared(texts, table):
    """'kept' when every letter-bearing text is declared kept, 'translated'
    when any is declared with other English, None when nothing declares it."""
    kept, translated = table
    if texts and all(t in kept for t in texts):
        return 'kept'
    return 'translated' if any(t in translated for t in texts) else None


def _side_members(path):
    """{member: bytes} for every word/ XML part, plus the set of every name."""
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        return {n: zf.read(n) for n in names if n.startswith('word/') and n.endswith('.xml')}, names


def _side_parser(members):
    cache = {}

    def get(name):
        if name not in cache:
            try:
                cache[name] = etree.fromstring(members[name]) if name in members else None
            except etree.XMLSyntaxError:
                cache[name] = 'unreadable'
        return cache[name]
    return get


def _side_text_parts(members, parse):
    """C6's population: {part: 'wp' | 'drawingml' | 'unreadable'} for every word/
    part but the body that carries letters. Found by glob, never from a list."""
    out = {}
    for name in sorted(members):
        if name == 'word/document.xml':
            continue
        root = parse(name)
        if isinstance(root, str):
            out[name] = 'unreadable'
        elif root is None:
            continue
        elif any(_side_letters(''.join(_side_readings(p)[:2])) for p in root.iter(f'{{{W}}}p')):
            out[name] = 'wp'
        elif any(_side_letters(t.text) for t in root.iter(f'{{{_SIDE_A}}}t')):
            out[name] = 'drawingml'
    return out


def _side_refs(members, parse):
    """{kind: (held, orphaned, dangling)} by id, over every word/ part."""
    referenced = defaultdict(set)
    for name in members:
        if b'Reference' not in members[name]:
            continue
        root = parse(name)
        if isinstance(root, etree._Element):
            for kind, tag, _part in _SIDE_REFS:
                referenced[kind].update(el.get(f'{{{W}}}id') for el in root.iter(f'{{{W}}}{tag}'))
    out = {}
    for kind, _tag, part in _SIDE_REFS:
        root = parse(part)
        held = set()
        if isinstance(root, etree._Element):
            held = {el.get(f'{{{W}}}id') for el in root.iter(f'{{{W}}}{kind}')
                    if el.get(f'{{{W}}}type', '') not in _SIDE_SEP}
        out[kind] = (held, held - referenced[kind], referenced[kind] - held)
    return out


def _side_hf_reader():
    """The header/footer script's own field-aware reader -- the text its
    --extract writes into the scaffold -- or None. Imported here, when this arm
    runs, and not at the top of the file, so no other mode depends on it."""
    try:
        from translate_headers_footers import _field_aware_text_and_fields, _para_text
    except (ImportError, SyntaxError) as exc:
        if _sibling_cut_short('translate_headers_footers.py', exc):  # present but cut short: SKILL.md rule 6
            _sibling_integrity_exit('translate_headers_footers.py', exc)
        return None

    def read(p):
        text, _fields, has_fields = _field_aware_text_and_fields(p)
        return text if has_fields else _para_text(p)
    return read


def check_sides(delivered, original, notes_dir):
    """The side-part arm: (summary, findings, lines to print)."""
    from collections import Counter
    summary, findings, lines = {'read': False}, [], []

    def add(cls, shape, part, ident, want='', got='', blocking=True, ruling=None):
        findings.append({'idx': None, 'class': cls, 'shape': shape, 'part': part, 'id': ident,
                         'declared_len': len(want or ''), 'delivered_len': len(got or ''),
                         'blocking': blocking, 'ruling': ruling})

    if not original:
        summary['why'] = 'no original given - the side parts need one'
    elif str(delivered).lower().endswith('.xml'):
        summary['why'] = 'the delivery given is a document.xml, not a .docx - it holds no side part'
    if 'why' in summary:
        lines.append(f"  side parts: NOT READ - {summary['why']}")
        return summary, findings, lines
    try:
        om, onames = _side_members(original)
        dm, dnames = _side_members(delivered)
    except (OSError, KeyError, zipfile.BadZipFile) as exc:
        summary['why'] = f'an archive member would not read ({type(exc).__name__})'
        add('side-part', 'unreadable', None, None)
        lines.append(f"  side parts: NOT READ - {summary['why']}")
        return summary, findings, lines
    op, dp = _side_parser(om), _side_parser(dm)
    summary['read'] = True
    decl = {}
    for name, shape in zip(_SIDE_DECL, (list, dict, dict, dict, dict)):
        path = os.path.join(notes_dir, name)
        if not os.path.isfile(path):
            decl[name] = None
            continue
        try:
            with open(path, 'r', encoding='utf-8') as fh:
                decl[name] = json.load(fh)
        except (OSError, ValueError):
            decl[name] = 'unreadable'
            add('side-decl', 'unreadable', None, name)
            continue
        v = decl[name]
        # never read as no declaration; a notes file is text -> text, which its
        # template would otherwise meet as a crash or as the word None
        if not isinstance(v, shape) or (name in _SIDE_NOTE_DECL.values() and not all(
                isinstance(k, str) and isinstance(x, str) for k, x in v.items())):
            decl[name] = 'unreadable'
            add('side-decl', 'wrong-shape', None, name)
    summary['declarations'] = {n: (v if v in (None, 'unreadable') else len(v)) for n, v in decl.items()}
    hf_read = _side_hf_reader()
    if hf_read is None:
        add('side-reader', 'unavailable', None, 'headers/footers')

    # PARTS (C6). A part missing is reported here and nowhere else.
    otp, dtp = _side_text_parts(om, op), _side_text_parts(dm, dp)
    summary['parts'] = {n: _side_kind(n) or how for n, how in otp.items()}
    missing = sorted(n for n in otp if n not in dnames)
    summary['missing'] = missing
    summary['added'] = sorted(n for n in dtp if n not in otp)
    for name, how in otp.items():
        if how == 'unreadable' or dtp.get(name) == 'unreadable':
            add('side-part', 'unreadable', name, None)
        elif name in missing:
            add('side-part', 'missing', name, None)
        elif _side_kind(name) is None and dm.get(name) == om.get(name):
            add('side-part', 'kept-source', name, None)
    counts = {k: Counter() for k in ('hf', 'comments', 'footnotes', 'endnotes', 'glossary')}

    # HEADERS AND FOOTERS, every one the original has, at each entry's p_idx.
    if hf_read is not None:
        hfd = decl[_SIDE_DECL[0]]
        entries = defaultdict(dict)
        for e in hfd if isinstance(hfd, list) else ():
            if (isinstance(e, dict) and e.get('kind') != 'graphic_metadata'
                    and isinstance(e.get('source'), str)):
                entries[e['source']][e.get('p_idx')] = e
        tally, used = counts['hf'], set()
        for name in sorted(n for n in om if _side_kind(n) in ('header', 'footer')):
            o, d = op(name), dp(name)
            if not isinstance(o, etree._Element) or not isinstance(d, etree._Element):
                continue
            ops, dps = list(o.iter(f'{{{W}}}p')), list(d.iter(f'{{{W}}}p'))
            if len(ops) != len(dps):
                add('side-hf', 'paragraphs', name, None, str(len(ops)), str(len(dps)))
            dtexts = [_side_z(hf_read(q)) for q in dps]      # U+200B off both sides (I-32)
            for i, p in enumerate(ops):
                src, sdel = _side_z(hf_read(p)), _side_z(_side_readings(p)[2])
                got = dtexts[i] if i < len(dps) else None
                gdel = _side_z(_side_readings(dps[i])[2]) if i < len(dps) else ''
                e, before = entries.get(name, {}).get(i), len(findings)
                if e is not None:
                    used.add((name, i))
                kept = False
                if e is None:
                    if not _side_letters(_SIDE_FIELD.sub('', src)):
                        if src.strip():
                            tally['undeclared, no letters'] += 1
                    elif got == src:
                        add('side-hf', 'undeclared-kept', name, i, src, got)
                    else:
                        tally['undeclared, changed'] += 1
                else:
                    flat = not re.search('[\t\n]', str(e.get('text') or ''))
                    en, want = e.get('en'), _side_cols(_side_z(str(e.get('en'))), flat)
                    gotc, srcc = _side_cols(got, flat), _side_cols(src, flat)
                    if _side_cols(_side_z(e.get('text')), flat) != srcc:
                        add('side-hf', 'misaligned', name, i, e.get('text'), src)
                    kept = en is None or not str(en).strip() or str(en) == e.get('text')
                    if kept:
                        tally['null kept' if en is None or not str(en).strip() else 'verbatim kept'] += 1
                        if got != src:
                            add('side-hf', 'moved', name, i, src, got)
                    elif gotc == want and got is not None:
                        tally['filled exact'] += 1
                    elif any(_side_cols(x, flat) == want for x in dtexts):
                        add('side-hf', 'elsewhere', name, i, str(en), got)
                    elif gotc == srcc:
                        add('side-hf', 'declared-source', name, i, str(en), got)
                    else:
                        add('side-hf', 'other', name, i, str(en), got)
                if _side_letters(sdel) and len(findings) == before and not kept:
                    if gdel == sdel:
                        add('side-hf', 'deleted-kept', name, i, sdel, gdel)
                    elif not _side_letters(gdel):
                        add('side-hf', 'deleted-emptied', name, i, sdel, gdel)
        # An entry that matched no paragraph -- a stale scaffold, a p_idx past the
        # end, a part neither file holds -- is said, never dropped. A part already
        # reported missing is not reported again.
        for source, by_idx in sorted(entries.items()):
            if source in missing:
                continue
            for pi in sorted(by_idx, key=str):
                if (source, pi) not in used:
                    add('side-hf', 'unmatched', source, pi)

    # COMMENTS, per id, under the comment script's contract.
    cname = 'word/comments.xml'
    if isinstance(op(cname), etree._Element) and cname not in missing:
        cmd = decl[_SIDE_DECL[1]]
        cmd = {str(k): v for k, v in cmd.items()} if isinstance(cmd, dict) else {}
        dr = dp(cname)
        ocm = list(op(cname).iter(f'{{{W}}}comment'))
        dcm = list(dr.iter(f'{{{W}}}comment')) if isinstance(dr, etree._Element) else []
        # U+200B off both sides of every comparison (I-32)
        osrc = {el.get(f'{{{W}}}id'): _side_z(_side_comment_text(el)) for el in ocm}
        dsrc = {el.get(f'{{{W}}}id'): _side_z(_side_comment_text(el)) for el in dcm}
        obox = {el.get(f'{{{W}}}id'): _side_box(el) for el in ocm}
        dbox = {el.get(f'{{{W}}}id'): _side_box(el) for el in dcm}
        oel = {el.get(f'{{{W}}}id'): el for el in ocm}
        del_ = {el.get(f'{{{W}}}id'): el for el in dcm}
        tally = counts['comments']
        for cid, text in osrc.items():
            _oa, _or, odel, on = obox.get(cid, ('', '', '', 0))
            odel = _side_z(odel)
            if not _side_letters(text) and not _side_letters(odel):
                tally['no letters'] += 1
                continue
            if cid not in dsrc:
                add('side-comment', 'lost', cname, cid, text, '')
                continue
            got, (_da, _dr, ddel, dn) = dsrc[cid], dbox.get(cid, ('', '', '', 0))
            ddel = _side_z(ddel)
            en, before, kept = cmd.get(cid), len(findings), False
            if isinstance(en, str):
                if _SIDE_BREAK in en:
                    # SLICE 4c: read as the declaration was written, paragraph by paragraph
                    text = _side_z(_side_comment_paras(oel[cid]))
                    got = _side_z(_side_comment_paras(del_[cid]))
                kept = _side_z(en) == text or _side_z(_side_unescape(en)) == text
                if kept:
                    tally['declared kept'] += 1
                    if got != text:
                        add('side-comment', 'moved', cname, cid, text, got)
                elif got == _side_z(en):
                    tally['declared exact'] += 1
                elif got == text:
                    add('side-comment', 'declared-source', cname, cid, en, got)
                else:
                    add('side-comment', 'other', cname, cid, en, got)
            elif _side_letters(text):
                if got == text:
                    add('side-comment', 'undeclared-kept', cname, cid, text, got)
                else:
                    tally['undeclared, changed'] += 1
            if _side_letters(odel) and len(findings) == before:
                if not _side_letters(ddel):
                    add('side-comment', 'deleted-emptied', cname, cid, odel, ddel)
                elif ddel == odel and not kept:
                    add('side-comment', 'deleted-kept', cname, cid, odel, ddel)
            if on > 1 and dn < on:
                add('side-comment', 'flattened', cname, cid, str(on), str(dn),
                    blocking=False, ruling='flattened-comment')
        tally['added'] += len(set(dsrc) - set(osrc))

    # FOOTNOTES AND ENDNOTES, per id, against the SOURCE and the part's
    # declaration (slice 3b); the separators are structure, not text.
    def zbox(box):
        return tuple(_side_z(x) if isinstance(x, str) else x for x in box)

    for kind, _tag, part in _SIDE_REFS[:2]:
        o, d = op(part), dp(part)
        if not isinstance(o, etree._Element) or part in missing:
            continue
        onotes = {el.get(f'{{{W}}}id'): el for el in o.iter(f'{{{W}}}{kind}')
                  if el.get(f'{{{W}}}type', '') not in _SIDE_SEP}
        ob = {nid: zbox(_side_box(el)) for nid, el in onotes.items()}
        db = ({el.get(f'{{{W}}}id'): zbox(_side_box(el)) for el in d.iter(f'{{{W}}}{kind}')
               if el.get(f'{{{W}}}type', '') not in _SIDE_SEP} if isinstance(d, etree._Element) else {})
        table = _side_table(decl[_SIDE_NOTE_DECL[kind + 's']])
        tally = counts[kind + 's']
        for nid, (oa, orr, odel, _n) in ob.items():
            if not _side_letters(oa + orr):
                tally['no letters'] += 1
                continue
            if nid not in db:
                add(f'side-{kind}', 'lost', part, nid, oa, '')
                continue
            da, drr, ddel, _dn = db[nid]
            how = _side_declared(_side_nodes(onotes[nid]), table)
            if (da, drr) == (oa, orr):
                if how == 'kept':
                    tally['declared kept'] += 1
                else:
                    add(f'side-{kind}', 'declared-source' if how == 'translated' else 'kept-source',
                        part, nid, oa, da)
            elif not _side_letters(da + drr):
                add(f'side-{kind}', 'emptied', part, nid, oa, da)
            elif how == 'kept':
                add(f'side-{kind}', 'moved', part, nid, oa, da)
            else:
                tally['changed'] += 1
                if _side_letters(odel) and ddel == odel:
                    add(f'side-{kind}', 'deleted-kept', part, nid, odel, ddel)
                elif _side_letters(odel) and not _side_letters(ddel):
                    add(f'side-{kind}', 'deleted-emptied', part, nid, odel, ddel)
        tally['added'] += len(set(db) - set(ob))

    # THE GLOSSARY, paragraph by paragraph, against the SOURCE and its
    # declaration (slice 3b).
    gname = 'word/glossary/document.xml'
    o, d = op(gname), dp(gname)
    if isinstance(o, etree._Element) and isinstance(d, etree._Element):
        oparas = list(o.iter(f'{{{W}}}p'))
        ops = [zbox(_side_readings(p)[:2]) for p in oparas]
        dps = [zbox(_side_readings(p)[:2]) for p in d.iter(f'{{{W}}}p')]
        table = _side_table(decl[_SIDE_NOTE_DECL['glossary']])
        if len(ops) != len(dps):
            add('side-glossary', 'paragraphs', gname, None, str(len(ops)), str(len(dps)))
        for i, (a, r) in enumerate(ops):
            if not _side_letters(a + r):
                continue
            how = _side_declared(_side_nodes(oparas[i], own=True), table)
            got = dps[i][0] if i < len(dps) else ''
            if i < len(dps) and dps[i] == (a, r):
                if how == 'kept':
                    counts['glossary']['declared kept'] += 1
                else:
                    add('side-glossary', 'declared-source' if how == 'translated' else 'kept-source',
                        gname, i, a, got)
            elif how == 'kept':
                add('side-glossary', 'moved', gname, i, a, got)
            else:
                counts['glossary']['changed'] += 1

    # REFERENCES BY ID, in the original and in the delivery.
    oref, dref = _side_refs(om, op), _side_refs(dm, dp)
    summary['refs'] = {}
    for kind, _tag, _part in _SIDE_REFS:
        (oh, oo, odg), (dh, do, ddg) = oref[kind], dref[kind]
        summary['refs'][kind] = {'held': [len(oh), len(dh)],
                                 'orphaned': [sorted(oo, key=_side_id_key), sorted(do, key=_side_id_key)],
                                 'dangling': [sorted(odg, key=_side_id_key), sorted(ddg, key=_side_id_key)]}
        for ident in sorted(do - oo, key=_side_id_key):
            add('side-ref', f'{kind}:orphaned', None, ident)
        for ident in sorted(ddg - odg, key=_side_id_key):
            add('side-ref', f'{kind}:dangling', None, ident)
    summary['counts'] = {k: dict(v) for k, v in counts.items()}

    kinds = Counter(summary['parts'].values())
    lines.append(f"  side parts: read against the original - {len(otp)} text-bearing "
                 + (' '.join(f'{k} {v}' for k, v in sorted(kinds.items())) or 'none')
                 + f"; missing {len(missing)}; declarations beside the notes: "
                 + ', '.join(f"{n} {'absent' if v is None else v}"
                             for n, v in summary['declarations'].items()))
    for label, key in (('headers/footers', 'hf'), ('comments', 'comments'), ('footnotes', 'footnotes'),
                       ('endnotes', 'endnotes'), ('glossary', 'glossary')):
        if counts[key]:
            lines.append(f'    {label}: ' + '  '.join(f'{k} {v}' for k, v in sorted(counts[key].items())))
    for kind, r in summary['refs'].items():
        if r['held'] != [0, 0] or r['dangling'] != [[], []]:
            lines.append(f"    references {kind}: held {r['held'][0]} -> {r['held'][1]}, orphaned "
                         f"{len(r['orphaned'][0])} -> {len(r['orphaned'][1])}, dangling "
                         f"{len(r['dangling'][0])} -> {len(r['dangling'][1])}")
    return summary, findings, lines


# ==========================================================================
# THE FORMATTING ARM -- step 16, sub-step 16.1 (PLAN-2-step-b.md section 3.16).
# ==========================================================================
# REPORT ONLY, AND KEPT APART BY CONSTRUCTION. The comparison above reads TEXT:
# bold, italic and every other run property are invisible to it, so a wrong
# formatting computation could ship with every gate quiet. This arm compares
# the formatting of each paired paragraph with its SOURCE paragraph's. It never
# blocks: its findings go to their own printed block and their own report key,
# `formatting`, and never into the findings above, so the blocking and counted
# totals and every exit code are what they would be without it -- and a defect
# inside the arm is SAID, never raised. It runs only with --original.
#
# PAIRED AS THE TEXT ARM PAIRS, NEVER A SECOND WAY: the delivered partner is the
# one the text comparison claimed for the entry, the source the one the bracket
# arm finds, by extraction's text. Where one text names several paragraphs on
# either side and their formatting differs, the pair is AMBIGUOUS -- counted,
# never judged.
#
# WHAT IS COMPARED: the text runs a paragraph OWNS -- its nearest w:p, a w:t
# holding more than whitespace; so the accept reading, the document as Word
# shows it with every change accepted.
#   bold, italic -- IN FORCE, through extract_paragraphs.py's own resolver (step
#     15), over each side's styles part; a delivery given as document.xml has
#     none, so the original's, and the report says so. Not resolved, as
#     extraction declares: table styles, and document defaults overriding the
#     toggles. A UNIFORM source paragraph is compared exactly: uniform-lost (all
#     on in the source, not all on delivered), uniform-gained (all off, not all
#     off). A MIXED one by its count of on-spans, register C20's method:
#     mixed-lost (delivered all off), mixed-spread (all on), mixed-spans (both
#     mixed, a different count of spans).
#   the eleven properties en_runs cannot express -- w:u, w:highlight, w:sz,
#     w:color, w:rStyle, w:vertAlign, w:smallCaps, w:caps, w:strike, w:shd,
#     w:rFonts -- by their DIRECT value on the run, no style
#     resolved: uniform-changed (the source's runs agree, the delivery does not
#     keep that value everywhere), mixed-lost (they disagree, the delivery is
#     uniform without one), mixed-spread (uniform with one); uniform-kept and
#     mixed-other, both sides mixed, are counts only.
# Each finding carries its PATH: rebuilt (the text changed, no tracked change on
# either side), tc (a tracked change on either side) or same-text.
# It prints indices, property names, classes and counts -- never a value, a
# style id or a word of document text.

_FMT_FORCE = ('bold', 'italic')
_FMT_VALUE = ('u', 'highlight', 'sz', 'color', 'rStyle', 'vertAlign')
_FMT_ONOFF = ('smallCaps', 'caps', 'strike')
_FMT_PROPS = _FMT_VALUE + _FMT_ONOFF + ('shd', 'rFonts')
_FMT_TC = ('ins', 'del', 'moveFrom', 'moveTo')
_FMT_FINDING = ('uniform-lost', 'uniform-gained', 'uniform-changed', 'mixed-lost', 'mixed-spread',
                'mixed-spans')


def _fmt_resolver():
    """extract_paragraphs.py's style-cascade resolver -- (read_style_cascade,
    resolve_run, get_prop_tristate) -- or None. Imported here, when this arm
    runs, and not at the top of the file, as the side arm imports its reader:
    a MISSING sibling leaves the arm NOT RUN and named; a CUT-SHORT one is a
    broken install, SKILL.md rule 6."""
    try:
        from extract_paragraphs import read_style_cascade, resolve_run, get_prop_tristate
    except (ImportError, SyntaxError) as exc:
        if _sibling_cut_short('extract_paragraphs.py', exc):  # present but cut short: SKILL.md rule 6
            _sibling_integrity_exit('extract_paragraphs.py', exc)
        return None
    return read_style_cascade, resolve_run, get_prop_tristate


def _fmt_val(el, name):
    return el.get(f'{{{W}}}{name}') if el is not None else None


def _fmt_direct(rpr, prop, onoff):
    """A property's DIRECT value on a run, as the step 16 probes read it: a toggle
    by its ST_OnOff tri-state, shading by its fill, fonts by their ascii face,
    any other by its w:val -- None where the run does not name it."""
    if rpr is None:
        return None
    if prop in _FMT_ONOFF:
        return onoff(rpr, prop)
    el = rpr.find(f'{{{W}}}{prop}')
    if prop == 'shd':
        return _fmt_val(el, 'fill')
    if prop == 'rFonts':
        return _fmt_val(el, 'ascii')
    return _fmt_val(el, 'val')


def _fmt_profile(p, cascade, resolve, onoff):
    """(text, has_tc, [(in_force or None, (direct value per property))]) for the
    text runs paragraph p OWNS, in document order."""
    p_tag, r_tag, t_tag = f'{{{W}}}p', f'{{{W}}}r', f'{{{W}}}t'
    ppr = p.find(f'{{{W}}}pPr')
    p_style = _fmt_val(ppr.find(f'{{{W}}}pStyle') if ppr is not None else None, 'val')
    runs, text = [], []
    for r in p.iter(r_tag):
        if next(r.iterancestors(p_tag), None) is not p:
            continue
        ts = [t.text or '' for t in r.findall(t_tag)]
        if not ''.join(ts).strip():
            continue
        text.extend(ts)
        rpr = r.find(f'{{{W}}}rPr')
        force = None
        if cascade is not None:
            rs = rpr.find(f'{{{W}}}rStyle') if rpr is not None else None
            force = resolve(cascade, p_style, _fmt_val(rs, 'val'), rpr)
        runs.append((force, tuple(_fmt_direct(rpr, prop, onoff) for prop in _FMT_PROPS)))
    has_tc = any(p.find(f'.//{{{W}}}{t}') is not None for t in _FMT_TC)
    return ''.join(text), has_tc, runs


def _fmt_spans(vals):
    """The count of maximal runs of True: register C20's span count."""
    return sum(1 for k, v in enumerate(vals) if v and (k == 0 or not vals[k - 1]))


def _fmt_force_class(sv, dv):
    """bold or italic in force, source values against delivered: a class, or
    None where nothing differs that this arm judges."""
    s, d = set(sv), set(dv)
    if s == {True}:
        return None if d == {True} else 'uniform-lost'
    if s == {False}:
        return None if d == {False} else 'uniform-gained'
    if d == {False}:
        return 'mixed-lost'
    if d == {True}:
        return 'mixed-spread'
    return 'mixed-spans' if _fmt_spans(sv) != _fmt_spans(dv) else None


def _fmt_prop_class(sv, dv):
    """A direct property, source values against delivered: a class, or None
    where neither side names it."""
    if all(v is None for v in sv) and all(v is None for v in dv):
        return None
    if len(set(sv)) == 1:
        return 'uniform-kept' if set(dv) == {sv[0]} else 'uniform-changed'
    if len(set(dv)) == 1:
        return 'mixed-lost' if dv[0] is None else 'mixed-spread'
    return 'mixed-other'


def _fmt_cascade(path, read_cascade):
    """The styles cascade of a .docx at `path`, or None where it cannot be read."""
    if path.lower().endswith('.xml'):
        return None
    with zipfile.ZipFile(path) as zf:
        return read_cascade(zf)


def check_formatting(paired, got, root, oroot, delivered, original):
    """The formatting arm: (summary, findings, printed lines). REPORT ONLY -- see
    the block comment above. `paired` and `got` are the text arm's own."""
    from collections import Counter
    head = '  formatting (step 16, sub-step 16.1) - REPORT ONLY, never blocking, never in the totals above'
    if oroot is None:
        return ({'ran': False, 'why': 'no original given'}, [],
                [head, '    NOT RUN - no original given'])
    names = _fmt_resolver()
    if names is None:
        why = 'extract_paragraphs.py is missing beside this script (a partial install)'
        return {'ran': False, 'why': why}, [], [head, f'    NOT RUN - {why}']
    read_cascade, resolve, onoff = names
    try:
        ocas = _fmt_cascade(original, read_cascade)
        if delivered.lower().endswith('.xml'):
            dcas, styles = ocas, "the original's (a delivery given as document.xml carries none)"
        else:
            dcas, styles = _fmt_cascade(delivered, read_cascade), 'each side its own'
        if ocas is None or dcas is None:
            styles = 'NOT READABLE - bold and italic not compared'
        force = ocas is not None and dcas is not None
        opars, dpars = list(oroot.iter(f'{{{W}}}p')), list(root.iter(f'{{{W}}}p'))
        src_at, deliv_at = {}, {}
        for i, text in _completeness_para_texts(oroot):
            src_at.setdefault(text, []).append(i)
        for i, m, a, r in got:
            deliv_at.setdefault((m, a, r), []).append(i)
        memo = {}

        def profile(side, i):
            if (side, i) not in memo:
                pars, cas = (opars, ocas) if side == 'o' else (dpars, dcas)
                memo[(side, i)] = _fmt_profile(pars[i], cas, resolve, onoff)
            return memo[(side, i)]

        def one(side, at):
            """The one profile `at` names, or None where its paragraphs differ."""
            profs = [profile(side, i) for i in at]
            return profs[0] if all(pr[1:] == profs[0][1:] for pr in profs[1:]) else None

        tally, seen, findings = {}, Counter(), []
        for idx, _decl, source, key, _cmp in paired:
            at_o, at_d = src_at.get((source or '').strip()), deliv_at.get(tuple(key))
            if not at_o or not at_d:
                seen['source not found' if not at_o else 'delivered not found'] += 1
                continue
            sp, dp = one('o', at_o), one('d', at_d)
            if sp is None or dp is None:
                seen['ambiguous'] += 1
                continue
            if not sp[2] or not dp[2]:
                seen['no text run'] += 1
                continue
            seen['compared'] += 1
            path = 'tc' if (sp[1] or dp[1]) else 'same-text' if sp[0] == dp[0] else 'rebuilt'
            base = {'idx': idx, 'path': path, 'source_runs': len(sp[2]), 'delivered_runs': len(dp[2])}
            if force:
                for name in _FMT_FORCE:
                    sv, dv = [f[0][name] for f in sp[2]], [f[0][name] for f in dp[2]]
                    cls = _fmt_force_class(sv, dv)
                    if cls:
                        tally.setdefault(name, Counter())[cls] += 1
                        findings.append(dict(base, property=name, **{'class': cls},
                                             source_spans=_fmt_spans(sv), delivered_spans=_fmt_spans(dv)))
            for k, prop in enumerate(_FMT_PROPS):
                cls = _fmt_prop_class([f[1][k] for f in sp[2]], [f[1][k] for f in dp[2]])
                if cls:
                    tally.setdefault(prop, Counter())[cls] += 1
                    if cls in _FMT_FINDING:
                        findings.append(dict(base, property=prop, **{'class': cls}))
    except Exception as exc:                       # report only: said, never raised
        why = f'the arm failed inside ({type(exc).__name__}) - nothing it would have found is known'
        return {'ran': False, 'why': why}, [], [head, f'    NOT RUN - {why}']
    by_path = Counter(f['path'] for f in findings)
    summary = {'ran': True, 'styles': styles, 'paired': len(paired),
               'compared': seen['compared'], 'source_not_found': seen['source not found'],
               'delivered_not_found': seen['delivered not found'], 'ambiguous': seen['ambiguous'],
               'no_text_run': seen['no text run'], 'findings_by_path': dict(by_path),
               'tallies': {p: dict(c) for p, c in tally.items()}}
    lines = [head,
             f"    paired paragraphs {len(paired)}: compared {seen['compared']}, source not found "
             f"{seen['source not found']}, ambiguous {seen['ambiguous']} (one text, several paragraphs "
             f"formatted differently - never judged), no text run {seen['no text run']}",
             f'    bold and italic IN FORCE through extract_paragraphs.py\'s resolver - styles: {styles}; '
             'the other eleven properties by their DIRECT value on the run, no style resolved',
             f'    findings {len(findings)}: '
             + ('  '.join(f'{p} {by_path[p]}' for p in ('rebuilt', 'tc', 'same-text') if by_path[p])
                or 'none')]
    for prop in _FMT_FORCE + _FMT_PROPS:
        c = tally.get(prop)
        if c:
            lines.append(f'    {prop:<10} ' + '  '.join(f'{k} {c[k]}' for k in sorted(c))
                         + ('  (uniform-kept and mixed-other are counts only)'
                            if prop not in _FMT_FORCE and ('uniform-kept' in c or 'mixed-other' in c) else ''))
    for f in findings:
        lines.append(f"  FORMAT   idx={f['idx']:<6} {f['property']:<10} {f['class']:<15} {f['path']:<9} "
                     f"runs {f['source_runs']} -> {f['delivered_runs']}"
                     + (f"  spans {f['source_spans']} -> {f['delivered_spans']}" if 'source_spans' in f else ''))
    summary['findings'] = findings
    return summary, findings, lines


# ==========================================================================
# THE LAYOUT ARM -- step 18, sub-step 18.3 (PLAN-2-step-b.md section 3.18).
# ==========================================================================
# Every comparison above reads text or run properties; a layout device whose
# effect is width or height passes all of them. This arm reads the three shapes
# the XML of both documents decides, one finding per paragraph, class `layout`,
# BLOCKING -- the operator repairs it or names it under SKILL.md rule 5b:
#   width-char -- the SOURCE paragraph holds a full-width padding character
#     (U+3000 ideographic space, U+FF3F full-width low line) and the delivered
#     paragraph holds fewer: its width was lost, whatever the count (register
#     D4). A source whose padding is already ASCII is silent.
#   exact-clip -- the paragraph's line height is EXACT (its own spacing, else
#     its style chain - the default paragraph style where it names none - else
#     the document defaults, as the ORIGINAL's styles part says) and its
#     largest text-run size is larger delivered than in the source: a fixed
#     line clips the taller glyphs (register D6). A run's size is its direct
#     w:sz, else the paragraph style chain's, else the document defaults';
#     character styles are not resolved. No size on either side: not judged,
#     counted.
#   ruby -- (sub-step 18.6, register A21) the SOURCE paragraph holds a ruby
#     annotation, a reading set over its base, and the delivered paragraph
#     holds fewer. Apply cannot rebuild one -- a single `en` string says
#     nothing of which characters were the reading -- so every character
#     arrives and the annotation does not: the repair is declared, and this
#     names it, so the reader is told under rule 5b. Body only. A loss the
#     pairing did not reach (the body's totals fall further than the paired
#     findings) is one finding more, at document level.
# NOT HERE: section 3.18's third shape, `short-tail` (register D2), is NOT
# built -- a tail's place on its line is not decidable from lengths alone
# (sub-step 18.3's entry holds the measurement); its remainder is declared.
# PAIRED AS THE FORMATTING ARM PAIRS: the delivered partner the text arm
# claimed, the source by extraction's text; where one text names several
# paragraphs that measure differently, AMBIGUOUS -- counted, never judged.
# It prints indices, shapes and counts -- never a word of document text.

_LAY_PAD = (chr(0x3000), chr(0xFF3F))


def _lay_styles(original):
    """{'by': {style id: element}, 'default': default paragraph style id,
    'rule': the document defaults' line rule, 'sz': their run size} from the
    ORIGINAL's styles part, and 'ppr' the document defaults' paragraph
    properties, and 'tab' the settings' default tab interval -- empty where it
    has none or is not a .docx."""
    import zipfile
    out = {'by': {}, 'default': None, 'rule': None, 'sz': None, 'ppr': None, 'tab': 720}
    if not original or original.lower().endswith('.xml'):
        return out
    with zipfile.ZipFile(original) as zf:
        if 'word/settings.xml' in zf.namelist():
            grid = etree.fromstring(zf.read('word/settings.xml')).find(f'{{{W}}}defaultTabStop')
            out['tab'] = _lay_int(_fmt_val(grid, 'val')) or 720
        if 'word/styles.xml' not in zf.namelist():
            return out
        sroot = etree.fromstring(zf.read('word/styles.xml'))
    for s in sroot.iter(f'{{{W}}}style'):
        sid = s.get(f'{{{W}}}styleId')
        out['by'][sid] = s
        if s.get(f'{{{W}}}type') == 'paragraph' and s.get(f'{{{W}}}default') in ('1', 'true'):
            out['default'] = sid
    dd = sroot.find(f'{{{W}}}docDefaults')
    if dd is not None:
        out['ppr'] = dd.find(f'{{{W}}}pPrDefault/{{{W}}}pPr')
        sp = dd.find(f'{{{W}}}pPrDefault/{{{W}}}pPr/{{{W}}}spacing')
        out['rule'] = sp.get(f'{{{W}}}lineRule') if sp is not None else None
        sz = dd.find(f'{{{W}}}rPrDefault/{{{W}}}rPr/{{{W}}}sz')
        out['sz'] = _lay_int(_fmt_val(sz, 'val'))
    return out


def _lay_int(v):
    return int(v) if (v or '').isdigit() else None


def _lay_chain(p, styles):
    """The paragraph's style chain, nearest first: its pStyle, or the default
    paragraph style where it names none or names one the part lacks, then each
    basedOn parent."""
    by = styles['by']
    ppr = p.find(f'{{{W}}}pPr')
    sid = _fmt_val(ppr.find(f'{{{W}}}pStyle') if ppr is not None else None, 'val')
    if sid not in by:
        sid = styles['default']
    chain, seen = [], set()
    while sid and sid in by and sid not in seen:
        seen.add(sid)
        chain.append(by[sid])
        sid = _fmt_val(by[sid].find(f'{{{W}}}basedOn'), 'val')
    return chain


def _lay_line_rule(p, styles):
    """The paragraph's line rule: its own pPr/spacing, else its style chain's,
    else the document defaults' -- None where none says."""
    ppr = p.find(f'{{{W}}}pPr')
    sp = ppr.find(f'{{{W}}}spacing') if ppr is not None else None
    if sp is not None and sp.get(f'{{{W}}}lineRule') is not None:
        return sp.get(f'{{{W}}}lineRule')
    for s in _lay_chain(p, styles):
        sp = s.find(f'{{{W}}}pPr/{{{W}}}spacing')
        if sp is not None and sp.get(f'{{{W}}}lineRule') is not None:
            return sp.get(f'{{{W}}}lineRule')
    return styles['rule']


def _lay_owned(p, tag):
    """Every `tag` element whose NEAREST paragraph is p -- a text box's runs
    are the text box paragraph's, as the journal's text contract says."""
    p_tag = f'{{{W}}}p'
    return [el for el in p.iter(f'{{{W}}}{tag}') if next(el.iterancestors(p_tag), None) is p]


def _lay_pads(p):
    return sum((t.text or '').count(ch) for t in _lay_owned(p, 't') for ch in _LAY_PAD)


def _lay_ruby(p):
    """SUB-STEP 18.6: the ruby annotations p owns (register A21)."""
    return len(_lay_owned(p, 'ruby'))


def _lay_max_sz(p, styles):
    """The largest size, in half-points, of a text run p owns: its DIRECT w:sz,
    else the paragraph style chain's, else the document defaults' -- None where
    no run says and no style does. Character styles are not resolved."""
    style_sz = None
    for s in _lay_chain(p, styles):
        style_sz = _lay_int(_fmt_val(s.find(f'{{{W}}}rPr/{{{W}}}sz'), 'val'))
        if style_sz is not None:
            break
    if style_sz is None:
        style_sz = styles['sz']
    sizes = []
    for r in _lay_owned(p, 'r'):
        if not ''.join(t.text or '' for t in r.findall(f'{{{W}}}t')):
            continue
        direct = _lay_int(_fmt_val(r.find(f'{{{W}}}rPr/{{{W}}}sz'), 'val'))
        size = direct if direct is not None else style_sz
        if size is not None:
            sizes.append(size)
    return max(sizes) if sizes else None


# THE RENDER-ONLY SHAPES -- sub-step 18.4. A device whose effect only a render
# shows: the ORIGINAL's XML finds it, and the check NAMES the paragraph a
# reader must look at, COUNTED and NEVER BLOCKING (ruling `render-only`, Gate
# A's default in section 3.18): no exit code moves, and repack prints each one
# for the delivery notes' item 3. One finding per device, paired as above; a
# device paragraph not found, or ambiguous, is counted and never named.
#   tab-position (D1) -- the paragraph's first text follows a rendered tab and
#     no tab stop is set, by its own pPr/tabs or its style chain (a `clear`
#     stop removing one); a stop of its own or a style's is silent.
#   empty-run (D5) -- two or more consecutive empty body paragraphs before one
#     with text, no page or section break in the run, the paragraph before it
#     or the one after; named at the paragraph after the run.
#   cantsplit-table (D3) -- a table holding a row whose cantSplit is on;
#     named at the first declared paragraph across such rows, in row order,
#     whose text names it alone.
#   short-tail (D2) -- a justified paragraph holding a manual line break whose
#     break-ended segments changed in number or in length; no threshold.
#   tab-column (D7, phase 3's sub-step 3.24) -- text, then a tab, then text:
#     the English before the tab is wider or narrower by enough to land the
#     text after it on another stop than the source's. The widths are
#     ESTIMATED from the characters, no font being read; a paragraph whose
#     columns land where the source's do is counted as kept.
#   keep-chain (D3, same sub-step) -- _LAY_CHAIN or more body paragraphs in a
#     row each kept with the next: one block Word moves whole. Named at the
#     first of them whose text names it alone; a page or section break ends it.

_LAY_JUST = ('both', 'distribute', 'thaiDistribute', 'lowKashida', 'mediumKashida', 'highKashida')
_LAY_CHAIN = 3
_LAY_SEEN = {
    'tab-position': 'text placed by leading tabs with no tab stop: check it still lines up',
    'empty-run': 'empty paragraphs stand in for a page break: check this paragraph starts where the source\'s does',
    'cantsplit-table': 'a table row that may not split across pages: check where the page breaks around it',
    'short-tail': 'a justified line ended by a manual break: check its last line is not stretched across the page',
    'comment-range': 'a comment that questioned words now stands on none: name its source run in skill Step 4 and re-run from apply once; disclose it only if that fails',
    'link': 'a link of the source is gone or stands on no words: name its source run in skill Step 4 and re-run from apply once; disclose it only if that fails',
    'tab-column': 'the text before a tab changed width past a tab stop: check the text after it still stands in its column',
    'keep-chain': 'paragraphs kept together as one block: check it did not move whole to a new page and leave a gap',
}


def _lay_on(el):
    return el is not None and _fmt_val(el, 'val') not in ('0', 'false', 'off')


def _lay_jc(p, styles):
    """The paragraph's alignment: its own pPr/jc, else its style chain's, else
    the document defaults' -- None where none says."""
    for ppr in [p.find(f'{{{W}}}pPr')] + [s.find(f'{{{W}}}pPr') for s in _lay_chain(p, styles)] \
            + [styles.get('ppr')]:
        jc = ppr.find(f'{{{W}}}jc') if ppr is not None else None
        if jc is not None and _fmt_val(jc, 'val') is not None:
            return _fmt_val(jc, 'val')
    return None


def _lay_stops(p, styles):
    """The tab stops in force, {position: kind}: the style chain's, farthest
    first, then the paragraph's own -- a `clear` stop removing the one at its
    position."""
    stops = {}
    for ppr in [s.find(f'{{{W}}}pPr') for s in reversed(_lay_chain(p, styles))] + [p.find(f'{{{W}}}pPr')]:
        for t in (ppr.findall(f'{{{W}}}tabs/{{{W}}}tab') if ppr is not None else ()):
            if _fmt_val(t, 'val') == 'clear':
                stops.pop(t.get(f'{{{W}}}pos'), None)
            else:
                stops[t.get(f'{{{W}}}pos')] = _fmt_val(t, 'val')
    return stops


def _lay_atoms(p):
    """What p owns, in order: ('t', text), ('tab', '') for a rendered tab --
    never a stop -- and ('br', '') for a manual line break."""
    out, t_, tab_, br_ = [], f'{{{W}}}t', f'{{{W}}}tab', f'{{{W}}}br'
    for el in _lay_owned(p, '*'):
        if el.tag == t_ and el.text:
            out.append(('t', el.text))
        elif el.tag == tab_ and el.getparent().tag == f'{{{W}}}r':
            out.append(('tab', ''))
        elif el.tag == br_ and el.get(f'{{{W}}}type', 'textWrapping') == 'textWrapping':
            out.append(('br', ''))
    return out


def _lay_lead_tabs(p):
    """The rendered tabs before p's first non-blank text."""
    n = 0
    for kind, s in _lay_atoms(p):
        if kind == 'tab':
            n += 1
        elif kind == 't' and s.strip():
            break
    return n


def _lay_width(s):
    """The estimated width of s in ems: a character's class, no font read."""
    return sum(1.0 if ord(c) >= 0x2E80 else .28 if c in " .,;:'!|()[]/-iIjlft" else .85 if c in 'mwMW'
               else .67 if c.isupper() else .5 for c in s)


def _lay_indent(p, styles):
    """(left indent, first line's offset from it), in twips: each attribute from the nearest pPr that has it."""
    found = {}
    for ppr in [p.find(f'{{{W}}}pPr')] + [s.find(f'{{{W}}}pPr') for s in _lay_chain(p, styles)] + [styles.get('ppr')]:
        ind = ppr.find(f'{{{W}}}ind') if ppr is not None else None
        for k, v in (ind.attrib.items() if ind is not None else ()):
            if v.lstrip('-').isdigit():
                found.setdefault(k.split('}')[1], int(v))
    return found.get('left', found.get('start', 0)), found.get('firstLine', 0) - found.get('hanging', 0)


def _lay_columns(p, styles):
    """Where each text that follows other text and a tab lands, in twips: the stop its last tab reaches. () where
    no such text stands in p."""
    left, first = _lay_indent(p, styles)
    stops = {int(k): v for k, v in _lay_stops(p, styles).items() if (k or '').lstrip('-').isdigit() and v != 'bar'}
    if first < 0:
        stops.setdefault(left, 'left')
    em, grid = (_lay_max_sz(p, styles) or 20) * 10, styles.get('tab') or 720
    pos, label, tabbed, held, out = left + first, False, False, 1, []
    for kind, s in _lay_atoms(p):
        if kind == 'br':
            pos, label, tabbed, held = left, False, False, 1
        elif kind == 'tab':
            at = min((k for k in stops if k > pos), default=None)
            # At a right or decimal stop the text ends at the stop, at a centred one half of it passes.
            held = {'right': 0, 'end': 0, 'decimal': 0, 'center': .5}.get(stops.get(at), 1)
            pos, tabbed = at if at is not None else (pos // grid + 1) * grid, label
        else:
            if s.strip():
                if tabbed:
                    out.append(int(pos))
                label, tabbed = True, False
            pos += _lay_width(s) * em * held
    return tuple(out)


def _lay_kept(p, styles):
    """Whether p is kept with the next: its own pPr/keepNext, else its style chain's, else the defaults'."""
    for ppr in [p.find(f'{{{W}}}pPr')] + [s.find(f'{{{W}}}pPr') for s in _lay_chain(p, styles)] + [styles.get('ppr')]:
        kn = ppr.find(f'{{{W}}}keepNext') if ppr is not None else None
        if kn is not None:
            return _lay_on(kn)
    return False


def _lay_chains(root, styles):
    """The body's chains of _LAY_CHAIN or more consecutive paragraphs each kept with the next."""
    body, out, cur = root.find(f'{{{W}}}body'), [], []
    for k in list(body if body is not None else ()) + [None]:
        if k is not None and not isinstance(k.tag, str):
            continue
        kept = k is not None and k.tag == f'{{{W}}}p' and _lay_kept(k, styles)
        if not kept or _lay_break(k):
            if len(cur) >= _LAY_CHAIN:
                out.append(cur)
            cur = []
        if kept:
            cur.append(k)
    return out


def _lay_segments(p):
    """The lengths of p's segments each ended by a manual line break."""
    segs, cur = [], []
    for kind, s in _lay_atoms(p):
        if kind == 'br':
            segs.append(len(''.join(cur).strip()))
            cur = []
        else:
            cur.append(s if kind == 't' else ' ')
    return tuple(segs)


def _lay_empty(p):
    return (not ''.join(t.text or '' for t in p.iter(f'{{{W}}}t')).strip()
            and not any(next(p.iter(f'{{{W}}}{tag}'), None) is not None for tag in ('drawing', 'pict', 'object')))


def _lay_break(p):
    if p is None or p.tag != f'{{{W}}}p':
        return False
    if any(br.get(f'{{{W}}}type') == 'page' for br in p.iter(f'{{{W}}}br')):
        return True
    ppr = p.find(f'{{{W}}}pPr')
    return ppr is not None and (_lay_on(ppr.find(f'{{{W}}}pageBreakBefore'))
                                or ppr.find(f'{{{W}}}sectPr') is not None)


def _lay_empty_runs(root):
    """{the paragraph after the run: how many empty paragraphs the run holds}."""
    body = root.find(f'{{{W}}}body')
    kids = [k for k in (body if body is not None else ()) if k.tag in (f'{{{W}}}p', f'{{{W}}}tbl')]
    out, i = {}, 0
    while i < len(kids):
        if kids[i].tag != f'{{{W}}}p' or not _lay_empty(kids[i]):
            i += 1
            continue
        j = i
        while j < len(kids) and kids[j].tag == f'{{{W}}}p' and _lay_empty(kids[j]):
            j += 1
        nxt = kids[j] if j < len(kids) else None
        if (j - i >= 2 and nxt is not None and nxt.tag == f'{{{W}}}p'
                and not any(_lay_break(x) for x in kids[i:j])
                and not (i > 0 and _lay_break(kids[i - 1])) and not _lay_break(nxt)):
            out[nxt] = j - i
        i = j
    return out


def _lay_cantsplit(tbl):
    """The rows of tbl -- its own, not a nested table's -- whose cantSplit is on."""
    return [tr for tr in tbl.findall(f'{{{W}}}tr') if _lay_on(tr.find(f'{{{W}}}trPr/{{{W}}}cantSplit'))]


def _lay_devices(oroot, opars, styles, texts, claimed):
    """[(shape, source paragraph index, source measure)] -- every render-only
    device in the ORIGINAL, in document order per shape. A cantSplit table's
    paragraph is the first one across its unsplittable rows, in row order,
    whose text is DECLARED and names that paragraph alone (`claimed`) --
    None, so counted, where there is none."""
    at = {el: i for i, el in enumerate(opars)}
    out = []
    for i, p in enumerate(opars):
        lead = _lay_lead_tabs(p)
        if lead and not _lay_stops(p, styles):
            out.append(('tab-position', i, lead))
    for p, n in _lay_empty_runs(oroot).items():
        out.append(('empty-run', at[p], n))
    for tbl in oroot.iter(f'{{{W}}}tbl'):
        rows = _lay_cantsplit(tbl)
        if rows:
            first = next((at[p] for tr in rows for p in tr.iter(f'{{{W}}}p')
                          if texts.get(at[p]) in claimed), None)
            out.append(('cantsplit-table', first, len(rows)))
    for i, p in enumerate(opars):
        segs = _lay_segments(p)
        if segs and _lay_jc(p, styles) in _LAY_JUST:
            out.append(('short-tail', i, segs))
        # SUB-STEPS 3.13 AND 3.14 (registers A8, A29): no count of marks sees a range that closed behind its words.
        for shape, held in (('comment-range', _lay_ranges(p)), ('link', _lay_links(p))):
            if held:
                out.append((shape, i, held))
    for i, p in enumerate(opars):
        columns = _lay_columns(p, styles)
        if columns:
            out.append(('tab-column', i, columns))
    for chain in _lay_chains(oroot, styles):
        first = next((at[p] for p in chain if texts.get(at[p]) in claimed), None)
        out.append(('keep-chain', first, len(chain)))
    return out


def _lay_ranges(p):
    """How many comment ranges that open and close in this paragraph hold text."""
    open_, held = {}, 0
    for el in p.iter():
        if el.tag == f'{{{W}}}commentRangeStart':
            open_[el.get(f'{{{W}}}id')] = False
        elif el.tag == f'{{{W}}}commentRangeEnd':
            held += bool(open_.pop(el.get(f'{{{W}}}id'), False))
        elif el.tag in (f'{{{W}}}t', f'{{{W}}}delText') and (el.text or '').strip():
            open_ = dict.fromkeys(open_, True)
    return held


def _lay_links(p):
    """How many links of this paragraph hold text."""
    return sum(1 for h in p.iter(f'{{{W}}}hyperlink')
               if any((t.text or '').strip() for t in h.iter(f'{{{W}}}t', f'{{{W}}}delText')))


def _lay_measure(shape, p, empties, chains, styles):
    """The device's measure on any paragraph, source or delivered."""
    if shape == 'tab-position':
        return _lay_lead_tabs(p)
    if shape == 'empty-run':
        return empties.get(p, 0)
    if shape == 'cantsplit-table':
        tbl = next(p.iterancestors(f'{{{W}}}tbl'), None)
        return len(_lay_cantsplit(tbl)) if tbl is not None else 0
    if shape == 'comment-range':
        return _lay_ranges(p)
    if shape == 'link':
        return _lay_links(p)
    if shape == 'tab-column':
        return _lay_columns(p, styles)
    if shape == 'keep-chain':
        return chains.get(p, 0)
    return _lay_segments(p)


def check_layout(paired, got, root, oroot, original):
    """The layout arm: (summary, findings). Findings are BLOCKING, class
    `layout` -- see the block comment above. `paired` and `got` are the text
    arm's own."""
    from collections import Counter
    if oroot is None:
        return {'ran': False, 'why': 'no original given'}, []
    styles = _lay_styles(original)
    opars, dpars = list(oroot.iter(f'{{{W}}}p')), list(root.iter(f'{{{W}}}p'))
    src_at, deliv_at = {}, {}
    for i, text in _completeness_para_texts(oroot):
        src_at.setdefault(text, []).append(i)
    for i, m, a, r in got:
        deliv_at.setdefault((m, a, r), []).append(i)

    def one(pars, at, measure):
        vals = {measure(pars[i]) for i in at}
        return vals.pop() if len(vals) == 1 else Ellipsis

    seen, findings = Counter(), []
    for idx, _decl, source, key, _cmp in paired:
        at_o, at_d = src_at.get((source or '').strip()), deliv_at.get(tuple(key))
        if not at_o or not at_d:
            seen['not found'] += 1
            continue
        sp, dp = one(opars, at_o, _lay_pads), one(dpars, at_d, _lay_pads)
        if sp is Ellipsis or dp is Ellipsis:
            seen['ambiguous'] += 1
        elif sp > 0:
            seen['padded'] += 1
            if dp < sp:
                findings.append({'idx': idx, 'class': 'layout', 'shape': 'width-char',
                                 'declared_len': sp, 'delivered_len': dp, 'blocking': True,
                                 'ruling': None, 'note': f'full-width padding {sp} -> {dp}'})
        sr, dr = one(opars, at_o, _lay_ruby), one(dpars, at_d, _lay_ruby)
        if sr is Ellipsis or dr is Ellipsis:
            seen['ambiguous ruby'] += 1
        elif sr > 0:
            seen['ruby'] += 1
            if dr < sr:
                seen['ruby lost'] += sr - dr
                findings.append({'idx': idx, 'class': 'layout', 'shape': 'ruby',
                                 'declared_len': sr, 'delivered_len': dr, 'blocking': True,
                                 'ruling': None, 'note': f'ruby annotation {sr} -> {dr}: its reading '
                                 'now sits beside its base'})
        rule = one(opars, at_o, lambda p: _lay_line_rule(p, styles))
        if rule is Ellipsis:
            seen['ambiguous exact'] += 1
            continue
        if rule != 'exact':
            continue
        seen['exact'] += 1
        ss = one(opars, at_o, lambda p: _lay_max_sz(p, styles))
        ds = one(dpars, at_d, lambda p: _lay_max_sz(p, styles))
        if ss is Ellipsis or ds is Ellipsis:
            seen['ambiguous exact'] += 1
            continue
        if ss is None or ds is None:
            seen['exact no size'] += 1
            continue
        if ds > ss:
            findings.append({'idx': idx, 'class': 'layout', 'shape': 'exact-clip',
                             'declared_len': ss, 'delivered_len': ds, 'blocking': True,
                             'ruling': None, 'note': f'largest run {ss} -> {ds} half-points, line exact'})
    # SUB-STEP 18.6: the body's ruby totals; a loss the pairing did not reach is one finding more.
    ruby_src = sum(1 for _ in oroot.iter(f'{{{W}}}ruby'))
    ruby_del = sum(1 for _ in root.iter(f'{{{W}}}ruby'))
    if ruby_src - ruby_del > seen['ruby lost']:
        findings.append({'idx': None, 'class': 'layout', 'shape': 'ruby', 'declared_len': ruby_src,
                         'delivered_len': ruby_del, 'blocking': True, 'ruling': None,
                         'note': f"ruby annotations lost where no paragraph was paired: "
                                 f"{ruby_src - ruby_del - seen['ruby lost']}"})
    # THE RENDER-ONLY SHAPES (sub-step 18.4) -- counted, never blocking.
    texts = dict(_completeness_para_texts(oroot))
    claims = {}
    for idx, _decl, source, key, _cmp in paired:
        claims.setdefault((source or '').strip(), []).append((idx, tuple(key)))
    empties = _lay_empty_runs(root)
    chains = {p: len(chain) for chain in _lay_chains(root, styles) for p in chain}
    devices = _lay_devices(oroot, opars, styles, texts,
                           {t for t in claims if len(src_at.get(t) or ()) == 1})
    dev_at = {}
    for shape, i, measure in devices:
        dev_at.setdefault(shape, {})[i] = measure
    taken, render, seen_rows = Counter(), Counter(), []
    size = (lambda m: len(m) if isinstance(m, tuple) else m)
    for shape, i, measure in devices:
        render[(shape, 'devices')] += 1
        text = texts.get(i)
        claim = claims.get(text, [])
        if taken[(shape, text)] >= len(claim):
            render[(shape, 'not found')] += 1
            continue
        if len({dev_at[shape].get(j) for j in src_at[text]}) != 1:
            render[(shape, 'ambiguous')] += 1
            continue
        idx, key = claim[taken[(shape, text)]]
        taken[(shape, text)] += 1
        dm = one(dpars, deliv_at.get(key) or [], lambda p: _lay_measure(shape, p, empties, chains, styles))
        if shape in ('short-tail', 'comment-range', 'link', 'tab-column'):
            if dm is Ellipsis:
                render[(shape, 'ambiguous')] += 1
                continue
            if dm == measure or (shape in ('comment-range', 'link') and dm is not None and dm > measure):
                render[(shape, 'kept')] += 1
                continue
        render[(shape, 'named')] += 1
        seen_rows.append({'idx': idx, 'class': 'layout', 'shape': shape, 'declared_len': size(measure),
                          'delivered_len': None if dm is Ellipsis else size(dm), 'blocking': False,
                          'ruling': 'render-only', 'note': _LAY_SEEN[shape]})
    findings.extend(seen_rows)
    render_only = {s: {k: render[(s, k)] for k in ('devices', 'named', 'not found', 'ambiguous', 'kept')}
                   for s in _LAY_SEEN}
    shapes = Counter(f['shape'] for f in findings)
    return ({'ran': True, 'styles': 'the original\'s' if styles['by'] else 'NONE - own spacing only',
             'paired': len(paired), 'not_found': seen['not found'], 'ambiguous': seen['ambiguous'],
             'ambiguous_exact': seen['ambiguous exact'], 'exact_no_size': seen['exact no size'],
             'padded': seen['padded'], 'exact': seen['exact'],
             'width_char': shapes['width-char'], 'exact_clip': shapes['exact-clip'],
             'ruby': {'source': ruby_src, 'delivered': ruby_del, 'paired_holding': seen['ruby'],
                      'ambiguous': seen['ambiguous ruby'], 'findings': shapes['ruby']},
             'short_tail': 'counted, never blocking - sub-step 18.4',
             'render_only': render_only}, findings)


def check_delivered(paragraphs_json, delivered, original=None, journal=None,
                    strict=False, report_json=None):
    """Compare the DELIVERED document against what was declared, and its
    anchors against the original. Exit: 0 clean or advisory, 1 findings under
    --strict, 2 IO error, 3 VOID (nothing was examined, never the same as
    clean)."""
    import difflib
    import zipfile
    from collections import Counter

    def body_root(path):
        if path.lower().endswith('.xml'):
            return etree.parse(path).getroot()
        with zipfile.ZipFile(path) as zf:
            return etree.fromstring(zf.read('word/document.xml'))

    try:
        with open(paragraphs_json, 'r', encoding='utf-8') as fh:
            entries = json.load(fh)
        root = body_root(delivered)
    except Exception as exc:
        print(f'validate_apply --delivered: cannot read input ({exc})',
              file=sys.stderr)
        return 2
    if journal is None:
        beside = os.path.join(os.path.dirname(os.path.abspath(paragraphs_json)),
                              JOURNAL_NAME)
        journal = beside if os.path.isfile(beside) else None
    jmap, jnote = _deliv_journal_map(journal)
    jpass, journalled = _deliv_journal_passes(journal), defaultdict(set)

    def unsupported(source, b):
        return (jpass.get(b) != {'strip_noop_tracked_changes'}
                and _deliv_unsupported(source, b, jmap.get(b, b)))

    raw, zw = _deliv_readings(root), _DELIV_ZWSP
    got = [(i, m.replace(zw, ''), a.replace(zw, ''), r.replace(zw, '')) for i, m, a, r in raw]
    got = [g for g in got if g[1].strip()]
    # ONE POOL, KEYED BY ALL THREE READINGS, so a match consumes exactly one
    # delivered paragraph. Two separate tallies -- one of texts, one of reading
    # pairs -- can each be satisfied by a DIFFERENT paragraph for one entry.
    remaining = Counter((m, a, r) for _, m, a, r in got)
    by_mixed = {}
    for key in remaining:
        by_mixed.setdefault(key[0], []).append(key)

    def take(mixed, acc, rej):
        for key in by_mixed.get(mixed, ()):
            if remaining[key] > 0 and acc in (None, key[1]) and rej in (None, key[2]):
                remaining[key] -= 1
                return key
        return None

    findings, counts, undeclared = [], Counter(), 0
    pending = []
    # (idx, declared as the notes have it, source text, delivered readings,
    # declared readings as compared) for every entry given a delivered partner.
    paired = []
    for ji, entry in enumerate(entries if isinstance(entries, list) else []):
        segs, rej_ok = _deliv_segments(entry) if isinstance(entry, dict) else (None, False)
        decl = _deliv_join(segs, rej_ok) if segs is not None else None
        if decl is None or not decl[0].strip():
            undeclared += 1
            continue
        mixed, acc, rej = decl
        idx = entry.get('idx', ji)
        seen = set()
        while mixed in jmap and mixed not in seen and not unsupported(entry.get('text'), mixed):
            seen.add(mixed)
            for name in jpass.get(mixed, ()):
                journalled[name].add(idx)
            mixed = jmap[mixed]
        if seen:
            acc = rej = None                       # the journal records mixed only
        key = take(mixed, acc, rej)
        if key:
            counts['exact'] += 1
            paired.append((idx, decl, entry.get('text'), key, (mixed, acc, rej)))
        else:
            pending.append([idx, mixed, acc, rej, entry.get('text'), segs, rej_ok, bool(seen), decl,
                            entry.get('tc_segments')])
    # THE JOURNAL, REBASED -- defect (b). A pending declaration the exact-text
    # lookup missed is tried against every journal chain whose last `after` is a
    # delivered paragraph still unclaimed and whose first `before` is within
    # _DELIV_REBASE of it; the chain's edits are replayed on its segments, so the
    # readings survive, and it is then judged like any other.
    rebased = 0
    jrev = {a: b for b, a in jmap.items()}
    ends = [m for m in by_mixed if m in jrev]
    chains = {}
    for end in ends:
        chain, x, walked = [], end, set()
        while x in jrev and x not in walked:
            walked.add(x)
            chain.append((jrev[x], x))
            x = jrev[x]
        chains[end] = chain[::-1]
    for p in pending:
        if p[7] or not chains:
            continue
        mixed, segs, rej_ok = p[1], p[5], p[6]
        best_end, ratio = None, 0.0
        for end, chain in chains.items():
            if not any(remaining[k] > 0 for k in by_mixed[end]):
                continue
            sm = difflib.SequenceMatcher(None, mixed, chain[0][0], autojunk=False)
            if sm.real_quick_ratio() < _DELIV_REBASE or sm.quick_ratio() < _DELIV_REBASE:
                continue
            r = sm.ratio()
            if r >= _DELIV_REBASE and r > ratio:
                best_end, ratio = end, r
        if best_end is None:
            continue
        if any(unsupported(p[4], b) for b, _a in chains[best_end]):
            continue
        new = segs
        for b, a in chains[best_end]:
            for name in jpass.get(b, ()):
                journalled[name].add(p[0])
            new = _deliv_rebase(new, b, a)
            if new is None:
                break
        if new is None:
            continue
        rebased += 1
        m2, a2, r2 = _deliv_join(new, rej_ok)
        key = take(m2, a2, r2)
        if key:
            counts['exact'] += 1
            paired.append((p[0], p[8], p[4], key, (m2, a2, r2)))
            p[0] = _DELIV_DONE
        else:
            p[1], p[2], p[3], p[5] = m2, a2, r2, new
    pending = [p for p in pending if p[0] is not _DELIV_DONE]
    if jmap:
        jnote += f'; rebased onto {rebased} declaration(s) apply had already changed'
    left = [list(key) for key, n in remaining.items() for _ in range(n)]
    ws = re.compile(r'\s+')
    for idx, mixed, acc, rej, source, segs, _rej_ok, _j, decl0, tcs in pending:
        cls, shape, best = 'missing', '', None
        # THE COLLAPSE -- defect (a). Judged by the two readings, never the
        # mixed string, and only for a declaration apply's own criterion says
        # it collapses.
        if acc is not None and rej is not None and _deliv_noop_pair(segs):
            for cand in left:
                if _deliv_zwsp_dropped(acc, cand[1]) and _deliv_zwsp_dropped(rej, cand[2]):
                    best = cand
                    break
            if best is not None:
                left.remove(best)
                paired.append((idx, decl0, source, tuple(best), (mixed, acc, rej)))
                counts['collapsed'] += 1
                continue
        for cand in left:
            m, a, r = cand
            if m == mixed:
                cls, best = 'readings', cand          # same text, other tracked changes
                break
            if m.strip() == mixed.strip():
                cls, best = 'edge-space', cand
                break
            if ws.sub(' ', m).strip() == ws.sub(' ', mixed).strip():
                cls, best = 'inner-space', cand
                break
        if best is None:
            ratio = 0.0
            for cand in left:
                sm = difflib.SequenceMatcher(None, mixed, cand[0], autojunk=False)
                if sm.real_quick_ratio() < _DELIV_SIMILAR or sm.quick_ratio() < _DELIV_SIMILAR:
                    continue
                r = sm.ratio()
                if r > ratio:
                    ratio, best = r, cand
            if best is not None and ratio >= _DELIV_SIMILAR:
                cls, shape = 'changed', _deliv_shape(mixed, best[0])
            else:
                best = None
        if best is not None:
            left.remove(best)
            paired.append((idx, decl0, source, tuple(best), (mixed, acc, rej)))
            if cls == 'edge-space':
                shape = _deliv_edge(mixed, best[0])
        counts[cls] += 1
        ruling = None
        if cls == 'edge-space' and shape == 'trail-lost':
            if _deliv_trail_counted(source, acc, rej, best):
                ruling = 'trail-lost'
        elif cls == 'edge-space' and shape in ('lead-lost', 'lead-lost+trail-lost'):
            if _deliv_lead_counted(source, shape, acc, rej, best):
                ruling = 'lead-lost'
        if (ruling is None and best is not None and cls in ('edge-space', 'inner-space', 'readings')
                and _deliv_gain_counted(source, mixed, acc, rej, best)):
            ruling = 'trail-gained'
        if (ruling is None and best is not None
                and (cls == 'inner-space' or (cls == 'changed' and shape == 'space'))
                and _deliv_c16_counted(source, mixed, acc, rej, best, segs, tcs)):
            ruling = 'c16-space'
        findings.append({'idx': idx, 'class': cls, 'shape': shape,
                         'declared_len': len(mixed),
                         'delivered_len': len(best[0]) if best else 0,
                         'blocking': ruling is None, 'ruling': ruling})
    anchors, oroot = [], None
    if original:
        try:
            oroot = body_root(original)
        except Exception as exc:
            print(f'validate_apply --delivered: cannot read the original ({exc})',
                  file=sys.stderr)
            return 2
        for name in _DELIV_ANCHORS:
            tag = f'{{{W}}}{name}'
            o = sum(1 for _ in oroot.iter(tag))
            d = sum(1 for _ in root.iter(tag))
            anchors.append({'anchor': name, 'original': o, 'delivered': d})
            if d != o:
                findings.append({'idx': None, 'class': 'anchor-lost' if d < o
                                 else 'anchor-gained', 'shape': name,
                                 'declared_len': o, 'delivered_len': d,
                                 'blocking': True, 'ruling': None})
                counts['anchor-lost' if d < o else 'anchor-gained'] += 1
    # U+200B (C8): one finding per delivered paragraph whose readings carry
    # one, attributed to the declaration that claimed its text.
    claim, ztot = {}, Counter()
    for p in paired:
        claim.setdefault(tuple(p[3]), []).append(p[0])
    for _i, m, a, r in raw:
        za, zr = a.count(zw), r.count(zw)
        if za or zr:
            ztot.update(accept=za, reject=zr, paragraphs=1)
            key = (m.replace(zw, ''), a.replace(zw, ''), r.replace(zw, ''))
            owners = claim.get(key)
            findings.append({'idx': owners.pop(0) if owners else None, 'class': 'zwsp',
                             'shape': '+'.join(n for n, c in (('acc', za), ('rej', zr)) if c),
                             'declared_len': len(key[0]), 'delivered_len': len(m),
                             'blocking': True, 'ruling': None,
                             'note': f'U+200B accept {za} reject {zr}'})
    # BRACKETS, per paired paragraph -- see the block comment above.
    src, bk, bc, unb = {}, Counter(), _deliv_brackets, _deliv_unbalanced
    if oroot is not None:
        sread = {i: (a, r) for i, _m, a, r in _deliv_readings(oroot)}
        for i, text in _completeness_para_texts(oroot):
            if i in sread:
                src.setdefault(text, sread[i])
    for idx, (_dm, da, dr), source, (m, a, r), (pm, pa, pr) in paired:
        base = {'idx': idx, 'class': 'bracket', 'declared_len': len(pm), 'delivered_len': len(m)}
        sides = [(n, w, g) for n, w, g in (('acc', pa, a), ('rej', pr, r)) if w is not None]
        diff = [n for n, w, g in (sides or [('mixed', pm, m)]) if bc(w) != bc(g)]
        if diff:
            bk['declared'] += 1
            findings.append(dict(base, shape='declared:' + '+'.join(diff), blocking=True, ruling=None))
        if oroot is None:
            continue
        s = src.get((source or '').strip())
        if s is None:
            bk['no_source'] += 1
            continue
        bk['paired'] += 1
        sa, sr = s
        lost = [n for n, g, v in (('acc', a, sa), ('rej', r, sr)) if unb(bc(g)) and not unb(bc(v))]
        if lost:
            bk['unbalanced'] += 1
            findings.append(dict(base, shape='unbalanced:' + '+'.join(lost), blocking=True, ruling=None))
        if bc(sa) == bc(da) and dr is not None and bc(sr) != bc(dr):
            bk['a15'] += 1
            findings.append(dict(base, shape='source:rej', blocking=False, ruling='a15-signature'))
        elif bc(sa) != bc(da) or (dr is not None and bc(sr) != bc(dr)):
            bk['other'] += 1
    # THE SIDE PARTS (slice 3a) -- see the block comment above check_sides.
    side_summary, side_findings, side_lines = check_sides(
        delivered, original, os.path.dirname(os.path.abspath(paragraphs_json)))
    findings.extend(side_findings)
    # THE LAYOUT ARM (sub-step 18.3) -- blocking, class `layout`.
    lay_summary, lay_findings = check_layout(paired, got, root, oroot, original)
    findings.extend(lay_findings)
    # THE FORMATTING ARM (sub-step 16.1) -- report only, and kept out of `findings`.
    fmt_summary, _fmt_found, fmt_lines = check_formatting(paired, got, root, oroot, delivered, original)
    examined = sum(counts[c] for c in counts if not c.startswith('anchor'))
    blockers = [f for f in findings if f['blocking']]
    counted = len(findings) - len(blockers)
    by_ruling = Counter(f['ruling'] for f in findings if not f['blocking'])
    print('Delivered-document check (branch 11): every declared body paragraph looked '
          'for, character for character, in both readings of the delivered document')
    print(f'  declared paragraphs examined: {examined}  (no declaration: {undeclared})  '
          f'delivered paragraphs with text: {len(got)}  (claimed by nothing: {len(left)})')
    print(f'  journal: {jnote}')
    if journalled:
        print('  journalled edits taken as MADE, which is no proof they are RIGHT - look at each (C33): '
              + '; '.join(f"{n} idx {', '.join(map(str, sorted(ids, key=str)))}"
                          for n, ids in sorted(journalled.items())))
    print(f'  original: {"anchors counted" if original else "NOT GIVEN - anchors not counted"}')
    print('  ' + '  '.join(f'{c}={counts[c]}' for c in
                           ('exact', 'collapsed', 'edge-space', 'inner-space', 'readings',
                            'changed', 'missing', 'anchor-lost', 'anchor-gained')))
    print(f"  U+200B in a delivered reading: accept {ztot['accept']}, reject {ztot['reject']}, "
          f"in {ztot['paragraphs']} paragraph(s) - each a finding (C8); a declared one is "
          'scaffolding, dropped before the text comparison')
    print(f"  brackets ( ) [ ] {{ }}, full-width folded: declared vs delivered {bk['declared']}"
          + (f"; against the source ({bk['paired']} paired, {bk['no_source']} not found): "
             f"unbalanced where it balances {bk['unbalanced']}, A15's signature {bk['a15']} "
             f"(counted), other differences {bk['other']} (a count only)" if oroot is not None
             else '; the original NOT GIVEN - the source-relative arms did not run'))
    print(f'  counted, never blocking: {counted}'
          + (' (' + '  '.join(f'{k}={v}' for k, v in sorted(by_ruling.items())) + ')'
             if counted else '')
          + '  - Wouter\'s rulings: edge whitespace 2026-09-24, A15\'s signature 2026-09-25, '
          'flattened comments 2026-09-25 (4), an added space 2026-09-30; render-only is Gate A\'s '
          'default (sub-step 18.4), no ruling')
    for a in anchors:
        mark = '' if a['original'] == a['delivered'] else '   <- differs'
        print(f"  anchor {a['anchor']:<18} original {a['original']:>4}  "
              f"delivered {a['delivered']:>4}{mark}")
    for line in side_lines:
        print(line)
    if lay_summary['ran']:
        print(f"  layout (sub-step 18.3) - paired {lay_summary['paired']}: full-width padding in "
              f"{lay_summary['padded']}, width lost width-char={lay_summary['width_char']}; exact line "
              f"height in {lay_summary['exact']}, a larger run exact-clip={lay_summary['exact_clip']}; "
              f"no size {lay_summary['exact_no_size']}; not found {lay_summary['not_found']}, "
              f"ambiguous {lay_summary['ambiguous']} and {lay_summary['ambiguous_exact']}; "
              f"styles {lay_summary['styles']}")
        rb = lay_summary['ruby']
        print(f"  layout, ruby (sub-step 18.6) - annotations in the body: source {rb['source']}, delivered "
              f"{rb['delivered']}; paired paragraphs holding one {rb['paired_holding']}, ambiguous "
              f"{rb['ambiguous']}; ruby findings={rb['findings']}")
        print('  layout, render-only (sub-step 18.4) - counted, never blocking; per shape devices / named / not '
              'found / ambiguous / kept: ' + '; '.join(
                  f"{s} {c['devices']}/{c['named']}/{c['not found']}/{c['ambiguous']}/{c['kept']}"
                  for s, c in lay_summary['render_only'].items()))
    else:
        print(f"  layout (sub-step 18.3) - NOT RUN, {lay_summary['why']}")
    for f in findings:
        where = (f"idx={f['idx']}" if f['idx'] is not None else
                 f"{f.get('part') or ''}#{f['id']}" if f.get('id') is not None else
                 f.get('part') or 'document')
        print(f"  {'FINDING' if f['blocking'] else 'COUNTED'}  {where:<10} "
              f"{f['class']:<13} {f['shape']:<17} "
              f"declared {f['declared_len']}  delivered {f['delivered_len']}"
              + (f"  [{f['ruling']}]" if f['ruling'] else '')
              + (f"  {f['note']}" if f.get('note') else ''))
    for line in fmt_lines:
        print(line)
    if report_json:
        with open(report_json, 'wb') as fh:
            fh.write((json.dumps({'examined': examined, 'undeclared': undeclared,
                                  'delivered_paragraphs': len(got),
                                  'unclaimed_delivered': len(left), 'journal': jnote,
                                  'journalled': {n: sorted(i, key=str) for n, i in sorted(journalled.items())},
                                  'counts': dict(counts), 'anchors': anchors,
                                  'zwsp': {k: ztot[k] for k in ('accept', 'reject', 'paragraphs')},
                                  'brackets': dict({k: bk[k] for k in ('declared', 'paired', 'no_source',
                                                                     'unbalanced', 'a15', 'other')},
                                                   source_relative=oroot is not None),
                                  'blocking': len(blockers), 'counted': counted,
                                  'sides': side_summary, 'findings': findings,
                                  'layout': lay_summary,
                                  'formatting': fmt_summary}, indent=1) + '\n').encode('utf-8'))
    if examined == 0 or not got:
        print('  VOID - nothing was examined, which is never the same as clean')
        return 3
    if blockers:
        print(f'  {len(blockers)} finding(s)'
              + (' - BLOCKING under --strict' if strict else ' - advisory')
              + (f', plus {counted} counted' if counted else ''))
        return 1 if strict else 0
    print('  PASSED: every declared paragraph is in the delivered document, '
          'and every anchor the original has'
          + (', and every side part it has' if side_summary['read'] else '')
          + (', and no layout device lost' if lay_summary['ran'] else '')
          + (f' - {counted} difference(s) counted, not blocking' if counted else ''))
    return 0


def main():
    ap = argparse.ArgumentParser(
        description='Validate that translated tokens from paragraphs.json '
                    'landed in the final document.xml. Also supports a '
                    '--report-clusters mode that inspects paragraphs.json '
                    'for consecutive-same-type TC cluster flags, without '
                    'reading the final document.xml, and an '
                    '--extraction-completeness mode that compares the '
                    'ORIGINAL document against what Step 2 captured.'
    )
    ap.add_argument('paragraphs_json', help='Path to paragraphs.json with filled en/en_segments fields')
    ap.add_argument('document_xml', nargs='?', default=None,
                    help='Path to the translated document.xml (not needed in --report-clusters mode)')
    ap.add_argument('--strict', action='store_true',
                    help='Return non-zero exit code if any token is missing')
    ap.add_argument('--max-report', type=int, default=25,
                    help='Maximum number of affected paragraphs to report (default 25)')
    ap.add_argument('--report-clusters', action='store_true',
                    help='Inspect paragraphs.json for tc_cluster_hits flags '
                         'and print a summary. No document.xml required.')
    ap.add_argument('--extraction-completeness', metavar='ORIGINAL_DOCX',
                    default=None,
                    help='Compare the ORIGINAL .docx against what Step 2 '
                         'captured, and report every text-bearing paragraph '
                         'the capture does not account for. No document.xml '
                         'required — this runs at Step 2, before there is '
                         'one. Registers C28, C12 and M1.')
    ap.add_argument('--delivered', metavar='DELIVERED',
                    default=None,
                    help='Compare the DELIVERED .docx (or its document.xml) '
                         'against what paragraphs.json declares, character for '
                         'character in both tracked-change readings, with the '
                         'change journal applied, plus any U+200B and bracket '
                         'changes. Registers C1, C18, C8 and C6.')
    ap.add_argument('--original', metavar='ORIGINAL_DOCX', default=None,
                    help='With --delivered: count footnote, endnote and comment '
                         'anchors against this original (A1, A2), judge '
                         'brackets against its paragraphs, and, when the '
                         'delivery is a .docx, read every side part it has '
                         'against the delivery and the declarations beside '
                         'the notes (C6). Also compares each paired '
                         "paragraph's formatting with its source's - REPORT "
                         'ONLY, never blocking (sub-step 16.1); and finds '
                         'full-width padding whose width was lost and a '
                         'larger run under an exact line height - class '
                         'layout, blocking (sub-step 18.3) - and a ruby '
                         'annotation the delivery lost, the same (sub-step '
                         '18.6); and names the '
                         'paragraphs only a render can judge - leading tabs '
                         'with no stop, empty paragraphs for a page break, '
                         'an unsplittable table row, a justified line ended '
                         'by a manual break - counted, never blocking '
                         '(sub-step 18.4).')
    ap.add_argument('--journal', metavar='JOURNAL_JSON', default=None,
                    help='With --delivered: the change journal to apply. '
                         'Default: post_process_journal.json beside the notes.')
    ap.add_argument('--report-json', metavar='PATH', default=None,
                    help='With --delivered: also write the findings as JSON '
                         '(indices, classes and lengths only, never text).')
    ap.add_argument('--apply-zwsp', action='store_true',
                    help='With --report-clusters, rewrite paragraphs.json '
                         'in place, injecting ZWSPs between short alpha-'
                         'alpha runs inside cluster-flagged en strings. '
                         'Belt-and-suspenders behind the apply-time auto-ZWSP.')
    ap.add_argument('--post-spacing-fix', action='store_true',
                    help='rev42: caller asserts post_process.fix_spacing '
                         'has already run on document_xml. validate_apply '
                         'simulates fix_spacing\'s element-boundary '
                         'space-insertion on the declared en_segments '
                         'side so both sides split into the same tokens. '
                         'Without this flag, declared tokens are joined as-is '
                         '(as the apply-time gate does, where '
                         'fix_spacing has NOT yet touched the document).')
    args = ap.parse_args()

    if not os.path.exists(args.paragraphs_json):
        print(f'validate_apply: file not found: {args.paragraphs_json}',
              file=sys.stderr)
        return 2

    if args.extraction_completeness:
        # DISPATCHED BEFORE --report-clusters AND BEFORE THE document_xml
        # REQUIREMENT, deliberately: this mode runs at Step 2, when no
        # translated document.xml exists yet. A mode that demanded one could
        # only ever run after the damage it exists to find.
        if args.report_clusters:
            print('validate_apply: --extraction-completeness and '
                  '--report-clusters are separate modes; pass one.',
                  file=sys.stderr)
            return 2
        return check_extraction_completeness(
            args.extraction_completeness, args.paragraphs_json,
            strict=args.strict)

    if args.delivered:
        if args.report_clusters or args.document_xml:
            print('validate_apply: --delivered is its own mode; pass it with '
                  'paragraphs.json alone.', file=sys.stderr)
            return 2
        return check_delivered(args.paragraphs_json, args.delivered,
                               original=args.original, journal=args.journal,
                               strict=args.strict, report_json=args.report_json)

    if args.report_clusters:
        try:
            report_lines, _ = report_and_fix_clusters(
                args.paragraphs_json, apply_zwsp=args.apply_zwsp)
        except Exception as e:
            print(f'validate_apply: {e}', file=sys.stderr)
            return 2
        for line in report_lines:
            print(line)
        return 0

    if not args.document_xml:
        print('validate_apply: document_xml is required unless '
              '--report-clusters is passed', file=sys.stderr)
        return 2
    if not os.path.exists(args.document_xml):
        print(f'validate_apply: file not found: {args.document_xml}',
              file=sys.stderr)
        return 2

    try:
        misses, total_req, total_present = validate(
            args.paragraphs_json, args.document_xml,
            post_spacing_fix=args.post_spacing_fix)
    except Exception as exc:
        # Through _emit_error, defined near the top of the file, where a truncated install still has it.
        _emit_error(f'validate_apply: {exc}')
        return 2

    print(f'Validate apply: required tokens = {total_req}, present = {total_present}, '
          f'missing in output = {total_req - total_present}')
    if misses:
        print(f'Paragraphs with missing tokens: {len(misses)}')
        for m in misses[:args.max_report]:
            print(f'  idx={m["idx"]}: missing={m["missing_tokens"][:10]}')
            print(f'    declared en:   {m["sample_en"]!r}')
            print(f'    applied text:  {m["sample_applied"]!r}')
            for hint in m.get('hints') or []:
                lines = str(hint).strip().splitlines() or ['']
                print(f'    HINT: {lines[0]}')
                for cont in lines[1:]:
                    print(f'          {cont}')
        if len(misses) > args.max_report:
            print(f'  ... {len(misses) - args.max_report} more (suppressed)')
        if args.strict:
            return 1
    else:
        print('  PASSED: all declared tokens found in output.')
    return 0

if __name__ == '__main__':
    # C29: a character the console cannot show prints as an escape, never as a crash.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(errors='backslashreplace')
        except (AttributeError, ValueError):
            pass
    _check_self_integrity()
    sys.exit(main())

# === SKILL FILE COMPLETE ===
