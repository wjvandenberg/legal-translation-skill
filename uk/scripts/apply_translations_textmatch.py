"""Apply translations from paragraphs.json onto original document.xml using TEXT MATCHING.

Instead of mapping by idx (which is wrong for this document due to extraction artifacts),
this script matches each paragraphs.json entry to the original paragraph whose Italian
text matches the entry's 'text' field. This handles any offset or misalignment.

For duplicate Italian texts (e.g., "[●]", "PEC: [●]"), it uses positional order:
first occurrence matches first duplicate, second matches second, etc.
"""
import sys
import os
import re
import io
import json
import zipfile
import copy
import unicodedata
import xml.etree.ElementTree as ET

# Import the shared per-language marker module. It lives in the same scripts/
# directory, so we extend sys.path before importing.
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
        detect_language,
        UNSPACED_TARGETS,
        declared_target,
        is_supported_language,
        not_supported,
        resolve_source_language,
    )
except (ImportError, SyntaxError) as _exc:  # deleted, or cut short: a broken install, SKILL.md rule 6
    _sibling_integrity_exit('source_language_markers.py', _exc)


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


# SUB-STEP 16.3: extraction's style cascade, so the writers below write a run's bold and italic only where the
# styles do not already give them. A MISSING sibling (a partial install) leaves both None and apply writes the
# explicit flags it always wrote, said in one line; a CUT-SHORT one is a broken install, SKILL.md rule 6.
try:
    from extract_paragraphs import read_style_cascade, styles_give  # noqa: E402
except (ImportError, SyntaxError) as _exc:
    if _sibling_cut_short('extract_paragraphs.py', _exc):
        _sibling_integrity_exit('extract_paragraphs.py', _exc)
    if not (isinstance(_exc, ModuleNotFoundError) and _exc.name == 'extract_paragraphs'):
        raise
    read_style_cascade = styles_give = None

def _check_self_integrity():
    """Rev27: detect install-time truncation by reading the script's own
    source and checking for the sentinel at the bottom. Marketplace
    install pipelines have been observed cutting files mid-content; the
    sentinel + check turn that into a clear RE-INSTALL message before
    any work is done."""
    try:
        with open(os.path.abspath(__file__), 'r', encoding='utf-8') as f:
            content = f.read()
    except OSError:
        return  # Can't check; proceed
    if '\n# === SKILL FILE COMPLETE ===' not in content:
        msg = (
            "\n" + "=" * 60 + "\n"
            "[skill] FILE INTEGRITY CHECK FAILED — script truncated.\n"
            f"  File: {os.path.abspath(__file__)}\n"
            f"  Size: {len(content):,} bytes (sentinel marker missing).\n"
            "\n"
            "  The skill install copy is incomplete. The .skill / .zip\n"
            "  archive is intact; only the local install was truncated\n"
            "  during marketplace transfer. Re-install the skill from\n"
            "  the archive. If the problem persists across re-installs,\n"
            "  contact support.\n"
            + "=" * 60 + "\n"
        )
        print(msg, file=sys.stderr)
        sys.exit(3)


_check_self_integrity()

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
# Markup-compatibility namespace. `mc:AlternateContent` is a run child that can carry the
# only copy of a drawing's fallback content, and it is NOT in the w: namespace -- so a
# preserved-tag list written with W-prefixed names alone can never match it.
MC = '{http://schemas.openxmlformats.org/markup-compatibility/2006}'

# Static namespace list (safety net). Primary mechanism is
# register_document_namespaces() — dynamically registers what's on the
# source document's root. w16* family added for Word 2023 compat.
NAMESPACES = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'o': 'urn:schemas-microsoft-com:office:office',
    'v': 'urn:schemas-microsoft-com:vml',
    'w10': 'urn:schemas-microsoft-com:office:word',
    'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
    'pic': 'http://schemas.openxmlformats.org/drawingml/2006/picture',
    'wps': 'http://schemas.microsoft.com/office/word/2010/wordprocessingShape',
    'wpg': 'http://schemas.microsoft.com/office/word/2010/wordprocessingGroup',
    'mc': 'http://schemas.openxmlformats.org/markup-compatibility/2006',
    'wp14': 'http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing',
    'w14': 'http://schemas.microsoft.com/office/word/2010/wordml',
    'w15': 'http://schemas.microsoft.com/office/word/2012/wordml',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'wne': 'http://schemas.microsoft.com/office/word/2006/wordml',
    # Word 2015-2024 TC / content-control metadata (w16* family).
    'w16': 'http://schemas.microsoft.com/office/word/2018/wordml',
    'w16cex': 'http://schemas.microsoft.com/office/word/2018/wordml/cex',
    'w16cid': 'http://schemas.microsoft.com/office/word/2016/wordml/cid',
    'w16du': 'http://schemas.microsoft.com/office/word/2023/wordml/word16du',
    'w16sdtdh': 'http://schemas.microsoft.com/office/word/2020/wordml/sdtdatahash',
    'w16sdtfl': 'http://schemas.microsoft.com/office/word/2024/wordml/sdtformatlock',
    'w16se': 'http://schemas.microsoft.com/office/word/2015/wordml/symex',
}
for prefix, uri in NAMESPACES.items():
    ET.register_namespace(prefix, uri)


def register_document_namespaces(orig_xml_bytes):
    """Register xmlns:PREFIX declarations from the source document's root
    so ET doesn't synthesize incompatible ns3:/ns4: prefixes at write time.
    Covers namespaces beyond the static NAMESPACES list."""
    try:
        head = orig_xml_bytes[:8000].decode('utf-8', errors='replace')
    except Exception:
        return
    m = re.search(r'<w:document\b([^>]*)>', head, re.DOTALL)
    if not m:
        return
    attrs = m.group(1)
    registered = []
    for pm in re.finditer(r'xmlns:([A-Za-z_][\w.-]*)\s*=\s*"([^"]+)"', attrs):
        prefix, uri = pm.group(1), pm.group(2)
        try:
            ET.register_namespace(prefix, uri)
            registered.append(prefix)
        except Exception:
            pass
    if registered:
        print(f"  Registered {len(registered)} namespace prefix(es) from source: {registered}")

def get_paragraph_text(p_elem):
    """Get plain text from a paragraph. emits \\n at plain
    <w:br/> (mirrors extract_paragraphs.py for matching). Page breaks
    emit no \\n"""
    pieces = []
    for child in p_elem.iter():
        tag = child.tag
        if tag == f'{W}t' and child.text:
            pieces.append(child.text)
        elif tag == f'{W}br':
            br_type = child.get(f'{W}type', '')
            if br_type != 'page':
                pieces.append('\n')
    return ''.join(pieces).strip()

def normalize_text(t):
    """Normalize text for matching: collapse whitespace, strip."""
    return re.sub(r'\s+', ' ', t).strip()

_ZWSP = chr(0x200B)
# The two characters that are whitespace to Python and STRUCTURE to Word: this script turns
# them into <w:tab/> and <w:br/> further down.
_BOUNDARY_SEPARATORS = ('\t', '\n')

def _strip_keeping_separators(s, source=None):
    """strip(), except a leading or trailing tab or newline SURVIVES.

    PHASE 3, SUB-STEP 3.5 (register F27's space half; Wouter's Q6 of 2026-12-12, confirmed 2026-12-14): a leading or
    trailing SPACE survives too where `source` - the paragraph's source text - opens or closes on a space, so the
    English keeps the original's layout (a label set in from the margin, a blank before a field); where the source
    has none, a translator's stray space is still removed. Without `source`, as before.

    FINDING F27 — ONE LINE OF CODE, THREE KINDS OF BOUNDARY STRUCTURE DESTROYED, ACROSS TWO
    DOCUMENTS. `en` was stripped unconditionally, so any tab or newline the operator authored
    at the START or END of the string was destroyed before the code that converts \\t and \\n
    into <w:tab/> and <w:br/> ever ran. INTERIOR separators worked; BOUNDARY separators
    silently vanished -- which is the worst shape a defect can take, because the feature
    demonstrably works when you test it in the middle.

    D01: a leading tab, twice. The visible consequence was a two-column signature block whose
    rows 1 and 4 started at the left margin while rows 2 and 3 kept their leading tab (that
    one happened to sit in its own preserved run), so the block was misaligned against the two
    lines directly above it.
    D10: a trailing newline on one party block and a leading newline on another.

    NO GATE NOTICED, and could not: `validate_apply --strict` compares TOKENS, and a lost tab
    or line break destroys no tokens. Both documents were caught only because the operator had
    adopted diffing declared `en` against the applied document.xml as a habit -- a check no
    step document asks for.

    A ZWSP (U+200B) survives this untouched, as it must: it is Unicode category Cf, so
    `isspace()` is False. That is the property the non-Latin tracked-change hybrid depends on.
    """
    if not s:
        return s
    keep_lead = bool(source) and source[:1] == ' '
    keep_trail = bool(source) and source[-1:] == ' '
    i, j = 0, len(s)
    while (i < j and s[i].isspace() and s[i] not in _BOUNDARY_SEPARATORS
           and not (keep_lead and s[i] == ' ')):
        i += 1
    while (j > i and s[j - 1].isspace() and s[j - 1] not in _BOUNDARY_SEPARATORS
           and not (keep_trail and s[j - 1] == ' ')):
        j -= 1
    return s[i:j]

def get_default_rpr_et(p_elem):
    """Get run properties from the first text-bearing run that has them.

    SUB-STEP 16.5: where none of the paragraph's OWN runs carries any - its text sits inside a hyperlink, a content
    control or a smart tag - the runs inside the listed containers are read too, in document order (`_run_hosts`),
    so the properties every source run shares reach the English instead of being dropped (measured: 35 corpus
    paragraphs, D06's character styles among them). The rule is otherwise the one it always was.

    PHASE 3, SUB-STEP 3.2 (register A5's first residue): a GLYPH RUN - a checkbox or a bullet typed in a symbol font,
    `_is_glyph_run` - is never the template while the paragraph holds ordinary text, so the English takes the text's
    size and the rest, not the glyph's. A paragraph of glyph runs alone reads them, as before."""
    skip = _glyph_runs_beside_text(p_elem)
    for r in p_elem.findall(f'{W}r'):
        if any(r is g for g in skip):
            continue
        t = r.find(f'{W}t')
        if t is not None and t.text and t.text.strip():
            rpr = r.find(f'{W}rPr')
            if rpr is not None:
                return copy.deepcopy(rpr)
    for r in _owned_text_runs(p_elem):
        if any(r is g for g in skip):
            continue
        rpr = r.find(f'{W}rPr')
        if rpr is not None:
            return copy.deepcopy(rpr)
    return None


# PHASE 3, SUB-STEP 3.2: the most characters a glyph run holds - a checkbox, a bullet, an arrow, as a form typed in a
# symbol font shows them. A run of more is text set in that font, and 16.5's rule for it stands.
_GLYPH_MAX = 2


def _is_glyph_run(r):
    """PHASE 3, SUB-STEP 3.2 (A5): a run whose text is one or two characters in a symbol font (`_SYMBOL_FONTS`)."""
    rpr = r.find(f'{W}rPr')
    text = ''.join(t.text or '' for t in r.findall(f'{W}t')).strip()
    if rpr is None or not 0 < len(text) <= _GLYPH_MAX:
        return False
    for el in rpr.findall(f'{W}rFonts'):
        faces = {(v or '').strip().lower() for k, v in el.attrib.items()
                 if k in (f'{W}ascii', f'{W}hAnsi', f'{W}cs', f'{W}eastAsia')}
        if faces & set(_SYMBOL_FONTS):
            return True
    return False


def _glyph_runs_beside_text(p_elem):
    """PHASE 3, SUB-STEP 3.2: the paragraph's glyph runs where it also holds an ordinary text run, else []."""
    owned = _owned_text_runs(p_elem)
    glyphs = [r for r in owned if _is_glyph_run(r)]
    return glyphs if glyphs and len(glyphs) < len(owned) else []


def _keep_leading_glyph(p_elem, new_runs):
    """PHASE 3, SUB-STEP 3.2 (register A5's second residue): a paragraph that OPENS on a glyph run beside ordinary
    text, whose English opens on the same glyph - as an operator copies a checkbox into `en` - delivers that glyph as
    its own run in the source glyph run's properties, so it keeps its symbol face and size; the English after it
    keeps the template. `new_runs` is changed in place. English that does not open on the glyph is left as written."""
    owned = _owned_text_runs(p_elem)
    if len(owned) < 2 or not _is_glyph_run(owned[0]) or not _glyph_runs_beside_text(p_elem):
        return
    glyph = ''.join(t.text or '' for t in owned[0].findall(f'{W}t')).strip()
    for i, run in enumerate(new_runs):
        t = run.find(f'{W}t')
        if t is None or not t.text:
            if run.find(f'{W}tab') is not None or run.find(f'{W}br') is not None:
                return
            continue
        if not t.text.startswith(glyph):
            return
        rest = t.text[len(glyph):]
        g = ET.Element(f'{W}r')
        g.append(copy.deepcopy(owned[0].find(f'{W}rPr')))
        ET.SubElement(g, f'{W}t').text = glyph
        if rest:
            t.text = rest
            if rest != rest.strip():
                t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            new_runs.insert(i, g)
        else:
            new_runs[i] = g
        return


def _owned_text_runs(container):
    """SUB-STEP 16.5: the text-bearing runs `container` owns, in document order - its own w:r children and those
    inside the listed containers, never a nested paragraph's."""
    out = []
    for child in container:
        if child.tag == f'{W}r':
            t = child.find(f'{W}t')
            if t is not None and t.text and t.text.strip():
                out.append(child)
        else:
            for host in _run_hosts(child):
                out.extend(_owned_text_runs(host))
    return out


# SUB-STEP 16.5: the properties `en_runs` cannot express, each a UNIT of the run-property children that travel
# together, and the symbol fonts never carried onto English text (register A5).
_PER_SPAN_UNITS = (('u',), ('highlight',), ('sz', 'szCs'), ('color',), ('rStyle',), ('vertAlign',),
                   ('smallCaps',), ('caps',), ('strike',), ('shd',), ('rFonts',))
_SYMBOL_FONTS = ('symbol', 'wingdings', 'wingdings 2', 'wingdings 3', 'webdings', 'marlett')
_RPR_SCHEMA = (
    'rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps', 'strike', 'dstrike', 'outline', 'shadow',
    'emboss', 'imprint', 'noProof', 'snapToGrid', 'vanish', 'webHidden', 'color', 'spacing', 'w', 'kern',
    'position', 'sz', 'szCs', 'highlight', 'u', 'effect', 'bdr', 'shd', 'fitText', 'vertAlign', 'rtl', 'cs', 'em',
    'lang', 'eastAsianLayout', 'specVanish', 'oMath',
)


def _toggle(rpr, tag):
    """A run's own ST_OnOff value for `tag`: True, False, or None where it names none."""
    el = rpr.find(f'{W}{tag}') if rpr is not None else None
    if el is None:
        return None
    return (el.get(f'{W}val') or 'true').strip().lower() not in ('0', 'false', 'off')


def without_symbol_font(rpr):
    """SUB-STEP 16.5, A5: the run properties with a `w:rFonts` naming a symbol font removed - English text in such a
    font renders as pictographs. Returns the same element, changed in place."""
    if rpr is None:
        return rpr
    for el in list(rpr.findall(f'{W}rFonts')):
        faces = {(v or '').strip().lower() for k, v in el.attrib.items()
                 if k in (f'{W}ascii', f'{W}hAnsi', f'{W}cs', f'{W}eastAsia')}
        if faces & set(_SYMBOL_FONTS):
            rpr.remove(el)
    return rpr


def emphasis_units(p_elem, cascade):
    """SUB-STEP 16.5: per unit of `_PER_SPAN_UNITS` whose direct value is a FUNCTION OF EMPHASIS over the source
    paragraph's own text runs - every run of one bold-and-italic state in force carrying the same - and differs
    between the states present: {unit: {(bold, italic): (the source element or None, ...)}}. {} where no styles are
    known or no unit qualifies."""
    if cascade is None:
        return {}
    by_state = {}
    for r in _owned_text_runs(p_elem):
        rpr = r.find(f'{W}rPr')
        given = styles_given(cascade, p_elem, rpr)
        if given is None:
            return {}
        b, i = _toggle(rpr, 'b'), _toggle(rpr, 'i')
        state = (given['bold'] if b is None else b, given['italic'] if i is None else i)
        by_state.setdefault(state, []).append(rpr)
    if len(by_state) < 2:
        return {}
    out = {}
    for unit in _PER_SPAN_UNITS:
        per, seen = {}, {}
        for state, rprs in by_state.items():
            elems = [tuple(rpr.find(f'{W}{tag}') if rpr is not None else None for tag in unit) for rpr in rprs]
            vals = {tuple(None if el is None else ET.tostring(el) for el in row) for row in elems}
            if len(vals) != 1:
                break
            per[state], seen[state] = elems[0], vals.pop()
        else:
            if len(set(seen.values())) > 1:
                out[unit] = per
    return out


def span_template(template_rpr, units, state):
    """SUB-STEP 16.5: a copy of the template with each unit of `units` set to what the source runs of `state` carry
    - removed where they carry none - in schema order; a unit whose map lacks `state` (a blank span's) keeps the
    template's value. The template itself where nothing applies."""
    rpr = copy.deepcopy(template_rpr) if template_rpr is not None else ET.Element(f'{W}rPr')
    for unit, per in units.items():
        if state not in per:
            continue        # a blank span's state the source never shows: the template's value, as before
        for tag in unit:
            for el in list(rpr.findall(f'{W}{tag}')):
                rpr.remove(el)
        for src_el in per[state]:
            if src_el is None:
                continue
            el = copy.deepcopy(src_el)
            name = el.tag.split('}')[1]
            order = _RPR_SCHEMA.index(name) if name in _RPR_SCHEMA else len(_RPR_SCHEMA)
            at = len(rpr)
            for k, existing in enumerate(rpr):
                ex = existing.tag.split('}')[1] if '}' in existing.tag else existing.tag
                if (_RPR_SCHEMA.index(ex) if ex in _RPR_SCHEMA else len(_RPR_SCHEMA)) > order:
                    at = k
                    break
            rpr.insert(at, el)
    return rpr if (len(rpr) or rpr.attrib or template_rpr is not None) else None


def _unit_key(elems):
    """SUB-STEP 16.5: a unit's value, comparable - each element's bytes, or None where the run names none."""
    return tuple(None if el is None else ET.tostring(el) for el in elems)


# SUB-STEP 17.4 - 16.5's (a): A SOURCE RUN THE OPERATOR NAMES. 16.5 carries a property per span only where it follows
# emphasis in the source; where it changes WITHIN one emphasis state (two plain runs, one underlined) only the operator
# knows which English words it belongs to - 27 corpus findings of that shape. So a declared span may name, as
# `source_run`, the position counted from 0 of a source run in the entry's `runs`, and carries that run's eleven
# `_PER_SPAN_UNITS`; bold and italic stay as the span declares them. Read on the regular path only.
def _source_runs_listed(p_elem):
    """SUB-STEP 17.4: the source paragraph's runs as extraction lists them in `runs` - every w:r in document order
    whose w:t text is not empty - each as (run, its text)."""
    out = []
    for r in p_elem.iter(f'{W}r'):
        text = ''.join(c.text for c in r if c.tag == f'{W}t' and c.text)
        if text:
            out.append((r, text))
    return out


def source_run_template(template_rpr, src_rpr):
    """SUB-STEP 17.4: a copy of the template with each unit of `_PER_SPAN_UNITS` set to what the named source run
    carries - removed where it carries none - in schema order, through 16.5's `span_template`."""
    units = {unit: {None: tuple(src_rpr.find(f'{W}{tag}') if src_rpr is not None else None for tag in unit)}
             for unit in _PER_SPAN_UNITS}
    return span_template(template_rpr, units, None)

def run_in_force(run, name):
    """SUB-STEP 16.4: a source run's `name` ('bold' or 'italic') IN FORCE - its `resolved` value where extraction
    wrote one (the styles changing what the run's own formatting says), else its own key, as written. So a reader
    asks what the source SHOWS: a run bold by its style alone reads bold, and one whose `bold` came from its
    paragraph mark only - a mark's formatting formats the mark - reads as the page shows it."""
    res = run.get('resolved')
    if isinstance(res, dict) and name in res:
        return res[name]
    return run.get(name)


def is_subheader_paragraph(en_text, original_runs):
    """Detect if a paragraph is a sub-header that should preserve bold. Sub-step 16.4: each source run is read IN
    FORCE (`run_in_force`), and apply asks this only where an entry declares no `en_runs`."""
    if not original_runs:
        return False
    word_count = len(en_text.split())
    if word_count > 10:
        return False
    has_bold = False
    has_non_bold_text = False
    for run in original_runs:
        text = run.get("text", "").strip()
        if not text:
            continue
        if run_in_force(run, "bold"):
            has_bold = True
        else:
            has_non_bold_text = True
    return has_bold and not has_non_bold_text

def has_track_changes(p_elem):
    """True if paragraph contains <w:ins>/<w:del>/<w:moveFrom>/<w:moveTo>.
    TC paragraphs take a separate apply path (apply_trackchanges_inplace)
    so the wrapper structure is preserved."""
    for tag in ('ins', 'del', 'moveFrom', 'moveTo'):
        if p_elem.find(f'.//{W}{tag}') is not None:
            return True
    return False

def snap_to_whitespace(pos, text, window=20):
    """Move pos to the nearest whitespace within +/- window characters,
    preferring positions AFTER whitespace so the next segment starts
    with a full word. Returns the original pos if no whitespace is
    nearby."""
    if pos <= 0 or pos >= len(text):
        return max(0, min(pos, len(text)))
    for off in range(0, window + 1):
        for candidate in (pos - off, pos + off):
            if 0 < candidate <= len(text) and text[candidate - 1] == ' ':
                return candidate
    return pos

# No space stands before the first kind, or after the second (sub-step 3.10).
_CLOSING_MARKS = frozenset('.,;:!?)]}')
_OPENING_MARKS = frozenset('([{')

