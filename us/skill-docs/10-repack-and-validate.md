> **Pre-flight.** You should be entering this step having completed the previous step. **SKILL.md governs every step's discipline; if you have not read SKILL.md in full this session, STOP and `Read('SKILL.md')` before continuing.** Hard Rules from SKILL.md apply to this step too. **The same discipline applies in every session, with a task list or without one — do not skim this step doc, do not bundle batches, do not skip the per-step Internal compliance check at the bottom.** **If this turn began from a compacted transcript, the compaction summary does NOT count as having read this step doc — `Read()` it now in full before any tool call.**

### Pre-repack lexicon compliance + lost-content validation — auto-runs in Step 10

Three pre-repack mandatory gates auto-run as part of `repack_docx.py` (Step 10). The
operator runs Step 10 and all three fire automatically before any byte is written to
the output `.docx`. There is no separate command for them and no flag to skip.

* **Lexicon compliance scan (pre-repack)** — re-runs `lexicon_compliance.py
  --stage pre-repack` on the post-processed `document.xml`, in the language declared
  at Step 1c. Catches any calque
  that crept in through segment fallback distribution, comment translations, or
  header/footer boilerplate. Exit 1 = blocking; repack aborts. Fix the offending
  `en` / `en_segments` entries in `paragraphs.json`, re-run Step 5, then re-run
  every mandatory post-processing step in order. Do NOT patch the XML directly.
  **This loop is bounded at five attempts, per `SKILL.md` rule 5b** — if the same
  entries still block after the fifth, stop and use the channel rather than a sixth.
* **Post-apply lost-content validation** — re-runs `validate_apply.py --strict`
  comparing the translations declared in `paragraphs.json` (`en`, `en_deleted`,
  `en_segments`) against what landed in the modified `document.xml`. Catches the
  "clause 5 dropped dates" defect class where a character-fragmented
  bracket-plus-date `ins` cluster loses its date tokens during distribution.
  This is a separate run from the apply-time `validate_apply` invocation in
  Step 5: between Step 5 and Step 10 the document is modified by `post_process`,
  `strip_noop` (auto-invoked from post_process on TC docs), `reorder_definitions`,
  `translate_numbering`, and `translate_headers_footers`. The pre-repack run
  confirms none of those steps dropped a token.
* **The delivered-document check** — `validate_apply.py --delivered` runs last, on a
  check copy of the finished archive, BEFORE the file is written: every declared body
  paragraph looked for character for character in both readings of the delivered
  document, and the footnote, endnote and comment anchors and every text-bearing side
  part against the ORIGINAL. Unlike the token check above it sees a lost word, a lost
  full stop or a lost space. A blocking finding, or a check that examined nothing,
  refuses delivery — exit 1, nothing written — and the refusal counts the findings by
  class with what repairs each. Fix the input and re-run; a finding that is right with
  no compliant repair left is `SKILL.md` rule 5b's case, and its one way out is
  `accepted_consequences.json`, below.

For a manual pre-flight before Step 10 (optional — all three gates fire automatically):

```bash
python <skill-path>/scripts/lexicon_compliance.py \
  <workdir>/final/word/document.xml --stage pre-repack --notes <workdir>/paragraphs.json
python <skill-path>/scripts/validate_apply.py \
  <workdir>/paragraphs.json <workdir>/final/word/document.xml --strict
```

> **Segment concatenation before tokenizing.** When a paragraph carries
> `en_segments`, `validate_apply.py` joins the segments' `en` text before
> tokenizing, so a word that straddles a `w:ins`/`w:del` or
> `w:commentReference` boundary (e.g. `direction` split by a comment-reference
> into `dir` + `ection`) is matched as the full word the reader sees, not as
> two fragments that would never appear in the applied output.

### MANDATORY PRE-REPACK CHECKLIST

Before repacking, verify that ALL applicable steps have been run on this document.
**Every applicable step is mandatory** — there is no opt-in. The list is split into
unconditional steps (run on every document) and conditional steps (run only when the
trigger condition is true). Do not proceed to repack until every applicable box is
checked.

**Unconditional — run on every document:**

1. `apply_translations_textmatch.py` — translations applied to document.xml. **Auto-runs
   skill Step 3's read-receipt check first, then `validate_en_runs.py` (pre-apply, BLOCK on missing or broken `en_runs`) and
   `validate_translations.py` (pre-apply, BLOCK on critical), plus
   `validate_segment_shapes.py` and `validate_reject_all.py` (pre-apply, TC docs only),
   plus `validate_apply.py --strict` (post-apply).** No separate invocation required.
