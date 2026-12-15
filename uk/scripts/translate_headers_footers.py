"""Translate text in word/headerN.xml and word/footerN.xml files.

OOXML stores page headers and footers in separate XML files alongside
document.xml. These typically contain short boilerplate — signature blocks
("represented by:", "Obligor", "Beneficiary"), draft watermarks
("TERVEZET – MINDEN JOG FENNTARTVA"), document management references, and
page numbers. Because the main translation pipeline only processes
document.xml (and optionally footnotes/endnotes/comments), header/footer
text is silently left in the source language.

This script has THREE modes. The scaffold+apply round-trip is the
recommended path. The legacy dictionary-lookup mode is kept as a
backwards-compatible fallback for documents whose headers/footers contain
only known boilerplate (watermarks, standardised role labels).

MODE 1 — Extract (recommended, first half of the round-trip):
    python translate_headers_footers.py <original.docx> --extract <scaffold.json>

    Reads all word/header*.xml and word/footer*.xml from the .docx,
    extracts every non-empty paragraph, and writes a JSON scaffold. Each
    entry carries its source file, its paragraph index within that file,
    the source text, per-run formatting metadata, and an empty `en`
    field. The operator (with the skill's LLM + lexicons) fills in `en`
    for every entry the same way they fill body paragraphs.json.

    For entries that must be preserved verbatim (project names, entity
    names, pure numbers, reference codes), the operator sets `en` equal
    to `text`, or leaves it null — both produce the same result.

MODE 2 — Apply (recommended, second half of the round-trip):
    python translate_headers_footers.py <original.docx> <output_dir> --apply <scaffold.json>

    Reads the filled-in JSON, groups entries by source file, and writes
    a translated copy of each header/footer XML to <output_dir>/word/.
    For each paragraph whose `en` field is set, replaces the paragraph's
    text while preserving all run properties (w:sz, w:rFonts, w:color,
    w:b, w:i, etc.). Entries with `en == null` or `en == ""` are left
    verbatim.

    GRAPHIC METADATA (register A19). An entry with "kind":
    "graphic_metadata" is a picture's alt text, which lives in an XML
    ATTRIBUTE and so is reached by no paragraph loop -- and a `@descr`
    is what a screen reader speaks. Those entries are matched by their
    source VALUE, never by an index, and only the attribute is written:
    the element, its @id and its @name are left alone, @name being what
    Word assigns rather than prose. An entry with NO "kind" key is a
    paragraph entry, which is what every scaffold written before
    2026-09-09 looks like.

MODE 3 — Legacy dictionary lookup (fallback):
    python translate_headers_footers.py <original.docx> <output_dir> --language <lang>

    Applies a built-in boilerplate map for the given source language.
    Kept for speed on documents where the only header/footer changes are
    watermarks and standardised role labels. Prints a one-line notice
    recommending the round-trip for documents with free-text headers.

Example:
    # Round-trip (recommended)
    python translate_headers_footers.py original_hu.docx --extract work/hu/headers_footers.json
    # ... operator translates the JSON ...
    python translate_headers_footers.py original_hu.docx work/hu/final --apply work/hu/headers_footers.json

    # Legacy (only if you know the headers only need watermark flips)
    python translate_headers_footers.py original_hu.docx work/hu/final --language hungarian
"""
import sys
import os
import re
import json
import zipfile
import argparse
import lxml.etree as ET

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



W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

# ──────────────────────────────────────────────────────────────────────
# GRAPHIC METADATA — register A19. ONE INVENTORY, READ BY BOTH HALVES.
#
# A19's own remedy is that "extraction and apply must share an explicit, tested inventory",
# so the surface list is NOT restated here: it is imported from extract_paragraphs.py, which
# reports it in Step 2. Two lists that must agree will disagree, and the one that loses is
# silent — which is the defect this branch exists to stop repeating.
#
# THE FALLBACK IS THE HOUSE PATTERN, copied from validate_apply.py's import of post_process:
# a partial install must degrade to a NAMED refusal, never to a silent skip. If the inventory
# cannot be imported, the graphic-metadata surfaces are simply not offered — and --extract
# SAYS SO, because a scaffold that quietly stops offering them looks exactly like a document
# that has none.
# ──────────────────────────────────────────────────────────────────────
# AND THE IMPORT MUST NOT LEAVE A .pyc INSIDE THE SHIPPED TREE. Python writes bytecode beside
# the module it imported, so importing a sibling script puts `scripts/__pycache__/` into the
# operator's installed skill -- and the release packager zips this tree. `precommit_gate.py`
# check 6 caught exactly that on the commit that added this import; register I-18 is the same
# defect arriving from a test harness rather than from the skill itself.
#
# THE GUARD GOES HERE, NEXT TO THE IMPORT, RATHER THAN IN WHATEVER CALLS THIS SCRIPT, because
# a caller that has to remember an environment variable is a caller that will not. This one
# line covers the callers that do not exist yet.
#
# FOUR OTHER SCRIPTS IN THIS TREE IMPORT A SIBLING THE SAME WAY AND NONE OF THEM GUARDS --
# apply_translations_textmatch.py, quality_check.py, repack_docx.py, validate_apply.py. That
# is a class rather than an instance and it is NOT fixed here: a line added to apply would
# change what tools/apply_corpus_diff.py is comparing, mid-slice, in a slice about graphic
# metadata. Reported for its own decision instead of patched in passing.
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
    from extract_paragraphs import (                                    # noqa: E402
        _GRAPHIC_ATTR_SURFACES, graphic_metadata_surfaces)
    _GRAPHICS_AVAILABLE = True
except (ImportError, SyntaxError) as _exc:
    if _sibling_cut_short('extract_paragraphs.py', _exc):  # present but cut short: a broken install, rule 6
        _sibling_integrity_exit('extract_paragraphs.py', _exc)
    _GRAPHIC_ATTR_SURFACES = ()
    _GRAPHICS_AVAILABLE = False

    def graphic_metadata_surfaces(zf):                    # type: ignore[no-redef]
        return []

# ──────────────────────────────────────────────────────────────────────
# Legacy dictionary-lookup maps (Mode 3 only).
#
# The scaffold+apply round-trip (Modes 1 & 2) handles arbitrary header
# content correctly because the operator translates each paragraph in
# context with the lexicons. These dictionaries remain only as a
# fast-path fallback for documents whose headers contain nothing but
# standardised boilerplate (watermarks, role labels). They are NOT a
# substitute for the round-trip on anything that has free-text content
# (agreement titles, version labels, month names, initialling boxes,
# custom watermarks, compliance stamps).
#
# Their FURNITURE renderings - the dating label, the signature-block
# labels - follow the furniture conventions in references/general-
# legal.md, never the reverse; a development test holds them to it.
# ──────────────────────────────────────────────────────────────────────