# PHASE 3, SUB-STEP 3.29 - REGISTERS A14 AND A10: WHERE A LOOK CHANGES INSIDE ONE TEXT. The English of a
# tracked-change segment is spread over the source's pieces by their lengths, so a highlight or an underline stopped
# before the year of its date, or ran on to the next word. Where two pieces LOOK different, the seam between them now
# falls on what both texts share - a date, a number, a name spelled alike, a mark - and between two of those by length,
# as before. Nothing shared, or nothing looking different: the seam stays where the lengths put it. Only where one
# text is cut moves, never a character of it.
_LOOK_TAGS = ('rStyle', 'rFonts', 'b', 'i', 'caps', 'smallCaps', 'strike', 'dstrike', 'color', 'sz', 'highlight', 'u',
              'bdr', 'shd', 'vertAlign')
_MONTHS_EN = ('January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr'
              '|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec')
# A whole date, day and year named: day-month-year in any language, month-day-year in English, year-month-day; and
# in figures, since a source's 3.5.2031 is the English's 3 May 2031 (phase 3, step 4).
_DATE_RES = tuple(re.compile(x) for x in (
    r"(?<!\d)(?P<d>\d{1,2})(?:\.|º|ª|er|st|nd|rd|th)?\s+(?:(?:de|di|of|day of)\s+|d['’])?[^\W\d_]{3,}\.?,?\s+"
    r"(?:(?:de|del|of)\s+)?(?P<y>\d{4})(?!\d)",
    r"\b(?:" + _MONTHS_EN + r")\.?\s+(?P<d>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<y>\d{4})(?!\d)",
    r"(?<!\d)(?P<y>\d{4})\s*(?:年|\.\s+[^\W\d_]{3,}|\s[^\W\d_]{3,})\s*(?:\d{1,2}\s*月\s*)?(?P<d>\d{1,2})(?!\d)"
    r"(?:\.|\s*日)?",
    r"(?<![\d.,/-])(?P<d>\d{1,2})\s?[./-]\s?\d{1,2}\s?[./-]\s?(?P<y>\d{4})(?!\d)",
    r"(?<!\d)(?P<y>\d{4})[./-]\d{1,2}[./-](?P<d>\d{1,2})(?!\d)",
))
# A blank to fill in, whatever its length; numbers; words that open on a capital or hold five letters; marks - never a
# comma, which each language places its way. Then, for what found no partner whole, the figures and marks inside it.
_SHARED_RE = re.compile(r"(?P<b>_{2,}|\.{4,}|…+)|(?P<n>\d+(?:[.,:/]\d+)*)|(?P<w>[^\W\d_]{2,})|(?P<m>[^\w\s,]+)")
_PART_RE = re.compile(r"(?P<n>\d+)|(?P<m>[^\w\s,])")


def _piece_looks(elements, parent_map):
    """The look of each text element: its run's `_LOOK_TAGS`, a font's script hint left out."""
    looks = []
    for el in elements:
        host = parent_map.get(el)
        rpr = host.find(f'{W}rPr') if host is not None else None
        looks.append(tuple((tag, tuple(sorted((k, v) for k, v in x.attrib.items() if not k.endswith('}hint'))))
                           for tag in _LOOK_TAGS for x in (rpr.findall(f'{W}{tag}') if rpr is not None else ())))
    return looks


def _shared_tokens(s, res, taken):
    """{key: [(start, end), ...]} of what a translation can carry over unchanged, `res` read in order outside the
    spans `taken`; a whole date is one token, keyed by its day and year."""
    out, mine = [], list(taken)
    for rx in res:
        for m in rx.finditer(s):
            if any(m.start() < b and m.end() > a for a, b in mine):
                continue
            tok = m.group(0)
            if rx in _DATE_RES:
                key = ('date', int(m.group('d')), int(m.group('y')))
            elif m.lastgroup == 'w' and not (tok[0].isupper() or len(tok) >= 5):
                continue
            else:
                key = (m.lastgroup, '' if m.lastgroup == 'b' else unicodedata.normalize('NFKC', tok))
            mine.append((m.start(), m.end()))
            out.append((m.start(), m.end(), key))
    by = {}
    for a, b, key in sorted(out, key=lambda x: x[0]):
        by.setdefault(key, []).append((a, b))
    return by


def _shared_anchors(source, text):
    """[(source start, source end, English start, English end, is a mark)]: the tokens both texts hold equally often,
    paired in order - whole dates first, then whole tokens, then the figures and marks of those that found no
    partner - and of those the row that runs forward in both and holds most characters."""
    pairs, taken = [], ([], [])
    for res in (_DATE_RES, (_SHARED_RE,), (_PART_RE,)):
        here, there = (_shared_tokens(s, res, spans) for s, spans in zip((source, text), taken))
        for key, at in here.items():
            if len(at) == len(there.get(key, ())):
                pairs += [(a, b, c, d, key[0] == 'm') for (a, b), (c, d) in zip(at, there[key])]
                taken[0].extend(at)
                taken[1].extend(there[key])
    pairs.sort()
    best = []
    for i, p in enumerate(pairs):
        n, k = max(((best[j][0], j) for j in range(i) if pairs[j][3] <= p[2]), default=(0, None))
        best.append((n + p[1] - p[0], k))
    row, k = [], max(range(len(best)), key=lambda i: best[i][0], default=None)
    while k is not None:
        row.append(pairs[k])
        k = best[k][1]
    return row[::-1]


def _shared_cut(cut, source, text, anchors):
    """Where the source's seam at `cut` falls in the English: on the edge of the shared token it touches, a space
    between them kept on its side; inside or between tokens, by length from the nearest. None with nothing shared."""
    if not anchors:
        return None
    touching = []
    for a, b, c, d, mark in anchors:
        if b <= cut and not source[b:cut].strip():
            gap = len(text[d:]) - len(text[d:].lstrip())
            touching.append((mark, 0, d + min(cut - b, gap)))
        elif cut <= a and not source[cut:a].strip():
            gap = len(text[:c]) - len(text[:c].rstrip())
            touching.append((mark, 1, c - min(a - cut, gap)))
    if touching:
        return min(touching)[2]
    lo, hi = (0, 0), (len(source), len(text))
    for a, b, c, d, _mark in anchors:
        for s, e in ((a, c), (b, d)):
            if s <= cut:
                lo = max(lo, (s, e))
            else:
                hi = min(hi, (s, e))
    ideal = lo[1] + round((cut - lo[0]) / max(hi[0] - lo[0], 1) * (hi[1] - lo[1]))
    return min(max(snap_to_whitespace(ideal, text), lo[1]), hi[1])


def _seams_on_shared_tokens(boundaries, pieces, looks, text):
    """`boundaries` with every seam between two pieces of different look moved to `_shared_cut`'s place, the others
    kept between them. An empty piece has no look: the seams on either side of it are one."""
    source, groups = ''.join(pieces), []
    for i, s in enumerate(pieces):
        if s and groups and looks[groups[-1][1]] == looks[i]:
            groups[-1][1] = i
        elif s:
            groups.append([i, i])
    if len(groups) < 2:
        return boundaries
    anchors, fixed = _shared_anchors(source, text), {}
    # WHAT IS LEFT OF A DATE OR A NUMBER WHOSE ENGLISH STANDS IN THE CHANGE BESIDE IT: figures and marks, or half of a
    # word, at the head of a segment whose English opens on a mark or a space. It takes the marks, never a word -
    # but where its year stands near the head of the English, the rest of that date is here, and it takes it whole.
    opening = next((k for k, c in enumerate(text) if c.isalnum()), 0)
    leading = bool(text[:opening].strip()) or (opening > 0 and not source[0].isspace())
    for (first, left), (right, _last) in zip(groups, groups[1:]):
        lo, hi = (sum(len(s) for s in pieces[:k]) for k in (first, right))
        rest = source[lo:hi]
        if lo == 0 and rest[0].isalpha():
            rest = rest[next((k for k, c in enumerate(rest) if not c.isalpha()), len(rest)):]
        leading = leading and not any(c.isalpha() for c in rest) and not any(
            lo <= a < hi and not mark for a, _b, _c, _d, mark in anchors)
        if leading:
            at = opening if rest[-1:].isspace() else len(text[:opening].rstrip())
            year = re.search(r'(?<!\d)(\d{4})(?!\d)(\D*)$', rest)
            held = year and re.search(r'(?<!\d)' + year.group(1) + r'(?!\d)', text[:40])
            if held:
                at = held.end() + len(os.path.commonprefix([year.group(2), text[held.end():]]))
        else:
            at = _shared_cut(hi, source, text, anchors)
        if at is not None:
            fixed.update((i, at) for i in range(left + 1, right + 1))
    if not fixed:
        return boundaries
    out, low = list(boundaries), 0
    for i in range(1, len(out)):
        high = min((v for k, v in fixed.items() if k >= i), default=len(text))
        low = out[i] = max(low, fixed.get(i, min(out[i], high)))
    # A look is never emptied of its English by this: then every seam stays where the lengths put it.
    for k, (a, b) in enumerate(groups):
        if out[a] >= opening and not text[out[a]:out[b + 1]].strip() and text[boundaries[a]:boundaries[b + 1]].strip():
            return boundaries
    return out


def distribute_text_across_elements(elements, text, preserve_source_boundary_whitespace=True,
                                    prev_boundary_has_ws=False, next_boundary_has_ws=False, looks=None):
    """Distribute text proportionally across w:t/w:delText elements,
    snapping boundaries to whitespace. Restores source-side leading/
    trailing whitespace on first/last elements if upstream .strip()
    lost it.

    C16 — THE RESTORATION USED TO OVERRIDE THE OPERATOR, TWO SEPARATE WAYS, and the row's
    "there is no input-side fix" is the symptom of both. It restored the source's ENTIRE
    whitespace run, and it tested only THIS segment's own slice edge while being blind to what
    the adjacent segment already supplies. So:

      SAME-SEGMENT.  A source run carrying two spaces came back as two spaces however the
                     English was authored. Measured on the real function, 11 synthetic cases:
                     source `"  alpha beta"` + authored `"alpha beta"` -> `"  alpha beta"`,
                     and the register's own D04 method -- remove the trailing space, re-apply
                     -- returns IDENTICAL XML, which is precisely why no edit to `en` helped.
      CROSS-SEGMENT. A single source space restored on segment N's trailing edge, while
                     segment N+1's authored text ALREADY begins with a space, makes two. This
                     was NOT in the plan and was found by a fixture row built as a negative
                     control for something else: `"Clause "` + a cleared `ins` + `" applies."`
                     delivered `"Clause 12  applies."`. It needs only ONE source space, so it
                     is the commoner of the two shapes, and restoring "at most one character"
                     does not touch it -- it was already restoring one.

    ONE RULE COVERS BOTH: restore AT MOST ONE character, and only where that boundary has no
    whitespace from EITHER side. The caller knows what its neighbours carry and this function
    cannot, so it is told: `prev_boundary_has_ws` / `next_boundary_has_ws` default to False,
    which is exactly right for the legacy whole-paragraph callers, where there is no
    neighbouring segment to consult.

    WHAT IS DELIBERATELY NOT CHANGED: the repair itself. A source edge carrying one space,
    with an English that dropped it and no neighbour supplying it, is still restored -- that
    is the rev42 repair the comment in the segment loop documents, and removing it would
    re-open a four-part structural conflict to fix a double space.
    """
    if not elements or not text:
        return

    # Capture boundary whitespace from the source BEFORE we overwrite .text.
    first_src = elements[0].text or ''
    last_src = elements[-1].text or ''
    src_leading_ws = ''
    src_trailing_ws = ''
    if preserve_source_boundary_whitespace:
        # Only preserve spaces/tabs (not newlines) that were actually in the source, and only
        # ONE character of it -- see C16 above. `[:1]` and `[-1:]` keep a TAB a tab rather than
        # silently substituting a space for it.
        m_lead = re.match(r'^[ \t]+', first_src)
        if m_lead and not prev_boundary_has_ws:
            src_leading_ws = m_lead.group(0)[:1]
        m_trail = re.search(r'[ \t]+$', last_src)
        if m_trail and not next_boundary_has_ws:
            src_trailing_ws = m_trail.group(0)[-1:]

    src_lengths = [len(e.text or '') for e in elements]
    total_src = sum(src_lengths)
    if total_src == 0:
        # All elements empty — put everything in the first one
        elements[0].text = text
        if text and (text[0] == ' ' or text[-1] == ' '):
            elements[0].set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        return

    text_len = len(text)
    boundaries = [0]
    cum = 0
    for length in src_lengths[:-1]:
        cum += length
        ideal = round(cum / total_src * text_len)
        boundaries.append(snap_to_whitespace(ideal, text))
    boundaries.append(text_len)

    # Ensure monotonic
    for i in range(1, len(boundaries)):
        if boundaries[i] < boundaries[i - 1]:
            boundaries[i] = boundaries[i - 1]
    if looks:
        boundaries = _seams_on_shared_tokens(boundaries, [e.text or '' for e in elements], looks, text)

    # REGISTER A33: the edge questions below are asked past a zero-width space. Repack removes every one, so a space
    # authored inside it and one restored outside it were delivered as two.
    edge = text.strip(_ZWSP) or text
    for i, elem in enumerate(elements):
        slice_text = text[boundaries[i]:boundaries[i + 1]]
        # Restore source boundary whitespace if upstream .strip() removed it.
        if preserve_source_boundary_whitespace:
            # Sub-step 3.10 (register A26): asked of the whole segment's text, never of this slice. An
            # EMPTY last slice ends in nothing, so a space the element before it already carries was
            # doubled; and no space goes before English that opens with a closing mark, or after
            # English that ends with an opening one - `a date .` reached the accepted text that way.
            if i == 0 and src_leading_ws and not edge.startswith((' ', '\t')) \
                    and edge[0] not in _CLOSING_MARKS:
                slice_text = src_leading_ws + slice_text
            if i == len(elements) - 1 and src_trailing_ws and not edge.endswith((' ', '\t')) \
                    and edge[-1] not in _OPENING_MARKS:
                slice_text = slice_text + src_trailing_ws
        elem.text = slice_text
        if slice_text and (slice_text[0] == ' ' or slice_text[-1] == ' '):
            elem.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')

def effective_segment_texts(en_segments, source_texts):
    """What each tracked-change segment will CARRY once apply has run, one entry per segment.

    `en` missing or None -> the source stays, so the source text is what the segment beside it sees;
    `''`                 -> the segment is cleared and counts as NO segment at all, which is why
                            nearest_supplies_ws skips over empties rather than stopping at them;
    else                 -> the authored English, INCLUDING a whitespace-only one, which after
                            C17 is content rather than a clear-request.

    Lifted unchanged out of apply_trackchanges_inplace (step 15.3), so that
    validate_segment_shapes.py asks apply's own question of the notes rather than a copy of it.
    """
    effective = []
    for _es, _src in zip(en_segments, source_texts):
        _v = _es.get('en') if 'en' in _es else None
        if _v is None:
            effective.append(_src)
        else:
            effective.append(_v if isinstance(_v, str) else str(_v))
    return effective

def nearest_supplies_ws(effective, i, back):
    """Does the nearest non-empty segment beside segment `i` already supply whitespace here?

    `back` looks left, at the end of the segment before; otherwise right, at the start of the
    segment after. It is the flag distribute_text_across_elements takes as `prev_boundary_has_ws`
    / `next_boundary_has_ws` (C16). Lifted unchanged out of apply_trackchanges_inplace (step 15.3).
    """
    rng = range(i - 1, -1, -1) if back else range(i + 1, len(effective))
    for j in rng:
        beside = effective[j].strip(_ZWSP)      # register A33: scaffolding, gone from the delivery, so looked past
        if beside:
            return beside.endswith((' ', '\t')) if back \
                else beside.startswith((' ', '\t'))
    return False

def closing_mark_follows(effective, types, i):
    """Does a closing mark stand straight after segment `i` in EVERY reading it belongs to? Then the
    source's edge space is not restored onto it (sub-step 3.10). Asked per reading, because the
    segment after may be a deletion: a struck full stop followed by a kept word still needs its space."""
    out = {'ins': ('del', 'ins_then_del'), 'del': ('ins', 'ins_then_del')}
    readings = [out[types[i]]] if types[i] in out else [('del', 'ins_then_del'), ('ins', 'ins_then_del')]
    follows = [next((t for t, kind in zip(effective[i + 1:], types[i + 1:]) if t and kind not in hidden), '')
               for hidden in readings]
    # nothing after it in one reading is no word that needs the space
    return any(follows) and all(not t or t[0] in _CLOSING_MARKS for t in follows)

# SUB-STEP 17.3 - REGISTER A10: A DECLARED SPAN PLACED ON A TRACKED-CHANGE PARAGRAPH. Until now the spans on a
# paragraph carrying `en_segments` were read for one boolean only (the rev38 bypass below), so a tracked-change
# paragraph whose operator declared a bold term beside plain text was delivered with the source's formatting, never
# the declared one. A span's offsets index the raw `en`, the full ACCEPTED text (rule 4 of the tracked-change
# segment rules); the accepted segments are the `regular` and `ins` ones, in order - `del` and `ins_then_del` carry
# rejected text and are never formatted.
_ACCEPTED_SEGMENTS = ('regular', 'ins')


def _declared_states(en_raw, spans):
    """SUB-STEP 17.3: per character of the raw `en`, the (bold, italic) its declared span gives it, or None where no
    span covers it. A span naming neither key is not bold and not italic, as the regular path reads it."""
    states = [None] * len(en_raw)
    for s in spans or []:
        if not isinstance(s, dict):
            continue
        a, b = s.get('start', 0), s.get('end', len(en_raw))
        if not isinstance(a, int) or not isinstance(b, int):
            continue
        st = (bool(s.get('bold', False)), bool(s.get('italic', False)))
        for k in range(max(a, 0), min(b, len(en_raw))):
            states[k] = st
    return states


def _insert_rpr_ordered(rpr, el):
    """SUB-STEP 17.3: insert `el` into `rpr` at its place in the schema order (`_RPR_SCHEMA`)."""
    name = el.tag.split('}')[1]
    order = _RPR_SCHEMA.index(name) if name in _RPR_SCHEMA else len(_RPR_SCHEMA)
    for k, existing in enumerate(rpr):
        ex = existing.tag.split('}')[1] if '}' in existing.tag else existing.tag
        if (_RPR_SCHEMA.index(ex) if ex in _RPR_SCHEMA else len(_RPR_SCHEMA)) > order:
            rpr.insert(k, el)
            return
    rpr.append(el)


def _set_run_emphasis(r_elem, bold, italic, given):
    """SUB-STEP 17.3: an EXISTING run's bold and italic set as 16.3's writer sets a new run's (`make_run_et`): its own
    b, bCs, i and iCs dropped, and a pair written only where the wanted value differs from what the styles give
    (`given`); no styles known (`given` None), the explicit pair always, as before. Every other property kept."""
    rpr = r_elem.find(f'{W}rPr')
    created = rpr is None
    if created:
        rpr = ET.Element(f'{W}rPr')
        r_elem.insert(0, rpr)
    for tag in ('b', 'bCs', 'i', 'iCs'):
        for el in list(rpr.findall(f'{W}{tag}')):
            rpr.remove(el)
    for tag, want, name in (('b', bold, 'bold'), ('i', italic, 'italic')):
        if given is not None and bool(want) == bool(given[name]):
            continue
        for flag in (tag, tag + 'Cs'):
            el = ET.Element(f'{W}{flag}')
            if not want:
                el.set(f'{W}val', '0')
            _insert_rpr_ordered(rpr, el)
    if created and not len(rpr) and not rpr.attrib:
        r_elem.remove(rpr)


