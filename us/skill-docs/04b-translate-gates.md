> **Pre-flight.** You should be entering this step having completed the previous step. **SKILL.md governs every step's discipline; if you have not read SKILL.md in full this session, STOP and `Read('SKILL.md')` before continuing.** Hard Rules from SKILL.md apply to this step too. **The same discipline applies in every session, with a task list or without one — do not skim this step doc, do not bundle batches, do not skip the per-step Internal compliance check at the bottom.** **If this turn began from a compacted transcript, the compaction summary does NOT count as having read this step doc — `Read()` it now in full before any tool call.**

### Step 4b: Validate translations between batches

`validate_translations.py` runs after **every batch** in Step 4 to catch truncated
translations before the operator moves on. **The last batch is no exception:** Step 5
(`apply_translations_textmatch.py`) re-runs it as a final pass and REFUSES any translated
paragraph no run of yours has validated, or whose English changed after one did, naming each by
idx. Run it after the last batch and again after any later change to `en`, `en_deleted` or
`en_segments`, read its report, then apply.

Per-batch invocation (still required after every batch in Step 4):

```bash
python <skill-path>/scripts/validate_translations.py <workdir>/paragraphs.json
```

Its 35-paragraph cap counts paragraphs with text whose `en` is new since the last run; an empty
entry inside the range does not count. A validated paragraph you rewrite counts again; a
paragraph whose whole text is a tracked deletion counts by its `en_deleted`.

The script reports:
- **PASS**: ratios acceptable — continue.
- **WARN** (exit 1): its last line says which. `possibly incomplete translations` or
  `quoted source phrases not found in en`: review them, re-translate any genuinely
  incomplete; continuing is allowed.
  `N paragraphs without translations` (printed only when nothing else warned):
  expected after every batch but the last, N being the paragraphs later batches will
  translate; after the last batch, translate the missed paragraphs before Step 5.
- **BLOCK** (exit 2): one or more paragraphs are critically short — re-translate before
  proceeding.

**Pre-apply gates and the post-apply token check run automatically inside
Step 5.** `apply_translations_textmatch.py` auto-invokes skill Step 3's read-receipt check, then `validate_en_runs.py`
(definitions-section bold-italic gate) + the final `validate_translations.py` pass
+ `validate_segment_shapes.py` + `validate_reject_all.py` (these two on TC docs only)
at the start, and `validate_apply.py --strict` at the end. The operator runs ONE command (Step 5) and gets all six gates
for free — there is no separate command for them and no flag to skip them.

For a manual pre-flight check before Step 5 — required on a tracked-change document (Step 4): Step 5
stops on the first scan's hits but only prints the second's:

```bash
python <skill-path>/scripts/validate_segment_shapes.py <workdir>/paragraphs.json
python <skill-path>/scripts/validate_reject_all.py <workdir>/paragraphs.json
```

What each gate catches:

* **`validate_segment_shapes.py`** scans `en_segments` pair-wise and
  per-segment for XML-boundary risk shapes — an article or preposition
  in the wrong segment, a digit sitting exactly on a TC boundary, two
  alpha characters colliding across a boundary with no whitespace
  (a seam without whitespace, in any script), a double-space straddling a boundary, an
  ins/del containing only a bare article, an internal camelCase
  collision. Each hit names the rule, points at the offending boundary,
  and suggests the rewrite.
* **`validate_reject_all.py`** reconstructs the accept-all and
  reject-all views from `en_segments` and scans both for mechanical
  readability defects — double articles (`the respective the`),
  repeated words, stranded prepositions, punctuation-then-letter
  run-together collisions, double spaces, empty brackets/quotes, and a
  list of forbidden collocations. Hits indicate an article /
  preposition / whitespace character sits on the wrong side of a TC
  boundary; see the "Reject-all grammar" subsection under Step 4 for
  the rewrite rule.

### Step 4c: Resolve broken cross-references

Source `.doc` files often contain broken field codes that render as "Error: Reference
source not found" in Word and survive into the translation if not addressed. Scan
`paragraphs.json` for any `text` field containing this string (or its source-language
equivalent). For each occurrence:

1. **Identify the intended target from context.** In definition paragraphs the pattern
   is "`[Defined Term]` has the meaning set out in Section Error: Reference source not
   found" (US default) / "...in Clause Error: Reference source not found" (UK) — the
   target section is usually inferable from the term itself (e.g. "FAC" → the Final
   Acceptance section, "Liquidated Damages" → the delay damages section).
2. **Replace in the `en` field only** with the correct section number (e.g. "Section 8.1"
   under US default; "Clause 8.1" under --variant uk).
   Do NOT modify the `text` field — text matching depends on it staying intact.
