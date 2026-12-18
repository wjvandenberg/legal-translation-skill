"""Extract paragraphs from a .docx file with formatting metadata for translation.

Accepts either a .docx file (reads word/document.xml from the ZIP) or a raw document.xml path
(a path ending .xml).
Refuses at admission, before a paragraph is read and with exit 2, anything outside the accepted
input - see THE ACCEPTED-INPUT ENVELOPE below, and skill Step 1b.

Instead of extracting individual w:t elements (which fragment sentences and lose context),
this script extracts full paragraphs with metadata about which character ranges are bold,
italic, etc. This gives the translator full sentence context while preserving formatting info.

Output JSON format:
[
  {
    "idx": 0,
    "text": "full paragraph text in source language",
    "runs": [
      {"start": 0, "end": 15, "text": "defined term", "bold": true, "italic": false},
      {"start": 15, "end": 45, "text": " means the meaning...", "bold": false, "italic": false}
    ],
    "style": "Heading1",
    "numId": "5",
    "ilvl": "0",
    "en": null,
    "en_runs": null
  },
  ...
]

A run whose formatting IN FORCE - its styles resolved - differs from its "bold" or "italic"
also carries "resolved", holding only the differing properties, e.g. {"bold": true}; see THE
STYLE CASCADE below. Apply reads it where an entry declares no "en_runs" (step 16, sub-step
16.3).

A paragraph whose source separates two pieces of text with a tab carries "tabs_between", their
count - `text` itself holds no tab - and a table-of-contents entry also "toc_ends", its first and
last text. `validate_translations.py` names the entry where "en" authors none and apply's
table-of-contents rule will not place them (step 18, sub-step 18.5).

The "en" field should be filled with the full translated paragraph text.
The "en_runs" field should be filled with formatting instructions for the English text:
[
  {"start": 0, "end": 12, "bold": true},    // defined term in bold
  {"start": 12, "end": 60, "bold": false}   // rest in normal
]

If en_runs is null, the script will try to auto-detect defined terms and apply bold.
"""
import os
import sys
import json
import re
import zipfile
from lxml import etree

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

def _verify_install():
    """Check every file of the installed skill against its manifest.json, at the start of skill Step 1.

    The host's install pipeline has been observed cutting files at fixed byte positions. A script can
    carry its own end-of-file marker (the check above); a Markdown file cannot, so the skill ships a
    manifest naming every file's length and fingerprint. A file that is cut, changed or missing STOPS
    the run (exit 3): re-install. This check cannot repair an install; it only shows one is damaged.
    What is hashed: trailing NUL bytes dropped; SKILL.md from the line after its front matter, the
    block a listing site may rewrite; the first 32 hex digits of the SHA-256.
    """
    import hashlib
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, 'manifest.json')
    if not os.path.exists(path):
        print("[skill] WARNING: no manifest.json beside the skill - the install cannot be verified. "
              "If this is an installed skill, re-install it from the .skill / .zip archive.", file=sys.stderr)
        return
    bad = []
    try:
        with open(path, 'rb') as f:
            manifest = json.loads(f.read().decode('utf-8'))
        entries = manifest['entries']
        if manifest.get('end') != 'MANIFEST COMPLETE' or manifest.get('files') != len(entries):
            raise ValueError('manifest incomplete')
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        bad.append('manifest.json (cut or unreadable)')
        entries, manifest = {}, {}
    for rel in sorted(entries):
        try:
            with open(os.path.join(root, *rel.split('/')), 'rb') as f:
                data = f.read().rstrip(b'\0')
        except OSError:
            bad.append(rel + ' (missing)')
            continue
        if rel == 'SKILL.md':
            m = re.match(rb'---\r?\n.*?\r?\n---\r?\n', data, re.S)
            if m:
                data = data[m.end():]
        want = entries[rel]
        if len(data) != want.get('bytes') or hashlib.sha256(data).hexdigest()[:32] != want.get('sha256_32'):
            bad.append(rel + (' (shorter: cut)' if len(data) < want.get('bytes', 0) else ' (changed)'))
    label = f"version {manifest.get('version', '?')}, tree {manifest.get('tree_id', '?')}"
    if bad:
        msg = ("\n" + "=" * 60 + "\n"
               "[skill] FILE INTEGRITY CHECK FAILED — the install does not match its manifest.\n"
               f"  {label}: {len(bad)} of {len(entries) or '?'} file(s) differ or are missing:\n"
               + "".join(f"    {b}\n" for b in bad[:12])
               + (f"    ... and {len(bad) - 12} more\n" if len(bad) > 12 else "")
               + "  Re-install the skill from the .skill / .zip archive. This check cannot\n"
               "  repair the install; it shows that the host's install cut or changed it.\n"
               + "=" * 60 + "\n")
        print(msg, file=sys.stderr)
        sys.exit(3)
    print(f"[skill] install verified: {len(entries)} of {len(entries)} files match the manifest ({label}).",
          file=sys.stderr)


W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

# ECMA-376 ST_OnOff lexical space: true|false|1|0|on|off (case-insensitive).
# previously this excluded only '0' and 'false'; 'off' now also
# treated as falsy to match the spec.
_ST_ONOFF_FALSE = {'false', '0', 'off'}

def has_prop(rpr, prop_name):
    """Check if a run property element exists and is not val=false."""
    if rpr is None:
        return False
    elem = rpr.find(f'{{{W}}}{prop_name}')
    if elem is None:
        return False
    val = elem.get(f'{{{W}}}val')
    if val is not None and val.strip().lower() in _ST_ONOFF_FALSE:
        return False
    return True


def get_prop_tristate(rpr, prop_name):
    """Tri-state ST_OnOff lookup: 'true', 'false', or None (absent).

    Distinguishes between (a) the property is explicitly set to false (the
    author wrote <w:b w:val="0"/>) — which DEFEATS any style-inherited bold —
    versus (b) the property is absent — which lets the paragraph's pStyle
    cascade decide. has_prop() collapses both into False, but the per-paragraph
    bold/italic decision in 04-translate's heading rule needs the distinction:
    only an explicit "false" at the paragraph-mark level (pPr/rPr) overrides
    a Heading-style cascade.
    """
    if rpr is None:
        return None
    elem = rpr.find(f'{{{W}}}{prop_name}')
    if elem is None:
        return None
    val = elem.get(f'{{{W}}}val')
    if val is None:
        return 'true'  # <w:b/> with no val attribute = true (ECMA-376 default)
    return 'false' if val.strip().lower() in _ST_ONOFF_FALSE else 'true'

def get_font_info(rpr):
    """Extract font name and size from run properties."""
    if rpr is None:
        return None, None
    font_elem = rpr.find(f'{{{W}}}rFonts')
    font = font_elem.get(f'{{{W}}}ascii') if font_elem is not None else None
    sz_elem = rpr.find(f'{{{W}}}sz')
    sz = sz_elem.get(f'{{{W}}}val') if sz_elem is not None else None
    return font, sz

def get_color(rpr):
    """Extract text colour if set."""
    if rpr is None:
        return None
    c = rpr.find(f'{{{W}}}color')
    return c.get(f'{{{W}}}val') if c is not None else None