HUNGARIAN_MAP = {
    # Signature block roles
    'Kötelezett': 'Obligor',
    'Jogosult': 'Beneficiary',
    'Hitelező': 'Lender',
    'Adós': 'Borrower',
    'Kölcsönadó': 'Lender',
    'Kölcsönvevő': 'Borrower',
    'Eladó': 'Seller',
    'Vevő': 'Buyer',
    'Bérbeadó': 'Lessor',
    'Bérlő': 'Lessee',
    'Zálogkötelezett': 'Pledgor',
    'Zálogjogosult': 'Pledgee',
    'Kezes': 'Guarantor',
    'Megbízó': 'Principal',
    'Meghatalmazott': 'Attorney-in-Fact',
    'Ügyvezető': 'Managing Director',
    'Igazgatósági tag': 'Board Member',
    'Cégvezető': 'Company Director',
    'Ügyvéd': 'Attorney',
    'Közjegyző': 'Notary Public',
    # Signature formulas
    'képviseli': 'represented by',
    'Képviseli': 'Represented by',
    'Beosztása:': 'Title:',
    'Beosztása': 'Title',
    'Aláírás:': 'Signature:',
    'Aláírás': 'Signature',
    'Név:': 'Name:',
    'Dátum:': 'Date:',
    'Kelt:': 'Signed at',
    'Kelt': 'Signed at',
    'napján': '',
    # Countersignature / notarial
    'A jelen okiratot ezennel ellenjegyzem': 'I hereby countersign this deed',
    'Ellenjegyző Ügyvéd': 'Countersigning Attorney',
    'Ellenjegyző ügyvéd': 'Countersigning attorney',
    'KASZ:': 'Bar reg. no.:',
    'KASZ': 'Bar reg. no.',
    # Draft watermarks
    'TERVEZET': 'DRAFT',
    'MINDEN JOG FENNTARTVA': 'WITHOUT PREJUDICE',
    'TOVÁBBI EGYEZTETÉSEK TÁRGYA': 'SUBJECT TO COMMENTS',
    'BIZALMAS': 'CONFIDENTIAL',
    'TITKOS': 'CONFIDENTIAL',
    # Document references
    'oldal': 'page',
    'Oldal': 'Page',
}

ITALIAN_MAP = {
    # Signature block roles
    'Obbligato': 'Obligor',
    'Beneficiario': 'Beneficiary',
    'Mutuante': 'Lender',
    'Mutuatario': 'Borrower',
    'Venditore': 'Seller',
    'Acquirente': 'Buyer',
    'Locatore': 'Lessor',
    'Conduttore': 'Lessee',
    'Garante': 'Guarantor',
    'Mandante': 'Principal',
    'Procuratore': 'Attorney-in-Fact',
    'Amministratore Delegato': 'Managing Director',
    'Legale Rappresentante': 'Legal Representative',
    'Notaio': 'Notary Public',
    'Avvocato': 'Attorney',
    # Signature formulas
    'rappresentato da': 'represented by',
    'Rappresentato da': 'Represented by',
    'Qualifica:': 'Title:',
    'Firma:': 'Signature:',
    'Nome:': 'Name:',
    'Data:': 'Date:',
    # Draft watermarks
    'BOZZA': 'DRAFT',
    'RISERVATO': 'CONFIDENTIAL',
    'SENZA PREGIUDIZIO': 'WITHOUT PREJUDICE',
    'SOGGETTO A COMMENTI': 'SUBJECT TO COMMENTS',
}

GERMAN_MAP = {
    'Schuldner': 'Obligor',
    'Begünstigter': 'Beneficiary',
    'Darlehensgeber': 'Lender',
    'Darlehensnehmer': 'Borrower',
    'Verkäufer': 'Seller',
    'Käufer': 'Buyer',
    'Vermieter': 'Lessor',
    'Mieter': 'Lessee',
    'Bürge': 'Guarantor',
    'Geschäftsführer': 'Managing Director',
    'Notar': 'Notary Public',
    'Rechtsanwalt': 'Attorney',
    'vertreten durch': 'represented by',
    'Vertreten durch': 'Represented by',
    'Unterschrift:': 'Signature:',
    'Name:': 'Name:',
    'Datum:': 'Date:',
    'Titel:': 'Title:',
    'ENTWURF': 'DRAFT',
    'VERTRAULICH': 'CONFIDENTIAL',
    'OHNE PRÄJUDIZ': 'WITHOUT PREJUDICE',
}

FRENCH_MAP = {
    'Débiteur': 'Obligor',
    'Bénéficiaire': 'Beneficiary',
    'Prêteur': 'Lender',
    'Emprunteur': 'Borrower',
    'Vendeur': 'Seller',
    'Acheteur': 'Buyer',
    'Bailleur': 'Lessor',
    'Preneur': 'Lessee',
    'Garant': 'Guarantor',
    'Mandataire': 'Attorney-in-Fact',
    'Gérant': 'Managing Director',
    'Notaire': 'Notary Public',
    'Avocat': 'Attorney',
    'représenté par': 'represented by',
    'Représenté par': 'Represented by',
    'Qualité:': 'Title:',
    'Signature:': 'Signature:',
    'Nom:': 'Name:',
    'Date:': 'Date:',
    'PROJET': 'DRAFT',
    'CONFIDENTIEL': 'CONFIDENTIAL',
    'SANS PRÉJUDICE': 'WITHOUT PREJUDICE',
    'SOUS RÉSERVE': 'SUBJECT TO COMMENTS',
}

SPANISH_MAP = {
    'Deudor': 'Obligor',
    'Beneficiario': 'Beneficiary',
    'Prestamista': 'Lender',
    'Prestatario': 'Borrower',
    'Vendedor': 'Seller',
    'Comprador': 'Buyer',
    'Arrendador': 'Lessor',
    'Arrendatario': 'Lessee',
    'Garante': 'Guarantor',
    'Apoderado': 'Attorney-in-Fact',
    'Director General': 'Managing Director',
    'Notario': 'Notary Public',
    'Abogado': 'Attorney',
    'representado por': 'represented by',
    'Representado por': 'Represented by',
    'Cargo:': 'Title:',
    'Firma:': 'Signature:',
    'Nombre:': 'Name:',
    'Fecha:': 'Date:',
    'BORRADOR': 'DRAFT',
    'CONFIDENCIAL': 'CONFIDENTIAL',
    'SIN PERJUICIO': 'WITHOUT PREJUDICE',
}

PORTUGUESE_MAP = {
    'Devedor': 'Obligor',
    'Beneficiário': 'Beneficiary',
    'Mutuante': 'Lender',
    'Mutuário': 'Borrower',
    'Vendedor': 'Seller',
    'Comprador': 'Buyer',
    'Locador': 'Lessor',
    'Locatário': 'Lessee',
    'Garante': 'Guarantor',
    'Procurador': 'Attorney-in-Fact',
    'Diretor-Geral': 'Managing Director',
    'Notário': 'Notary Public',
    'Advogado': 'Attorney',
    'representado por': 'represented by',
    'Representado por': 'Represented by',
    'Cargo:': 'Title:',
    'Assinatura:': 'Signature:',
    'Nome:': 'Name:',
    'Data:': 'Date:',
    'MINUTA': 'DRAFT',
    'CONFIDENCIAL': 'CONFIDENTIAL',
    'SEM PREJUÍZO': 'WITHOUT PREJUDICE',
}