3. **RE-DERIVE `en_runs` FOR THAT PARAGRAPH — MANDATORY, and it is the step this instruction
   used to omit.** Replacing a 33-character error marker with a 3-character section number
   makes `en` 30 characters shorter, so **every `en_runs` offset after the edit now points at
   the wrong characters** and the last span's `end` points past the end of the string. Rule 3
   of Step 4 requires `en_runs` on every definitions paragraph, and a broken cross-reference
   in a definition is the common case — so this is the usual situation, not an edge case.
   Re-measure each span against the `en` you now have, so that the last span's `end` equals
   the length of `en`.
   **Do NOT simply pull the last offset back to the end of the string.** That repairs the tail
   and leaves the interior mis-sliced, which puts the emphasis on the wrong words and blocks
   Step 6. **Apply refuses an out-of-range offset rather than clamping it**, and the block
   names the paragraph.
4. **If the target is genuinely ambiguous**, render the error marker as
   "[cross-reference to be confirmed]" rather than carrying forward the raw error text.

### Step 4d: Lexicon compliance scan (pre-apply) — MANDATORY

Run the automated lexicon-compliance scan against `paragraphs.json` before
applying translations onto the document XML. The scan enforces its own rule
table, each rule citing a lexicon, flagging any
calques or hard-rule violations that slipped into the `en` / `en_deleted` /
`en_segments` fields during drafting.

```bash
python <skill-path>/scripts/lexicon_compliance.py <workdir>/paragraphs.json --stage pre-apply
```

The script reads the source language you declared at Step 1c (`source_language.json`
beside `paragraphs.json`). A language the skill does not support runs every
language's rules, none of them written for it, and the scan says NOT SUPPORTED
instead of PASSED; with nothing declared it guesses, and says NOT SUPPORTED too —
declare the language and re-run. `--language <name>` overrides the declaration; `--language none` applies only
the language-agnostic rules. Exit code 0 = no blocking violation, 1 = blocking
violations, 2 = I/O error.

**Do not proceed to Step 5 while the script exits 1.** For every blocking
finding:

1. Read the finding: it names its lexicon and the correct rendering.
2. If it cites a reference lexicon, check the rendering against its Avoid row.
3. Patch the `en` (and `en_segments` if applicable) in `paragraphs.json`.
4. Re-run the compliance scan until it exits 0, **but at most five times — see the
   bound below.**

**THE REPAIR LOOP IS BOUNDED AT FIVE ATTEMPTS.** "Until it exits 0" is not a
licence to loop for ever, and some findings have no compliant repair at all: the
lexicon may offer no rendering that is both correct and permitted, in which case
patching `en` again cannot succeed however many times you try. **An attempt is one
change followed by one re-run; re-running without changing anything is the same
attempt.** If the scan still exits 1 after the fifth attempt, do not make a sixth —
go to `SKILL.md` rule **5b**, satisfy its four conditions, record the
consequence in the delivery notes and tell the user in plain words. **Check rule 5a first:** if the finding is a
false positive, the remedy is to fix the check, not to use 5b.

Warnings are printed but do not block — review them for context-dependent
false positives (e.g. an intentional reference to a statute using "Article N").

**Only when the target declared at Step 1c is not English: the scan has no rule to apply, so you read a second time.** Run
it all the same: it says NOT SUPPORTED and exits 0. No script judges wording in the target language, so this reading is
MANDATORY and takes the place of every check that did not run. After the last batch and before Step 5, read each
paragraph beside its English, at most 35 at a time, for:

1. anything left out, added or turned round: a party, a "not", a figure, a date, a condition;
2. one English term in two renderings, a defined term first of all, or two terms in one;
3. a phrase that only copies the English, which a lawyer in the target country would not write;
4. agreement: gender, case, number, verb;
5. the forms of Step 3's table: dates, amounts, quotation marks, clause words, capitals;
6. English left standing that is not a name.

Correct `paragraphs.json`, and run `validate_translations.py` again over what you changed. Translate every paragraph it
names as LEFT AS THE ENGLISH SOURCE, unless that is a name: Step 10 refuses most English sentences left behind, not all.

### State file (`.validate-state.json`) note
`validate_translations.py` writes a state file in the workdir to enforce
the per-batch cap and to audit batch coverage. Two operational notes:

1. **NEVER delete or edit the state file.** To re-validate, leave it in
   place and run the validator: it sees every paragraph whose English
   changed. If you genuinely need to start the count again, or the validator
   says the file cannot be read, run it once with `--reset`: the record is
   emptied, the reset stays in its history, and Step 11a names it as a WARN
   for you to confirm. Then validate every paragraph again, 35 at a time.
2. **The state file is document-scoped.** Each document gets its own
   workdir; the state file lives there. When you start a new document,
   the new workdir gets a new state file. Do not copy the state file
   from one document's workdir to another.

## Internal compliance check — 04b-translate-gates

Before moving to the next step, confirm:

- [ ] You ran `validate_translations.py` after each batch, the last one included (mandatory; Step 5 refuses otherwise)
- [ ] You resolved any cross-references flagged by Step 4c
- [ ] You ran the lexicon-compliance scan (Step 4d) and acted on any hits
- [ ] Only out of English: you did the second reading of Step 4d over every paragraph, and corrected what it found
- [ ] You did NOT skip a gate by passing override flags

If any check is uncertain, STOP. Re-read this file. Do not proceed.

**Next:** `skill-docs/05-apply.md`