# SUB-STEP 18.5 (a) - THE TABS THE OPERATOR MUST AUTHOR, COUNTED HERE BECAUSE NOTHING LATER CAN SEE THEM.
# `text` leaves a tab out on purpose (see the run loop below), so the per-batch check cannot tell that the source
# separated two pieces of text with one. This counts the rendered tabs (never a stop: `pPr` is not entered) with
# non-blank text on both sides - the shape that arrives glued unless `en` authors the tab. A table-of-contents
# entry - shaped text, tab, text, tab, text AND ending in a page number, the source-side half of apply's step-6
# rule (`_toc_tab_offsets`) - also carries "toc_ends", its first and last text: step 6 places its tabs itself
# where `en` keeps both ends, and only there, so the per-batch check needs both to know whether it will. A cost
# line ending in an amount has the same shape and is declined by step 6 when its English starts differently.
# `validate_translations.py` names each entry whose `en` holds no tab and that step 6 will not place. Deleted text
# counts as text, as apply's own reading does.
_TOC_SHAPE = ('text', 'tab', 'text', 'tab', 'text')
# THE PAGE-NUMBER TEST IS APPLY'S `_is_page_number`, COPIED BECAUSE APPLY IMPORTS THIS FILE AND NOT THE REVERSE:
# arabic digits; a WELL-FORMED roman numeral in one case (a character class would admit `civil`); or one or two
# letters, a separator (hyphen, full stop, hyphen, non-breaking hyphen, en dash) and digits. Apply's own docstring
# owns the reasons; `tests/test_tab_authoring.py` holds the two to the same vectors.
_PAGE_ARABIC = re.compile(r'\d+\Z')
_PAGE_ROMAN = re.compile(
    r'(?i:(?=[mdclxvi])m{0,3}(?:cm|cd|d?c{0,3})(?:xc|xl|l?x{0,3})(?:ix|iv|v?i{0,3}))\Z')
_PAGE_PREFIXED = re.compile('[A-Za-z]{1,2}[' + re.escape('-.' + chr(0x2010) + chr(0x2011) + chr(0x2013))
                            + r']\d+\Z')


def is_page_number(s):
    """True if `s` is a page number a table of contents could carry - apply's `_is_page_number`, the same test."""
    if _PAGE_ARABIC.match(s):
        return True
    if _PAGE_ROMAN.match(s):
        return s == s.lower() or s == s.upper()
    return bool(_PAGE_PREFIXED.match(s))


def tabs_between(p):
    """(n, ends): how many rendered tabs in paragraph `p` sit between two pieces of non-blank text, and - for a
    table-of-contents entry only - its first and last text, step 6's two boundaries, else None."""
    atoms = []

    def walk(el):
        for child in el:
            tag = child.tag
            if tag == f'{{{W}}}pPr':
                continue
            if tag in (f'{{{W}}}t', f'{{{W}}}delText'):
                if child.text:
                    atoms.append(('text', child.text))
            elif tag == f'{{{W}}}tab':
                atoms.append(('tab', ''))
            elif tag == f'{{{W}}}br':
                atoms.append(('br', ''))
            else:
                walk(child)

    walk(p)
    ends = None
    if tuple(k for k, _ in atoms) == _TOC_SHAPE and is_page_number(atoms[4][1].strip()):
        ends = [atoms[0][1], atoms[4][1]]
    texts = [i for i, (k, s) in enumerate(atoms) if k == 'text' and s.strip()]
    if len(texts) < 2:
        return 0, None
    n = sum(1 for i, (k, _) in enumerate(atoms) if k == 'tab' and texts[0] < i < texts[-1])
    return n, (ends if n else None)

# =========================================================================================
# THE STYLE CASCADE - STEP 15, sub-step 15.1 (option 3's first part; PLAN-2-step-b.md 3.9, 3.15).
#
# `bold` and `italic` below read a run's OWN rPr, falling back to the paragraph mark's, and
# never the styles part - so a run made bold by its paragraph style or its character style is
# written plain. This resolves what is IN FORCE and writes it where it differs from what is
# written today, as ONE sparse key, `resolved`, holding only the differing properties: every
# existing key, printed line and exit code unchanged. Since sub-step 16.3 apply reads the key,
# and imports `read_style_cascade` and `styles_give` below to write a run's bold and italic only
# where the styles do not already give them. The rule, as Word applies it:
#   1. the document defaults (docDefaults/rPrDefault) are the start;
#   2. a style's basedOn chain is rolled up first - the nearest level naming a property wins.
#      Word repeats unchanged values down a chain (MS-OI29500 2.1.228), so a flip per level
#      would flip them wrongly;
#   3. the paragraph style SETS the value - Word's stated departure from the standard's flip
#      (MS-OI29500 2.1.258) - the default paragraph style where the paragraph names none;
#   4. the character style's true FLIPS it and its false leaves it (ECMA-376 17.7.3, the
#      toggle rule) - the default character style where the run names none;
#   5. the run's own rPr is absolute; the paragraph mark's rPr is no level at all, as it
#      formats the mark alone (ECMA-376 17.3.1.29).
# A run takes its NEAREST paragraph's style. An unknown id, or one of the wrong type, falls to
# its type's default; a basedOn naming another type is ignored; a cycle is cut. NOT resolved,
# and declared: table styles, and document defaults overriding the toggles - 0 corpus runs
# each when this was written. Where the cascade cannot be known - a raw .xml input, a styles
# part that does not parse - NO key is written, never a guess; a package with no styles part
# at all resolves on its runs' own properties.
# =========================================================================================
_CASCADE = (('b', 'bold'), ('i', 'italic'))


def read_style_cascade(zf):
    """The styles part of an open .docx, read once per document - or None where it cannot be
    read, and then no run gets a `resolved` key."""
    cascade = {'styles': {}, 'default': {}, 'doc': {tag: False for tag, _name in _CASCADE}, 'memo': {}}
    try:
        raw = zf.read('word/styles.xml')
    except KeyError:
        # No styles part where Word writes it. If the document's relationships still name one,
        # it lives elsewhere and is unknown here, so nothing is resolved; only a package that
        # names none resolves on its runs' own properties.
        try:
            rels = zf.read('word/_rels/document.xml.rels')
        except KeyError:
            return cascade
        except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError, EOFError):
            return None
        named = b'relationships/styles"' in rels or b"relationships/styles'" in rels  # never stylesWithEffects
        return None if named else cascade
    except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError, EOFError):
        return None
    try:
        sroot = etree.fromstring(raw, etree.XMLParser(resolve_entities=False, no_network=True))
    except etree.XMLSyntaxError:
        return None
    for s in sroot.iter(f'{{{W}}}style'):
        sid = s.get(f'{{{W}}}styleId')
        if sid is None:
            continue
        stype = s.get(f'{{{W}}}type') or 'paragraph'     # ST_StyleType's default
        based = s.find(f'{{{W}}}basedOn')
        cascade['styles'][(stype, sid)] = (based.get(f'{{{W}}}val') if based is not None else None,
                                           s.find(f'{{{W}}}rPr'))
        flag = s.get(f'{{{W}}}default')
        if flag is not None and flag.strip().lower() not in _ST_ONOFF_FALSE:
            cascade['default'][stype] = sid               # where several claim it, the last wins
    dd = sroot.find(f'{{{W}}}docDefaults/{{{W}}}rPrDefault/{{{W}}}rPr')
    for tag, _name in _CASCADE:
        cascade['doc'][tag] = get_prop_tristate(dd, tag) == 'true'
    return cascade


def _chain_value(cascade, stype, sid, tag):
    """A property's rolled-up value in a style and its basedOn chain - the nearest level that
    names it - as True, False, or None where no level does (rule 2)."""
    styles = cascade['styles']
    if sid is None or (stype, sid) not in styles:
        sid = cascade['default'].get(stype)
    seen = set()
    while sid is not None and (stype, sid) in styles and sid not in seen:
        seen.add(sid)
        based, rpr = styles[(stype, sid)]
        value = get_prop_tristate(rpr, tag)
        if value is not None:
            return value == 'true'
        sid = based
    return None


def resolve_run(cascade, p_style, r_style, rpr):
    """{'bold': ..., 'italic': ...} in force on a run, by rules 1 to 5 above."""
    key = (p_style, r_style)
    if key not in cascade['memo']:
        styled = {}
        for tag, name in _CASCADE:
            state = cascade['doc'][tag]                               # 1
            set_by_paragraph = _chain_value(cascade, 'paragraph', p_style, tag)
            if set_by_paragraph is not None:
                state = set_by_paragraph                              # 3
            if _chain_value(cascade, 'character', r_style, tag):
                state = not state                                     # 4
            styled[name] = state
        cascade['memo'][key] = styled
    in_force = dict(cascade['memo'][key])
    for tag, name in _CASCADE:
        direct = get_prop_tristate(rpr, tag)
        if direct is not None:
            in_force[name] = direct == 'true'                         # 5
    return in_force