DUTCH_MAP = {
    'Schuldenaar': 'Obligor',
    'Begunstigde': 'Beneficiary',
    'Kredietgever': 'Lender',
    'Kredietnemer': 'Borrower',
    'Verkoper': 'Seller',
    'Koper': 'Buyer',
    'Verhuurder': 'Lessor',
    'Huurder': 'Lessee',
    'Borg': 'Guarantor',
    'Gevolmachtigde': 'Attorney-in-Fact',
    'Directeur': 'Managing Director',
    'Notaris': 'Notary Public',
    'Advocaat': 'Attorney',
    'vertegenwoordigd door': 'represented by',
    'Vertegenwoordigd door': 'Represented by',
    'Functie:': 'Title:',
    'Handtekening:': 'Signature:',
    'Naam:': 'Name:',
    'Datum:': 'Date:',
    'CONCEPT': 'DRAFT',
    'VERTROUWELIJK': 'CONFIDENTIAL',
    'ZONDER VOOROORDEEL': 'WITHOUT PREJUDICE',
}

POLISH_MAP = {
    'Dłużnik': 'Obligor',
    'Beneficjent': 'Beneficiary',
    'Kredytodawca': 'Lender',
    'Kredytobiorca': 'Borrower',
    'Sprzedający': 'Seller',
    'Kupujący': 'Buyer',
    'Wynajmujący': 'Lessor',
    'Najemca': 'Lessee',
    'Gwarant': 'Guarantor',
    'Pełnomocnik': 'Attorney-in-Fact',
    'Prezes Zarządu': 'Managing Director',
    'Notariusz': 'Notary Public',
    'Adwokat': 'Attorney',
    'reprezentowany przez': 'represented by',
    'Reprezentowany przez': 'Represented by',
    'Stanowisko:': 'Title:',
    'Podpis:': 'Signature:',
    'Imię i nazwisko:': 'Name:',
    'Data:': 'Date:',
    'PROJEKT': 'DRAFT',
    'POUFNE': 'CONFIDENTIAL',
    'BEZ USZCZERBKU': 'WITHOUT PREJUDICE',
}

FINNISH_MAP = {
    'Velallinen': 'Obligor',
    'Edunsaaja': 'Beneficiary',
    'Lainanantaja': 'Lender',
    'Lainanottaja': 'Borrower',
    'Myyjä': 'Seller',
    'Ostaja': 'Buyer',
    'Vuokranantaja': 'Lessor',
    'Vuokralainen': 'Lessee',
    'Takaaja': 'Guarantor',
    'Valtuutettu': 'Attorney-in-Fact',
    'Toimitusjohtaja': 'Managing Director',
    'Julkinen notaari': 'Notary Public',
    'Asianajaja': 'Attorney',
    'edustamana': 'represented by',
    'Edustamana': 'Represented by',
    'Tehtävä:': 'Title:',
    'Allekirjoitus:': 'Signature:',
    'Nimi:': 'Name:',
    'Päivämäärä:': 'Date:',
    'LUONNOS': 'DRAFT',
    'LUOTTAMUKSELLINEN': 'CONFIDENTIAL',
}

LANGUAGE_MAPS = {
    'hungarian': HUNGARIAN_MAP,
    'italian': ITALIAN_MAP,
    'german': GERMAN_MAP,
    'french': FRENCH_MAP,
    'spanish': SPANISH_MAP,
    'portuguese': PORTUGUESE_MAP,
    'dutch': DUTCH_MAP,
    'polish': POLISH_MAP,
    'finnish': FINNISH_MAP,
}

# THE ONE ROLE LABEL WHOSE ENGLISH DEPENDS ON THE VARIANT (register U1, sub-step 20.5). The holder of a power
# of attorney is the 'Attorney-in-Fact' in US practice and the 'Attorney' in UK practice; the maps above carry
# the US form in eight languages, so until 20.5 a UK run rendered it the US way. The variant is an argument:
# the command line defaults --variant to this tree's own, and the function's default is 'uk' in both trees,
# so the two stay one program.
VARIANT_RENDERINGS = {'uk': {'Attorney-in-Fact': 'Attorney'}, 'us': {}}

# ──────────────────────────────────────────────────────────────────────
# Run-property helpers (shared between scaffold extraction and legacy).
# Intentionally small — we only need enough metadata for the operator to
# see what formatting applies to each run when filling in `en`.
# ──────────────────────────────────────────────────────────────────────

# ECMA-376 ST_OnOff: true|false|1|0|on|off (case-insensitive).
# 'off' added to the falsy set.
_ST_ONOFF_FALSE = {'false', '0', 'off'}

def _has_prop(rpr, prop_name):
    if rpr is None:
        return False
    elem = rpr.find(f'{{{W}}}{prop_name}')
    if elem is None:
        return False
    val = elem.get(f'{{{W}}}val')
    if val is not None and val.strip().lower() in _ST_ONOFF_FALSE:
        return False
    return True

def _get_font_info(rpr):
    if rpr is None:
        return None, None
    font_elem = rpr.find(f'{{{W}}}rFonts')
    font = font_elem.get(f'{{{W}}}ascii') if font_elem is not None else None
    sz_elem = rpr.find(f'{{{W}}}sz')
    sz = sz_elem.get(f'{{{W}}}val') if sz_elem is not None else None
    return font, sz

def _get_color(rpr):
    if rpr is None:
        return None
    c = rpr.find(f'{{{W}}}color')
    return c.get(f'{{{W}}}val') if c is not None else None

def _iter_own_runs(p_elem):
    """Yield w:r descendants of p_elem that DO NOT belong to a nested w:p.

    Header/footer XML frequently contains text boxes (`w:txbxContent`) and
    structured document tags (`w:sdtContent`) that hold their own child
    paragraphs. A naive `p_elem.iter(w:r)` would pick up those inner runs
    and treat the outer paragraph as if it owned all descendant text.
    When the apply step then clears "all w:t except the first", it wipes
    out the nested paragraphs' text.

    This helper walks the w:r descendants and filters out any whose path
    to p_elem crosses another w:p — those belong to a nested paragraph
    and will be handled when `tree.iter(w:p)` reaches them directly.
    """
    p_tag = f'{{{W}}}p'
    for r in p_elem.iter(f'{{{W}}}r'):
        ancestor = r.getparent()
        is_nested = False
        while ancestor is not None and ancestor is not p_elem:
            if ancestor.tag == p_tag:
                is_nested = True
                break
            ancestor = ancestor.getparent()
        if not is_nested:
            yield r
