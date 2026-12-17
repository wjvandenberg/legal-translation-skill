"""Validate translation completeness before applying to the document.

Checks character ratios between source and target for every paragraph of
MIN_IT_LENGTH characters or more. Flags paragraphs where the English
translation is suspiciously short relative to the source — a strong
indicator of truncated translation. The thresholds are scaled by the
source language declared at Step 1c (EXPECTED_RATIO), and on a source
declared English the ratio cannot rule and says NOT APPLICABLE — never
PASS (branch 12 slice 12c, registers H2 and H4).

Also enforces the per-batch translation cap. The skill's Step 4
mandates ≤35 paragraphs per batch with this script run between
batches; bulk translation of more than 35 paragraphs in one go has
been the recurring "operator deviates from skill when task feels
laborious" failure mode. The state file ``<workdir>/.validate-state.json``
tracks which paragraphs have already been validated, and a hash of the
English each was validated with; on each invocation, the paragraphs newly
translated, or rewritten, since the last validation are checked against the
per-batch cap. To override (e.g., bulk re-validation after a regex fix that
touches all paragraphs), pass ``--accept-large-batch``. A notes file other
than paragraphs.json (a footnotes capture) keeps its own count in the same
state file. ``--reset`` empties the count and records that it did. A
tracked deletion's English is checked against ``deleted_text``.

And it refuses a Step 3b scaffold placeholder (``<<TRANSLATE: …>>``) still
in any paragraph's ``en``, or in an ``en_segments`` entry of a paragraph that
has ``en``: apply writes whatever it finds, so a placeholder left in place
ships as literal text. A paragraph not yet translated keeps its scaffold —
apply skips it, and a later batch fills it.

And it names, by idx, every paragraph whose source separates two pieces of
text with a tab (extraction's ``tabs_between``) while its ``en`` authors
fewer tabs between its own text, so apply would deliver pieces glued (step 18,
sub-steps 18.5 and 18.7) - an ``en`` whose only tab sits at one end included -
but not a table-of-contents entry (extraction's ``toc_ends``) whose ``en`` keeps
its first and last text, whose tabs apply places itself. A warning only: it
moves no exit code. A paragraphs.json extracted before those keys existed
carries none and is never warned.

Usage:
    python validate_translations.py <paragraphs.json> [--accept-large-batch]
    python validate_translations.py <paragraphs.json> --reset

Exit codes:
    0 — PASS (all ratios acceptable)
    1 — WARN (some paragraphs flagged but none critical)
    2 — BLOCK (critically short translations, per-batch cap exceeded, a
        scaffold placeholder left in place, OR an unreadable state file)
"""
import os
import re
import sys
import json
import datetime
import hashlib
import unicodedata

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


# NO .pyc INSIDE A SHIPPED TREE (register I-18's family). This script imports its sibling by the route
# Python gives every script - its own folder first on sys.path - so the guard precedes the import here too.
sys.dont_write_bytecode = True
try:
    from source_language_markers import TARGET_LANGUAGE, declared_target, read_declared_language  # noqa: E402
except (ImportError, SyntaxError) as _exc:  # deleted, or cut short: a broken install, SKILL.md rule 6
    _sibling_integrity_exit('source_language_markers.py', _exc)

# Thresholds
WARN_RATIO = 0.6       # EN/source ratio below this triggers a warning
BLOCK_RATIO = 0.3      # EN/source ratio below this blocks application
# Only check paragraphs whose source text is at least this long. It was 150, which
# left 758 of 1,291 translated paragraphs in the 13 recorded runs unexamined —
# exactly the clause headings, defined terms and labels where a lost word is
# hardest to see (register H4). At 20 the check examines 1,119 of them; under
# 20 characters are numbers and labels, where a ratio is noise.
MIN_IT_LENGTH = 20
# The English a source language USUALLY produces, per source character: both
# thresholds are multiplied by it. Measured over the recorded runs, the median
# EN/source ratio is 0.94-1.33 for every alphabetic source and 2.6-3.2 for
# Japanese, whose characters each carry more — so at an unscaled 0.6 a Japanese
# paragraph had to lose 80% of its English to warn. Chinese is written the same
# way. Any language not listed is 1.0.
EXPECTED_RATIO = {'japanese': 2.0, 'chinese': 2.0}
# PHASE 5, the other way round: the length a language USUALLY has per character of English. The alphabetic ones are
# 0.75-1.06 by the measurement above, so unscaled; Japanese is 0.31-0.38 by the same one, and Chinese, absent from the
# recorded runs, is taken a little shorter.
EXPECTED_RATIO_INTO = {'japanese': 0.35, 'chinese': 0.3}
BATCH_CAP = 35         # Hard cap on newly-translated paragraphs per call
PLACEHOLDER = "<<TRANSLATE:"   # Step 3b's scaffold marker; never allowed to reach apply

# Rev41: quoted-phrase retention thresholds.
# Single quotes (' ' / ' '): typically wrap project names, brand names,
# place designations that are preserved verbatim in legal translation.
# Threshold 2+ words catches "Wind Farm Foo", "Compañía Acme S.A.", etc.
# Double quotes (" " / " " / « » / „ ”): typically wrap defined terms (1–4 words,
# legitimately replaced by the English equivalent during translation) OR
# statute / treaty / long entity names (5+ words, usually preserved verbatim
# or kept parenthetically). Threshold 5+ words keeps short defined-term
# substitutions out of the warning stream.
QUOTE_SINGLE_MIN_WORDS = 2
QUOTE_DOUBLE_MIN_WORDS = 5
# Step 14.9.7: Japanese and Chinese put no space between words, so a span of
# theirs counted one word under every threshold. Each CJK letter counts this
# many words: over the recorded Japanese run's paragraphs of 10+ letters, one
# letter yields 0.614 English words at the median, 0.580 at the lower quartile.
# Chinese, absent from the recorded runs, takes the same figure, as in
# EXPECTED_RATIO. So 9 letters reach the double threshold, 4 the single.
CJK_WORDS_PER_LETTER = 0.6

