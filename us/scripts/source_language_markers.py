"""Per-language marker word lists for detecting untranslated source-language
remnants in translated output.

Used by `apply_translations_textmatch.py` and `quality_check.py`, which report
remnants, and by `repack_docx.py`, whose `remnant_verdict` call REFUSES delivery.

============================================================================
WHY THIS MODULE EXISTS
============================================================================

Earlier versions of the skill hard-coded an Italian word list (`della`, `allo`,
`alle`, `Committente`, `Appaltatore`, etc.) into both the apply script and the
quality check. When translating from any non-Italian language, the scanner
produced false positives against English fragments: `allo` matches "allocated",
`alle` matches "already", `della` matches "challenge", and so on. Meanwhile, a
Dutch, German, or Polish source-language remnant in the output would sail
through undetected because no marker list for those languages existed.

This module defines:

* `LANGUAGE_MARKERS` — a dict mapping each supported source language to a
  list of distinctive function words / legal terms that virtually never appear
  inside English words. All entries are matched with **whole-word** regex
  (`\bword\b`) to prevent substring false positives.

* `AUTO_DETECT_MARKERS` — a denser function-word list per language used for
  automatically guessing the source language from a block of source text.

* `WHITESPACE_OK_CONTEXTS` — fragments that legitimately contain what looks
  like a source-language word in English legal drafting (for example, proper
  nouns that happen to contain "della").

* Helper functions `scan_remnants()`, `bare_month_hits()` and `detect_language()`.

* `MONTH_MARKERS` — each Latin-script language's month names, appended to its
  list: blocking beside a number, a warning bare (register C2).

* `read_declared_language()` — the ONE reader of the source language the
  operator declared at Step 1c, `source_language.json` beside the notes —
  `resolve_source_language()`, the one policy every language-dependent check
  follows (an explicit language, else the declaration, else a guess that may
  never say CLEAN), and `not_supported()`, the line a check prints when it
  cannot rule. Run as a script, `--declare <language> <workdir>` writes the
  declaration; `--into <target>` beside it names the language an English
  document is translated INTO (phase 5), read back by `declared_target()`.

* `ENGLISH_MARKERS` — the same scan turned round: English left in a document
  translated out of English. Read only where that direction was declared.

============================================================================
DESIGN PRINCIPLES FOR MARKERS
============================================================================

Each list is hand-curated to minimize false positives against English:

* **Latin-script languages**: entries are at least four characters long and
  chosen to have no common English substring hits (so `il`, `la`, `de`, `het`,
  `een`, `und`, `una`, etc. are deliberately excluded — they would false-match
  against English words like "Illinois", "laundry", "detail", "etcetera").

* **Distinctive legal vocabulary**: party-role words (Dutch `Partijen`, Italian
  `Committente`, French `lequel`, German `Vertragspartei`), common civil-law
  connectives (Dutch `hierbij`, Italian `ai sensi`, German `gemäß`, Spanish
  `conforme a`), and contract-header vocabulary (Dutch `Overeenkomst`, Italian
  `Contratto`, German `Vertrag`).

* **CJK languages**: character-based matching. Chinese uses ideograph
  sequences common in legal drafting (协议, 各方, 根据, 鉴于). Japanese uses
  contract-specific kanji combinations (契約, 当事者, 甲, 乙).

If a genuine remnant is missed, add to the relevant list. Never add entries
with fewer than four Latin characters; always prefer multi-word phrases.
"""
import json
import re
import os
import sys
from collections import namedtuple
from collections import Counter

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
            + "=" * 60 + "\n"
        )
        print(msg, file=sys.stderr)
        sys.exit(3)


_check_self_integrity()