def _classify_runs(p_elem):
    """Classify every direct-child <w:r> of p_elem by its semantic role.

    Returns a list of dicts (one per run, in document order):
      {
        'run': <w:r element>,
        'role': 'static_text' | 'field_begin' | 'field_instr' |
                'field_separate' | 'field_cached_result' | 'field_end' |
                'other',
        'field_type': <field type name (e.g. "PAGE")> if inside a field,
        't_elem': <w:t element> if role is static_text or field_cached_result,
        'text': <text content> if t_elem present,
      }

    Field-region detection: a run with <w:fldChar fldCharType="begin"/>
    opens a region; subsequent runs with <w:instrText> name the field
    type; a run with <w:fldChar fldCharType="separate"/> ends the
    instruction phase; subsequent <w:t> runs are field-cached results;
    a <w:fldChar fldCharType="end"/> closes the region.

    Runs that are NOT inside any field region and that have a <w:t>
    are role 'static_text'. Runs that are inside a field region's
    cached-result phase are role 'field_cached_result'.
    """
    classified = []
    in_field = False
    in_cached_result = False
    current_field_type = None
    for r in _iter_own_runs(p_elem):
        fldChar = r.find(f'{{{W}}}fldChar')
        instrText = r.find(f'{{{W}}}instrText')
        t = r.find(f'{{{W}}}t')
        info = {'run': r, 'role': 'other', 'field_type': current_field_type,
                't_elem': None, 'text': ''}
        if fldChar is not None:
            ftype = fldChar.get(f'{{{W}}}fldCharType')
            if ftype == 'begin':
                in_field = True
                in_cached_result = False
                current_field_type = None
                info['role'] = 'field_begin'
            elif ftype == 'separate':
                in_cached_result = True
                info['role'] = 'field_separate'
                info['field_type'] = current_field_type
            elif ftype == 'end':
                in_field = False
                in_cached_result = False
                ft = current_field_type
                current_field_type = None
                info['role'] = 'field_end'
                info['field_type'] = ft
        elif instrText is not None and in_field:
            # Extract field type from the first whitespace-delimited token
            instr = (instrText.text or '').strip()
            if instr:
                # First token is the field type (PAGE, NUMPAGES, DATE, ...)
                tokens = instr.split()
                if tokens and current_field_type is None:
                    current_field_type = tokens[0].upper()
                info['field_type'] = current_field_type
            info['role'] = 'field_instr'
        elif t is not None and t.text is not None:
            info['t_elem'] = t
            info['text'] = t.text
            if in_field and in_cached_result:
                info['role'] = 'field_cached_result'
                info['field_type'] = current_field_type
            elif not in_field:
                info['role'] = 'static_text'
            else:
                # in_field but not in cached_result phase (e.g. between begin
                # and separate); rare. Treat as 'other' — not translatable.
                info['role'] = 'other'
                info['field_type'] = current_field_type
        classified.append(info)
    return classified


def _field_aware_text_and_fields(p_elem):
    """Return (text_with_placeholders, fields_list, has_fields).

    For paragraphs with no field regions: returns the flat text + empty
    fields list + False — caller can use the legacy code path.

    For paragraphs with fields: returns text with `<<TYPE>>` placeholders
    substituted at each field's cached-result position; a list of
    {"type", "cached_result"} dicts in document order; True.
    """
    classified = _classify_runs(p_elem)
    has_field = any(c['role'].startswith('field_') for c in classified)
    if not has_field:
        # Legacy path: just concat all static text
        texts = [c['text'] for c in classified
                 if c['role'] == 'static_text']
        return ''.join(texts), [], False

    text_parts = []
    fields = []
    seen_types = []
    for c in classified:
        if c['role'] == 'static_text':
            text_parts.append(c['text'])
        elif c['role'] == 'field_cached_result':
            ftype = c['field_type'] or 'FIELD'
            text_parts.append(f'<<{ftype}>>')
            fields.append({
                'type': ftype,
                'cached_result': c['text'],
            })
            seen_types.append(ftype)
        # field_begin / field_instr / field_separate / field_end / other
        # contribute no visible text
    # Edge case: a field with no separate (no cached result run) — emit
    # the placeholder anyway based on instrText alone.
    # Walk for begin-without-separate: scan classified for begin then
    # end without an intervening field_cached_result.
    # (Skip for simplicity in the common case; instrText-only fields are
    # rare in real documents and are handled by the legacy fall-through
    # if seen.)
    return ''.join(text_parts), fields, True


def _apply_with_fields(p_elem, en_text, expected_fields):
    """Field-aware apply: distribute en_text static segments across the
    paragraph's static-text runs by field-zone, leaving field-cached-result
    runs and field-structure runs untouched.

    Splits en_text on `<<TYPE>>` placeholders matching the paragraph's
    field types in document order, producing N+1 static parts for N
    fields. Each part is placed into the *zone* of static_runs between
    the corresponding field boundaries:

      zone 0: static_runs before the first field_begin
      zone i: static_runs between field i's field_end and field (i+1)'s
              field_begin
      zone N: static_runs after the last field's field_end

    Within a zone, the entire part text goes into the FIRST run of that
    zone; remaining runs in the zone are emptied. This preserves the
    rendered text exactly while keeping every original run shell (so
    `w:rPr`, `w:rsid`, fonts, and cached field results survive).

    Returns True on success.
    """
    classified = _classify_runs(p_elem)
    if not any(c['role'].startswith('field_') for c in classified):
        return False

    # Walk classified, assign each static_run to its zone (counter
    # increments at every field_end).
    zone = 0
    zones = {}  # zone_index -> [list of static_run dicts in document order]
    for c in classified:
        if c['role'] == 'field_end':
            zone += 1
            continue
        if c['role'] == 'static_text':
            zones.setdefault(zone, []).append(c)

    # Number of fields seen.
    n_fields_in_doc = sum(1 for c in classified if c['role'] == 'field_begin')

    # Split en_text on placeholders.
    placeholder_re = re.compile(r'<<[A-Z][A-Z0-9_]*>>')
    parts = placeholder_re.split(en_text)
    if not parts:
        return False

    # If the translator preserved exactly the right number of placeholders
    # we expect len(parts) == n_fields_in_doc + 1. If they dropped some,
    # pad with empty strings; if they added some (rare — translator used
    # extra placeholders), merge the extras into the last part.
    expected_parts = n_fields_in_doc + 1
    if len(parts) < expected_parts:
        parts = parts + [''] * (expected_parts - len(parts))
    elif len(parts) > expected_parts and expected_parts > 0:
        head = parts[:expected_parts - 1]
        tail = ''.join(parts[expected_parts - 1:])
        parts = head + [tail]

    # Assign each part to its zone.
    XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'
    for zi in range(expected_parts):
        zone_runs = zones.get(zi, [])
        part = parts[zi] if zi < len(parts) else ''
        if not zone_runs:
            # Translator inserted text in a zone that has no static runs.
            # Cannot place it without manufacturing new runs; drop it
            # silently — translator should have used the placeholder.
            continue
        # Put all of `part` in the first run of the zone, empty the rest.
        first = zone_runs[0]
        if first['t_elem'] is not None:
            first['t_elem'].text = part
            first['t_elem'].set(XML_SPACE, 'preserve')
        for c in zone_runs[1:]:
            if c['t_elem'] is not None:
                c['t_elem'].text = ''
                c['t_elem'].set(XML_SPACE, 'preserve')

    # Field-cached-result runs are LEFT UNTOUCHED — Word will re-compute
    # them at render time. The cached values stay as-is.
    return True