def styles_give(cascade, p_style, r_style):
    """{'bold': ..., 'italic': ...} the STYLES alone give a run - rules 1 to 4, no direct formatting.
    Apply's writers ask it (sub-step 16.3): a flag is written only where the wanted value differs."""
    return resolve_run(cascade, p_style, r_style, None)


def resolved_differences(cascade, run_el, rpr, written):
    """The properties whose value in force differs from what `written` (the run's entry) says,
    as {'bold': ...} and/or {'italic': ...}; None where none differs."""
    near = next(run_el.iterancestors(f'{{{W}}}p'))
    ppr = near.find(f'{{{W}}}pPr')
    ps = ppr.find(f'{{{W}}}pStyle') if ppr is not None else None
    rs = rpr.find(f'{{{W}}}rStyle') if rpr is not None else None
    in_force = resolve_run(cascade, ps.get(f'{{{W}}}val') if ps is not None else None,
                           rs.get(f'{{{W}}}val') if rs is not None else None, rpr)
    differs = {name: in_force[name] for _tag, name in _CASCADE if in_force[name] != written[name]}
    return differs or None

# =========================================================================================
# THE CONTAINER INVENTORY — BRANCH 7's READING HALF.
#
# Option 1's rule: "the reading and the writing halves must share one explicit, tested
# inventory, and anything outside it must fail loudly rather than ship silently." These four
# tuples are BYTE-FOR-BYTE the ones in apply_translations_textmatch.py, and
# tests/test_container_inventory.py asserts the two copies are identical -- so a widening on
# one side that is forgotten on the other fails a check instead of shipping. They are stated
# twice, and checked, rather than imported. The 2026-08-05 decision rules out a shared LIBRARY
# between the scripts - a module that exists only to be imported - and not one script importing
# another's function: apply imports this script's style cascade (sub-step 16.3).
#
# THE READING HALF WAS NEVER THE BROKEN ONE, AND THE INVENTORY IS HERE ANYWAY. `p.iter(w:r)`
# below is fully recursive, so extraction has always descended into every container and
# folded its text into the paragraph's `text` field -- which is exactly why the operator
# translates that text and then cannot see where it went. The asymmetry WAS the defect:
# extraction read the container, apply did not write it. Stating the inventory on this side
# too is what makes the two halves comparable rather than merely both correct today.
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


# ──────────────────────────────────────────────────────────────────────
# THE ACCEPTED-INPUT ENVELOPE — register L5, step 13 sub-step 13.3.
#
# This is the first script that reads the original on every run, so it is where a document the
# skill cannot translate is turned away: BEFORE a paragraph is extracted, saying what to do
# instead. Until 13.3 each of these got further than this, or died on a traceback, and the one
# observed in production - a scan - went through with nothing to extract, so every gate after
# it passed on nothing:
#   not a Word document     a legacy .doc, a PDF, a spreadsheet, a Strict Open XML .docx: convert it
#   password-protected      an encrypted package is not a zip at all, so nothing in it is read
#   macro-enabled           a .docm, or a package carrying a macro project: save it as .docx
#   image-only              a body with drawings and no text: OCR it to .docx first
#   over 1,000 paragraphs   every w:p in the body, counted as extraction counts them: split it
# Skill Step 1b lists the same envelope for the operator. A raw document.xml - this script's
# other input, which the tests use and a user never hands over - meets the two body checks only.
# The checks RAISE, so a caller sees the refusal; the command line prints it and exits 2.
# ──────────────────────────────────────────────────────────────────────
MAX_BODY_PARAGRAPHS = 1000  # Wouter, 2026-10-19 (2): paragraphs, not bytes
_CFB_MAGIC = bytes.fromhex('d0cf11e0a1b11ae1')  # an OLE compound file: a legacy .doc, or an encrypted package
_ENCRYPTED_STREAM = 'EncryptedPackage'.encode('utf-16-le')
_ENCRYPTION_INFO = 'EncryptionInfo'.encode('utf-16-le')  # both names, so a .doc whose text holds one is not called encrypted
_MACRO_MAIN = 'macroEnabled.main+xml'
_TODO_CONVERT = ('a legacy .doc is converted to .docx first, as skill Step 1b says, its password removed in Word '
                 'first if it asks for one; a PDF is converted to a .docx, by OCR if it is a scan; anything '
                 'else, open it in Word and save it as a .docx; then run the skill on the .docx')


class AdmissionRefused(Exception):
    """The input is outside the accepted envelope. args: (what it is, why, what to do)."""


def check_container(input_path):
    """Refuse unless input_path is a .docx package or a raw document.xml; return the route,
    'docx' or 'xml'. Decided on the BYTES, the extension only after them: a .docm renamed
    .docx still declares its macros, and an encrypted package keeps its .docx name."""
    ext = os.path.splitext(input_path)[1].lower()
    with open(input_path, 'rb') as f:
        head = f.read(8)
        if head == _CFB_MAGIC:
            data = head + f.read()
            if _ENCRYPTED_STREAM in data and _ENCRYPTION_INFO in data:
                raise AdmissionRefused(
                    'password-protected',
                    'it is encrypted - a password-protected Word file is an encrypted package, '
                    'not a zip, so nothing in it can be read',
                    'open it in Word with its password, remove the password, save it again as a '
                    '.docx, and run the skill on that file')
            raise AdmissionRefused(
                'not a Word document',
                'it is a legacy binary Office file - a .doc, or another Office format - not a .docx',
                _TODO_CONVERT)
    if head[:2] == b'PK':
        try:
            with zipfile.ZipFile(input_path) as zf:
                names = set(zf.namelist())
                types = (zf.read('[Content_Types].xml').decode('utf-8', 'replace')
                         if '[Content_Types].xml' in names else '')
                if 'word/document.xml' in names:
                    # read HERE, so a body zip cannot open - an encrypted member, a compression method
                    # zipfile lacks - is refused at admission, never met as a traceback in extraction
                    zf.read('word/document.xml')
        except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, RuntimeError, NotImplementedError,
                EOFError) as e:
            raise AdmissionRefused('not a Word document',
                                   f'it cannot be read as a .docx package ({e})', _TODO_CONVERT)
        if 'word/document.xml' not in names:
            raise AdmissionRefused('not a Word document',
                                   'it is a zip package with no Word document in it - a spreadsheet, '
                                   'a presentation, or another format', _TODO_CONVERT)
        if _MACRO_MAIN in types or any(n.lower().endswith('vbaproject.bin') for n in names):
            raise AdmissionRefused('macro-enabled',
                                   'it is macro-enabled - a .docm, or a package carrying a macro '
                                   'project - and the skill does not deliver macros',
                                   'open it in Word and save it as a .docx, which leaves the macros '
                                   'behind, and run the skill on that file')
        if ext != '.docx':
            raise AdmissionRefused('not a Word document',
                                   f'it is a Word package saved as "{ext or "no extension"}", not as a '
                                   '.docx', 'open it in Word and save it as a .docx, and run the skill '
                                   'on that file')
        return 'docx'
    if ext == '.xml':
        return 'xml'
    raise AdmissionRefused('not a Word document',
                           'it is not a Word package at all - a PDF, an image, a text file or another '
                           'format', _TODO_CONVERT)