# ──────────────────────────────────────────────────────────────────────
# LANGUAGE_MARKERS — distinctive source-language words / phrases that
# should never appear in translated output. Matched with \b word boundaries.
#
# These lists are scan-only (used to flag remnants in translated output).
# They are NOT the scheme for choosing English translations.
# ──────────────────────────────────────────────────────────────────────
LANGUAGE_MARKERS = {
    'italian': [
        r'\bdelle\b', r'\bdegli\b', r'\bdella\b', r'\bdello\b',
        r'\bnelle\b', r'\bnegli\b', r'\bnella\b', r'\bnello\b',
        r'\balla\b', r'\ballo\b', r'\balle\b', r'\bagli\b',
        r'\bsulla\b', r'\bsullo\b', r'\bsulle\b', r'\bsugli\b',
        r'\bai sensi\b', r'\bin conformità\b',
        r'\bpresente Contratto\b', r'\bpresente contratto\b',
        r'\bCommittente\b', r'\bAppaltatore\b', r'\bCorrispettivo\b',
        r'\bNormativa Applicabile\b',
        r'\bobbligazioni\b', r'\badempimento\b', r'\bsottoscrizione\b',
        r'\brappresentare\b', r'\bcomunicazioni con\b',
        r'\bcontestazioni\b', r'\bpredisposizione\b',
        r'\bnonché\b', r'\bladdove\b', r'\bqualora\b', r'\bpertanto\b',
        r'\baltresì\b', r'\bfermo restando\b', r'\bivi inclus',
    ],
    'dutch': [
        r'\bPartijen\b', r'\bOvereenkomst\b', r'\bhierbij\b', r'\bhierna\b',
        r'\boverkomstig\b', r'\bovereenkomstig\b',
        r'\bhetgeen\b', r'\bderhalve\b', r'\bonverminderd\b',
        r'\bverplichtingen\b', r'\bvertegenwoordigd\b',
        r'\bPlangebied\b', r'\bGrondeigenaren\b', r'\bWindpark\b',
        r'\bStuurgroep\b', r'\bProjectteam\b', r'\bgrondrechten\b',
        r'\bomgevingsvergunning\b', r'\bconcessieverlener\b',
        r'\bopzegging\b', r'\bontbinding\b', r'\bingebrekestelling\b',
        r'\bfaillissement\b', r'\bsurs[eé]ance\b',
        r'\buit hoofde van\b', r'\bvoor zover\b', r'\bten deze\b',
        r'\bte dezen\b', r'\bbestuurder\b', r'\bvennootschap\b',
        r'\bartikel [0-9]+\b',  # Dutch internal Article references
    ],
    'german': [
        r'\bgemäß\b', r'\bhinsichtlich\b', r'\bdergestalt\b',
        r'\bmithin\b', r'\bsofern\b', r'\bvorliegend\w*\b',
        r'\bVertragspartei\w*\b', r'\bverpflichtet sich\b',
        r'\bVertragsgegenstand\b', r'\bGeschäftsführer\w*\b',
        r'\bProkurist\w*\b', r'\bBevollmächtigt\w*\b',
        r'\bim Rahmen\b', r'\bgegenüber\b', r'\bdes Weiteren\b',
        r'\bAbschluss\b', r'\bUnternehmen\b', r'\bAusübung\b',
        r'\bVertragsschluss\b',
    ],
    'french': [
        r'\blequel\b', r'\blaquelle\b', r'\blesquels\b', r'\blesquelles\b',
        r'\bconformément\b', r'\btoutefois\b', r'\bnéanmoins\b',
        r'\baux termes\b', r'\ben vertu\b', r'\bledit\b', r'\bladite\b',
        r'\blesdits\b', r'\blesdites\b',
        r'\bdûment\b', r'\bhabilité\b', r'\bhabilitée\b',
        r'\bétant entendu\b', r'\bétant précisé\b',
        r'\bReprésentant Légal\b', r'\bSociété\b',
        r'\bconvention\b', r'\bchacune des parties\b',
    ],
    'spanish': [
        r'\bconforme a\b', r'\ben virtud de\b',
        r'\basimismo\b', r'\bno obstante\b',
        r'\bdicho\b', r'\bdicha\b', r'\bdichos\b', r'\bdichas\b',
        r'\bmediante\b', r'\baquél\b', r'\baquélla\b',
        r'\bla sociedad\b', r'\bel presente\b', r'\ba efectos de\b',
        r'\bConsejero Delegado\b', r'\bApoderado\b',
    ],
    'portuguese': [
        r'\bem virtude\b', r'\bconforme\b', r'\boutrossim\b',
        r'\bnos termos\b', r'\bmediante\b',
        r'\bo presente\b', r'\ba presente\b',
        r'\bPresidente do Conselho\b', r'\bAdministrador\w*\b',
        r'\bSociedade\b', r'\bfica acordado\b',
    ],
    'polish': [
        r'\bniniejszy\b', r'\bniniejsza\b', r'\bniniejszej\b', r'\bniniejszym\b',
        r'\boraz\b', r'\bzgodnie z\b', r'\bw szczególności\b',
        r'\bStrony\b', r'\bUmowa\b', r'\bSpółka\b',
        r'\bPrezes Zarządu\b', r'\bCzłonek Zarządu\b',
        r'\bPełnomocnik\b',
    ],
    'finnish': [
        r'\bettä\b', r'\bsekä\b', r'\bkuitenkin\b',
        r'\bsopimus\b', r'\bosapuolet\b', r'\btämän\b',
        r'\bToimitusjohtaja\b', r'\bHallituksen puheenjohtaja\b',
    ],
    'hungarian': [
        r'\bvalamint\b', r'\btovábbá\b', r'\billetve\b',
        r'\bszerint\b', r'\balapján\b', r'\bvonatkozóan\b',
        r'\bFelek\b', r'\bSzerződés\b', r'\ba jelen Szerződés\b',
        r'\bÜgyvezető\b', r'\bVezérigazgató\b',
    ],
    'chinese': [
        '协议', '各方', '甲方', '乙方', '本协议', '根据', '鉴于',
        '董事长', '法定代表人', '授权代表',
    ],
    'japanese': [
        '契約', '甲', '乙', '当事者', '本契約', '本書',
        '代表取締役', '取締役', '支配人',
        # romanised era names with a year digit. Catches the
        # "Reiwa 5" / "Heisei 29" / "Showa 64.1.7" defect class — era
        # references that once walked through every gate, because
        # the Japanese remnant list was CJK-only. Era + digit is
        # unambiguous: under the strict Gregorian-only rule
        # (references/general-legal.md and japanese-general-legal.md),
        # any era name followed by a year number in the English output
        # is a translation defect. The pattern deliberately requires
        # the digit so legitimate proper nouns ("Reiwa Corp.", "Mr.
        # Heisei Tanaka") are not false-positived.
        r'\b(Reiwa|Heisei|Showa|Taisho|Meiji)\s+\d',
    ],
}

# ──────────────────────────────────────────────────────────────────────
# MONTH NAMES — register C2, branch 12 slice 12b. No list above carried a
# month name, so a source-language date left in the English scanned CLEAN;
# one was caught only by a tokenisation accident. One marker per Latin-script
# language, appended to its list so every reader of LANGUAGE_MARKERS sees it.
#
# A month word ENGLISH SHARES (april, august, september, november, december)
# is no marker: measured over the 13 recorded English deliveries, those words
# were the ONLY month hits any list produced, and every one was English.
#
# BESIDE A NUMBER IT BLOCKS, BARE IT WARNS (Wouter, 2026-10-12): "15 settembre
# 2021" in the English is untranslated; "Via Settembre" may be a kept name — a
# street or a company named after a date. Every month name in the recorded
# originals stood beside a number. remnant_verdict makes a bare one advisory;
# quality_check prints it as a warning and does not count it. CJK stays out:
# its markers are advisory by policy (a kept name may stand in its own script).
# ──────────────────────────────────────────────────────────────────────
_ENGLISH_MONTHS = frozenset('january february march april may june july august september '
                            'october november december'.split())