def _place_declared_spans(orig_p, merged_xml, en_segments, en_raw, en_runs_spec, cascade, parent_map, idx):
    """SUB-STEP 17.3 - place the declared bold and italic on the English the segment loop has just written. Returns
    the runs it set - empty where nothing was placed.

    THE ALIGNMENT RULE DECIDES: placement only where the raw `en` equals the accepted segments' `en` joined in
    order, character for character. Anywhere else nothing is placed, as before, and one line names the entry's idx
    - never a guess at where an offset falls (register A10's own damage arriving by another route).

    THE CURSOR. The accepted segments' w:t elements are walked in order against the raw `en`: a character equal to
    the next one of `en` is that character; any other is one apply added - a whitespace character the source-edge
    restoration put back, or the zero-width space the wrapper-boundary pass inserted - and takes the state of the
    mapped character beside it in the same w:t, the one before it, else the one after. The cursor must reach the end of `en`, or
    nothing is placed.

    THE SPLIT. Where a run's text changes state, the run becomes one run per state, each a copy of the run's own
    properties, side by side in the same parent - so a run inside a w:ins stays inside that w:ins, its author and
    date untouched, and no character of text moves. Each run then takes its state through `_set_run_emphasis`,
    against what its own styles give. A run whose text keeps one state is set in place, never rebuilt."""
    accepted = [(es, xs) for es, xs in zip(en_segments, merged_xml) if xs['type'] in _ACCEPTED_SEGMENTS]
    parts = []
    for es, _xs in accepted:
        v = es.get('en') if isinstance(es, dict) else None
        if v is None:
            parts = None
            break
        parts.append(v if isinstance(v, str) else str(v))
    if parts is None or ''.join(parts) != en_raw:
        print(f"    NOTE: en_runs not placed on tracked-change paragraph idx {idx}: its en is not its accepted "
              f"segments joined, so no offset can be placed (register A10)")
        return []
    want = _declared_states(en_raw, en_runs_spec)
    if all(st is None for st in want):
        return []

    per_t, cursor = [], 0
    for _es, xs in accepted:
        for t in xs['elements']:
            mapped = []
            for ch in (t.text or ''):
                if cursor < len(en_raw) and ch == en_raw[cursor]:
                    mapped.append(cursor)
                    cursor += 1
                else:
                    mapped.append(-1)
            per_t.append((t, mapped))
    if cursor != len(en_raw):
        print(f"    NOTE: en_runs not placed on tracked-change paragraph idx {idx}: its delivered text does not "
              f"carry its en in order (register A10)")
        return []

    states = {}
    for t, mapped in per_t:
        st = [want[m] if m >= 0 else None for m in mapped]
        for k, m in enumerate(mapped):
            if m >= 0:
                continue
            before = [mapped[j] for j in range(k - 1, -1, -1) if mapped[j] >= 0]
            after = [mapped[j] for j in range(k + 1, len(mapped)) if mapped[j] >= 0]
            st[k] = want[before[0]] if before else (want[after[0]] if after else None)
        states[t] = st

    runs = []
    for t, _m in per_t:
        r_elem = parent_map.get(t)
        if r_elem is not None and r_elem.tag == f'{W}r' and not any(r_elem is x for x in runs):
            runs.append(r_elem)

    placed = []
    for r_elem in runs:
        parent = parent_map.get(r_elem)
        if parent is None:
            continue
        near = parent
        while near is not None and near is not orig_p and near.tag != f'{W}p':
            near = parent_map.get(near)
        near = near if near is not None else orig_p
        rpr = r_elem.find(f'{W}rPr')
        unset = object()
        pieces, cur_state, cur = [], unset, []
        for child in list(r_elem):
            if child is rpr:
                continue
            if child in states and (child.text or ''):
                text, st = child.text, states[child]
                k = 0
                while k < len(text):
                    j = k
                    while j < len(text) and st[j] == st[k]:
                        j += 1
                    if cur_state is not unset and st[k] != cur_state:
                        pieces.append((cur_state, cur))
                        cur = []
                    cur_state = st[k]
                    cur.append((child, text[k:j]))
                    k = j
            else:
                cur.append((child, None))
        pieces.append((cur_state, cur))
        if len(pieces) == 1:
            built = [r_elem]
        else:
            built = []
            for _st, kids in pieces:
                nr = ET.Element(r_elem.tag, dict(r_elem.attrib))
                if rpr is not None:
                    nr.append(copy.deepcopy(rpr))
                for child, chunk in kids:
                    if chunk is None:
                        nr.append(child)
                        continue
                    nt = ET.Element(child.tag, dict(child.attrib))
                    nt.text = chunk
                    if chunk[0] == ' ' or chunk[-1] == ' ':
                        nt.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
                    nr.append(nt)
                built.append(nr)
            built[-1].tail = r_elem.tail
            at = list(parent).index(r_elem)
            parent.remove(r_elem)
            for n, nr in enumerate(built):
                parent.insert(at + n, nr)
                parent_map[nr] = parent
        for nr, (st, _k) in zip(built, pieces):
            if st is unset or st is None:
                continue
            _set_run_emphasis(nr, st[0], st[1], styles_given(cascade, near, nr.find(f'{W}rPr')))
            placed.append(nr)
    return placed


def _lead_stripped(s, source=None):
    """SUB-STEP 17.3, REGISTER A20: how many leading characters `_strip_keeping_separators` removes from `s` - the
    count a span's offsets, which index the raw `en`, are re-based by on the regular path, which cuts the stripped
    text. A leading tab or line break is kept by the strip, so it counts 0; so does a leading space the source
    paragraph opens on (sub-step 3.5), the same `source` given to both."""
    kept = _strip_keeping_separators(s, source)
    return s.find(kept) if kept else 0


def _rebase_spans(spans, lead):
    """SUB-STEP 17.3, REGISTER A20: the declared spans with every integer offset moved back by `lead`, never below
    0; a span is otherwise as declared. The spans themselves where `lead` is 0."""
    if not lead or not spans:
        return spans
    out = []
    for s in spans:
        if isinstance(s, dict):
            s = dict(s)
            for key in ('start', 'end'):
                if isinstance(s.get(key), int):
                    s[key] = max(0, s[key] - lead)
        out.append(s)
    return out

def _source_edge_tabs(orig_p):
    """SUB-STEP 3.15 (register F50): (leading, trailing) rendered tabs of the source paragraph, outside all its text."""
    kinds = [k for k, s in _atoms_with_text(orig_p) if k != 'text' or s.strip()]
    if 'text' not in kinds:
        return 0, 0
    a, b = kinds.index('text'), len(kinds) - 1 - kinds[::-1].index('text')
    return kinds[:a].count('tab'), kinds[b + 1:].count('tab')


def _without_edge_tabs(en_text, segments, lead, trail):
    """SUB-STEP 3.15: the English and its spans without the tabs authored at an edge where the SOURCE has its own.
    The source's stay where they are, with their own properties, so one authored beside them was a second tab -
    and the operator cannot see from the notes which edge has one. An edge the source leaves bare is untouched."""
    n = len(en_text) - len(en_text.lstrip('\t ')) if lead and en_text.lstrip(' ').startswith('\t') else 0
    if n:
        en_text, segments = en_text[n:], _rebase_spans(segments, n)
    if trail and en_text.rstrip(' ').endswith('\t'):
        en_text = en_text.rstrip('\t ')
        segments = [dict(s, start=min(s.get('start', 0), len(en_text)), end=min(s.get('end', len(en_text)), len(en_text)))
                    if isinstance(s, dict) else s for s in segments]
    return en_text, segments


def _tab_groups(orig_p, elements):
    """SUB-STEP 3.15 (register A28): a tracked-change segment's text elements, in the groups the source's own rendered
    tabs part them into, and whether a tab stands straight before the first and straight after the last."""
    mine, groups, tab_seen, before, after = {id(e) for e in elements}, [], False, False, False
    for el in orig_p.iter():
        if el.tag in (f'{W}t', f'{W}delText'):
            if id(el) in mine:
                if not groups:
                    groups, before = [[el]], tab_seen
                elif tab_seen:
                    groups.append([el])
                else:
                    groups[-1].append(el)
                after = False
            tab_seen = False
        elif el.tag == f'{W}tab' and el.get(f'{W}val') is None and el.get(f'{W}pos') is None:
            tab_seen = True
            after = bool(groups)
    return groups, before, after


def _literal_tabs_to_elements(orig_p):
    """SUB-STEP 3.15: a tab character left inside a w:t or w:delText becomes a w:tab beside it, never literal text."""
    for run in orig_p.iter(f'{W}r'):
        for el in [c for c in run if c.tag in (f'{W}t', f'{W}delText') and '\t' in (c.text or '')]:
            at = list(run).index(el)
            run.remove(el)
            for k, piece in enumerate(el.text.split('\t')):
                if k:
                    run.insert(at, ET.Element(f'{W}tab'))
                    at += 1
                if piece:
                    new = ET.Element(el.tag)
                    new.text = piece
                    new.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
                    run.insert(at, new)
                    at += 1


def apply_trackchanges_inplace(orig_p, en_text, it_text,
                               en_deleted=None, it_deleted=None,
                               en_segments=None,
                               en_runs_spec=None,
                               original_runs=None,
                               cascade=None,
                               en_raw=None,
                               idx=None, restore_edges=True):
    """Apply English translation to a tracked-change paragraph in place.
    Segment-aware (en_segments) or legacy proportional fallback. Returns
    True on success, False if the paragraph has no text content.

    rev38: en_runs_spec and original_runs are read by the bold-off-override
    decision below. The override unconditionally applied <w:b w:val="0"/>
    on every run of any non-heading-styled TC paragraph, which strips
    intentional bold from heading paragraphs that get their bold from
    run-level <w:b/> rather than from a Heading-N pStyle (the Japanese-MOU
    Clause 3 pattern in the rev38 post-mortem). Two new bypasses:

    1. If the translator emitted en_runs_spec with at least one entry
       whose `bold: True`, the operator has explicitly authored bold for
       this paragraph — respect that authorial intent and skip the
       blanket bold-off.
    2. If every source run in `original_runs` (the JSON `runs` array)
       is bold IN FORCE (sub-step 16.4: its `resolved` over its `bold`),
       the source paragraph is *uniformly* bold — a
       strong signal that bold is the genuine paragraph formatting (not
       a TC-styling leak), so skip the blanket bold-off.

    These bypasses are conservative: paragraphs with NO en_runs and a
    mix of bold and non-bold source runs (the original Italian-body-text
    case the override was written for) still get the blanket bold-off,
    so the original defect class — bold leak from <w:ins> styling into
    body text — remains defended.
    """
    # Build parent map for is_inside_del
    parent_map = {c: p for p in orig_p.iter() for c in p}

    def is_inside_del(elem):
        current = elem
        while current is not None and current is not orig_p:
            if current.tag == f'{W}del':
                return True
            current = parent_map.get(current)
        return False

    # Heading detection: only truly short heading-style paragraphs keep bold
    ppr = orig_p.find(f'{W}pPr')
    is_heading = False
    full_text = ''.join(t.text or '' for t in orig_p.iter(f'{W}t'))
    if ppr is not None:
        style_elem = ppr.find(f'{W}pStyle')
        if style_elem is not None:
            sv = (style_elem.get(f'{W}val') or '').lower()
            if any(h in sv for h in ('heading', 'cmsor', 'title', 'titre')):
                if len(full_text.strip()) < 120:
                    is_heading = True

    # rev38: two additional bypasses for the bold-off-override.
    # If neither pStyle-based heading detection fires AND the paragraph is
    # genuinely bold (operator-authored or uniformly source-bold), skip the
    # bold-off. See docstring above + rev38 post-mortem / Defect 4.
    # Nor where the paragraph is all deletion (register A32): it has no body text for a bold to leak into, and its
    # struck words keep their own look.
    skip_bold_override = not en_text and not full_text.strip()
    placed = []
    if en_runs_spec:
        # Operator authored at least one run with bold=True → respect intent.
        try:
            for seg in en_runs_spec:
                if isinstance(seg, dict) and seg.get('bold') is True:
                    skip_bold_override = True
                    break
        except (TypeError, AttributeError):
            pass
    if not skip_bold_override and original_runs:
        # Every source run is bold → genuine paragraph-bold. Filter out
        # zero-text runs (e.g. structural runs) before checking — only
        # text-bearing runs vote. Sub-step 16.4: each run's bold IN FORCE.
        try:
            text_runs = [r for r in original_runs
                         if isinstance(r, dict) and r.get('text')]
            if text_runs and all(
                    run_in_force(r, 'bold') is True for r in text_runs):
                skip_bold_override = True
        except (TypeError, AttributeError):
            pass

    # ---- Segment-aware mode ----
    if en_segments:
        # Build XML segments parallel to en_segments: regular/ins/del/
        # ins_then_del. The phantom ins_then_del case (ins wrapping
        # delText) is emitted by extract as a distinct segment so the
        # translator's en lands in the nested delText.
        xml_segs = []  # list of {'type': str, 'elements': [ET.Element]}
        for child in orig_p:
            ctag = child.tag.split('}')[1] if '}' in child.tag else child.tag
            if ctag == 'pPr':
                continue
            if ctag == 'del':
                dts = list(child.iter(f'{W}delText'))
                seg_text = ''.join(dt.text or '' for dt in dts)
                if seg_text or dts:
                    xml_segs.append({'type': 'del', 'elements': dts})
            elif ctag == 'ins':
                ts = list(child.iter(f'{W}t'))
                seg_text = ''.join(t.text or '' for t in ts)
                nested_dts = list(child.iter(f'{W}delText'))
                if seg_text and ''.join(dt.text or '' for dt in nested_dts):
                    # REGISTER F1, phase 5 step 4: kept words and another author's nested deletion in one insertion,
                    # read piece by piece exactly as extraction writes them, so the struck words get their own text.
                    for part in child:
                        if part.tag == f'{W}del':
                            els, part_type = list(part.iter(f'{W}delText')), 'ins_then_del'
                        else:
                            els, part_type = list(part.iter(f'{W}t')), 'ins'
                        if ''.join(e.text or '' for e in els):
                            xml_segs.append({'type': part_type, 'elements': els})
                elif seg_text or ts:
                    xml_segs.append({'type': 'ins', 'elements': ts})
                else:
                    # No top-level <w:t> under this <w:ins>. Check for
                    # a nested <w:del> — the phantom ins_then_del shape.
                    nested_dts = list(child.iter(f'{W}delText'))
                    nested_text = ''.join(dt.text or '' for dt in nested_dts)
                    if nested_text:
                        xml_segs.append({
                            'type': 'ins_then_del',
                            'elements': nested_dts,
                        })
            elif ctag == 'r':
                ts = list(child.iter(f'{W}t'))
                seg_text = ''.join(t.text or '' for t in ts)
                if seg_text or ts:
                    xml_segs.append({'type': 'regular', 'elements': ts})

        # Merge consecutive XML segments of the same type, recording
        # wrapper boundaries for ZWSP injection. See `skill-docs/04-translate.md`
        # "Scrambled / character-fragmented whole-word edits".
        merged_xml = []
        for xs in xml_segs:
            if merged_xml and merged_xml[-1]['type'] == xs['type']:
                # Record the wrapper-boundary element index so we can
                # inject a ZWSP there after distribute.
                merged_xml[-1]['wrapper_boundaries'].append(
                    len(merged_xml[-1]['elements'])
                )
                merged_xml[-1]['elements'].extend(xs['elements'])
            else:
                merged_xml.append({
                    'type': xs['type'],
                    'elements': list(xs['elements']),
                    'wrapper_boundaries': [],
                })

        # Match en_segments to xml segments by type sequence.
        # Both should have the same type pattern; if not, fall through to legacy.
        en_types = [s['type'] for s in en_segments]
        xml_types = [s['type'] for s in merged_xml]

        if en_types == xml_types:
            applied = False
            # C16's CROSS-SEGMENT HALF — WHAT EACH SEGMENT WILL CARRY, worked out BEFORE any
            # of them is written. It has to be computed up front: once the loop starts
            # overwriting `.text`, the source text of a later segment is gone and the
            # authored text of an earlier one has replaced it, so neither can be consulted.
            # The two functions it calls are module-level so the segment-shape check can
            # ask the same question of the notes (register G9, step 15.3).
            effective = effective_segment_texts(
                en_segments, [''.join(e.text or '' for e in _xs['elements']) for _xs in merged_xml])

            def _boundary_ws(i, back):
                return nearest_supplies_ws(effective, i, back)

            for seg_i, (en_seg, xml_seg) in enumerate(zip(en_segments, merged_xml)):
                # 'en' missing/None: leave source text. '': clear run (the
                # coalesce-to-first-segment device — see
                # `skill-docs/04-translate.md` "Scrambled edits"). Else:
                # distribute, INCLUDING a whitespace-only `en`, which is a
                # space and not a clear-request (C17, below). This comment
                # used to read "'' or whitespace", attributing the whitespace
                # behaviour to a device that uses the empty string
                # exclusively — the step document says so three times and its
                # detection rule requires no whitespace in any cluster
                # segment, so the two cases never overlapped.
                if 'en' not in en_seg or en_seg.get('en') is None:
                    continue
                # rev42: keep the operator's boundary whitespace alive into
                # the rendered document. `en_seg_stripped` is used ONLY for
                # the "is the segment empty?" branch (en="" / en="  " both
                # mean clear-this-segment). When non-empty, distribute the
                # UNSTRIPPED text so leading/trailing spaces the operator
                # authored as element-boundary separators survive into the
                # `<w:t>` / `<w:delText>` content. This eliminates the
                # rev41 structural conflict where:
                #   (a) apply.strip removed operator boundary whitespace,
                #   (b) source-restoration only worked for European scripts
                #       (non-Latin <w:t> has no inter-word whitespace),
                #   (c) fix_spacing later inserted spaces at element
                #       boundaries to repair the visible glue, and
                #   (d) the post-strip drift gate failed because declared
                #       and applied tokenisations diverged.
                # By preserving operator whitespace here, applied text
                # matches declared at apply time AND fix_spacing rarely
                # needs to fire (operator's separators are already in
                # the document). When fix_spacing DOES fire on a boundary
                # the operator left glued, validate_apply's --post-
                # spacing-fix simulation (rev42) keeps the post-strip
                # drift gate symmetric.
                # C17 — A SPACE IS NOT AN EMPTY-STRING REQUEST, and this line used to be
                # `if (en_seg['en'] or '').strip():`. A segment whose `en` is `" "` strips to
                # `""`, is falsy, and fell into the branch below commented "Explicit
                # empty-string request". It was not a request; it was a space.
                #
                # AND STEP 4 RULE 9 TELLS THE OPERATOR TO CREATE EXACTLY THIS INPUT --
                # `04-translate.md:172`, "For empty paragraphs (whitespace only), set `en` to
                # the same whitespace" -- so the manual instructs them into the one input the
                # code could not read.
                #
                # NO SHIPPED INSTRUCTION CHANGES, and that was checked rather than assumed.
                # `04-translate.md`'s Option B states the contract in terms: `"en": ""` (key
                # present, value empty) CLEARS; no `en` key at all PRESERVES. It says nothing
                # about whitespace. The coalesce-to-first-segment device it describes uses the
                # empty string exclusively -- three times over, plus a JSON skeleton showing
                # `"en": ""` on every cleared entry -- and its own detection rule requires
                # "no whitespace inside any segment's text", so the device and this case are
                # disjoint by construction. Whitespace was an undocumented THIRD case that the
                # code folded into "clear", and the comment attributing it to that device was
                # describing a mechanism the mechanism does not have.
                #
                # Measured over all 13 frozen intermediates: THREE real instances (D02 idx 31
                # and 170, D07 idx 59) and NONE on D08, the document the register row names --
                # that row's sentence is conditional and that operator did not mirror.
                if not xml_seg['elements']:
                    continue
                if en_seg['en'] != '':
                    en_seg_text = en_seg['en']
                    if '\t' in en_seg_text:
                        # SUB-STEP 3.15 (register A28): a tab on this path was written as a literal character while
                        # the source's own tab stayed in place. The source's tabs are the positions: the English is
                        # parted at its tabs and each part goes to the text the source's tabs part.
                        groups, tab_before, tab_after = _tab_groups(orig_p, xml_seg['elements'])
                        if tab_before and en_seg_text.startswith('\t'):
                            en_seg_text = en_seg_text[1:]
                        if tab_after and en_seg_text.endswith('\t'):
                            en_seg_text = en_seg_text[:-1]
                        parts = en_seg_text.split('\t')
                        if len(parts) > 1 and len(parts) == len(groups):
                            for part, group in zip(parts, groups):
                                if part:
                                    distribute_text_across_elements(group, part,
                                                                    preserve_source_boundary_whitespace=False,
                                                                    looks=_piece_looks(group, parent_map))
                                else:
                                    for el in group:
                                        el.text = ''
                            applied = True
                            continue
                        if len(parts) > 1 and len(groups) > 1:
                            print(f"    NOTE: tracked-change paragraph idx {idx}: en authors {len(parts) - 1} tab(s) in "
                                  f"a segment whose source has {len(groups) - 1} - check the tabs on the page")
                    distribute_text_across_elements(
                        xml_seg['elements'], en_seg_text,
                        prev_boundary_has_ws=_boundary_ws(seg_i, True),
                        next_boundary_has_ws=(_boundary_ws(seg_i, False)
                                              or closing_mark_follows(effective, en_types, seg_i)),
                        looks=_piece_looks(xml_seg['elements'], parent_map),
                        preserve_source_boundary_whitespace=restore_edges)
                    # Inject ZWSP at wrapper boundaries inside cluster-
                    # merged xml_segs to defeat fix_spacing's alpha+alpha
                    # rule. Skip if edges already have non-alpha chars.
                    boundaries = xml_seg.get('wrapper_boundaries') or []
                    for boundary_idx in boundaries:
                        if boundary_idx <= 0 or boundary_idx >= len(xml_seg['elements']):
                            continue
                        prev_elem = xml_seg['elements'][boundary_idx - 1]
                        curr_elem = xml_seg['elements'][boundary_idx]
                        prev_text = prev_elem.text or ''
                        curr_text = curr_elem.text or ''
                        if not prev_text or not curr_text:
                            continue
                        pc = prev_text[-1]
                        cc = curr_text[0]
                        if pc.isalpha() and cc.isalpha():
                            curr_elem.text = '\u200b' + curr_text
                            curr_elem.set(
                                '{http://www.w3.org/XML/1998/namespace}space',
                                'preserve')
                else:
                    # Explicit empty-string request: clear every element in this
                    # XML segment. Preserves the w:t / w:delText element itself
                    # (so the w:ins / w:del wrapper survives for subsequent
                    # strip_noop / coalesce passes) but drops the source text.
                    for el in xml_seg['elements']:
                        el.text = ''
                applied = True
            if not applied:
                return False
            # SUB-STEP 17.3, A10: the declared spans placed on the English just written - before the bold-off
            # pass, which then yields to every run they set (a declared span is absolute, 16.4).
            if en_runs_spec:
                placed = _place_declared_spans(orig_p, merged_xml, en_segments,
                                               en_raw if en_raw is not None else en_text,
                                               en_runs_spec, cascade, parent_map, idx)
        else:
            print(f"    WARNING: segment type mismatch: en={en_types} vs xml={xml_types}")
            print(f"    Falling back to legacy proportional distribution.")
            # Fall through to legacy mode below
            en_segments = None

    # ---- Legacy proportional mode (fallback) ----
    if not en_segments:
        if en_runs_spec:
            print(f"    NOTE: en_runs not placed on tracked-change paragraph idx {idx}: no en_segments of "
                  f"its types to place them on (register A10)")
        active_ts = []
        for t in orig_p.iter(f'{W}t'):
            if not is_inside_del(t):
                active_ts.append(t)
        deleted_dts = list(orig_p.iter(f'{W}delText'))

        if not active_ts and not deleted_dts:
            return False

        if active_ts and en_text:
            distribute_text_across_elements(active_ts, en_text, looks=_piece_looks(active_ts, parent_map),
                                            preserve_source_boundary_whitespace=restore_edges)
        if deleted_dts and en_deleted:
            distribute_text_across_elements(deleted_dts, en_deleted, looks=_piece_looks(deleted_dts, parent_map),
                                            preserve_source_boundary_whitespace=restore_edges)
        elif deleted_dts and not en_deleted:
            del_src = ''.join(dt.text or '' for dt in deleted_dts)
            if del_src.strip():
                print(f"    WARNING: TC paragraph has untranslated deleted text: {del_src[:80]}...")

    # --- Fix bold leak ---
    RPR_ORDER = [
        'rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps',
        'strike', 'dstrike', 'outline', 'shadow', 'emboss', 'imprint',
        'noProof', 'snapToGrid', 'vanish', 'webHidden', 'color', 'spacing',
        'w', 'kern', 'position', 'sz', 'szCs', 'highlight', 'u', 'effect',
        'bdr', 'shd', 'fitText', 'vertAlign', 'rtl', 'cs', 'em', 'lang',
    ]
    if not is_heading and not skip_bold_override:
        val_attr = f'{W}val'
        placed_ids = {id(x) for x in placed}
        for r_elem in orig_p.iter(f'{W}r'):
            if id(r_elem) in placed_ids:
                continue        # SUB-STEP 17.3: a run a declared span set; characters no span covers stay here
            rpr = r_elem.find(f'{W}rPr')
            # SUB-STEP 16.3: the off-flag only where the run's own styles give bold - its NEAREST paragraph's
            # style and its character style. Elsewhere it would change nothing in force, so it is not written,
            # and a direct bold is dropped, which turns the run off exactly as the flag did. No styles known:
            # the flag on every run, as before. Italic is not touched here.
            near = r_elem
            while near is not None and near is not orig_p and near.tag != f'{W}p':
                near = parent_map.get(near)
            given = styles_given(cascade, near if near is not None else orig_p, rpr)
            if given is not None and not given['bold']:
                if rpr is not None:
                    for b_elem in list(rpr.findall(f'{W}b')):
                        rpr.remove(b_elem)
                continue
            if rpr is None:
                rpr = ET.Element(f'{W}rPr')
                r_elem.insert(0, rpr)
            b_elem = rpr.find(f'{W}b')
            if b_elem is None:
                b_elem = ET.Element(f'{W}b')
                b_order = RPR_ORDER.index('b')
                inserted = False
                for i, existing in enumerate(rpr):
                    ex_tag = existing.tag.split('}')[1] if '}' in existing.tag else existing.tag
                    ex_order = RPR_ORDER.index(ex_tag) if ex_tag in RPR_ORDER else len(RPR_ORDER)
                    if ex_order > b_order:
                        rpr.insert(i, b_elem)
                        inserted = True
                        break
                if not inserted:
                    rpr.append(b_elem)
            b_elem.set(val_attr, '0')

    # post-pass — collapse adjacent ins+del with identical English
    # text (source-language-only orthographic edits): the pair has no
    # English meaning and produces validate_apply false-positives when
    # left as TC structure. A wrapper holding only a space stays the
    # tracked change it is (sub-steps 3.6 and 3.10): folding it into kept
    # text gave a reading a space its segments never declared, and took
    # every comment anchor and bookmark inside it along (A26, A27).
    _collapse_orthographic_tc_pairs(orig_p)
    _literal_tabs_to_elements(orig_p)

    return True

