"""Strip no-op tracked-change markers from the translated document.xml.

Run AFTER `apply_translations_textmatch.py` and `post_process.py`, BEFORE
`repack_docx.py`.

============================================================================
WHY THIS EXISTS
============================================================================

Source-language concept drafts commonly contain tracked-change edits that fix
source-language orthography only:

    Dutch    `mn`            -> `m.n.`           (abbreviation punctuation)
    Dutch    `pro-actief`    -> `proactief`      (spelling reform)
    Dutch    `zonneenergie`  -> `zonne-energie`  (hyphenation of a triple-vowel)
    Dutch    `coordinaat`    -> `coördinaat`     (diacritic restoration)
    Italian  `pò`            -> `po'`            (accent/apostrophe fix)
    German   `daß`           -> `dass`           (1996 spelling reform)

When translated into English, both sides collapse to the same English text:
`mn` and `m.n.` both become "in particular,"; `zonneenergie` and
`zonne-energie` both become "solar energy". The corresponding `<w:ins>`/`<w:del>`
markers in the translated output are no-ops — accepting or rejecting them
produces identical English. They add nothing for the reader and make the
redline look nonsensical.

This script removes them.

============================================================================
WHAT IT DOES
============================================================================

For each `<w:p>` in the document:

1. **Adjacent `<w:del>` + `<w:ins>` pair with identical text** (in either
   order, with optional "transparent" elements in between — `w:commentRangeStart`,
   `w:commentRangeEnd`, `w:bookmarkStart`, `w:bookmarkEnd`, `w:proofErr`):
   remove the `<w:del>` entirely and unwrap the `<w:ins>` (its `<w:r>`
   children remain in place as regular text).

2. **`<w:del>` holding no text at all**: remove the wrapper entirely —
   there is nothing to delete. **A deletion that holds ANY text — a bracket, a
   full stop, a single space — is KEPT**, so rejecting all changes always
   restores the original.

3. **`<w:ins>` with empty text content** (after whitespace normalisation):
   remove the wrapper entirely — there is nothing to insert.

4. **Phantom `<w:ins>` wrapping only `<w:del>`** ("author A inserted,
   author B deleted A's insertion"): remove the outer wrapper entirely.
   Under both accept-all and reject-all the phantom is empty — the
   insertion was deleted, so accept yields nothing and reject rejects
   the insertion. Keeping it only pollutes the markup view with
   strike-through source-language text that no downstream scanner sees.
   Gated off by `--keep-phantom-tcs`.

5. **B10 — NONE OF THE THREE REMOVING PASSES REMOVES A WRAPPER WHOLE WHILE IT
   HOLDS ANYTHING BESIDES RUNS, RUN PROPERTIES AND TEXT** — the phantom pass's
   own nested `<w:ins>`/`<w:del>` excepted. Rules 2, 3 and 4, and rule 1's
   `<w:del>`, delete the wrapper together with everything inside it, and a
   tracked change can carry more than its text: a comment reference, a comment
   range end, a bookmark, a footnote reference, a tab. On D08 two empty
   insertions went this way and took three comment references, two range ends
   and Word's `_GoBack` bookmark with them, while every gate reported PASS.
   Such a wrapper is kept whole, so accept and reject behave as the source's,
   and it is COUNTED rather than silently kept.

Non-trivial edits — where del and ins have genuinely different English (e.g.
a date digit change, a defined-term substitution, or a real content edit) —
are left completely untouched.

============================================================================
WHAT IT DOES NOT DO
============================================================================

- It does not alter the translation itself. By the time this runs, apply
  has already put English into every `<w:t>` / `<w:delText>`; this script
  only restructures the XML wrappers around that text.
- It does not touch auxiliary XML files (comments / headers / footers /
  footnotes / endnotes). Those rarely carry meaningful tracked changes, and
  when they do, they have already been translated by the namespace-safe
  scripts in this skill.
- It does not drop substantive edits. Even a single-character difference
  between del and ins disqualifies the cluster from stripping.

============================================================================
USAGE
============================================================================

    python strip_noop_tracked_changes.py <workdir>/final/word/document.xml

Idempotent: running twice has no effect.
"""
import sys
import os
import re
import argparse

from lxml import etree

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

# Elements that can appear between a <w:del> and a <w:ins> without breaking
# their adjacency for the purposes of no-op detection. These are OOXML metadata
# markers that do not produce visible output in Word.
_TRANSPARENT_LOCALNAMES = {
    'commentRangeStart',
    'commentRangeEnd',
    'bookmarkStart',
    'bookmarkEnd',
    'proofErr',
}