_MONTH_WORDS = {
    'italian': 'gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre '
               'novembre dicembre',
    'dutch': 'januari februari maart april mei juni juli augustus september oktober november '
             'december',
    'german': 'januar jänner februar märz april mai juni juli august september oktober november '
              'dezember',
    'french': 'janvier février mars avril mai juin juillet août septembre octobre novembre '
              'décembre',
    'spanish': 'enero febrero marzo abril mayo junio julio agosto septiembre setiembre octubre '
               'noviembre diciembre',
    'portuguese': 'janeiro fevereiro março abril maio junho julho agosto setembro outubro '
                  'novembro dezembro',
    # the nominative, the genitive a date uses ("15 marca 2021") and the locative ("w marcu 2021")
    'polish': 'styczeń luty marzec kwiecień maj czerwiec lipiec sierpień wrzesień październik '
              'listopad grudzień stycznia lutego marca kwietnia maja czerwca lipca sierpnia '
              'września października listopada grudnia styczniu lutym marcu kwietniu maju czerwcu '
              'lipcu sierpniu wrześniu październiku listopadzie grudniu',
    # stems: a Finnish date inflects the month ("maaliskuuta", "maaliskuun")
    'finnish': 'tammikuu helmikuu maaliskuu huhtikuu toukokuu kesäkuu heinäkuu elokuu syyskuu '
               'lokakuu marraskuu joulukuu',
    # stems: Hungarian adds case endings ("márciusban", "márciusában")
    'hungarian': 'január február március április május június július augusztus szeptember '
                 'október november december',
}
_MONTH_STEMS = frozenset({'finnish', 'hungarian'})
MONTH_MARKERS = {
    lang: r'\b(?:' + '|'.join(w for w in words.split() if w not in _ENGLISH_MONTHS) + ')'
          + (r'\w*' if lang in _MONTH_STEMS else r'\b')
    for lang, words in _MONTH_WORDS.items()
}
for _lang, _pattern in MONTH_MARKERS.items():
    LANGUAGE_MARKERS[_lang].append(_pattern)
_MONTH_PATTERNS = frozenset(MONTH_MARKERS.values())
# A number before ("15 ", "15. ", "1er ", "1° ", "15 de ") or after (" 2021",
# " de 2021", " 15.") the month name: what makes it a date rather than a name.
_NUMBER_BEFORE = re.compile(r'\d(?:er|re)?[\s.,°ºª]*(?:de\s+)?$', re.IGNORECASE)
_NUMBER_AFTER = re.compile(r'^[\s.,]*(?:de\s+)?\d', re.IGNORECASE)
# repack reads a part with its tags stripped but its character references left as they are,
# so a non-breaking space may arrive as "&#160;": read as a space, never as a separator.
_CHAR_REF = re.compile(r'&(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z]+);')
BARE_MONTH_WHY = ('a month name with no number beside it: it may be a kept name, such as a '
                  'street or a company named after a date — read it')


def month_is_dated(text, start, end):
    """True when a number stands beside the month name text[start:end]."""
    before = _CHAR_REF.sub(' ', text[max(0, start - 24):start])
    after = _CHAR_REF.sub(' ', text[end:end + 24])
    return bool(_NUMBER_BEFORE.search(before[-12:]) or _NUMBER_AFTER.match(after[:12]))

# Fragments that legitimately contain what looks like a source-language word
# in properly translated English legal drafting. Scanner skips a match if
# any of these contexts surround it.
WHITESPACE_OK_CONTEXTS = [
    # Italian proper nouns / common transliterations that may remain in English
    'Banca d\'Italia', 'Cassa Depositi e Prestiti',
    'Contratto di Finanziamento',
    # Other defined-term proper nouns that might otherwise trip false positives
]

# ──────────────────────────────────────────────────────────────────────
# AUTO_DETECT_MARKERS — function-word lists used to guess the source
# language from a block of SOURCE text. Use more common (shorter) words here
# since we are scanning Dutch/Italian/etc. source text, not English output.
# ──────────────────────────────────────────────────────────────────────
AUTO_DETECT_MARKERS = {
    'italian': [
        r'\bdella\b', r'\bdelle\b', r'\bdegli\b', r'\bche\b', r'\be\b',
        r'\bnel\b', r'\bnei\b', r'\bper\b', r'\bsono\b', r'\bsulla\b',
        r'\bai sensi\b', r'\bdeve\b', r'\bogni\b', r'\bpresente\b',
    ],
    'dutch': [
        r'\bhet\b', r'\bde\b', r'\ben\b', r'\bvan\b', r'\bdat\b',
        r'\bzijn\b', r'\bdeze\b', r'\bomtrent\b', r'\bvoor\b',
        r'\bPartijen\b', r'\bOvereenkomst\b', r'\bhierna\b', r'\bhierbij\b',
    ],
    'german': [
        r'\bund\b', r'\bder\b', r'\bdie\b', r'\bdas\b', r'\bdes\b',
        r'\bdem\b', r'\bden\b', r'\bmit\b', r'\bim\b', r'\bzu\b',
        r'\bgemäß\b', r'\bVertrag\b', r'\bParteien\b',
    ],
    'french': [
        r'\bles\b', r'\bdes\b', r'\baux\b', r'\bdu\b', r'\bque\b',
        r'\bet\b', r'\bune\b', r'\bdans\b', r'\bpar\b',
        r'\bconformément\b', r'\blequel\b',
    ],
    'spanish': [
        r'\blos\b', r'\blas\b', r'\bde\b', r'\bdel\b', r'\bque\b',
        r'\by\b', r'\ben\b', r'\bpor\b', r'\bpara\b', r'\bcon\b',
        r'\bconforme\b', r'\bmediante\b',
    ],
    'portuguese': [
        r'\bos\b', r'\bas\b', r'\bdos\b', r'\bdas\b', r'\bque\b',
        r'\be\b', r'\bem\b', r'\bpor\b', r'\bpara\b',
        r'\bconforme\b', r'\bnos termos\b',
    ],
    'polish': [
        r'\bw\b', r'\bna\b', r'\bz\b', r'\bdo\b', r'\bże\b',
        r'\bi\b', r'\bsię\b', r'\boraz\b', r'\bniniejszy\b',
    ],
    'finnish': [
        r'\bettä\b', r'\bja\b', r'\bsekä\b', r'\btämän\b',
        r'\bosapuolet\b', r'\bsopimus\b',
    ],
    'hungarian': [
        r'\bés\b', r'\ba\b', r'\baz\b', r'\bhogy\b', r'\bvalamint\b',
        r'\bFelek\b', r'\bSzerződés\b',
    ],
    'chinese': ['的', '是', '本', '各方', '协议'],
    'japanese': ['の', 'は', 'に', 'を', '本', '契約'],
}