# Quote-pair definitions used by the retention check. Each entry is
# (opener, closer). For ASCII single/double quotes opener == closer; the
# regex uses non-greedy matching scoped by character-class exclusion to
# pick out the shortest enclosed text.
_QUOTE_PAIRS_SINGLE = [
    ("'", "'"),                # ASCII apostrophe (U+0027)
    ('‘', '’'),      # ' ' typographic single
]
_QUOTE_PAIRS_DOUBLE = [
    ('"', '"'),                # ASCII double (U+0022)
    ('“', '”'),      # " " typographic double
    ('«', '»'),      # « » guillemets
    # Step 14.5: the low opening quote, closed by ” (Polish, Hungarian, Dutch)
    # or by “ (German) — the two closers in one string; see _quoted_spans.
    ('„', '”“'),
    # Step 14.9.7: the Japanese and Chinese corner bracket, counted in words by
    # _span_words. Finnish's own marks are read only where Finnish is declared:
    # see _quote_pairs. Not read: the white corner bracket 『…』 and the Chinese
    # title mark 《…》, each a work's title in a contract — translated by design.
    ('「', '」'),
]
# Step 14.9.7: Finnish writes ”…” and ’…’, one mark on both sides — the only
# two styles in Finnish published law (114 and 145 spans in three EU acts). A
# mark opens only where no letter precedes it and closes only where none
# follows, as the ASCII apostrophe (G1), so the apostrophe inside vaa’an never
# pairs; and a ”…” span never holds “ or „, so “A” … “B” reads no span from
# A's closer to B's. Read only where Finnish is declared.
_FINNISH_PAIRS_SINGLE = [('’', '’')]
_FINNISH_PAIRS_DOUBLE = [('”', '”')]


def _quote_pairs(language=None):
    """(single, double) — the quote pairs read for a paragraph in `language`."""
    if language == 'finnish':
        return (_QUOTE_PAIRS_SINGLE + _FINNISH_PAIRS_SINGLE,
                _QUOTE_PAIRS_DOUBLE + _FINNISH_PAIRS_DOUBLE)
    return _QUOTE_PAIRS_SINGLE, _QUOTE_PAIRS_DOUBLE

# Step 14.3, register G1: a straight apostrophe AFTER a letter never opens a
# quotation, and one BEFORE a letter never closes one. So an elision or a
# contraction (dell'articolo, l'Acquirente, don't) is never a quote mark and may
# sit inside one, and a plural possessive (the Parties' rights) may close a
# quotation but never open one. Pairing two elisions declared the text between
# them a missing quoted phrase on most long Italian, French, Spanish or Catalan
# paragraphs. A digit is not a letter: l'80% may close a quotation, not open one.
_LETTER = r'[^\W\d_]'
_APOSTROPHE_OPEN = r'(?<!' + _LETTER + r")'"
_APOSTROPHE_CLOSE = r"'(?!" + _LETTER + r')'
_APOSTROPHE_INNER = r"(?:[^']|'(?=" + _LETTER + r'))'

# Step 14.3, register G7, and 14.5 for every language: two shapes in which a
# quoted span is TRANSLATED by design, so its absence from the English is no
# sign of loss. A defined term in its marker — `(il "X")`, `(di seguito, il
# "X")`, `(the "X")`, `(zwana dalej "X")`: the parenthesis, a lead-in or an
# article or both, the span, and the parenthesis closing straight after it, a
# German or Dutch participle allowed between — `(nachfolgend "X" genannt)`. A
# lead-in must BEGIN with a marker phrase or adverb (di seguito, hereinafter,
# ci-après, en adelante, hierna, zwana dalej…) and marks the term on its own,
# four of these languages having no article; the generic words after it (to,
# as, defined…) may not begin one, or a cross-reference — (as defined in the
# "X") — would pass for a marker. A bare ("X") is no marker: a quoted name in
# brackets takes that shape too. And a title straight after a title word —
# `recante "X"`, `entitled "X"`, `intitulé « X »` — or, in Hungarian, straight
# before one: `"X" című`. The NAMING verbs (denominato, named, dénommé,
# genannt, zwany, nevű…) are deliberately not title words: they introduce the
# names this check exists to keep. One list of lead-ins and title words for
# every language; an article alone follows the declared language, see
# _ARTICLES. Measured on the recorded runs: the Italian and English
# shapes, Dutch hierna, Polish zwana dalej, Norwegian heretter; from the
# lexicons: ci-après, ci-dessous, nachstehend, hieronder. Step 14.9.7 read
# every word in its own language's text of three EU acts (register G7 says
# which were found there, and in what shape) and added the two lead-ins those
# acts write that these lists lacked: in prosieguo, and cada una.
# Step 14.9.7: a formula may also follow the first lead-in — Spanish (cada una
# denominada en lo sucesivo «X») — and a marker may stand outside a bracket,
# set off by a comma, as every Finnish marker in those acts does: X, jäljempänä
# ’Y’, — a formula, never an adverb, opening it, and the span closing it before
# punctuation or the paragraph's end. See _MARKER_COMMA.
_MARKER_ADVERBS = (
    'congiuntamente', 'collettivamente', 'singolarmente', 'rispettivamente',
    'ciascuna', 'ciascuno', 'entrambe', 'entrambi', 'insieme', 'together',
    'jointly', 'collectively', 'individually', 'respectively', 'each',
    # 14.5: French, Spanish, Portuguese, German, Dutch, Polish, Hungarian,
    # Finnish and Norwegian.
    'ensemble', 'conjointement', 'collectivement', 'individuellement',
    'chacune?', 'conjuntamente', 'colectivamente', 'coletivamente',
    'individualmente', 'gemeinsam', 'zusammen', 'einzeln', 'jeweils',
    'gezamenlijk', 'tezamen', 'afzonderlijk', 'ieder', 'elk', 'łącznie',
    'odpowiednio', 'każd[aey]', 'együttesen', 'külön-külön', 'egyenként',
    'yhdessä', 'erikseen', 'kumpikin', 'samlet',
    # 14.9.7: Spanish published law.
    r'cada\s+un[oa]',
)
_MARKER_FORMULAS = (
    r'di\s+seguito', r'in\s+seguito', r'nel\s+seguito',
    r"d['’]ora\s+in\s+(?:avanti|poi|innanzi)", 'hereinafter', 'hereafter',
    'breviter',
    # 14.5
    'ci-après', 'ci-dessous', r'en\s+adelante', r'en\s+lo\s+sucesivo',
    'doravante', r'a\s+seguir', 'adiante', 'nachfolgend', 'nachstehend',
    r'im\s+Folgenden', r'im\s+Weiteren', 'hierna', 'hieronder',
    r'zwan\w*\s+dalej', 'dalej', r'(?:a\s+)?továbbiakban',
    'jäljempänä', 'heretter',
    # 14.9.7: Italian published law.
    r'in\s+prosieguo',
)
_MARKER_LEADIN_START = _MARKER_FORMULAS + _MARKER_ADVERBS
_MARKER_LEADIN_MORE = (
    'anche', 'denominato', 'denominata', 'denominati', 'denominate', 'definito',
    'definita', 'definiti', 'definite', 'indicato', 'indicata', 'indicati',
    'indicate', 'referred', 'to', 'as', 'also', 'called', 'defined',
    # 14.5
    r'd[ée]nomm[ée]e?s?', r'd[ée]sign[ée]e?s?', r'appel[ée]e?s?', 'par',
    r'denominad[oa]s?', r'designad[oa]s?', r'llamad[oa]s?', 'como',
    'simplesmente', 'abreviadamente', 'por', 'genannt', 'bezeichnet', 'kurz',
    'auch', 'als', r'te\s+noemen', 'genoemd', 'ook',
    r'zwan\w*', 'dalej', 'także', 'również', 'myös', 'kalt',
    'benevnt',
) + _MARKER_ADVERBS + _MARKER_FORMULAS
# The definite and indefinite articles of each language that has them. After a
# lead-in any of them may stand, the lead-in having marked the term. Alone in
# the bracket, only the DECLARED language's count, with English `the`: one
# language's article is another's preposition — Dutch `de` is Spanish "of",
# Hungarian `a` is Italian "to" — and `(de "X")` is a reference, not a marker.
# With no language declared, 14.3's Italian and English set.
_ARTICLES = {
    'english': ('the', 'an?'),
    'italian': ('il', 'lo', 'la', 'i', 'gli', 'le', 'uno?', 'una', "l['’]", "un['’]"),
    'french': ('le', 'la', 'les', 'une?', "l['’]"),
    'spanish': ('el', 'la', 'los', 'las', 'una?'),
    'portuguese': ('o', 'a', 'os', 'as', 'um', 'uma'),
    'german': ('der', 'die', 'das', 'den', 'dem', 'eine?'),
    'dutch': ('de', 'het', 'een'),
    'hungarian': ('az?', 'egy'),
}
_UNDECLARED_ARTICLES = ('the', 'il', 'lo', 'la', 'i', 'gli', 'le', "l['’]")