def auto_detect_formatting(en_text, original_runs):
    """Auto-detect which parts of the English text should be bold/italic."""
    if is_subheader_paragraph(en_text, original_runs):
        return [{"start": 0, "end": len(en_text), "bold": True, "italic": False}]

    def_pattern = re.compile(
        r'([\u201c"\u201e])'
        r'([^"\u201d\u201c]+?)'
        r'([\u201d"])'
        r'(\s*)'
        r'(means|shall mean|has the meaning|indicates)',
        re.IGNORECASE
    )

    bold_ranges = []
    for m in def_pattern.finditer(en_text):
        bold_ranges.append((m.start(2), m.end(2)))

    if not bold_ranges:
        return [{"start": 0, "end": len(en_text), "bold": False, "italic": False}]

    segments = []
    pos = 0
    for b_start, b_end in sorted(bold_ranges):
        if pos < b_start:
            segments.append({"start": pos, "end": b_start, "bold": False, "italic": False})
        segments.append({"start": b_start, "end": b_end, "bold": True, "italic": False})
        pos = b_end
    if pos < len(en_text):
        segments.append({"start": pos, "end": len(en_text), "bold": False, "italic": False})

    return segments

def styles_given(cascade, p_elem, rpr):
    """What the styles alone give a run in paragraph `p_elem` whose run properties are `rpr` - the paragraph's
    style and the run's character style, through extraction's cascade - as {'bold': ..., 'italic': ...}; None
    where no styles are known (sub-step 16.3)."""
    if cascade is None or styles_give is None:
        return None
    ppr = p_elem.find(f'{W}pPr') if p_elem is not None else None
    ps = ppr.find(f'{W}pStyle') if ppr is not None else None
    rs = rpr.find(f'{W}rStyle') if rpr is not None else None
    return styles_give(cascade, ps.get(f'{W}val') if ps is not None else None,
                       rs.get(f'{W}val') if rs is not None else None)


def source_in_force(segments, original_runs):
    """SUB-STEP 16.3, WHERE NOTHING IS DECLARED (Wouter's answer, 2026-11-12 (6)): per property, the source
    paragraph's formatting IN FORCE wherever its text runs agree - each run's `resolved` over its `bold` and
    `italic` - set on every segment; where they do not agree, the segments as given. A run whose text is blank
    has no vote. Returns new segments; the caller's are not touched."""
    voters = [r for r in (original_runs or []) if isinstance(r, dict) and (r.get('text') or '').strip()]
    if not voters:
        return segments
    out = [dict(s) for s in segments]
    for name in ('bold', 'italic'):
        seen = set()
        for run in voters:
            seen.add(bool(run_in_force(run, name)))
        if len(seen) == 1:
            value = seen.pop()
            for s in out:
                s[name] = value
    return out


def make_run_et(text, template_rpr, bold=False, italic=False, given=None):
    """Create a new w:r element with the given text and formatting.

    `given` (sub-step 16.3) is what the STYLES alone give the new run - its paragraph's style and the template's
    character style - as {'bold': ..., 'italic': ...}, from `styles_given`. With it, the template's own b, bCs, i
    and iCs are dropped and a pair is written only where the wanted value differs from what the styles give:
    `<w:b/><w:bCs/>` to turn bold on, `<w:b w:val="0"/><w:bCs w:val="0"/>` to turn it off, the same for italic.
    Where the styles already give the wanted value no flag is written, so the run is formatted IN FORCE exactly
    as before and carries no redundant off-flag. Without it (no styles known) the explicit flags below, as before.
    """
    r = ET.Element(f'{W}r')

    if template_rpr is not None:
        rpr = copy.deepcopy(template_rpr)
        # Strip w:lang elements — these carry the source-language tag (e.g. it-IT)
        # and cause Word to show "Changed to English (UK)" tracked changes on every run.
        # Removing them lets Word auto-detect the language from the English text.
        for lang_elem in list(rpr.findall(f'{W}lang')):
            rpr.remove(lang_elem)
    else:
        rpr = ET.SubElement(r, f'{W}rPr')

    # OOXML schema ordering for w:rPr children (ISO 29500-1 §17.3.2.28).
    # Word validates this ordering and shows "unreadable content" if violated.
    RPR_ORDER = [
        'rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps',
        'strike', 'dstrike', 'outline', 'shadow', 'emboss', 'imprint',
        'noProof', 'snapToGrid', 'vanish', 'webHidden', 'color', 'spacing',
        'w', 'kern', 'position', 'sz', 'szCs', 'highlight', 'u', 'effect',
        'bdr', 'shd', 'fitText', 'vertAlign', 'rtl', 'cs', 'em', 'lang',
        'eastAsianLayout', 'specVanish', 'oMath',
    ]

    def insert_rpr_child(rpr_elem, new_child):
        """Insert a child element into rPr at the correct schema-ordered position."""
        new_tag = new_child.tag.split('}')[1] if '}' in new_child.tag else new_child.tag
        new_order = RPR_ORDER.index(new_tag) if new_tag in RPR_ORDER else len(RPR_ORDER)
        for i, existing in enumerate(rpr_elem):
            ex_tag = existing.tag.split('}')[1] if '}' in existing.tag else existing.tag
            ex_order = RPR_ORDER.index(ex_tag) if ex_tag in RPR_ORDER else len(RPR_ORDER)
            if ex_order > new_order:
                rpr_elem.insert(i, new_child)
                return
        rpr_elem.append(new_child)

    val_attr = f'{W}val'

    if given is not None:
        # SUB-STEP 16.3 - WRITTEN ONLY WHERE NEEDED. The explicit off-flags below were written because omitting
        # one let a style's bold or italic show through; knowing what the styles give, the flag is written exactly
        # where it changes the value in force, and nowhere else.
        for tag in ('b', 'bCs', 'i', 'iCs'):
            for el in list(rpr.findall(f'{W}{tag}')):
                rpr.remove(el)
        for tag, want, name in (('b', bold, 'bold'), ('i', italic, 'italic')):
            if bool(want) == bool(given[name]):
                continue
            for flag in (tag, tag + 'Cs'):
                el = ET.Element(f'{W}{flag}')
                if not want:
                    el.set(val_attr, '0')
                insert_rpr_child(rpr, el)
        if template_rpr is not None:
            if len(rpr) or rpr.attrib:
                r.insert(0, rpr)
        elif not len(rpr) and not rpr.attrib:
            r.remove(rpr)
        t = ET.SubElement(r, f'{W}t')
        t.text = text
        if text and (text[0] == ' ' or text[-1] == ' '):
            t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        return r

    # Explicit bold override:
    #   bold=True  → emit <w:b/>             (turns bold ON, overriding any style that turns it off)
    #   bold=False → emit <w:b w:val="0"/>   (turns bold OFF, overriding any style that turns it on)
    #
    # We MUST emit the explicit off-override rather than simply omitting <w:b>, because paragraph
    # styles can inherit bold from basedOn parents (e.g. Cmsor2 → Cmsor1 → bold=1). If we omit <w:b>
    # in that case, the style's inherited bold shows through and the entire body renders bold.
    b_elem = rpr.find(f'{W}b')
    if b_elem is None:
        b_elem = ET.Element(f'{W}b')
        insert_rpr_child(rpr, b_elem)
    if bold:
        if val_attr in b_elem.attrib:
            del b_elem.attrib[val_attr]
    else:
        b_elem.set(val_attr, '0')

    # keep <w:bCs> paired with <w:b>. Bare <w:bCs/> defaults
    # to ON per ECMA-376; without this the rPr emits a contradiction
    # that get_bold_term reads as bold-on
    bcs_elem = rpr.find(f'{W}bCs')
    if bcs_elem is None:
        bcs_elem = ET.Element(f'{W}bCs')
        insert_rpr_child(rpr, bcs_elem)
    if bold:
        if val_attr in bcs_elem.attrib:
            del bcs_elem.attrib[val_attr]
    else:
        bcs_elem.set(val_attr, '0')

    # Same logic for italic — styles can inherit italic from basedOn parents, so omitting <w:i>
    # lets style italic leak through. Always emit an explicit override.
    i_elem = rpr.find(f'{W}i')
    if i_elem is None:
        i_elem = ET.Element(f'{W}i')
        insert_rpr_child(rpr, i_elem)
    if italic:
        if val_attr in i_elem.attrib:
            del i_elem.attrib[val_attr]
    else:
        i_elem.set(val_attr, '0')

    # same paired-off treatment for <w:iCs>.
    ics_elem = rpr.find(f'{W}iCs')
    if ics_elem is None:
        ics_elem = ET.Element(f'{W}iCs')
        insert_rpr_child(rpr, ics_elem)
    if italic:
        if val_attr in ics_elem.attrib:
            del ics_elem.attrib[val_attr]
    else:
        ics_elem.set(val_attr, '0')

    if template_rpr is not None:
        r.insert(0, rpr)

    t = ET.SubElement(r, f'{W}t')
    t.text = text
    if text and (text[0] == ' ' or text[-1] == ' '):
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')

    return r

def _run_is_text_bearing(r):
    """Rev26: True if <w:r> has <w:t> or <w:delText> with text."""
    for child in r:
        tag = child.tag
        if tag in (f'{W}t', f'{W}delText') and child.text:
            return True
    return False

def _norm_ortho_text(s):
    """Rev28: strip ZWSP + surrounding whitespace for ortho-pair compare.
    Handles the hybrid bookends correctly."""
    if not s:
        return ''
    return s.replace('\u200b', '').strip()

def _tc_text(elem):
    """Rev28: concatenate <w:t> + <w:delText> content inside elem (any
    depth). Used by the ortho-pair collapse to compare ins/del payload."""
    pieces = []
    for child in elem.iter():
        tag = child.tag
        if tag in (f'{W}t', f'{W}delText') and child.text:
            pieces.append(child.text)
    return ''.join(pieces)

_TEXT_ONLY = frozenset(f'{W}{n}' for n in ('rPr', 't', 'delText'))

def _pair_remainder(elem):
    """What a folded pair's wrapper holds besides its text, to be kept beside the new run - a comment's
    marks, a bookmark (register A27) - or None where one run holds text and something more, a tab say,
    which cannot be parted from it: that pair is not folded."""
    kept = []
    for child in elem:
        if child.tag != f'{W}r':
            kept.append(child)
        elif _run_is_text_bearing(child):
            if any(x.tag not in _TEXT_ONLY for x in child):
                return None
        elif any(x.tag not in _TEXT_ONLY for x in child):
            kept.append(child)
    return kept

def _is_orthographic_xml_pair(elem_a, elem_b):
    """Rev28: True if a/b are adjacent <w:ins>+<w:del> with identical
    normalised English text — source-language-only ortho edits."""
    tag_a = elem_a.tag.split('}')[-1] if '}' in elem_a.tag else elem_a.tag
    tag_b = elem_b.tag.split('}')[-1] if '}' in elem_b.tag else elem_b.tag
    if {tag_a, tag_b} != {'ins', 'del'}:
        return False
    norm_a = _norm_ortho_text(_tc_text(elem_a))
    norm_b = _norm_ortho_text(_tc_text(elem_b))
    return (bool(norm_a) and norm_a == norm_b
            and _pair_remainder(elem_a) is not None and _pair_remainder(elem_b) is not None)

def _collapse_orthographic_tc_pairs(orig_p):
    """Rev28: collapse adjacent ins+del pairs with identical English
    text into a single regular <w:r>. Eliminates the
    proactivelyproactively false positive in validate_apply"""
    children = list(orig_p)
    new_children = []
    folded = False
    i = 0
    while i < len(children):
        cur = children[i]
        nxt = children[i + 1] if i + 1 < len(children) else None
        if nxt is not None and _is_orthographic_xml_pair(cur, nxt):
            # Build replacement: a regular <w:r> with the inserted text, its
            # edge spaces and its run properties (register A30: without them
            # a highlighted word fell back to the paragraph's style).
            ins_el = cur if cur.tag == f'{W}ins' else nxt
            merged_text = _tc_text(ins_el).replace('\u200b', '')
            new_r = ET.Element(f'{W}r')
            src_r = next((x for x in ins_el.iter(f'{W}r') if _run_is_text_bearing(x)), None)
            src_rpr = src_r.find(f'{W}rPr') if src_r is not None else None
            if src_rpr is not None:
                new_r.append(copy.deepcopy(src_rpr))
            t = ET.SubElement(new_r, f'{W}t')
            t.text = merged_text
            if merged_text and (merged_text[0] == ' '
                                or merged_text[-1] == ' '):
                t.set('{http://www.w3.org/XML/1998/namespace}space',
                      'preserve')
            for el in (cur, nxt):
                kept = _pair_remainder(el)
                if el is ins_el:    # the new run stands where the inserted text stood among them
                    at = list(el).index(src_r) if src_r in list(el) else 0
                    ahead = [x for x in kept if list(el).index(x) < at]
                    new_children += ahead + [new_r] + kept[len(ahead):]
                else:
                    new_children += kept
            i += 2
            folded = True
        else:
            new_children.append(cur)
            i += 1
    if not folded:
        return  # No collapse needed.
    for child in children:
        orig_p.remove(child)
    for child in new_children:
        orig_p.append(child)

_PRESERVED_RUN_CHILDREN = (
    # --- present since rev26 ---
    f'{W}drawing', f'{W}pict',
    f'{W}fldChar', f'{W}instrText',
    f'{W}lastRenderedPageBreak',
    f'{W}tab',
    # --- BRANCH 6, option 1, clause 1. Every one of these is a POINTER: destroy it and the
    # thing it points at is still in the package and reachable from nothing. That asymmetry
    # is why they were invisible -- the auxiliary part is translated, intact and perfect, so
    # every content check passes while the footnote appears on no page.
    f'{W}footnoteReference',   # A1. D05 1->0, D09 2->0. Five gates blind to it by
                               # construction, then Step 11a printed "Deliver with
                               # confidence". Nothing anywhere checked referential
                               # integrity between document.xml and the aux parts.
    f'{W}endnoteReference',    # the same structure with no recorded instance yet. Added
                               # because leaving it out would be a fourth special case
                               # waiting to become a fifth finding.
    f'{W}commentReference',    # A2. D02 28->14, D08 13->9, all bodies still in
                               # comments.xml. Two of D08's four lost comments were
                               # substantive; Wouter found this unaided from the page.
    f'{W}object',              # embedded OLE object.
    f'{W}sym',                 # a symbol-font character. Related to A5, which is not
                               # reproducible from the corpus at all.
    f'{MC}AlternateContent',   # mc:, not w: -- see the MC constant above.
)


def _run_should_be_preserved(r):
    """True if this run carries a non-text child that must survive the rebuild.

    Rev26 preserved page breaks, drawings, fields and tabs and dropped everything else,
    including plain <w:br/> (recreated from \\n in en) and genuinely empty runs.

    BRANCH 6 WIDENED THE SET RATHER THAN THE PRINCIPLE. The seven-item list was not wrong
    about what it named; it was wrong that a list of seven could be complete. Appending the
    obvious tag closed D05, D09 and D02 and left D06 and D11 untouched -- which is why the
    register decomposes cluster A into three mechanisms and this fix addresses all three.

    NOTE WHAT THIS FUNCTION STILL CANNOT DO, because branch 7 owns it: it is a list, not one
    explicit inventory SHARED with extraction, and it stays silent rather than failing loudly
    on a tag nobody listed. Content controls (A16), smart tags (N1) and text in graphic
    metadata (A19) are that branch's, not this one's.
    """
    for child in r:
        tag = child.tag
        if tag == f'{W}br':
            if child.get(f'{W}type', '') == 'page':
                return True
            # plain line break — not preserved, it is recreated from \n in en
        elif tag in _PRESERVED_RUN_CHILDREN:
            return True
    return False


def _split_run_non_text(r):
    """Split a TEXT-BEARING run's children into what precedes its text and what follows it.

    THIS IS MECHANISM A-ii, AND IT IS THE HALF A WHITELIST CANNOT FIX. `_run_is_text_bearing`
    was tested before `_run_should_be_preserved`, so a run carrying text AND a protected child
    was removed whole and the child died even though it WAS on the list. The whitelist was
    never consulted, so widening it changes nothing here.

    WHY THE SPLIT IS BY SIDE RATHER THAN BY EXACT OFFSET (Wouter's decision, 2026-09-01). The
    English arrives as ONE unbroken string, so where inside it a tab belonged is not knowable.
    What IS knowable is which side of the run's text the child sat on, and that is the half
    that carries the layout:

      [rPr, tab, t]        the tab PRECEDES the text. With a hanging indent the tab is the
                           only thing pushing the line out to the indent position, so
                           returning it in front restores the layout with no operator action.
                           That is Wouter's D05 notices clause: `ind left=1418 hanging=709`
                           byte-identical in source and deliverable, and the text sitting
                           709 twips -- about 1.25 cm -- too far left because the tab died.

      [rPr, t, tab, t]     the tab sat BETWEEN two text fragments. The two fragments collapse
                           into one English string, so the tab returns after it. Imperfect --
                           on a party grid the tab lands after both names rather than between
                           them -- and strictly better than deletion, which is what happens
                           today. Declared rather than hidden.

    THREE BUCKETS, NOT TWO, AND THE THIRD IS THE ONE THAT MATTERED. A run's children can be
    `[t, tab, t]` — the tab sits BETWEEN two text children of the SAME run. A two-bucket split
    put it in `after`, and since such a run is often the paragraph's only text-bearing run it
    then counted as "follows all the text" and was kept. Rendered, that is D06's table of
    contents: the tab emitted at the end, the page number glued to the title, and a forced
    line wrap. Caught by the fixture on 2026-09-01, having been missed by every count.

    Returns (before, between, after) as lists of the original child elements. `between` can
    never be placed truly, because the text on both sides of it has collapsed into one string.
    `rPr` is never salvaged: it is run PROPERTIES, and properties are branches 15-17's
    problem, not this branch's.
    """
    before, mid, after, seen_text = [], [], [], False
    for child in r:
        tag = child.tag
        if tag in (f'{W}t', f'{W}delText'):
            if seen_text:
                # More text after things we had provisionally called trailing: everything
                # banked so far sat BETWEEN text and cannot be placed.
                mid.extend(after)
                after = []
            seen_text = True
            continue
        if tag == f'{W}rPr':
            continue
        if tag == f'{W}br' and child.get(f'{W}type', '') != 'page':
            continue          # recreated from \n in en, exactly as before
        if tag == f'{W}lastRenderedPageBreak':
            # CLAUSE 3 AGAIN, AND THE INSTRUMENT FOUND IT. This tag is a CACHE, not
            # content: Word writes it to record where it last laid the page out, and
            # regenerates it on open. Salvaging it from a run whose text we are
            # REPLACING carries forward a break position measured against text that no
            # longer exists -- provably redundant, which is exactly what clause 3
            # licenses deleting.
            #
            # Measured 2026-09-01 by tools/apply_corpus_diff.py, which flagged it on
            # TEN of the thirteen frozen intermediates -- D05 alone went 1 -> 20 -- as
            # movement no register row predicted. It stays in the structural-only
            # whitelist, so a run we are NOT rebuilding keeps its cache untouched and
            # existing behaviour is unchanged there.
            continue
        (after if seen_text else before).append(child)
    return before, mid, after