# ──────────────────────────────────────────────────────────────────────
# ENGLISH_MARKERS — phase 5: English LEFT in a document translated OUT of
# English. Read only where Step 1c declared that direction (declared_target);
# into English it is never asked, English being the text itself there.
#
# NO SINGLE COMMON WORD THAT A NAME OR A LOAN CARRIES. "of", "and", "with" and
# a capitalised "the X" stand inside kept names and loans in all eleven
# languages (a bank's name, "notice-and-action"), so only function words that
# make a SENTENCE English are here. Measured 2026-12-17: over the 31,229 source
# cells of the eleven languages' sub-lexicons one hit, and that cell's own
# English gloss; over the source text of ten recorded documents in eight
# languages, none; and it finds more than 9 in 10 English paragraphs of twelve
# words or more, and one in three of five to eleven. Read headings and short lines.
# ──────────────────────────────────────────────────────────────────────
ENGLISH_MARKERS = [
    r'\b(?-i:[Tt]he\s+[a-z])', r'\b(?:of|to|by|for|from|with|in|on|at|under|within)\s+(?:this|any|such|each)\b',
    r'\b(?:by|from|with|under|within|between)\s+the\b', r'\b(?:by|from|with)\s+an?\s+(?-i:[a-z])', r'\bits\s+(?-i:[a-z])',
    r'\bshall\b', r'\b(?:will|may|must)\s+(?:be|not|have)\b',
    r'\bhere(?:by|of|in|to|under|after|inafter|with)\b', r'\bthere(?:of|in|to|under|by|after|from)\b',
    r'\bwhere(?:as|by|in|of)\b', r'\bnotwithstanding\b', r'\bpursuant\s+to\b', r'\bprovided\s+that\b',
    r'\bin\s+accordance\s+with\b', r'\bwhich\b', r'\bwhether\b', r'\bwithout\b', r'\bthis\b', r'\bthose\b',
    r'\btheir\b', r'\bthey\b', r'\bwould\b', r'\bshould\b', r'\bha(?:s|ve)\s+been\b', r'\bmeans\b',
    r'\b(?:is|are)\s+(?:not|to|the)\b', r'\bto\s+be\b',
]
# English month names none of the nine lists above shares, so one in the output is English.
_ENGLISH_MONTH = (r'\b(?:' + '|'.join(sorted(_ENGLISH_MONTHS - {
    w for words in _MONTH_WORDS.values() for w in words.split()})) + r')\b')
ENGLISH_MARKERS.append(_ENGLISH_MONTH)
_MONTH_PATTERNS = _MONTH_PATTERNS | {_ENGLISH_MONTH}
# Loans the other languages write as they stand, each holding a marker.
_ENGLISH_LOAN_RE = re.compile(
    r'\bstate[- ]of[- ]the[- ]art\b|\b(?:over|behind|off|on|in|out[- ]of)[- ]the[- ](?:counter|meter|shelf|job|money)\b',
    re.IGNORECASE)


def _markers(language):
    """The marker list for `language`, or None. English has one for phase 5's direction alone, and every caller
    asks is_supported_language(language, target) before it scans."""
    language = language.lower()
    return ENGLISH_MARKERS if language == TARGET_LANGUAGE else LANGUAGE_MARKERS.get(language)


def _suppressed(text, start, end, language):
    """True where a hit stands in a context that is right as it is."""
    context = text[max(0, start - 30): end + 30]
    if any(ok in context for ok in WHITESPACE_OK_CONTEXTS):
        return True
    return language.lower() == TARGET_LANGUAGE and any(
        m.start() < end and start < m.end() for m in _ENGLISH_LOAN_RE.finditer(text, max(0, start - 30), end + 30))


def detect_language(source_text, default=None):
    """Guess the source language from a sample of source-language text.

    Returns the language key with the highest marker count, or `default` if
    no language scores above a small threshold (avoids false positives on
    short/empty inputs).
    """
    if not source_text:
        return default
    best_lang = default
    best_score = 0
    for lang, patterns in AUTO_DETECT_MARKERS.items():
        score = 0
        for pat in patterns:
            if isinstance(pat, str) and not pat.startswith(r'\b'):
                # Character-level match (CJK)
                score += source_text.count(pat)
            else:
                score += len(re.findall(pat, source_text, flags=re.IGNORECASE))
        if score > best_score:
            best_score = score
            best_lang = lang
    # Require at least a few hits to consider detection reliable.
    return best_lang if best_score >= 5 else default

