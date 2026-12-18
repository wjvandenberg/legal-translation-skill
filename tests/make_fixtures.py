# -*- coding: utf-8 -*-
"""BUILD THE SYNTHETIC TEST DOCUMENTS.

Every fixture here is INVENTED. No fixture derives from a real document, and none may:
anonymising a real example still leaks its shape, its clause structure and its commercial
terms, and renaming is not enough. Where a real document was the source of a lesson, the
lesson is kept and the document discarded. The text is deliberately bland and obviously
fictional.

WHY SYNTHETIC FIXTURES ARE NOT MERELY THE SAFE OPTION -- they are the only way to test four
things at all. The eleven-document corpus contains NO `Symbol` or `Wingdings` run anywhere,
and no content control, smart tag, image with alt text or chart with title. Those defects
cannot be reproduced from a real document however many you have, which is exactly why they
have to be built.

Fixtures are written as OOXML by hand rather than through a library, for the same reason the
skill does: an XML object model rebinds namespace prefixes on serialisation and Word rejects
the file.

    uv run python tests/make_fixtures.py
    uv run python tests/make_fixtures.py --list
"""
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path

# REASSIGNING sys.stdout AT IMPORT TIME BREAKS EVERY IMPORTER THAT HAS ALREADY WRAPPED IT,
# and the way it breaks is not obvious from the error. Both wrappers share one underlying
# buffer; assigning a second one drops the first one's last reference, so it is garbage
# collected and CLOSES THE SHARED BUFFER on the way out. The surviving wrapper then raises
# `ValueError: I/O operation on closed file` at whatever line happens to print next -- which
# was line 208 of tests/test_container_inventory.py, nowhere near the cause.
#
# Four test modules and nineteen tools wrap stdout at module level, so this is a collision
# waiting for the next importer rather than one file's problem. `reconfigure` mutates the
# existing object in place instead of replacing it, and it is done only when this file is
# RUN, because an imported module has no business owning its importer's stdout.
# Found 2026-09-08 on branch 7, the first module to import this one and wrap stdout too.
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / "fixtures"

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
WP = ('xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'
      ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"')

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="png" ContentType="image/png"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
{extra}</Types>"""

RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles {W}>
<w:style w:type="paragraph" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="BoldClause"><w:name w:val="Bold Clause"/>
  <w:rPr><w:b/></w:rPr></w:style>
<w:style w:type="character" w:styleId="StrongEmph"><w:name w:val="Strong Emph"/>
  <w:rPr><w:b/><w:i/></w:rPr></w:style>
</w:styles>"""

# A 1x1 fully transparent PNG, built here rather than copied from anywhere: signature,
# IHDR, a single-pixel IDAT, IEND.
PNG = bytes.fromhex(
    "89504e470d0a1a0a"                          # signature
    "0000000d4948445200000001000000010806000000" "1f15c489"    # IHDR
    "0000000a49444154" "789c6300010000050001" "0d0a2db4"       # IDAT
    "0000000049454e44" "ae426082"               # IEND
)


# A .docx is a ZIP, and a ZIP records the clock time at which each member was added. Writing
# a fixture with `writestr(name, data)` therefore produces DIFFERENT BYTES on every build even
# though the content is identical -- and that is not cosmetic:
#
#   * running the suite left every committed fixture "modified", so the working tree went
#     dirty on a read-only operation;
#   * a dirty tree makes `git switch` refuse, and `git bisect` works by switching commits
#     repeatedly -- so the suite broke the one tool it exists to enable;
#   * and fixtures that cannot be byte-compared are a strange thing for a project whose whole
#     test method is byte comparison.
#
# Found on 2026-08-06 by a verification pass, not by the suite itself. Fixed by stamping every
# member with the ZIP epoch (1980-01-01, the earliest a ZIP can express).
#
# AND THE CLAIM THAT USED TO END THIS COMMENT WAS TOO STRONG. It read "so a build is a pure
# function of its input", and it is not: it is a pure function of its input AND OF THE
# INTERPRETER'S zlib. Measured 2026-09-08 (register I-25), after running this file with bare
# `python` instead of `uv run python` — the house rule, broken once:
#
#     bare python 3.14.3   zlib 1.3.1.zlib-ng
#     uv   python 3.12.12  zlib 1.3.1
#
# Two DEFLATE implementations, identical input, DIFFERENT COMPRESSED BYTES — and ALL SIXTEEN
# fixtures came back modified at once. Nothing caught it: this file exits 0, every fixture is
# a valid ZIP, every content check passes, and the smoke suite's byte-identity assertion
# compares two runs of the SAME interpreter, so it cannot see this at all.
#
# WHY IT MATTERS RATHER THAN BEING A CURIOSITY: a sixteen-file phantom diff committed by
# accident makes `git bisect` step through a commit where every fixture's bytes moved for no
# reason, which is the one tool the whole test method exists to enable. ALWAYS `uv run`.
#
# The available class fix is ZIP_STORED, whose bytes no compressor can vary — DECLARED AND
# NOT TAKEN here: it would rewrite all sixteen fixtures in a branch about containers, and a
# stored .docx is less like a real one, which is DEFLATE. It belongs to whoever wants it.
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def _assert_pointers(path):
    """EVERY POINTER IN A FIXTURE MUST HAVE A TARGET. Register I-17, as a check.

    I-17 was a fixture LibreOffice refused outright -- "source file could not be loaded" --
    because its body referenced an `r:id` with no Relationship and shipped auxiliary parts
    nothing pointed at. It was fixed by hand on that one fixture in 2026-08-21, and **it came
    straight back on the next fixture to carry a pointer** (containers.docx, 2026-09-08),
    because nothing checked. A patch on the caller that bit you leaves callers 2..N carrying
    the defect, and you learn which only when the next one surfaces as a new bug.

    So this is the guard inside the shared thing, and it covers the fixtures that do not
    exist yet. Two assertions, and they are precisely I-17's two causes:

      1  every `r:id` referenced anywhere in a WML part resolves to a Relationship Id in that
         part's own `_rels`;
      2  every footnote, endnote and comment reference id exists in the corresponding part.

    IT IS PURE ZIP AND XML, so it runs on every build in milliseconds. Loading each fixture
    in LibreOffice would be the stronger test and is far too slow for a build loop -- but the
    two causes above are what actually made a renderer refuse a file here, twice.

    Deliberately NOT asserted: that every part is referenced. `docx()` writes an unreferenced
    `word/styles.xml` into every fixture and every renderer accepts it, so that arm would
    fail on all sixteen and be switched off within a day.
    """
    import xml.etree.ElementTree as ET      # READING only; never used to write OOXML
    R_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    wns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    problems = []
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        for part in sorted(n for n in names
                           if n.startswith("word/") and n.endswith(".xml")
                           and "/_rels/" not in n):
            try:
                root = ET.fromstring(z.read(part))
            except ET.ParseError as exc:
                problems.append(f"{part} is not well-formed XML: {exc}")
                continue
            base = part.rsplit("/", 1)
            rels_name = f"{base[0]}/_rels/{base[1]}.rels"
            have = set()
            if rels_name in names:
                try:
                    for rel in ET.fromstring(z.read(rels_name)):
                        rid = rel.get("Id")
                        if rid:
                            have.add(rid)
                except ET.ParseError as exc:
                    problems.append(f"{rels_name} is not well-formed XML: {exc}")
            wanted = set()
            for el in root.iter():
                for attr, val in el.attrib.items():
                    if attr.startswith(R_NS) and attr.endswith("}id") and val:
                        wanted.add(val)
            for rid in sorted(wanted - have):
                problems.append(
                    f"{part} references r:id={rid} and {rels_name} does not declare it — "
                    f"a consumer rejects the whole package for this (register I-17)")
            # 2. A note or comment reference must have a body to point at.
            for tag, ppart, idtag in (("footnoteReference", "word/footnotes.xml", "footnote"),
                                      ("endnoteReference", "word/endnotes.xml", "endnote"),
                                      ("commentReference", "word/comments.xml", "comment")):
                refs = {el.get(f"{wns}id") for el in root.iter(f"{wns}{tag}")}
                refs.discard(None)
                if not refs:
                    continue
                if ppart not in names:
                    problems.append(
                        f"{part} has {len(refs)} <w:{tag}> and there is no {ppart} at all — "
                        f"this is what made LibreOffice refuse a fixture outright (I-17)")
                    continue
                bodies = {el.get(f"{wns}id")
                          for el in ET.fromstring(z.read(ppart)).iter(f"{wns}{idtag}")}
                for missing in sorted(refs - bodies):
                    problems.append(
                        f"{part} references {idtag} id={missing} and {ppart} has no such "
                        f"<w:{idtag}>")
    if problems:
        raise AssertionError(f"{path.name}: pointer(s) with no target —\n    "
                             + "\n    ".join(problems))


def _member(name):
    zi = zipfile.ZipInfo(name, date_time=FIXED_TIME)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.external_attr = 0o600 << 16      # fixed permissions; the default varies by platform
    zi.create_system = 0                # always report MS-DOS, never the building OS
    return zi


def docx(path, body, extra_parts=None, extra_ct="", styles=None):
    """Write a minimal but genuinely valid .docx, byte-identically on every run.

    `styles` replaces the shared styles part for one fixture (sub-step 16.5's page needs character styles the
    shared part does not hold); left out, every fixture's bytes are what they were."""
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           f'<w:document {W} {R} {WP}><w:body>{body}'
           f'<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr>'
           f'</w:body></w:document>')
    path.parent.mkdir(parents=True, exist_ok=True)
    parts = [("[Content_Types].xml", CONTENT_TYPES.format(extra=extra_ct)),
             ("_rels/.rels", RELS),
             ("word/document.xml", doc),
             ("word/styles.xml", STYLES if styles is None else styles)]
    parts += sorted((extra_parts or {}).items())   # sorted: dict order must not decide bytes
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts:
            z.writestr(_member(name), data)


def p(*runs, ppr=""):
    return f"<w:p>{ppr}{''.join(runs)}</w:p>"


def r(text, rpr="", preserve=True):
    sp = ' xml:space="preserve"' if preserve else ""
    return f"<w:r>{rpr}<w:t{sp}>{text}</w:t></w:r>"


FIXTURES = {}


def fixture(name, why):
    def deco(fn):
        FIXTURES[name] = (why, fn)
        return fn
    return deco


# ---------------------------------------------------------------------------
# Step 6 — things the writing-back step deletes because it does not recognise them.
# Three of these four reproduce from the corpus; they are built anyway so the suite is
# self-contained and runnable by someone with no access to the corpus at all.
# ---------------------------------------------------------------------------
@fixture("anchors-and-tabs.docx",
         "footnote anchor, comment anchor, hyperlink wrapping a tab-only run, a run carrying "
         "text THEN a tab, and a hanging-indent item whose tab PRECEDES its text — the five "
         "shapes step 6 must preserve, plus a tab STOP as the negative control")
def _anchors(path):
    footnotes = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:footnotes {W}><w:footnote w:id="1"><w:p>{r("A note on the preceding clause.")}</w:p>
</w:footnote></w:footnotes>"""
    comments = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:comments {W}><w:comment w:id="1" w:author="Reviewer" w:date="2020-01-01T00:00:00Z">
<w:p>{r("Please confirm this figure.")}</w:p></w:comment></w:comments>"""
    body = (
        p(r("The first clause states a plain obligation."),
          '<w:r><w:footnoteReference w:id="1"/></w:r>') +
        '<w:p><w:commentRangeStart w:id="1"/>' + r("The second clause is under review.") +
        '<w:commentRangeEnd w:id="1"/><w:r><w:commentReference w:id="1"/></w:r></w:p>' +
        # A hyperlink whose only child run contains nothing but a tab. Rebuilding "only text"
        # deletes the run, and the empty hyperlink goes with it.
        p('<w:hyperlink r:id="rId9"><w:r><w:tab/></w:r></w:hyperlink>',
          r("Schedule 1")) +
        # A single run holding text, then a tab, then more text.
        p('<w:r><w:t xml:space="preserve">Party A</w:t><w:tab/>'
          '<w:t xml:space="preserve">Party B</w:t></w:r>') +
        # A HANGING-INDENT LIST ITEM WHOSE TAB PRECEDES ITS TEXT. Added 2026-09-01 for
        # branch 6: the four shapes above are all "tab after text or tab alone", and the
        # register's clearest visible consequence of mechanism A-ii is the opposite order.
        #
        # It is Wouter's D05 notices clause, reproduced as STRUCTURE with invented words
        # (CLAUDE.md 5.6 -- a fixture example must be synthetic, because anonymising a real
        # one still leaks its shape). A marker run, then a run whose children are
        # [rPr, tab, t]. With hanging=709 against left=1418 the tab is the ONLY thing
        # pushing the text out to the indent, so when apply destroyed it the line rendered
        # about 1.25 cm too far left -- while ind left/hanging and all 144 of numbering.xml's
        # w:ind elements stayed BYTE-IDENTICAL, which is why the paragraph properties looked
        # innocent and nothing pointed at the tab.
        #
        # This is the case that distinguishes "the preserved child came back" from "the
        # preserved child came back WHERE IT WAS", and no other fixture paragraph does.
        p(r("(a)"),
          '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:tab/>'
          '<w:t xml:space="preserve">If to the first party:</w:t></w:r>',
          ppr='<w:pPr><w:ind w:left="1418" w:hanging="709"/></w:pPr>') +
        # A TAB THAT PRECEDES ALL THE TEXT IN ITS PARAGRAPH — the case where the true
        # position IS recoverable, and therefore the case that keeps the placement rule
        # honest. Added 2026-09-01 after Wouter's render review showed a misplaced tab does
        # visible harm and the rule became "keep it only where it can be placed truly".
        #
        # WITHOUT THIS PARAGRAPH THE RULE COULD NOT BE TESTED, only its negative half: a
        # suite that only ever asserts tabs are DROPPED would pass just as well against code
        # that deleted every tab unconditionally, which is the old defect. One run, the tab
        # before its text, no other text in the paragraph, so the tab belongs in front of the
        # rebuilt English and must still be there afterwards.
        p('<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:tab/>'
          '<w:t xml:space="preserve">Indented by a leading tab.</w:t></w:r>') +
        # A tab STOP in paragraph properties, which carries the same tag name as a rendered
        # tab and must never be counted with it.
        p(r("Indented line."),
          ppr='<w:pPr><w:tabs><w:tab w:val="left" w:pos="2268"/></w:tabs></w:pPr>')
    )
    ct = ('<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/>\n'
          '<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/>\n')
    # A RELATIONSHIP PART, WITHOUT WHICH NO RENDERER WILL OPEN THIS FILE AT ALL. Register
    # I-17, found 2026-08-21 while running branch 14's rendered comparison: LibreOffice
    # refused this fixture outright -- "source file could not be loaded" -- and refused the
    # ORIGINAL, so the cause was the fixture and not the branch. 8 of the 9 valid fixtures
    # rendered; this one did not.
    #
    # TWO CAUSES, AND BOTH HAD TO GO. The container held word/footnotes.xml and
    # word/comments.xml with nothing pointing at them, and the body already carried
    # `<w:hyperlink r:id="rId9">` referring to a relationship that did not exist. Either is
    # enough for a consumer to reject the package.
    #
    # WHY IT MATTERED ENOUGH TO FIX RATHER THAN NOTE. §4 puts BRANCH 18 on a rendered
    # comparison and says in terms that it cannot be byte-compared, so a fixture the renderer
    # will not open is a fixture branch 18 cannot use -- and this is the only fixture carrying
    # a footnote anchor and a comment anchor, which is precisely what a layout check needs to
    # see. Leaving it unrenderable meant no render-based test could ever reach the shapes this
    # fixture exists to carry.
    #
    # AND THE IRONY IS THE LESSON, KEPT RATHER THAN SMOOTHED AWAY: the fixture was unreadable
    # for exactly cluster A's reason. The content was in the container and the POINTER was not.
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/styles" Target="styles.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/footnotes" Target="footnotes.xml"/>'
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/comments" Target="comments.xml"/>'
            # The hyperlink the body already referenced. External, TargetMode="External", and
            # deliberately example.invalid: RFC 2606 reserves it, so nothing here can resolve
            # to a real host if a renderer ever tries.
            '<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/hyperlink" Target="https://example.invalid/schedule-1" '
            'TargetMode="External"/></Relationships>')
    docx(path, body, {"word/footnotes.xml": footnotes, "word/comments.xml": comments,
                      "word/_rels/document.xml.rels": rels}, ct)


# ---------------------------------------------------------------------------
# Branch 6 — A TABLE OF CONTENTS, because the real one cannot be looked at.
#
# Wouter read D06's rendered page 2 on 2026-09-01 and reported the table of contents coming
# out "terribly, with all page numbers not outlined to the right" plus a stray indent. That
# page is a client document: CLAUDE.md 6.4 means Claude may never view it, so the defect could
# be measured but not SEEN from this side. This fixture reproduces the SHAPE with invented
# words so it can be.
#
# The shape, from the register's own reading of D06 entry idx 21: a hyperlink containing
# number, tab, title, tab, page number — with real tab STOPS at the indent and at the right
# margin, which is what makes a dot leader and a right-aligned number possible at all. One
# entry's title is deliberately long enough to reach the margin, because that is the row where
# a stray trailing tab forces a WRAP rather than merely being invisible.
# ---------------------------------------------------------------------------
#
# SIX ENTRIES SINCE 2026-09-02, AND THEY ARE A TRUTH TABLE RATHER THAN A LONGER LIST. The tab
# placement rule reads two boundaries off the SOURCE paragraph -- the text before its first tab
# and the text after its last -- and requires both to survive into `en` unchanged. Four entries
# must therefore be PLACED and two must be DECLINED, and a fixture carrying only the placeable
# ones cannot tell a working rule from one that fires on everything.
#
#   1, 21, 22   plain: number, tab, title, tab, page, each tab in its own run.
#   23          THE REGRESSION TEST, and the reason this entry exists. Its FIRST RUN carries
#               text on BOTH SIDES of the tab -- children [t, tab, t] -- so extraction's
#               `runs[0]["text"]` is number+title while the tab sits after the number. An
#               earlier formulation of the rule used exactly that fragment for its offset and
#               would have placed the tab AFTER THE TITLE. The atom shape is identical, so no
#               shape test catches it; only this entry does.
#   24          DECLINE: the page digits differ between `text` and `en`, so the second
#               boundary is not proved. Must fall back to dropping.
#   25          DECLINE: the number is translated, so the first boundary is not proved. This is
#               D01's outcome -- three TOC-SHAPED paragraphs that are ordinary numbered prose,
#               where the real corpus measures 0 of 3 on every test.
# ---------------------------------------------------------------------------
@fixture("toc.docx",
         "a six-entry table of contents inside hyperlinks with real tab stops — four the "
         "placement rule must PLACE (one with its tab inside a text-bearing run) and two it "
         "must DECLINE — reproducing D06 page 2's shape so a rendered check can SEE what a "
         "client page may not show. Ships its own toc.notes.json")