# B10: what a removing pass may take with a wrapper, and nothing else. Matched
# by full {namespace}name, because `r` and `t` are reused across OOXML (`m:r`,
# `a:t`) and a localname is not an identity. Everything under a `w:rPr` is run
# properties, so the walk does not descend into one.
_RPR = f'{{{W}}}rPr'
_TEXT_ONLY = frozenset({f'{{{W}}}r', _RPR, f'{{{W}}}t', f'{{{W}}}delText'})
# The phantom pass exists to remove a nested tracked change, so it may take one.
_NESTED_TC = frozenset({f'{{{W}}}ins', f'{{{W}}}del'})

def _localname(element):
    return etree.QName(element).localname

def _holds_more_than_text(wrapper, also=frozenset()):
    """True when `wrapper` holds anything besides runs, run properties and text
    (and `also`). Branch 6's rule, delete only what can be proved redundant:
    a wrapper holding more cannot be proved redundant by its text alone."""
    allowed = _TEXT_ONLY | also
    stack = list(wrapper)
    while stack:
        node = stack.pop()
        if not isinstance(node.tag, str):
            continue  # an XML comment or processing instruction: not content
        if node.tag not in allowed:
            return True
        if node.tag != _RPR:
            stack.extend(node)
    return False

def _keep_whole(wrapper, kept, also=frozenset()):
    """B10's guard, shared by the three removing passes. Returns True, and
    notes the wrapper in `kept` once, when it must be kept whole."""
    if not _holds_more_than_text(wrapper, also):
        return False
    if not any(k is wrapper for k in kept):
        kept.append(wrapper)
    return True

def _still_in(element, paragraph):
    """True when `element` is still inside `paragraph`: a wrapper one pass kept
    can be removed by a later one that is allowed to take it (the phantom pass
    takes a nested tracked change), and only what survives is counted."""
    node = element.getparent()
    while node is not None:
        if node is paragraph:
            return True
        node = node.getparent()
    return False

def _element_text(element):
    """Return the concatenated text of every <w:t> and <w:delText> descendant."""
    pieces = []
    for node in element.iter():
        tag = _localname(node)
        if tag in ('t', 'delText') and node.text:
            pieces.append(node.text)
    return ''.join(pieces)

def _normalise(text):
    """Whitespace-collapse and strip — used when comparing del and ins text."""
    return re.sub(r'\s+', ' ', text).strip()

def _unwrap(element):
    """Remove `element` from its parent, promoting each of its direct children
    into the same position in document order."""
    parent = element.getparent()
    idx = parent.index(element)
    for offset, child in enumerate(list(element)):
        parent.insert(idx + offset, child)
    parent.remove(element)

def _find_next_tc_sibling(children, start_index):
    """From position `start_index`, return (tc_index, sibling) for the next
    <w:del> or <w:ins>, skipping over transparent elements. If the first
    non-transparent sibling is neither del nor ins, return (None, None)."""
    j = start_index
    while j < len(children):
        tag = _localname(children[j])
        if tag in ('ins', 'del'):
            return j, children[j]
        if tag in _TRANSPARENT_LOCALNAMES:
            j += 1
            continue
        return None, None
    return None, None

def _is_noise_only(text):
    """Return True if `text` is empty, whitespace, or contains only punctuation
    and whitespace characters (no letters, digits, or currency symbols).

    A wrapper this is False for is never a candidate for the empty-wrapper pass;
    one it is True for is removed there only where it carries no text of its own.
    """
    if not text:
        return True
    norm_text = _normalise(text)
    if not norm_text:
        return True
    # A character is "meaningful" if it could plausibly carry content in any
    # language: letters (Unicode), digits, currency symbols, the percent sign,
    # and ampersand. Pure punctuation, whitespace, and decorative characters
    # are ignored.
    for ch in norm_text:
        if ch.isalnum() or ch in '%&$€£¥':
            return False
    return True

# A zero-width space is apply's seam device, scrubbed before delivery: a deletion
# holding nothing else holds no text.
_ZERO_WIDTH = re.compile('[\u200b\u200c\u200d\ufeff]')

def _visible(text):
    """`text` without its zero-width characters; a plain space is kept."""
    return _ZERO_WIDTH.sub('', text)

