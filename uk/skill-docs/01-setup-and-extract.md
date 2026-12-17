> **Pre-flight.** You should be entering this step having completed the previous step. **SKILL.md governs every step's discipline; if you have not read SKILL.md in full this session, STOP and `Read('SKILL.md')` before continuing.** Hard Rules from SKILL.md apply to this step too. **The same discipline applies in every session, with a task list or without one — do not skim this step doc, do not bundle batches, do not skip the per-step Internal compliance check at the bottom.** **If this turn began from a compacted transcript, the compaction summary does NOT count as having read this step doc — `Read()` it now in full before any tool call.**

### Step 1: Set up and unpack

*[Internal compliance check — do not echo or paraphrase to the user. Re-read every rule in this step before executing. Do not deviate from any line of the skill. Do not bundle work, skip checks, or "interpret for efficiency" — every prior deviation has produced output below the quality the skill is designed to deliver. The skill's hard gates block deviations anyway; complying upfront is always faster than running into a gate and re-authoring paragraphs.json.]*

#### Step 1a — Test what this session can do — MANDATORY

The skill needs three things of a session, wherever it runs — on the user's computer, in the cloud, started from a
phone. **Test each one; never infer it** from the app's name, from a list of tools or from an earlier session. Do it
before anything else in this step, in the workspace where Step 1b will run the scripts.

**1. A shell that runs the scripts.**

```bash
mkdir -p <workdir>
python <skill-path>/scripts/extract_paragraphs.py --help
echo "<a word you choose now>" > <workdir>/session_check.txt
```

It passes when the script prints its `install verified` line and its usage. A `FILE INTEGRITY CHECK FAILED` banner is
a cut install, not a missing shell: re-install, as Step 1b says. If it stops on a missing Python package, install the
package and run it again.

**2. A working folder that persists.** In a SEPARATE command, once the first has returned, read the word back:

```bash
cat <workdir>/session_check.txt && rm <workdir>/session_check.txt
```

It passes when your word comes back. If it does not, try once more in another folder the session offers.

**3. A way to hand over the finished `.docx`.** Either one counts fully: a tool that sends the user a file or offers it
for download, loaded and ready to call — a session with no computer folder attached passes on that tool alone — or a
folder the user chose, in which you have just written a small file, read it back and deleted it.

**All three pass: go on, and tell the user nothing about the tests.** The user reads one line, `SKILL.md`'s own, posted
now and not before: **"Understanding of skill discipline is confirmed, now initiating translation process."**
At Step 11a pass `--mode workspace`.

**One missing: STOP.** Make no other tool call for the translation. Post this to the user, keeping in the brackets only
what is missing, and end there:

> I cannot translate this document in this session: it has no [way to run the skill's scripts / working folder that keeps files between steps / way to hand you the finished Word document]. The skill's checks run on real files, so a translation typed into the conversation would skip every one of them. Please start a session in which Claude can run code and create files, with a folder connected if you have one, and ask me again there.

**Never translate in the chat instead: not a part, not a sample, not "for now".** **And never decide this silently,
either way:** the user reads the one line or the stop, every time. Test once per session, not once per document — and
again if the workspace restarts, because its files may be gone.

**Where the session has a task-list tool, make the list now, the eleven steps, one entry each,** and close an entry
only when that step's Internal compliance check is confirmed. Where it has none, every step and every check binds just
the same.

#### Step 1b — Set up workdir and convert source

**THE ACCEPTED INPUT — declared here, once, and refused at admission.** The skill translates a Word
`.docx` whose body holds **at most 1,000 paragraphs**; a legacy `.doc` is accepted once converted below.
`extract_paragraphs.py` — Step 2, the first script that reads the original on every run — refuses
anything else **before it reads a single paragraph**, exits 2, and says what to do:

| refused at admission | what to do |
|---|---|
| **not a Word document** — a PDF, an image, a spreadsheet, a legacy `.doc` not yet converted, a Word file saved under another extension or as Strict Open XML | convert it to an ordinary `.docx` first: a legacy `.doc` as below, a PDF by converting it (by OCR if it is a scan), anything else by saving it as `.docx` in Word |
| **password-protected** — an encrypted package, which nothing can read | open it in Word with its password, remove the password and save it again as `.docx` |
| **macro-enabled** — a `.docm`, or any package carrying a macro project | save it as `.docx` in Word, which leaves the macros behind |
| **image-only** — a body with pictures and no text, almost always a scan | OCR it to a `.docx` with real text first |
| **over 1,000 paragraphs** — every paragraph mark counted, empty ones included | split it into documents of at most 1,000 paragraphs — at a schedule or annex boundary where there is one — and translate each |

**A refusal is the gate doing its job: fix the input as it says and run the skill again.** Never work
around it, and never build the English document outside the pipeline instead — a scanned deed once went
through that way,
and every gate after this one was bypassed.

**If a script fails with `SyntaxError`, `NameError`, or prints a `FILE INTEGRITY CHECK FAILED — script truncated` banner, the install copy was truncated during marketplace transfer.** The packaged `.skill` / `.zip` archive is intact; only the local install was cut. Re-install the skill from the archive. The integrity check runs at every CLI invocation of apply / extract / validate scripts, so truncation is caught at the start of any step rather than failing mysteriously partway through. Do not work around an integrity-check failure by editing the script — re-install the archive instead. **The check also covers every other file of the skill** — the step documents, the references and the sub-lexicons, which cannot check themselves: before it reads its arguments, `extract_paragraphs.py` compares each installed file with the skill's `manifest.json` and, if any is cut, changed or missing, prints `FILE INTEGRITY CHECK FAILED — the install does not match its manifest`, names the files and exits 3 — the same STOP and the same remedy: re-install. On success it prints one `install verified` line. It cannot repair a cut install; it only shows one.

**Work in the session's own workspace; deliver to the user's folder.** Where you reach the user's folder through a
bridge or another machine's shell, copy the source into the session's own workspace, put `<workdir>` and run every
script there, and copy the finished `.docx` back at the end. Through a bridge a script can hit the shell's time limit
and stop with nothing written: that is a step not run, never a step to skip — run it again in the workspace.

```bash
mkdir -p <workdir>
```

If the input is `.doc`, convert first:
```bash
python <docx-skill-path>/scripts/office/soffice.py --headless --convert-to docx --outdir <workdir> <input>.doc
```

The wrapper, in `mnt/.claude/skills/docx/scripts/office/`, hands its arguments to LibreOffice unchanged; it
writes the input's name, ending `.docx`, into `<workdir>` — the `<converted>.docx` below.

**After `.doc` → `.docx` conversion:** LibreOffice may introduce revision markup (`<w:ins>`,
`<w:del>` elements) that was not visible in the original `.doc`. These conversion artifacts
will appear as tracked changes in the translated output. Run the conversion cleanup script
FIRST WITHOUT A FLAG — it only reports: the tracked-change counts, the authors and its verdict,
the file unchanged:

```bash
python <skill-path>/scripts/clean_conversion_artifacts.py <converted>.docx
```

Read the verdict. **Only where it says conversion noise**, run it again with `--clean`, which
accepts insertions (unwraps `<w:ins>`, keeping content), removes deletions (strips `<w:del>`
entirely) and removes move markers:

```bash
python <skill-path>/scripts/clean_conversion_artifacts.py <converted>.docx --clean
```

Where it says the file looks like a redline, or the original intentionally contains tracked
changes, do not clean it: translate it with its tracked changes. Decide from the verdict and
the document, never from the file's name.

**Do not** strip revision markup during the apply step (Step 5) — that would destroy
intentional tracked changes in documents that have them.

#### Step 1c — Declare the source language — MANDATORY

Name the language the document is written in, once, before anything reads it:

```bash
python <skill-path>/scripts/source_language_markers.py --declare <language> <workdir>
```

`<language>` is the language's English name in lower case — `dutch`, `italian`, `norwegian`.
Take it from the user's request or from the document itself, never from a script's guess. The
command writes `<workdir>/source_language.json`, beside where `paragraphs.json` will be, and
**every language-dependent check reads it**: the lexicon scan at Step 4d and before repack,
the source-language scan at Step 5, the remnant checks at Step 9 and the remnant block at
Step 10. Repack cross-checks it against the original and warns, naming both, on a mismatch.
Declared the wrong language? Run the command again with the right one; it replaces the file.

The command says whether the language is one of the eleven this skill supports. **If it says
NOT SUPPORTED, the run goes on** — translate with the English reference lexicons alone
(Step 3) — but every language-dependent check will say NOT SUPPORTED and cannot rule, so no
script can find text left untranslated: read the output for it yourself. A source already in
English opens the variant-conversion mode, below. **Without a declaration every one of those checks falls
back to a guess** — which has named Norwegian as Polish and English as Portuguese — and says
NOT SUPPORTED rather than CLEAN or PASSED.

**A SOURCE ALREADY IN ENGLISH OPENS THE VARIANT-CONVERSION MODE.** When the user wants an English
document in UK or US English — *"give me the US version of this English contract"* — declare
`english`: the command records the mode in `source_language.json` beside the language, and says
so. Only that declaration opens it, and only for a document written in English — never a script's
guess and never the look of the text. In the mode, Step 3 reads no language sub-lexicon (none
exists for English) and Step 4 converts instead of translating: each paragraph's `en` is its
source in the delivered variant and nothing else. Every other step, the 35-paragraph batches and
every gate run as for a translation; the language-dependent checks say NOT SUPPORTED or NOT APPLICABLE, there being
no source language for them to look for, and the diligence audit at Step 11 reads the mode.

**Only when the target declared at Step 1c is not English: declare both languages, in one command.**

```bash
python <skill-path>/scripts/source_language_markers.py --declare english <workdir> --into <language>
```

`<language>` is one of the eleven, by its English name in lower case, and the user names it; where nobody did, ask
(`SKILL.md`, "Only when an English document goes into another language"). Read the line the command prints: it must say
`translated INTO <language>`. **Without `--into` the same command opens the variant-conversion mode above**, and the run
then judges everything as English. The checks now look for English left behind. Those that read English wording say NOT
SUPPORTED and the run goes on: that is right here, and it means that no script judges your wording — Step 4d says what
takes their place.

### Step 2: Extract paragraphs with formatting metadata

*[Internal compliance check — do not echo or paraphrase to the user. Re-read every rule in this step before executing. Do not deviate from any line of the skill. Do not bundle work, skip checks, or "interpret for efficiency" — every prior deviation has produced output below the quality the skill is designed to deliver. The skill's hard gates block deviations anyway; complying upfront is always faster than running into a gate and re-authoring paragraphs.json.]*

```bash
python <skill-path>/scripts/extract_paragraphs.py <original>.docx <workdir>/paragraphs.json
```

Note: this script reads directly from the .docx ZIP — no need to unpack separately.

**Critical: multi-w:t runs.** In .doc→.docx conversions, LibreOffice often produces runs
where a clause number and its body text share a single `<w:r>` element, separated by a
`<w:tab/>`: e.g. `<w:t>11.3.1</w:t><w:tab/><w:t>Il 10% del Corrispettivo...</w:t>`.
The extraction script MUST collect text from ALL `w:t` children of each run (not just
the first). Using `r.find('{W}t')` silently drops all text after the first `w:t` —
a data-loss bug that can leave entire commercial clauses (payment milestones, finance
party consent rights) invisible to the translator. The patched script iterates over
all child elements of each `w:r`, collecting text from every `w:t`.
**A tab or a line break: what `text` shows, and what you write in `en`.** A plain
line break (`<w:br/>`) shows in `text` as `\n`: write `\n` in `en` where the
English line breaks; apply turns it back into a break, and without it the lines run
together. A tab (`<w:tab/>`) shows as nothing, a clause number running into its
first word (`11.3.1Il 10%…`): write `\t` in `en` where the tab stood; apply turns
it back into a tab, and without it the tab is lost.
A page break shows as nothing too: write nothing for it. The offsets in `runs` count
`w:t` text alone, never a `\n`; your `en_runs` offsets count every character of
`en`, `\n` and `\t` included.

This creates a JSON array where each entry contains:
- `idx` — paragraph index at time of extraction
- `text` — full paragraph text in the source language (from `w:t` elements — i.e. accepted/visible text, including text inside `w:ins` wrappers but excluding text inside `w:del` wrappers)
- `runs` — array of character ranges with formatting (bold, italic, font, size)
- `style` — paragraph style name
- `en` — to be filled with the English translation
- `en_runs` — optional: explicit formatting instructions for the English text
- `deleted_text` — (TC paragraphs only) the struck-through text from `w:delText` elements inside `w:del` wrappers. Present only when the paragraph contains tracked changes.
- `has_track_changes` — (TC paragraphs only) `true` if the paragraph contains `w:ins`, `w:del`, `w:moveFrom`, or `w:moveTo` markup
- `en_deleted` — to be filled with the English translation of `deleted_text` (see "Tracked-change paragraphs" below)

The `idx` field is assigned during extraction and may not perfectly match the original
document.xml paragraph indices. This is expected and harmless — the apply step matches
by text content, not by index.

#### Footnotes, endnotes, and comments — MANDATORY

A .docx stores footnotes, endnotes, and comments in **separate XML files** alongside
`word/document.xml`:

- `word/footnotes.xml` — footnote content (referenced by `<w:footnoteReference>` in body)
- `word/endnotes.xml` — endnote content
- `word/comments.xml` — comment content (margin annotations)

**These files contain translatable text that the main extraction script does NOT cover.**
If you only extract and translate `document.xml`, footnotes/endnotes/comments will remain
in the source language in the output — a HIGH severity defect.

#### Step 2 completeness check — MANDATORY, and it is the only check that reads the original

`extract_paragraphs.py` reads **one part of the archive**: `word/document.xml`. Every other
part carrying text is captured at a different step. And **every other check in this skill
compares the run against `paragraphs.json` — the file this step has just written** — so a
paragraph extraction never read is invisible to all of them, for the whole rest of the run.

Run this now, before translating anything:

```bash
python <skill-path>/scripts/validate_apply.py <workdir>/paragraphs.json \
    --extraction-completeness <original>.docx
```

It opens the original document independently and reports two things.

**BODY — this must be zero, and the script exits non-zero if it is not.** A body paragraph
present in `word/document.xml` and absent from `paragraphs.json` was not read. Do not
proceed and do not translate around it. Re-run extraction; if the paragraph is still
missing, its container is outside the extraction inventory, which is a defect to report,
not to work around.

**AUXILIARY — at this step this is a WORK LIST, not a verdict.** It names every other part
that carries text, measured by CONTENT rather than by presence, because a part can exist,
be empty and tell you nothing: Word emits `footnotes.xml`, headers and footers for almost
any document, and the old check here asked only whether the file was in the archive. Those
parts are captured and translated at their own steps below and at Step 8.

**Two limits, stated because the report cannot measure either.** It speaks for the `.docx`
you gave it and for nothing before it — **if that file came from a `.doc` conversion,
whatever the conversion dropped was never in it**, so compare the auxiliary inventory
before and after conversion if you need that answered. And it reports paragraph indices and
lengths, never text, so its output is safe to paste into a note to the user.

**Re-run it with `--strict` before repacking.** By then a capture is supposed to exist for
every part it named, and `--strict` turns the auxiliary work list into a verdict.

#### Capturing the auxiliary parts

For each file that exists and contains substantive text (footnote IDs -1 and 0 are standard
empty separator/continuation entries — skip those), extract paragraphs using the same
approach as for `document.xml`: find all `<w:p>` elements, collect `<w:t>` text from all
runs. Store them in a separate JSON file per XML — `footnotes_capture.json`, `endnotes_capture.json`,
`comments_capture.json` — with the same structure as `paragraphs.json`: whole paragraphs of source
text, which is what the completeness check above reads.

**A capture is not the file Step 8 takes.** Step 8c reads `comments_translations.json`, each comment's
ID to its English; Step 8d reads `footnotes_translations.json` and `endnotes_translations.json`, each
source text to its English. Write those at Step 8, and keep both.

**Translate these at Step 8**, subject to the same 35-paragraph batch limit. Hold to it yourself:
`validate_translations.py` runs on `paragraphs.json` only and cannot count them.

## Internal compliance check — 01-setup-and-extract

Confirm each item once the step it names has run, one naming no step at the first step's close:

- [ ] **Step 1a:** you tested all three — shell, persisting folder, hand-over — and only then posted the one
      confirmation line; or one was missing, and you stopped with its message and translated nothing
- [ ] **Step 1b — N/A for a `.docx` source:** you converted the `.doc` with soffice, NOT pandoc, and ran
      `clean_conversion_artifacts.py` first with no flag, read its verdict, and ran it with `--clean` only
      on conversion noise — on a redline you skipped it
- [ ] **You declared the source language at Step 1c** — `source_language.json` is in the workdir,
      and you noted whether the command called it supported or NOT SUPPORTED — or, for a source
      already in English, that it opened the variant-conversion mode
- [ ] Only out of English: the declaration printed `translated INTO <language>`, the language the user named
- [ ] You produced `paragraphs.json` with `extract_paragraphs.py` (Step 2)
- [ ] **You ran `validate_apply.py --extraction-completeness` (Step 2) and its BODY count is zero.**
      A non-zero body count means extraction did not read a paragraph, and nothing later in
      the run can discover that — every other check baselines against the file this step wrote
- [ ] You noted the auxiliary parts it listed (Step 2), so each has a capture before repack
- [ ] You did NOT manually edit document.xml or skip Step 1's integrity check
- [ ] **If this is your second or later document this session:** you re-`Read('SKILL.md')` and you will re-`Read()` each step file as you arrive at it; you did NOT skip the per-document refresh on the assumption that the previous document's reads are still active

If any check is uncertain, STOP. Re-read this file. Do not proceed.

**Next:** `skill-docs/03-lexicons-and-segments.md`