def _toc(path):
    # Right-aligned stop at the text margin, with a dot leader: this is what a table of
    # contents uses, and it is why the page number lands at the right edge.
    ppr = ('<w:pPr><w:tabs>'
           '<w:tab w:val="left" w:pos="567"/>'
           '<w:tab w:val="right" w:leader="dot" w:pos="9070"/>'
           '</w:tabs></w:pPr>')

    # (number, title, page, kind). The XML AND the notes are both generated from this, so
    # `text` cannot disagree with the document -- it is not hand-typed anywhere.
    entries = [
        ("1", "General provisions", "4", "plain"),
        # LONG ENOUGH TO REACH THE MARGIN. This is the row that shows whether a stray tab
        # forces a wrap, which no count can see.
        ("21", "Project finance, security and the order of application of proceeds",
         "15", "plain"),
        ("22", "Governing law", "31", "plain"),
        ("23", "Interpretation and defined terms", "38", "inline-tab"),
        ("24", "Notices and service of process", "42", "decline-digits"),
        ("25", "Counterparts", "47", "decline-prefix"),
    ]

    def entry_xml(num, title, page, kind):
        if kind == "inline-tab":
            # ONE run carrying number, tab and title. Same atoms, different run boundaries.
            head = (f'<w:r><w:t xml:space="preserve">{num}</w:t><w:tab/>'
                    f'<w:t xml:space="preserve">{title}</w:t></w:r>')
        else:
            head = (f'<w:r><w:t xml:space="preserve">{num}</w:t></w:r>'
                    f'<w:r><w:tab/></w:r>'
                    f'<w:r><w:t xml:space="preserve">{title}</w:t></w:r>')
        return p(f'<w:hyperlink r:id="rId9">{head}'
                 f'<w:r><w:tab/></w:r>'
                 f'<w:r><w:t xml:space="preserve">{page}</w:t></w:r>'
                 f'</w:hyperlink>', ppr=ppr)

    heading = "Table of contents"
    body = p(r(heading)) + "".join(entry_xml(*e) for e in entries)
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
            'relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/styles" Target="styles.xml"/>'
            '<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/hyperlink" Target="https://example.invalid/clause" '
            'TargetMode="External"/></Relationships>')
    docx(path, body, {"word/_rels/document.xml.rels": rels})

    # --- THE NOTES, generated from the same data ------------------------------------------
    # `runs` mirrors what extraction really emits, measured on D06's 26 entries: TWO
    # fragments, never three, carrying start/end offsets into `text`. For the inline-tab
    # entry the fragments follow the RUN boundaries instead, which is what makes it the
    # regression test.
    notes = [_note(0, heading, heading + " EN", [(0, len(heading))])]
    for i, (num, title, page, kind) in enumerate(entries, start=1):
        text = num + title + page
        if kind == "decline-digits":
            en = num + title + " EN" + str(int(page) + 57)
        elif kind == "decline-prefix":
            en = "Clause " + num + title + " EN" + page
        else:
            en = num + title + " EN" + page
        if kind == "inline-tab":
            spans = [(0, len(num) + len(title)), (len(num) + len(title), len(text))]
        else:
            spans = [(0, len(num)), (len(num), len(text))]
        notes.append(_note(i, text, en, spans))
    _write_notes(path, notes)


def _note(idx, text, en, spans):
    return {"idx": idx, "text": text, "en": en, "style": "Normal",
            "runs": [{"start": s, "end": e, "text": text[s:e],
                      "bold": False, "italic": False} for s, e in spans]}


def _notes_from_document(path, shapes, en_map):
    """Build one note per w:p BY READING THE DOCUMENT BACK, not from the shape table.

    PARAMETERISED ON 2026-09-09, sub-step 7.2, and the alternative was worse. It read
    CONTAINER_SHAPES and CONTAINER_EN as module globals, so the glossary fixture needed either
    a second copy of this reader or a hardcoded reference to the wrong tables. A second copy is
    exactly the defect sub-step 7.1 filed twice -- two definitions of one rule in one file will
    disagree, and the one that loses is silent. There is deliberately NO DEFAULT for either
    argument: a default is a hidden second place for a caller to be wrong.

    THE OTHER FIXTURES' NOTES MUST NOT MOVE, and that is asserted rather than hoped for --
    `make_fixtures.py` is run and every other fixture's bytes are compared before and after.

    The notes and the XML would otherwise be two descriptions of one thing, and every
    fixture-versus-notes defect this project has had came from exactly that. Reading the
    document back makes the XML the single source: `text` is what apply's own
    get_paragraph_text() computes, and `runs` are the real w:r fragments with real offsets,
    so the note is what extract_paragraphs.py would have produced.

    A BLOCK CONTAINER'S INNER PARAGRAPH IS A PARAGRAPH. `root.iter(w:p)` reaches it, so it
    gets its own note, in document order -- which is exactly why the block shapes are the
    positive controls: from apply's side they are ordinary paragraphs.

    Two properties are ASSERTED rather than trusted:
      1  every shape label has an `en`, so adding a shape and forgetting its English fails
         the build instead of producing a note that makes apply skip the paragraph;
      2  NO `en` reproduces any source `w:t` verbatim, which is the property that lets a
         test call a delivered w:t equal to a source w:t a remnant.
    """
    import xml.etree.ElementTree as ET      # READING only; never used to write OOXML
    wns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    missing = [lbl for lbl, _, _, _ in shapes if lbl not in en_map]
    if missing:
        raise AssertionError(f"{path.name}: no English for: " + ", ".join(missing))
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    paras = list(root.iter(f"{wns}p"))
    # ONE SHAPE MAY CONTRIBUTE MORE THAN ONE PARAGRAPH (a block container wraps one), so the
    # shapes are walked in step with the paragraphs rather than zipped one-to-one.
    order = []
    for lbl, _, _, xml in shapes:
        order += [lbl] * xml.count("<w:p>")
    if len(order) != len(paras):
        raise AssertionError(
            f"{path.name}: {len(paras)} paragraph(s) in the XML but the shape table "
            f"accounts for {len(order)} — a shape's own XML and its paragraph count "
            f"disagree, so every note below would describe the wrong row")
    src_texts = set()
    for para in paras:
        for t in para.iter(f"{wns}t"):
            if (t.text or "").strip():
                src_texts.add(t.text.strip())
    notes = []
    for idx, (para, lbl) in enumerate(zip(paras, order)):
        text = "".join(t.text or "" for t in para.iter(f"{wns}t"))
        en = en_map[lbl]
        clash = sorted(s for s in src_texts if s and s in en)
        if clash:
            raise AssertionError(
                f"{path.name} idx {idx} ({lbl}): its `en` contains the source fragment "
                f"{clash[0]!r} verbatim. The suite tells English from source by comparing "
                f"whole w:t strings, so this would read as a remnant that is not one.")
        spans, pos = [], 0
        for run in para.iter(f"{wns}r"):
            frag = "".join(t.text or "" for t in run.iter(f"{wns}t"))
            if not frag:
                continue
            spans.append((pos, pos + len(frag)))
            pos += len(frag)
        if not spans:
            spans = [(0, len(text))]
        notes.append(_note(idx, text, en, spans))
    return notes


def _write_notes(docx_path, notes):
    """Write `<stem>.notes.json` beside the fixture, and PROVE it agrees with the document.

    A fixture's notes are its INPUT, so they belong with it rather than being invented by
    whichever tool happens to drive it -- which is what `render_diff.py` did, synthesising
    `en = text + " EN"` and no `runs` at all, so a rule keyed on either could not fire on a
    fixture at all.

    Written as BYTES with explicit \\n. `Path.write_text()` opens in text mode, so on Windows
    every \\n becomes \\r\\n and an LF file silently turns CRLF with its content perfectly
    intact -- every content check passes and only a line-endings check sees it.
    """
    import xml.etree.ElementTree as ET      # READING only; never used to write OOXML
    out = docx_path.with_suffix(".notes.json")
    payload = json.dumps(notes, ensure_ascii=False, indent=2) + "\n"
    out.write_bytes(payload.encode("utf-8"))

    # ASSERT THE ARTEFACT. The notes are generated from the same data as the XML, so they
    # agree by construction -- but "by construction" is an argument, and this is a check.
    # `text` must equal what apply's own get_paragraph_text() computes: w:t only, no space
    # at a tab.
    wns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(docx_path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    actual = ["".join(t.text or "" for t in para.iter(f"{wns}t"))
              for para in root.iter(f"{wns}p")]
    declared = [n["text"] for n in notes]
    if actual != declared:
        raise AssertionError(
            f"{out.name}: `text` disagrees with the document it describes — "
            f"{len(actual)} paragraph(s) in the XML, {len(declared)} note(s); "
            f"first mismatch at index "
            f"{next((i for i, (x, y) in enumerate(zip(actual, declared)) if x != y), 'length')}")
    for n in notes:
        for run in n["runs"]:
            if n["text"][run["start"]:run["end"]] != run["text"]:
                raise AssertionError(f"{out.name}: idx {n['idx']} run offsets do not slice "
                                     f"`text` back to the fragment they declare")


# ---------------------------------------------------------------------------
# Branch 6, clause 3 — the ONE case in option 1 that is a DELETION rather than a
# preservation. Added 2026-09-01, and it had to be built: anchors-and-tabs.docx carries no
# field skeleton, and PLAN-2-step-b.md section 3.7's own fixture list for branch 6 does not
# name one either, so finding A9's only instrument was the D06 frozen intermediate.
# ---------------------------------------------------------------------------
@fixture("toc-widened.docx",
         "the three page-number forms the placement rule admits after the 2026-09-02 "
         "widening — arabic, roman (both cases, and compound) and prefixed A-3 — beside the "
         "TWO it must still refuse. Built so the widening can be SEEN on a page: no corpus "
         "document carries a roman or prefixed page number, so this is the only render there "
         "can ever be. Ships its own toc-widened.notes.json")
def _toc_widened(path):
    """A contents page exercising every branch of `_is_page_number`, placed beside its traps.

    WHY A SECOND TOC FIXTURE RATHER THAN SIX MORE ROWS IN `toc.docx`. That one is the
    instrument `tests/test_stop_deleting.py` section 5 counts against -- four placeable, two
    declining, twelve tab characters, twelve tab stops, six hyperlinks. Adding rows would move
    every one of those numbers and force an edit to a suite this step must not touch. A new
    fixture costs two committed files and breaks nothing.

    AND THE LAST TWO ENTRIES ARE THE POINT OF IT. A fixture carrying only the shapes a rule
    places cannot tell a working rule from one that fires on everything -- the same argument
    that put two declining entries in `toc.docx`. Here they are sharper, because the widening
    is what spends the margin: `Signature` is an ordinary word in the page-number position on
    a line that is not a contents entry at all, and `civil` is the word every letter of which
    is a roman letter. Both must render FLAT while the five above them render with a leader.
    """
    ppr = ('<w:pPr><w:tabs>'
           '<w:tab w:val="left" w:pos="567"/>'
           '<w:tab w:val="right" w:leader="dot" w:pos="9070"/>'
           '</w:tabs></w:pPr>')

    # (number, title, page, must-place). The XML AND the notes are generated from this, so
    # `text` cannot disagree with the document -- it is not hand-typed anywhere.
    entries = [
        ("1", "General provisions", "4", True),            # arabic: unchanged by the widening
        ("2", "Preface", "iv", True),                       # roman, lower
        ("3", "Foreword", "IV", True),                      # roman, upper
        ("4", "Table of defined terms", "xii", True),       # roman, compound
        ("A.1", "Schedule of works", "A-3", True),          # prefixed
        ("Party", "Registered office", "Signature", False),  # the false positive
        ("5", "Jurisdiction", "civil", False),              # the character-class trap
    ]

    def entry_xml(num, title, page, _place):
        return p(f'<w:hyperlink r:id="rId9">'
                 f'<w:r><w:t xml:space="preserve">{num}</w:t></w:r>'
                 f'<w:r><w:tab/></w:r>'
                 f'<w:r><w:t xml:space="preserve">{title}</w:t></w:r>'
                 f'<w:r><w:tab/></w:r>'
                 f'<w:r><w:t xml:space="preserve">{page}</w:t></w:r>'
                 f'</w:hyperlink>', ppr=ppr)

    # THE PAGE MUST EXPLAIN ITSELF, and this is here because it did not. Shown the first
    # render, Wouter read the two flat lines at the bottom as damage the change had done --
    # a fair reading, because nothing on the page said they were deliberate refusals. A
    # reviewer should not need the author standing beside the picture. The labels are
    # ordinary paragraphs with NO tab stops, and `en == text` so apply skips them: they
    # render identically in every arm and cannot be mistaken for entries.
    heading = "Contents"
    labels = {
        1: "The five below MUST keep a dot leader and a right-aligned page number:",
        7: "NOT contents entries. The two below MUST stay flat - and were flat before "
           "this change too:",
    }
    parts = [p(r(heading)), p(r(labels[1]))]
    parts += [entry_xml(*e) for e in entries[:5]]
    parts.append(p(r(labels[7])))
    parts += [entry_xml(*e) for e in entries[5:]]
    body = "".join(parts)
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
            'relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/styles" Target="styles.xml"/>'
            '<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/hyperlink" Target="https://example.invalid/clause" '
            'TargetMode="External"/></Relationships>')
    docx(path, body, {"word/_rels/document.xml.rels": rels})

    # THE NOTES ARE GENERATED FROM THE SAME DATA IN THE SAME ORDER, so `text` cannot disagree
    # with the document. Paragraph indices: 0 heading, 1 label, 2-6 entries, 7 label,
    # 8-9 entries -- and `tests/test_toc_shapes.py` asserts that shape rather than a count.
    notes = [_note(0, heading, heading + " EN", [(0, len(heading))])]
    notes.append(_note(1, labels[1], labels[1], [(0, len(labels[1]))]))
    idx = 2
    for i, (num, title, page, _place) in enumerate(entries):
        if i == 5:
            notes.append(_note(idx, labels[7], labels[7], [(0, len(labels[7]))]))
            idx += 1
        text = num + title + page
        en = num + title + " EN" + page
        notes.append(_note(idx, text, en, [(0, len(num)), (len(num), len(text))]))
        idx += 1
    _write_notes(path, notes)


@fixture("cross-reference.docx",
         "a REF field whose cached result IS consumed — clause 3 must drop the whole "
         "skeleton or the number prints twice — and a PAGE field with no cached result, "
         "which must be preserved untouched: the positive and the negative in one document")
def _crossref(path):
    # THE POSITIVE. A field is a SEQUENCE of runs, not one element: begin, the instruction,
    # separate, the CACHED RESULT, end. Extraction folds the cached result into `text`, so the
    # operator's English legitimately contains the number -- and apply then deletes the
    # cached-result run (text-bearing) while PRESERVING the skeleton (fldChar and instrText
    # are both whitelisted). Word and LibreOffice re-evaluate the now-empty skeleton when the
    # file is opened and print the value a second time.
    #
    # On D06 that was 42 paragraphs, six of which also resurrected the literal string
    # "Error: Reference source not found". Caught ONLY by rendering: validate_apply polices
    # MISSING tokens and never EXTRA ones, the remnant scan looks for source language, and
    # quality_check has no duplicated-cross-reference rule. verify_diligence reported
    # OVERALL PASS.
    consumed = (
        '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        '<w:r><w:instrText xml:space="preserve"> REF _Ref100 \\h </w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        + r("3.2") +
        '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
    )
    # THE NEGATIVE, and it is what stops clause 3 becoming "delete every field". This one has
    # NO separate and NO cached result, so nothing of it is consumed into the English: the
    # skeleton is the only copy of the instruction and must survive. A fix that drops both is
    # indistinguishable from the correct fix if only the positive is tested.
    unevaluated = (
        '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
    )
    # THE SECOND NEGATIVE, AND IT IS THE ONE THAT NEARLY GOT MISSED. This field DOES have a
    # cached result, so the rule "delete the skeleton once its cached result is consumed"
    # would delete it -- and a PAGE field frozen at whatever number happened to be cached
    # prints the same page number on every page. A9's evidence is REF fields; every other
    # field type must survive even when its result IS consumed, which is why clause 3 tests
    # the instruction KEYWORD and not merely the presence of a result.
    #
    # Measured 2026-09-01 across the whole corpus: the only cached-result fields in the
    # eleven documents are D06's 45 REF fields, so no corpus document can exercise this. It
    # had to be built, exactly like branch 7's four containers.
    cached_non_ref = (
        '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        + r("7") +
        '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
    )
    body = (
        p(r("Cross-reference to "), consumed, r(" of this agreement.")) +
        p(r("Page "), unevaluated, r(" of the schedule.")) +
        p(r("See page "), cached_non_ref, r(" for the notices clause.")) +
        p(r("A clause with no field at all, as the quiet control."))
    )
    docx(path, body)


# ---------------------------------------------------------------------------
# Step 7 — the container inventory. NONE of these four is reproducible from any corpus
# document, which is the entire reason they exist.
# ---------------------------------------------------------------------------
_SDTPR = '<w:sdtPr><w:id w:val="{n}"/><w:alias w:val="Field {n}"/></w:sdtPr>'