def check_body(root):
    """Refuse a body this script cannot read, an image-only body, then a body over
    MAX_BODY_PARAGRAPHS - before extraction."""
    ns = etree.QName(root).namespace
    if ns != W:
        raise AdmissionRefused('not a Word document',
                               f'its body is written in a namespace this skill does not read ({ns}) - a '
                               '.docx saved as Strict Open XML, most likely',
                               'open it in Word and save it as an ordinary .docx, not Strict Open XML, '
                               'and run the skill on that file')
    has_text = any((t.text or '').strip() for t in root.iter(f'{{{W}}}t'))
    has_picture = any(True for _ in root.iter(f'{{{W}}}drawing', f'{{{W}}}pict'))
    if has_picture and not has_text:
        raise AdmissionRefused('image-only',
                               'its body holds pictures and no text - a scan, most likely - so there is '
                               'nothing to extract, and every check after this one would pass on nothing',
                               'run OCR to produce a .docx with real text, then run the skill on that file')
    n = sum(1 for _ in root.iter(f'{{{W}}}p'))
    if n > MAX_BODY_PARAGRAPHS:
        raise AdmissionRefused('over the size limit',
                               f'its body holds {n:,} paragraphs - every paragraph mark, empty ones and '
                               f'those in text boxes included - over the limit of {MAX_BODY_PARAGRAPHS:,}',
                               f'split it into documents of at most {MAX_BODY_PARAGRAPHS:,} paragraphs '
                               'each - at a schedule or annex boundary where there is one - and run the '
                               'skill on each')


def refuse_and_exit(refused, output_json=None):
    """The command line's form of a refusal: what, why and what to do, on stderr, exit 2. A
    paragraphs.json already at output_json is an EARLIER run's, and the refusal says so."""
    what, why, todo = refused.args
    bar = '=' * 60
    print(f'{bar}', file=sys.stderr)
    print('[extract_paragraphs] SKILL GATE FIRED — REFUSED AT ADMISSION.', file=sys.stderr)
    print(f'  This document is outside what the skill accepts: {what}.', file=sys.stderr)
    print(f'  Why: {why}.', file=sys.stderr)
    print(f'  What to do: {todo}.', file=sys.stderr)
    print('  Nothing was extracted and no paragraphs.json was written. The accepted input is', file=sys.stderr)
    print('  listed in skill Step 1b (skill-docs/01-setup-and-extract.md).', file=sys.stderr)
    if output_json and os.path.exists(output_json):
        print(f'  A paragraphs.json from an earlier run is still at {output_json}', file=sys.stderr)
        print("  and it is NOT this document's: do not go on from it.", file=sys.stderr)
    print(f'{bar}', file=sys.stderr)
    sys.exit(2)