def _para_text(p_elem):
    """Concatenate this paragraph's own w:t text (excluding nested paragraphs)."""
    parts = []
    for r in _iter_own_runs(p_elem):
        for t in r.findall(f'{{{W}}}t'):
            if t.text:
                parts.append(t.text)
    return ''.join(parts)

def _para_runs(p_elem):
    """Extract per-run metadata for this paragraph's own runs.

    Excludes runs belonging to nested paragraphs (text boxes, content
    controls) — those are handled when tree.iter(w:p) reaches them as
    paragraphs in their own right.
    """
    runs = []
    char_offset = 0
    for r in _iter_own_runs(p_elem):
        rpr = r.find(f'{{{W}}}rPr')
        text_parts = []
        for child in r:
            ctag = child.tag.split('}')[1] if '}' in child.tag else child.tag
            if ctag == 't' and child.text:
                text_parts.append(child.text)
        text = ''.join(text_parts)
        if not text:
            continue
        bold = _has_prop(rpr, 'b')
        italic = _has_prop(rpr, 'i')
        font, sz = _get_font_info(rpr)
        color = _get_color(rpr)
        run_info = {
            'start': char_offset,
            'end': char_offset + len(text),
            'text': text,
            'bold': bold,
            'italic': italic,
        }
        if font:
            run_info['font'] = font
        if sz:
            run_info['sz'] = sz
        if color:
            run_info['color'] = color
        runs.append(run_info)
        char_offset += len(text)
    return runs

# ──────────────────────────────────────────────────────────────────────
# MODE 1 — Extract to JSON scaffold.
# ──────────────────────────────────────────────────────────────────────

def extract_to_scaffold(docx_path, out_json):
    """Read all header/footer XMLs and write a scaffold JSON for operator translation.

    Scaffold entry shape (mirrors body paragraphs.json where it matters):
        {
          "idx": <global index across all header/footer paragraphs>,
          "source": "word/header1.xml",
          "p_idx": <paragraph index within that source file>,
          "text": "<source text>",
          "runs": [ {"start": ..., "end": ..., "text": ..., "bold": ..., ...}, ... ],
          "en": null,
          "en_runs": null
        }

    Only non-empty paragraphs are emitted; empty paragraphs (pure whitespace,
    page number fields, tab-only lines) are skipped — there is nothing to
    translate. The apply step walks the XML from scratch so it sees every
    paragraph including skipped ones and leaves them untouched.
    """
    entries = []
    global_idx = 0
    hf_names = []
    with zipfile.ZipFile(docx_path, 'r') as zf:
        hf_names = sorted([
            n for n in zf.namelist()
            if (n.startswith('word/header') or n.startswith('word/footer'))
            and n.endswith('.xml')
        ])
        if not hf_names:
            print('No word/header*.xml or word/footer*.xml found in this .docx: nothing to translate.')
            return True  # a no-op, exit 0, as the numbering and comment scripts answer it (register G16)
        for name in hf_names:
            data = zf.read(name)
            tree = ET.fromstring(data)
            for p_idx, p in enumerate(tree.iter(f'{{{W}}}p')):
                # Rev37: detect fields and emit placeholders so the
                # translator does not "translate" cached field results.
                fa_text, fa_fields, has_fields = _field_aware_text_and_fields(p)
                # Fall back to legacy text if the field-aware path
                # produced something inconsistent (defensive).
                text = fa_text if has_fields else _para_text(p)
                if not text.strip():
                    continue
                entry = {
                    'idx': global_idx,
                    'source': name,
                    'p_idx': p_idx,
                    'text': text,
                    'runs': _para_runs(p),
                    'en': None,
                    'en_runs': None,
                }
                if has_fields:
                    entry['fields'] = fa_fields
                entries.append(entry)
                global_idx += 1
        # GRAPHIC METADATA — register A19, added 2026-09-09. Alt text on a picture in a
        # header or footer is translatable prose that lives in an ATTRIBUTE, so no paragraph
        # loop can ever reach it. A `@descr` is what a screen reader speaks.
        #
        # KEPT OUT OF THE PARAGRAPH LOOP DELIBERATELY. These entries are keyed by their own
        # source VALUE, not by a paragraph index, because an attribute has no `p_idx` — and
        # index-based application is the one thing this pipeline may never reintroduce (577
        # JSON entries against 564 XML paragraphs once corrupted a whole document that way).
        n_graphic = 0
        for surface in graphic_metadata_surfaces(zf):
            if surface['route'] != 'step8b':
                # Reported by extract_paragraphs.py's Step 2 summary, and NOT offered here:
                # this script writes header and footer parts only, so offering a body or
                # chart surface would promise a route that does not exist.
                continue
            entries.append({
                'idx': global_idx,
                'source': surface['part'],
                'kind': 'graphic_metadata',
                'surface': surface['surface'],
                'text': surface['text'],
                'en': None,
            })
            global_idx += 1
            n_graphic += 1
    os.makedirs(os.path.dirname(os.path.abspath(out_json)), exist_ok=True)
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(entries, f, ensure_ascii=False, indent=1)
    print(
        f'Extracted {len(entries) - n_graphic} non-empty paragraph(s) from '
        f'{len(hf_names)} header/footer file(s) to {out_json}.'
    )
    print(
        'Fill the "en" field for every entry that needs translating, the '
        'same way you fill body paragraphs.json. Entries left at null '
        '(or with en == text) are preserved verbatim by --apply.'
    )
    # SAY THE NUMBER EVEN WHEN IT IS ZERO WHERE THE INVENTORY IS MISSING. A scaffold that
    # has silently stopped offering graphic metadata is indistinguishable from a document
    # that carries none, and the second is the common case — so the two are told apart here
    # rather than left to the operator to notice.
    if not _GRAPHICS_AVAILABLE:
        print(
            'WARNING — the graphic-metadata inventory could not be imported from '
            'extract_paragraphs.py, so NO alt text was offered for translation. This '
            'is a partial install, not a document with no pictures. Re-install the '
            'skill and re-run --extract. Register A19.'
        )
    elif n_graphic:
        print(
            f'Plus {n_graphic} GRAPHIC METADATA surface(s) — alt text held in an XML '
            f'attribute, which no paragraph carries. They have "kind": '
            f'"graphic_metadata" and are keyed by their source value, not by a '
            f'paragraph index. Fill "en" exactly as for a paragraph; a `@descr` is '
            f'what a screen reader speaks, so leaving it in the source language is an '
            f'accessibility defect as well as a translation gap. Register A19.'
        )
    return True