def _sdt(n, inner):
    return "<w:sdt>" + _SDTPR.format(n=n) + "<w:sdtContent>" + inner + "</w:sdtContent></w:sdt>"


# THE SHAPES, AND THE FIRST FOUR ARE NOT THE ONES THIS FIXTURE USED TO CARRY. Measured
# 2026-09-08 through the real apply, every expectation written down first
# (temp/probe_container_gaps.py, 20 shapes): the fixture's original `w:sdt` wrapped a whole
# PARAGRAPH, and that shape is CORRECT today -- the inner paragraph's runs are direct
# children of their own w:p, so apply rebuilds them normally. A16's measured defect is the
# INLINE MIXED case, and the fixture built from the row's TITLE carried the one shape the row
# says is fine. So the block forms stay, as the POSITIVE CONTROLS they always were, and the
# inline forms are added.
#
# `label` is the assertion key.
#
# THE SECOND FIELD IS A DATED MEASUREMENT, NOT A LIVE CLAIM, and that distinction is the
# whole reason it can sit here safely. It records what apply did to this shape ON 2026-09-08,
# BEFORE branch 7 -- measured by temp/probe_container_gaps.py over 20 shapes with every
# expectation written down first. `True` means the shape's container text was stranded or its
# structure destroyed; `False` means it was already correct.
#
# It is NOT what the suite asserts. A suite must assert the TARGET state or the fix turns it
# red: tests/test_container_inventory.py asserts CLEAN for every shape except the two it
# PINS, and it owns that list. A dated fact does not go stale; a behavioural expectation
# written as though it were permanent does.
CONTAINER_SHAPES = [
    ("sdt-inline-mixed", True,
     "A16's CORPUS SHAPE: an inline content control beside ordinary runs. 5 such sdt in 3 "
     "paragraphs on one corpus document, every one of them mixed",
     p(r("This deed is dated "), _sdt(1, r("[=datum]")), r(" between the parties."))),
    ("sdt-inline-alone", True,
     "an inline content control as the paragraph's ONLY content -- so the source's first "
     "text is inside it and the English is placed after it",
     p(_sdt(2, r("The whole recital sits in a control.")))),
    ("sdt-inline-anchor", True,
     "an inline control holding a FOOTNOTE ANCHOR beside its text. The anchor must survive "
     "the container being emptied -- a pointer works from anywhere in the paragraph",
     p(r("Subject to "),
       _sdt(3, '<w:r><w:t xml:space="preserve">the annexe</w:t>'
                '<w:footnoteReference w:id="2"/></w:r>'),
       r(" as amended from time to time."))),
    ("sdt-inline-tab", True,
     "an inline control holding a TAB beside its text -- a position-critical child inside a "
     "container, which clause 2's limit governs",
     p(r("Left column"),
       _sdt(4, '<w:r><w:tab/><w:t xml:space="preserve">right column</w:t></w:r>'))),
    ("sdt-block-para", False,
     "POSITIVE CONTROL. A BLOCK content control wrapping a whole paragraph -- what this "
     "fixture carried alone until 2026-09-08, and it is CORRECT today. It must not move",
     _sdt(5, p(r("The Supplier shall deliver the goods.")))),
    ("sdt-block-row", False,
     "POSITIVE CONTROL. A BLOCK content control inside a table row -- 5 of the corpus "
     "document's 10 sdt take exactly this shape, and all 5 are correct",
     '<w:tbl><w:tr>' + _sdt(6, '<w:tc><w:tcPr/>' + p(r("A cell in a controlled row."))
                            + '</w:tc>') + '</w:tr></w:tbl>'),
    ("smarttag-mixed", True,
     "N1's CORPUS SHAPE: a smart tag beside ordinary runs. EXACTLY ONE instance in the "
     "corpus, on one document, and the source's first text sits inside it",
     p('<w:smartTag w:element="place">' + r("Rotterdam") + "</w:smartTag>",
       r(" is the agreed place of delivery."))),
    ("smarttag-nested", True,
     "a smart tag INSIDE a smart tag -- the schema allows it, so the recursion has to "
     "terminate rather than assume one level",
     p('<w:smartTag w:element="country"><w:smartTag w:element="city">'
       + r("Delft") + "</w:smartTag></w:smartTag>",
       r(" and the surrounding province."))),
    ("smarttag-trailing", True,
     "a smart tag whose text is NOT the paragraph's first -- so after the collapse the "
     "wrapper receives no English and is genuinely empty. THIS IS THE ONLY SHAPE THAT "
     "EXERCISES THE DROP HALF of the emptied-wrapper decision; without it that branch is a "
     "line of code no test reaches, and every other container shape either keeps its wrapper "
     "or is the insertion target",
     p(r("Delivery shall be made at "),
       '<w:smartTag w:element="place">' + r("Eindhoven") + "</w:smartTag>",
       r(" before the long stop date."))),
    ("customxml-mixed", True,
     "w:customXml -- the third container of the same schema group, NAMED IN NO REGISTER ROW "
     "and stranding text identically. Zero corpus instances",
     p('<w:customXml w:element="PartyName">' + r("Acme Holdings") + "</w:customXml>",
       r(" shall pay the fee within thirty days."))),
    ("dir-mixed", True,
     "w:dir -- a bidirectional embedding container. NAMED IN NO ROW. Zero corpus instances",
     p('<w:dir w:val="rtl">' + r("embedded phrase") + "</w:dir>",
       r(" inside a left-to-right clause."))),
    ("bdo-mixed", True,
     "w:bdo -- a bidirectional override container. NAMED IN NO ROW. Zero corpus instances",
     p('<w:bdo w:val="ltr">' + r("overridden phrase") + "</w:bdo>",
       r(" inside the same clause."))),
    ("ruby-in-run", True,
     "w:ruby INSIDE a run, and this one is WORSE than a remnant: measured, apply destroys "
     "ruby, rubyBase and rt outright, 1->0 each, while extraction has already glued the "
     "phonetic reading to its base in `text`. Zero corpus instances -- and the corpus has a "
     "Japanese document. ASSERTED AS THE CURRENT OUTCOME so a later step must change it "
     "deliberately rather than silently",
     p(r("The defined term "),
       '<w:r><w:ruby><w:rubyPr/><w:rt><w:r><w:t>yomi</w:t></w:r></w:rt>'
       '<w:rubyBase><w:r><w:t>kanji</w:t></w:r></w:rubyBase></w:ruby></w:r>',
       r(" is set out below."))),
    # A22's SHAPE IS DELIBERATELY NOT HERE, and the reason is a measurement rather than an
    # omission. A `w:fldSimple` whose cached result is consumed leaves the field rendering
    # its number immediately after the English block, so the delivered text reads
    # `...instrument.4.2` -- and gluing two atoms MERGES TOKEN TYPES, so
    # `validate_apply --strict` REFUSES THE REPACK. That makes A22 a DEADLOCK rather than a
    # cosmetic duplication, which is a sharper statement of its severity than any pin -- and
    # it also means a fixture carrying that shape can never be repacked, so all nineteen
    # other shapes would lose their page.
    #
    # BYPASSING THE GATE FOR THE NEW ARM IS NOT AN OPTION. render_diff does byte-substitute a
    # refused OLD arm, legitimately, because that arm is a picture of a defect and not a
    # deliverable. The NEW arm is what the working tree produces, and CLAUDE.md 5.7 is
    # explicit: never work around a gate.
    #
    # So A22 keeps its register row and the 20-shape probe as its evidence, and the fixture
    # is DECLARED as owed by whichever step fixes it -- which must then decide clause 3's
    # keyword question first. tests/test_container_inventory.py names the gap rather than
    # leaving it silent.
    ("ins-mixed", False,
     "NEGATIVE CONTROL. A tracked insertion beside an ordinary run. 220 w:ins and 108 w:del "
     "across 6 corpus documents all take the TRACKED-CHANGE FAST PATH, which was measured "
     "CLEAN -- so an inventory must NOT claim this family and double-handle it",
     p('<w:ins w:id="9" w:author="Reviewer" w:date="2020-01-01T00:00:00Z">'
       + r("an inserted phrase") + "</w:ins>",
       r(" and an existing phrase."))),
    ("subdoc", False,
     "NEGATIVE CONTROL. w:subDoc carries no text of its own, so there is nothing to strand "
     "and nothing to empty. A gate that fires here would be firing on correct input",
     p(r("Incorporated by reference: "), '<w:subDoc r:id="rId8"/>')),
    ("hyperlink-mixed", False,
     "POSITIVE CONTROL. The one container apply ALREADY recurses into, so this row proves "
     "the inventory did not break what worked",
     p('<w:hyperlink r:id="rId9">' + r("the linked words") + "</w:hyperlink>",
       r(" and the unlinked words."))),
    ("alt-text", False,
     "A19. An inline image whose translatable text is an ATTRIBUTE -- wp:docPr/@descr for "
     "alt text and @title beside it. Measured across both trees: docPr, SmartArt, "
     "w:drawing, a:graphic, c:title and wp:inline appear in ZERO files, so there is no rule "
     "and no check. And the corpus has 14 drawings carrying @name only, never @descr, so "
     "there is no real-document instance either",
     p(r("The approval sequence is shown here: "),
       '<w:r><w:drawing><wp:inline><wp:docPr id="1" name="Diagram"'
       ' descr="Flow chart showing the approval sequence"'
       ' title="Approval flow"/>'
       '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/'
       'picture"/></a:graphic></wp:inline></w:drawing></w:r>')),
    ("chart-title", False,
     "A19's second surface: a chart title and an AXIS title, in their own part, reachable "
     "only through the relationship. Detected and reported, never translated -- there is no "
     "corpus instance to verify a translation against",
     p(r("The figures are set out in the chart below."))),
    ("plain", False,
     "THE QUIET CONTROL. No container at all. If this row ever moves, the inventory has "
     "reached a paragraph it has no business in",
     p(r("This clause contains no container of any kind."))),
]


# THE ENGLISH, one entry per shape label. It sits beside the table rather than inside it only
# because the rows are already long -- and `_notes_from_document` ASSERTS both properties the
# suite depends on: that every label has an entry, and that no `en` reproduces any source
# `w:t` VERBATIM. The second is what lets a test say "a delivered w:t equal to a source w:t is
# a remnant" without a sentinel, and a sentinel is exactly what failed in the probe: the
# tracked-change path distributes ONE English string across several w:t, so only the first
# fragment carried the marker and all-English output read as source language.
#
# Two lists that must agree will disagree, and the one that loses is silent -- unless
# something asserts. This is that assertion's other half.
CONTAINER_EN = {
    "sdt-inline-mixed": "This deed bears the date shown and is made between the signatories.",
    "sdt-inline-alone": "An entire recital held within a single control.",
    "sdt-inline-anchor": "Governed by the appendix, as varied from time to time.",
    "sdt-inline-tab": "First heading\tsecond heading",
    "sdt-block-para": "CONTROL — must not move. The vendor will hand over the items.",
    "sdt-block-row": "CONTROL — must not move. One box inside a governed line.",
    "smarttag-mixed": "The stated point of hand-over lies in the port city named.",
    "smarttag-nested": "A university town, together with its wider region.",
    "smarttag-trailing": "Hand-over occurs at the southern city ahead of the final cut-off.",
    "customxml-mixed": "The named undertaking will settle the charge inside one month.",
    "dir-mixed": "A nested wording within an otherwise ordinary provision.",
    "bdo-mixed": "A reversed wording within the very same provision.",
    "ruby-in-run": "The specified expression appears immediately underneath.",
    "ins-mixed": "CONTROL — a marked addition plus wording that was already present.",
    "subdoc": "CONTROL — brought in by cross-reference: ",
    "hyperlink-mixed": "CONTROL — the words carrying the link, and those without one.",
    "alt-text": "The sequence for sign-off appears in the picture here: ",
    "chart-title": "The numbers appear in the graph shown underneath.",
    "plain": "CONTROL — this provision holds no wrapper whatsoever.",
}


@fixture("containers.docx",
         "the container inventory — 19 shapes: 11 that strand source-language text or "
         "destroy a structure, 6 controls, plus A19's alt text and chart title. NOT ONE is "
         "reproducible from the corpus")
def _containers(path):
    body = "".join(s[3] for s in CONTAINER_SHAPES)
    chart = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
             '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"'
             ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><c:chart>'
             '<c:title><c:tx><c:rich><a:p><a:r><a:t>Deliveries by quarter</a:t></a:r>'
             '</a:p></c:rich></c:tx></c:title>'
             '<c:plotArea><c:valAx><c:title><c:tx><c:rich><a:p><a:r>'
             '<a:t>Tonnes delivered</a:t></a:r></a:p></c:rich></c:tx></c:title>'
             '</c:valAx></c:plotArea></c:chart></c:chartSpace>')
    # THE FOOTNOTES PART AND THE RELATIONSHIPS, AND THIS IS REGISTER I-17 REINTRODUCED.
    # Built without them, LibreOffice refused the whole package -- "source file could not be
    # loaded" -- and the shape that did it was the content control holding a
    # `w:footnoteReference w:id="2"` pointing at a footnotes part that did not exist.
    # I-17 is the SAME DEFECT on anchors-and-tabs.docx, found on step 14, and that
    # fixture's own comment says it in terms: a hyperlink `r:id` referring to a relationship
    # that does not exist "is enough for a consumer to reject the package". Nothing checked
    # it, so it came straight back on the next fixture to carry a pointer.
    #
    # AND THE IRONY IS AGAIN THE LESSON: the fixture was unreadable for exactly cluster A's
    # reason -- the content was in the container and the POINTER was not. `_assert_pointers`
    # below is the class fix, so the next fixture cannot repeat it.
    footnotes = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                 f'<w:footnotes {W}><w:footnote w:id="2"><w:p>'
                 + r("A note attached to the controlled span.")
                 + '</w:p></w:footnote></w:footnotes>')
    ct = ('<Override PartName="/word/footnotes.xml" ContentType="application/vnd.'
          'openxmlformats-officedocument.wordprocessingml.footnotes+xml"/>\n')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
            'relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/styles" Target="styles.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/footnotes" Target="footnotes.xml"/>'
            # example.invalid is reserved by RFC 2606, so nothing here can resolve to a real
            # host if a renderer ever follows it.
            '<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/hyperlink" Target="https://example.invalid/schedule-2" '
            'TargetMode="External"/>'
            # The subdocument the body references. It carries no text of its own and exists
            # only so the `r:id` resolves.
            '<Relationship Id="rId8" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/subDocument" Target="https://example.invalid/annexe" '
            'TargetMode="External"/>'
            '<Relationship Id="rId10" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/chart" Target="charts/chart1.xml"/>'
            '<Relationship Id="rId11" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/image" Target="media/image1.png"/>'
            '</Relationships>')
    docx(path, body, {"word/charts/chart1.xml": chart, "word/media/image1.png": PNG,
                      "word/footnotes.xml": footnotes,
                      "word/_rels/document.xml.rels": rels}, ct)
    _write_notes(path, _notes_from_document(path, CONTAINER_SHAPES, CONTAINER_EN))


# ---------------------------------------------------------------------------
# Sub-step 7.2 — C19, word/glossary/document.xml.
#
# WHY THIS FIXTURE CARRIES A SHAPE THE ROW DOES NOT NAME. C19 says the delivered document.xml
# "still referenced its docPart for the cover-page date control", which reads as
# `w:docPartObj` / `w:docPartGallery` inside `w:sdtPr` -- and that is what
# temp/probe_glossary_c19.py built. Measured on the one corpus carrier
# (temp/probe_glossary_reference_site.py): docPartObj 0, docPartGallery 0, and instead
# `docPart` 10, `placeholder` 20, `w:sdt` 10, with 10 of 10 glossary docPart names appearing
# VERBATIM in document.xml.
#
# So the real mechanism is <w:placeholder><w:docPart w:val="..."/></w:placeholder>: the
# GREYED-OUT PROMPT TEXT Word shows while a content control is EMPTY, fetched from the
# glossary at render time. The row is right that the body addresses the glossary and wrong
# about how, and the effect it describes is slightly worse than stated -- ten controls, each
# able to display source-language prompt text, from a part no check in either tree reads.
#
# THIS IS THE SECOND TIME ON THIS STEP that a fixture built from a register row's own words
# carried the wrong shape; sub-step 7.1's carried the `w:sdt` BLOCK form, which A16 calls correct.
# Hence the rule this fixture is built under: take the shape from the MEASUREMENT.
#
# The corpus names its docParts with 32-character GUIDs. The names here are readable instead,
# because the reference is an exact string match either way -- measured, 10 of 10 -- so the
# name format is immaterial to the mechanism and a GUID would only make the assertions
# unreadable. One name is GUID-SHAPED anyway, so the shape is represented too.
# ---------------------------------------------------------------------------
GLOSSARY_DATE_PART = "0f3c7ad14e6b48c9b2e5a71d9c40be82"     # GUID-shaped, as the corpus is
GLOSSARY_PARTY_PART = "LT-Partij-Aanduiding"                # readable, same mechanism

# The docPart bodies. INVENTED Dutch, deliberately bland: these are the placeholder prompts a
# reader sees in an empty control. Kept SHORT because the corpus's are short -- 10 strings,
# 38 characters in total, the longest 7 -- and a fixture whose payload is an essay would test
# a different thing.
GLOSSARY_PROMPTS = {
    GLOSSARY_DATE_PART: "Datum invullen",
    GLOSSARY_PARTY_PART: "Naam van de partij",
}


def _glossary_part(prompts):
    """A w:glossaryDocument holding one placeholder building block per prompt.

    `prompts` maps docPart name -> body text. An EMPTY dict produces a structurally valid
    glossary part carrying no translatable text at all, which is the conforming input for the
    refusal: Word writes such a part for AutoText, and a gate that fired on it would fire on
    input nobody can change. That is Wouter's decision 2 of 2026-09-08 applied one part
    outward -- "an unlisted element carrying no text is left alone".
    """
    parts = []
    for name, body in prompts.items():
        parts.append(
            "<w:docPart><w:docPartPr>"
            f'<w:name w:val="{name}"/>'
            '<w:category><w:name w:val="Algemeen"/>'
            '<w:gallery w:val="placeholder"/></w:category>'
            "<w:types><w:type w:val=\"bbPlcHdr\"/></w:types>"
            "</w:docPartPr><w:docPartBody>"
            + p(r(body)) +
            "</w:docPartBody></w:docPart>")
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f"<w:glossaryDocument {W}><w:docParts>"
            + "".join(parts) +
            "</w:docParts></w:glossaryDocument>")