# WHITESPACE WITH A POSITION, versus a POINTER that has none. The distinction was missing
# until Wouter read the rendered pages on 2026-09-01, and it is the whole reason clause 2 had
# to be narrowed.
#
# A `w:footnoteReference` works wherever in the paragraph it lands: it is a POINTER, and the
# footnote appears at the foot of the page regardless. A `w:tab` does not — it is whitespace
# whose entire meaning is WHERE it sits. Put it back in the wrong place and it does visible
# harm rather than none:
#
#   D06's table of contents: source runs are number, tab, title, tab, page number. Both tabs
#   returned at the paragraph END, so the page number stayed glued to the title exactly as
#   before AND two trailing tabs advanced past the right margin, forcing a line wrap. The
#   register had predicted precisely this and called it latent -- "on a row whose text already
#   reaches the right margin a trailing tab forces a wrap" -- and it was quoted in this file's
#   own comments while nothing tested for it.
#
#   D05: the same shape broke the line carrying the restored footnote anchor.
#
# SO A MISPLACED TAB IS WORSE THAN A MISSING ONE, measured on the page rather than argued.
# Wouter's decision, 2026-09-01: keep a tab only where its TRUE position survives the
# collapse; where it does not, DROP it, which is what the old code did, so the page is no
# worse than before. That is still the rule for every shape except one -- see
# `_toc_tab_offsets` below, which proves the position rather than assuming it.
#
# CORRECTED 2026-09-02, AND THE PARAGRAPH THAT STOOD HERE IS THE REASON THIS CORRECTION IS
# WRITTEN OUT RATHER THAN QUIETLY DELETED. It read:
#
#     AN EXACT PREFIX/SUFFIX SPLIT WAS CONSIDERED AND MEASURED FIRST, not dismissed: [...]
#     It fires on 4 of D06's 231 multi-fragment paragraphs and 12% corpus-wide, so it would
#     not have fixed the page in question. Recorded so nobody rediscovers it as an idea.
#
# THE DENOMINATOR IS THE WRONG POPULATION, and the sentence therefore told the next reader
# not to do the thing that works. Over all 231 multi-fragment paragraphs the affix test
# scores 18%; over THE 26 TABLE-OF-CONTENTS ENTRIES -- the population the fix is for -- it
# scores 100%, and D01's three TOC-shaped lookalikes score 0 of 3, so the rule arrives with
# its own negative control. That is `.claude/rules/`-adjacent house doctrine stated in
# CLAUDE.md 5.1: A PORTED CHECK IS A CHECK AGAINST A NEW POPULATION. Measure the population
# before porting the pattern -- and a figure that agrees with the one you expected is the
# moment to re-derive it, not to relax.
#
# A6 is untouched and still belongs to branch 16: it is glued bullets on D05, a different
# paragraph shape, and nothing here reaches it.
_POSITION_CRITICAL = (f'{W}tab', f'{W}br')


def _is_position_critical(child):
    """True if this run child's meaning depends on WHERE it sits, not merely on being present."""
    return child.tag in _POSITION_CRITICAL


def _run_is_only_position_critical(r):
    """True if everything this structural-only run carries is position-critical.

    A run holding a tab AND a drawing is not dropped: the drawing must survive. Only a run
    whose entire content is positional whitespace can be dropped for being unplaceable.
    """
    kids = [c for c in r if c.tag != f'{W}rPr']
    return bool(kids) and all(_is_position_critical(c) for c in kids)


_TOC_ATOMS = ('text', 'tab', 'text', 'tab', 'text')

# WHAT COUNTS AS A PAGE NUMBER -- three alternatives. The second and third were WIDENED IN ON
# 2026-09-02, on Wouter's decision, replacing a test that admitted arabic digits alone.
#
# THE DIGIT TEST WAS NEVER DECORATION. It is the only thing standing between the five-atom
# shape and any three-part tabbed line whose last part happens to survive translation -- a
# party grid, a cost table, a signature block. Widening it SPENDS part of that margin, so the
# widening has to buy the margin back by being stricter inside each alternative rather than
# looser across them. That is the whole design of what follows.
#
# THE TRAP, AND IT IS WHY THE ROMAN PATTERN IS THE LONG ONE. The obvious test is the character
# class `[ivxlcdm]+`. IT MATCHES THE ENGLISH WORD `civil` -- c, i, v, i, l are every one of
# them roman letters -- and `dill`, `lid` and `mill` besides. A character class is not a
# roman-numeral test; a WELL-FORMEDNESS test is, and it refuses `civil` because `IL` is not a
# legal pair. Uniform case is required on top of that and is tested in Python, because an
# inline `(?i:)` cannot say "all one case" and `Iv` is a page number in no house style.
#
# ONE RESIDUE, STATED RATHER THAN HIDDEN: `mix` is M + IX = 1009 and IS a well-formed roman
# numeral, so no roman test can refuse it without also refusing real numerals. It would have
# to arrive as the last atom of a TOC-shaped paragraph and survive translation unchanged.
#
# THE SEPARATORS ARE BUILT WITH chr() RATHER THAN TYPED. A literal en dash in a source line is
# invisible in review, indistinguishable from a hyphen at a glance, and one keystroke from
# silently becoming one -- and that failure would be a page number that stops being placed on
# documents nobody re-measures. The non-breaking hyphen is in the set because WORD INSERTS IT
# ITSELF, which is exactly the one a hand-typed class would miss.
#
# Every vector, admitted and refused, is proved in `temp/probe_page_number.py`; the twelve
# document-level shapes are `tests/test_toc_shapes.py`.
_PAGE_SEPARATORS = '-.' + chr(0x2010) + chr(0x2011) + chr(0x2013)
_PAGE_ARABIC = re.compile(r'\d+\Z')
_PAGE_ROMAN = re.compile(
    r'(?i:(?=[mdclxvi])m{0,3}(?:cm|cd|d?c{0,3})(?:xc|xl|l?x{0,3})(?:ix|iv|v?i{0,3}))\Z')
_PAGE_PREFIXED = re.compile('[A-Za-z]{1,2}[' + re.escape(_PAGE_SEPARATORS) + r']\d+\Z')


def _is_page_number(s):
    """True if `s` is a page number a table of contents could carry.

        arabic    4, 12, 147      the shape the placement rule was first measured on
        roman     iv, IV, xii     front matter -- upper or lower case, never mixed
        prefixed  A-3, B-12, A.3  schedules and annexes: one or two letters, a separator,
                                  then digits

    ALL THREE TRANSLATE TO THEMSELVES, and that is the only property `_toc_tab_offsets` needs
    of a page number. Nothing here is about what the number MEANS; it is about whether the
    same characters can be relied on to appear, unchanged, at the end of the English.
    """
    if _PAGE_ARABIC.match(s):
        return True
    if _PAGE_ROMAN.match(s):
        return s == s.lower() or s == s.upper()
    return bool(_PAGE_PREFIXED.match(s))


def _atoms_with_text(p):
    """The paragraph's content in document order as ('text', s) | ('tab', '') | ('br', '').

    TAB STOPS ARE EXCLUDED BY NOT DESCENDING INTO `pPr`. A `w:tab` inside `pPr/tabs` is a
    ruler position carrying the same tag name as a rendered tab, and summing the two is the
    naive iteration `.claude/rules/ooxml.md` names by example. ElementTree has no parent
    pointers, so the subtree is skipped rather than the parent tested.
    """
    out = []

    def walk(el):
        for child in el:
            tag = child.tag
            if tag == f'{W}pPr':
                continue
            if tag in (f'{W}t', f'{W}delText'):
                if child.text:
                    out.append(('text', child.text))
            elif tag == f'{W}tab':
                out.append(('tab', ''))
            elif tag == f'{W}br':
                out.append(('br', ''))
            else:
                walk(child)

    walk(p)
    return out


def _is_toc_shaped(orig_p):
    """True if the SOURCE paragraph is number / tab / title / tab / page number."""
    return tuple(k for k, _ in _atoms_with_text(orig_p)) == _TOC_ATOMS


def _lead_trim(s):
    """Drop exactly the LEADING whitespace `_strip_keeping_separators` would drop."""
    i = 0
    while i < len(s) and s[i].isspace() and s[i] not in _BOUNDARY_SEPARATORS:
        i += 1
    return s[i:]


def _trail_trim(s):
    """Drop exactly the TRAILING whitespace `_strip_keeping_separators` would drop."""
    j = len(s)
    while j > 0 and s[j - 1].isspace() and s[j - 1] not in _BOUNDARY_SEPARATORS:
        j -= 1
    return s[:j]


def _toc_tab_offsets(orig_p, en_text):
    """Where a table-of-contents entry's two tabs belong in `en_text`, or None.

    THE ONE PARAGRAPH SHAPE WHERE A BETWEEN-TEXT TAB'S POSITION IS PROVED RATHER THAN GUESSED,
    and the exception to the rule stated above it that such a tab must be dropped. It exists
    because Wouter read D06's rendered page 2 and said the table of contents was still wrong:
    every entry delivered as `1General provisions4` -- flat, no dot leader, no right-aligned
    page number -- because apply rebuilds a paragraph from ONE unbroken English string and
    both tabs sat between text atoms.

    Both boundaries are read off the SOURCE paragraph rather than off `en`:

        pre  = the source's text BEFORE its first tab   -- the clause number
        post = the source's text AFTER  its last tab    -- the page number

    and the rule fires only where BOTH still appear, unchanged, at the corresponding ends of
    the English. CLAUSE NUMBERS AND PAGE NUMBERS TRANSLATE TO THEMSELVES, which is why this
    is two exact string equalities and not a similarity score. Measured on D06's 26 entries:
    26/26 on the prefix, 26/26 on the trailing digits, 26/26 non-overlapping; and 0/3 on
    D01's three TOC-shaped paragraphs, which are ordinary numbered prose -- so the negative
    control is in the corpus, not invented.

    WHY THE OFFSET IS NOT `len(runs[0]["text"])`, which is what the first specification said.
    A RUN MAY CARRY TEXT ON BOTH SIDES OF A TAB: children `[t, tab, t]` make `runs[0]` span
    the tab, so that offset places the first tab AFTER THE TITLE while the atom sequence and
    the tab count both still look correct. Same population, same 26/26, wrong page. Reading
    the source's own tab positions cannot make that mistake, and the two forms were measured
    side by side before this one was adopted: identical offsets on all 26.

    WHERE ANY CONDITION FAILS, RETURN None AND THE CALLER DROPS THE TAB -- the pre-existing
    behaviour, so an entry this cannot prove is no worse off than before. A rule that fires on
    everything would pass every assertion about the entries it gets right, so the decline is
    counted and printed beside the results (CLAUDE.md 5.9: a language-dependent check must
    announce what it is doing rather than degrade to a confident wrong answer).

    NOT APPLIED ON THE TRACKED-CHANGE PATH, deliberately: that path is a different rebuild in
    `apply_trackchanges_inplace`, and widening a fix past the evidence it was measured on is
    how a branch stops being reviewable.
    """
    atoms = _atoms_with_text(orig_p)
    if tuple(k for k, _ in atoms) != _TOC_ATOMS:
        return None
    # TRIMMED ON THE OUTER EDGES ONLY, AND THIS IS A CORRECTION MADE 2026-09-02 ON MEASURING
    # TWELVE TOC SHAPES RATHER THAN ONE. `en_text` has been through
    # `_strip_keeping_separators`, so the paragraph's outermost whitespace is already gone from
    # it -- while `pre` and `post` come from the SOURCE and still carry theirs. Comparing them
    # untrimmed made the rule fail on a page-number run written `"5 "` or a number run written
    # `" 5"`, which is ordinary authoring and says nothing about whether the boundary is
    # provable. D06 has none of it (0 of 26 entries differ under the two strips), so THE CORPUS
    # COULD NOT HAVE SHOWN THIS -- it is one document's house style, and a synthetic sweep is
    # the only instrument that reaches the question. INNER edges are NOT trimmed: whitespace
    # next to the tab is interior to `en_text` and is part of the boundary.
    pre, post = _lead_trim(atoms[0][1]), _trail_trim(atoms[4][1])
    # A PAGE NUMBER, NOT MERELY A TRAILING RUN. Without this, any three-part tabbed line whose
    # last part happened to survive translation would qualify -- a party grid, a cost table.
    #
    # WIDENED 2026-09-02, AND THE SENTENCE THAT STOOD HERE RECORDED THE OPPOSITE DECISION. It
    # read: "Deliberately EXCLUDES a roman numeral (front matter) and a prefixed number such
    # as `A-3` (schedules), both of which also translate to themselves and are therefore
    # placeable in principle; widening to them is a decision, not an oversight, and it is
    # recorded as one in `tests/test_toc_shapes.py`." IT WAS A DECISION, it was put to Wouter
    # with the twelve-shape sweep that raised it, and he took it the other way. Kept rather
    # than deleted, because the next reader is owed the fact that the narrower rule was
    # chosen once on purpose. `_is_page_number` above holds the three forms and their traps.
    if not _is_page_number(post.strip()):
        return None
    if not pre or not en_text.startswith(pre) or not en_text.endswith(post):
        return None
    a, b = len(pre), len(en_text) - len(post)
    # NON-OVERLAPPING, OR THE TWO TABS WOULD CROSS. Cheap to test and impossible to see later.
    return (a, b) if a < b else None


def _source_between_tab_rprs(orig_p):
    """SUB-STEP 18.5 (b): the run properties (an rPr element, or None) of each rendered tab in the SOURCE paragraph
    that sits between two pieces of non-blank text, in document order.

    Read as `_atoms_with_text` reads - `pPr` not entered, so a tab STOP is never counted, and deleted text counts as
    text - with each tab's own run remembered, because the property that matters (an underline drawing a line to
    sign on) is on the tab's run, not on the paragraph.
    """
    seq = []

    def walk(el, rpr):
        for child in el:
            tag = child.tag
            if tag in (f'{W}pPr', f'{W}rPr'):
                continue
            if tag == f'{W}r':
                walk(child, child.find(f'{W}rPr'))
            elif tag in (f'{W}t', f'{W}delText'):
                if child.text:
                    seq.append(('text', child.text))
            elif tag == f'{W}tab':
                seq.append(('tab', rpr))
            elif tag == f'{W}br':
                seq.append(('br', None))
            else:
                walk(child, rpr)

    walk(orig_p, None)
    texts = [i for i, (k, s) in enumerate(seq) if k == 'text' and s.strip()]
    if len(texts) < 2:
        return []
    return [v for i, (k, v) in enumerate(seq) if k == 'tab' and texts[0] < i < texts[-1]]


def _en_between_tab_offsets(en_text):
    """SUB-STEP 18.5 (b): the offset in `en_text` of each authored tab with non-blank text on both sides."""
    return [i for i, ch in enumerate(en_text)
            if ch == '\t' and en_text[:i].strip() and en_text[i + 1:].strip()]


def _insert_separators(en_text, segments, offsets):
    """Put a literal tab at each offset in `en_text`, and move `segments` with it.

    NOTHING NEW EMITS ANYTHING. The segment loop already converts a `\\t` in `en` into a
    `<w:tab/>` -- that is the device F31(a) records the D01 operator finding by reading this
    file -- so placing a tab is inserting the character the loop already understands.

    THE OFFSET MAP IS THE ONE PIECE OF ARITHMETIC HERE: a boundary at `pos` moves to
    `pos + count(o <= pos)`, applied to BOTH `start` and `end`. That puts each inserted tab
    inside the segment on its LEFT and leaves the list contiguous and non-overlapping, so no
    tab lands in a gap between segments -- which would emit nothing at all, since the loop
    only ever slices what a segment covers. `segments` may BE the entry's own `en_runs`, so
    every dict is copied rather than mutated.
    """
    n = len(en_text)
    for o in sorted(offsets, reverse=True):
        en_text = en_text[:o] + '\t' + en_text[o:]

    def moved(pos):
        return pos + sum(1 for o in offsets if o <= pos)

    out = []
    for seg in segments:
        moved_seg = dict(seg)
        moved_seg['start'] = moved(seg.get('start', 0))
        moved_seg['end'] = moved(seg.get('end', n))
        out.append(moved_seg)
    return en_text, out


# =========================================================================================
# THE CONTAINER INVENTORY — BRANCH 7, option 1's second half.
#
# "The reading and the writing halves must share one explicit, tested inventory, and anything
# outside it must fail loudly rather than ship silently." Three instances were known when
# that rule replaced a list of special cases; measured on 2026-09-08 through this very
# script, over 20 shapes with every expectation written down first, THE CLASS IS TWELVE:
# every one of `sdt`, `smartTag`, `customXml`, `dir` and `bdo` stranded its text, and
# `w:ruby` was destroyed outright.
#
# THE INVENTORY IS "SHARED" BY BEING STATED IN BOTH SCRIPTS AND CHECKED, because the
# 2026-08-05 decision rules out a shared library. extract_paragraphs.py carries the identical
# tuple and tests/test_container_inventory.py asserts the two copies are equal, so a widening
# on one side that is forgotten on the other fails a check rather than shipping.
#
# WHY EACH GROUP IS WHERE IT IS:
#
#   RECURSE   these hold runs and their text belongs to the paragraph, so the rebuild must go
#             inside them. `w:hyperlink` was already handled (A-iii, branch 6); the other
#             five were not, and all five failed identically.
#   DECLINED  `w:fldSimple` holds runs too, and it is deliberately NOT rebuilt. Extraction
#             folds its cached result into `text`, so the English carries the number AND the
#             field renders it again -- A9's DUPLICATION in the one form clause 3 cannot see,
#             because that clause reads the fldChar/instrText skeleton and this is a different
#             element. Clause 3 was narrowed to the REF family on a corpus measurement and
#             widening it here would reopen that, so this is a declared row and a pinned test,
#             not a silent omission.
#   TC        the tracked-change fast path claims any paragraph holding one of these
#             (has_track_changes uses `.//`), and it was measured CLEAN on them -- it
#             distributes the English across their w:t rather than rebuilding. An inventory
#             that also claimed them would double-handle 220 w:ins and 108 w:del across six
#             corpus documents.
#   INERT     legitimate children of w:p that carry no translatable text of their own.
#
# THE MEASURED POPULATION, and it is why the refusal below is safe. Across all 52
# WordprocessingML parts of 10 of the 11 corpus documents -- the eleventh is a legacy binary
# .doc and was not opened, so this is a denominator of 10 -- the COMPLETE set of non-run
# children of `w:p` is: pPr, ins, del, proofErr, commentRangeStart, commentRangeEnd,
# bookmarkStart, bookmarkEnd, sdt, smartTag. Exactly three carry text: ins 188, sdt 6,
# smartTag 1. THERE IS NO MATH ANYWHERE, which is the shape that would otherwise make the
# refusal fire on input the operator cannot change -- m:oMath is in EG_PContent and can hold
# runs. It is listed as INERT rather than left unknown so that a document carrying one gets a
# named decline instead of a block.
_CONTAINER_RECURSE = ('hyperlink', 'sdt', 'smartTag', 'customXml', 'dir', 'bdo')
_CONTAINER_DECLINED = ('fldSimple',)
_CONTAINER_TC = ('ins', 'del', 'moveFrom', 'moveTo')
_PARA_CHILD_INERT = (
    'pPr', 'r', 'bookmarkStart', 'bookmarkEnd', 'commentRangeStart', 'commentRangeEnd',
    'proofErr', 'permStart', 'permEnd', 'subDoc', 'oMath', 'oMathPara', 'AlternateContent',
    'customXmlInsRangeStart', 'customXmlInsRangeEnd', 'customXmlDelRangeStart',
    'customXmlDelRangeEnd', 'customXmlMoveFromRangeStart', 'customXmlMoveFromRangeEnd',
    'customXmlMoveToRangeStart', 'customXmlMoveToRangeEnd',
    'moveFromRangeStart', 'moveFromRangeEnd', 'moveToRangeStart', 'moveToRangeEnd',
    'sdtPr', 'sdtEndPr', 'smartTagPr', 'fldSimplePr', 'rPr',
)
_CONTAINER_KNOWN = (_CONTAINER_RECURSE + _CONTAINER_DECLINED + _CONTAINER_TC
                    + _PARA_CHILD_INERT)


def _local(tag):
    """The local name of an lxml tag, namespace discarded."""
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def _run_hosts(child):
    """The element(s) inside `child` whose OWN children are runs, or () if it is not a
    container we recurse into.

    `w:sdt` is the one that is not itself the host: its runs live under `w:sdtContent`, with
    `w:sdtPr` and `w:sdtEndPr` as siblings. Every other listed container holds its runs
    directly. Returning a tuple rather than one element keeps the caller from having to know
    which is which.
    """
    name = _local(child.tag)
    if name not in _CONTAINER_RECURSE:
        return ()
    if name == 'sdt':
        return tuple(g for g in child if _local(g.tag) == 'sdtContent')
    return (child,)


def _holds_text_bearing_run(el):
    """True if `el` contains a w:r carrying text. Recursive: nesting is legal."""
    for r in el.iter(f'{W}r'):
        if _run_is_text_bearing(r):
            return True
    return False


# PHASE 3, SUB-STEPS 3.13 AND 3.14 - THE PLACE OF A LINK, A COMMENT AND A FOOTNOTE MARK (registers A8, A29, A1).
# All of a paragraph's English goes in at its first text, so a link in mid-sentence was emptied and dropped, a
# comment's range closed behind the words it questions, and a footnote's mark slid to the paragraph's end. Where
# the operator's spans name the source runs they translate (`source_run`), the place is known: the link goes back
# round its own span, and each mark beside the span of the run it stood beside. Where none does, the paragraph is
# built as before (the ruling of 2026-09-01: a mark is kept wherever it lands) and the delivered check names it.
_RANGE_MARKS = ('commentRangeStart', 'commentRangeEnd')
_REFERENCE_MARKS = ('commentReference', 'footnoteReference', 'endnoteReference')