def scan_remnants(text, source_language, bare_months=True):
    """Return a list of (marker_pattern, match_snippet) for every source-language
    marker found in `text`. `source_language` is one of the LANGUAGE_MARKERS keys
    (case-insensitive). Returns [] if language is unknown or has no markers.

    Matches inside any WHITESPACE_OK_CONTEXTS substring are suppressed.
    `bare_months=False` leaves out a month name with no number beside it — the
    hits bare_month_hits() returns — for a reader that warns on those apart.
    """
    if not source_language:
        return []
    patterns = _markers(source_language)
    if not patterns:
        return []
    hits = []
    for pat in patterns:
        if isinstance(pat, str) and not pat.startswith(r'\b'):
            # Character-level match for CJK
            for i, ch_group in enumerate(re.finditer(re.escape(pat), text)):
                start, end = ch_group.span()
                context = text[max(0, start - 30): end + 30]
                if any(ok in context for ok in WHITESPACE_OK_CONTEXTS):
                    continue
                hits.append((pat, context))
        else:
            for m in re.finditer(pat, text, flags=re.IGNORECASE):
                start, end = m.span()
                context = text[max(0, start - 30): end + 30]
                if _suppressed(text, start, end, source_language):
                    continue
                if (not bare_months and pat in _MONTH_PATTERNS
                        and not month_is_dated(text, start, end)):
                    continue
                hits.append((pat, context))
    return hits


def bare_month_hits(text, source_language):
    """(marker_pattern, match_snippet) for every month name in `text` with no
    number beside it — the hits scan_remnants(bare_months=False) leaves out."""
    language = (source_language or '').lower()
    pat = _ENGLISH_MONTH if language == TARGET_LANGUAGE else MONTH_MARKERS.get(language)
    if not pat:
        return []
    hits = []
    for m in re.finditer(pat, text, flags=re.IGNORECASE):
        start, end = m.span()
        context = text[max(0, start - 30): end + 30]
        if any(ok in context for ok in WHITESPACE_OK_CONTEXTS):
            continue
        if not month_is_dated(text, start, end):
            hits.append((pat, context))
    return hits

# ──────────────────────────────────────────────────────────────────────
# THE REMNANT VERDICT — which of scan_remnants' hits STOP a delivery and which
# only warn. repack_docx.py refuses on a BLOCKING hit (register C22, branch 11
# slice 2b, Wouter 2026-09-25); remnant_hits, below, drops the kept-name class
# for quality_check (register G13, step 14.6) and apply (sub-step 14.9.6).
# A hit is ADVISORY only for a class the scan cannot rule on:
#   * a CJK character marker — a kept name may stand in its own script;
#   * a marker in REMNANT_ADVISORY, each with its reason;
#   * a month name with no number beside it (MONTH NAMES above, BARE_MONTH_WHY);
#   * a hit whose own span lies inside a LEXICON_KEPT_NAMES name, each citing
#     the lexicon row that tells the operator to write it. Measured 2026-09-25:
#     of 30,718 lexicon rendering cells in each tree, these six held a marker,
#     and blocking them would refuse output the skill itself prescribes.
# Everything else BLOCKS — the era-name pattern included, being Latin text.
# tests/test_repack_scrub_and_block.py reads every lexicon rendering column in
# both trees and fails on a collision this file does not declare.
# ──────────────────────────────────────────────────────────────────────
REMNANT_ADVISORY = {
    r'\bconvention\b': 'an English word ("Aarhus Convention"): the one marker '
                       'of 189 that collides with English, measured on 13 '
                       'English deliveries',
    r'\bSociété\b': 'a company form that sits inside a kept registered name',
    r'\bSociedade\b': 'a company form that sits inside a kept registered name',
    r'\bSpółka\b': 'a company form that sits inside a kept registered name',
    r'\bUnternehmen\b': 'a company noun that sits inside a kept registered name',
    r'\bWindpark\b': 'the word Dutch wind project companies carry in their '
                     'registered names',
}

LEXICON_KEPT_NAMES = {
    'Agenzia delle Entrate': 'sub-lexicons/italian-taxes.md, the revenue agency row',
    'Società Italiana degli Autori ed Editori':
        'sub-lexicons/italian-ip-it-technology.md, the SIAE row',
    'Mercato Elettronico della Pubblica Amministrazione':
        'sub-lexicons/italian-public-procurement.md, the MEPA row',
    "Codice della Crisi d'Impresa e dell'Insolvenza":
        'sub-lexicons/italian-general-legal.md, the judicial liquidation row',
    'Codice delle Assicurazioni Private':
        'sub-lexicons/italian-transport-and-insurance.md, the motor '
        'third-party liability row',
    'dupla conforme': 'sub-lexicons/portuguese-litigation-settlement.md, '
                      '"dupla conforme (double concurrence)"',
    # French statutes the lexicon keeps by their French name, a date in each (C2's month markers).
    'Loi du 25 juin 2008': 'sub-lexicons/french-employment.md, the rupture conventionnelle row',
    'Loi du 6 juillet 1989': "sub-lexicons/french-real-estate.md, the bail d'habitation row",
    'Loi du 23 décembre 1986': 'sub-lexicons/french-real-estate.md, the bail professionnel row',
    'Loi du 10 juillet 1965': 'sub-lexicons/french-real-estate.md, the copropriété row',
}


def _kept_name_re(name):
    # Case folded (a heading may be in capitals), any whitespace between words
    # (a run boundary adds some), and either apostrophe (Word types the curly one).
    words = [re.escape(w).replace("'", "['’]") for w in name.split()]
    return re.compile(r'(?<!\w)' + r'\s+'.join(words) + r'(?!\w)', re.IGNORECASE)