def _sdt_placeholder(n, part_name, inner):
    """An inline content control whose PLACEHOLDER points at a glossary docPart by name.

    This is the measured corpus shape. Note `w:showingPlcHdr`: it says the control is
    currently DISPLAYING its placeholder, which is when the glossary's source-language text
    is what appears on the page.
    """
    return ("<w:sdt><w:sdtPr>"
            f'<w:id w:val="{n}"/>'
            f'<w:placeholder><w:docPart w:val="{part_name}"/></w:placeholder>'
            "<w:showingPlcHdr/>"
            "</w:sdtPr><w:sdtContent>" + inner + "</w:sdtContent></w:sdt>")


GLOSSARY_SHAPES = [
    ("gloss-date-control", True,
     "THE CORPUS SHAPE. An inline content control whose placeholder names a glossary "
     "docPart, beside ordinary runs. While the control is empty Word renders the glossary's "
     "source-language prompt on the page, and no check in either tree reads that part",
     p(r("Deze overeenkomst is gedateerd "),
       _sdt_placeholder(1, GLOSSARY_DATE_PART, r("[datum]")),
       r(" en treedt in werking bij ondertekening."))),
    ("gloss-party-control", True,
     "a second control naming a DIFFERENT docPart, so the part carries more than one "
     "translatable string and a fix that reaches only the first is caught",
     p(r("De wederpartij is "),
       _sdt_placeholder(2, GLOSSARY_PARTY_PART, r("[partij]")),
       r(" te dezer zake."))),
    ("gloss-plain", False,
     "POSITIVE CONTROL. An ordinary paragraph with no control and no glossary reference. It "
     "must translate exactly as it does today",
     p(r("De partijen zijn het volgende overeengekomen."))),
]

GLOSSARY_EN = {
    "gloss-date-control": "This agreement bears the date shown and takes effect on signing.",
    "gloss-party-control": "The counterparty is the entity identified for this matter.",
    "gloss-plain": "CONTROL — the parties have reached the following accord.",
}

# THE RELATIONSHIP AND THE CONTENT-TYPE OVERRIDE, and both are load-bearing: a glossary part
# with neither is a part no consumer can find, and register I-17's family is a fixture a
# renderer refuses outright. `_assert_pointers` cannot catch this one -- it deliberately does
# NOT assert that every part is referenced, because docx() writes an unreferenced styles.xml
# into every fixture -- so the proof is the LibreOffice render, which is run.
GLOSSARY_CT = ('<Override PartName="/word/glossary/document.xml" ContentType="application/'
               'vnd.openxmlformats-officedocument.wordprocessingml.document.glossary+xml"/>\n')
GLOSSARY_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
    'relationships/styles" Target="styles.xml"/>'
    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
    'relationships/glossaryDocument" Target="glossary/document.xml"/>'
    '</Relationships>')


@fixture("glossary.docx",
         "C19 — a live word/glossary/document.xml whose placeholder building blocks are "
         "named by controls in the body. 1 of 10 reachable corpus documents carries the "
         "part; NONE carries the docPartObj shape the row describes, so the mechanism is "
         "synthetic even though the part is not")
def _glossary(path):
    body = "".join(s[3] for s in GLOSSARY_SHAPES)
    docx(path, body,
         {"word/glossary/document.xml": _glossary_part(GLOSSARY_PROMPTS),
          "word/_rels/document.xml.rels": GLOSSARY_RELS},
         GLOSSARY_CT)
    _write_notes(path, _notes_from_document(path, GLOSSARY_SHAPES, GLOSSARY_EN))


# ---------------------------------------------------------------------------
# Branch 7 slice 3 — A19, TRANSLATABLE TEXT HELD IN GRAPHIC METADATA.
#
# WHY EVERY SHAPE HERE IS SYNTHETIC, AND WHY THAT IS A MEASUREMENT RATHER THAN AN EXCUSE.
# Re-derived 2026-09-09 over 10 of the 11 corpus documents (the eleventh is a legacy binary
# .doc and was not opened, so every figure is over 10 of 11):
#
#     w:drawing   9   -- 6 in headers, 3 in footers, ZERO in the body
#     w:pict      5   -- 2 in headers, 3 in footers, ZERO in the body
#     @descr      0     @title  0     v:shape/@alt  0     @name  15
#
# So the corpus carries 14 graphics across 3 documents and **not one attribute of prose on
# any of them**. `@name` is what Word assigns ("Picture 1"), which is not translatable text.
# There is no chart and no SmartArt anywhere. A19 is therefore FIXTURE-ONLY EVIDENCE, and it
# is DECLARED here and in the register exactly as N1 was -- because a fixture result reported
# beside a quiet corpus run reads as corpus evidence, and that is the whole risk.
#
# THE `v:shape/@alt` SURFACE IS NOT IN THE ROW AND IS INCLUDED ANYWAY. The row names
# `wp:docPr/@descr`, chart titles and SmartArt. It does not mention VML alt text -- yet 5 of
# the corpus's 14 graphics are `w:pict`, which is the VML form, so on the real population it
# is a THIRD of the surface. Measured 0 across both trees like the rest.
#
# WHY THIS IS A NEW FIXTURE AND NOT AN EXTENSION OF headers-footers.docx. That fixture is
# depended on byte-wise by tests/test_no_delivered_byte_moves.py -- pinned to 2178cce -- whose
# arm 2 asserts translate_headers_footers.py writes byte-identical auxiliary XML. It carries
# NO graphic, so that arm is this slice's free regression signal and must stay untouched: if
# it moves, the scaffold change has a defect. tests/negative_inputs.py needs it too.
# ---------------------------------------------------------------------------

# VML. The corpus's 5 w:pict all use it, and it carries alt text on an attribute of its own.
V = 'xmlns:v="urn:schemas-microsoft-com:vml"'

# A19's shapes, as (label, why, xml). Unlike CONTAINER_SHAPES these are not all body
# paragraphs -- the surface is spread across parts, which is the finding -- so the table
# records WHICH PART each shape lives in and whether a translation route exists for it.
GRAPHIC_SHAPES = [
    ("hdr-drawing-descr", "header1", True,
     "THE FIX. A DrawingML image in a HEADER whose alt text and title are ATTRIBUTES of "
     "wp:docPr. 6 of the corpus's 9 w:drawing are in headers, so this is the realistic "
     "carrier -- and a @descr is what a screen reader speaks, which is why decision 4 went "
     "wider than report-only"),
    ("hdr-sdt-inline", "header1", False,
     "OWED MEASUREMENT (a), Wouter 2026-09-09. An inline w:sdt beside ordinary runs in a "
     "HEADER paragraph. translate_headers_footers.py APPEARS to strand nothing because "
     "_iter_own_runs yields an inline container's runs and apply writes into the first w:t. "
     "THAT WAS A READING. The corpus cannot settle it: its one inline header/footer sdt sits "
     "in a footer whose scaffold entry has `en` null, so apply never rebuilds that paragraph "
     "-- 0 rebuilt header/footer paragraphs anywhere hold one. So it is proved HERE, by "
     "running it"),
    ("ftr-vml-alt", "footer1", True,
     "THE FIX, second surface. VML alt text on v:shape/@alt in a FOOTER. 3 of the corpus's "
     "5 w:pict are in footers. Not named in A19's row at all, and a third of the real "
     "graphic population"),
    ("ftr-sdt-databinding", "footer1", False,
     "OWED MEASUREMENT (b), Wouter 2026-09-09. A content control BOUND to customXml. "
     "Measured: 3 such elements across 2 corpus documents, ALL IN FOOTERS -- so the question "
     "lands on the very script this sub-step edits, which is sharper than the decision log "
     "says. Word can repopulate a bound control's text from the customXml part when the "
     "document is opened, so a correct XML edit may be undone on the page. PINNED at the "
     "current outcome; settling it needs Word in the loop, which no instrument here has"),
    ("body-drawing-descr", "document", False,
     "REPORT ONLY, AND THE HONEST RESIDUE. A body drawing carrying alt text. The corpus has "
     "ZERO body graphics, and the translation route is skill Step 8b's, which reaches header and "
     "footer parts only -- so this surface is REPORTED and not translated. Step 7's own "
     "rule is that anything outside the inventory fails loudly rather than shipping "
     "silently, and a report is that loudness where a block would have no compliant exit"),
    ("hdr-plain", "header1", False,
     "THE QUIET CONTROL. A header paragraph with text and no graphic of any kind. If the "
     "report ever names this, it has reached something it has no business in -- and if the "
     "translated header XML moves for this paragraph, the scaffold change broke skill Step 8b"),
]

# The two surfaces that live in their own PART, reachable by part path rather than by any
# element in the body. Detected and reported, never translated: decision 4 leaves chart and
# diagram text detected-only, there being no corpus instance to verify a translation against.
GRAPHIC_CHART = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"'
    ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><c:chart>'
    '<c:title><c:tx><c:rich><a:p><a:r><a:t>Leveringen per kwartaal</a:t></a:r>'
    '</a:p></c:rich></c:tx></c:title>'
    '<c:plotArea><c:valAx><c:title><c:tx><c:rich><a:p><a:r>'
    '<a:t>Geleverde tonnage</a:t></a:r></a:p></c:rich></c:tx></c:title>'
    '</c:valAx></c:plotArea></c:chart></c:chartSpace>')

GRAPHIC_DIAGRAM = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<dgm:dataModel xmlns:dgm="http://schemas.openxmlformats.org/drawingml/2006/diagram"'
    ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><dgm:ptLst>'
    '<dgm:pt modelId="1"><dgm:t><a:p><a:r><a:t>Goedkeuring door de raad</a:t></a:r>'
    '</a:p></dgm:t></dgm:pt>'
    '<dgm:pt modelId="2"><dgm:t><a:p><a:r><a:t>Ondertekening</a:t></a:r></a:p></dgm:t>'
    '</dgm:pt></dgm:ptLst></dgm:dataModel>')


@fixture("graphic-metadata.docx",
         "A19 — six shapes across four parts plus a chart and a SmartArt part: alt text on "
         "wp:docPr/@descr and @title in a header, VML v:shape/@alt in a footer, a body "
         "drawing that is REPORTED and not translated, the two owed measurements (an inline "
         "header sdt, and a footer control bound to customXml), and a plain header paragraph "
         "as the quiet control. The corpus carries 14 graphics and NOT ONE attribute of prose")
def _graphic_metadata(path):
    # A DrawingML inline image. No a:blip and no r:embed on purpose: a relationship would
    # have to resolve in this part's own _rels (register I-17, now guarded by
    # _assert_pointers), and nothing here tests image bytes -- the finding is the ATTRIBUTE.
    def drawing(el_id, name, descr, title):
        return ('<w:r><w:drawing><wp:inline>'
                f'<wp:docPr id="{el_id}" name="{name}" descr="{descr}" title="{title}"/>'
                '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/'
                'drawingml/2006/picture"/></a:graphic>'
                '</wp:inline></w:drawing></w:r>')

    hdr = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           f'<w:hdr {W} {R} {WP}>'
           # 1. hdr-drawing-descr — the fix.
           + p(r("Bijlage bij de overeenkomst: "),
               drawing("1", "Afbeelding 1",
                       "Stroomschema van de goedkeuringsprocedure",
                       "Goedkeuringsschema"))
           # 2. hdr-sdt-inline — owed measurement (a). An sdt with NO w:p of its own, beside
           #    ordinary runs. This is A16's mixed shape, in a header instead of the body.
           + '<w:p>' + r("Versie ")
           + '<w:sdt><w:sdtPr><w:alias w:val="Versienummer"/></w:sdtPr>'
           + '<w:sdtContent>' + r("DRAFT 1") + '</w:sdtContent></w:sdt>'
           + r(" van dit document.") + '</w:p>'
           # 6. hdr-plain — the quiet control.
           + p(r("Vertrouwelijk stuk."))
           + '</w:hdr>')

    ftr = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           f'<w:ftr {W} {R} {V}>'
           # 3. ftr-vml-alt — the fix, second surface. VML carries its alt text on @alt.
           + p(r("Watermerk: "),
               '<w:r><w:pict>'
               '<v:shape id="_x0000_s1026" alt="Watermerk met het woord CONCEPT"'
               ' style="width:120pt;height:40pt"><v:fill color="#cccccc"/></v:shape>'
               '</w:pict></w:r>')
           # 4. ftr-sdt-databinding — owed measurement (b). A BLOCK control (its own w:p),
           #    bound to a customXml part. The binding is the point, not the shape.
           + '<w:sdt><w:sdtPr><w:alias w:val="Kenmerk"/>'
           + '<w:dataBinding w:prefixMappings="xmlns:ns0=&apos;urn:example:ref&apos;"'
           + ' w:xpath="/ns0:ref[1]/ns0:kenmerk[1]" w:storeItemID="{00000000-0000-0000-0000-'
           + '000000000001}"/></w:sdtPr>'
           # THE REFERENCE CODE IS INVENTED, AND THE FIRST VERSION OF THIS LINE WAS NOT.
           # It was copied out of skill Step 8b.2's own worked example, and `leakage_scan.py`
           # caught it on pattern #46 with the SAME sha as that step document's
           # long-standing, already-judged hit. Inheriting a judgement is not the test:
           # CLAUDE.md 5.6 requires every fixture string to be INVENTED FOR THE PURPOSE,
           # and a code lifted from elsewhere is not. Replaced rather than argued about --
           # the scan list's false-positive rate is 5.4's one open item, and adding to it
           # is the wrong direction.
           + '<w:sdtContent>' + p(r("Kenmerk: ZZ-0000-00")) + '</w:sdtContent></w:sdt>'
           + '</w:ftr>')

    # 5. body-drawing-descr — reported, never translated. The route is skill Step 8b's and skill Step 8b
    #    reaches header and footer parts only.
    body = (p(r("De goedkeuringsvolgorde is hieronder weergegeven: "),
              drawing("2", "Afbeelding 2",
                      "Organigram van de betrokken partijen",
                      "Organigram"))
            + p(r("The body text of the instrument.")))

    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
            'relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/styles" Target="styles.xml"/>'
            '<Relationship Id="rId10" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/header" Target="header1.xml"/>'
            '<Relationship Id="rId11" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/footer" Target="footer1.xml"/>'
            '<Relationship Id="rId12" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/chart" Target="charts/chart1.xml"/>'
            '<Relationship Id="rId13" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/diagramData" Target="diagrams/data1.xml"/>'
            '</Relationships>')

    ct = ('<Override PartName="/word/header1.xml" ContentType="application/vnd.'
          'openxmlformats-officedocument.wordprocessingml.header+xml"/>\n'
          '<Override PartName="/word/footer1.xml" ContentType="application/vnd.'
          'openxmlformats-officedocument.wordprocessingml.footer+xml"/>\n'
          '<Override PartName="/word/charts/chart1.xml" ContentType="application/vnd.'
          'openxmlformats-officedocument.drawingml.chart+xml"/>\n'
          '<Override PartName="/word/diagrams/data1.xml" ContentType="application/vnd.'
          'openxmlformats-officedocument.drawingml.diagramData+xml"/>\n')

    docx(path, body, {"word/header1.xml": hdr, "word/footer1.xml": ftr,
                      "word/charts/chart1.xml": GRAPHIC_CHART,
                      "word/diagrams/data1.xml": GRAPHIC_DIAGRAM,
                      "word/_rels/document.xml.rels": rels}, ct)


@fixture("symbol-font.docx",
         "runs in Symbol and Wingdings. The corpus has NO such run anywhere, so the "
         "Greek-glyph defect cannot be reproduced from a real document at all")
def _symbol(path):
    body = (
        p(r("The threshold is "),
          '<w:r><w:rPr><w:rFonts w:ascii="Symbol" w:hAnsi="Symbol"/></w:rPr>'
          '<w:t>a</w:t></w:r>',
          r(" per cent.")) +
        p('<w:r><w:rPr><w:rFonts w:ascii="Wingdings" w:hAnsi="Wingdings"/></w:rPr>'
          '<w:t>ü</w:t></w:r>',
          r(" Completed."))
    )
    docx(path, body)


# ---------------------------------------------------------------------------
# The formatting class — the largest group of findings, and the one the data contract
# cannot currently describe.
# ---------------------------------------------------------------------------
@fixture("emphasis-three-ways.docx",
         "bold reaching a run three ways — run flag, character style, paragraph style — "
         "plus an explicit bold-OFF flag, which means NOT bold and is read as bold by a "
         "naive check")
def _emphasis(path):
    body = (
        p('<w:r><w:rPr><w:b/></w:rPr><w:t>Bold by a run flag.</w:t></w:r>') +
        p('<w:r><w:rPr><w:rStyle w:val="StrongEmph"/></w:rPr>'
          '<w:t>Bold by a character style.</w:t></w:r>') +
        p(r("Bold by a paragraph style."),
          ppr='<w:pPr><w:pStyle w:val="BoldClause"/></w:pPr>') +
        # w:val="0" means bold OFF. Any check reading the presence of <w:b> and not its
        # value gets this exactly backwards.
        p('<w:r><w:rPr><w:b w:val="0"/></w:rPr><w:t>Explicitly NOT bold.</w:t></w:r>') +
        p('<w:r><w:rPr><w:b w:val="false"/><w:i w:val="off"/></w:rPr>'
          '<w:t>Neither bold nor italic, spelled two other ways.</w:t></w:r>')
    )
    docx(path, body)


@fixture("italic-declared.docx",
         "STEP 10's SUB-STEP 3a — the four italic runs B1 turns on: one the operator DECLARED "
         "italic in en_runs, one the notes cover and do NOT declare, one untranslated and "
         "italic in the SOURCE runs, and a two-word run that was never a candidate. Ships "
         "its own italic-declared.notes.json, because the declaration IS the input")