def _source_anchors(orig_p):
    """(marks, links) of the source paragraph, read before the rebuild. marks: (name, w:id, the listed run before it
    or None, the listed run after it or None), for those standing directly in the paragraph or in one of its runs;
    links: (a copy of each w:hyperlink emptied of children, the listed runs inside it), only where the link holds
    nothing but text runs. Runs are counted as extraction lists them in `runs`."""
    listed = {id(r): k for k, (r, _t) in enumerate(_source_runs_listed(orig_p))}
    marks, links, seen = [], [], None
    for child in orig_p:
        name = _local(child.tag)
        runs = [listed[id(r)] for r in child.iter(f'{W}r') if id(r) in listed]
        if name in _RANGE_MARKS:
            marks.append([name, child.get(f'{W}id'), seen, None])
        elif name == 'r':
            if runs:
                for m in marks:
                    m[3] = runs[0] if m[3] is None else m[3]
            for el in child:
                if _local(el.tag) in _REFERENCE_MARKS:
                    marks.append([_local(el.tag), el.get(f'{W}id'), runs[-1] if runs else seen, None])
        elif runs:
            for m in marks:
                m[3] = runs[0] if m[3] is None else m[3]
            if name == 'hyperlink' and all(
                    c.tag == f'{W}r' and all(_local(x.tag) in ('rPr', 't') for x in c) for c in child):
                shell = ET.Element(child.tag, dict(child.attrib))
                links.append((shell, set(runs)))
        if runs:
            seen = runs[-1]
    return [tuple(m) for m in marks], links


def _place_anchors(orig_p, anchors, by_run):
    """Put the links and marks `_source_anchors` read back at their own English. `by_run` is {listed run: the new runs
    of the spans naming it}. Only new runs standing directly in the paragraph are used. Returns how many moved."""
    marks, links = anchors
    here = list(orig_p)
    by_run = {k: [r for r in rs if r in here] for k, rs in by_run.items()}
    by_run = {k: rs for k, rs in by_run.items() if rs}
    moved = 0
    for shell, runs in links:
        mine = [r for k in sorted(runs) for r in by_run.get(k, ())]
        kids = list(orig_p)
        at = sorted(kids.index(r) for r in mine)
        # the source link itself still there (it held the paragraph's first text), or its spans apart: as built
        if not at or at != list(range(at[0], at[0] + len(at))) \
                or any(c.tag == shell.tag and dict(c.attrib) == dict(shell.attrib) for c in kids):
            continue
        for pos in at:
            orig_p.remove(kids[pos])
            shell.append(kids[pos])
        orig_p.insert(at[0], shell)
        moved += 1

    def top(run):
        return next((k for k, c in enumerate(orig_p) if c is run or any(x is run for x in c)), None)

    def find(name, mark_id):
        for k, c in enumerate(orig_p):
            if name in _RANGE_MARKS:
                if c.tag == f'{W}{name}' and c.get(f'{W}id') == mark_id:
                    return k, c
            elif c.tag == f'{W}r' and any(x.tag == f'{W}{name}' and x.get(f'{W}id') == mark_id for x in c) \
                    and not _run_is_text_bearing(c):
                return k, c
        return None, None

    ends = {i: b for n, i, b, _a in marks if n == 'commentRangeEnd'}
    starts = {i: a for n, i, _b, a in marks if n == 'commentRangeStart'}
    tail = {}
    for name, mark_id, before, after in marks:
        if name == 'commentRangeStart':
            ready = after in by_run and ends.get(mark_id) in by_run and after <= ends[mark_id]
            run = by_run[after][0] if ready else None
        elif name == 'commentRangeEnd':
            ready = before in by_run and starts.get(mark_id) in by_run and starts[mark_id] <= before
            run = by_run[before][-1] if ready else None
        else:
            run = by_run[before][-1] if before in by_run else None
        if run is None:
            continue
        _k, el = find(name, mark_id)
        if el is None:
            continue
        orig_p.remove(el)
        if name == 'commentRangeStart':
            orig_p.insert(top(run), el)
        else:                                   # several marks after one run keep the source's order
            last = tail.get(id(run), run)
            orig_p.insert(next(k for k, c in enumerate(orig_p) if c is last or any(x is last for x in c)) + 1, el)
            tail[id(run)] = el
        moved += 1
    return moved


def _refuse_unlisted_containers(orig_p, idx):
    """FAIL LOUDLY on a container nothing has listed, and ONLY where text would be stranded.

    Option 1's rule in as many words: anything outside the inventory must fail loudly rather
    than ship silently. The scope is the whole point, and CLAUDE.md 5.9 is why -- a gate can
    be right in mechanism and wrong in scope, and the test is whether a COMPLIANT WAY OUT
    exists. The source is the client's own document, so the operator cannot delete an element
    to satisfy a checker. Therefore:

      * an unlisted element carrying NO text-bearing run is left alone. There is nothing to
        strand, and refusing would be refusing correct input -- which is exactly what branch
        6's first offset guard did before its scope was fixed.
      * an unlisted element that DOES carry text gets a block, because the alternative is the
        failure this branch exists to end: source-language text on a delivered page, past
        every gate. The sanctioned exit is branch 4's exception channel, and the message says
        so rather than leaving the operator to improvise.
    """
    unlisted = []
    for child in orig_p:
        if _local(child.tag) in _CONTAINER_KNOWN:
            continue
        if _holds_text_bearing_run(child):
            unlisted.append(_local(child.tag))
    if not unlisted:
        return
    names = ', '.join(f'<w:{n}>' for n in sorted(set(unlisted)))
    raise RuntimeError(
        "SKILL GATE FIRED - INTENTIONAL BLOCK, NOT A SCRIPT ERROR.\n"
        f"  Paragraph idx {idx} holds {names}, which is not in the container inventory,\n"
        "  and it carries text. Putting the English back rebuilds only the runs this script\n"
        "  knows how to reach, so that text would stay in the SOURCE LANGUAGE on the\n"
        "  delivered page - and every existing gate would report the document clean,\n"
        "  because the text is present in the package and merely unreachable.\n"
        "\n"
        "  This is finding A16/N1's class. Three text-bearing containers were known when the\n"
        "  rule 'stop listing containers' was written; the measured class is twelve.\n"
        "\n"
        "  DO NOT work around this by deleting the element from the source: the source is the\n"
        "  client's document and it is evidence.\n"
        "\n"
        "  FIX: add the element to _CONTAINER_RECURSE in this script AND to the identical\n"
        "  tuple in extract_paragraphs.py, with a synthetic fixture that reproduces the\n"
        "  stranding first - or, if it must ship now, use the sanctioned exception channel\n"
        "  (rule 5a/5b) and disclose the untranslated span in the delivery notes.")


def _text_span(container):
    """(first, last) child index of this container's text-bearing children, or (None, None).

    All of a container's text collapses into ONE rebuilt block at the first of these, so these
    two indices are what decide whether a positional child can still be put on the correct
    side of the text.

    BRANCH 7 WIDENED THIS FROM `w:r` TO "a run OR a listed container holding a run", and the
    reason is clause 2's limit rather than the remnant. A tab sitting before an inline content
    control used to count as being before the paragraph's first text, because the control's
    text was invisible here -- so the tab was kept at a position the collapsed English no
    longer justifies. The span has to see all the text the rebuild is about to move.
    """
    first = last = None
    for i, child in enumerate(container):
        texty = (child.tag == f'{W}r' and _run_is_text_bearing(child))
        if not texty and _run_hosts(child):
            texty = _holds_text_bearing_run(child)
        if texty:
            if first is None:
                first = i
            last = i
    return first, last


def _wrap_salvaged(children, template_rpr):
    """Wrap salvaged non-text children in fresh runs so the XML stays valid.

    A <w:tab/> or a <w:footnoteReference/> is only legal inside a <w:r>. The run's OWN rPr is
    copied where it had one -- not the paragraph template's. That distinction matters: A18
    records that borrowing whichever run happens to carry an explicit rPr systematically
    selects the run that DIFFERS from the paragraph default, and can make a property SPREAD
    across a whole clause. Copying a child's own run properties cannot do that.
    """
    out = []
    for child in children:
        run = ET.Element(f'{W}r')
        if template_rpr is not None:
            run.append(copy.deepcopy(template_rpr))
        run.append(copy.deepcopy(child))
        out.append(run)
    return out


# CLAUSE 3 IS RESTRICTED TO THE CROSS-REFERENCE FAMILY, AND THE RESTRICTION IS THE POINT.
# A9's evidence is REF-FIELD skeletons on D06, and "drop the skeleton when its cached result
# is consumed" applied to EVERY field type would freeze a `PAGE`, `NUMPAGES`, `DATE`, `TIME`
# or `SEQ` field at whatever value happened to be cached -- a regression the evidence never
# licensed, on a defect nobody reported.
#
# MEASURED ACROSS THE WHOLE CORPUS BEFORE NARROWING IT (2026-09-01): the only fields carrying
# a cached result anywhere in the eleven documents are D06's 45 REF fields. So this guard
# changes nothing measurable today -- it exists for the document that is not in the corpus,
# which is the difference between fixing the caller that bit you and fixing the class.
_DELETABLE_FIELD_KEYWORDS = ('REF', 'PAGEREF', 'NOTEREF')
_FIELD_KEYWORD_RX = re.compile(r'^\s*([A-Za-z]+)')


def _consumed_field_runs(container):
    """Runs of a `fldChar` field whose CACHED RESULT is text-bearing — finding A9.

    CLAUSE 3, AND THE ONLY DELETION IN OPTION 1. A field is a SEQUENCE of runs, not one
    element: `begin`, the `instrText` instruction, `separate`, the cached result, `end`.
    Extraction folds the cached result into `text`, so the operator's English legitimately
    contains the number; apply then consumed that run and PRESERVED the skeleton, because
    `fldChar` and `instrText` are both whitelisted. Word and LibreOffice re-evaluate the
    now-empty skeleton on open and print the value a SECOND time.

    D06: 42 paragraphs, six of which also resurrected the literal string "Error: Reference
    source not found". Caught only by rendering -- `validate_apply` polices MISSING tokens and
    never EXTRA ones, the remnant scan looks for source language, `quality_check` has no
    duplicated-cross-reference rule, and `verify_diligence` reported OVERALL PASS. And no
    lever in paragraphs.json could fix it, because the offending runs are precisely the ones
    apply is designed to preserve -- so the step documents' prescribed remedy ("fix the JSON
    and re-run Step 5") could not work.

    WHAT THE DELETION COSTS, stated rather than buried: the cross-reference stops being a
    LIVE field and becomes static text, so it no longer auto-updates. That is the trade the
    register prescribes, and it is the right way round -- a number printed twice is a defect
    a reader sees, and a number that does not auto-update in a translated deliverable is not.

    ONLY WHERE THE RESULT IS ACTUALLY CONSUMED. A field with no cached result -- a bare
    `PAGE`, a field never evaluated -- has nothing folded into `text`, so its skeleton is the
    only copy of the instruction and is preserved untouched. Nesting is tracked by depth, and
    an unterminated field is preserved rather than guessed at.
    """
    out, current, depth, has_result, kw = set(), [], 0, False, None
    for child in container:
        if child.tag != f'{W}r':
            continue
        kinds = [c.get(f'{W}fldCharType', '') for c in child if c.tag == f'{W}fldChar']
        if 'begin' in kinds:
            if depth == 0:
                current, has_result, kw = [], False, None
            depth += 1
            current.append(child)
        elif depth > 0:
            current.append(child)
            if kw is None:
                for c in child:
                    if c.tag == f'{W}instrText' and c.text:
                        m = _FIELD_KEYWORD_RX.match(c.text)
                        if m:
                            kw = m.group(1).upper()
                        break
            if 'end' in kinds:
                depth -= 1
                if depth == 0:
                    if has_result and kw in _DELETABLE_FIELD_KEYWORDS:
                        out.update(current)
                    current, has_result, kw = [], False, None
            elif _run_is_text_bearing(child):
                has_result = True
    return out

def extract_header(xml_text):
    """Extract XML declaration and root element opening tag from raw XML text."""
    m = re.match(r'(<\?xml[^?]*\?>\s*<w:document[^>]*>)', xml_text, re.DOTALL)
    return m.group(1) if m else None

def build_text_index(orig_paras):
    """Build a mapping from normalized Italian text to list of (paragraph_index) in order."""
    text_to_indices = {}
    for i, p in enumerate(orig_paras):
        text = normalize_text(get_paragraph_text(p))
        if text:
            if text not in text_to_indices:
                text_to_indices[text] = []
            text_to_indices[text].append(i)
    return text_to_indices

def find_match(entry_text, text_to_indices, used_indices, entry_idx):
    """Find the best matching original paragraph for a given Italian text.

    Strategy:
    1. Exact match on normalized text
    2. Prefix match (first 30 chars) for texts that might have been truncated
    3. For duplicate texts, use positional order (closest to expected idx)
    """
    norm = normalize_text(entry_text)

    if not norm:
        return None

    # Try exact match
    if norm in text_to_indices:
        candidates = [i for i in text_to_indices[norm] if i not in used_indices]
        if candidates:
            # Pick the one closest to expected position
            return min(candidates, key=lambda x: abs(x - entry_idx))

    # Try prefix match (first 30 chars)
    prefix = norm[:30]
    if len(prefix) >= 10:
        for text, indices in text_to_indices.items():
            if text.startswith(prefix):
                candidates = [i for i in indices if i not in used_indices]
                if candidates:
                    return min(candidates, key=lambda x: abs(x - entry_idx))

    return None

def find_deleted_match(entry, orig_paras, used_indices):
    """The source paragraph of an entry whose whole text is a tracked deletion (register A32). It has no visible text
    to match on, so it is found by its DELETED text, the one nearest its own place first; a paragraph with visible
    text, or with no deletion, is never a candidate. None where nothing fits."""
    want = normalize_text(_entry_deleted_text(entry))
    if not want:
        return None
    fits = [i for i, p in enumerate(orig_paras) if i not in used_indices and not get_paragraph_text(p)
            and normalize_text(''.join(dt.text or '' for dt in p.iter(f'{W}delText'))) == want]
    return min(fits, key=lambda i: abs(i - entry.get('idx', 0))) if fits else None


def _entry_deleted_text(entry):
    return entry.get('deleted_text') or ''.join(s.get('text') or '' for s in entry.get('tc_segments') or [])


def _doc_has_tracked_changes(paragraphs_json_path):
    """Return True if any paragraph entry in paragraphs.json carries
    tracked-change metadata (has_track_changes, tc_segments, or
    en_segments). Used to gate the TC-only pre-apply validators."""
    try:
        with open(paragraphs_json_path, 'r', encoding='utf-8') as f:
            entries = json.load(f)
    except (OSError, json.JSONDecodeError):
        return False
    for e in entries:
        if not isinstance(e, dict):
            continue
        if e.get('has_track_changes'):
            return True
        if e.get('tc_segments') or e.get('en_segments'):
            return True
    return False

# The truncated-install sentinel. All twenty scripts in the tree exit 3 when their
# own integrity check fires, and that is the one condition SKILL.md rule 6 says must
# STOP the run. It is a shared constant rather than a literal at each test, because
# the defect below was a magic number in one place disagreeing with a magic number in
# another.
_INTEGRITY_EXIT = 3

# A CHILD THAT DIED ON A PYTHON ERROR, told by the crash report the interpreter itself
# writes: a runtime traceback's header, or -- for a script too damaged to start, which
# prints no header -- its `File "...", line N` line. Colour codes, which a forced-colour
# terminal wraps that line in, are stripped first. Register C29.
_CRASH_FILE_LINE = re.compile(r'[\s|]*File ".*", line \d+')
_COLOUR_CODE = re.compile(chr(27) + r'\[[0-9;]*m')


def _died_on_traceback(err):
    for line in _COLOUR_CODE.sub('', err).splitlines():
        if 'Traceback (most recent call last):' in line or _CRASH_FILE_LINE.match(line):
            return True
    return False


def _run_validator(label, args, block_codes=None):
    """Invoke a validator subprocess; raise RuntimeError on block.
    block_codes={set} or None (any non-zero blocks).
    Exit 3 — a truncated install — blocks unconditionally, whatever block_codes says,
    and so does a crash (C29)."""
    import subprocess
    print(f"\n{'=' * 60}\n[apply] auto-running {label}\n{'=' * 60}", flush=True)
    # C29: the child writes apply's own character set, escaping what that set cannot
    # hold, so a finding prints on any console. Its error stream is kept, to tell a crash
    # from a gate, and written out unchanged when it ends -- every validator writes it
    # last, so the operator reads the same order.
    enc = getattr(sys.stdout, 'encoding', None) or 'utf-8'
    result = subprocess.run(args, stderr=subprocess.PIPE,
                            env=dict(os.environ, PYTHONIOENCODING=f'{enc}:backslashreplace'))
    rc = result.returncode
    err = result.stderr.decode(enc, errors='replace')
    if err and sys.stderr is not None:
        sys.stderr.write(err)
        sys.stderr.flush()

    # EXIT 3 BLOCKS UNCONDITIONALLY, AND IS TESTED BEFORE ANYTHING ELSE.
    #
    # This is the one condition SKILL.md says must stop the run, and it was the one
    # being waved through. Both of the calls below pass block_codes={2}, while
    # validate_en_runs.py and validate_translations.py each exit 3 when their OWN
    # integrity check fires — so a sub-validator that had detected its own
    # truncation fell into the `elif rc != 0` branch and printed
    # "returned WARN (exit 3). Continuing." Detection worked perfectly; the caller
    # threw it away. That is goal (iv) failing at the point of USE rather than at
    # install, and it is why this test is first rather than folded into block_codes.
    #
    # THE MESSAGE IS DELIBERATELY NOT THE GATE MESSAGE. SKILL.md rule 6 records that
    # a truncated install arrives "wearing the costume of an intentional gate", and
    # the remedy is the opposite of a gate's: re-install. Telling the operator to fix
    # the input here would send them to re-author paragraphs.json, which cannot help
    # and which rule 6 forbids — the input is not the problem.
    if rc == _INTEGRITY_EXIT:
        raise RuntimeError(
            f"FILE INTEGRITY — THE INSTALL IS TRUNCATED. This is NOT a gate and "
            f"NOT an input problem. {label} exited {rc}, the sentinel a script "
            f"returns when its own integrity check fires. Apply aborted. SKILL.md "
            f"rule 6 governs and rule 5 does not: STOP and re-install the skill "
            f"from the .skill / .zip archive, then re-run the affected step. Do "
            f"NOT edit paragraphs.json, do NOT pass an override flag, and do not "
            f"treat this as a gate to be satisfied — no change to the input can "
            f"repair a truncated script."
        )

    # A CRASH BLOCKS UNCONDITIONALLY TOO, AND IT IS NOT A GATE EITHER (C29). A validator
    # that died on an unhandled error exits 1 -- the scanner's own block code, and a WARN
    # under block_codes={2}, where apply carried on past a check that never finished. Its
    # checks never ran, so no change to the input can satisfy it: rule 6's, never rule 5's.
    if rc != 0 and _died_on_traceback(err):
        raise RuntimeError(
            f"VALIDATOR CRASHED — NOT A GATE. {label} died on a Python error "
            f"(exit {rc}, its traceback above), so its checks never ran. A broken "
            f"install or a bug in the skill, not an input problem. Apply aborted. "
            f"SKILL.md rule 6 governs and rule 5 does not: STOP and re-install the "
            f"skill from the .skill / .zip archive, then re-run apply; a crash that "
            f"survives a re-install is a bug — report it with the traceback. Do NOT "
            f"edit paragraphs.json and do NOT pass an override flag."
        )

    if block_codes is None:
        if rc != 0:
            raise RuntimeError(
                f"SKILL GATE FIRED — INTENTIONAL BLOCK, NOT A SCRIPT ERROR. "
                f"{label} returned exit code {rc}. Apply aborted by design; "
                f"the script is working as intended. Read the gate's "
                f"explanation above (printed by {label}), fix paragraphs.json "
                f"or run with the gate's documented override flag, then re-run "
                f"apply. Do NOT work around this by calling textmatch_apply() "
                f"from a wrapper that skips gates — doing so silently ships "
                f"output below the quality the skill is designed to deliver."
            )
    else:
        if rc in block_codes:
            raise RuntimeError(
                f"SKILL GATE FIRED — INTENTIONAL BLOCK, NOT A SCRIPT ERROR. "
                f"{label} returned exit code {rc} (BLOCK). Apply aborted by "
                f"design. Read the gate's explanation above (printed by "
                f"{label}), fix the underlying issue, then re-run."
            )
        elif rc != 0:
            print(f"\n[apply] {label} returned WARN (exit {rc}). Continuing.")