def _strip_empty_wrappers(paragraph, kept=None):
    """Pass 1: strip any <w:del> or <w:ins> that carries no text.

    Returns (removed, insertions_preserved, deletions_preserved).

    **NO WRAPPER IS STRIPPED WHILE IT CARRIES TEXT, BECAUSE REMOVING THE ELEMENT
    REMOVES EVERYTHING INSIDE IT FROM ONE OF THE TWO READINGS.**

      * ``<w:ins>X</w:ins>`` — X is in the ACCEPT-ALL reading, the delivered
        document (register B3). Stripped insertions once took a dash out of a
        party's address and a closing bracket and full stop out of operative
        text, with every gate reporting PASS: `]` and `.` are not word tokens.
        An insertion holding only whitespace is still stripped here.
      * ``<w:del>X</w:del>`` — X is in the REJECT-ALL reading, so a tracked
        deletion is kept and rejecting all changes always restores the original
        (phase 3, sub-step 3.6). A bracket, a full stop or a dotted line was
        struck by the author and stays struck; a single space is kept too, because
        where it was the only space between two words, removing it glues them.

    The test is the wrapper's own text, with no window and no neighbour. What is
    preserved is COUNTED and reported rather than silently kept, because a pass
    that quietly stops doing something reads as a pass that had nothing to do.

    **B10 — A WRAPPER WITH NO TEXT CAN STILL HOLD SOMETHING.** An empty `w:ins`
    carrying a comment reference, a range end or a bookmark is not empty: the
    text test above cannot see them, and removing the wrapper removes them. So
    it is kept whole and noted in `kept`.
    """
    if kept is None:
        kept = []
    removed = 0
    insertions_preserved = 0
    deletions_preserved = 0
    for element in list(paragraph):
        tag = _localname(element)
        if tag not in ('ins', 'del'):
            continue
        text = _element_text(element)
        if not _is_noise_only(text):
            continue
        # B3: an insertion still carrying text is part of the DELIVERED
        # document. `_is_noise_only` returns True for empty and whitespace-only
        # text as well, and those are genuine no-ops in both views, so the test
        # is on what survives normalisation rather than on the tag alone.
        if tag == 'ins' and _normalise(text):
            insertions_preserved += 1
            continue
        # Sub-step 3.6: a deletion holding any text at all, a space included,
        # is what rejecting the changes puts back.
        if tag == 'del' and _visible(text):
            deletions_preserved += 1
            continue
        # B10: nothing besides runs, run properties and text goes with it.
        if _keep_whole(element, kept):
            continue
        element.getparent().remove(element)
        removed += 1
    return removed, insertions_preserved, deletions_preserved

def _strip_matching_pairs(paragraph, kept=None):
    """Pass 2: strip adjacent (w:del, w:ins) and (w:ins, w:del) pairs whose
    normalised text is equal. Iterates until a pass produces no change.

    The `w:ins` is unwrapped, so everything inside it stays where it was; the
    `w:del` is removed whole, so B10 applies to it: one holding anything besides
    runs, run properties and text leaves the pair as it is, noted in `kept`.

    Returns count stripped.
    """
    if kept is None:
        kept = []
    total = 0
    while True:
        changed = False
        children = list(paragraph)
        for i, el in enumerate(children):
            tag = _localname(el)
            if tag not in ('ins', 'del'):
                continue
            j, partner = _find_next_tc_sibling(children, i + 1)
            if partner is None:
                continue
            partner_tag = _localname(partner)
            if {tag, partner_tag} != {'ins', 'del'}:
                continue
            if _normalise(_element_text(el)) != _normalise(_element_text(partner)):
                continue
            # No-op substitution: remove the del, unwrap the ins.
            ins_el = el if tag == 'ins' else partner
            del_el = el if tag == 'del' else partner
            # Sub-step 3.6: normalised, a space equals nothing. A deleted space
            # beside an empty insertion is no pair: the space is kept.
            del_text = _visible(_element_text(del_el))
            if del_text and not _normalise(del_text) \
                    and del_text != _visible(_element_text(ins_el)):
                continue
            if _keep_whole(del_el, kept):
                continue
            del_el.getparent().remove(del_el)
            _unwrap(ins_el)
            total += 1
            changed = True
            break
        if not changed:
            break
    return total

def _strip_phantom_ins_wraps_del(paragraph, kept=None):
    """Pass 3: remove <w:ins> elements whose only meaningful descendants are
    <w:del> / <w:delText>. By construction those "insert-then-delete" wrappers
    contribute nothing to either the accept-all or the reject-all view — the
    insertion was itself deleted, so accept yields nothing and reject rejects
    the insertion. Keeping them only pollutes the markup view with a
    strike-through source-language remnant that no downstream scanner sees.

    Returns count stripped. Until B10, metadata-only descendants (w:proofErr,
    bookmarkStart/End, commentRangeStart/End) did not disqualify the wrapper,
    and removing it removed them. Now only runs, run properties, text and the
    nested w:ins/w:del the pass exists to remove may go with it; a wrapper
    holding anything else is kept whole, noted in `kept`.
    """
    if kept is None:
        kept = []
    total = 0
    for element in list(paragraph.iter(f'{{{W}}}ins')):
        # Has any top-level <w:t> descendant with text? If so, this is a real
        # insertion and we must leave it alone.
        has_text_t = False
        has_nested_del = False
        for desc in element.iter():
            tag = _localname(desc)
            if tag == 't' and (desc.text or '').strip():
                has_text_t = True
                break
            if tag == 'del':
                has_nested_del = True
        if has_text_t:
            continue
        if not has_nested_del:
            # Empty ins with no nested del — handled by _strip_empty_wrappers.
            continue
        if _keep_whole(element, kept, also=_NESTED_TC):
            continue
        # Remove the entire wrapper. The nested <w:del> disappears with it,
        # which is the desired behaviour — the phantom was the nested del.
        parent = element.getparent()
        if parent is None:
            continue
        parent.remove(element)
        total += 1
    return total