def _italic_declared(path):
    """The fixture the rendered-diff arm needs, and the reason it needs one.

    Section 5.2's rendered-diff gate went undischarged on sub-steps 10.1 and 10.2 and was recorded
    as a real gap rather than an N/A: `render_diff`'s fixture path drives apply and repack
    and never `post_process`, so no sub-step of step 10 could appear on a page. B1's damage
    is the first in this step that HAS a page — italic lost across a definitions block —
    so the arm is worth building here, and the fixture is synthetic, which is what makes
    the render lookable-at at all.

    The italic strings are all >2 words, unparenthesised, and free of every listed Latin
    term as a SUBSTRING — the pass tests `lt in text.lower()`, so `in rem` would match
    `in remuneration`.
    """
    I = '<w:r><w:rPr><w:i/></w:rPr><w:t xml:space="preserve">%s</w:t></w:r>'
    declared = "Preservation of the Security"
    undeclared = "the borrower shall notify"
    retained = "Ejemplo de Ley Sintetica"
    short = "Force Majeure"

    body = (
        p(I % declared) +
        p(I % undeclared) +
        p(r("under "), I % retained) +
        p(I % short)
    )
    docx(path, body)

    # The declaration is the fixture's INPUT and ships with it.
    #
    # `runs` SLICES `text`, and this builder asserts it — which is what forced the modelling
    # below to be honest. In a real workdir `text` is the SOURCE and `en` the translation,
    # so a source run's text is source-language and matches an English run only where the
    # term was never translated. A fixture cannot have it both ways: `text` must equal the
    # document's own paragraph text, so here `text` == `en` and the source runs carry the
    # ENGLISH strings. What that costs is realism of the STRINGS; what it keeps is the only
    # thing this fixture tests — the ITALIC FLAGS the decision reads. Paragraph 2 is the one
    # case where the strings are realistic anyway, the term being untranslated.
    def one(text, italic):
        return [{"start": 0, "end": len(text), "text": text,
                 "bold": False, "italic": italic}]

    notes = [
        # 0: the operator DECLARED italic in en_runs -> must SURVIVE the pass.
        {"idx": 0, "text": declared, "en": declared, "style": "Normal",
         "runs": one(declared, False),
         "en_runs": [{"start": 0, "end": len(declared), "bold": False, "italic": True}]},
        # 1: the notes COVER it and declare it not italic -> must STILL be stripped.
        {"idx": 1, "text": undeclared, "en": undeclared, "style": "Normal",
         "runs": one(undeclared, False),
         "en_runs": [{"start": 0, "end": len(undeclared), "bold": False, "italic": False}]},
        # 2: no en_runs at all, and the SOURCE run is italic -> the source arm must keep it.
        {"idx": 2, "text": "under " + retained, "en": "under " + retained,
         "style": "Normal",
         "runs": [{"start": 0, "end": 6, "text": "under ",
                   "bold": False, "italic": False},
                  {"start": 6, "end": 6 + len(retained), "text": retained,
                   "bold": False, "italic": True}],
         "en_runs": None},
        # 3: two words — never a candidate, whatever the notes say.
        {"idx": 3, "text": short, "en": short, "style": "Normal",
         "runs": one(short, False),
         "en_runs": None},
    ]
    _write_notes(path, notes)


@fixture("style-bold.docx",
         "SUB-STEP 16.3 — bold and italic written only where needed: a heading bold by its paragraph "
         "STYLE and nothing declared (register A12's shape), a plain paragraph, a paragraph wholly "
         "italic by its run, and the control — a bold paragraph style switched off run by run. Ships "
         "its own style-bold.notes.json, carrying `resolved` as extraction writes it")
def _style_bold(path):
    """The page sub-step 16.3 is judged on. Before it, apply wrote an explicit off-flag on every run it rebuilt,
    so the heading lost the bold its style gives and the italic paragraph came back plain; after it, a flag is
    written only where it changes the value in force. The control's off-flags do work and must stay.

    The notes are written as extraction writes them: `bold` and `italic` read from the run's own properties, and
    `resolved` only where the value IN FORCE differs - the heading's bold, given by its style."""
    off = '<w:r><w:rPr><w:b w:val="0"/></w:rPr><w:t xml:space="preserve">%s</w:t></w:r>'
    heading, plain, slanted, control = ("Eerste artikel", "Gewone tekst van het verloop.",
                                        "Schuine opmerking hier.", "Romp zonder vet.")
    body = (
        p(r(heading), ppr='<w:pPr><w:pStyle w:val="BoldClause"/></w:pPr>') +
        p(r(plain)) +
        p(f'<w:r><w:rPr><w:i/></w:rPr><w:t xml:space="preserve">{slanted}</w:t></w:r>') +
        p(off % control, ppr='<w:pPr><w:pStyle w:val="BoldClause"/></w:pPr>')
    )
    docx(path, body, extra_parts={"word/_rels/document.xml.rels": STYLE_LINK_RELS})

    def one(text, italic=False, resolved=None):
        run = {"start": 0, "end": len(text), "text": text, "bold": False, "italic": italic}
        if resolved:
            run["resolved"] = resolved
        return [run]

    notes = [
        {"idx": 0, "text": heading, "en": "First article", "style": "BoldClause",
         "runs": one(heading, resolved={"bold": True}), "en_runs": None},
        {"idx": 1, "text": plain, "en": "Ordinary wording of the course.", "style": "Normal",
         "runs": one(plain), "en_runs": None},
        {"idx": 2, "text": slanted, "en": "Slanted remark at this point.", "style": "Normal",
         "runs": one(slanted, italic=True), "en_runs": None},
        {"idx": 3, "text": control, "en": "Body without weight.", "style": "BoldClause",
         "runs": one(control), "en_runs": None},
    ]
    _write_notes(path, notes)


# A STYLES PART NOTHING POINTS AT IS NOT READ BY A RENDERER. Every fixture here writes word/styles.xml, and
# extraction and apply read it by name, but a consumer finds it through the main part's relationship - and until
# 2026-11-18 no fixture declared one. Measured that day on style-bold.docx's first rendered diff: LibreOffice drew
# the SOURCE's style-bold heading upright, so the page could not show the very bold sub-step 16.3 is about. The
# fixtures whose page is about what a style gives link it; the others are left byte for byte as they were.
STYLE_LINK_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""


def _xrun(start, text, bold=False, italic=False, resolved=None):
    """One run entry as extraction writes it: offsets, text, its own bold and italic, `resolved` only where the
    value in force differs."""
    run = {"start": start, "end": start + len(text), "text": text, "bold": bold, "italic": italic}
    if resolved:
        run["resolved"] = resolved
    return run


def _span(start, end, bold=False, italic=False):
    return {"start": start, "end": end, "bold": bold, "italic": italic}


DECL_SPANS = {
    "a11": "Cel waarde", "pattern": ("Artikel", " kop"), "false": "Vet woord", "agree": "Kop woorden",
    "mark": "Merkteken", "style": "Stijlkop", "both": "Schuin vet", "control": "Vaste kop",
    "tc": ("Kop ", "erbij"), "tcmix": ("Romp ", "erbij", " los"),
}


@fixture("declared-spans.docx",
         "SUB-STEP 16.4 — the readers, declarations win: a short bold paragraph declared italic and not bold "
         "(register A11's shape), a declared bold pattern, a span declared false, a declaration that agrees; bold "
         "by the paragraph mark alone, by its style alone, bold and italic undeclared, the bold control; a "
         "tracked-change paragraph bold by its style throughout and one mixed in force. Ships its own "
         "declared-spans.notes.json")
def _declared_spans(path):
    """The page sub-step 16.4 is judged on, its shapes those of tests/test_declarations_win.py. Before it, the
    sub-heading test overrode a short bold paragraph's declaration and forced italic off where it fired, and the
    tracked-change bypass read a run's own bold; after it, a declaration is absolute and both read the value in
    force. The agreeing declaration, the bold control and the mixed tracked-change paragraph must not move."""
    s = DECL_SPANS
    b, bi, off = "<w:rPr><w:b/></w:rPr>", "<w:rPr><w:b/><w:i/></w:rPr>", '<w:rPr><w:b w:val="0"/></w:rPr>'
    head = '<w:pPr><w:pStyle w:val="BoldClause"/></w:pPr>'
    ins = ('<w:ins w:id="%d" w:author="A" w:date="2020-01-01T00:00:00Z">'
           '<w:r><w:t xml:space="preserve">%s</w:t></w:r></w:ins>')
    body = (
        p(r(s["a11"], b)) +
        p(r(s["pattern"][0], b), r(s["pattern"][1], b)) +
        p(r(s["false"], b)) +
        p(r(s["agree"], b)) +
        p(r(s["mark"]), ppr="<w:pPr><w:rPr><w:b/></w:rPr></w:pPr>") +
        p(r(s["style"]), ppr=head) +
        p(r(s["both"], bi)) +
        p(r(s["control"], b)) +
        p(r(s["tc"][0]), ins % (1, s["tc"][1]), ppr=head) +
        p(r(s["tcmix"][0]), ins % (2, s["tcmix"][1]), r(s["tcmix"][2], off), ppr=head)
    )
    docx(path, body, extra_parts={"word/_rels/document.xml.rels": STYLE_LINK_RELS})
    _write_notes(path, _declared_spans_notes())


def _declared_spans_notes():
    """As extraction wrote them on 2026-11-18, entry for entry, both trees - re-prove by running each tree's
    extract_paragraphs.py over the fixture and comparing, `en`, `en_runs` and `en_segments` set aside - with an
    operator's English and the declarations 16.4 is about. Nothing here re-checks it on every build."""
    s, on = DECL_SPANS, {"bold": True}
    plain = lambda idx, text, en, runs, **kw: dict({"idx": idx, "text": text, "runs": runs, "en": en,
                                                    "en_runs": None}, **kw)
    notes = [
        plain(0, s["a11"], "Cell value", [_xrun(0, s["a11"], bold=True)]),
        plain(1, "".join(s["pattern"]), "Article heading",
              [_xrun(0, s["pattern"][0], bold=True), _xrun(7, s["pattern"][1], bold=True)]),
        plain(2, s["false"], "Plain words", [_xrun(0, s["false"], bold=True)]),
        plain(3, s["agree"], "Heading words", [_xrun(0, s["agree"], bold=True)]),
        plain(4, s["mark"], "Mark only", [_xrun(0, s["mark"], bold=True, resolved={"bold": False})],
              p_bold=True, p_rpr_b="true"),
        plain(5, s["style"], "Style only", [_xrun(0, s["style"], resolved=on)], style="BoldClause"),
        plain(6, s["both"], "Bold slanted", [_xrun(0, s["both"], bold=True, italic=True)]),
        plain(7, s["control"], "Firm heading", [_xrun(0, s["control"], bold=True)]),
        plain(8, "".join(s["tc"]), "Head added",
              [_xrun(0, s["tc"][0], resolved=on), _xrun(4, s["tc"][1], resolved=on)],
              has_track_changes=True, style="BoldClause",
              tc_segments=[{"type": "regular", "text": s["tc"][0]}, {"type": "ins", "text": s["tc"][1]}]),
        plain(9, "".join(s["tcmix"]), "Body added loose",
              [_xrun(0, s["tcmix"][0], resolved=on), _xrun(5, s["tcmix"][1], resolved=on), _xrun(10, s["tcmix"][2])],
              has_track_changes=True, style="BoldClause",
              tc_segments=[{"type": "regular", "text": s["tcmix"][0]}, {"type": "ins", "text": s["tcmix"][1]},
                           {"type": "regular", "text": s["tcmix"][2]}]),
    ]
    notes[0]["en_runs"] = [_span(0, 10, italic=True)]                      # A11: declared italic, not bold
    notes[1]["en_runs"] = [_span(0, 7, bold=True), _span(7, 15)]           # a declared bold pattern
    notes[2]["en_runs"] = [_span(0, 11)]                                   # declared false
    notes[3]["en_runs"] = [_span(0, 13, bold=True)]                        # declared, agreeing
    # a tracked-change paragraph is declared per segment, or the delivered check cannot derive its readings
    notes[8]["en_segments"] = [{"type": "regular", "en": "Head "}, {"type": "ins", "en": "added"}]
    notes[9]["en_segments"] = [{"type": "regular", "en": "Body "}, {"type": "ins", "en": "added "},
                               {"type": "regular", "en": "loose"}]
    return notes


SPAN_STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles {W}>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="character" w:styleId="LinkLike"><w:name w:val="Link Like"/>
  <w:rPr><w:color w:val="0563C1"/><w:u w:val="single"/></w:rPr></w:style>
<w:style w:type="character" w:styleId="TermBold"><w:name w:val="Term Bold"/>
  <w:rPr><w:b/></w:rPr></w:style>
</w:styles>"""
SPAN_DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.invalid/" TargetMode="External"/>
</Relationships>"""
SPAN_TEXT = {
    "link": ("Zie de ", "bijlage"), "under": ("Begrip", " betekent dit"), "symbol": "Tekst in symbool",
    "within": ("Gewoon ", "verder"), "uniform": "Eenvormige tekst", "a17": ("De ", "Looptijd", " geldt"),
    "caps": ("Naam", " van de partij"),
}


@fixture("span-properties.docx",
         "SUB-STEP 16.5 — the other properties, per span: text inside a hyperlink sharing a character style and "
         "small capitals, a bold underlined term beside plain text, a symbol-font template (A5), a property mixed "
         "within one emphasis state and a uniform paragraph (the two controls), a bold character style on a term "
         "(A17's shape), and bold small capitals beside plain text (A18's spread). Ships its own "
         "span-properties.notes.json")
def _span_properties(path):
    """The page sub-step 16.5 is judged on, its shapes those of tests/test_per_span_properties.py. Before it, a
    paragraph whose text sits in a container found no template and lost its character style, and one template
    per paragraph spread the deviant run's underline, small capitals or symbol font over all the English; after
    it, the template is read from the container's runs and a property that follows emphasis is taken per
    declared span. The two controls must not move."""
    t = SPAN_TEXT
    link = '<w:rPr><w:rStyle w:val="LinkLike"/><w:smallCaps/></w:rPr>'
    body = (
        p('<w:hyperlink r:id="rId9">' + r(t["link"][0], link) + r(t["link"][1], link) + "</w:hyperlink>") +
        p(r(t["under"][0], '<w:rPr><w:b/><w:u w:val="single"/></w:rPr>'), r(t["under"][1])) +
        p(r(t["symbol"], '<w:rPr><w:rFonts w:ascii="Symbol" w:hAnsi="Symbol"/><w:sz w:val="20"/></w:rPr>')) +
        p(r(t["within"][0], '<w:rPr><w:highlight w:val="yellow"/></w:rPr>'), r(t["within"][1])) +
        p(r(t["uniform"], '<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:sz w:val="22"/></w:rPr>')) +
        p(r(t["a17"][0]), r(t["a17"][1], '<w:rPr><w:rStyle w:val="TermBold"/></w:rPr>'), r(t["a17"][2])) +
        p(r(t["caps"][0], "<w:rPr><w:b/><w:smallCaps/></w:rPr>"), r(t["caps"][1]))
    )
    docx(path, body, extra_parts={"word/_rels/document.xml.rels": SPAN_DOC_RELS}, styles=SPAN_STYLES)
    _write_notes(path, _span_properties_notes())


def _span_properties_notes():
    """As extraction wrote them on 2026-11-18, entry for entry, both trees (re-proved as for declared-spans),
    with an operator's English and the declarations 16.5 matches by emphasis."""
    t = SPAN_TEXT
    e = lambda idx, text, en, runs, en_runs=None: {"idx": idx, "text": text, "runs": runs, "en": en,
                                                    "en_runs": en_runs}
    under = _xrun(0, t["under"][0], bold=True)
    under["underline"] = True
    sym, uni = _xrun(0, t["symbol"]), _xrun(0, t["uniform"])
    sym.update(font="Symbol", sz="20")
    uni.update(font="Arial", sz="22")
    return [
        e(0, "".join(t["link"]), "See the schedule", [_xrun(0, t["link"][0]), _xrun(7, t["link"][1])]),
        e(1, "".join(t["under"]), "Term means this", [under, _xrun(6, t["under"][1])],
          [_span(0, 4, bold=True), _span(4, 15)]),
        e(2, t["symbol"], "Text in symbol", [sym]),
        e(3, "".join(t["within"]), "Plain further", [_xrun(0, t["within"][0]), _xrun(7, t["within"][1])]),
        e(4, t["uniform"], "Uniform wording", [uni]),
        e(5, "".join(t["a17"]), "The Term applies",
          [_xrun(0, t["a17"][0]), _xrun(3, t["a17"][1], resolved={"bold": True}), _xrun(11, t["a17"][2])],
          [_span(0, 4), _span(4, 8, bold=True), _span(8, 16)]),
        e(6, "".join(t["caps"]), "Name of the party", [_xrun(0, t["caps"][0], bold=True), _xrun(4, t["caps"][1])],
          [_span(0, 4, bold=True), _span(4, 17)]),
    ]


@fixture("lexicon-choice.docx",
         "STEP 10's SUB-STEP 3b — five strings a LEXICON in the skill presents as correct and a "
         "mandatory rewrite used to overwrite (Annex twice, a sub-lexicon heading, the "
         "reference's own term, a benchmark name SPLIT ACROSS TWO RUNS, a lexicon-listed "
         "name containing Annex), beside two rewrites no lexicon sanctions that must STILL "
         "fire. Ships its own lexicon-choice.notes.json")