# ──────────────────────────────────────────────────────────────────────
# MODE 2 — Apply scaffold JSON back onto header/footer XMLs.
# ──────────────────────────────────────────────────────────────────────

def _apply_paragraph_text(p_elem, en_text):
    """Write `en_text` into the paragraph's first non-empty w:t and clear the rest.

    Preserves every run's properties (w:sz, w:rFonts, w:color, w:b, w:i,
    field codes, tab stops, w:br line breaks). Run structure is unchanged;
    only text content is replaced. The first run's formatting controls the
    whole paragraph in the translated output — which is correct for the
    vast majority of header/footer content (single-formatting paragraphs).

    Paragraphs with mid-paragraph formatting changes (e.g. bold project
    name followed by italic version label) collapse to the first run's
    formatting. If that is a problem on a given document, the operator can
    supply per-run en text via en_runs in a future scaffold version; for
    now, hand-edit the XML as a last resort.

    Returns True if anything was changed.
    """
    # Find w:t elements that sit directly under a real w:r AND that belong
    # to this paragraph (not to a nested w:p inside a text box or content
    # control). _iter_own_runs filters out nested-paragraph runs so the
    # replacement does not clobber adjacent paragraphs' content.
    t_elems = []
    for r in _iter_own_runs(p_elem):
        for t in r.findall(f'{{{W}}}t'):
            t_elems.append(t)
    if not t_elems:
        return False
    first = t_elems[0]
    first.text = en_text
    first.set(f'{{http://www.w3.org/XML/1998/namespace}}space', 'preserve')
    for t in t_elems[1:]:
        t.text = ''
    return True

def _apply_graphic_metadata(tree, graphic_map):
    """Write the English into each matched graphic-metadata ATTRIBUTE. Register A19.

    `graphic_map` is {(surface_label, source_value): english}. MATCHED BY VALUE, NOT BY
    INDEX -- the same principle as the body's text-matching, and for the same reason: one
    real document produced 577 JSON entries for 564 XML paragraphs, and index-matching
    corrupted the lot. Where two pictures in one part carry the SAME alt text, both are
    updated, which is the correct result rather than a compromise.

    ONLY THE ATTRIBUTE CHANGES. The element, its `@id`, its `@name` and every child are left
    exactly as they were: `@name` is what Word assigns ("Picture 1") and is not prose, so
    translating it would be a change to the client's document with nothing to gain.

    Returns the number of ATTRIBUTES written, which is what the caller compares against the
    number of entries it was given.
    """
    # surface label -> (element localname, attribute name), from the ONE shared inventory.
    wanted = {}
    for el_name, attr, surface in _GRAPHIC_ATTR_SURFACES:
        wanted[surface] = (el_name, attr)
    written = 0
    for el in tree.iter():
        tag = el.tag
        if not isinstance(tag, str):
            continue
        ln = tag.rsplit('}', 1)[-1]
        for (surface, src_value), en in graphic_map.items():
            spec = wanted.get(surface)
            if spec is None or spec[0] != ln:
                continue
            attr = spec[1]
            if el.get(attr) == src_value:
                el.set(attr, en)
                written += 1
    return written