def textmatch_apply(orig_docx_path, paragraphs_json_path, output_xml_path,
                    allow_bold_loss=False):
    """Apply translations using text matching. Auto-invokes the six
    mandatory validators: the Step 3 read receipt first, en_runs and translations before
    applying, segment_shapes and reject_all too on a tracked-change document, validate_apply
    after."""
    scripts_dir = os.path.dirname(os.path.abspath(__file__))

    # Pre-apply, FIRST: skill Step 3's read receipt (register C26) - Step 5 does not start
    # without one that matches. Codes 1 and 2 block, so the banner says to fix the underlying
    # issue: this gate has no override flag, and its input is the receipt, not
    # paragraphs.json. Exit 3 and a crash read as the install, as for every check here.
    _run_validator(
        'lexicon_compliance.py --check-read-receipt (pre-apply read receipt)',
        [sys.executable,
         os.path.join(scripts_dir, 'lexicon_compliance.py'),
         paragraphs_json_path,
         '--check-read-receipt'],
        block_codes={1, 2},
    )

    # Pre-apply: en_runs gate (extracted to validate_en_runs.py).
    en_runs_args = [sys.executable,
                    os.path.join(scripts_dir, 'validate_en_runs.py'),
                    paragraphs_json_path]
    if allow_bold_loss:
        en_runs_args.append('--allow-bold-loss')
    _run_validator(
        'validate_en_runs.py (pre-apply en_runs gate)',
        en_runs_args,
        block_codes={2},
    )

    # Pre-apply: validate_translations (final pass: refuses any translated
    #  paragraph skill Step 4b never validated - Hard Rule 3, register C5).
    _run_validator(
        'validate_translations.py (final pre-apply pass)',
        [sys.executable,
         os.path.join(scripts_dir, 'validate_translations.py'),
         paragraphs_json_path,
         '--final-pass'],
        block_codes={2},
    )

    # Pre-apply (TC docs only): segment_shapes + reject_all.
    if _doc_has_tracked_changes(paragraphs_json_path):
        _run_validator(
            'validate_segment_shapes.py (pre-apply, TC docs)',
            [sys.executable,
             os.path.join(scripts_dir, 'validate_segment_shapes.py'),
             paragraphs_json_path,
             '--strict'],
        )
        _run_validator(
            'validate_reject_all.py (pre-apply, TC docs)',
            [sys.executable,
             os.path.join(scripts_dir, 'validate_reject_all.py'),
             paragraphs_json_path],
        )

    # Read original document.xml
    with zipfile.ZipFile(orig_docx_path) as zf:
        orig_bytes = zf.read('word/document.xml')
        # SUB-STEP 16.3: the source's styles, read once, so bold and italic are written only where needed.
        cascade = read_style_cascade(zf) if read_style_cascade is not None else None
    if read_style_cascade is None:
        print("  Styles: extract_paragraphs.py is missing beside this script (a partial install) - bold and "
              "italic written as an explicit flag on every run, as before sub-step 16.3")
    elif cascade is None:
        print("  Styles: the source's styles part cannot be read - bold and italic written as an explicit flag "
              "on every run, as before sub-step 16.3")

    # Dynamically register whatever xmlns prefixes the source document actually
    # uses. This MUST happen before ET.fromstring, or ET will assign synthetic
    # prefixes like ns3:/ns4: at serialization time for namespaces it doesn't
    # know, and those end up undeclared once we restore the original header.
    register_document_namespaces(orig_bytes)
    # PHASE 5: the source's space at the edge of a tracked change is put back onto a translation that dropped it - but
    # Chinese and Japanese write none between words, so into those the text stands as it was authored.
    restore_edges = declared_target(paragraphs_json_path) not in UNSPACED_TARGETS

    orig_header = extract_header(orig_bytes.decode('utf-8'))
    orig_root = ET.fromstring(orig_bytes)
    orig_body = orig_root.find(f'{W}body')
    # IMPORTANT: use recursive search to include paragraphs nested inside tables,
    # text boxes, and other container elements — not just direct children of w:body.
    # The extraction script (extract_paragraphs.py) uses root.iter() which is recursive,
    # so the apply script must search the same way to find all paragraphs.
    orig_paras = list(orig_body.findall(f'.//{W}p'))

    print(f"Original document has {len(orig_paras)} paragraphs (including table cells)")

    # Read translations
    with open(paragraphs_json_path, 'r', encoding='utf-8') as f:
        translations = json.load(f)

    print(f"paragraphs.json has {len(translations)} entries")

    # Build text index from original
    text_to_indices = build_text_index(orig_paras)

    # Match and apply translations
    used_indices = set()
    changes = 0
    matched_exact = 0
    matched_offset = 0
    not_found = 0
    skipped_same = 0
    skipped_empty = 0
    # A3/TOC. Counted so the placement rule ANNOUNCES itself: a decline is the fallback, and
    # a fallback nobody can see is indistinguishable from a rule that never ran.
    toc_placed = 0
    toc_declined = 0
    toc_authored = 0  # declined, but `en` carries the operator's own tabs (register G16)
    anchors_placed = 0
    tab_props_carried = 0
    tab_counts_differ = 0

    # Sort entries by idx to process in order (helps with duplicate disambiguation)
    entries_sorted = sorted(translations, key=lambda e: e.get('idx', 0))

    for entry in entries_sorted:
        idx = entry.get('idx', 0)
        it_text = (entry.get('text') or '').strip()
        # F27: boundary-aware. `it_text` above is stripped normally because it is only ever
        # used for MATCHING; `en_text` is what gets written, so its boundary tabs and
        # newlines are structure and must survive. `en_deleted` is left on plain .strip()
        # deliberately: F27's evidence is `en` on D01 and D10, and widening a fix past its
        # evidence is how a branch stops being reviewable.
        # PHASE 3, SUB-STEP 3.5: a boundary space kept where the source paragraph has one.
        en_text = _strip_keeping_separators(entry.get('en') or '', entry.get('text'))
        en_deleted = (entry.get('en_deleted') or '').strip()
        en_runs_spec = entry.get('en_runs')
        original_runs = entry.get('runs', [])

        # F16 — AN AUTHORED OFFSET PAST THE END OF `en` IS REFUSED, NEVER CLAMPED.
        #
        # Step 4c tells the operator to replace a dead field marker in `en` and explicitly not
        # to touch `text`. It says nothing about `en_runs`, and Step 4 rule 3 mandates
        # `en_runs` on every definitions paragraph -- so replacing a 33-character marker with
        # a 3-character clause number shortens `en` by 30 and every authored offset after the
        # marker is 30 too high. On D06 that was 7 of 7 affected paragraphs.
        #
        # PYTHON'S SLICING IS WHAT MAKES IT SILENT. `en[81:96]` on a 66-character string is
        # not an error; it is `''`, and the segment loop's `if not seg_text: continue` then
        # drops it without a word. Where the shifted span is still IN range it is worse than a
        # drop: every character arrives, so no text check sees anything wrong, and the
        # emphasis lands on the wrong words. Measured on tests/fixtures/en-runs-offsets.docx
        # -- bold on `'8.1, as adjusted.'` instead of on `'8.1'`, apply exiting 0.
        #
        # CLAMPING IS NOT A VALID REPAIR: the register is explicit that it fixes the tail and
        # not the interior, which is the bug that then blocked Step 6 (C13).
        #
        # IT IS CHECKED HERE, AGAINST THE RAW AUTHORED `en`, AND THE FIRST VERSION WAS WRONG
        # ABOUT EXACTLY THIS -- caught by the corpus, not by reading. Placed in the segment
        # loop it compared the offsets against `en_text`, which is `en` AFTER
        # `_strip_keeping_separators` and possibly after `_insert_separators` lengthened it.
        # So it fired on D07 -- on input that is entirely correct, where the operator authored
        # the offsets against `en` exactly as rule 3 requires and `validate_en_runs` passed
        # them. A gate can be right in mechanism and wrong in scope, and the test is whether a
        # compliant way out exists (CLAUDE.md 5.9): there was none, so the SCOPE was fixed.
        # The offsets index the string the operator wrote, so that is the string they are
        # measured against.
        #
        # THIS IS NOT C13, which stays branch 11's. That row wants a range assertion in
        # `validate_en_runs.py` -- a pre-apply gate over the detected definitions section
        # only, overridable with `--allow-bold-loss`. Measured 2026-09-02: that file is 144
        # lines, tests PRESENCE only, and never reads `start` or `end`. This is inside apply,
        # covers EVERY paragraph, and refuses at the point of use.
        _raw_en = entry.get('en') or ''
        for _seg in (en_runs_spec or []):
            if not isinstance(_seg, dict):
                continue
            _s, _e = _seg.get('start', 0), _seg.get('end', len(_raw_en))
            if not isinstance(_s, int) or not isinstance(_e, int):
                continue
            if _s > len(_raw_en) or _e > len(_raw_en) or _s > _e:
                raise RuntimeError(
                    "SKILL GATE FIRED - INTENTIONAL BLOCK, NOT A SCRIPT ERROR.\n"
                    f"  en_runs offset out of range on paragraph idx {entry.get('idx')}.\n"
                    f"  A span declares start={_s}, end={_e}, but the `en` it indexes into is "
                    f"{len(_raw_en)} characters long.\n"
                    "\n"
                    "  This is finding F16. Step 4c told you to replace a broken cross-"
                    "reference in `en`\n"
                    "  and not to touch `text`; it did not tell you to RE-DERIVE `en_runs`, "
                    "and shortening\n"
                    "  `en` leaves every offset after the edit pointing at the wrong "
                    "characters.\n"
                    "\n"
                    "  The offsets are NOT clamped, deliberately. Clamping repairs the tail "
                    "and leaves the\n"
                    "  interior mis-sliced, which is the defect that then blocks Step 6 - and "
                    "it would do so\n"
                    "  silently, with every character present and the emphasis on the wrong "
                    "words.\n"
                    "\n"
                    "  FIX: re-derive every `en_runs` span for this paragraph against the "
                    "`en` you now have,\n"
                    "  so the last span's `end` equals len(en), then re-run apply. Do NOT "
                    "work around this by\n"
                    "  deleting `en_runs` - on a definitions paragraph that loses the defined "
                    "term's emphasis.")

        if not it_text and not en_text:
            # REGISTER A32: A PARAGRAPH THAT IS ALL DELETION. Its visible text is empty in both languages, so it was
            # skipped here as empty and its struck words stayed in the source language. With no English given for them
            # it is still skipped; validate_translations.py, run before this, names it as missing.
            in_segments = ''.join(s.get('en') or '' for s in entry.get('en_segments') or [] if isinstance(s, dict)).strip()
            en_struck = en_deleted or in_segments
            if en_struck and en_struck == _entry_deleted_text(entry).strip():
                skipped_same += 1
                continue
            if en_struck and _entry_deleted_text(entry).strip():
                match_idx = find_deleted_match(entry, orig_paras, used_indices)
                if match_idx is None:
                    not_found += 1
                    print(f"  NOT FOUND idx={idx}: a paragraph that is all deletion")
                    continue
                used_indices.add(match_idx)
                if match_idx == idx:
                    matched_exact += 1
                else:
                    matched_offset += 1
                # segments that carry no English would be a route that writes nothing: `en_deleted` is used then
                if apply_trackchanges_inplace(orig_paras[match_idx], '', '', en_deleted=en_deleted,
                                              en_segments=entry.get('en_segments') if in_segments else None,
                                              original_runs=original_runs, cascade=cascade, idx=entry.get('idx')):
                    changes += 1
                else:
                    skipped_empty += 1
                continue

        if not it_text or not en_text:
            skipped_empty += 1
            continue

        # skip-same-text only if no en_segments (TC paragraphs
        # may have segment-level work even when flat text matches).
        if it_text == en_text and not entry.get('en_segments'):
            skipped_same += 1
            continue

        # Find matching original paragraph
        match_idx = find_match(it_text, text_to_indices, used_indices, idx)

        if match_idx is None:
            not_found += 1
            if not_found <= 10:
                print(f"  NOT FOUND idx={idx}: {it_text[:60]}")
            continue

        used_indices.add(match_idx)
        offset = match_idx - idx

        if offset == 0:
            matched_exact += 1
        else:
            matched_offset += 1

        # Apply translation to the matched original paragraph
        orig_p = orig_paras[match_idx]

        # Tracked-change fast path: if the paragraph contains <w:ins>/<w:del>
        # markup, use the in-place text-distribution strategy so we preserve
        # the tracked-change wrappers and their author/date metadata. The
        # standard rebuild path below would wipe <w:r> direct children (and
        # so leave the runs nested inside <w:ins>/<w:del> unchanged, i.e.
        # still in the source language) while discarding the rest of the
        # paragraph's text — a silent data-loss bug.
        if has_track_changes(orig_p):
            en_segs = entry.get('en_segments')
            # SUB-STEP 17.4: `source_run` is read on the regular path only - the runs here are the source's own.
            if any(isinstance(sg, dict) and sg.get('source_run') is not None for sg in (en_runs_spec or [])):
                print(f"    NOTE: source_run not read on tracked-change paragraph idx {entry.get('idx')}: its runs "
                      "keep their own properties")
            if apply_trackchanges_inplace(orig_p, en_text, it_text,
                                          en_deleted=en_deleted,
                                          en_segments=en_segs,
                                          en_runs_spec=en_runs_spec,
                                          original_runs=original_runs,
                                          cascade=cascade,
                                          en_raw=entry.get('en') or '',
                                          idx=entry.get('idx'), restore_edges=restore_edges):
                changes += 1
            continue

        # SUB-STEP 16.5, A5: a symbol font in the template is never carried onto English text.
        default_rpr = without_symbol_font(get_default_rpr_et(orig_p))
        # SUB-STEP 16.3: what the styles alone give every new run here - this paragraph's style and the template's
        # character style - or None, where no styles are known and the explicit flags are written as before.
        given = styles_given(cascade, orig_p, default_rpr)

        # Determine formatting
        if en_runs_spec:
            # SUB-STEP 16.4: A DECLARED SPAN IS ABSOLUTE. The sub-heading test used to replace the operator's
            # `en_runs` here with one bold, upright span wherever it fired, and on the corpus that discarded three
            # cells declared italic (register A11) - so it is asked only where nothing is declared, below.
            # SUB-STEP 17.3, REGISTER A20: the offsets index the raw `en` and `en_text` is that text stripped, so each is
            # moved back by the leading characters the strip removed.
            segments = _rebase_spans(en_runs_spec, _lead_stripped(_raw_en, entry.get('text')))
        else:
            segments = auto_detect_formatting(en_text, original_runs)
            # SUB-STEP 16.3: nothing declared, so the source's formatting in force where its text runs agree. Sub-step
            # 16.4: where the sub-heading test fires too - it reads in force now, so it fires only where every text
            # run is bold in force, which this keeps, and italic follows the source as everywhere else instead of
            # being forced off. No styles known: as before.
            if given is not None:
                segments = source_in_force(segments, original_runs)

        # A3, THE TABLE-OF-CONTENTS HALF — A PLACEMENT RULE, NOT A PRESERVATION ONE.
        #
        # Everything in the block below asks whether a structure comes BACK. This asks
        # whether it comes back IN THE RIGHT PLACE, and it is the only place in this file
        # where a between-text tab is put back at all. `_toc_tab_offsets` proves both
        # boundaries against the source or returns None, in which case nothing happens here
        # and clause 2's limit drops the tab exactly as before.
        # SUB-STEP 3.15 (register F50): an edge tab the source has is the source's, authored or not.
        en_text, segments = _without_edge_tabs(en_text, segments, *_source_edge_tabs(orig_p))
        toc_at = _toc_tab_offsets(orig_p, en_text)
        if toc_at is not None:
            en_text, segments = _insert_separators(en_text, segments, toc_at)
            toc_placed += 1
        elif _is_toc_shaped(orig_p):
            toc_declined += 1
            toc_authored += '\t' in (entry.get('en') or '')

        # SUB-STEP 18.5 (b): an authored tab takes its source tab's run properties - in order, between-text tab for
        # between-text tab, and only where the two counts agree, so an underlined tab (a line to sign on) keeps its
        # line. Never on step 6's placement above, and never a leading or trailing tab (Q3 of 2026-11-30).
        tab_carry = {}
        if toc_at is None:
            en_between = _en_between_tab_offsets(en_text)
            if en_between:
                src_between = _source_between_tab_rprs(orig_p)
                if len(src_between) == len(en_between):
                    tab_carry = {off: rpr for off, rpr in zip(en_between, src_between) if rpr is not None}
                else:
                    tab_counts_differ += 1

        # =====================================================================
        # BRANCH 6 (option 1) — THE THREE CLAUSES:
        #
        #   1  REBUILD ONLY TEXT
        #   2  PRESERVE EVERY NON-TEXT RUN CHILD IN ITS ORIGINAL RELATIVE POSITION
        #   3  DELETE ONLY WHAT CAN BE PROVED REDUNDANT
        #
        # The slogan this replaces was "preserve by default", and it was retired
        # for being self-contradictory: text-bearing runs MUST be removed and
        # rebuilt, so a one-clause version breaks the pipeline. Three clauses.
        #
        # WHAT THE OLD CLASSIFIER GOT WRONG — four separable ways, and appending
        # one tag to the whitelist fixes only the first of them:
        #
        #   A-i    a structural-ONLY run whose child was not one of seven listed
        #          tags was read as an empty run and deleted. D05's only footnote
        #          anchor 1->0, D09's 2->0, D02's comment anchors 28->14, D08's
        #          13->9. In every case the auxiliary part was translated and
        #          perfect and the POINTER was destroyed, so the content shipped
        #          inside the package and appeared on no page -- which is exactly
        #          why five gates reported clean and Step 11a printed "Deliver
        #          with confidence".
        #   A-ii   `_run_is_text_bearing` was tested FIRST, so a run carrying text
        #          AND a protected child lost the child without the whitelist ever
        #          being consulted. Widening the list cannot reach this.
        #   A-iii  `w:hyperlink` was removed wholesale with its whole subtree,
        #          including tab-only runs the whitelist WOULD have protected.
        #          D06: hyperlinks 34->1, tab characters 80->10, a 40-entry table
        #          of contents flattened to "1.General Provisions4" and no longer
        #          navigable -- while tab STOPS stayed 248->248, which is why no
        #          count-based check ever saw it.
        #   pos    every rebuilt run was inserted at ONE index while preserved
        #          children kept their old ones, so relative order was not
        #          preserved even when nothing was deleted.
        #
        # THIS BRANCH DELIBERATELY DOES NOT FIX: any formatting property (A4, A5,
        # A7, A10-A14, A17, A18 — branches 15-17), the container inventory shared
        # with extraction (A16, A19, N1 — branch 7), or any gate's blindness.
        # =====================================================================

        # SUB-STEP 16.5 - PER DECLARED SPAN, THE PROPERTIES THAT FOLLOW EMPHASIS IN THE SOURCE. Where the operator
        # declared spans, a property the source's text runs carry as a function of their bold and italic in force
        # (each state's runs agreeing, the states differing) is taken per span from the runs of the span's state -
        # only where every span's state occurs in the source and the spans do not all land on one value. Nothing
        # declared, or a property mixed within one state: the template, as before (the residue is register A18's).
        units = emphasis_units(orig_p, cascade) if (en_runs_spec and given is not None) else {}
        if units:
            seg_states = {(bool(sg.get('bold', False)), bool(sg.get('italic', False))) for sg in segments
                          if en_text[sg.get('start', 0):sg.get('end', len(en_text))].strip()}
            units = {u: per for u, per in units.items() if seg_states and seg_states <= set(per)
                     and len({_unit_key(per[st]) for st in seg_states}) > 1}

        # SUB-STEP 17.4: the source runs the declared spans name by `source_run`, each proved by its text to be the run
        # extraction listed at that position; a span whose run is not proved is built as before, and said.
        keyed = {}
        if en_runs_spec:
            listed = None
            for sg in en_runs_spec:
                key = sg.get('source_run') if isinstance(sg, dict) else None
                if not isinstance(key, int) or isinstance(key, bool) or key in keyed:
                    continue
                if listed is None:
                    listed = _source_runs_listed(orig_p)
                proved = (0 <= key < len(listed) and key < len(original_runs)
                          and isinstance(original_runs[key], dict) and listed[key][1] == original_runs[key].get('text'))
                keyed[key] = (listed[key][0].find(f'{W}rPr'),) if proved else None
            unproved = sorted(k for k, v in keyed.items() if v is None)
            if unproved:
                print(f"    NOTE: source_run {unproved} not read on paragraph idx {entry.get('idx')}: no source run "
                      "there holds the text extraction listed - those spans built as before")

        # Build the English runs FIRST. Clause 3 cannot decide which source tabs
        # are redundant until it knows whether the operator authored any.
        new_runs = []
        runs_of = {}    # sub-steps 3.13 and 3.14: {a named source run: the new runs of the spans naming it}
        authored_tab = False
        for seg in segments:
            first_new = len(new_runs)
            start = seg.get('start', 0)
            end = seg.get('end', len(en_text))
            seg_text = en_text[start:end]
            if not seg_text:
                continue
            bold = seg.get('bold', False)
            italic = seg.get('italic', False)
            seg_rpr, seg_given = default_rpr, given
            key = seg.get('source_run')
            if isinstance(key, int) and not isinstance(key, bool) and keyed.get(key) is not None:
                # SUB-STEP 17.4: the span names its source run - that run's properties, its bold and italic as declared
                seg_rpr = without_symbol_font(source_run_template(default_rpr, keyed[key][0]))
                seg_given = styles_given(cascade, orig_p, seg_rpr)
            elif units:
                # SUB-STEP 16.5: this span's own template, and what the styles give it - its character style may
                # be the span's state's, so bold and italic are written against that
                seg_rpr = span_template(default_rpr, units, (bool(bold), bool(italic)))
                seg_rpr = without_symbol_font(seg_rpr)
                seg_given = styles_given(cascade, orig_p, seg_rpr)
            # \t in en → <w:tab/>; \n → <w:br/>.
            if '\t' in seg_text or '\n' in seg_text:
                parts = re.split(r'([\t\n])', seg_text)
                pos = start  # each part's offset in en_text, which `tab_carry` is keyed by
                for part in parts:
                    if part == '\t':
                        tab_run = ET.Element(f'{W}r')
                        if pos in tab_carry:
                            carried = copy.deepcopy(tab_carry[pos])
                            # never a tracked formatting change: its revision id belongs to the source run
                            for change in carried.findall(f'{W}rPrChange'):
                                carried.remove(change)
                            tab_run.append(carried)
                            tab_props_carried += 1
                        ET.SubElement(tab_run, f'{W}tab')
                        new_runs.append(tab_run)
                        authored_tab = True
                    elif part == '\n':
                        br_run = ET.Element(f'{W}r')
                        ET.SubElement(br_run, f'{W}br')
                        new_runs.append(br_run)
                    elif part:
                        new_runs.append(make_run_et(
                            part, seg_rpr, bold=bold, italic=italic, given=seg_given))
                    pos += len(part)
            else:
                new_runs.append(make_run_et(
                    seg_text, seg_rpr, bold=bold, italic=italic, given=seg_given))
            if isinstance(key, int) and not isinstance(key, bool) and keyed.get(key) is not None:
                runs_of.setdefault(key, []).extend(new_runs[first_new:])

        # PHASE 3, SUB-STEP 3.2 (A5): a glyph the English opens on keeps its own run, in its symbol face.
        _keep_leading_glyph(orig_p, new_runs)

        def _first_text_container(container):
            """The container holding the paragraph's FIRST text-bearing run, in
            document order — which may be a `w:hyperlink` or any other listed
            container, in which case the English belongs INSIDE it so the link
            still covers the translated words, or the control still holds its
            own content, rather than becoming an empty wrapper beside them.

            BRANCH 7: THIS IS THE SECOND CONSEQUENCE OF THE CONTAINER GAP, AND
            IT IS NOT THE REMNANT. Until now this looked at direct-child `w:r`
            and at `w:hyperlink` alone, so text inside any other container was
            invisible here — and where the container held the paragraph's FIRST
            text, the English was placed AFTER it. The delivered paragraph's
            reading order was wrong before anything was deleted. Measured on 6
            of the 20 swept shapes.
            """
            for child in container:
                if child.tag == f'{W}r' and _run_is_text_bearing(child):
                    return container
                for host in _run_hosts(child):
                    found = _first_text_container(host)
                    if found is not None:
                        return found
            return None

        # FAIL LOUDLY BEFORE ANYTHING IS TOUCHED, never half-way through a rebuild. A refusal
        # raised mid-edit leaves the paragraph partly rebuilt in a tree the caller then
        # writes out on the next paragraph's success.
        _refuse_unlisted_containers(orig_p, idx)

        target = _first_text_container(orig_p)
        nested = []

        def _rebuild_container(container):
            """Clauses 1 and 2 over one run-bearing container, in place.

            Returns the index at which the English belongs if the paragraph's
            first text-bearing run lives in THIS container, else None. The child
            list is rebuilt in document order rather than patched by index, which
            is what makes clause 2 true by construction instead of by arithmetic.
            """
            kept, slot = [], None
            # CLAUSE 3, computed per container before anything is touched: the runs of any
            # field whose cached result we are about to consume. A9.
            dead_field = _consumed_field_runs(container)
            # CLAUSE 2's LIMIT, computed before anything is emitted. All of this container's
            # text collapses into one block at `first_txt`, so a positional child is keepable
            # only if it sat outside that span — and only if the rebuilt English lands in THIS
            # container at all.
            first_txt, last_txt = _text_span(container)
            is_target = container is target
            for i, child in enumerate(list(container)):
                tag = child.tag
                if tag == f'{W}r':
                    if child in dead_field:
                        # The whole skeleton goes, instruction and all. The number it held is
                        # already inside en_text, so leaving the skeleton makes Word print it
                        # twice. Still let the cached-result run mark the insertion point, so
                        # a paragraph that BEGINS with a cross-reference keeps the English
                        # where the field was rather than pushing it to the end.
                        if (_run_is_text_bearing(child) and slot is None
                                and container is target):
                            slot = len(kept)
                        continue
                    if _run_is_text_bearing(child):
                        rpr = child.find(f'{W}rPr')
                        before, mid, after = _split_run_non_text(child)
                        if authored_tab:
                            # CLAUSE 3 — the only deletion in this step, and it is
                            # the one A3/D01 demands. That document's operator read
                            # the apply source and authored literal `\t` to work
                            # around the relocation; tab characters went 18 -> 24,
                            # UP, because the authored tabs landed in the right
                            # places and the source's own tabs were preserved at
                            # the paragraph end as orphans. The layout looked
                            # correct over a doubled tab structure, and a bare
                            # count cannot tell a repair from an orphan.
                            #
                            # Wouter's decision, 2026-09-01: the AUTHORED tab wins.
                            # Where `en` carries a tab, the operator has stated the
                            # positions, so a source tab from a run whose text we
                            # are replacing is provably redundant. Narrow on
                            # purpose: it fires only when a tab was authored, and
                            # only for runs being rebuilt.
                            # Sub-step 3.15: an edge tab, outside all the text, stays (F50).
                            before = [c for c in before if c.tag != f'{W}tab' or (is_target and i == first_txt)]
                            mid = [c for c in mid if c.tag != f'{W}tab']
                            after = [c for c in after if c.tag != f'{W}tab' or (is_target and i == last_txt)]
                        # A POINTER IS NEVER DROPPED, WHEREVER IT SAT. A footnoteReference or
                        # a commentReference in `mid` still belongs in the paragraph, because
                        # it works from anywhere in it — so only POSITION-CRITICAL children
                        # are filtered below. That distinction is what separates the CRITICAL
                        # rows this branch closes from the layout row it defers.
                        mid = [c for c in mid if not _is_position_critical(c)]
                        # CLAUSE 2's LIMIT. A positional child is emitted only where its
                        # true side of the text survives: `before` needs this to be the
                        # FIRST text-bearing run, `after` the LAST. Anywhere else the
                        # child sat BETWEEN text that has now collapsed, so there is no
                        # correct place for it and a wrong one does visible harm.
                        before = [c for c in before if not _is_position_critical(c)
                                  or (is_target and i == first_txt)]
                        after = [c for c in after if not _is_position_critical(c)
                                 or (is_target and i == last_txt)]
                        kept.extend(_wrap_salvaged(before, rpr))
                        if slot is None and container is target:
                            slot = len(kept)
                        # `mid` holds only pointers by now, and a pointer works from anywhere
                        # in the paragraph — so it is emitted straight after the English
                        # rather than thrown away.
                        kept.extend(_wrap_salvaged(mid, rpr))
                        kept.extend(_wrap_salvaged(after, rpr))
                    elif _run_should_be_preserved(child):
                        # THE SAME LIMIT FOR A PRESERVED TAB-ONLY RUN, and it reaches a
                        # defect older than this branch. Such a run was always kept at its
                        # own index while the English moved to the first text position, so
                        # one sitting BETWEEN text-bearing runs was already stranded — that
                        # is A3/D01's orphan shape, where tab characters went 18 -> 24 and
                        # the layout still looked right. Where the English is not in this
                        # container at all, no position in it is the correct one.
                        if (_run_is_only_position_critical(child)
                                and first_txt is not None
                                and not (is_target
                                         and (i < first_txt or i > last_txt))):
                            continue
                        kept.append(child)
                    # else: an empty run or a plain <w:br/> line break — dropped,
                    # exactly as before. The break is recreated from \n in en.
                elif _run_hosts(child):
                    # A-iii FOR w:hyperlink, AND A16/N1 FOR THE OTHER FIVE: THE WRAPPER IS
                    # NEVER DELETED WHILE IT STILL HOLDS ANYTHING. Rebuild inside it, so its
                    # source text is removed with the rest of the paragraph's rather than
                    # surviving beside the English.
                    #
                    # NESTING IS LEGAL AND HAPPENS: a smart tag inside a smart tag, or a
                    # control inside a hyperlink. `_run_hosts` returns the host to descend
                    # into, so the recursion terminates on the tree rather than assuming one
                    # level.
                    # WHETHER THE ENGLISH IS COMING HERE IS ASKED OF `target`, NOT OF THE
                    # RETURN VALUE, AND NESTING IS WHY. `_rebuild_container` returns a slot
                    # only for the container that IS the target, so on a smart tag inside a
                    # smart tag the outer one learned nothing and was dropped — taking the
                    # inner target with it, and the English was inserted into an element no
                    # longer in the tree. Found by the nested shape, which exists in the
                    # fixture precisely because the schema allows it.
                    holds_english = target is not None and (
                        target is child or any(x is target for x in child.iter()))
                    for host in _run_hosts(child):
                        inner_slot = _rebuild_container(host)
                        if inner_slot is not None:
                            nested.append((host, inner_slot))
                    # WOUTER'S DECISION, 2026-09-08: KEEP AN EMPTIED w:sdt, DROP AN EMPTIED
                    # ANNOTATION. A content control RENDERS -- it may be locked, data-bound,
                    # a date picker or a checkbox -- so removing it is a structural edit to
                    # the client's document, which A16's own row records as unsanctioned.
                    # A smart tag, a customXml element, a w:dir or a w:bdo is a pure
                    # annotation over text that no longer exists, so once empty it is
                    # provably redundant, which is clause 3's own test and the only warrant
                    # this branch has to delete anything.
                    #
                    # AND `holds_english` IS THE HALF THE FIRST VERSION LEFT OUT, CAUGHT BY
                    # THE hyperlink CONTROL RATHER THAN BY READING. The English is inserted
                    # AFTER the whole rebuild returns, so at this moment the container that
                    # is about to RECEIVE it looks exactly like one that has been emptied and
                    # abandoned -- and dropping it left the English being inserted into an
                    # element no longer in the tree, so nothing reached the page at all. Six
                    # shapes went SKIPPED, `w:hyperlink` among them, which had worked since
                    # branch 6. A control that only ever passes is not a control.
                    # EMPTY MEANS "no run and no paragraph left inside it", which is the
                    # thing that decides whether Word has anything to render. An annotation
                    # still holding a preserved tab-only run is NOT empty and is kept.
                    now_empty = (not any(True for _ in child.iter(f'{W}r'))
                                 and not any(True for _ in child.iter(f'{W}p')))
                    if (not holds_english and now_empty
                            and _local(child.tag) != 'sdt'):
                        continue
                    kept.append(child)
                else:
                    # pPr, bookmarkStart/End, commentRangeStart/End, proofErr and
                    # anything else at paragraph level: carried through untouched.
                    kept.append(child)
            for child in list(container):
                container.remove(child)
            for child in kept:
                container.append(child)
            return slot

        source_anchors = _source_anchors(orig_p) if runs_of else None
        para_slot = _rebuild_container(orig_p)

        # Where the English goes: inside the hyperlink that held the first text,
        # or at the first text position in the paragraph, or — for a paragraph
        # with no text-bearing run at all — appended at the end, which is the
        # pre-existing fallback and is kept deliberately.
        if nested:
            holder, at = nested[0]
        elif para_slot is not None:
            holder, at = orig_p, para_slot
        else:
            holder, at = orig_p, len(orig_p)
        for offset, new_run in enumerate(new_runs):
            holder.insert(at + offset, new_run)
        if source_anchors is not None:
            anchors_placed += _place_anchors(orig_p, source_anchors, runs_of)

        changes += 1

    print(f"\nResults:")
    print(f"  Matched at correct idx: {matched_exact}")
    print(f"  Matched with offset: {matched_offset}")
    print(f"  Not found: {not_found}")
    print(f"  Skipped (same text): {skipped_same}")
    print(f"  Skipped (empty): {skipped_empty}")
    print(f"  Total changes applied: {changes}")
    # CLAUDE.md 5.9 — a language-dependent rule announces what it did. A DECLINE IS THE
    # INTERESTING NUMBER: it means a paragraph looked like a table-of-contents entry and the
    # rule could not prove where its tabs belonged, so it dropped them rather than guess.
    if toc_placed or toc_declined:
        print(f"  TOC tab placement: {toc_placed} placed, {toc_declined} declined "
              f"({toc_authored} of the declined keep the tabs authored in `en`; "
              f"{toc_declined - toc_authored} author none, so theirs are dropped)")
    # SUB-STEP 18.5 (b): how many authored tabs took their source tab's run properties, and on how many
    # paragraphs the between-text counts differed, so the authored tabs were built bare, as before.
    if anchors_placed:
        print(f"  Links and marks put back at the words of their source run: {anchors_placed}")
    if tab_props_carried or tab_counts_differ:
        print(f"  Authored tabs: {tab_props_carried} given their source tab's run properties; "
              f"{tab_counts_differ} paragraph(s) where the tab counts differ, built as before")

    # Serialize
    buf = io.BytesIO()
    tree = ET.ElementTree(orig_root)
    tree.write(buf, xml_declaration=True, encoding='UTF-8')
    rebuilt_xml = buf.getvalue().decode('utf-8')

    # Restore namespace declarations
    if orig_header:
        rebuilt_xml = re.sub(
            r'^<\?xml[^?]*\?>\s*<w:document[^>]*>',
            orig_header,
            rebuilt_xml,
            count=1,
            flags=re.DOTALL
        )

    # --- Namespace validation ---
    # Scan body for used-but-undeclared namespace prefixes; inject their
    # xmlns declarations into the root. Catches prefixes (a:, pic:, etc.)
    # that ET would otherwise emit without declaration.
    KNOWN_NS = {
        'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
        'pic': 'http://schemas.openxmlformats.org/drawingml/2006/picture',
        'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
        'o': 'urn:schemas-microsoft-com:office:office',
        'v': 'urn:schemas-microsoft-com:vml',
        'w10': 'urn:schemas-microsoft-com:office:word',
        'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
        'wps': 'http://schemas.microsoft.com/office/word/2010/wordprocessingShape',
        'wpg': 'http://schemas.microsoft.com/office/word/2010/wordprocessingGroup',
        'mc': 'http://schemas.openxmlformats.org/markup-compatibility/2006',
        'wp14': 'http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing',
        'w14': 'http://schemas.microsoft.com/office/word/2010/wordml',
        'w15': 'http://schemas.microsoft.com/office/word/2012/wordml',
        'wne': 'http://schemas.microsoft.com/office/word/2006/wordml',
        # w16* family — must mirror NAMESPACES above.
        'w16': 'http://schemas.microsoft.com/office/word/2018/wordml',
        'w16cex': 'http://schemas.microsoft.com/office/word/2018/wordml/cex',
        'w16cid': 'http://schemas.microsoft.com/office/word/2016/wordml/cid',
        'w16du': 'http://schemas.microsoft.com/office/word/2023/wordml/word16du',
        'w16sdtdh': 'http://schemas.microsoft.com/office/word/2020/wordml/sdtdatahash',
        'w16sdtfl': 'http://schemas.microsoft.com/office/word/2024/wordml/sdtformatlock',
        'w16se': 'http://schemas.microsoft.com/office/word/2015/wordml/symex',
    }
    declared = set(re.findall(r'xmlns:([\w.-]+)=', rebuilt_xml[:5000]))
    # Prefixes used on element tags or attribute names. Allow digits and the
    # w16* family (which contains no digits but has letters only, so the
    # original \w{1,5} matches; we widen to \w{1,8} to cover w16sdtdh etc.).
    used_in_tags = set(re.findall(r'<(\w{1,8}):', rebuilt_xml))
    used_in_attrs = set(re.findall(r'[\s"](\w{1,8}):[A-Za-z_]', rebuilt_xml[:200000]))
    real_prefixes = {p for p in (used_in_tags | used_in_attrs) if p in KNOWN_NS}
    missing = real_prefixes - declared
    if missing:
        inject = ' '.join(f'xmlns:{p}="{KNOWN_NS[p]}"' for p in sorted(missing))
        rebuilt_xml = rebuilt_xml.replace(
            '<w:document ',
            f'<w:document {inject} ',
            1
        )
        print(f"  Injected missing namespace declarations: {sorted(missing)}")

    # --- Synthetic-prefix leak detection ---
    # If, despite everything above, any `nsN:` prefix (ElementTree's synthetic
    # fallback) leaked into the output, fail loudly rather than silently
    # producing a Word-incompatible file. LibreOffice will happily open such
    # files — Word will not — so this is the last defence against regressions.
    synthetic = sorted(set(re.findall(r'[\s"<](ns\d+):[A-Za-z_]', rebuilt_xml)))
    if synthetic:
        raise RuntimeError(
            "Namespace corruption: ElementTree assigned synthetic prefixes "
            f"{synthetic} to namespaces it could not identify. The resulting "
            ".docx will not open in Microsoft Word. This usually means a new "
            "OOXML namespace appeared in the source document that is not yet "
            "covered by NAMESPACES / register_document_namespaces(). Inspect "
            "the original word/document.xml root element for the offending "
            "xmlns:* declarations and add them to NAMESPACES."
        )

    # --- Strip revision tracking attributes ---
    # These cause Word to show tracked changes (formatting changes, rsid markers).
    # Remove w:rsidR, w:rsidRDefault, w:rsidRPr, w:rsidP, w:rsidDel, w:rsidSect
    # from all elements. This is safe because revision tracking is not needed in
    # the translated output.
    rebuilt_xml = re.sub(r' w:rsid\w+="[^"]*"', '', rebuilt_xml)
    print("  Stripped revision tracking attributes (rsid*)")

    # --- Strip w:lang from paragraph-level rPr as well ---
    # The make_run_et function strips w:lang from run-level rPr, but paragraph-
    # level rPr can also carry language tags that trigger tracked changes.
    rebuilt_xml = re.sub(
        r'<w:lang[^/]*/>', '', rebuilt_xml
    )
    print("  Stripped language tags (w:lang)")

    # --- Source-language remnant scan ---
    # Scan translated text for source-language marker words via
    # source_language_markers. Whole-word matching avoids false
    # positives like "allocated"/"already".
    #
    # THE LANGUAGE IS THE ONE DECLARED AT STEP 1c (branch 12 slice 12a), read through the
    # shared reader beside paragraphs.json. A declared language with no marker list cannot
    # be scanned, and says so. Nothing declared, the scan keeps today's guess for what it
    # REPORTS, but a guess never says CLEAN: on the corpus it named Norwegian as Polish and
    # English as Portuguese, and printed CLEAN both times (registers S1, H1).
    def _guess_from_notes():
        # Nothing declared: guess from the source-language text in paragraphs.json.
        try:
            with open(paragraphs_json_path, 'r', encoding='utf-8') as _f:
                _data = json.load(_f)
            return detect_language(' '.join((p.get('text') or '') for p in _data[:60]))
        except Exception:
            return None

    # Prefer the language stored on paragraphs.json, if the caller set one.
    _resolved = resolve_source_language(
        paragraphs_json_path, explicit=getattr(textmatch_apply, '_source_language_override', None),
        guess=_guess_from_notes)
    if _resolved.warning:
        print(f"  WARNING — {_resolved.warning}")
    cannot_rule = _resolved.cannot_rule
    source_lang = (_resolved.language if is_supported_language(_resolved.language, declared_target(paragraphs_json_path))
                   else None)

    # Scan both the accept-all view (<w:t>) and the reject-all / markup view
    # (<w:delText>). A nested <w:ins><w:del>SOURCE</w:del></w:ins> phantom
    # renders as empty under accept-all, so scanning only <w:t> misses the
    # source-language strike-through that a reviewer with "Show Markup" on
    # still sees. Reporting the two views separately tells the translator
    # exactly which view to inspect.
    #
    # A NAME THE LEXICON KEEPS IN THE SOURCE LANGUAGE IS NO REMNANT (register G13, sub-step 14.9.6).
    # The lexicons tell the operator to write a few names untranslated, each holding a marker word, and
    # this scan listed them beside "fix manually if genuine" - an invitation to alter a faithful
    # rendering. source_language_markers.remnant_hits drops the class, the one helper quality_check
    # shares since 14.9.7: only a hit whose own span lies inside such a name, out of scan_remnants' own
    # hits in their own order; every other class, bare months included, is reported exactly as before.
    remnants_accept = []
    remnants_reject = []
    kept_name_hits = 0
    if source_lang:
        accept_text = ' '.join(
            m.group(1) for m in re.finditer(r'<w:t[^>]*>([^<]+)</w:t>', rebuilt_xml)
        )
        del_text = ' '.join(
            m.group(1) for m in re.finditer(r'<w:delText[^>]*>([^<]+)</w:delText>', rebuilt_xml)
        )
        remnants_accept, kept_accept = remnant_hits(accept_text, source_lang)
        # Reject-all view is the union of w:t outside w:ins and w:delText
        # content. Rather than re-walk the XML, only the w:delText content is
        # scanned here: a hit in the ordinary w:t text is already reported
        # under the accept-all view above, so it is reported once, there, and
        # this view adds only what a reviewer sees in the struck-through text.
        remnants_reject, kept_reject = remnant_hits(del_text, source_lang)
        kept_name_hits = kept_accept + kept_reject

    if source_lang:
        label = source_lang.capitalize()
    else:
        label = 'source-language'

    def _print_hits(view_label, hits):
        print(f"\n  WARNING: {len(hits)} possible {label} remnant(s) detected ({view_label}):")
        seen = set()
        for marker, ctx in hits[:15]:
            key = ctx[:60]
            if key not in seen:
                seen.add(key)
                print(f"    -> '{marker}' in: {ctx}...")
        if len(hits) > 15:
            print(f"    ... and {len(hits) - 15} more")
        print(f"  Review these and fix manually if they are genuine {label} remnants.")

    if not source_lang:
        # No language to scan for. Announce, don't fail — the run goes on.
        print("  Source-language scan: " + not_supported("the source-language scan", cannot_rule))
    else:
        any_hit = False
        if remnants_accept:
            _print_hits('accept-all view', remnants_accept)
            any_hit = True
        if remnants_reject:
            _print_hits('reject-all / markup view', remnants_reject)
            any_hit = True
        if kept_name_hits:
            print(f"  Kept names: {kept_name_hits} hit(s) inside a name the lexicon keeps in the source "
                  f"language - not remnants, and skill Step 9 does not count them either.")
        if cannot_rule:
            # Said whether or not it found anything: warnings that rest on a guess say so too.
            print("  Source-language scan: " + not_supported("the source-language scan", cannot_rule)
                  + (f" Its {label} warnings above rest on that guess." if any_hit
                     else f" It found no {label} marker in either view."))
        elif not any_hit:
            print(
                f"  Source-language scan: CLEAN (no {label} remnants in "
                f"accept-all or reject-all view)"
            )

    os.makedirs(os.path.dirname(output_xml_path) or '.', exist_ok=True)
    with open(output_xml_path, 'wb') as f:
        f.write(rebuilt_xml.encode('utf-8'))

    print(f"\nOutput written to {output_xml_path}")

    # --- POST-APPLY MANDATORY GATE -------------------------------------
    # validate_apply.py confirms every declared token from paragraphs.json
    # landed in the produced document.xml. MANDATORY for every document.
    _run_validator(
        'validate_apply.py --strict (post-apply)',
        [sys.executable,
         os.path.join(scripts_dir, 'validate_apply.py'),
         paragraphs_json_path,
         output_xml_path,
         '--strict'],
    )

    return changes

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
        description='Apply translations from paragraphs.json onto original document.xml.')
    parser.add_argument('original_docx', help='Path to original .docx')
    parser.add_argument('paragraphs_json', help='Path to paragraphs.json')
    parser.add_argument('output_xml', help='Path to write output document.xml')
    parser.add_argument('--allow-bold-loss', action='store_true',
                        help=('Bypass the en_runs gate on detected definitions '
                              'sections. Use only when bold loss is genuinely '
                              'acceptable (e.g., simple drafts where the '
                              'defined-term bold-italic is not needed).'))
    args = parser.parse_args()
    textmatch_apply(args.original_docx, args.paragraphs_json, args.output_xml,
                    allow_bold_loss=args.allow_bold_loss)

# === SKILL FILE COMPLETE ===