def _lexicon_choice(path):
    """The page step 10's sub-step 3b is judged on, and why the rows are shaped the way they are.

    EVERY ROW BEGINS WITH ITS OWN LABEL, and that is load-bearing twice. It lets a reader of
    the render see which rows must differ between the arms and which must not. And it keeps
    every row out of the page-break pass, which fires on a paragraph that STARTS with
    Annex or Schedule: a heading here would gain a page break in the working arm and not in
    the source, and the source-to-new page count would move for B7's reason rather than this
    sub-step's.

    THE NOTES ARE MODELLED AS THE OTHER NOTES-BEARING FIXTURES ARE: `text` must equal the
    document's own paragraph text, which `_write_notes` asserts, so `text` == `en` here and
    the detector will say "source wording" rather than "declared". What that costs is the
    realism of the reason; what it keeps is the only thing the page shows -- whether the
    string survived. The "declared" reason is exercised by tests/test_lexicon_choice.py,
    which builds its own notes with a distinct `text`.
    """
    rows = [
        ["KEPT — The milestones are set out in Annex 1 and Annex 2."],
        ["KEPT — BANKING TRANSPARENCY"],
        ["KEPT — The registration and publicity formalities are complete."],
        # THE SPLIT: the name spans two runs, so only a paragraph-wide reading sees it.
        ["KEPT — Interest accrues at the Secured Overnight ",
         "Financing Rate plus the margin."],
        ["KEPT — The Credit Support Annex governs the collateral."],
        ["CONTROL — The Financing Agreement is signed today."],
        ["CONTROL — Each credit line remains available."],
    ]
    docx(path, "".join(p(*[r(frag) for frag in frags]) for frags in rows))

    notes = []
    for idx, frags in enumerate(rows):
        text = "".join(frags)
        runs, pos = [], 0
        for frag in frags:
            runs.append({"start": pos, "end": pos + len(frag), "text": frag,
                         "bold": False, "italic": False})
            pos += len(frag)
        notes.append({"idx": idx, "text": text, "en": text, "style": "Normal",
                      "runs": runs, "en_runs": None})
    _write_notes(path, notes)


@fixture("schedule-breaks.docx",
         "SUB-STEP 10.4 — three schedule headings, each labelling what its SOURCE does: "
         "one the source runs on under the body text, one the source starts with a page "
         "break at the head of the heading, and a control that carries its own "
         "pageBreakBefore. Ships its own schedule-breaks.notes.json")
def _schedule_breaks(path):
    """The page B7 is judged on: the old pass IMPOSED a break on the first heading and
    DOUBLED the one the source made on the second, and the new one does neither.

    TWO OF THE THREE PAGE-START SHAPES THE CORPUS MEASURED ARE HERE, AND THE THIRD IS NOT,
    DELIBERATELY. The corpus's third shape is a break carried by the heading's STYLE, and
    this builder's styles part is SHARED by every fixture -- adding a page-break style to it
    would change the bytes of every fixture here, and tests/test_no_delivered_byte_moves.py
    depends on those bytes. It is the one shape whose old behaviour did not move a page
    anyway (the direct break was redundant), and it is proved in bytes by
    tests/test_pass_conditions.py arm 5.

    The notes carry `en` equal to `text`, as the other notes-bearing fixtures do, so the
    drift gate agrees with the document on both arms: the page-break pass changes no text.
    """
    rows = [
        (r("SCHEDULE-BREAKS FIXTURE. Every schedule heading below says what its source does."),
         ""),
        (r("Body text of the agreement, on the first page."), ""),
        (r("SCHEDULE 1 - the source runs this heading on, under the body text"), ""),
        (r("Text of schedule one, which the source keeps on the first page."), ""),
        ('<w:r><w:br w:type="page"/><w:t xml:space="preserve">SCHEDULE 2 - the source '
         'starts this page with a break at the head of the heading</w:t></w:r>', ""),
        (r("Text of schedule two."), ""),
        (r("ANNEX A - control: the source gives this heading its own page break"),
         "<w:pPr><w:pageBreakBefore/></w:pPr>"),
        (r("Text of annex A."), ""),
    ]
    docx(path, "".join(p(run, ppr=ppr) for run, ppr in rows))

    texts = ["SCHEDULE-BREAKS FIXTURE. Every schedule heading below says what its source does.",
             "Body text of the agreement, on the first page.",
             "SCHEDULE 1 - the source runs this heading on, under the body text",
             "Text of schedule one, which the source keeps on the first page.",
             "SCHEDULE 2 - the source starts this page with a break at the head of the heading",
             "Text of schedule two.",
             "ANNEX A - control: the source gives this heading its own page break",
             "Text of annex A."]
    notes = [{"idx": i, "text": t, "en": t, "style": "Normal",
              "runs": [{"start": 0, "end": len(t), "text": t, "bold": False,
                        "italic": False}],
              "en_runs": None} for i, t in enumerate(texts)]
    _write_notes(path, notes)


@fixture("noop-wrappers.docx",
         "STEP 11's SUB-STEP 4a — register B10: empty tracked insertions holding a tab, a line "
         "break and Word's _GoBack bookmark, which strip_noop used to remove with everything "
         "inside them and now keeps whole, beside two controls it still removes. Ships its "
         "own noop-wrappers.notes.json")
def _noop_wrappers(path):
    """The page B10 is judged on. Its register row is about comment anchors, which a printed
    page does not show, so the page carries what the guard ALSO keeps and a reader CAN see: a
    tab and a line break inside an empty insertion. The old arm glues "Name" to "Value" and
    "Line one" to "Line two"; the new one keeps the tab and the break. The bookmark row reads
    the same on both arms -- a bookmark is not painted -- and is proved in bytes by
    tests/test_strip_noop_guard.py arm 2, as the anchors are.

    THE CONTROLS MUST READ THE SAME ON BOTH ARMS: an empty insertion holding only an empty run
    is removed by both, and a no-op pair collapses on both. EVERY ROW BEGINS WITH ITS OWN
    LABEL, so none starts with Annex or Schedule and the page-break pass stays out of it.

    The notes carry `en` equal to `text`, as the other notes-bearing fixtures do, so the drift
    gate agrees with the document on both arms: strip_noop changes no w:t text.
    """
    def ins(inner, i):
        return f'<w:ins w:id="{i}" w:author="A" w:date="2020-01-01T00:00:00Z">{inner}</w:ins>'

    def dele(inner, i):
        return f'<w:del w:id="{i}" w:author="A" w:date="2020-01-01T00:00:00Z">{inner}</w:del>'

    rows = [
        [r("NOOP-WRAPPERS FIXTURE. Each row says what its empty tracked insertion holds.")],
        [r("TAB KEPT — Name"), ins("<w:r><w:tab/></w:r>", 1), r("Value")],
        [r("BREAK KEPT — Line one"), ins("<w:r><w:br/></w:r>", 2), r("Line two")],
        [r("BOOKMARK KEPT — the insertion holds the _GoBack bookmark and no text"),
         ins('<w:bookmarkStart w:id="0" w:name="_GoBack"/><w:bookmarkEnd w:id="0"/>', 3)],
        [r("CONTROL — an empty insertion holding only an empty run, removed on both arms"),
         ins("<w:r><w:t></w:t></w:r>", 4)],
        [r("CONTROL — a no-op pair, collapsed on both arms: "),
         dele('<w:r><w:delText xml:space="preserve">solar energy</w:delText></w:r>', 5),
         ins(r("solar energy"), 6)],
    ]
    docx(path, "".join(p(*parts) for parts in rows))

    texts = ["NOOP-WRAPPERS FIXTURE. Each row says what its empty tracked insertion holds.",
             "TAB KEPT — NameValue",
             "BREAK KEPT — Line oneLine two",
             "BOOKMARK KEPT — the insertion holds the _GoBack bookmark and no text",
             "CONTROL — an empty insertion holding only an empty run, removed on both arms",
             "CONTROL — a no-op pair, collapsed on both arms: solar energy"]
    notes = [{"idx": i, "text": t, "en": t, "style": "Normal",
              "runs": [{"start": 0, "end": len(t), "text": t, "bold": False,
                        "italic": False}],
              "en_runs": None} for i, t in enumerate(texts)]
    _write_notes(path, notes)


@fixture("tracked-changes.docx",
         "an insertion, a deletion, and a deletion whose text is in the source language — "
         "the document must read correctly both when accepted and when rejected")
def _tracked(path):
    body = (
        p(r("The term is "),
          '<w:ins w:id="1" w:author="A" w:date="2020-01-01T00:00:00Z">'
          '<w:r><w:t xml:space="preserve">five</w:t></w:r></w:ins>',
          '<w:del w:id="2" w:author="A" w:date="2020-01-01T00:00:00Z">'
          '<w:r><w:delText xml:space="preserve">three</w:delText></w:r></w:del>',
          r(" years.")) +
        p(r("De overeenkomst "),
          '<w:del w:id="3" w:author="B" w:date="2020-01-01T00:00:00Z">'
          '<w:r><w:delText xml:space="preserve">eindigt van rechtswege</w:delText>'
          '</w:r></w:del>',
          r(" on the final date."))
    )
    docx(path, body)


# REGISTER F1, phase 5 step 4: words one author INSERTED and another struck in part. The shape is ONE <w:ins> holding
# kept runs AND a nested <w:del> by someone else - Word's own way of writing a partial deletion inside an insertion.
# Each paragraph is a list of pieces: ("r", key) plain text, ("ins", key) / ("del", key, author) a top-level change,
# ("nest", [...]) one insertion by A holding ("k", key) kept words and ("d", key, author) struck ones. The same shape
# is written twice, in Dutch (translated INTO English) and in English (translated INTO Dutch), so each text is the
# other's translation. All of it invented. Paragraph 5 is a CONTROL: an insertion holding nothing but the deletion,
# which the tidy-up removes whole as before; paragraph 6 a CONTROL with no nesting at all.
NESTED_SHAPE = [
    [("r", "p0")],
    [("r", "p1a"), ("nest", [("k", "p1b"), ("d", "p1c", "B"), ("k", "p1d")]), ("r", "p1e")],
    [("r", "p2a"), ("nest", [("k", "p2b"), ("d", "p2c", "B")]), ("r", "p2d")],
    [("del", "p3a", "A"), ("ins", "p3b"), ("r", "p3c"), ("nest", [("d", "p3d", "C"), ("k", "p3e")])],
    [("r", "p4a"), ("nest", [("k", "p4b"), ("d", "p4c", "B"), ("k", "p4d"), ("d", "p4e", "C")]), ("r", "p4f")],
    [("r", "p5a"), ("nest", [("d", "p5b", "B")]), ("r", "p5c")],
    [("r", "p6a"), ("del", "p6b", "A"), ("ins", "p6c"), ("r", "p6d")],
    [("cell", [("r", "p7a"), ("nest", [("k", "p7b"), ("d", "p7c", "B")]), ("r", "p7d")])],
]
NESTED_NL = {
    "p0": "Deze overeenkomst wordt gesloten tussen de verhuurder en de huurder.",
    "p1a": "De verhuurder ", "p1b": "onderhoudt het dak ", "p1c": "en de goten van het gebouw ",
    "p1d": "op eigen kosten", "p1e": " tot het einde van de huur.",
    "p2a": "De huurder geeft de sleutels terug ", "p2b": "op de laatste dag", "p2c": " van de maand van opzegging",
    "p2d": ".",
    "p3a": "drie ", "p3b": "vier ", "p3c": "weken voor het einde geeft de huurder bericht ",
    "p3d": "per aangetekende brief ", "p3e": "aan de verhuurder.",
    "p4a": "Partijen ", "p4b": "overleggen elk jaar ", "p4c": "in de maand januari ", "p4d": "over de huurprijs",
    "p4e": " en de servicekosten", "p4f": ".",
    "p5a": "De huurder ", "p5b": "mag huisdieren houden en ", "p5c": "betaalt de energiekosten.",
    "p6a": "De opzegtermijn bedraagt ", "p6b": "dertig ", "p6c": "zestig ", "p6d": "dagen.",
    "p7a": "Getekend door ", "p7b": "de verhuurder", "p7c": " en zijn echtgenote", "p7d": ".",
}
NESTED_EN = {
    "p0": "This agreement is made between the landlord and the tenant.",
    "p1a": "The landlord ", "p1b": "maintains the roof ", "p1c": "and the gutters of the building ",
    "p1d": "at its own cost", "p1e": " until the end of the lease.",
    "p2a": "The tenant returns the keys ", "p2b": "on the last day", "p2c": " of the month of notice", "p2d": ".",
    "p3a": "three ", "p3b": "four ", "p3c": "weeks before the end the tenant gives notice ",
    "p3d": "by registered letter ", "p3e": "to the landlord.",
    "p4a": "The parties ", "p4b": "consult each year ", "p4c": "in the month of January ", "p4d": "on the rent",
    "p4e": " and the service charges", "p4f": ".",
    "p5a": "The tenant ", "p5b": "may keep pets and ", "p5c": "pays the energy costs.",
    "p6a": "The notice period is ", "p6b": "thirty ", "p6c": "sixty ", "p6d": "days.",
    "p7a": "Signed by ", "p7b": "the landlord", "p7c": " and his spouse", "p7d": ".",
}


def nested_body(words):
    """The document body of NESTED_SHAPE in one language; ids numbered in document order, so the bytes are fixed."""
    n = [0]

    def who(a):
        n[0] += 1
        return f'w:id="{n[0]}" w:author="{a}" w:date="2020-01-0{"ABC".index(a) + 1}T00:00:00Z"'

    def dele(key, a):
        return f'<w:del {who(a)}><w:r><w:delText xml:space="preserve">{words[key]}</w:delText></w:r></w:del>'

    def piece(x):
        if x[0] == "r":
            return r(words[x[1]])
        if x[0] == "ins":
            return f'<w:ins {who("A")}>{r(words[x[1]])}</w:ins>'
        if x[0] == "del":
            return dele(x[1], x[2])
        inner = "".join(r(words[k[1]]) if k[0] == "k" else dele(k[1], k[2]) for k in x[1])
        return f'<w:ins {who("A")}>{inner}</w:ins>'

    out = []
    for para in NESTED_SHAPE:
        if para[0][0] == "cell":
            out.append('<w:tbl><w:tblPr/><w:tblGrid><w:gridCol w:w="4000"/></w:tblGrid><w:tr><w:tc>'
                       + p(*map(piece, para[0][1])) + "</w:tc></w:tr></w:tbl>")
        else:
            out.append(p(*map(piece, para)))
    return "".join(out)


@fixture("nested-deletion-nl.docx",
         "register F1: Dutch words one author inserted and another struck in part - one insertion holding kept "
         "runs and another author's deletion - translated INTO English; with two controls")
def _nested_nl(path):
    docx(path, nested_body(NESTED_NL))


@fixture("nested-deletion-en.docx",
         "register F1: the same shape in English, translated INTO Dutch - the struck words must not stay English")
def _nested_en(path):
    docx(path, nested_body(NESTED_EN))


@fixture("table-nested.docx",
         "a signature block inside a table — paragraphs that extraction and apply must "
         "BOTH recurse into, or they ship untranslated")
def _table(path):
    cell = ('<w:tc><w:tcPr><w:tcW w:w="4500" w:type="dxa"/></w:tcPr>{}</w:tc>')
    body = (
        p(r("Signed for and on behalf of the parties:")) +
        '<w:tbl><w:tblPr><w:tblW w:w="9000" w:type="dxa"/></w:tblPr><w:tr>' +
        cell.format(p(r("For the Supplier"))) +
        cell.format(p(r("For the Customer"))) +
        '</w:tr><w:tr>' +
        cell.format(p(r("Name: ____________"))) +
        cell.format(p(r("Name: ____________"))) +
        '</w:tr></w:tbl>'
    )
    docx(path, body)


@fixture("definitions.docx",
         "a definitions block whose source-language alphabetical order is NOT English "
         "alphabetical order — and properties must be matched BY TERM, never by index, "
         "because skill Step 7 permutes the block")
def _definitions(path):
    body = (
        p(r("1. Definitions")) +
        p(r('"Overeenkomst" means the agreement between the parties.')) +
        p(r('"Aanvangsdatum" means the date on which the term begins.')) +
        p(r('"Zekerheid" means any security given under this agreement.')) +
        p(r('"Betaling" means a payment due under clause 4.'))
    )
    docx(path, body)


@fixture("headers-footers.docx",
         "a header and a footer carrying translatable text — the auxiliary parts whose "
         "English is produced perfectly and whose POINTER is what gets destroyed")
def _hf(path):
    hdr = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           f'<w:hdr {W}>{p(r("Vertrouwelijk — conceptversie"))}</w:hdr>')
    ftr = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           f'<w:ftr {W}>{p(r("Pagina 1 van 1"))}</w:ftr>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId10" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/header" Target="header1.xml"/>'
            '<Relationship Id="rId11" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/footer" Target="footer1.xml"/></Relationships>')
    body = p(r("The body text of the instrument."))
    ct = ('<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>\n'
          '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>\n')
    docx(path, body, {"word/header1.xml": hdr, "word/footer1.xml": ftr,
                      "word/_rels/document.xml.rels": rels}, ct)


@fixture("empty.docx", "a valid document with no paragraphs at all — the degenerate input")
def _empty(path):
    docx(path, "")


# ---------------------------------------------------------------------------
# Branch 6, FOURTH SLICE — C17 and C16. Whitespace at a segment boundary.
#
# WHY THESE ARE SYNTHETIC WHEN THE CORPUS DOES CARRY C17. Measured 2026-09-02 over all 13
# frozen intermediates: C17 fires exactly THREE times (D02 idx 31 and 170, D07 idx 59) and in
# every one of the three the whitespace-only segment is the LAST segment of its paragraph --
# so nothing follows it to be glued to, and the damage is a lost TRAILING space, which no page
# can show. The register's visible damage is the D08 MID-PARAGRAPH shape, and D08 does not
# carry it: that row's sentence is conditional (*"mirroring them WOULD HAVE rendered"*) and
# that operator did not mirror.
#
# So the corpus proves the mechanism FIRES and cannot prove the glue is PREVENTED. This is the
# third distinct route to the same remedy: the contents shapes because the corpus does not
# CONTAIN the shape, F16 because it CANNOT, and this because it contains the mechanism but not
# the damage.
# ---------------------------------------------------------------------------
@fixture("whitespace-arms.docx",
         "a whitespace-only en_segment mid-paragraph, which apply CLEARS -- gluing two "
         "sentences -- beside the explicitly-empty segment that must go on clearing, and a "
         "source run whose DOUBLE trailing space apply restores over the operator's text. "
         "C17 and C16, with their negative controls. Ships its own whitespace-arms.notes.json")