def extract_paragraphs(input_path, output_json):
    # THE ENVELOPE FIRST (register L5): the container before it is opened, the body before a
    # paragraph is read. Either raises AdmissionRefused, and nothing below runs on a refused input.
    route = check_container(input_path)
    cascade = None                          # a raw .xml input has no styles part to read
    if route == 'docx':
        with zipfile.ZipFile(input_path) as zf:
            xml_bytes = zf.read('word/document.xml')
            cascade = read_style_cascade(zf)
        root = etree.fromstring(xml_bytes)
    else:
        tree = etree.parse(input_path)
        root = tree.getroot()
    check_body(root)

    paragraphs = []

    # IMPORTANT: root.iter() is recursive — it finds ALL w:p elements including those
    # nested inside tables (w:tbl/w:tr/w:tc/w:p), text boxes, and other containers.
    # This is critical for legal documents which often have signature blocks, schedules,
    # and form fields inside tables. The apply script MUST use the same recursive search
    # (findall('.//{W}p')) to match paragraphs correctly.
    for p_idx, p in enumerate(root.iter(f'{{{W}}}p')):
        ppr = p.find(f'{{{W}}}pPr')

        # Style
        style = None
        if ppr is not None:
            style_elem = ppr.find(f'{{{W}}}pStyle')
            if style_elem is not None:
                style = style_elem.get(f'{{{W}}}val')

        # Numbering
        num_id = None
        ilvl = None
        if ppr is not None:
            numpr = ppr.find(f'{{{W}}}numPr')
            if numpr is not None:
                numid_elem = numpr.find(f'{{{W}}}numId')
                ilvl_elem = numpr.find(f'{{{W}}}ilvl')
                num_id = numid_elem.get(f'{{{W}}}val') if numid_elem is not None else None
                ilvl = ilvl_elem.get(f'{{{W}}}val') if ilvl_elem is not None else None

        # Paragraph-level formatting (from pPr > rPr, the "default run props")
        p_bold = False
        p_italic = False
        p_font = None
        p_sz = None
        # rev38: tri-state captures of pPr/rPr bold/italic. The
        # paragraph-mark rPr can EXPLICITLY defeat a Heading-style bold or
        # italic by setting `<w:b w:val="0"/>` / `<w:i w:val="0"/>` on the
        # paragraph mark. has_prop() collapses absent and explicit-false
        # into the same False; the tri-state lets 04-translate's heading
        # rule distinguish "author defeated style" from "style cascade
        # wins". See post-mortem rev38 / Defect 3.
        p_rpr_b = None
        p_rpr_i = None
        if ppr is not None:
            p_rpr = ppr.find(f'{{{W}}}rPr')
            if p_rpr is not None:
                p_bold = has_prop(p_rpr, 'b')
                p_italic = has_prop(p_rpr, 'i')
                p_font, p_sz = get_font_info(p_rpr)
                p_rpr_b = get_prop_tristate(p_rpr, 'b')
                p_rpr_i = get_prop_tristate(p_rpr, 'i')

        # Extract runs with formatting
        runs = []
        char_offset = 0

        for r in p.iter(f'{{{W}}}r'):
            rpr = r.find(f'{{{W}}}rPr')

            # Collect text from ALL w:t elements in this run, not just the first.
            # A single w:r may contain multiple w:t elements separated by w:tab
            # or w:br elements (e.g. "11.3.1<tab>Il 10% del Corrispettivo...").
            # Using r.find('{W}t') would only return the first w:t, silently
            # dropping all subsequent text — a critical data-loss bug for
            # paragraphs where numbering and content share a single run.
            #
            # IMPORTANT: Do NOT insert tab/newline chars for w:tab / w:br here.
            # The apply_translations_textmatch.py script's get_paragraph_text()
            # joins w:t texts with no separator, and normalize_text() collapses
            # whitespace. Inserting separators here would cause text-match
            # failures. The w:tab / w:br elements are preserved in the XML
            # (only w:r content is replaced), so visual formatting is retained.
            text_parts = []
            for child in r:
                ctag = child.tag.split('}')[1] if '}' in child.tag else child.tag
                if ctag == 't' and child.text:
                    text_parts.append(child.text)

            text = ''.join(text_parts)

            if text:
                bold = has_prop(rpr, 'b') if rpr is not None else p_bold
                italic = has_prop(rpr, 'i') if rpr is not None else p_italic
                underline = has_prop(rpr, 'u')
                font, sz = get_font_info(rpr)
                color = get_color(rpr)

                run_info = {
                    "start": char_offset,
                    "end": char_offset + len(text),
                    "text": text,
                    "bold": bold,
                    "italic": italic,
                }
                if underline:
                    run_info["underline"] = True
                if font:
                    run_info["font"] = font
                elif p_font:
                    run_info["font"] = p_font
                if sz:
                    run_info["sz"] = sz
                elif p_sz:
                    run_info["sz"] = p_sz
                if color:
                    run_info["color"] = color
                # STEP 15: the LAST key, and only where the cascade says otherwise - so a reader
                # that drops it reads exactly the notes written before it existed.
                if cascade is not None:
                    differs = resolved_differences(cascade, r, rpr, run_info)
                    if differs:
                        run_info["resolved"] = differs

                runs.append(run_info)
                char_offset += len(text)

        # build full_text by walking the paragraph in document
        # order, emitting <w:t> text content AND ``\n`` at plain
        # ``<w:br/>`` positions (line breaks). Page breaks
        # (``<w:br w:type="page"/>``) emit no ``\n`` — they are
        # structural and irrelevant to the text content. The
        # ``\n`` emission is mirrored in
        # ``apply_translations_textmatch.py::get_paragraph_text`` so
        # text-matching at apply time stays aligned. Operators see
        # the ``\n`` in paragraphs.json's ``text`` field and naturally
        # write the same ``\n`` in their ``en`` translation; the
        # apply step's run-rebuilder converts ``\n`` in en back to
        # a real ``<w:br/>`` element (Fix 2a).
        full_text_pieces = []
        for child in p.iter():
            tag = child.tag
            if tag == f'{{{W}}}t' and child.text:
                full_text_pieces.append(child.text)
            elif tag == f'{{{W}}}br':
                br_type = child.get(f'{{{W}}}type', '')
                if br_type != 'page':
                    full_text_pieces.append('\n')
        full_text = ''.join(full_text_pieces)

        # For tracked-change paragraphs, also extract deleted text from w:delText
        # elements. These live inside w:del > w:r > w:delText and contain the
        # struck-through text that Word shows in redline view. The translator
        # must translate this separately (as "en_deleted") so the apply script
        # can replace it without leaving source-language remnants in the TC markup.
        deleted_text = None
        has_tc = False
        for tc_tag in ('ins', 'del', 'moveFrom', 'moveTo'):
            if p.find(f'{{{W}}}{tc_tag}') is not None:
                has_tc = True
                break
        if has_tc:
            dt_parts = []
            for dt in p.iter(f'{{{W}}}delText'):
                if dt.text:
                    dt_parts.append(dt.text)
            if dt_parts:
                deleted_text = ''.join(dt_parts)

        # For TC paragraphs, build an ordered segment list that captures the
        # paragraph's tracked-change structure: regular runs, insertions, and
        # deletions in document order. This lets the translator translate each
        # segment separately so the apply script can distribute each segment's
        # translation to only its own runs, keeping TC boundaries coherent.
        #
        # Phantom ins-wraps-del ("author A inserted, author B deleted A's
        # insertion") is a net no-op under both accept-all and reject-all
        # but is still visible with "Show Markup" on. It is emitted as a
        # distinct segment type ``ins_then_del`` so the translator can fill
        # in ``en`` and the apply step can write that English back into the
        # nested ``<w:delText>``. Without this, the source-language text
        # inside the nested del is unreachable by apply (which walks direct
        # children and collects only ``<w:t>`` under a top-level ``<w:ins>``)
        # and is also invisible to the accept-all remnant scanner (which
        # sees the phantom as empty).
        tc_segments = None
        # Detection for consecutive same-type ins/del XML-element clusters.
        # When two or more adjacent <w:ins> (or <w:del>) elements carry
        # fragmentary text like <w:ins>P</w:ins><w:ins>S</w:ins>, the merge
        # loop below collapses them into one tc_segment — but the XML still
        # holds them as separate elements at apply time. distribute_text_
        # across_elements then splits the English back into those same
        # fragments, and post_process.fix_spacing's alpha+alpha rule sees
        # the adjacency and inserts a space ("PS" becomes "P S"). The fix
        # is to insert ZWSP between such fragments when writing the
        # translation, so fix_spacing sees a separator and leaves them
        # alone. Flag the paragraph here so downstream tooling (the ZWSP
        # helper script and validate_apply's error output) can route to
        # the fix without the translator reverse-engineering the pattern.
        tc_cluster_hits = []
        if has_tc:
            raw_segs = []
            # Track the preceding XML-sibling's tc type so we can detect
            # adjacent same-type <w:ins> / <w:del> runs in raw XML order.
            prev_xml_tc_type = None
            run_span_count = 0
            for child in p:
                ctag = child.tag.split('}')[1] if '}' in child.tag else child.tag
                if ctag == 'pPr':
                    continue
                current_tc_type = None  # 'ins' / 'del' / 'ins_then_del' / None
                if ctag == 'del':
                    seg_text = ''.join(
                        dt.text or '' for dt in child.iter(f'{{{W}}}delText')
                    )
                    if seg_text:
                        raw_segs.append({'type': 'del', 'text': seg_text})
                        current_tc_type = 'del'
                elif ctag == 'ins':
                    # Does this ins contain any *non-nested* w:t runs? An
                    # ordinary insertion has <w:r><w:t>...</w:t></w:r> under
                    # it. A phantom ins-wraps-del instead has a <w:del>
                    # descendant and no top-level <w:t>.
                    has_top_t = any(
                        t.text for t in child.iter(f'{{{W}}}t')
                    )
                    # delText descendants — only populated when a <w:del>
                    # sits inside this <w:ins>.
                    nested_del_text = ''.join(
                        dt.text or '' for dt in child.iter(f'{{{W}}}delText')
                    )
                    if has_top_t and nested_del_text:
                        # REGISTER F1, phase 5 step 4: one author inserted words and another struck PART of them -
                        # kept runs and a nested <w:del> in one <w:ins>. The struck words had no segment of their own,
                        # so apply never wrote them and they stayed in the source language. Each child in document
                        # order: kept text an `ins` piece, a nested deletion an `ins_then_del` piece, as apply reads it.
                        for part in child:
                            if part.tag == f'{{{W}}}del':
                                part_text = ''.join(dt.text or '' for dt in part.iter(f'{{{W}}}delText'))
                                part_type = 'ins_then_del'
                            else:
                                part_text = ''.join(t.text or '' for t in part.iter(f'{{{W}}}t'))
                                part_type = 'ins'
                            if part_text:
                                raw_segs.append({'type': part_type, 'text': part_text})
                        current_tc_type = 'ins'
                    elif has_top_t:
                        seg_text = ''.join(
                            t.text or '' for t in child.iter(f'{{{W}}}t')
                        )
                        if seg_text:
                            raw_segs.append({'type': 'ins', 'text': seg_text})
                            current_tc_type = 'ins'
                    elif nested_del_text:
                        # Phantom: inserted-then-deleted content. No visible
                        # text in accept-all or reject-all view, but visible
                        # (as strike-through) with markup on. Emit as a
                        # dedicated segment so it round-trips through the
                        # translator.
                        raw_segs.append({
                            'type': 'ins_then_del',
                            'text': nested_del_text,
                        })
                        current_tc_type = 'ins_then_del'
                elif ctag == 'r':
                    seg_text = ''.join(
                        t.text or '' for t in child.iter(f'{{{W}}}t')
                    )
                    if seg_text:
                        raw_segs.append({'type': 'regular', 'text': seg_text})
                # bookmarkStart, bookmarkEnd, proofErr, etc — skip
                # (current_tc_type remains None, which correctly breaks the run)

                # Track adjacent-same-type runs. Bump run_span_count when
                # current and previous tc types match; record the hit when
                # the run ends (or at end of paragraph below) with 2+.
                if current_tc_type is not None:
                    if current_tc_type == prev_xml_tc_type:
                        run_span_count += 1
                    else:
                        if run_span_count >= 2:
                            tc_cluster_hits.append({
                                'type': prev_xml_tc_type,
                                'count': run_span_count,
                            })
                        run_span_count = 1
                        prev_xml_tc_type = current_tc_type
                else:
                    # Break the run (regular text or phantom segment between
                    # two ins/del clusters).
                    if run_span_count >= 2:
                        tc_cluster_hits.append({
                            'type': prev_xml_tc_type,
                            'count': run_span_count,
                        })
                    run_span_count = 0
                    prev_xml_tc_type = None
            # Flush pending run at end of paragraph.
            if run_span_count >= 2:
                tc_cluster_hits.append({
                    'type': prev_xml_tc_type,
                    'count': run_span_count,
                })

            # Merge consecutive segments of the same type
            if raw_segs:
                tc_segments = [dict(raw_segs[0])]
                for seg in raw_segs[1:]:
                    if tc_segments[-1]['type'] == seg['type']:
                        tc_segments[-1]['text'] += seg['text']
                    else:
                        tc_segments.append(dict(seg))

        entry = {
            "idx": p_idx,
            "text": full_text,
            "runs": runs,
            "en": None,
            "en_runs": None,
        }
        if deleted_text:
            entry["deleted_text"] = deleted_text
        if has_tc:
            entry["has_track_changes"] = True
        if tc_segments:
            entry["tc_segments"] = tc_segments
        if tc_cluster_hits:
            # Advisory flag — marks paragraphs where 2+ adjacent <w:ins> or
            # <w:del> XML elements will be merged into a single tc_segment
            # but remain as separate XML elements at apply time. The
            # translator / ZWSP helper / validate_apply error output use
            # this hint to route to the "Scrambled / character-fragmented
            # whole-word edits" fix in `skill-docs/04-translate.md` without reverse-
            # engineering the pattern each time.
            entry["tc_cluster_hits"] = tc_cluster_hits
        if style:
            entry["style"] = style
        if num_id:
            entry["numId"] = num_id
        if ilvl:
            entry["ilvl"] = ilvl
        if p_bold:
            entry["p_bold"] = True
        if p_italic:
            entry["p_italic"] = True
        # rev38: emit tri-state pPr/rPr only when the paragraph mark
        # carries an explicit setting (non-null). The translator uses
        # `p_rpr_b == "false"` to recognise a paragraph that explicitly
        # defeats style-inherited bold (ditto p_rpr_i for italic). When
        # both are null (the common case), the field is omitted to keep
        # the JSON small and visually identical to the pre-rev38 output
        # for documents that don't exercise this defect class.
        if p_rpr_b is not None:
            entry["p_rpr_b"] = p_rpr_b
        if p_rpr_i is not None:
            entry["p_rpr_i"] = p_rpr_i
        # SUB-STEP 18.5 (a): the LAST keys, and only where non-zero - so a reader that drops them reads exactly the
        # notes written before they existed.
        n_tabs, toc_ends = tabs_between(p)
        if n_tabs:
            entry["tabs_between"] = n_tabs
        if toc_ends:
            entry["toc_ends"] = toc_ends

        paragraphs.append(entry)

    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(paragraphs, f, ensure_ascii=False, indent=1)

    non_empty = sum(1 for p in paragraphs if p["text"].strip())
    print(f"Extracted {len(paragraphs)} paragraphs ({non_empty} non-empty) to {output_json}")

    # THE CONTAINER INVENTORY, SAID OUT LOUD. Branch 7. Extraction has always folded a
    # container's text into the paragraph's `text`, silently -- so the operator translated a
    # sentence without being told that part of it lives somewhere apply might not reach. A
    # count here costs one line and is the difference between an inventory that is explicit
    # and one that merely exists in the source.
    #
    # AN UNLISTED CONTAINER IS REPORTED HERE AND REFUSED AT APPLY, NOT REFUSED HERE. Reading
    # is recursive, so nothing is stranded at this step; the stranding happens when the
    # English goes back. Blocking extraction would stop the run before the operator had
    # anything to look at, which is a worse place to fail.
    seen, unlisted = {}, {}
    for p_el in root.iter(f'{{{W}}}p'):
        for child in p_el:
            name = child.tag.rsplit('}', 1)[-1]
            if name in ('pPr', 'r'):
                continue
            has_text = any(
                t.text and t.text.strip()
                for rr in child.iter(f'{{{W}}}r') for t in rr.iter(f'{{{W}}}t'))
            if not has_text:
                continue
            (seen if name in _CONTAINER_KNOWN else unlisted)[name] = \
                (seen if name in _CONTAINER_KNOWN else unlisted).get(name, 0) + 1
    if seen:
        print("  CONTAINERS carrying text, folded into the paragraphs above: "
              + ", ".join(f"<w:{k}> {v}" for k, v in sorted(seen.items())))
    if unlisted:
        print("  CONTAINER NOT IN THE INVENTORY, and it carries text: "
              + ", ".join(f"<w:{k}> {v}" for k, v in sorted(unlisted.items())))
        print("    apply_translations_textmatch.py will REFUSE this document rather than "
              "leave that text in the source language on a delivered page. Add the element "
              "to _CONTAINER_RECURSE in BOTH scripts, with a fixture that reproduces the "
              "stranding first.")
    if not seen and not unlisted:
        print("  CONTAINERS carrying text: none — the inventory had nothing to reach")

    # A RUBY ANNOTATION, NAMED (step 18, sub-step 18.6; register A21). A reading set over its base
    # is folded into `text` beside it, glued, and apply cannot put the annotation back: one `en`
    # string says nothing of which characters were the reading. The repair is declared, not built;
    # the operator is told here, and validate_apply --delivered names the loss as layout/ruby.
    # Printed only, by the idx of the paragraph that owns it; paragraphs.json is unchanged.
    p_tag = f'{{{W}}}p'
    p_all = list(root.iter(p_tag))
    p_at = {el: i for i, el in enumerate(p_all)}
    ruby_at = {}
    for rb in root.iter(f'{{{W}}}ruby'):
        owner = next(rb.iterancestors(p_tag), None)
        if owner is not None:
            ruby_at[p_at[owner]] = ruby_at.get(p_at[owner], 0) + 1
    if ruby_at:
        shown = sorted(ruby_at.items())
        print(f"  RUBY ANNOTATION (register A21): {sum(ruby_at.values())} in {len(ruby_at)} paragraph(s) - "
              + ", ".join(f"idx={i} ({n})" for i, n in shown[:20])
              + (f", ... {len(shown) - 20} more" if len(shown) > 20 else ""))
        print("    Each reading arrives GLUED to its base, side by side, in `text`: translate the base. "
              "Apply cannot rebuild the annotation, so validate_apply --delivered names its loss as "
              "layout/ruby, blocking - SKILL.md rule 5b's case, the reader told.")

    # Highlight consecutive-same-type TC clusters so the translator sees
    # them BEFORE burning cycles on the translation pass. Each entry lists
    # the paragraph idx and the type+count of the merged XML-element cluster.
    cluster_entries = [
        (e["idx"], e.get("tc_cluster_hits") or [])
        for e in paragraphs
        if e.get("tc_cluster_hits")
    ]
    if cluster_entries:
        total_clusters = sum(len(hits) for _, hits in cluster_entries)
        print(
            f"  TC-CLUSTER WARNING: {len(cluster_entries)} paragraph(s) "
            f"contain {total_clusters} consecutive-same-type <w:ins>/<w:del> "
            f"cluster(s). apply_translations_textmatch.py inserts a ZWSP at "
            f"the wrapper boundary automatically ; run "
            f"'python scripts/validate_apply.py <paragraphs.json> "
            f"--report-clusters' for a belt-and-suspenders inspection:"
        )
        for idx, hits in cluster_entries[:10]:
            summary = ', '.join(
                f"{h['count']}× <w:{h['type']}>" for h in hits
            )
            print(f"    idx={idx}: {summary}")
        if len(cluster_entries) > 10:
            print(f"    ... {len(cluster_entries) - 10} more (suppressed)")

    # aux-file content summary. Print every substantive
    # footnote / endnote / comment found in the source document so the
    # operator sees the content upfront and cannot conclude "no
    # substantive content" from a partial preview of the raw XML. This
    # is the primary mechanism that surfaces aux content for
    # translation in Step 8c (comments) / Step 8d (footnotes,
    # endnotes). Skipped when the input was a raw document.xml (no
    # access to the surrounding ZIP).
    if input_path.lower().endswith('.docx'):
        try:
            with zipfile.ZipFile(input_path) as zf:
                names = set(zf.namelist())
                summaries = []
                # Footnotes
                if 'word/footnotes.xml' in names:
                    fn_summary = _summarise_aux_xml(
                        zf.read('word/footnotes.xml').decode(
                            'utf-8', errors='replace'),
                        'footnote', label='word/footnotes.xml')
                    if fn_summary['substantive']:
                        summaries.append(fn_summary)
                # Endnotes
                if 'word/endnotes.xml' in names:
                    en_summary = _summarise_aux_xml(
                        zf.read('word/endnotes.xml').decode(
                            'utf-8', errors='replace'),
                        'endnote', label='word/endnotes.xml')
                    if en_summary['substantive']:
                        summaries.append(en_summary)
                # Comments
                if 'word/comments.xml' in names:
                    cm_summary = _summarise_aux_xml(
                        zf.read('word/comments.xml').decode(
                            'utf-8', errors='replace'),
                        'comment', label='word/comments.xml')
                    if cm_summary['substantive']:
                        summaries.append(cm_summary)
                # Glossary — register C19, added 2026-09-09.
                #
                # THIS IS THE ROUTE IN, AND ITS ABSENCE IS HALF THE DEFECT. C19's row frames
                # the gap as the repackager's; measured, extraction never read the part
                # either, so an operator was never told there was anything to translate. On
                # the batch arm the part shipped byte-identical and untranslated and neither
                # the forensic log nor the narrative mentioned the glossary once — which is
                # what "no route in" looks like from the operator's side.
                #
                # FULL ZIP PATH, NEVER A BASENAME: 'word/glossary/document.xml' and
                # 'word/document.xml' share the basename 'document.xml', and a listing keyed
                # on basenames once made a whole glossary directory disappear and produced a
                # written "C19 did not recur" that re-measuring refuted.
                if 'word/glossary/document.xml' in names:
                    gl_summary = _summarise_aux_xml(
                        zf.read('word/glossary/document.xml').decode(
                            'utf-8', errors='replace'),
                        'glossary building block',
                        label='word/glossary/document.xml')
                    if gl_summary['substantive']:
                        summaries.append(gl_summary)
                if summaries:
                    print()
                    print('=' * 60)
                    print('AUX-FILE CONTENT SUMMARY (Step 2)')
                    print('=' * 60)
                    print('The source document contains substantive '
                          'auxiliary content that you MUST translate:')
                    print()
                    for s in summaries:
                        print(f"  {s['label']} — {len(s['substantive'])} "
                              f"substantive {s['kind']}(s):")
                        for entry_id, snippet in s['substantive'][:10]:
                            print(f"    id={entry_id}: {snippet[:120]!r}")
                        if len(s['substantive']) > 10:
                            print(f"    ... {len(s['substantive']) - 10} "
                                  f"more (suppressed)")
                    print()
                    print('Translate these in Step 8c (comments), '
                          'Step 8d (footnotes/endnotes) and '
                          'Step 8e (glossary) before Step 9 '
                          '(quality check).')
                    print('Pass the corresponding --comments / '
                          '--footnotes / --endnotes / --glossary flag to '
                          'repack_docx.py in Step 10 so the '
                          'translated copies are bundled.')
                    if any(s['kind'].startswith('glossary') for s in summaries):
                        # SAID HERE BECAUSE THIS IS WHERE THE OPERATOR IS LOOKING. The
                        # glossary is the one auxiliary part whose flag is not optional:
                        # repack REFUSES without it rather than warning, because a warning
                        # is the control that already failed on this part.
                        print()
                        print('  NOTE — the glossary is the one auxiliary part whose '
                              'flag is MANDATORY. repack_docx.py REFUSES to bundle a '
                              'document whose')
                        print('  original carries a text-bearing '
                              'word/glossary/document.xml unless --glossary is passed. '
                              'A glossary building block')
                        print('  supplies the placeholder text a content control '
                              'DISPLAYS while it is empty, so leaving it untranslated '
                              'can put the source')
                        print('  language on the page. If you read it and judge that it '
                              'needs no translation, pass the original part to the same '
                              'flag.')
                # GRAPHIC METADATA — register A19, added 2026-09-09.
                #
                # A SEPARATE SUMMARY, NOT A ROW IN THE ONE ABOVE, and the reason is that the
                # aux summary's promise is "you MUST translate this". Two of these five
                # surfaces CANNOT be translated by this pipeline at all, so filing them
                # under that heading would issue an instruction with no compliant way to
                # obey it — which is the shape CLAUDE.md 5.9 forbids in a gate and is no
                # better in a report.
                _print_graphic_metadata_summary(zf)
        except (zipfile.BadZipFile, OSError):
            # Source not a zip — skip the aux summary.
            pass