_KEPT_NAME_RES = [(n, _kept_name_re(n)) for n in LEXICON_KEPT_NAMES]
# How remnant_verdict's reason for a kept name begins. remnant_hits drops that class by it
# (register G13), so the wording lives here once.
KEPT_NAME_WHY = 'inside the kept name'


def remnant_verdict(text, source_language):
    """(blocking, advisory) — scan_remnants' own hits, split. Blocking items are
    (marker, context); advisory items (marker, context, reason). The two lists
    hold exactly scan_remnants' hits between them: the same patterns, flags,
    order and WHITESPACE_OK_CONTEXTS suppression, re-read here with their spans
    so a kept name covers its OWN span and never a word beside it."""
    hits = _verdict_in_order(text, source_language)
    return ([(pat, context) for pat, context, why, _bare in hits if not why],
            [(pat, context, why) for pat, context, why, _bare in hits if why])


def remnant_hits(text, source_language, bare_months=True):
    """(hits, dropped) — scan_remnants(text, source_language, bare_months)'s hits
    less those inside a name the lexicon keeps in the source language, in their
    own order, and how many were dropped (register G13). The lexicons tell the
    operator to write those names untranslated, so a hit inside one is no
    remnant; every other class, bare months included, stays as scan_remnants
    reports it. Shared by quality_check (since step 14.6) and apply (since
    sub-step 14.9.6), whose own copies it replaced at 14.9.7: it reads the text
    once, and drops by (marker, context) exactly as those copies did."""
    hits = _verdict_in_order(text, source_language)
    kept = Counter((pat, context) for pat, context, why, _bare in hits
                   if why and why.startswith(KEPT_NAME_WHY + ' '))
    out, dropped = [], 0
    for pat, context, _why, bare in hits:
        if bare and not bare_months:
            continue
        if kept[(pat, context)]:
            kept[(pat, context)] -= 1
            dropped += 1
        else:
            out.append((pat, context))
    return out, dropped


def _verdict_in_order(text, source_language):
    """scan_remnants' hits in its own order, each (marker, context, why, bare):
    `why` None for a blocking hit, else remnant_verdict's advisory reason;
    `bare` where scan_remnants(bare_months=False) leaves the hit out."""
    if not source_language:
        return []
    patterns = _markers(source_language)
    if not patterns:
        return []
    kept = [(m.span(), n) for n, rx in _KEPT_NAME_RES for m in rx.finditer(text)]
    hits = []
    for pat in patterns:
        cjk = isinstance(pat, str) and not pat.startswith(r'\b')
        found = (re.finditer(re.escape(pat), text) if cjk
                 else re.finditer(pat, text, flags=re.IGNORECASE))
        for m in found:
            start, end = m.span()
            context = text[max(0, start - 30): end + 30]
            if _suppressed(text, start, end, source_language):
                continue
            bare = (not cjk and pat in _MONTH_PATTERNS
                    and not month_is_dated(text, start, end))
            if cjk:
                why = 'CJK characters: a kept name may stand in its own script'
            elif pat in REMNANT_ADVISORY:
                why = REMNANT_ADVISORY[pat]
            elif bare:
                why = BARE_MONTH_WHY
            else:
                why = next((f'{KEPT_NAME_WHY} "{n}" — {LEXICON_KEPT_NAMES[n]}'
                            for (s, e), n in kept if s <= start and end <= e), None)
            hits.append((pat, context, why, bare))
    return hits

SUPPORTED_LANGUAGES = sorted(LANGUAGE_MARKERS.keys())

def is_supported_language(language, target='english'):
    """Return True if ``language`` has a curated marker word-list.
    English has one only where ``target``, the language Step 1c declared the
    document is translated INTO, is another language (phase 5).
    callers should use this to detect "source language is not
    in the curated 11 supported list" so they can warn loudly rather
    than silently skip the remnant scan. The skill works on documents
    in any source language, but only the 11 listed have automatic
    untranslated-remnant detection."""
    if not language:
        return False
    if language.lower() == TARGET_LANGUAGE:
        return target != TARGET_LANGUAGE
    return language.lower() in LANGUAGE_MARKERS

# ──────────────────────────────────────────────────────────────────────
# THE DECLARED SOURCE LANGUAGE — branch 12 slice 12a (registers S1, S2, C9,
# H1 and C22's detection half). The operator declares the language ONCE, at
# Step 1c, and every language-dependent check reads it through
# read_declared_language and through nothing else. A detector's answer is a
# GUESS: measured over the 13 recorded runs every detector in the skill was
# wrong somewhere, and a wrong SPECIFIC language scans the wrong list and
# prints CLEAN — worse than no check, because the operator is told the
# document is clean. So a check that cannot rule says so, in one shared
# form, not_supported(), and never CLEAN or PASSED.
# ──────────────────────────────────────────────────────────────────────
DECLARATION_FILE = 'source_language.json'
TARGET_LANGUAGE = 'english'
# SUB-STEP 13.4 (registers H1 and H3): a source ALREADY IN ENGLISH is an input class with a mode of its own,
# not a translation in which every language check is inert. Declaring `english` at Step 1c OPENS it, and only
# that declaration does: recorded beside the language, read back by declared_mode(), never inferred from text.
MODE_KEY = 'mode'
VARIANT_CONVERSION = 'variant-conversion'
_LANGUAGE_NAME_RE = re.compile(r'^[a-z]+$')
# PHASE 5 (Wouter, 2026-12-15 and 2026-12-17): the language translated INTO, recorded beside the source where it is
# not English. ENGLISH IS NEVER WRITTEN DOWN, so a declaration into English keeps the bytes it always had and one
# written before phase 5 reads as English. Only out of English: another pair is refused at Step 1c, and nothing
# below this block reads the source language to decide what the target is, so a pair added later changes one test.
TARGET_KEY = 'target_language'
# Written without spaces between words: a space a script would add between two pieces is an error there.
UNSPACED_TARGETS = frozenset({'chinese', 'japanese'})