def apply_from_scaffold(docx_path, scaffold_json, output_dir):
    """Read a filled-in scaffold JSON and write translated header/footer XMLs.

    For each header/footer source file referenced in the scaffold:
      - Parse the original XML from the .docx.
      - For each paragraph whose scaffold entry has a usable `en`,
        replace that paragraph's text while preserving run properties.
      - Write the result to <output_dir>/<source_path>.

    Entries whose `en` is null, empty, or equals the source `text` are
    treated as "preserve verbatim" — their XML paragraph is left exactly
    as it was, and the output file is still written (so repack_docx.py's
    --headers-footers-dir picks up every file consistently).

    BUT THE THREE ARE NOT THE SAME FOR THE EXIT CODE. `en == text` is a
    DELIBERATE, MANDATED value — Step 8b.2a requires placeholders to be
    preserved verbatim and --extract tells the operator to copy an
    already-English header across unchanged — whereas `en == null` and
    `en == ""` mean nobody filled that entry in. Counting all three as
    "nothing happened" is register F15, and it made the only clean exit
    require writing something the same step document forbids.
    """
    with open(scaffold_json, 'r', encoding='utf-8') as f:
        entries = json.load(f)

    # Group entries by source file.
    by_source = {}
    for e in entries:
        by_source.setdefault(e['source'], []).append(e)

    written = []
    changed_counts = {}
    # Entries that were DEALT WITH without a replacement, kept apart from entries
    # nobody filled in. Conflating the two is register F15.
    verbatim_counts = {}
    unfilled_counts = {}
    # Graphic-metadata attributes, counted SEPARATELY from paragraph replacements.
    # Folding them into `changes` would make the headline number stop meaning "paragraphs",
    # and a count whose unit quietly changed is a count the next session re-derives wrongly.
    graphic_counts = {}
    with zipfile.ZipFile(docx_path, 'r') as zf:
        available = set(zf.namelist())
        for source, file_entries in by_source.items():
            if source not in available:
                print(f'WARNING: scaffold references {source} but it is not in the .docx; skipping.')
                continue

            # Map p_idx -> (en_text, fields_list_or_None) for non-trivial entries.
            apply_map = {}
            # GRAPHIC METADATA — register A19. Keyed by (surface, source value), never by an
            # index: an attribute has no p_idx, and index-based application is the one thing
            # this pipeline may never reintroduce.
            graphic_map = {}
            for e in file_entries:
                en = e.get('en')
                if en is None:
                    unfilled_counts[source] = unfilled_counts.get(source, 0) + 1
                    continue
                en_str = str(en)
                if en_str.strip() == '':
                    unfilled_counts[source] = unfilled_counts.get(source, 0) + 1
                    continue
                if en_str == e.get('text'):
                    # PRESERVED VERBATIM ON PURPOSE, AND THAT IS A FILLED SCAFFOLD.
                    # Register F15. Step 8b.2a requires that placeholders "MUST be
                    # preserved verbatim in the `en` field", and --extract prints the
                    # same instruction for a header already in English. So en == text
                    # is a value the step doc MANDATES -- and counting it as evidence
                    # that nobody filled the scaffold in made following the manual
                    # exactly produce a warning and a non-zero exit, with the only
                    # clean exit being to write something the same manual forbids.
                    verbatim_counts[source] = verbatim_counts.get(source, 0) + 1
                    continue
                # AN ENTRY WITH NO `kind` KEY IS A PARAGRAPH ENTRY, AND THAT DEFAULT IS
                # LOAD-BEARING RATHER THAN TIDY. Every header/footer scaffold written before
                # 2026-09-09 has no `kind` at all -- measured, 10 of them in the frozen
                # intermediates -- so a stricter test here would silently stop translating
                # the headers and footers of every real document, while a freshly-extracted
                # fixture scaffold (which HAS the key) went on passing.
                if e.get('kind') == 'graphic_metadata':
                    graphic_map[(e.get('surface'), e.get('text'))] = en_str
                    continue
                apply_map[e['p_idx']] = (en_str, e.get('fields'))

            data = zf.read(source)
            tree = ET.fromstring(data)
            changes = 0
            if apply_map:
                for p_idx, p in enumerate(tree.iter(f'{{{W}}}p')):
                    if p_idx not in apply_map:
                        continue
                    en_text, fields_list = apply_map[p_idx]
                    if fields_list:
                        # Rev37: field-aware apply preserves field structure.
                        if _apply_with_fields(p, en_text, fields_list):
                            changes += 1
                    else:
                        if _apply_paragraph_text(p, en_text):
                            changes += 1
            if graphic_map:
                g = _apply_graphic_metadata(tree, graphic_map)
                graphic_counts[source] = graphic_counts.get(source, 0) + g
                # UNPLACED ENTRIES ARE NAMED, NEVER SWALLOWED. An `en` the operator wrote
                # that reaches no attribute is work thrown away, and it looks exactly like
                # work that was never asked for.
                if g < len(graphic_map):
                    print(f'WARNING: {source}: {len(graphic_map) - g} graphic-metadata '
                          f'entry/entries did not match any attribute in the document and '
                          f'were NOT applied. The source value may have changed since '
                          f'--extract; re-run --extract. Register A19.')

            out_path = os.path.join(output_dir, source)
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            serialized = ET.tostring(
                tree, xml_declaration=True, encoding='UTF-8', standalone=True
            )
            with open(out_path, 'wb') as f:
                f.write(serialized)
            written.append(source)
            changed_counts[source] = changes

    total_changes = sum(changed_counts.values())
    total_verbatim = sum(verbatim_counts.values())
    total_unfilled = sum(unfilled_counts.values())
    print(
        f'Applied translations to {len(written)} file(s), '
        f'{total_changes} paragraph replacement(s) total.'
    )
    for src in written:
        print(f'  {src}: {changed_counts[src]} paragraph(s) replaced'
              + (f', {graphic_counts[src]} graphic-metadata attribute(s)'
                 if graphic_counts.get(src) else '')
              + (f', {verbatim_counts[src]} preserved verbatim'
                 if verbatim_counts.get(src) else '')
              + (f', {unfilled_counts[src]} NOT FILLED IN'
                 if unfilled_counts.get(src) else ''))
    total_graphic = sum(graphic_counts.values())
    if total_graphic:
        print(
            f'  {total_graphic} graphic-metadata attribute(s) translated (register A19) — '
            'alt text\n  held in an XML attribute, which no paragraph carries. A `@descr` '
            'is what a screen\n  reader speaks. Counted apart from paragraphs on purpose: '
            'the headline number above\n  means paragraphs and must go on meaning only '
            'that.'
        )
    if total_verbatim:
        print(
            f'  {total_verbatim} entry/entries were preserved verbatim (en == text). '
            'That is a\n  FILLED scaffold, not an empty one — Step 8b.2a requires it '
            'for placeholders and\n  for a header already in English.'
        )
    if total_unfilled:
        print(
            f'  {total_unfilled} entry/entries were NOT filled in (en == null or "") '
            'and were left\n  exactly as they were. Check whether that was intended.'
        )
    # REFUSE ONLY WHEN NOTHING WAS DEALT WITH AT ALL. An entry preserved verbatim was
    # dealt with; an entry with en == null or "" was not. The old condition summed the
    # two and so reported a correctly-completed step as an unfilled scaffold.
    #
    # A TRANSLATED ATTRIBUTE COUNTS AS WORK DONE — register A19, 2026-09-09. A document
    # whose only translatable header/footer content is a picture's alt text would otherwise
    # have every paragraph preserved verbatim, every attribute correctly translated, and
    # still be reported as an unfilled scaffold. That is F15's exact shape one surface over,
    # and it is fixed here rather than discovered later.
    if total_changes == 0 and total_verbatim == 0 and total_graphic == 0:
        print(
            'NOTE: no paragraphs were replaced, none was preserved verbatim and no '
            'graphic\n      metadata was translated — every scaffold entry had en == null '
            'or en == "".\n      Verify the scaffold is filled in.'
        )
    return (total_changes + total_verbatim + total_graphic) > 0

# ──────────────────────────────────────────────────────────────────────
# MODE 3 — Legacy dictionary-lookup translation.
# Retained for back-compat and for watermark-only documents.
# ──────────────────────────────────────────────────────────────────────

def merge_split_runs(paragraph, tmap):
    """Merge adjacent w:r runs that form a known term when concatenated."""
    runs = list(paragraph.findall(f'{{{W}}}r'))
    changed = False
    i = 0
    while i < len(runs) - 1:
        t1 = runs[i].find(f'{{{W}}}t')
        t2 = runs[i + 1].find(f'{{{W}}}t')
        if t1 is not None and t2 is not None and t1.text and t2.text:
            combined = t1.text + t2.text
            for src_key in sorted(tmap.keys(), key=len, reverse=True):
                if (src_key.lower() in combined.lower()
                        and src_key.lower() not in t1.text.lower()
                        and src_key.lower() not in t2.text.lower()):
                    colon_run = None
                    if i + 2 < len(runs):
                        t3 = runs[i + 2].find(f'{{{W}}}t')
                        if t3 is not None and t3.text and t3.text.strip() == ':':
                            colon_run = runs[i + 2]
                    translated = tmap.get(src_key, src_key)
                    if colon_run is not None and not translated.endswith(':'):
                        t1.text = translated + ':'
                        paragraph.remove(runs[i + 1])
                        paragraph.remove(colon_run)
                    else:
                        t1.text = translated
                        paragraph.remove(runs[i + 1])
                    t1.set(f'{{{W}}}space', 'preserve')
                    changed = True
                    runs = list(paragraph.findall(f'{{{W}}}r'))
                    break
            else:
                i += 1
                continue
            continue
        i += 1
    return changed

_HAS_WORD = re.compile(r'[^\W\d_]{2,}')


def translate_xml(xml_bytes, tmap, left=None):
    """Translate all w:t text in an XML tree using the translation map (legacy). When `left` is
    a list, the number of text runs holding a word that the map did not change is appended."""
    tree = ET.fromstring(xml_bytes)
    changes = []
    unchanged = 0
    # Each run's text BEFORE anything is translated: merge_split_runs below translates the runs it
    # merges, so comparing with the text the loop starts from would count those as left.
    # Keyed by the element itself, which keeps each lxml proxy alive: an id() of a proxy that was
    # let go can be handed to a different element later.
    before = {t: t.text for t in tree.iter(f'{{{W}}}t')}
    for p in tree.iter(f'{{{W}}}p'):
        if merge_split_runs(p, tmap):
            changes.append('  [merged split runs]')
    sorted_entries = sorted(tmap.items(), key=lambda x: len(x[0]), reverse=True)
    for t_elem in tree.iter(f'{{{W}}}t'):
        if not t_elem.text:
            continue
        original = t_elem.text
        translated = original
        for src, tgt in sorted_entries:
            if src in translated:
                translated = translated.replace(src, tgt)
        if translated == before.get(t_elem) and _HAS_WORD.search(translated):
            unchanged += 1
        if translated != original:
            t_elem.text = translated
            changes.append(f'  "{original.strip()}" → "{translated.strip()}"')
    if left is not None:
        left.append(unchanged)
    if changes:
        return ET.tostring(tree, xml_declaration=True, encoding='UTF-8',
                           standalone=True), changes
    return None, []