# ──────────────────────────────────────────────────────────────────────
# GRAPHIC METADATA — register A19.
#
# Translatable text that is held in an ATTRIBUTE, or in a part no paragraph reaches. Nothing
# else in this pipeline reports it, and until 2026-09-09 nothing acknowledged the gap either:
# measured across both shipped trees, 396 files with a control needle firing, `docPr`,
# `SmartArt`, `w:drawing`, `a:graphic`, `c:title`, `wp:inline` and `diagrams` were ALL ZERO.
#
# WHY ALT TEXT IS NOT COSMETIC. A `@descr` is what a screen reader speaks. Leaving it in the
# source language is an accessibility defect as well as a translation gap — which is why the
# scope went wider than report-only.
#
# TWO ROUTES, AND THE REPORT NAMES WHICHEVER APPLIES:
#   header/footer parts — TRANSLATED, in Step 8b, through translate_headers_footers.py's
#                         existing --extract / --apply round-trip, which repack already
#                         bundles via --headers-footers-dir.
#   everything else     — REPORTED ONLY. There is no route, and a report is the honest form
#                         of "fails loudly rather than shipping silently" where a refusal
#                         would have no compliant exit: the source is the client's own
#                         document and the operator cannot edit it to satisfy a checker.
# ──────────────────────────────────────────────────────────────────────