def _whitespace_arms(path):
    """Three rows that must change, one that must not, each labelled on the page.

    THE LABELS ARE NOT DECORATION. Shown sub-step 6.3's render, Wouter read two deliberately-flat
    lines as damage -- a fair reading, because nothing on the page said they were refusals. A
    reviewer should not need the author standing beside the picture. Labels are ordinary
    paragraphs with `en == text`, so apply's skip-same-text branch leaves them alone and they
    render identically in every arm.

    EVERY SEGMENT USES `w:t`, NEVER `w:delText`, AND THAT IS DELIBERATE: `_write_notes` proves
    `text` against the document by walking `w:t`, so a `w:del` row would make the fixture's own
    self-check disagree with the fixture. The mechanism under test is the same either way --
    `distribute_text_across_elements` is reached from both.
    """
    def ins(t):
        return ('<w:ins w:id="1" w:author="A" w:date="2020-01-01T00:00:00Z">'
                f'<w:r><w:t xml:space="preserve">{t}</w:t></w:r></w:ins>')

    heading = "Whitespace at a segment boundary"
    L1 = ("ARM 1 - C17. The two below MUST read as two sentences with a space between "
          "them. Glued together is the defect:")
    L2 = ("NEGATIVE CONTROL. The line below MUST look the same in both arms - an "
          "explicitly empty segment goes on being cleared:")
    L3 = ("ARM 2 - C16. The FIRST line below MUST begin with ONE leading space, not two. "
          "The SECOND MUST look identical in both arms - a single source space is still "
          "restored, and that repair must survive the fix:")

    # (label, [(segment type, source text, declared en)]) -- the XML and the notes are both
    # generated from this, so `text` is not hand-typed anywhere and cannot disagree.
    rows = [
        # C17, seam NOTHING DOWNSTREAM REPAIRS. post_process.fix_spacing has seven seam rules
        # and `'.' + lower` is not one of them, so this glue reaches the page.
        [("regular", "The services end.", "The services end."),
         ("ins", " ", " "),
         ("regular", "the notice period applies.", "the notice period applies.")],
        # C17, THE REGISTER'S OWN SHAPE, and it is here to be honest about the row rather than
        # to flatter it: `'.' + upper` IS a fix_spacing rule, so this seam would have been
        # repaired downstream by accident. A defect that depends on a later step to mask it is
        # still a defect -- C15 records what that repair costs when it fires -- but the row's
        # own example is the weaker of the two and the fixture says so.
        [("regular", "The obligations of the providers.", "The obligations of the providers."),
         ("ins", " ", " "),
         ("regular", "The Company shall pay the fee.", "The Company shall pay the fee.")],
        # THE NEGATIVE, AND WITHOUT IT THE FIX IS JUST A DISABLED BRANCH. `"en": ""` is the
        # documented coalesce-to-first-segment device -- 04-translate.md Option B states the
        # contract in terms: `"en": ""` CLEARS, no `en` key PRESERVES. It says nothing about
        # whitespace, which is the undocumented third case the code folds into "clear".
        [("regular", "Clause ", "Clause 12"),
         ("ins", "twelve", ""),
         ("regular", " applies.", " applies.")],
        # C16, AND ITS SHAPE IS NARROWER THAN THE PLAN ASSUMED -- measured, first run.
        #
        # The restoration guard tests THE SEGMENT'S OWN slice edge (`not
        # slice_text.startswith((' ', '\t'))`), never its NEIGHBOUR's. So restoration cannot
        # be provoked at a boundary where the operator authored the space on the other side --
        # and if they authored it on NEITHER side the declared segments concatenate glued, and
        # `validate_segment_shapes` blocks the run before apply is reached. That gate is RIGHT:
        # the first version of this fixture declared `"The fee is payable" | "within thirty
        # days."` and was correctly refused.
        #
        # WHAT IS LEFT IS THE PARAGRAPH'S LEADING EDGE, where there is no neighbour to glue
        # to and nothing for the shape gate to see. That is the shape the fix addresses, and
        # the residue is DECLARED rather than hidden: a double space arising ACROSS two
        # segments -- authored space on one side, restored space on the other -- is a
        # different shape, is not fixed here, and cannot be, because the per-segment call has
        # no view of its neighbour.
        [("regular", "  The fee is payable ", "The fee is payable "),
         ("ins", "within thirty days.", "within thirty days.")],
        # THE C16 NEGATIVE, and it is the half that proves the fix is not just a deletion.
        # A source edge carrying ONE space must go on being restored: that is the rev42 repair
        # the comment at apply's `:436-457` documents, and "restore at most one character"
        # must leave it exactly as it was.
        [("regular", " The term is ", "The term is "),
         ("ins", "twelve months.", "twelve months.")],
    ]

    parts = [p(r(heading)), p(r(L1))]
    for i, row in enumerate(rows):
        if i == 2:
            parts.append(p(r(L2)))
        if i == 3:
            parts.append(p(r(L3)))
        parts.append(p(*[r(src) if kind == "regular" else ins(src)
                         for kind, src, _ in row]))
    docx(path, "".join(parts))

    # PARAGRAPH INDICES, WHICH THE SUITE ASSERTS RATHER THAN A COUNT: 0 heading, 1 label,
    # 2-3 the C17 rows, 4 label, 5 the C17 negative, 6 label, 7 the C16 row, 8 the C16
    # negative.
    notes = [_note(0, heading, heading, [(0, len(heading))])]
    for lab in (L1,):
        notes.append(_note(len(notes), lab, lab, [(0, len(lab))]))
    for i, row in enumerate(rows):
        if i == 2:
            notes.append(_note(len(notes), L2, L2, [(0, len(L2))]))
        if i == 3:
            notes.append(_note(len(notes), L3, L3, [(0, len(L3))]))
        text = "".join(src for _, src, _ in row)
        en = "".join(en_ for _, _, en_ in row)
        n = _note(len(notes), text, en, [(0, len(text))])
        # `en_segments` is what puts apply on the segment-aware path; `has_track_changes` only
        # gates the TC-only pre-apply validators, and it is set so they RUN rather than being
        # quietly skipped on a fixture built to exercise that path.
        n["en_segments"] = [{"type": kind, "en": en_} for kind, _, en_ in row]
        n["has_track_changes"] = True
        notes.append(n)
    _write_notes(path, notes)


# ---------------------------------------------------------------------------
# Branch 6, FOURTH SLICE — F16. AND THIS ONE THE CORPUS CANNOT CARRY AT ALL.
#
# Measured 2026-09-02: ZERO instances across all 13 frozen intermediates, and the zero is
# PROVED rather than believed -- 729 entries carry `en_runs`, the keys are exactly
# start/end/bold/italic, the last run's `end` lands on `len(en)` 729 times out of 729 and on
# `len(text)` 0 times, a planted needle fired and a conforming input stayed quiet.
#
# THE REASON IS §5.4 RULE 2 VERBATIM. The frozen intermediates are the POST-COMPLIANCE
# artefact and `validate_en_runs.py` is a PRE-APPLY gate, so a run whose offsets pointed past
# the end of `en` could never have produced a frozen intermediate at all. The evidence base is
# clean BECAUSE the gate worked, and F16 describes what happens to an operator mid-run, which
# no post-run artefact records. A zero read as "already fixed" would be the whole defect.
#
# SEPARATE FROM whitespace-arms.docx BECAUSE A FIRING GUARD ABORTS APPLY FOR THE WHOLE
# DOCUMENT. Putting this row in that file would take the other three arms' render down with it,
# and a fixture that cannot be rendered is not a fixture anyone looks at.
# ---------------------------------------------------------------------------
@fixture("en-runs-offsets.docx",
         "a definitions paragraph whose en_runs offsets were authored against the LONGER "
         "`en` from before skill Step 4c -- so the last span's `end` points past the end of the string apply "
         "actually slices. Python clamps silently, so the emphasis lands on the wrong words "
         "and nothing reports it. Ships its own en-runs-offsets.notes.json")
def _en_runs_offsets(path):
    """The one shape the corpus is structurally incapable of holding.

    THE DAMAGE IS MIS-SLICING, NOT TRUNCATION, and that distinction is why the offsets are
    built by arithmetic here rather than typed. A span that merely overshoots the END is
    harmless -- `en[x:huge]` clamps to `en[x:]` and the tail still comes out right. The damage
    needs the marker to sit in the MIDDLE, so every span after it is shifted by the length the
    edit removed and slices characters that belong to its neighbour.
    """
    # skill Step 4c's dead field marker, verbatim from the step document's own example.
    marker = "Error: Reference source not found"
    term = '"Delivery Date"'
    mid = " means the date set out in Clause "
    tail = ", as adjusted."

    # The SOURCE still carries the broken field, which is what skill Step 4c tells the operator to
    # scan `text` for. Invented, and deliberately not any real language's legal phrasing.
    text = f'{term} betekent de datum genoemd in artikel {marker}{tail}'
    # What the operator authored BEFORE skill Step 4c, and what the offsets were measured against.
    en_pre = f"{term}{mid}{marker}{tail}"
    # What skill Step 4c leaves behind: the marker replaced, `text` untouched, `en_runs` NOT re-derived.
    en_post = f"{term}{mid}8.1{tail}"

    # Authored against `en_pre`: bold term, plain lead-in, bold clause reference, plain tail.
    # A plausible authoring choice, and the third span is the one that goes out of range.
    a = len(term)
    b = a + len(mid)
    c = b + len(marker)
    en_runs = [
        {"start": 0, "end": a, "bold": True, "italic": False},
        {"start": a, "end": b, "bold": False, "italic": False},
        {"start": b, "end": c, "bold": True, "italic": False},
        {"start": c, "end": len(en_pre), "bold": False, "italic": False},
    ]
    assert en_runs[-1]["end"] > len(en_post), (
        "the fixture must be OUT OF RANGE against the post-edit `en`, or it tests nothing")
    assert en_runs[2]["start"] < len(en_post), (
        "span 3 must START in range, or the damage is a harmless clamp at the tail rather "
        "than the mis-slicing this fixture is for")

    # THE SAME SPANS, RE-DERIVED AGAINST THE POST-EDIT STRING -- the control the F16 arm is
    # useless without, because a guard that raises on every paragraph satisfies "it refused
    # the bad input" perfectly. It ships HERE rather than being reconstructed in the suite so
    # the arithmetic lives in one place: a second copy in the test would be free to drift
    # from the fixture it claims to be a corrected version of. Apply ignores the extra key.
    c_ok = b + len("8.1")
    en_runs_ok = [
        {"start": 0, "end": a, "bold": True, "italic": False},
        {"start": a, "end": b, "bold": False, "italic": False},
        {"start": b, "end": c_ok, "bold": True, "italic": False},
        {"start": c_ok, "end": len(en_post), "bold": False, "italic": False},
    ]
    assert en_runs_ok[-1]["end"] == len(en_post), "the control must be exactly in range"
    assert [s["end"] - s["start"] for s in en_runs_ok] == [
        len(term), len(mid), len("8.1"), len(tail)], (
        "the control's spans must tile `en_post` as the operator meant them to")

    heading = "1. Definitions"
    docx(path, p(r(heading)) + p(r(text)))
    notes = [_note(0, heading, heading, [(0, len(heading))])]
    n = _note(1, text, en_post, [(0, len(text))])
    n["en_runs"] = en_runs
    n["en_runs_conforming"] = en_runs_ok
    notes.append(n)
    _write_notes(path, notes)


# ---------------------------------------------------------------------------
# Step 8 — extraction completeness. C28, C12 and M1.
#
# WHY THIS FIXTURE EXISTS AT ALL, when the corpus has eleven real documents. The check it
# feeds compares the ORIGINAL document against what skill Step 2 captured, and the corpus proves
# the BODY arm is already complete — measured over every reachable frozen intermediate,
# zero paragraphs uncaptured. A suite of only-passing cases produces tests that pass
# because nothing is being tested, so the failing inputs have to be built.
#
# AND ONE SHAPE THE CORPUS CANNOT REACH AT ALL, which is what makes this a fixture rather
# than a corpus arm: NOT ONE FIXTURE IN THIS DIRECTORY CONTAINED A `<w:br/>` before this
# one, and neither does anything else that is tested. extract_paragraphs.py walks a
# paragraph in document order emitting `\n` at every PLAIN break and nothing at a PAGE
# break — a contract stated in a comment and asserted by nothing. The first version of the
# completeness check collected `w:t` and nothing else, and reported four paragraphs lost on
# real documents that were not lost: it had reproduced its own reader as a finding. This
# fixture is what stops that returning, and the page-break paragraph is its negative
# control — a rule that emits a newline everywhere would pass the first case and fail this.
# ---------------------------------------------------------------------------
@fixture("extraction-completeness.docx",
         "the shapes the extraction-completeness check must agree with extract_paragraphs "
         "about: a PLAIN w:br (which emits a newline), a PAGE break (which must not), a run "
         "holding two w:t children round a tab, a table-nested paragraph and an sdt — plus "
         "a footnote and a header, which are aux text no body capture can account for")
def _extraction_completeness(path):
    # A run whose children are [t, tab, t]. Register C28 names this class from the skill's
    # own documentation: reading only the first w:t "affected 45 paragraphs and 1,547
    # characters" in one tested document. Invented wording, per CLAUDE.md 5.6.
    two_t = ('<w:r><w:t xml:space="preserve">Clause 4.2</w:t><w:tab/>'
             '<w:t xml:space="preserve">Payment milestones and consents.</w:t></w:r>')
    # THE READER CONTRACT AND ITS NEGATIVE CONTROL, adjacent on purpose so a reader that
    # treats the two breaks alike fails one of them whichever way it is wrong.
    plain_br = ('<w:r><w:t xml:space="preserve">First address line</w:t><w:br/>'
                '<w:t xml:space="preserve">Second address line</w:t></w:r>')
    page_br = ('<w:r><w:t xml:space="preserve">End of part one.</w:t>'
               '<w:br w:type="page"/>'
               '<w:t xml:space="preserve">Part two begins here.</w:t></w:r>')
    table = ('<w:tbl><w:tr><w:tc>' + p(r("Signature block, first party.")) +
             '</w:tc><w:tc>' + p(r("Signature block, second party.")) +
             '</w:tc></w:tr></w:tbl>')
    contained = p('<w:sdt><w:sdtPr><w:id w:val="801"/></w:sdtPr><w:sdtContent>'
                  + r("A term held inside a content control.") +
                  '</w:sdtContent></w:sdt>')
    footnotes = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                 f'<w:footnotes {W}><w:footnote w:id="1">'
                 f'{p(r("Subject to the qualification in the recitals."))}'
                 f'</w:footnote></w:footnotes>')
    header = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
              f'<w:hdr {W}>{p(r("Draft for discussion purposes only"))}</w:hdr>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
            'relationships">'
            '<Relationship Id="rId20" Type="http://schemas.openxmlformats.org/'
            'officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/>'
            '<Relationship Id="rId21" Type="http://schemas.openxmlformats.org/'
            'officeDocument/2006/relationships/header" Target="header1.xml"/>'
            '</Relationships>')
    ct = ('<Override PartName="/word/footnotes.xml" ContentType="application/vnd.'
          'openxmlformats-officedocument.wordprocessingml.footnotes+xml"/>\n'
          '<Override PartName="/word/header1.xml" ContentType="application/vnd.'
          'openxmlformats-officedocument.wordprocessingml.header+xml"/>\n')
    body = (p(r("The parties agree as set out below.")) +
            p(two_t) + p(plain_br) + p(page_br) + table + contained +
            p(r("This clause carries the footnote."),
              '<w:r><w:footnoteReference w:id="1"/></w:r>'))
    docx(path, body, {"word/footnotes.xml": footnotes,
                      "word/header1.xml": header,
                      "word/_rels/document.xml.rels": rels}, ct)


# ---------------------------------------------------------------------------
# Step 11's sub-step 2b — J1's U+200B scaffolding, so the pre-repack scrub has a PAGE. No
# fixture carried one (measured: 0 in every fixture member and every notes file), so section
# 5.2's rendered diff had nothing to render. Invented wording, per CLAUDE.md 5.6; the source
# is Italian so the remnant block runs, and the English is clean so it stays quiet.
# ---------------------------------------------------------------------------
ZW = "​"
ZWSP_SHAPES = [
    ("Il presente contratto è stipulato tra le parti per la fornitura della turbina.",
     "This agreement is entered into" + ZW + " between the parties for the supply of the turbine."),
    ("Il Contratto di Fornitura prevale su ogni altro accordo che sia intervenuto tra le parti.",
     "The Supply" + ZW + "Agreement prevails over every other arrangement made between the parties."),
    ("Ogni parte deve rispettare gli obblighi che sono previsti nel presente contratto.",
     "Each party shall comply with the obligations provided for in this agreement" + ZW + "."),
    ("Le parti sono tenute alla riservatezza delle informazioni per tutta la durata.",
     "The parties shall keep the information confidential for the whole term." + ZW),
]
# AND ONE JUSTIFIED PARAGRAPH, added after the real-corpus render moved words by up to 9.35pt
# on a page whose characters and line count were unchanged: a justified line distributes its
# slack over its gaps, so this is where a U+200B that is not truly zero-width would show.
ZWSP_JUSTIFIED = (
    "Il Contratto di Fornitura disciplina la fornitura, il trasporto, l'installazione e la messa in "
    "servizio delle turbine, nonché la manutenzione ordinaria e straordinaria per tutta la durata "
    "del periodo di garanzia, secondo le condizioni tecniche allegate al presente contratto.",
    "The Supply" + ZW + "Agreement governs the supply, transport, installation and commissioning "
    "of the turbines," + ZW + " together with the routine and extraordinary maintenance for the "
    "whole of the warranty period, on the technical" + ZW + " terms annexed to this agreement.")


