> **Pre-flight.** You should be entering this step having completed the previous step. **SKILL.md governs every step's discipline; if you have not read SKILL.md in full this session, STOP and `Read('SKILL.md')` before continuing.** Hard Rules from SKILL.md apply to this step too. **The same discipline applies in every session, with a task list or without one — do not skim this step doc, do not bundle batches, do not skip the per-step Internal compliance check at the bottom.** **If this turn began from a compacted transcript, the compaction summary does NOT count as having read this step doc — `Read()` it now in full before any tool call.**

### Step 8: Translate auxiliary XML files — MANDATORY

*[Internal compliance check — do not echo or paraphrase to the user. Re-read every rule in this step before executing. Do not deviate from any line of the skill. Do not bundle work, skip checks, or "interpret for efficiency" — every prior deviation has produced output below the quality the skill is designed to deliver. The skill's hard gates block deviations anyway; complying upfront is always faster than running into a gate and re-authoring paragraphs.json.]*

OOXML stores list numbering, headers, footers, comments, footnotes, endnotes and
**glossary building blocks** in separate XML files outside `word/document.xml`. The main
translation pipeline (Steps 2-7) only touches `document.xml` — every auxiliary file must be
translated separately in this step. Run all applicable sub-steps before Step 9 (quality
check) so the QC pass scans the auxiliary files too.

**A sub-step is MANDATORY whenever its part carries text, and Step 8a whenever `numbering.xml`
exists** — a level's words sit in its format strings, which the text test does not read — and
not only when you judge that text to be in the source language. Step 11a's diligence audit checks every such part, and
Step 10's delivered-document check reports any side-part text shipped in the source's words
that no declaration keeps. Text you keep on purpose — already English, a name, a code — is
**declared**, never silently left: `en == text` or `null` in 8b's scaffold, the English
equal to the source in 8c's JSON, the text mapped to itself in 8d's and 8e's translations
files.

> **Step 2's AUX-FILE CONTENT SUMMARY lists exactly which of these the document actually
> carries, with their translatable text.** Read it rather than guessing: `word/glossary/`
> in particular is easy to miss because its part is *also* called `document.xml`, so any
> listing by filename alone collapses it onto the body and the whole directory disappears.

> **Never round-trip an auxiliary XML part (`comments.xml`, `footnotes.xml`,
> `endnotes.xml`, `headerN.xml`, `footerN.xml`, `numbering.xml`,
> `glossary/document.xml`) through Python's
> `xml.etree.ElementTree`. Not with header-grafting, not with namespace
> registration, not at all.** Use one of the bundled namespace-safe scripts, or
> `lxml` (which preserves prefixes), or a pure-regex approach that only replaces
> text between `<w:t>` / `<w:delText>` tags. See the pitfall "Auxiliary XML
> corrupted by ElementTree" below for the explanation.

**Only when the target declared at Step 1c is not English**, every part below is translated into the target language by
Step 3's method, and the lines that tell you to copy English as it stands do not apply: English is what you translate. In
each sub-step:

- **8a:** the built-in maps write English, so none is used. Always pass `--custom`, with every format string that holds a
  word, `Article %1` included: `{"Article %1": "Artikel %1"}`. Use the word your cross-references use.
- **8b:** use `--extract` and `--apply`, never the dictionary mode.
- **8c:** list with `--list --notes <workdir>/paragraphs.json`, so that the reminder names the target language.
- **8d and 8e:** as written, with the target language where the text says English.
- 8b and 8c name what was LEFT AS THE ENGLISH SOURCE: a name may stand, anything else is still to be translated.

#### Step 8a: Translate numbering format strings — MANDATORY (if numbering.xml exists)

```bash
python <skill-path>/scripts/translate_numbering.py \
  <original_source_language>.docx \
  <workdir>/final/word/numbering.xml
```

`word/numbering.xml` defines list and heading numbering. Each level has a `w:lvlText`
whose `w:val` attribute is the rendered prefix string. If those strings contain
source-language words (Hungarian `%1. sz. Melléklet` = "Schedule %1"), the output
shows mixed-language numbering on schedule headers, appendix titles, and chapter
headings.

The script reads the source language you declared at Step 1c and applies its built-in
translation map (every supported language: Chinese, Dutch, Finnish, French, German,
Hungarian, Italian, Japanese, Polish, Portuguese, Spanish), the keyword before or after
the number. `--language` overrides the declaration. A language with no map prints NOT
SUPPORTED and applies none.

**It lists every format string it left.** A string still carrying a word after the map is
printed under `NOT TRANSLATED`, marked `in use` when numbering the document uses holds it.
Render each with `--custom <file.json>` — `{"<format string>": "<English>"}` — and re-run;
a string that is right as it stands is kept by mapping it to itself. **It exits 1** when
the language was declared (or given with `--language`) and is supported, and a string in
use is left: that is a gate — fix it with `--custom`, never by skipping the step.

**An attachment label follows YOUR declared English.** The script reads
`<workdir>/paragraphs.json` and writes `Annex %1` when your text labels attachments
"Annex" and never "Schedule", and `Schedule %1` otherwise — so an auto-numbered heading
agrees with the cross-references you wrote. It prints which it chose and why; a `MIXED`
line means your text uses both labels, and the fix is in `paragraphs.json`, not here. A
`--custom` map entry for the same pattern still wins.

**Do not skip.** Mixed-language numbering ("1. sz. Melléklet" instead of "Schedule 1")
is immediately visible. If the script reports "No word/numbering.xml found" or "No
translatable format strings found", the document doesn't need this — exit cleanly.

#### Step 8b: Translate headers and footers — MANDATORY (whenever the part carries text)

OOXML stores page headers/footers in separate `word/header1.xml`, `word/footer2.xml`,
etc. They typically mix standard boilerplate (signature blocks, watermarks, role
labels) with free-text content (agreement titles like `Samenwerkingsovereenkomst`,
version labels like `Versie DRAFT 1 – juli 2021`, initialling-box labels like
`Parafen`, month names, watermarks). Use the scaffold + apply round-trip.

**8b.1 — Extract.**

```bash
python <skill-path>/scripts/translate_headers_footers.py \
  <original_source_language>.docx \
  --extract <workdir>/headers_footers.json
```

Writes one JSON entry per non-empty header/footer paragraph with source text, run
metadata, and an empty `en` field. Pure page-numbers and tab-only lines are skipped.
Prints an English-passthrough reminder: copy English source verbatim into `en`, no
rewrites.

**8b.2 — Translate the JSON.** Fill `en` for every entry using the same lexicons and
judgment as body paragraphs:

- **Translate every source-language token by default.** Agreement titles
  (`Samenwerkingsovereenkomst → Cooperation Agreement`), document-attribute labels
  (`Versie → Version`, `Pagina → Page`), month names (`juli → July`,
  `styczeń → January`), draft/confidentiality watermarks
  (`CONCEPT/BOZZA/ENTWURF/PROJET/BORRADOR/MINUTA/TERVEZET/PROJEKT/LUONNOS → DRAFT`;
  `VERTROUWELIJK/RISERVATO/VERTRAULICH/CONFIDENTIEL/CONFIDENCIAL/POUFNE/BIZALMAS/
  LUOTTAMUKSELLINEN → CONFIDENTIAL`), initialling-box labels
  (`Parafen/Parafy/Paraphes/Paraphen/Sigle/Rúbricas/Parafę → Initials`), role labels
  in signature bands.
- **Preserve only proper nouns and codes.** Project names, entity strings
  (`Acme Energy Europe B.V.`, `Acme s.r.l.`), reference codes (`RRF-6.5.1-23`),
  acronyms (`EUR`, `HUF`, `RRF`), dates, page numbers. For a preserved entry, set
  `en == text` or leave it `null`.
- **English source passes through unchanged.** Same rule as Step 4.
- Entries with `en == null` or `en == ""` are preserved verbatim at apply time.

**8b.2a — Field placeholders (`<<PAGE>>`, `<<NUMPAGES>>`, …) — MANDATORY.**

Some header/footer paragraphs contain Word *field codes* — runtime-evaluated
placeholders like `PAGE` (current page number), `NUMPAGES` (total pages), `DATE`
(today's date), `TIME`, `FILENAME`, `AUTHOR`, etc. In OOXML, a field is encoded
as a sequence of runs:

```
<w:fldChar fldCharType="begin"/>  ... <w:instrText> PAGE </w:instrText>
... <w:fldChar fldCharType="separate"/>  <w:t>2</w:t>   <-- cached result
... <w:fldChar fldCharType="end"/>
```

The cached result (`2` in the example above) is what Word *currently displays*,
re-evaluated each time the user opens the file. Treating that cached digit as
static text and overwriting it with translated English breaks the field — the
new English lands in the wrong run, and at render time Word recomputes the
field and produces visible garbage like `Page 2 of 27` (where `27` is the
correct total but the layout is broken because the static "of" was dropped).

The extract step (`translate_headers_footers.py --extract`) detects fields and
emits each cached result as a placeholder token in the `text` field — for
example, a Norwegian footer reading `Side 2 av 2` (with `2` and `2` both being
cached field results) is extracted as:

```
"text": "Side <<PAGE>> av <<NUMPAGES>>"
```

**The placeholders MUST be preserved verbatim in the `en` field.** Translate
the static surround, leave the `<<...>>` tokens unchanged:

```
"en": "Page <<PAGE>> of <<NUMPAGES>>"
```

The apply step substitutes each `<<TYPE>>` back with the original field
structure (`begin / instrText / separate / cached_result / end`), so Word
re-evaluates the field at open time and renders the correct live page number.
If you accidentally translate a placeholder (e.g. write
`Side 2 av 2 → Page 2 of 2` with literal digits), the apply step writes
literal `2` and `2` into static runs, the field structure is empty, and the
rendered footer shows the *literal* digits forever — never updating with the
real page count. The corresponding field-cached runs become orphan empty
text, producing the visible garbage described above.

Recognised placeholder types include `<<PAGE>>`, `<<NUMPAGES>>`, `<<SECTIONPAGES>>`,
`<<DATE>>`, `<<TIME>>`, `<<CREATEDATE>>`, `<<SAVEDATE>>`, `<<PRINTDATE>>`,
`<<FILENAME>>`, `<<AUTHOR>>`, `<<TITLE>>`, `<<SUBJECT>>`, `<<HYPERLINK>>`,
`<<REF>>`, `<<PAGEREF>>`. If you see a `<<...>>` token in `text`, copy it
into `en` exactly — never expand, translate, or reorder its internal letters.

**Tabs and line breaks — MANDATORY.** A `\t` in `text` is a tab between two columns (left,
centre, right), a `\n` a line break. Write `en` with the same ones in the same places, one text
per column: `"Vertrouwelijk\tBlad <<PAGE>>"` → `"Confidential\tPage <<PAGE>>"`. `--apply`
refuses, writing nothing, an `en` whose columns do not match, and names the paragraph.

**8b.2b — Graphic metadata: picture alt text — MANDATORY (if the Step 2 report lists any).**

Some translatable text is not in a paragraph at all. It sits in an **XML attribute** on a
picture:

- `wp:docPr/@descr` and `wp:docPr/@title` — the **alt text** and title of a DrawingML image.
- `v:shape/@alt` (also `v:image`, `v:rect`, `v:group`) — the same thing on a **VML** picture,
  which is the older form Word still writes.

**Alt text is what a screen reader speaks aloud.** Leaving it in the source language is an
accessibility defect as well as a translation gap, so it is translated rather than merely
reported. Step 2's `GRAPHIC METADATA SUMMARY` lists every surface in the document.

`--extract` puts each header/footer surface into the scaffold as its own entry:

```json
{
  "idx": 7,
  "source": "word/header1.xml",
  "kind": "graphic_metadata",
  "surface": "wp:docPr/@descr",
  "text": "<source-language alt text>",
  "en": null
}
```

Fill `en` exactly as for a paragraph — same lexicons, same judgment, same
preserve-verbatim rule (`en == text`, or `null`, leaves the attribute untouched). `--apply`
writes your English into that attribute and nothing else: the picture, its `@id` and its
`@name` are left alone. **`@name` is not translated** — Word assigns it (`Picture 1`,
`Afbeelding 1`) and it is not prose.

**Entries are matched by their source VALUE, never by position.** If two pictures in one part
carry the same alt text, both are updated, which is the right answer. If a value has changed
since `--extract`, the entry is reported as **NOT APPLIED** rather than written somewhere
approximate — re-run `--extract` in that case.

**WHAT THIS STEP CANNOT REACH, and it is a known gap rather than a pass.** Step 8b writes
header and footer parts only, so the Step 2 report marks these **`NO ROUTE — REPORTED
ONLY`**:

- alt text on a picture in the **document body**,
- **chart** titles and axis titles (`word/charts/*.xml`),
- **SmartArt / diagram** text (`word/diagrams/*.xml`).

Record them in the run report. **Do not edit the source document to work around it** — the
source is the client's document, and editing it to satisfy this pipeline is not a repair.

**8b.3 — Apply.**

```bash
python <skill-path>/scripts/translate_headers_footers.py \
  <original_source_language>.docx \
  <workdir>/final \
  --apply <workdir>/headers_footers.json
```

Writes translated `word/header*.xml` / `word/footer*.xml` under `<workdir>/final/word/`,
preserving run-level properties (`w:sz`, `w:rFonts`, `w:color`, `w:b`, `w:i`, field
codes, tab stops, line breaks) byte-for-byte. Step 10 (repack) picks these up via
`--headers-footers-dir`.

**Legacy dictionary-only fallback.** For watermark-only docs the older mode
`--language <lang>` is retained — fast but can only translate tokens in its built-in
dictionaries. Prefer the scaffold round-trip. It guesses no language, prints NOT
SUPPORTED for one it has no dictionary for, and counts the text runs it left as they
were: read each, and use the round-trip for any still in the source language. Its
dictionaries follow the furniture conventions in `references/general-legal.md`, which
govern every header, footer and body paragraph you translate yourself. Pass the same
`--variant` as Step 6: the holder of a power of attorney is rendered by it.

#### Step 8c: Translate comments — MANDATORY (whenever the part carries text)

```bash
# 1. List source comments so you can draft translations
python <skill-path>/scripts/translate_comments.py <original>.docx --list

# 2. Save translations to a JSON file keyed by comment ID:
#    {
#      "19": "To be named as \"the Plots\"?",
#      "29": "To be discussed with Acme",
#      ...
#    }

# 3. Produce the translated comments.xml
python <skill-path>/scripts/translate_comments.py \
    <original>.docx <workdir>/final \
    --translations <workdir>/comments_translations.json
```

`word/comments.xml` holds Word's margin annotations. Highly visible, frequently left
untranslated. The script uses pure regex so no namespace prefix is touched. Same
English-passthrough reminder as 8b.1: if a comment is already in English, copy the
source verbatim — `--list` shows the text as Word shows it (`&`, never `&amp;`), so copy
it exactly as printed. Step 10 (repack) picks up the translated `comments.xml` via
`--comments`.

**A comment of several paragraphs.** `--list` shows where its paragraphs break: it
prints each comment's text paragraphs one per line, with their count.
Declare its English with one line break (`\n` in the JSON) between paragraphs — one
piece per text paragraph, in order; an empty paragraph is not counted and is left as it
is. A declaration whose pieces do not match is
refused, naming the comment and both counts, and nothing is written: fix the JSON and
re-run. A declaration with no line break is written into the comment's first paragraph,
and Step 10's check counts the comment as `flattened`.

#### Step 8d: Translate footnotes / endnotes — MANDATORY (whenever the part carries text)

There is no bundled script (footnotes/endnotes are rare in legal drafts), but the
same regex-only rule applies: do not use ElementTree. Use pure-regex text
substitution inside `<w:t>` / `<w:delText>` elements, or `lxml`.

**First save the translations beside the notes** — `<workdir>/footnotes_translations.json`,
and `<workdir>/endnotes_translations.json` if the document carries endnotes: a JSON object
mapping EVERY exact source `w:t` / `w:delText` text that carries letters to its English.
**A text you keep on purpose — already English, a name, a code — maps to itself.** A text
left out ships in the source's words, and Step 10's delivered-document check reports it.
A key is the text exactly as it stands between the tags in the XML, so `&amp;` stays
`&amp;`; and an `&`, `<` or `>` in your English is written `&amp;`, `&lt;`, `&gt;`,
because the template puts it straight into the XML. Then run the template once per part:

```python
import json, re, zipfile

PART = 'footnotes'   # then again with 'endnotes' if the document carries endnotes

_WT = re.compile(r'(<w:t(?:\s[^>]*)?>)([^<]*)(</w:t>)')
_WDT = re.compile(r'(<w:delText(?:\s[^>]*)?>)([^<]*)(</w:delText>)')

with zipfile.ZipFile('<original>.docx') as z:
    xml = z.read(f'word/{PART}.xml').decode('utf-8')

# translations: exact source w:t text -> English, the file saved beside the notes above
with open(f'<workdir>/{PART}_translations.json', encoding='utf-8') as f:
    translations = json.load(f)

def rewrite(m):
    op, txt, cl = m.group(1), m.group(2), m.group(3)
    return op + translations.get(txt, txt) + cl

xml = _WT.sub(rewrite, xml)
xml = _WDT.sub(rewrite, xml)

with open(f'<workdir>/final/word/{PART}.xml', 'w', encoding='utf-8') as f:
    f.write(xml)
```

Replaces text content only; every namespace declaration, prefix, rsid, and paragraph
ID passes through byte-for-byte.

#### Step 8e: Translate glossary building blocks — MANDATORY (whenever the part carries text)

**This is the one auxiliary flag the repack REFUSES to bundle without.** Every other
`--flag` is optional in CLI terms; this one is not, and the reason is what the part does.

`word/glossary/document.xml` holds Word **building blocks**. A content control in the body
can name one as its *placeholder*, and Word then renders that block's text on the page
**whenever the control is empty** — greyed out, but printed, and read aloud by a screen
reader. So an untranslated glossary puts the source language on the page through a part the
body merely points at. There is no bundled script, exactly as for footnotes and endnotes;
the same regex-only rule applies — **do not use ElementTree**:

```python
import json, re, zipfile

_WT = re.compile(r'(<w:t(?:\s[^>]*)?>)([^<]*)(</w:t>)')

with zipfile.ZipFile('<original>.docx') as z:
    xml = z.read('word/glossary/document.xml').decode('utf-8')

# translations: exact source w:t text -> English, saved first beside the notes as
# <workdir>/glossary_translations.json under Step 8d's rules -- every letter-bearing
# text a key, a text kept on purpose mapped to itself. Step 2's AUX-FILE CONTENT
# SUMMARY lists them, keyed by docPart NAME.
with open('<workdir>/glossary_translations.json', encoding='utf-8') as f:
    translations = json.load(f)

def rewrite(m):
    op, txt, cl = m.group(1), m.group(2), m.group(3)
    return op + translations.get(txt, txt) + cl

xml = _WT.sub(rewrite, xml)

with open('<workdir>/final/word/glossary-document.xml', 'w', encoding='utf-8') as f:
    f.write(xml)
```

**Never change a `w:docPart`'s `w:name`** — the body addresses the block by that exact
string, so renaming it breaks the reference and the control renders nothing.

**Write it to `glossary-document.xml`, not `document.xml`.** The workdir already holds the
translated body at `<workdir>/final/word/document.xml`; writing the glossary under its real
OOXML name would overwrite it. Repack takes the path from `--glossary` and puts the content
back at `word/glossary/document.xml` inside the archive.

**If you read the part and judge that it needs no translation** — the blocks are already in
English, or hold only field codes — **pass the original part to `--glossary` anyway**, and
save `glossary_translations.json` with each of its letter-bearing texts mapped to itself.
That records the decision instead of leaving it silent, and the post-repack remnant scan still
reports any source-language text left in the part.

**Do not skip auxiliary translation steps.** Source-language text in numbering,
headers, footers, comments, footnotes, endnotes, or glossary building blocks is a
HIGH-severity defect — it is visible on every page (numbering, headers, footers), contains
substantive legal content (comments, footnotes), or is rendered into the body by a content
control that is currently empty (glossary). Grading: Step 8 outputs are penalised under Criterion 5
(Completeness), capping at 7 if any source-language token survives. Comments inside
`w:delText` are penalised under Criterion 13 (Track Changes Fidelity).

### Step 9: Run quality check — MANDATORY

*[Internal compliance check — do not echo or paraphrase to the user. Re-read every rule in this step before executing. Do not deviate from any line of the skill. Do not bundle work, skip checks, or "interpret for efficiency" — every prior deviation has produced output below the quality the skill is designed to deliver. The skill's hard gates block deviations anyway; complying upfront is always faster than running into a gate and re-authoring paragraphs.json.]*

```bash
python <skill-path>/scripts/quality_check.py <workdir>/final/word/document.xml \
  --verbose --with-source <workdir>/paragraphs.json --variant uk \
  --aux-dir <workdir>/final --styles <original>.docx --original <original>.docx
```

**`--original` is mandatory here too:** a doubled full stop in the source's own dotted line, or a
list the source opens at level 2, is the source's and no finding; without it both are reported.

**`--aux-dir` is mandatory here, though the script runs without it.** It points at the directory
containing translated `word/numbering.xml`, `word/headerN.xml`, `word/footerN.xml`,
and `word/comments.xml` (typically `<workdir>/final`). With this flag, quality_check
also scans every auxiliary file produced by Step 8 for source-language remnants. Without
it, calques and untranslated text in headers / footers / numbering / comments slip past
quality_check entirely (only the post-repack scan inside `repack_docx.py` would catch
them, and that scan covers fewer rule classes).

**The numeric-token report.** With `--with-source`, quality_check ends with a report that is
never counted: numeric tokens by locale shape, source against output, then every output figure
still in a comma-decimal shape (`12,50`). Read each listed figure and convert a quantity by
hand, per *Numeric locale* in `references/general-legal.md`; an identifier stays as it is.
The report never changes the verdict.

**Variant flag — use the same variant as Step 6.** `--variant uk` is the hardcoded
default. Only pass `--variant us` if Step 6 was run with `--variant us`, which itself
requires that the user's original prompt explicitly requested US English. Mismatched
variants between Step 6 and Step 9 produce false-positive "spelling violations".

**Only when the target declared at Step 1c is not English**, the rows that read English say NOT SUPPORTED: that is right,
and no issue. The remnant rows now look for English. The numeric report lists figures that still have a point before the
decimals: write a quantity as the target language does, never change an identifier (Chinese and Japanese write figures as
English does, so nothing is listed). Words said twice are named, not counted: read each.

Review the output. Key checks:
- `<source_language>_remnants` — source-language text in `document.xml`?
- `aux_<filename>` — source-language text in an auxiliary file?
- Both read the language declared at Step 1c, beside `--with-source`. **NOT SUPPORTED in
  place of CLEAN means the check could not rule** — a language the skill does not support,
  or nothing declared — and the closing line then says so instead of PASSED: read the
  output for untranslated text yourself. An auxiliary file that will not parse is an issue.
- `numbering`, `truncation`, `formatting`, `definition_order` — structural defects in
  `document.xml`.

**The check should report 0 issues before Step 10 (repack).** If issues are reported,
go back to the relevant prior step (paragraphs.json for body issues; the auxiliary
JSON / source for aux-file issues), fix, then re-run Steps 5-9 in order.

**THAT LOOP IS BOUNDED AT FIVE ATTEMPTS, and this is the more expensive of the two
bounded loops** — each attempt re-runs five steps, not one. **An attempt is one
change followed by one re-run of Steps 5-9; re-running without changing anything is
the same attempt.** If `quality_check.py` still reports the same issue after the
fifth attempt, do not make a sixth. Two rules cover what happens next and they are
not interchangeable:

- **The issue is a false positive** — the flagged text is a faithful translation of
  the source. `SKILL.md` rule **5a** governs: fix the check, and never alter the
  translation to satisfy it — as soon as you can show it from the check's own source, with
  no attempts first: the loop above is for a real issue, and here each attempt would
  change correct English. See also the QC-linter pitfall below, which is the
  worked example of exactly this.
- **The issue is real but no compliant repair exists** — every remaining fix is
  forbidden by another rule. `SKILL.md` rule **5b** governs: satisfy its four
  conditions, record the consequence in the delivery notes and tell the user in plain words.

**Reaching 0 issues remains the objective.** The bound exists because a requirement
that cannot be met is indistinguishable from one that has not been met yet, and
without it the instruction above has no end.

**Do NOT silently strip semantic content to satisfy a QC heuristic.** When a QC pattern
flags a paragraph that is in fact a faithful translation of the source — most commonly a
list connective like `; and` / `, and` (faithful translation of the Italian `; e`) — the
correct response is to inspect the flag against the source, **not** to alter the translation
to silence the script. As of rev34 the truncation check has a built-in whitelist that
suppresses the `; and` / `, and` / `; or` / `, or` false positive automatically. If a future
QC flag turns out to be a similar false positive (the source supports the translation as
written), keep the faithful translation and follow rule 5a: correct the check in a working copy of
the skill, run Steps 9 and 11a from that copy so that both read the corrected check, and record it in
the delivery notes. Reaching 0 issues is desirable but never at the cost of fidelity. See SKILL.md
Common Pitfalls — "Translator alters source-faithful translation to satisfy a QC linter."

### Step 9 is MANDATORY — never skip it

`quality_check.py` is **not optional**. It runs at Step 9 of every document, including each document in a multi-document session. If the script fails to run for any reason — including suspected install-pipeline truncation — **do not skip Step 9 and deliver anyway**. Instead:

1. Run `python <skill-path>/scripts/quality_check.py --help` to see if the integrity check fires (rev35 added a `_check_self_integrity()` guard with sentinel `# === SKILL FILE COMPLETE ===`). If it reports `FILE INTEGRITY CHECK FAILED — script truncated`, the local install is corrupt — re-install the skill from the .skill / .zip archive and retry.
2. If the script runs but errors mid-execution, fix the error (paragraphs.json malformed, document.xml not found, etc.) and re-run.
3. **Do NOT deliver a translation while Step 9 has been skipped** because the script is broken. Block delivery until QC runs cleanly. The auto-invoked gates inside apply.py and repack.py do not substitute for QC — they catch a different class of defects.

## Internal compliance check — 08-aux-and-quality

Confirm each item once the step it names has run, one naming no step at the first step's close:

- [ ] You translated every auxiliary XML file (headers, footers, comments, footnotes, endnotes) flagged in Step 8
- [ ] You ran `quality_check.py` (Step 9) and it ran cleanly (no integrity-check failure, no Python error). If it didn't run cleanly, you did NOT proceed to delivery — you re-installed or fixed the input.
- [ ] You acted on any source-language remnants `quality_check.py` flagged (Step 9)
- [ ] You did NOT decide an aux file was "trivial" and skip translating it
- [ ] If QC (Step 9) flagged a paragraph and you "fixed" it, the fix preserves source fidelity (you did NOT silently strip a connective, preposition, defined term, or other semantic content to satisfy the linter)

If any check is uncertain, STOP. Re-read this file. Do not proceed.

**Next:** `skill-docs/10-repack-and-validate.md`