def strip_noops(document_xml_path, keep_phantom_tcs=False):
    """Main entry point. Edits the file in place. Returns a summary dict."""

    # Capture the original root header so that we can graft it back after
    # lxml re-serialises. lxml preserves namespace prefixes much better than
    # ElementTree, but it still drops unused declarations — grafting is the
    # belt-and-braces approach used elsewhere in this skill.
    with open(document_xml_path, 'rb') as f:
        original_bytes = f.read()
    original_text = original_bytes.decode('utf-8')
    header_match = re.match(
        r'(<\?xml[^?]*\?>\s*<w:document[^>]*>)',
        original_text,
        re.DOTALL,
    )
    original_header = header_match.group(1) if header_match else None

    tree = etree.parse(document_xml_path)
    root = tree.getroot()

    empties = 0
    pairs = 0
    phantoms = 0
    preserved = 0
    deletions = 0
    kept_whole = 0
    for paragraph in root.iter(f'{{{W}}}p'):
        # B10: the wrappers this paragraph's passes kept whole, shared so one
        # seen by two passes is counted once.
        guarded = []
        pairs += _strip_matching_pairs(paragraph, guarded)
        stripped, kept, kept_del = _strip_empty_wrappers(paragraph, guarded)
        empties += stripped
        preserved += kept
        deletions += kept_del
        # Run the pair pass once more because stripping empties may have
        # exposed new adjacencies.
        pairs += _strip_matching_pairs(paragraph, guarded)
        if not keep_phantom_tcs:
            phantoms += _strip_phantom_ins_wraps_del(paragraph, guarded)
        kept_whole += sum(1 for k in guarded if _still_in(k, paragraph))

    tree.write(
        document_xml_path,
        xml_declaration=True,
        encoding='UTF-8',
        standalone=True,
    )

    if original_header:
        with open(document_xml_path, 'rb') as f:
            out_text = f.read().decode('utf-8')
        out_text = re.sub(
            r'^<\?xml[^?]*\?>\s*<w:document[^>]*>',
            original_header,
            out_text,
            count=1,
            flags=re.DOTALL,
        )
        with open(document_xml_path, 'wb') as f:
            f.write(out_text.encode('utf-8'))

    return {
        'pairs_stripped': pairs,
        'empty_wrappers_stripped': empties,
        'phantom_ins_del_stripped': phantoms,
        # B3's detector half. A pass that quietly stops doing something reads
        # as a pass that had nothing to do, so what it DECLINED to strip is
        # reported beside what it stripped.
        'insertions_preserved': preserved,
        # Sub-step 3.6's: deletions of punctuation or a space, kept for the
        # reject-all reading.
        'deletions_preserved': deletions,
        # B10's, for the same reason: a wrapper kept whole for what it holds.
        'wrappers_kept_whole': kept_whole,
    }

def main():
    parser = argparse.ArgumentParser(
        description='Strip no-op tracked-change markers from a translated document.xml'
    )
    parser.add_argument(
        'document_xml',
        help='Path to the translated document.xml (output of apply_translations_textmatch.py)',
    )
    parser.add_argument(
        '--keep-phantom-tcs',
        action='store_true',
        help='Preserve phantom ins-wraps-del wrappers (author A inserted, '
             'author B deleted A\'s insertion). By default they are stripped, '
             'because they are a no-op in both accept-all and reject-all.',
    )
    args = parser.parse_args()

    if not os.path.exists(args.document_xml):
        print(f'ERROR: file not found: {args.document_xml}', file=sys.stderr)
        return 2

    summary = strip_noops(
        args.document_xml,
        keep_phantom_tcs=args.keep_phantom_tcs,
    )
    print(
        'Stripped {pairs_stripped} no-op del/ins pair(s), '
        '{empty_wrappers_stripped} empty wrapper(s) and '
        '{phantom_ins_del_stripped} phantom ins-wraps-del wrapper(s); '
        'kept {wrappers_kept_whole} wrapper(s) whole for holding more than '
        'text, and {deletions_preserved} deletion(s) of punctuation or a space '
        'so that rejecting all changes restores the original.'.format(**summary)
    )
    return 0

if __name__ == '__main__':
    # C29: a character the console cannot show prints as an escape, never as a crash.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(errors='backslashreplace')
        except (AttributeError, ValueError):
            pass
    sys.exit(main())

# === SKILL FILE COMPLETE ===