def _article(words):
    """One article from words, then a space — or, an elided one, straight on."""
    elided = [w for w in words if w.endswith("['’]")]
    plain = [w for w in words if w not in elided]
    return (r'(?:(?:' + '|'.join(plain) + r')\s+'
            + (r'|(?:' + '|'.join(elided) + r')\s*' if elided else '') + ')')


def _article_only(words):
    return re.compile(r'\(\s*' + _article(words) + r'\Z', re.IGNORECASE)


_MARKER_ARTICLE = _article(sorted({w for ws in _ARTICLES.values() for w in ws}))
_MARKER_BEFORE = re.compile(
    r'\(\s*(?:' + '|'.join(_MARKER_LEADIN_START) + r')\b(?:[\s,:]+(?:'
    + '|'.join(_MARKER_LEADIN_MORE) + r')\b)*[\s,:]*' + _MARKER_ARTICLE + r'?\Z',
    re.IGNORECASE)
_ARTICLE_ONLY = {lang: _article_only(ws + ('the',)) for lang, ws in _ARTICLES.items()}
_ARTICLE_ONLY[None] = _article_only(_UNDECLARED_ARTICLES)
_THE_ONLY = _article_only(('the',))   # a declared language with no article
_MARKER_AFTER = re.compile(r'\s*(?:(?:genannt|bezeichnet|genoemd)\s*)?\)',
                           re.IGNORECASE)
# Step 14.9.7: the comma-set marker, searched in the text just before the span.
_MARKER_COMMA = re.compile(
    r',\s*(?:' + '|'.join(_MARKER_FORMULAS) + r')\b(?:[\s,:]+(?:'
    + '|'.join(_MARKER_LEADIN_MORE) + r')\b)*[\s,:]*' + _MARKER_ARTICLE + r'?\Z',
    re.IGNORECASE)
# As in a bracket, a German or Dutch participle may close it: , hierna „X” genoemd,
_COMMA_AFTER = re.compile(r'\s*(?:(?:genannt|bezeichnet|genoemd)\s*)?(?:[,;.:)]|\Z)',
                          re.IGNORECASE)
_TITLE_BEFORE = re.compile(
    r'\b(?:recante|recanti|intitolat[oaie]|entitled|titled'
    # 14.5: French, Spanish, Portuguese, German, Dutch, Polish and Finnish.
    r'|intitul[ée]e?s?|titulad[oa]s?|intitulad[oa]s?|betitelt\w*'
    r'|(?:mit|unter)\s+dem\s+Titel|getiteld|(?:met|onder)\s+de\s+titel'
    r'|pod\s+tytułem|zatytułowan\w*|otsikolla|otsikoltaan)\s*[:,]?\s*\Z',
    re.IGNORECASE)
# Hungarian names a title AFTER it: `"X" című`, `"X" címmel` (14.5).
_TITLE_AFTER = re.compile(r'\s*(?:című|címmel)\b', re.IGNORECASE)


def _quoted_spans(text, opener, closer):
    """Yield the match of every <opener>…<closer> pair in text; group(1) is
    the content. The character-class-excluded inner pattern makes back-to-back
    quotations match independently. The ASCII apostrophe opens only where no
    letter precedes it and closes only where no letter follows it (G1), so an
    elision may sit INSIDE a span — 'Villa dell'Orto' is read whole — and
    never pairs with another."""
    if opener == closer == "'":
        pat = (_APOSTROPHE_OPEN + '(' + _APOSTROPHE_INNER + '+)'
               + _APOSTROPHE_CLOSE)
    elif (opener, closer) in _FINNISH_PAIRS_SINGLE + _FINNISH_PAIRS_DOUBLE:
        # Step 14.9.7: Finnish's own marks, the ASCII apostrophe's rule; an
        # apostrophe inside a word may sit inside ’…’, and ”…” holds no “ or „.
        inner = ("(?:[^’]|’(?=" + _LETTER + "))" if opener == '’'
                 else '[^' + re.escape('”“„') + ']')
        pat = ('(?<!' + _LETTER + ')' + re.escape(opener) + '(' + inner + '+)'
               + re.escape(closer) + '(?!' + _LETTER + ')')
    elif len(closer) > 1:
        # Step 14.5: an opener closed by any one of several marks — „ by ” or
        # by “ — none of them, nor the opener, inside the span.
        pat = (re.escape(opener) + r'([^' + re.escape(opener + closer)
               + r']+)[' + re.escape(closer) + r']')
    else:
        # Escape for regex; if opener == closer this is fine, the pattern
        # `<opener>([^<closer>]+)<closer>` matches the shortest enclosed text.
        # Step 14.5: a typographic span never runs across a low opening quote,
        # or in „A“ … „B” the German closer of A would open a phantom span
        # ending at B's closer.
        inner = closer + ('„' if opener == '“' else '')
        pat = (re.escape(opener) + r'([^' + re.escape(inner) + r']+)'
               + re.escape(closer))
    return re.finditer(pat, text)