@fixture("zwsp-scaffolding.docx",
         "U+200B in the English beside a space, INSIDE a defined term (D11's shape, which made "
         "a term unsearchable), before a full stop and at a paragraph's end -- J1's shapes -- so "
         "the scrub of step 11's sub-step 2b can be seen on a page: the old repack ships every one, the "
         "new one removes them, and the page must not move. Ships its own "
         "zwsp-scaffolding.notes.json")
def _zwsp_scaffolding(path):
    # ARIAL, because the real page that moved most is set in it (LiberationSans once LibreOffice
    # substitutes it), and the fixture's default font did not move at all.
    shapes = ZWSP_SHAPES + [ZWSP_JUSTIFIED]
    arial = '<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/></w:rPr>'
    docx(path, "".join(p(r(s, arial)) for s, _en in ZWSP_SHAPES)
         + p(r(ZWSP_JUSTIFIED[0], arial), ppr='<w:pPr><w:jc w:val="both"/></w:pPr>'))
    _write_notes(path, [_note(i, s, en, [(0, len(s))]) for i, (s, en) in enumerate(shapes)])


@fixture("not-a-zip.docx",
         "a file with a .docx name that is not a ZIP — the delivered-document integrity "
         "test must FAIL on this, and today a failed integrity test exits 0")
def _notzip(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"This is not a ZIP container.\n")


@fixture("truncated.docx",
         "a real .docx cut off mid-file — a corrupt container that still looks plausible")
def _truncated(path):
    src = OUT / "anchors-and-tabs.docx"
    data = src.read_bytes()
    path.write_bytes(data[:int(len(data) * 0.6)])


TC_SPANS = {
    "kept": ("De Prijs ", "nu ", "geldt."),
    "ins": ("Betaal ", "de Som", "het Bedrag", " vandaag."),
    "seam": ("Zie het Groot ", "Totaal hier"),
}
TC_SPANS_EN = {
    "kept": ("The Price ", "now ", "applies."),
    "ins": ("Pay ", "the Sum", "the Amount", " today."),
    "seam": ("See the Grand ", "Total here"),
}


@fixture("tc-declared-spans.docx",
         "SUB-STEP 17.3 — register A10: three tracked-change paragraphs, each declaring a bold defined term - in "
         "the kept text, inside an insertion after a deletion, and across the seam between kept and inserted text. "
         "Ships its own tc-declared-spans.notes.json")
def _tc_declared_spans(path):
    """The page sub-step 17.3 is judged on. Before it a declared span on a tracked-change paragraph was read for one
    boolean only, so each term below was delivered as the source showed it; after it, the declared bold lands on the
    term and nowhere else, each run still inside its w:ins or beside it, the deletion untouched."""
    s = TC_SPANS
    ins = ('<w:ins w:id="%d" w:author="A" w:date="2020-01-01T00:00:00Z">'
           '<w:r><w:t xml:space="preserve">%s</w:t></w:r></w:ins>')
    dele = ('<w:del w:id="%d" w:author="A" w:date="2020-01-01T00:00:00Z">'
            '<w:r><w:delText xml:space="preserve">%s</w:delText></w:r></w:del>')
    body = (
        p(r(s["kept"][0]), ins % (1, s["kept"][1]), r(s["kept"][2])) +
        p(r(s["ins"][0]), dele % (2, s["ins"][1]), ins % (3, s["ins"][2]), r(s["ins"][3])) +
        p(r(s["seam"][0]), ins % (4, s["seam"][1]))
    )
    docx(path, body, extra_parts={"word/_rels/document.xml.rels": STYLE_LINK_RELS})
    _write_notes(path, _tc_declared_spans_notes())


def _tc_declared_spans_notes():
    """As extraction wrote them on 2026-11-20, both trees - tests/test_tc_declared_spans.py re-proves it on every
    run, `en`, `en_runs` and `en_segments` set aside - with an operator's English and one bold term declared on each
    paragraph."""
    s, e = TC_SPANS, TC_SPANS_EN
    out = []
    for idx, key, types in ((0, "kept", ("regular", "ins", "regular")),
                            (1, "ins", ("regular", "del", "ins", "regular")),
                            (2, "seam", ("regular", "ins"))):
        kept = [t for t, ty in zip(s[key], types) if ty != "del"]
        runs, pos = [], 0
        for t in kept:
            runs.append(_xrun(pos, t))
            pos += len(t)
        en = "".join(t for t, ty in zip(e[key], types) if ty != "del")
        dropped = "".join(t for t, ty in zip(s[key], types) if ty == "del")
        out.append({"idx": idx, "text": "".join(kept), "runs": runs, "en": en, "en_runs": None,
                    **({"deleted_text": dropped} if dropped else {}),
                    "has_track_changes": True,
                    "tc_segments": [{"type": ty, "text": t} for t, ty in zip(s[key], types)],
                    "en_segments": [{"type": ty, "en": t} for t, ty in zip(e[key], types)]})
    term = {0: "Price", 1: "Amount", 2: "Grand Total"}
    for n in out:
        a = n["en"].index(term[n["idx"]])
        b = a + len(term[n["idx"]])
        n["en_runs"] = [sp for sp in (_span(0, a), _span(a, b, bold=True), _span(b, len(n["en"]))) if sp["end"] > sp["start"]]
    return out


KEY_SPANS = [  # (source runs as (text, rPr), the English, where it splits) - one per property kind of 16.5's 27
    ((("Gewoon ", ""), ("onderstreept", '<w:rPr><w:u w:val="single"/></w:rPr>')), "Plain underlined", 6),
    ((("Gewoon ", ""), ("gemarkeerd", '<w:rPr><w:highlight w:val="yellow"/></w:rPr>')), "Plain marked", 6),
    ((("Klein ", '<w:rPr><w:sz w:val="18"/></w:rPr>'), ("groot", '<w:rPr><w:sz w:val="32"/></w:rPr>')),
     "Small large", 6),
    ((("Zwart ", ""), ("rood", '<w:rPr><w:color w:val="C00000"/></w:rPr>')), "Black red", 6),
    ((("Gewoon ", ""), ("stijl", '<w:rPr><w:rStyle w:val="LinkLike"/></w:rPr>')), "Plain style", 6),
    ((("Gewoon ", ""), ("schaduw", '<w:rPr><w:shd w:val="clear" w:color="auto" w:fill="D9D9D9"/></w:rPr>')),
     "Plain shaded", 6),
    ((("Gewoon ", ""), ("klein", "<w:rPr><w:smallCaps/></w:rPr>")), "Plain small", 6),
]


@fixture("source-run-key.docx",
         "SUB-STEP 17.4 — 16.5's (a), a source run the operator names: seven paragraphs, each two plain runs of which "
         "one carries underline, highlight, size, colour, a character style, shading or small capitals, declared as "
         "two plain spans each naming its run; and the underlined one again declared without the key, the control. "
         "Ships its own source-run-key.notes.json")
def _source_run_key(path):
    """The page sub-step 17.4 is judged on. Before it the first source run carrying properties was every span's
    template, so the property spread over the whole English or, where only the first run carried it, covered words
    the source never gave it; after it each span carries the properties of the run it names, on its own words only.
    The control, declared without the key, must not move."""
    body = "".join(p(*(r(t, rpr) for t, rpr in runs)) for runs, _en, _cut in KEY_SPANS + KEY_SPANS[:1])
    docx(path, body, extra_parts={"word/_rels/document.xml.rels": SPAN_DOC_RELS}, styles=SPAN_STYLES)
    _write_notes(path, _source_run_key_notes())


def _source_run_key_notes():
    """As extraction writes them, both trees - tests/test_source_run_key.py re-proves it on every run, `en` and
    `en_runs` set aside - with an operator's English and each span naming its source run, the last paragraph not."""
    out = []
    for idx, (runs, en, cut) in enumerate(KEY_SPANS + KEY_SPANS[:1]):
        listed, pos = [], 0
        for t, rpr in runs:
            run = _xrun(pos, t)
            if "<w:u " in rpr:
                run["underline"] = True
            if "<w:sz " in rpr:
                run["sz"] = rpr.split('w:val="')[1].split('"')[0]
            if "<w:color " in rpr:
                run["color"] = rpr.split('w:val="')[1].split('"')[0]
            listed.append(run)
            pos += len(t)
        spans = [_span(0, cut), _span(cut, len(en))]
        if idx < len(KEY_SPANS):
            spans[0]["source_run"], spans[1]["source_run"] = 0, 1
        out.append({"idx": idx, "text": "".join(t for t, _r in runs), "runs": listed, "en": en, "en_runs": spans})
    return out


def _layout_notes(path, rows):
    """SUB-STEP 18.7: the notes of a layout fixture, one per w:p in document order - `rows` is (source fragments,
    en), the fragments being the paragraph's w:t texts in order, so `text` is what apply computes and each run's
    offsets slice it back. `_write_notes` then asserts the notes against the document."""
    notes = []
    for idx, (frags, en) in enumerate(rows):
        runs, pos = [], 0
        for f in frags:
            runs.append({"start": pos, "end": pos + len(f), "text": f, "bold": False, "italic": False})
            pos += len(f)
        notes.append({"idx": idx, "text": "".join(frags), "en": en, "style": "Normal", "runs": runs,
                      "en_runs": None})
    _write_notes(path, notes)


_LAY_TAB = chr(9)
_LAY_U_TAB = '<w:r><w:rPr><w:u w:val="single"/></w:rPr><w:tab/></w:r>'
_LAY_STOP = '<w:pPr><w:tabs><w:tab w:val="left" w:pos="6000"/></w:tabs></w:pPr>'
_LAY_CELL = '<w:tc><w:tcPr><w:tcW w:w="4500" w:type="dxa"/></w:tcPr>{}</w:tc>'


@fixture("layout-counted.docx",
         "SUB-STEP 18.7 - the rendered diff of step 18's code, the shapes that never block: an underlined source tab "
         "under an authored one (18.5's carry - a line to sign on), a leading-tab block with no stop (tab-position), "
         "two empty paragraphs before a heading (empty-run), a table row that may not split (cantsplit-table) and a "
         "justified paragraph ended by a manual break (short-tail's shape, on the page only - see the docstring). "
         "Ships its own layout-counted.notes.json")
def _layout_counted(path):
    """The page 18.3 to 18.6's counted findings are judged on. Every word invented. The new arm delivers, repack
    printing PAGES TO LOOK AT; the authored tab keeps its source tab's underline, which the arm before step 18 loses.

    SHORT-TAIL IS ON THE PAGE, NOT IN THE BLOCK. Extraction writes a manual break as a newline in `text`, while
    `_write_notes` holds `text` to the w:t characters alone, so the delivered check cannot pair the justified
    paragraph and counts it "not found" (measured 2026-12-01). The shape is proved on invented documents by
    tests/test_delivered_layout.py; here the page shows the stretched line, and the block names the other three."""
    seg1 = ("Partes conveniunt quod omnia documenta, notitiae et communicationes sub hoc instrumento datae scripto "
            "fient et ad inscriptionem in capite primo positam mittentur,")
    seg2 = "nisi aliter convenerint."
    cell = lambda t: _LAY_CELL.format(p(r(t)))  # noqa: E731
    body = "".join([
        p(r("Exemplum dispositionis - fasciculus primus.")),
        p(r("Subscriptio"), _LAY_U_TAB, r("Datum"), ppr=_LAY_STOP),
        p('<w:r><w:tab/></w:r>', r("Pro parte prima: nomen et munus")),
        p(), p(),
        p(r("Caput secundum")),
        ('<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>'
         '<w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
         '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
         '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/></w:tblBorders></w:tblPr>'
         '<w:tblGrid><w:gridCol w:w="4500"/><w:gridCol w:w="4500"/></w:tblGrid>'
         '<w:tr><w:trPr><w:cantSplit/></w:trPr>' + cell("Merces annua") + cell("Summa fixa") + '</w:tr>'
         '</w:tbl>'),
        p(r(seg1), '<w:r><w:br/></w:r>', r(seg2), ppr='<w:pPr><w:jc w:val="both"/></w:pPr>'),
        p(r("Finis exempli.")),
    ])
    docx(path, body)
    _layout_notes(path, [
        (["Exemplum dispositionis - fasciculus primus."], "Layout example - first bundle."),
        (["Subscriptio", "Datum"], "Signature" + _LAY_TAB + "Date"),
        (["Pro parte prima: nomen et munus"], "For the first party: name and office"),
        ([], ""), ([], ""),
        (["Caput secundum"], "Chapter two"),
        (["Merces annua"], "Annual fee"),
        (["Summa fixa"], "Fixed sum"),
        # The English authors the source's manual break, as an operator would, so the check can pair the paragraph.
        ([seg1, seg2], "The parties agree that every document, notice and communication given under this "
                       "instrument shall be made in writing and sent to the address set out in the first chapter,"
                       + chr(10) + "unless they agree otherwise."),
        (["Finis exempli."], "End of the example."),
    ])


@fixture("layout-blocked.docx",
         "SUB-STEP 18.7 - the rendered diff of step 18's blocking shapes: a ruby annotation, a reading set over its "
         "base (layout/ruby, 18.6), and full-width padding the English drops (layout/width-char, 18.3). The new arm "
         "is REFUSED by repack's delivered check; the arm before step 18 shows what used to ship. Ships its own "
         "layout-blocked.notes.json")
def _layout_blocked(path):
    """The page the two blocking shapes guard. Every word invented; the ruby's reading and base are Latin."""
    rpr = ('<w:rubyPr><w:rubyAlign w:val="center"/><w:hps w:val="10"/><w:hpsRaise w:val="20"/>'
           '<w:hpsBaseText w:val="22"/><w:lid w:val="ja-JP"/></w:rubyPr>')
    ruby = (f'<w:r><w:ruby>{rpr}<w:rt>{r("lectio")}</w:rt>'
            f'<w:rubyBase>{r("Basis")}</w:rubyBase></w:ruby></w:r>')
    pad = chr(0x3000) * 6
    body = "".join([
        p(r("Exemplum dispositionis - fasciculus secundus.")),
        p(r("Vocabulum: "), ruby, r(" finis.")),
        p(r("Nomen" + pad + "Valor")),
        p(r("Finis exempli.")),
    ])
    docx(path, body)
    _layout_notes(path, [
        (["Exemplum dispositionis - fasciculus secundus."], "Layout example - second bundle."),
        (["Vocabulum: ", "lectio", "Basis", " finis."], "Word: reading base end."),
        (["Nomen" + pad + "Valor"], "Name Value"),
        (["Finis exempli."], "End of the example."),
    ])


def main():
    if "--list" in sys.argv:
        for name, (why, _) in FIXTURES.items():
            print(f"  {name:<26} {why}")
        return 0

    # OVERWRITE IN PLACE, THEN PRUNE — never rmtree first. This used to be
    #
    #     if OUT.exists(): shutil.rmtree(OUT)
    #     OUT.mkdir(parents=True)
    #
    # which opens a window in which the fixture set does not exist, and EVERY suite in this
    # project needs it. An interrupted build therefore does not merely fail: it leaves the
    # harness unable to run at all, and the failure that follows looks like a corrupt fixture
    # rather than a missing one.
    #
    # THAT IS NOT HYPOTHETICAL. On 2026-08-21 a build was killed partway and left 3 of 11
    # fixtures on disk; the next suite to run died with BadZipFile, which reads exactly like a
    # damaged document. Recovery was only possible because the fixtures are committed. The
    # killed build reported exit 0, so nothing announced it.
    #
    # Overwriting is safe precisely BECAUSE a build is byte-reproducible (see FIXED_TIME):
    # rewriting a fixture with identical bytes is a no-op, so there is no reason to clear the
    # directory first. Anything stale is removed afterwards, once the replacements exist.
    OUT.mkdir(parents=True, exist_ok=True)
    _expected = set(FIXTURES)

    print("=" * 96)
    print("SYNTHETIC FIXTURES — every one invented; none derived from a real document")
    print("=" * 96)
    for name, (why, fn) in FIXTURES.items():
        path = OUT / name
        fn(path)
        size = path.stat().st_size
        ok = ""
        if name not in ("not-a-zip.docx", "truncated.docx"):
            try:
                with zipfile.ZipFile(path) as z:
                    bad = z.testzip()
                ok = "valid ZIP" if bad is None else f"CORRUPT at {bad}"
                # A VALID ZIP IS NOT A LOADABLE DOCUMENT, which is the whole of register
                # I-17. Every fixture gets the pointer check, so the guard covers the ones
                # that do not exist yet rather than the one that bit us.
                _assert_pointers(path)
            except zipfile.BadZipFile:
                ok = "NOT A ZIP — unexpected"
        else:
            ok = "deliberately invalid"
        print(f"  {name:<26} {size:>7,} B  {ok}")
        # A FIXTURE MAY SHIP ITS OWN NOTES, and if it does, say so: the notes are the input
        # a driving tool would otherwise invent, so which one was used is not a detail.
        side = path.with_suffix(".notes.json")
        if side.is_file():
            n = len(json.loads(side.read_text(encoding="utf-8")))
            print(f"  {'':<26} + {side.name}  ({n} note(s), agreement with the document "
                  f"asserted)")
        print(f"  {'':<26} {why}")
    # PRUNE ONLY NOW, once every replacement is on disk. A fixture that is no longer declared
    # is removed; nothing is removed before its successor exists.
    stale = sorted(p for p in OUT.glob("*.docx") if p.name not in _expected)
    for p in stale:
        p.unlink()
        print(f"  removed stale fixture: {p.name}")

    print("=" * 96)
    # ASSERT THE ARTEFACT, NOT THE EXIT CODE. A killed build reports 0, so the count of files
    # actually on disk is the only trustworthy statement that this finished — and it is
    # returned as a non-zero exit if it disagrees, so a caller reading only the code still
    # learns something true.
    on_disk = sorted(p.name for p in OUT.glob("*.docx"))
    if set(on_disk) != _expected:
        print(f"  INCOMPLETE — {len(on_disk)} of {len(FIXTURES)} fixtures on disk")
        for miss in sorted(_expected - set(on_disk)):
            print(f"    MISSING {miss}")
        return 1
    print(f"  {len(FIXTURES)} fixtures in {OUT.relative_to(ROOT)}, all present on disk")
    return 0


if __name__ == "__main__":
    sys.exit(main())