2. `post_process.py --fix` — spacing and italic fixed, schedule page breaks reported and
   never inserted. **Auto-invokes
   `strip_noop_tracked_changes.py` on TC docs** (collapses orthographic-only del/ins
   pairs + strips phantom ins-wraps-del wrappers).
3. `reorder_definitions.py` — definitions sorted alphabetically by English term
   (script auto-detects when no definitions section exists and exits cleanly).
4. `quality_check.py --verbose --aux-dir <workdir>/final` — zero issues reported.
   **Rev12: `--aux-dir` is mandatory** so quality_check scans `numbering.xml`,
   `headerN.xml`, `footerN.xml`, and `comments.xml` for source-language remnants.
5. `repack_docx.py --paragraphs <paragraphs.json>` — bundles output. **Auto-runs
   `lexicon_compliance.py --stage pre-repack` and `validate_apply.py --strict` before
   bundling**, scrubs every U+200B from the prose parts, and reads the archive back BEFORE
   delivery: a surviving U+200B or a source-language remnant refuses it, and so does a
   blocking finding of the delivered-document check (`validate_apply.py --delivered`).
6. Any document-specific patches re-applied (e.g. numbering suff fixes).

**Conditional — run only if the trigger applies:**

7. *(if source has tracked changes)* `coalesce_fragmented_tcs.py` — character-fragmented
   TC clusters coalesced in paragraphs.json (Step 3b, before translation).
8. *(if numbering.xml exists)* `translate_numbering.py` — numbering format strings
   translated (Step 8a).
9. *(whenever headers or footers carry text)* `translate_headers_footers.py`
   (Step 8b).
10. *(if `word/comments.xml` exists)* `translate_comments.py` — comments translated
    (Step 8c).
11. *(whenever footnotes or endnotes carry text)* footnotes/endnotes translated from
    `footnotes_translations.json` / `endnotes_translations.json` (regex-only approach;
    Step 8d).

The skill enforces every applicable item. Steps 1, 2, 3, 4, 5, 6 run every time. Steps
7-11 fire only when their trigger applies. **This is not opt-in.** The checks are
mandatory anti-drift gates that prevent skipping work between rebuilds.

**Why the list is mandatory.** Steps in the conditional block have been skipped in
past rebuilds, causing definition-ordering, numbering, header/footer, comment, and
calque-drift defects that were already fixed in the skill but not re-executed. When
rebuilding after a bug fix, it is tempting to run only the changed step and repack —
but **all applicable steps must be re-run** because each step writes to the XML file
and a fresh extraction from the source .docx resets every previous modification.

### Step 10: Repack into .docx