def _quoted_span_count(s, language=None):
    """How many quoted spans of any style and length s holds, reading the
    quote pairs read for `language`."""
    single, double = _quote_pairs(language)
    return sum(1 for o, c in single + double for _ in _quoted_spans(s, o, c))


def _cjk_letters(s):
    """How many of s's letters are Chinese or Japanese — han, hiragana or
    katakana (Korean is not a supported language)."""
    return sum(1 for ch in s if ch.isalpha() and any(
        k in unicodedata.name(ch, '') for k in ('CJK', 'HIRAGANA', 'KATAKANA')))


def _span_words(s):
    """The words a quoted span counts against the thresholds: its words holding
    no CJK letter, plus CJK_WORDS_PER_LETTER for each CJK letter (14.9.7). A
    span holding no CJK letter counts exactly its words, as before."""
    words = cjk = 0
    for w in s.split():
        n = _cjk_letters(w)
        cjk += n
        words += not n
    return words + CJK_WORDS_PER_LETTER * cjk if cjk else words


def _long_span_count(s, language=None):
    """How many of s's quoted spans reach their style's threshold (14.9.7)."""
    single, double = _quote_pairs(language)
    return sum(1 for pairs, least in ((single, QUOTE_SINGLE_MIN_WORDS), (double, QUOTE_DOUBLE_MIN_WORDS))
               for o, c in pairs for m in _quoted_spans(s, o, c) if _span_words(m.group(1).strip()) >= least)


def _translated_by_design(text, m, language=None):
    """True where span m sits in a defined-term marker or beside a title word
    (G7) — see _MARKER_BEFORE, _ARTICLE_ONLY, _MARKER_COMMA, _TITLE_BEFORE and
    _TITLE_AFTER. A marker opens at the last parenthesis before the span, so the
    search starts there; a marker of an article alone reads the declared
    language's; a comma-set marker is searched in the 160 characters before."""
    k = text.rfind('(', 0, m.start())
    alone = _ARTICLE_ONLY.get(language, _THE_ONLY)
    return bool((k >= 0 and (_MARKER_BEFORE.match(text, k, m.start())
                             or alone.match(text, k, m.start()))
                 and _MARKER_AFTER.match(text, m.end()))
                or (_MARKER_COMMA.search(text, max(0, m.start() - 160), m.start())
                    and _COMMA_AFTER.match(text, m.end()))
                or _TITLE_BEFORE.search(text, 0, m.start())
                or _TITLE_AFTER.match(text, m.end()))


def _check_quoted_phrase_retention(p, language=None, target=TARGET_LANGUAGE):
    """Return list of (style, phrase) for source-quoted phrases that do
    NOT appear in the English translation.

    Rationale: in legal translation, quoted multi-word phrases are
    nearly always preserved verbatim — project names, brand names,
    place designations, statute names, treaty names. A quoted phrase
    in the source `text` that has no matching substring in `en` is a
    HIGH-suspicion missing-content defect (typical case: a quoted
    project name silently dropped from the English).

    Style-aware thresholds (see QUOTE_SINGLE_MIN_WORDS /
    QUOTE_DOUBLE_MIN_WORDS rationale above). Returns:
      [('single', phrase), ('double', phrase), ...]

    Skips paragraphs that are themselves a definition body — detected
    by the `… : significa / means / shall mean / has the meaning…`
    predicate immediately following the quoted term — to avoid warning
    on legitimate defined-term substitutions like
    `"Acuerdo" significa el contrato dated…` → `"Agreement" means the
    agreement dated…` where the source quoted term gets replaced.

    Step 14.3: an elision apostrophe is never a quote mark (G1), and a span in
    a defined-term marker or beside a title word is exempt (G7) — but ONLY while
    the English keeps at least as many quoted spans as the source. A term or a
    title dropped together with its quotes is a real loss, and it is checked
    exactly as before. Step 14.5: every supported language's markers and title
    words, and the low opening quote read; `language`, the one declared at
    Step 1c, decides which articles may make a marker on their own.

    Step 14.9.7: where Finnish is declared its own marks are read; a marker may
    be set off by a comma; Japanese and Chinese corner brackets are read, and a
    span counted in words by _span_words. A span holding a CJK letter is never
    verbatim in English — it is translated or romanised by design — so, like a
    marker, it is checked by the quote count alone, against the source's spans
    that reach their threshold: a CJK name dropped together with its quotes warns.

    Phase 5: the translation's own spans are counted with the marks of `target`,
    the language translated into, so Finnish ones are read there too.
    """
    text = (p.get('text') or '').strip()
    en = (p.get('en') or '').strip()
    if not text or not en:
        return []
    single, double = _quote_pairs(language)

    # Skip: paragraph is a textbook definition body. Heuristic — text
    # begins with a quoted term (any style) immediately followed by a
    # definitional predicate within the next ~8 chars.
    def_predicates = (
        'significa', 'shall mean', 'means', 'has the meaning',
        'indica', 'signifies', 'indicates', 'tiene el significado',
        'le sens',  # French
        'bedeutet',  # German
        'oznacza',  # Polish
    )
    head = text[:100].lower()
    if any(pred in head for pred in def_predicates):
        # Likely a definition entry — substitution is expected.
        # Run the check anyway for the *trailing* phrases (which may
        # be project/place names inside a definition) but skip the
        # leading quoted defined term.
        # Implementation: extract the leading quoted term and remove
        # it from the candidate set.
        # (`text` is stripped, so a leading span starts at 0.)
        leading_quoted = None
        for opener, closer in single + double:
            m = next(_quoted_spans(text, opener, closer), None)
            if m is not None and m.start() == 0:
                leading_quoted = m.group(1)
                break
    else:
        leading_quoted = None

    findings = []
    # G7's condition, counted once and only if needed. The English is counted
    # with the base pairs: Finnish's marks are the source's, and two typographic
    # apostrophes in English prose would read as a span (14.9.7). A CJK span is
    # held to the source's spans that reach their threshold, so a short term
    # rendered unquoted beside it does not count against a name kept in quotes.
    keeps_quotes = keeps_long = None
    for style, pairs, min_words in (
            ('single', single, QUOTE_SINGLE_MIN_WORDS),
            ('double', double, QUOTE_DOUBLE_MIN_WORDS)):
        for opener, closer in pairs:
            for m in _quoted_spans(text, opener, closer):
                phrase_stripped = m.group(1).strip()
                if leading_quoted is not None and phrase_stripped == leading_quoted:
                    continue
                if _span_words(phrase_stripped) < min_words:
                    continue
                if phrase_stripped in en:
                    continue
                cjk = _cjk_letters(phrase_stripped)
                if cjk or _translated_by_design(text, m, language):
                    if keeps_quotes is None:
                        en_spans = _quoted_span_count(en, target)
                        keeps_quotes = en_spans >= _quoted_span_count(text, language)
                        keeps_long = en_spans >= _long_span_count(text, language)
                    if keeps_long if cjk else keeps_quotes:
                        continue
                findings.append((style, phrase_stripped))
    return findings