def _undeclared_why():
    return (f"no source language was declared at Step 1c ({DECLARATION_FILE} "
            "beside paragraphs.json)")


def language_state(language, origin='declared'):
    """('supported' | 'unsupported', why) for a language a check has been GIVEN —
    declared at Step 1c, or stated with an explicit --language. Never for a guess."""
    if language in LANGUAGE_MARKERS:
        return 'supported', f"{origin} ({language})"
    if language == TARGET_LANGUAGE:
        return 'unsupported', (f"the {origin} source language is English, the TARGET "
                               "language this skill translates into, so there is no "
                               "source-language text for it to find")
    return 'unsupported', (f"the {origin} source language, {language}, is not one of the "
                           f"{len(SUPPORTED_LANGUAGES)} this skill supports "
                           f"({', '.join(SUPPORTED_LANGUAGES)})")


def _declaration_path(notes):
    """`source_language.json` beside paragraphs.json, or None when no notes are named. A
    paragraphs.json path names its folder; anything else IS the folder, existing or not —
    never its parent, which would read another workdir's declaration."""
    if not notes:
        return None
    folder = (os.path.dirname(os.path.abspath(notes))
              if notes.lower().endswith('.json') and not os.path.isdir(notes) else notes)
    return os.path.join(folder, DECLARATION_FILE)


def _target_in(data):
    """The target a declaration names: English where it names none, '?' where the name cannot be read."""
    if not isinstance(data, dict) or data.get(TARGET_KEY) is None:
        return TARGET_LANGUAGE
    name = data[TARGET_KEY]
    name = name.strip().lower() if isinstance(name, str) else ''
    return name if _LANGUAGE_NAME_RE.match(name) else '?'


def declared_target(notes):
    """THE ONE READER of the language the document is translated INTO, by its English name: English unless Step 1c
    recorded another. `notes` as in read_declared_language, which calls a declaration naming a target the skill has no
    words for unreadable; such a target is returned here as it stands, so that nothing written for English runs on it."""
    path = _declaration_path(notes)
    if path is None or not os.path.isfile(path):
        return TARGET_LANGUAGE
    try:
        with open(path, 'r', encoding='utf-8-sig') as fh:
            return _target_in(json.load(fh))
    except (OSError, ValueError):
        return TARGET_LANGUAGE


def unspaced(text):
    """True where `text` holds a letter of a script written without spaces: han, hiragana or katakana."""
    return bool(_UNSPACED_RE.search(text))


_UNSPACED_RE = re.compile('[\u3005-\u3007\u3040-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff66-\uff9f]')


def english_only(check, target):
    """The line a pass or check written for English output prints when the document is translated into another
    language: it did not run, so it says neither CLEAN nor PASSED."""
    return not_supported(check, f"written for English, and this document is translated into {target}; nothing was "
                                "changed or judged by it")


def read_declared_language(notes):
    """THE ONE READER of the declaration: (language, state, why).

    `notes` is paragraphs.json's path, or the folder it sits in; the
    declaration is `source_language.json` beside it, written at Step 1c by
    `--declare` below. `state` is one of:
      'supported'   — declared, one of SUPPORTED_LANGUAGES: rule on it;
      'unsupported' — declared, but no marker list or sub-lexicon exists for
                      it (English, the target, among them): cannot rule;
      'undeclared'  — nothing declared;
      'unreadable'  — a declaration that cannot be read or names no language.
    `language` is the declared name for the first two and None otherwise —
    an unreadable declaration is never turned into a language. `why` is the
    reason a check prints, never document text."""
    path = _declaration_path(notes)
    if path is None or not os.path.isfile(path):
        return None, 'undeclared', _undeclared_why()
    try:
        # utf-8-sig: a declaration written by hand on Windows often carries a BOM.
        with open(path, 'r', encoding='utf-8-sig') as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        return None, 'unreadable', (
            f"{DECLARATION_FILE} beside paragraphs.json cannot be read as JSON "
            f"({exc.__class__.__name__}): declare the language again at Step 1c")
    name = data.get('source_language') if isinstance(data, dict) else None
    language = name.strip().lower() if isinstance(name, str) else ''
    if not _LANGUAGE_NAME_RE.match(language):
        return None, 'unreadable', (
            f"{DECLARATION_FILE} beside paragraphs.json names no language "
            '(it must read {"source_language": "<name>"}, letters only): '
            "declare the language again at Step 1c")
    target = _target_in(data)
    if target != TARGET_LANGUAGE:
        if target not in LANGUAGE_MARKERS:
            return None, 'unreadable', (
                f"{DECLARATION_FILE} beside paragraphs.json names a language to translate into that this skill "
                "has no words for: declare again at Step 1c")
        if language == TARGET_LANGUAGE:
            return language, 'supported', f"declared ({language}, into {target})"
    state, why = language_state(language)
    return language, state, why


def declared_mode(notes):
    """The mode RECORDED at Step 1c, or None. Only `--declare english` writes one, the
    variant-conversion mode, and it is read back only where the declaration still names English
    and carries the key: a declaration written by hand or before sub-step 13.4, or one naming any
    other language, opens no mode - the operator declares again. Never inferred from the text."""
    language, _state, _why = read_declared_language(notes)
    if language != TARGET_LANGUAGE or declared_target(notes) != TARGET_LANGUAGE:
        return None
    try:
        with open(_declaration_path(notes), 'r', encoding='utf-8-sig') as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    return VARIANT_CONVERSION if data.get(MODE_KEY) == VARIANT_CONVERSION else None