# (element localname, attribute name, the surface's name in the report). Matched on the
# LOCALNAME so a document that binds `wp:`/`pic:`/`v:` to a different prefix still matches —
# a prefix is a document's choice, never an identity.
_GRAPHIC_ATTR_SURFACES = (
    ('docPr', 'descr', 'wp:docPr/@descr'),
    ('docPr', 'title', 'wp:docPr/@title'),
    ('cNvPr', 'descr', 'pic:cNvPr/@descr'),
    ('cNvPr', 'title', 'pic:cNvPr/@title'),
    # VML. VML is a THIRD of the real graphic population — 5 of the corpus's 14 graphics are
    # `w:pict` — and A19's row does not mention it at all.
    ('shape', 'alt', 'v:shape/@alt'),
    ('image', 'alt', 'v:image/@alt'),
    ('rect', 'alt', 'v:rect/@alt'),
    ('group', 'alt', 'v:group/@alt'),
)

# THE TWO PART-LEVEL SURFACES ARE MATCHED BY NAMESPACE, NOT BY LOCALNAME, AND THAT IS A
# MEASURED CORRECTION RATHER THAN A PRECAUTION. Written first as `localname in ('title','t')`
# it reported the chart part as FOUR surfaces instead of two and labelled each of them BOTH
# `c:title` AND `dgm:t` — because `a:t`, the DrawingML text run inside a chart title, has the
# localname `t` as well. The diagram part doubled the same way. `w:t` would have joined them
# on any part holding one.
#
# So: localname-matching is right for the ATTRIBUTE surfaces above, whose element names are
# unambiguous, and WRONG here, where `t` is one of the most reused names in OOXML. Caught by
# running the report and reading its output, not by reading the code — CLAUDE.md 5.1.
_CHART_NS = 'http://schemas.openxmlformats.org/drawingml/2006/chart'
_DIAGRAM_NS = 'http://schemas.openxmlformats.org/drawingml/2006/diagram'
_PART_TEXT_SURFACES = (
    (f'{{{_CHART_NS}}}title', 'c:title'),
    (f'{{{_DIAGRAM_NS}}}t', 'dgm:t'),
)

def _localname(el):
    tag = el.tag
    if not isinstance(tag, str):
        return ''
    return tag.rsplit('}', 1)[-1]

def _graphic_metadata_route(part_name):
    """'step8b' where a translation route exists, 'none' where it does not.

    The basename decides, and it is taken from the FULL ZIP PATH deliberately: a listing
    keyed on basenames once made a whole glossary directory disappear, because
    'word/glossary/document.xml' and 'word/document.xml' share one (register C19).
    """
    base = part_name.rsplit('/', 1)[-1]
    if base.startswith('header') or base.startswith('footer'):
        return 'step8b'
    return 'none'