def _toc_placed(ends, en):
    """Sub-step 18.5 (a): True where apply's table-of-contents rule will place the entry's two tabs itself - `en`
    starts with the source's first text and ends with its last, without overlap. `ends` is extraction's
    "toc_ends"; anything else is no table-of-contents entry. `en` is stripped as apply strips it: whitespace
    goes, but a tab or a newline at either end stays, so a trailing line break makes apply decline here too."""
    if not (isinstance(ends, list) and len(ends) == 2 and all(isinstance(s, str) for s in ends)):
        return False
    i, j = 0, len(en)
    while i < j and en[i].isspace() and en[i] not in '\t\n':
        i += 1
    while j > i and en[j - 1].isspace() and en[j - 1] not in '\t\n':
        j -= 1
    en_text = en[i:j]
    pre, post = ends[0].lstrip(), ends[1].rstrip()
    return (bool(pre) and en_text.startswith(pre) and en_text.endswith(post)
            and len(pre) < len(en_text) - len(post))


def _between_tabs(en):
    """Sub-step 18.7: how many tabs in `en` have non-blank text before and after them - extraction's
    "tabs_between", read on the English. A tab only at either end separates nothing, so it counts none."""
    filled = [i for i, s in enumerate(en.split('\t')) if s.strip()]
    return filled[-1] - filled[0] if len(filled) > 1 else 0


def _state_path(json_path):
    """State file lives next to paragraphs.json as
    ``.validate-state.json`` so it sits in the same workdir."""
    return os.path.join(os.path.dirname(os.path.abspath(json_path)),
                        '.validate-state.json')

BODY = 'paragraphs.json'


def _load_state(json_path):
    """(whole state, this notes file's part of it). paragraphs.json's part is the top level, which
    skill Step 11a audits; any other notes file's is its own entry under "other_files" - every one
    of them numbers from 0, so one shared list let a footnotes run mark body paragraphs as validated
    (register C34). A state that cannot be read raises ValueError: read as empty, it forgave every
    batch already validated, in silence (register C24)."""
    sp = _state_path(json_path)
    state = {}
    if os.path.isfile(sp):
        try:
            with open(sp, 'r', encoding='utf-8') as f:
                state = json.load(f)
        except OSError as e:
            raise ValueError(str(e))
        if not isinstance(state, dict):
            raise ValueError('not a JSON object')
    name = os.path.basename(json_path)
    part = state if name.lower() == BODY else state.setdefault('other_files', {}).setdefault(name, {})
    for s in (state, part):
        s.setdefault('validated_indices', [])
        s.setdefault('history', [])
    part.setdefault('en_hashes', {})
    return state, part


def _struck(p):
    """(source, English) of a paragraph's struck-through text. The source is `deleted_text`, or its `del`
    segments where it has any: `deleted_text` also holds text inserted and then deleted, whose English
    stands in a segment of its own. The English is `en_deleted`, or else the same segments' `en`."""
    segs, parts = ([s for s in (x if isinstance(x, list) else []) if isinstance(s, dict)]
                   for x in (p.get('en_segments'), p.get('tc_segments')))
    kind = 'del' if any(s.get('type') == 'del' for s in segs + parts) else 'ins_then_del'
    source = ''.join(s.get('text') or '' for s in parts if s.get('type') == 'del').strip()
    english = ''.join(s.get('en') or '' for s in segs if s.get('type') == kind).strip()
    return source or (p.get('deleted_text') or '').strip(), (p.get('en_deleted') or '').strip() or english


def _has_english(p):
    """Whether a paragraph with source text is translated: `en`, or, where its whole text is a tracked
    deletion, the English of the deleted text (register C32)."""
    if (p.get('text') or '').strip():
        return bool((p.get('en') or '').strip())
    return all(_struck(p))


def _english_hash(p):
    """A hash of every English text apply can deliver for this paragraph: validated, then rewritten, it
    no longer matches (register C31)."""
    segs = p.get('en_segments')
    texts = [p.get('en') or '', p.get('en_deleted') or ''] + [
        s.get('en') or '' for s in (segs if isinstance(segs, list) else []) if isinstance(s, dict)]
    return hashlib.sha256(json.dumps(texts, ensure_ascii=False).encode('utf-8', 'surrogatepass')).hexdigest()[:16]


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def reset(json_path):
    """Empty this notes file's count and keep its history, the reset recorded in it: skill Step 11a names it."""
    entry = {'timestamp': _now(), 'reset': True}
    try:
        state, part = _load_state(json_path)
        entry['cleared'] = len(part['validated_indices'])
    except ValueError as e:
        # The damaged file holds every notes file's part, so all of them start again.
        state = {'validated_indices': [], 'history': []}
        entry['cleared'] = f'the state file could not be read: {e}'
        part = state
        if os.path.basename(json_path).lower() != BODY:
            state['history'].append(dict(entry))
            part = state['other_files'] = {os.path.basename(json_path): {'history': []}}
            part = part[os.path.basename(json_path)]
    part['validated_indices'], part['en_hashes'] = [], {}
    part['history'].append(entry)
    _save_state(json_path, state)
    print(f"[validate_translations] RESET recorded in .validate-state.json ({entry['cleared']} cleared). Every\n"
          f"translated paragraph now counts as new: validate them again, {BATCH_CAP} at a time.")
    return 0

def _save_state(json_path, state):
    sp = _state_path(json_path)
    with open(sp, 'w', encoding='utf-8') as f:
        json.dump(state, f, indent=2)