def not_supported(check, why):
    """The one line every language-dependent check prints when it cannot rule
    — a distinct warning, never CLEAN or PASSED. The run goes on."""
    return f"NOT SUPPORTED — {check} cannot rule: {why}."


Resolved = namedtuple('Resolved', 'language cannot_rule warning')


def resolve_source_language(notes, explicit=None, guess=None):
    """THE ONE POLICY every language-dependent check follows, so it lives here
    and nowhere else. Resolved(language, cannot_rule, warning):

      language    — the language to check in, or None. One with no marker
                    list (is_supported_language False) is returned as named;
                    the caller then runs nothing written for that language.
      cannot_rule — None when the check may say CLEAN or PASSED; otherwise
                    the reason it says NOT SUPPORTED instead.
      warning     — an explicit language that contradicts the declaration.

    In order: `explicit` (a --language the operator or a caller stated); the
    Step 1c declaration beside `notes`; and only when nothing was declared,
    `guess()` — whose answer the check still ACTS on, blocking or reporting as
    it always has, so no gate is softened, but never calls CLEAN or PASSED."""
    declared, state, why = read_declared_language(notes)
    settled = state in ('supported', 'unsupported')
    if explicit:
        named = explicit.strip().lower()
        estate, ewhy = language_state(named, origin='--language')
        if named == TARGET_LANGUAGE and is_supported_language(named, declared_target(notes)):
            estate = 'supported'
        warning = (f"--language {named} overrides the source language declared at "
                   f"Step 1c, {declared}" if settled and declared != named else None)
        return Resolved(named, None if estate == 'supported' else ewhy, warning)
    if settled:
        return Resolved(declared, None if state == 'supported' else why, None)
    guessed = guess() if callable(guess) else guess
    if guessed:
        return Resolved(guessed, f"{why}, so it ran on a guess: {guessed}", None)
    return Resolved(None, f"{why}, and no language could be guessed", None)


def _declare(argv):
    """Step 1c: python source_language_markers.py --declare <language> <workdir> [--into <language>]"""
    target = TARGET_LANGUAGE
    if len(argv) == 5 and argv[3] == '--into':
        target, argv = argv[4].strip().lower(), argv[:3]
    if len(argv) != 3 or argv[0] != '--declare':
        print("usage: python source_language_markers.py --declare <language> <workdir> [--into <language>]",
              file=sys.stderr)
        return 2
    language, workdir = argv[1].strip().lower(), argv[2]
    if not _LANGUAGE_NAME_RE.match(language):
        print(f"REFUSED: {argv[1]!r} is not a language name. Name the source language in "
              "English, letters only — for example: dutch. Nothing was written.",
              file=sys.stderr)
        return 2
    if target != TARGET_LANGUAGE and target not in LANGUAGE_MARKERS:
        print(f"REFUSED: this skill translates out of English into {', '.join(SUPPORTED_LANGUAGES)} - not into "
              f"{target!r}. Nothing was written.", file=sys.stderr)
        return 2
    if target != TARGET_LANGUAGE and language != TARGET_LANGUAGE:
        print(f"REFUSED: this skill translates into English, or out of English. It does not translate from {language} "
              f"into {target}. Nothing was written.", file=sys.stderr)
        return 2
    if not os.path.isdir(workdir):
        print(f"REFUSED: the workdir {workdir} does not exist. Create it at Step 1b, then "
              "declare the language. Nothing was written.", file=sys.stderr)
        return 2
    earlier, _state, _why = read_declared_language(workdir)
    earlier_target = declared_target(workdir)
    with open(os.path.join(workdir, DECLARATION_FILE), 'w', encoding='utf-8',
              newline='') as fh:
        record = {'source_language': language}
        if target != TARGET_LANGUAGE:
            record[TARGET_KEY] = target
        elif language == TARGET_LANGUAGE:
            record[MODE_KEY] = VARIANT_CONVERSION
        fh.write(json.dumps(record) + '\n')
    if earlier and earlier != language:
        print(f"Replaced the earlier declaration ({earlier}) with {language}.")
    if earlier and earlier_target != target:
        print(f"Replaced the language translated into ({earlier_target}) with {target}.")
    _lang, state, why = read_declared_language(workdir)
    if target != TARGET_LANGUAGE:
        print(f"Declared the source language: {language}, translated INTO {target} — one of the "
              f"{len(SUPPORTED_LANGUAGES)} this skill translates into. Every check reads it: the checks for text left "
              "untranslated look for English, the file's language is set to it, and every pass written for English "
              "says NOT SUPPORTED and changes nothing.")
    elif declared_mode(workdir) == VARIANT_CONVERSION:
        print(f"Declared the source language: {language} — the VARIANT-CONVERSION MODE is open. "
              "The document is already in English, so it is converted to the delivered variant, not "
              "translated: Step 3 reads no language sub-lexicon, Step 4 writes each paragraph's English "
              "as its source in the variant and nothing else, and every gate runs as for a translation. "
              + not_supported("every language-dependent check", why))
    elif state == 'supported':
        print(f"Declared the source language: {language} — supported, one of the "
              f"{len(SUPPORTED_LANGUAGES)}. Every language-dependent check will read it.")
    else:
        print(f"Declared the source language: {language}. "
              + not_supported("every language-dependent check", why)
              + " The run goes on: translate with the English reference lexicons alone, "
              "and read the output yourself for text left untranslated — no script in "
              "this skill can find it in this language.")
    return 0


if __name__ == '__main__':
    # C29: a character the console cannot show prints as an escape, never as a crash.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(errors='backslashreplace')
        except (AttributeError, ValueError):
            pass
    sys.exit(_declare(sys.argv[1:]))

# === SKILL FILE COMPLETE ===