*[Internal compliance check — do not echo or paraphrase to the user. Re-read every rule in this step before executing. Do not deviate from any line of the skill. Do not bundle work, skip checks, or "interpret for efficiency" — every prior deviation has produced output below the quality the skill is designed to deliver. The skill's hard gates block deviations anyway; complying upfront is always faster than running into a gate and re-authoring paragraphs.json.]*

Use the Python repack script to build the output .docx. **Do not use shell `unzip` + `zip`
commands** — they create directory entries and case conflicts (`customXml/` vs `customXML/`)
that cause Word on Windows to refuse to open the file. The repack script copies the original
ZIP structure byte-for-byte, replacing only the modified XML files:

```bash
python <skill-path>/scripts/repack_docx.py \
  <original_source_language>.docx \
  <workdir>/final/word/document.xml \
  <output>.docx \
  --paragraphs <workdir>/paragraphs.json \
  --numbering <workdir>/final/word/numbering.xml \
  --headers-footers-dir <workdir>/final \
  --comments <workdir>/final/word/comments.xml \
  --footnotes <workdir>/final/word/footnotes.xml \
  --endnotes <workdir>/final/word/endnotes.xml \
  --glossary <workdir>/final/word/glossary-document.xml
```

**Only when the target declared at Step 1c is not English**, the command is the same. Repack marks the file as being in the
target language and refuses a sentence left in English; at Step 11b, read "English" as the target language, the order of
the definitions included.

`--paragraphs` is **REQUIRED**: it enables the auto-run pre-bundle
`validate_apply.py --strict` check that catches token drift introduced by
post_process / strip_noop / reorder_definitions between Step 5 and the pre-bundle gate inside Step 10.
**Omitting it no longer skips that check — the repack refuses and writes no `.docx`.**

*Three passages used to disagree about this, and the code settled it the wrong way.*
The mandatory-items list above already carried that invocation as unconditional, and
`SKILL.md` already called `validate_apply` mandatory pre-repack — while these two
lines called the flag only "strongly recommended", so a reader could not tell whether
the gate was required. Omitting one optional-looking flag removed a mandatory check
and printed a warning nobody had to act on.

**TWO of the flags are not optional, and the second one is conditional rather than
always-on.** The rest are optional in CLI terms — include each only if the corresponding
step produced a translated file:

- `--paragraphs` — **ALWAYS REQUIRED**; the repack refuses to bundle without it
- `--glossary` — **REQUIRED WHENEVER THE ORIGINAL CARRIES A TEXT-BEARING
  `word/glossary/document.xml`**; the repack refuses in that case and writes no `.docx`.
  Step 8e produces the file. If the part needs no translation, pass the original part —
  see Step 8e
- `--numbering` — if Step 8a produced translated `numbering.xml`
- `--headers-footers-dir` — if Step 8b produced translated `headerN.xml` / `footerN.xml` files
- `--comments` — if Step 8c produced translated `comments.xml`
- `--footnotes`, `--endnotes` — if Step 8d produced translated footnotes/endnotes

> **Why the glossary blocks where the other four only warn, which is a real difference in
> this script.** For `numbering`, `comments`, `footnotes` and `endnotes` the repack checks
> the **workdir**: a translated file sitting there with its flag missing means the work was
> done and the flag forgotten, so a warning has something to point at. The glossary check
> reads **the original**, because nothing in the workdir would exist — the part has no
> translation step anyone knew to run. Warning was the control that failed: the part has
> shipped byte-identical and untranslated, with neither the run log nor the delivery note
> mentioning it. The way out is always available: pass `--glossary`.

The script also automatically:
- Leaves `word/settings.xml`'s track-changes setting as the source has it: on where the source
  records changes, so a reviewer's next edit is recorded too; never added where it does not
- Skips ZIP directory entries (which cause case-sensitivity problems on Windows)
- Verifies ZIP integrity and checks for case conflicts — **both of these now BLOCK.**
  The archive is built in memory and written to the delivery path once, only if both
  pass; if either fails, nothing is written and the repack exits 1. A file Word cannot
  open is therefore never left at the delivery path, and a run that produced one can
  no longer report success. It is never renamed into place: a security agent that ends
  any process renaming a Word file is common on managed machines
- **Scrubs every U+200B** (zero-width space) from the character data of every prose
  part — `word/document.xml`, comments, footnotes, endnotes, the glossary, every
  `header*.xml` / `footer*.xml` — whichever source the part came from. The ZWSP device
  is right while the pipeline runs and a defect in the deliverable, so it is removed
  here and never forbidden earlier. A U+200B inside an attribute value is in no reading
  and is left alone.
- **Blocks on a source-language remnant, BEFORE the file is written.** The
  source language is the one declared at Step 1c, cross-checked against the ORIGINAL
  `word/document.xml` — a mismatch is a WARNING naming both, and the declaration is
  used — and every prose part of the archive is scanned with the marker lists
  `apply_translations_textmatch.py` uses. A hit REFUSES delivery — exit 1, nothing
  written — unless its class is declared advisory in
  `source_language_markers.py`, where it prints a WARNING instead: `convention` (an
  English word), five company-form nouns that sit inside kept registered names, CJK
  characters, and six kept names the lexicons tell you to write (e.g. "Agenzia delle
  Entrate"), each citing its lexicon row. A remnant in comments, footnotes or a header
  usually means that part was not wired into this repack: pass its flag. A declared
  language the skill does not support says NOT SUPPORTED and the block does not run;
  with nothing declared the block scans the language it detects in the original, still
  refuses on what it finds, and says NOT SUPPORTED instead of clean. A faithful
  text refused by a wrongly scoped marker is `SKILL.md` rule 5a's case — never alter
  the translation to satisfy it.
- **Runs the delivered-document check on a check copy, BEFORE the file is written.**
  The archive is built in memory, so it is written once to a fresh temporary folder,
  read by `validate_apply.py --delivered` against `paragraphs.json` and the original,
  and deleted with its folder — never renamed. Only if it passes is the `.docx`
  written to the delivery path.
- **Rule 5b's way out, and the only one: `accepted_consequences.json` beside the notes.**
  Where a blocking finding is RIGHT and your attempts at repair, at most five, have found no compliant one
  (`SKILL.md` rule 5b, all four conditions), write `{"accepted": [ ... ]}` in the folder
  holding `paragraphs.json`, one entry per finding: `idx` for a body finding, or `part`
  with `id` for a side part (`part` `document` for an anchor finding), its `class` and
  `shape` exactly as the check prints them, `attempts` from 1 to 5, and the block's other
  four lines as the keys `check`, `consequence`, `where` and `reader must`. Repack then
  delivers and prints its ACCEPTED CONSEQUENCE block for each entry — copy every block
  into the delivery notes, item 4, and tell the user in plain words what is wrong, where, and what
  to do. **Accepted is never satisfied.** An entry naming no
  blocking finding is stale and refused, on a clean delivery too; a finding no entry
  names still blocks; a malformed entry, or a check that examined nothing, refuses; and
  no flag switches the check off.
- **What a `layout` finding asks of you.** The check's class `layout` names a device on
  the page that the English may have lost. **Three shapes BLOCK:** `width-char`, full-width
  padding the source has and `en` dropped — keep it in `en` and re-run from Step 5;
  `exact-clip`, a run grown in a line of exact height, so its glyphs can be cut off —
  re-run from Step 5, and if it stays, rule 5b; `ruby`, a reading set over its base, which
  apply cannot rebuild (extraction names it under RUBY ANNOTATION) — rule 5b always, the
  reader told the reading now sits beside its base; a loss no paragraph accounts for is
  named with `"part": "document"`. These three are the only `layout` shapes an entry may
  name. **Eight shapes are COUNTED and never block:** `tab-position`, `empty-run`,
  `cantsplit-table`, `keep-chain` (paragraphs kept together, which move whole), `tab-column`
  (a label wider or narrower past a tab stop, so its value can stand in another column)
  and `short-tail`, devices only a rendered page can judge, and
  `comment-range` and `link`, a comment or a link that lost its words: name its `source_run` in Step 4 and re-run from Step 5,
  once; only if that fails, record what you tried and tell the user. Repack prints
  them after the write as PAGES TO LOOK AT — copy that block into the delivery notes, item
  3, and tell the user of those where a reader would want to act; an entry naming one is stale and refused. Nothing in this skill repairs a layout
  device: tab stops, page breaks and table properties stay as the source has them. **And the
  English is never re-worded for layout** — not shortened, not left unexpanded: a stretched or
  overlong line is one of those places to look at.

> **Do not append aux files to the .docx after repacking with a hand-rolled `zipfile.writestr`.**
> Earlier versions of the skill recommended doing that. It works *only* if the source XML was
> produced by a namespace-safe translator. If it was round-tripped through ElementTree, it
> has mangled prefixes (`ns1:`, `ns2:`, etc.) and Word will show an "unreadable content"
> error. Always route aux files through the repack flags above, which expect the output of
> `translate_comments.py` / `translate_headers_footers.py` / `translate_numbering.py`.

### Step 11: Validate

*[Internal compliance check — do not echo or paraphrase to the user. Re-read every rule in this step before executing. Do not deviate from any line of the skill. Do not bundle work, skip checks, or "interpret for efficiency" — every prior deviation has produced output below the quality the skill is designed to deliver. The skill's hard gates block deviations anyway; complying upfront is always faster than running into a gate and re-authoring paragraphs.json.]*

#### Step 11a — Diligence audit — MANDATORY (rev40)

Before doing the visual checks below, run the diligence audit. This single script orchestrates the artifact-level evidence that all 11 steps actually ran and produces a one-shot PASS / WARN / FAIL report. Catching skipped steps here costs seconds; catching them after delivery requires re-running parts of the pipeline.

```bash
python <skill-path>/scripts/verify_diligence.py <workdir> \
    --orig-docx <original_source>.docx \
    --docx <workdir>/final.docx \
    --variant us \
    --mode workspace
```

**Pass `--mode workspace`: it declares that Step 1a's three tests passed.** Leave it out and the audit warns that nobody said so — go back and run them. `--mode chat` declares a session that lacks one of the three, and it is a FAIL: the skill stops there at Step 1a, so do not deliver what such a run made. The script cannot test this for you; pass what Step 1a found, never a guess.

**The report is for you, not for the user: never paste it or summarize it to them.** Fix what it names; what the user must know goes into the short note in the chat (`SKILL.md`, "The note to the user, and the delivery notes").

The script audits:
- **Step 1a** — the session was declared able to do the work: PASS on `--mode workspace`, WARN when nothing was declared, FAIL on `--mode chat`.
- **Step 1c** — `source_language.json` declares the source language: PASS when it is one this skill supports, WARN when it is not (no script could look for text left in it, so read the output yourself), FAIL when it is missing or unreadable (every language-dependent check then ran on a guess).
- **Step 4 + 4b** — `paragraphs.json` exists, `.validate-state.json` shows every translated paragraph was validated, no batch exceeded the 35-paragraph cap (or set `accept_large_batch`).
- **Step 5** — `final/word/document.xml` exists and is non-trivially sized (apply ran).
- **Step 8** — every aux file present in the source (`numbering.xml`, `header*.xml`, `footer*.xml`, `comments.xml`, `footnotes.xml`, `endnotes.xml`) has a translated copy in `<workdir>/final/word/`.
- **Step 9** — `quality_check.py` re-runs against the final document and exits 0. Includes `--aux-dir` and `--with-source` automatically, and `--original` whenever you pass `--orig-docx`.
- **Step 10 + 11** — final `.docx` exists, opens as a valid ZIP, contains `word/document.xml`.

Exit codes: `0` PASS (deliver), `1` WARN (review and proceed if intentional, or pass `--strict` to treat as FAIL), `2` FAIL (a step was clearly skipped — fix before delivery), `3` script-integrity check failed (re-install the skill).

**This is not a substitute for the visual checks below.** It is a coverage audit — it confirms the *artifacts* of each step exist; the visual checks confirm the *quality* of those artifacts. Run both. If diligence reports FAIL, do NOT skip ahead to delivery — fix the missing step first.

If `--variant uk` was used at Step 6, pass `--variant uk` here too — otherwise US-spelling false positives will fire in the quality_check re-run.

#### Step 11b — Visual checks

Verify:
- No "unreadable content" error on open
- **No spurious tracked changes** — the source's own revisions are all there, a redline's
  translated (Step 3b may merge its fragments), and no others: no "Changed to English (UK)"
  annotations, track changes on or off as in the source
- **Title and heading text fits within page margins** — cover-page titles in particular
  must not overflow the right margin (check visually or verify that the translated title
  is not significantly longer in character count than the source)
- Clause numbering matches the original (1, 1.1, 1.2, 2, 2.1, etc.)
- Sub-clause headings at correct indentation level
- Body text does NOT have auto-numbering
- Defined terms are **bold**
- Definitions in alphabetical order by English term
- No source-language text in substantive content (including table cells, signature blocks, form fields)
- **No source-language text in page headers or footers** — check signature blocks, draft watermarks, and role labels in footers (these appear on every page and are highly visible)
- Each Schedule/Annex starts on a new page
- **Each paragraph under repack's PAGES TO LOOK AT** — look at its page where you can
  render the document; the block goes into the delivery notes, item 3, either way; tell the user where a reader
  would want to act; never re-word the English to fit the line

## Internal compliance check — 10-repack-and-validate

Confirm each item once the step it names has run, one naming no step at the first step's close:

- [ ] You completed the MANDATORY PRE-REPACK CHECKLIST in full
- [ ] You ran `repack_docx.py` and let it auto-invoke validate_apply --strict and the delivered-document check
- [ ] You ran `verify_diligence.py` at Step 11a and it reported OVERALL: PASS (or WARN with all warnings reviewed and intentional)
- [ ] You ran Step 11b visual validation and reviewed any token-mismatch findings
- [ ] You copied repack's PAGES TO LOOK AT block, where it printed one, into the delivery notes, item 3
- [ ] After Step 11b: `delivery_notes.md` is in the working folder and went to nobody; the user has the Word file and the short note in
      the chat: every known fault in it, at most three points unless there are more faults, nothing about the run
- [ ] No remnant scan, no validate_apply drift, was suppressed by overriding flags

If any check is uncertain, STOP. Re-read this file. Do not proceed.