def validate(json_path, accept_large_batch=False, final_pass=False):
    """Validate the notes; exit code 0, 1 (WARN) or 2 (BLOCK). `final_pass` is how apply calls it at
    skill Step 5: paragraphs no earlier run validated are then refused, never taken for one more batch."""
    with open(json_path, 'r', encoding='utf-8') as f:
        paras = json.load(f)

    # Per-batch cap enforcement. Compare the current set of translated
    # paragraphs against the state file's record of paragraphs already
    # validated. Anything new, or rewritten since, is "this batch".
    try:
        state, part = _load_state(json_path)
    except ValueError as e:
        print(
            "\n" + "=" * 60 + "\n"
            f"[validate_translations] SKILL GATE FIRED — INTENTIONAL BLOCK,\n"
            f"NOT A SCRIPT ERROR. The script is working as designed.\n"
            + "=" * 60 + "\n"
            f"[validate_translations] BLOCK — .validate-state.json cannot be read:\n"
            f"{e}\n"
            f"\n"
            f"It is the record of which paragraphs were validated. Run this script\n"
            f"once with --reset, which starts the record again and says so in it,\n"
            f"then validate every translated paragraph, at most {BATCH_CAP} at a time.\n"
            + "=" * 60 + "\n",
            file=sys.stderr,
        )
        return 2
    already_validated = set(part['validated_indices'])
    hashes = part['en_hashes']
    never_validated, rewritten, current = [], [], {}
    for p in paras:
        idx = p.get('idx')
        if idx is None or not _has_english(p):
            continue
        current[idx] = _english_hash(p)
        if idx not in already_validated:
            never_validated.append(idx)
        # An index a state from before the hashes holds has none: it is taken as it stands.
        elif hashes.get(str(idx), current[idx]) != current[idx]:
            rewritten.append(idx)
    newly_translated = never_validated + rewritten

    if len(newly_translated) > BATCH_CAP and not accept_large_batch:
        print(
            "\n" + "=" * 60 + "\n"
            f"[validate_translations] SKILL GATE FIRED — INTENTIONAL BLOCK,\n"
            f"NOT A SCRIPT ERROR. The script is working as designed.\n"
            + "=" * 60 + "\n"
            f"[validate_translations] BLOCK — per-batch cap exceeded.\n"
            f"\n"
            f"{len(newly_translated)} paragraphs translated since the\n"
            f"last validation ({len(rewritten)} of them rewritten after it);\n"
            f"the skill's hard cap is {BATCH_CAP} per\n"
            f"batch. It counts paragraphs with text whose `en` is new; an\n"
            f"empty entry does not count.\n"
            f"\n"
            f"Translation quality degrades with larger batches\n"
            f"because per-paragraph attention drops — this is exactly\n"
            f"the failure mode the skill is structured around.\n"
            f"\n"
            f"Re-author paragraphs.json so only ≤{BATCH_CAP} paragraphs\n"
            f"have new `en` fields beyond what's already validated, run\n"
            f"validate_translations again, then continue with the next\n"
            f"batch of ≤{BATCH_CAP}.\n"
            f"\n"
            f"To override (only when re-validating after a bulk fix that\n"
            f"touches every paragraph at once), pass --accept-large-batch.\n"
            f"Doing so leaves an audit-trail entry in .validate-state.json.\n"
            + "=" * 60 + "\n",
            file=sys.stderr,
        )
        return 2

    # C30: a scaffold placeholder left in `en` or in a segment. Step 3b's
    # coalesce_fragmented_tcs.py writes `<<TRANSLATE: …>>` for the translator to
    # replace, and apply writes whatever it finds, so one left in place ships
    # as literal text. Every paragraph, whatever its source text; the state is
    # left unwritten so the re-run re-validates the same indices.
    #
    # A SEGMENT COUNTS ONLY ONCE ITS PARAGRAPH HAS `en`. Step 3b scaffolds
    # BEFORE translation and this script runs after every batch, so a paragraph
    # due in a later batch legitimately still carries its placeholders — and
    # apply skips a paragraph with no `en`, so none of its segments can reach
    # the document. Refusing it would block the first batch's validation.
    placeholders = []
    for p in paras:
        if not isinstance(p, dict):
            continue
        where = []
        if PLACEHOLDER in (p.get('en') or ''):
            where.append('en')
        segs = p.get('en_segments') if (p.get('en') or '').strip() else None
        for k, s in enumerate(segs if isinstance(segs, list) else []):
            if isinstance(s, dict) and PLACEHOLDER in (s.get('en') or ''):
                where.append(f'en_segments[{k}]')
        if where:
            placeholders.append((p.get('idx', '?'), where))
    if placeholders:
        print(
            "\n" + "=" * 60 + "\n"
            f"[validate_translations] SKILL GATE FIRED — INTENTIONAL BLOCK,\n"
            f"NOT A SCRIPT ERROR. The script is working as designed.\n"
            + "=" * 60 + "\n"
            f"[validate_translations] BLOCK — a `{PLACEHOLDER}…>>` placeholder\n"
            f"is still in paragraphs.json.\n"
            f"\n"
            f"Step 3b's scaffold writes these for you to replace with the final\n"
            f"English. Apply writes whatever it finds, so one left in place ships\n"
            f"into the document as literal text. {len(placeholders)} paragraph(s):\n"
            + "".join(f"  idx {i}: {', '.join(w)}\n" for i, w in placeholders)
            + f"\n"
            f"Replace each one as Step 4 describes, then run\n"
            f"validate_translations again.\n"
            + "=" * 60 + "\n",
            file=sys.stderr,
        )
        return 2

    # 12c: the thresholds follow the language declared at Step 1c. A source
    # declared English is the target itself, so the ratio measures nothing and
    # cannot rule (H2) — it says so rather than PASS; the batch cap, the
    # placeholder refusal and the quoted-phrase check above still run.
    language, lang_state, lang_why = read_declared_language(json_path)
    declared = lang_state in ('supported', 'unsupported')
    # PHASE 5: out of English the ratio rules again, by the language translated into.
    target = declared_target(json_path)
    ratio_applies = not (declared and language == target)
    scale = EXPECTED_RATIO.get(language, 1.0) if declared else 1.0
    if target != TARGET_LANGUAGE:
        scale = EXPECTED_RATIO_INTO.get(target, 1.0)
    kept_english = []
    warn_at, block_at = WARN_RATIO * scale, BLOCK_RATIO * scale

    warnings = []
    blocks = []
    missing = []
    quoted_phrase_warnings = []  # rev41: quoted-phrase retention
    unauthored_tabs = []  # sub-step 18.5 (a): a warning by idx, never an exit code
    total = 0
    translated = 0

    def check_ratio(p, source, english, what=''):
        """The length ratio of one English text against its source, filed as a block, a warning or neither."""
        if len(source) < MIN_IT_LENGTH or not ratio_applies:
            return
        ratio = len(english) / len(source)
        if ratio < warn_at:
            (blocks if ratio < block_at else warnings).append({
                'idx': f"{p.get('idx', '?')}{what}",
                'ratio': ratio,
                'it_len': len(source),
                'en_len': len(english),
                'it_preview': source[:100],
                'en_preview': english[:100],
            })

    for p in paras:
        it_text = (p.get('text') or '').strip()
        en_text = (p.get('en') or '').strip()

        # C32: struck-through text has an English of its own, and a paragraph that is all deletion has no other.
        it_deleted, en_deleted = _struck(p)
        if it_deleted and en_deleted and en_deleted != it_deleted:
            check_ratio(p, it_deleted, en_deleted, ' (deleted text)')
        if not it_text:
            if it_deleted:
                total += 1
                if en_deleted:
                    translated += 1
                else:
                    missing.append(p.get('idx', '?'))
            continue

        total += 1

        if not en_text:
            missing.append(p.get('idx', '?'))
            continue

        translated += 1

        if it_text == en_text:
            if target != TARGET_LANGUAGE and len(re.findall(r'\b[a-z]{2,}\b', en_text)) >= 2:
                kept_english.append(p.get('idx', '?'))
            continue

        # SUB-STEP 18.5 (a), WIDENED AT 18.7: the source separates pieces of text with tabs (extraction's
        # "tabs_between") and `en` authors fewer tabs between its own text, so apply delivers pieces glued - unless
        # the paragraph is a table-of-contents entry ("toc_ends") whose English keeps both ends, where apply's step-6
        # rule places the two tabs itself: its test, the first text's leading and the last text's trailing
        # whitespace trimmed. A tab only at either end of `en` separates nothing, so it counts none. A notes file
        # extracted before the keys existed carries none, so it is never warned here.
        n_tabs = p.get('tabs_between')
        if (isinstance(n_tabs, int) and not isinstance(n_tabs, bool) and n_tabs > 0
                and _between_tabs(p.get('en') or '') < n_tabs
                and not _toc_placed(p.get('toc_ends'), p.get('en') or '')):
            unauthored_tabs.append((p.get('idx', '?'), n_tabs, _between_tabs(p.get('en') or '')))

        # rev41: quoted-phrase retention check. Catches missing-content
        # defects where source quoted phrases (project names, place
        # names, statute names) silently fail to appear in the English.
        # See `_check_quoted_phrase_retention` docstring for thresholds
        # and definition-paragraph skipping.
        qp_missing = _check_quoted_phrase_retention(p, language if declared else None, target)
        if qp_missing:
            quoted_phrase_warnings.append({
                'idx': p.get('idx', '?'),
                'phrases': qp_missing,
                'it_preview': it_text[:120],
                'en_preview': en_text[:120],
            })

        check_ratio(p, it_text, en_text)

    # Report
    print(f"\nTranslation Validation: {json_path}")
    print("=" * 60)
    print(f"  Total non-empty paragraphs: {total}")
    print(f"  Translated: {translated}")
    print(f"  Missing translation: {len(missing)}")
    if not ratio_applies:
        print(f"  NOT APPLICABLE — the character-ratio check cannot rule: {lang_why}.")
    elif declared:
        print(f"  Ratio check: source language {language}, declared at Step 1c; WARN below {warn_at:.2f}, BLOCK below "
              f"{block_at:.2f}, on paragraphs of {MIN_IT_LENGTH}+ characters")
    else:
        print(f"  Ratio check: {lang_why} — checked against the unscaled thresholds "
              f"(WARN below {warn_at:.2f}, BLOCK below {block_at:.2f}), on paragraphs of "
              f"{MIN_IT_LENGTH}+ characters")

    if missing:
        print(f"\n  MISSING (no 'en' field):")
        for idx in missing[:20]:
            print(f"    -> idx {idx}")
        if len(missing) > 20:
            print(f"    ... and {len(missing) - 20} more")

    if blocks:
        print(f"\n  BLOCK — Critically short translations (ratio < {block_at:.2f}):")
        print(f"  These are almost certainly truncated. Re-translate before proceeding.\n")
        for b in blocks:
            print(f"    idx {b['idx']}: ratio={b['ratio']:.2f} "
                  f"(source={b['it_len']} chars, EN={b['en_len']} chars)")
            print(f"      source: {b['it_preview']}...")
            print(f"      EN: {b['en_preview']}...")
            print()

    if warnings:
        print(f"\n  WARN — Possibly incomplete translations (ratio < {warn_at:.2f}):")
        print(f"  Review these paragraphs — they may be truncated.\n")
        for w in warnings:
            print(f"    idx {w['idx']}: ratio={w['ratio']:.2f} "
                  f"(source={w['it_len']} chars, EN={w['en_len']} chars)")
            print(f"      source: {w['it_preview']}...")
            print(f"      EN: {w['en_preview']}...")
            print()

    if quoted_phrase_warnings:
        print(f"\n  WARN — Quoted source phrases NOT found in en (rev41):")
        print(f"  These are likely project / place / statute names that")
        print(f"  should be preserved verbatim or with a parenthetical")
        print(f"  retention. Review each finding — silent omission of a")
        print(f"  quoted multi-word phrase is a known missing-content")
        print(f"  defect class. (single-quote threshold ≥{QUOTE_SINGLE_MIN_WORDS} words; "
              f"double-quote threshold ≥{QUOTE_DOUBLE_MIN_WORDS} words.)\n")
        if any(_cjk_letters(phrase) for w in quoted_phrase_warnings for _s, phrase in w['phrases']):
            print("  A Japanese or Chinese phrase is never verbatim in English: it is listed")
            print("  because the English holds fewer quoted phrases than the source. Check that")
            print("  each name or term was translated, not dropped.\n")
        for w in quoted_phrase_warnings:
            print(f"    idx {w['idx']}:")
            for style, phrase in w['phrases']:
                quote_label = 'single' if style == 'single' else 'double/guillemet'
                print(f"      missing ({quote_label}): {phrase!r}")
            print(f"      source: {w['it_preview']}...")
            print(f"      EN: {w['en_preview']}...")
            print()

    if kept_english:
        print(f"\n  WARN — LEFT AS THE ENGLISH SOURCE: {len(kept_english)} paragraph(s) whose `en` is the source word "
              f"for word, in a translation into {target}: idx {', '.join(map(str, kept_english[:20]))}"
              + (f" (+{len(kept_english) - 20} more)" if len(kept_english) > 20 else ''))
        print("  A name or an address may stand as it is; anything else still has to be translated.")

    if unauthored_tabs:
        print(f"\n  WARN — a tab in the source that `en` does not author (sub-steps 18.5 and 18.7):")
        print(f"  The source separates pieces of text with tabs; this `en` authors fewer between its own")
        print(f"  text, so pieces are delivered glued or out of column. Author each tab where it belongs, as")
        print(f"  skill Step 4 says.")
        print(f"  A warning only: it changes no exit code.\n")
        for idx, n, k in unauthored_tabs:
            print(f"    idx {idx}: {n} tab(s) between text in the source, {k or 'none'} in en")
        print()

    # Verdict
    print("=" * 60)
    if unauthored_tabs:
        print(f"  NOTE: {len(unauthored_tabs)} paragraph(s) with a source tab `en` does not author "
              f"(listed above) - a warning, never a block.")
    if blocks:
        print(f"  *** BLOCK: {len(blocks)} critically short translations. "
              f"Do NOT apply until re-translated. ***")
        # Don't update state on a hard block — operator must fix and
        # re-run, and the re-run should re-validate the same indices.
        return 2

    # HARD RULE 3, A GATE SINCE PHASE 3's SUB-STEP 3.8 (register C5). At skill Step 5 every
    # unvalidated paragraph used to be read as this batch, so a document of 35 paragraphs or
    # fewer passed with no Step 4b run at all, and a longer one with its last batch unchecked;
    # only the Step 11a audit counted coverage, after the document was called ready. The state
    # is left unwritten: the repair is the per-batch run itself, not a second try at this one.
    if final_pass and newly_translated:
        def named(indices):
            more = f' (+{len(indices) - 20} more)' if len(indices) > 20 else ''
            return ', '.join(str(i) for i in indices[:20]) + more
        why = ''
        if never_validated:
            why += (f"{len(never_validated)} translated paragraph(s)\n"
                    f"were never validated at skill Step 4b: idx {named(never_validated)}\n")
        if rewritten:
            why += (f"the English of {len(rewritten)} paragraph(s)\n"
                    f"has changed since it was validated: idx {named(rewritten)}\n")
        print(
            "\n" + "=" * 60 + "\n"
            f"[validate_translations] SKILL GATE FIRED — INTENTIONAL BLOCK,\n"
            f"NOT A SCRIPT ERROR. The script is working as designed.\n"
            + "=" * 60 + "\n"
            f"[validate_translations] BLOCK — {why}"
            f"\n"
            f"Hard Rule 3: apply accepts only paragraphs a per-batch run has\n"
            f"validated. Run validate_translations.py on paragraphs.json as after\n"
            f"every batch, read its report, then re-run apply.\n"
            + "=" * 60 + "\n",
            file=sys.stderr,
        )
        return 2

    # Persist state: every paragraph in `newly_translated` is now
    # validated. Append a history entry for audit (also lets the
    # ``apply`` step gate later check that no single batch exceeded
    # the cap, even if ``--accept-large-batch`` was used).
    part['validated_indices'] = sorted(already_validated | set(newly_translated))
    hashes.update((str(i), h) for i, h in current.items())
    history_entry = {
        'timestamp': _now(),
        'count': len(newly_translated),
        'indices': newly_translated,
    }
    if rewritten:
        history_entry['rewritten'] = rewritten
    if accept_large_batch and len(newly_translated) > BATCH_CAP:
        history_entry['accept_large_batch'] = True
    part['history'].append(history_entry)
    _save_state(json_path, state)

    if warnings:
        print(f"  ** WARN: {len(warnings)} possibly incomplete translations. "
              f"Review before applying. **")
        return 1
    elif quoted_phrase_warnings:
        print(f"  ** WARN: {len(quoted_phrase_warnings)} paragraph(s) with "
              f"quoted source phrases not found in en (rev41 retention check). "
              f"Review before applying. **")
        return 1
    elif missing:
        print(f"  ** WARN: {len(missing)} paragraphs without translations. **")
        return 1
    elif kept_english:
        print(f"  ** WARN: {len(kept_english)} paragraph(s) left as the English source. Review before applying. **")
        return 1
    elif not ratio_applies:
        print(f"  NOT APPLICABLE: the character-ratio check could not rule on {translated} "
              f"translations — the source was declared English. Nothing else was flagged.")
    else:
        unscaled = ("" if declared else
                    " (unscaled: the Step 1c declaration cannot be read)" if lang_state == 'unreadable' else
                    " (unscaled: no source language declared at Step 1c)")
        print(f"  PASS{unscaled}: All {translated} translations have acceptable character ratios.")
        if newly_translated:
            print(f"  Batch state updated: {len(newly_translated)} new indices "
                  f"validated this call ({len(part['validated_indices'])} total).")
        return 0