def graphic_metadata_surfaces(zf):
    """Every graphic surface holding non-whitespace text, in document order, per part.

    Returns a list of dicts: part, surface, text, route. SHARED WITH
    translate_headers_footers.py, which offers the 'step8b' ones for translation — one
    inventory read by both halves, which is branch 7's whole rule. A second list would be a
    second thing to go stale, and the one that lost would be silent.
    """
    found = []
    for name in sorted(zf.namelist()):
        if not name.startswith('word/') or not name.endswith('.xml'):
            continue
        try:
            root = etree.fromstring(zf.read(name))
        except (etree.XMLSyntaxError, KeyError, OSError):
            # A part that cannot be parsed is REPORTED as unreadable rather than skipped:
            # a scan whose denominator can shrink in silence is not a scan.
            found.append({'part': name, 'surface': '(unreadable)', 'text': '',
                          'route': 'none'})
            continue
        route = _graphic_metadata_route(name)
        for el in root.iter():
            ln = _localname(el)
            for want_el, attr, surface in _GRAPHIC_ATTR_SURFACES:
                if ln != want_el:
                    continue
                val = el.get(attr)
                if val and val.strip():
                    found.append({'part': name, 'surface': surface,
                                  'text': val, 'route': route})
            # Chart and axis titles, and SmartArt node text. Both live in their own part,
            # reachable only through a relationship, and both are DETECTED-ONLY: there is no
            # corpus instance to verify a translation against, so nothing here claims one.
            for want_tag, surface in _PART_TEXT_SURFACES:
                if el.tag != want_tag:
                    continue
                # The visible words are in the DrawingML runs underneath, `a:t`. Gathering
                # them by localname is safe HERE, inside a known container.
                txt = ''.join(t.text or '' for t in el.iter()
                              if _localname(t) == 't' and t.text)
                if txt.strip():
                    found.append({'part': name, 'surface': surface,
                                  'text': txt, 'route': 'none'})
    return found

def _print_graphic_metadata_summary(zf):
    """Print the graphic-metadata report, or nothing at all when there is nothing to say.

    A report that fires on every document is not a report. Every fixture and every corpus
    document with no graphic must print NOTHING here.
    """
    surfaces = graphic_metadata_surfaces(zf)
    if not surfaces:
        return
    by_part = {}
    for s in surfaces:
        by_part.setdefault(s['part'], []).append(s)
    print()
    print('=' * 60)
    print('GRAPHIC METADATA SUMMARY (Step 2) — register A19')
    print('=' * 60)
    print('This document holds translatable text in GRAPHIC METADATA — an XML '
          'ATTRIBUTE, or a')
    print('part no paragraph reaches. NOTHING ELSE in this pipeline reports it, '
          'so it is easy')
    print('to deliver a document whose every paragraph is English and whose '
          'pictures are not.')
    print()
    for part in sorted(by_part):
        items = by_part[part]
        route = items[0]['route']
        banner = ('TRANSLATE IN STEP 8b'
                  if route == 'step8b' else 'NO ROUTE — REPORTED ONLY')
        print(f"  {part} — {len(items)} surface(s), {banner}:")
        for s in items:
            print(f"    {s['surface']}: {s['text'][:200]!r}")
    print()
    print('  A `@descr` is what a SCREEN READER speaks, so source-language alt '
          'text is an')
    print('  accessibility defect as well as a translation gap.')
    print()
    print('  TRANSLATE IN STEP 8b — the sub-step is Step 8b.2b. Header and footer '
          'surfaces')
    print('  ride the same --extract / --apply round-trip as header and footer '
          'paragraphs,')
    print('  and repack bundles them')
    print('  through --headers-footers-dir. They appear in headers_footers.json '
          'with')
    print('  "kind": "graphic_metadata". Fill `en` exactly as you would for a '
          'paragraph.')
    print()
    print('  NO ROUTE — REPORTED ONLY: this pipeline cannot translate a body '
          'drawing, a chart')
    print('  title or SmartArt text. That is a KNOWN GAP, not a pass. Report it '
          'in the run')
    print('  report and do NOT edit the source document to work around it.')

def _summarise_aux_xml(raw_xml, kind, label):
    """Parse an OOXML aux-file string and return a dict
    ``{'label': ..., 'kind': ..., 'substantive': [(id, snippet), ...]}``
    listing every entry that has translatable text after stripping the
    well-known structural placeholders.

    For footnotes / endnotes: any ``<w:footnote>`` / ``<w:endnote>``
    whose ``w:type`` is NOT ``separator`` or ``continuationSeparator``
    AND has at least one ``<w:t>`` with non-whitespace text.

    For comments: any ``<w:comment>`` with at least one ``<w:t>`` of
    non-whitespace text.

    For glossary building blocks: any ``<w:docPart>`` with at least one
    ``<w:t>`` of non-whitespace text. Its identifier is the docPart NAME
    rather than a numeric id, because that is what the body references —
    measured on the one corpus carrier, 10 of 10 docPart names appear
    verbatim in ``word/document.xml``, addressed by
    ``<w:placeholder><w:docPart w:val="..."/></w:placeholder>``. Register C19.
    """
    import re as _re
    # regex compilation moved up; var renamed pattern_re to
    # shift content past the byte position where install pipeline was
    # observed truncating extract_paragraphs.py.
    if kind in ('footnote', 'endnote'):
        pattern_re = _re.compile(
            r'<w:(?:footnote|endnote)\b([^>]*)>(.*?)</w:(?:footnote|endnote)>',
            _re.DOTALL)
    elif kind.startswith('glossary'):
        # The whole <w:docPart> ... </w:docPart>, non-greedily. `w:docPartPr` and
        # `w:docPartBody` are children and neither matches `<w:docPart\b` — the `\b`
        # is what stops it, so it must not be dropped.
        pattern_re = _re.compile(
            r'<w:docPart\b([^>]*)>(.*?)</w:docPart>',
            _re.DOTALL)
    else:
        pattern_re = _re.compile(
            r'<w:comment\b([^>]*)>(.*?)</w:comment>',
            _re.DOTALL)
    substantive = []
    for m in pattern_re.finditer(raw_xml):
        attrs = m.group(1)
        body = m.group(2)
        if 'w:type=' in attrs:
            type_match = _re.search(
                r'w:type="(separator|continuationSeparator)"', attrs)
            if type_match:
                continue
        if kind.startswith('glossary'):
            # A docPart's identity is its NAME, and the name lives in a CHILD element
            # (w:docPartPr/w:name/@w:val), not in the opening tag's attributes — so the
            # w:id search below finds nothing here and would report every entry as '?'.
            name_match = _re.search(
                r'<w:docPartPr>.*?<w:name w:val="([^"]*)"', body, _re.DOTALL)
            entry_id = name_match.group(1) if name_match else '?'
        else:
            id_match = _re.search(r'w:id="([^"]+)"', attrs)
            entry_id = id_match.group(1) if id_match else '?'
        # Concatenate all <w:t> contents
        text_parts = _re.findall(r'<w:t[^>]*>([^<]*)</w:t>', body)
        text = ''.join(text_parts).strip()
        if text:
            substantive.append((entry_id, text))
    return {'label': label, 'kind': kind, 'substantive': substantive}

if __name__ == '__main__':
    # C29: a character the console cannot show prints as an escape, never as a crash.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(errors='backslashreplace')
        except (AttributeError, ValueError):
            pass
    _check_self_integrity()
    # Every file of the install against its manifest, before the arguments are read - so no --help hides it.
    _verify_install()
    if len(sys.argv) != 3:
        print("Usage: extract_paragraphs.py <input.docx|document.xml> <output.json>")
        print()
        print("Accepts either a .docx file (reads from ZIP) or a raw document.xml path (.xml).")
        sys.exit(1)
    try:
        extract_paragraphs(sys.argv[1], sys.argv[2])
    except AdmissionRefused as refused:
        refuse_and_exit(refused, sys.argv[2])

# === SKILL FILE COMPLETE ===