def translate_headers_footers_legacy(orig_docx, output_dir, language=None, variant='uk'):
    """Legacy dictionary-lookup mode (Mode 3).

    IT GUESSES NO LANGUAGE (branch 12 slice 12b). The command line has always required
    --language for this mode, so the guess it carried could not run from there, and a guess is
    not a language: S1 measured four scripts guessing three wrong answers on one document. A
    language it has no dictionary for says NOT SUPPORTED. And it COUNTS the text it left rather
    than claiming "all numeric/symbol content" whatever the dictionary missed -- register S3's
    shape, the absence of a dictionary match reported as the absence of content."""
    # Imported here and not at the top: --extract and --apply, the recommended round-trip, must
    # not depend on a file only this mode uses (this file's pattern for a partial install).
    try:
        from source_language_markers import not_supported
    except (ImportError, SyntaxError) as exc:  # deleted, or cut short: SKILL.md rule 6
        _sibling_integrity_exit('source_language_markers.py', exc)
    print(
        'NOTE: running legacy dictionary-lookup mode. For any header/footer '
        'that contains free-text content (agreement titles, version labels, '
        'month names, custom watermarks), prefer the scaffold+apply round-trip '
        '(--extract then --apply). Dictionary lookup only handles pre-listed '
        'boilerplate and silently leaves everything else in the source language.',
        file=sys.stderr,
    )
    with zipfile.ZipFile(orig_docx, 'r') as zf:
        hf_files = [n for n in zf.namelist()
                     if (n.startswith('word/header') or n.startswith('word/footer'))
                     and n.endswith('.xml')]
        if not hf_files:
            print('No header/footer XML files found in this .docx.')
            return False
        file_contents = {name: zf.read(name) for name in hf_files}
    if not language:
        print(not_supported("the legacy dictionary mode",
                            "no --language was given, and this mode guesses none: name the source "
                            "language, or use --extract and --apply"))
        return False
    tmap = LANGUAGE_MAPS.get(language.lower())
    if not tmap:
        print(not_supported("the legacy dictionary mode",
                            f"it has no dictionary for {language}: use --extract and --apply, "
                            "which translate a header or footer in any language"))
        return False
    if variant not in VARIANT_RENDERINGS:
        raise ValueError(f"variant must be one of {sorted(VARIANT_RENDERINGS)}, not {variant!r}")
    tmap = {src: VARIANT_RENDERINGS[variant].get(en, en) for src, en in tmap.items()}
    total_changes = 0
    written_files = []
    left = []
    for name, data in file_contents.items():
        translated_data, changes = translate_xml(data, tmap, left)
        if translated_data:
            out_path = os.path.join(output_dir, name)
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, 'wb') as f:
                f.write(translated_data)
            written_files.append(name)
            total_changes += len(changes)
            print(f'\n{name}:')
            for c in changes:
                print(c)
    if total_changes:
        print(f'\nTranslated {total_changes} item(s) across {len(written_files)} file(s).')
        print(f'Written: {", ".join(written_files)}')
    if sum(left):
        print(f'\nLEFT AS THEY WERE: {sum(left)} text run(s) with words the {language} dictionary '
              'did not change. It holds boilerplate only, so read each: one still in the source '
              'language needs --extract and --apply.')
    elif not total_changes:
        print('\nNo text with letters found in headers/footers.')
    return total_changes > 0

# ──────────────────────────────────────────────────────────────────────
# CLI dispatch.
# ──────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    # C29: a character the console cannot show prints as an escape, never as a crash.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(errors='backslashreplace')
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(
        description=(
            'Translate word/headerN.xml and word/footerN.xml files. '
            'Prefer --extract + --apply (scaffold round-trip); fall back '
            'to --language (legacy dictionary lookup) only for watermark-only '
            'documents.'
        )
    )
    parser.add_argument('original', help='Original .docx file')
    parser.add_argument(
        'output_dir', nargs='?', default=None,
        help='Output directory (required for --apply and --language modes)',
    )
    parser.add_argument(
        '--extract', metavar='SCAFFOLD_JSON',
        help='Extract header/footer paragraphs to a JSON scaffold for translation',
    )
    parser.add_argument(
        '--apply', metavar='SCAFFOLD_JSON',
        help='Apply a filled-in scaffold back to translated header/footer XMLs',
    )
    parser.add_argument(
        '--language',
        help=(
            'Legacy dictionary-lookup mode. Source language: hungarian, '
            'italian, german, french, spanish, portuguese, dutch, polish, finnish.'
        ),
        default=None,
    )
    parser.add_argument(
        '--variant', choices=sorted(VARIANT_RENDERINGS), default='uk',
        help=('English variant for the legacy dictionary mode (default: this tree\'s own, '
              'uk): the one role label whose English depends on it is rendered by it.'),
    )
    args = parser.parse_args()

    # Validate mutually-exclusive modes.
    modes = [bool(args.extract), bool(args.apply), bool(args.language)]
    if sum(modes) == 0:
        parser.error(
            'choose one of --extract, --apply, or --language. '
            'Recommended: --extract then (after translating the JSON) --apply.'
        )
    if sum(modes) > 1:
        parser.error('--extract, --apply, and --language are mutually exclusive.')

    if args.extract:
        # Surface the same English-passthrough rule the body translator
        # already follows, at the moment the operator is about to decide
        # what to write into the scaffold. No detection, no tagging —
        # just a reminder. If a header/footer paragraph is already in
        # English, copy it verbatim into "en" (or leave it null, which
        # also preserves verbatim); do not rewrite or polish.
        print(
            'REMINDER: If a header/footer below is already in English, copy the\n'
            "source into 'en' verbatim. Do not rewrite or polish — the parties\n"
            'wrote those words and will read them back.\n'
        )
        ok = extract_to_scaffold(args.original, args.extract)
        sys.exit(0 if ok else 1)

    if args.apply:
        if not args.output_dir:
            parser.error('--apply requires the output_dir positional argument.')
        ok = apply_from_scaffold(args.original, args.apply, args.output_dir)
        sys.exit(0 if ok else 1)

    # Legacy --language mode
    if not args.output_dir:
        parser.error('--language requires the output_dir positional argument.')
    translate_headers_footers_legacy(args.original, args.output_dir, language=args.language,
                                     variant=args.variant)

# === SKILL FILE COMPLETE ===