if __name__ == '__main__':
    # C29: a character the console cannot show prints as an escape, never as a crash.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(errors='backslashreplace')
        except (AttributeError, ValueError):
            pass
    _check_self_integrity()
    import argparse
    parser = argparse.ArgumentParser(
        description='Validate translation completeness and enforce per-batch cap.')
    parser.add_argument('paragraphs_json',
                        help='Path to paragraphs.json')
    parser.add_argument('--accept-large-batch', action='store_true',
                        help=('Bypass the per-batch hard cap of 35 paragraphs. '
                              'Use only when re-validating after a bulk fix '
                              'that legitimately touches every paragraph at '
                              'once. Audit trail kept in .validate-state.json.'))
    parser.add_argument('--final-pass', action='store_true',
                        help=('How apply calls this at skill Step 5: refuse any translated '
                              'paragraph no per-batch run has validated.'))
    parser.add_argument('--reset', action='store_true',
                        help=('Empty the record of validated paragraphs for this notes file, keep its '
                              'history and record the reset there. Validates nothing.'))
    args = parser.parse_args()
    if args.reset:
        sys.exit(reset(args.paragraphs_json))
    sys.exit(validate(args.paragraphs_json,
                      accept_large_batch=args.accept_large_batch,
                      final_pass=args.final_pass))

# === SKILL FILE COMPLETE ===
