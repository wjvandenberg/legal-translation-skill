"""verify_diligence.py — Step 11 final discipline-adherence audit.

Runs at the end of the pipeline and produces a single PASS/WARN/FAIL summary
across the 11 skill steps. Catches *skipped-step* failure modes that the
earlier auto-invoked gates do not surface as a single end-of-pipeline report:

  - Step 1a       the session was declared able to do the work (--mode
                  workspace) PASS; nothing declared WARN; --mode chat, a
                  session lacking a shell, a folder that persists or a way
                  to hand over the file, FAIL
  - Step 1c       the source language was declared (source_language.json
                  beside paragraphs.json): supported PASS, and English with
                  the variant-conversion mode recorded PASS; declared but not
                  one this skill supports WARN, since no script could look
                  for untranslated text in it; missing or unreadable FAIL,
                  since every language-dependent check then ran on a guess
  - Step 4 + 4b   per-batch validation actually invoked, every DECLARED
                  paragraph (source text and English, changed or kept as
                  the source) is in `validated_indices`, no batch exceeded 35
  - Step 5        apply ran (final/word/document.xml exists and non-empty)
  - Step 6        post-process ran (heuristic: document.xml has been modified
                  since paragraphs.json — i.e. apply or post-process touched it)
  - Step 8        if source has aux files (numbering / header* / footer* /
                  comments / footnotes / endnotes), translated copies exist
                  in <workdir>/final/word/
  - Step 9        quality_check.py runs clean on the final document.xml
                  (re-runs internally, with --aux-dir, with --variant us by
                  default — pass --variant uk if Step 6 used --variant uk)
  - Step 10/11    repacked .docx exists if path passed via --docx

This script does NOT verify operator *reasoning* (lexicon priority, calque
drift, segment-grammar choices) — those classes of defect are caught by
their dedicated validators (validate_reject_all, validate_segment_shapes,
lexicon_compliance). What it catches is the *skipped step* class: silent
omissions where the operator went from Step 4 directly to Step 10 without
running validate_translations, or skipped Step 8 entirely, or never ran
quality_check.

Exit codes:
  0 — all checks PASS
  1 — at least one WARN (recoverable; review and proceed if intentional)
  2 — at least one FAIL (a step was clearly skipped — fix before delivery)
  3 — script-integrity check failed (re-install the skill)

Usage:
  python verify_diligence.py <workdir> [options]

Options:
  --workdir          (positional) The workdir containing paragraphs.json,
                     .validate-state.json, and final/word/document.xml.
  --docx <path>      Path to the final repacked .docx (Step 10 output) for
                     existence + size checks. Optional.
  --orig-docx <path> Path to the ORIGINAL source .docx, used to detect which
                     aux files Step 8 should have produced. Optional but
                     recommended — without it, the aux-file Step 8 check
                     is skipped (reported as N/A).
  --variant {uk,us}  Target English variant for the internal quality_check
                     re-run. Default us.
  --mode {workspace,chat}
                     What Step 1a's three tests found. workspace: the scripts
                     run, the working folder persists, the file can be handed
                     over. chat: one of the three is missing, which FAILS, as
                     the skill does not translate in such a session. Left out,
                     the audit WARNS that Step 1a was never declared. This
                     script cannot test a session; it records the finding.
  --strict           Treat WARN as FAIL (no recoverable warnings allowed).
  --report-only      Produce the report but always exit 0 (for end-of-run
                     summary even if some categories warn).
"""
import os
import sys
import json
import argparse
import subprocess
import zipfile
import xml.etree.ElementTree as ET   # READING only, never to write OOXML

def _check_self_integrity():
    """Detect install-time truncation by sentinel marker."""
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

# THE DECLARED SOURCE LANGUAGE (branch 12 slice 12b) is read through the one shared reader in
# source_language_markers.py, beside this script.
# NO .pyc INSIDE A SHIPPED TREE: the guard must precede the sibling import (register
# I-18's family; tests/test_no_bytecode_in_tree.py discovers the importers).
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
    from source_language_markers import (read_declared_language, declared_mode, declared_target,  # noqa: E402
                                         TARGET_LANGUAGE, VARIANT_CONVERSION)
except (ImportError, SyntaxError) as _exc:  # deleted, or cut short: a broken install, SKILL.md rule 6
    _sibling_integrity_exit('source_language_markers.py', _exc)


# Severity levels for individual checks. Aggregated per category.
PASS = 'PASS'
WARN = 'WARN'
FAIL = 'FAIL'
NA = 'N/A'

_SEVERITY_ORDER = {PASS: 0, NA: 0, WARN: 1, FAIL: 2}


class Report:
    """Accumulates check results into a structured per-step report."""

    def __init__(self):
        self.findings = []  # list of (step_label, severity, summary, detail)
        self._scripts_dir = os.path.dirname(os.path.abspath(__file__))

    def add(self, step, severity, summary, detail=''):
        self.findings.append((step, severity, summary, detail))

    def overall(self):
        max_sev = PASS
        for _, sev, _, _ in self.findings:
            if _SEVERITY_ORDER[sev] > _SEVERITY_ORDER[max_sev]:
                max_sev = sev
        return max_sev

    def render(self):
        """Render the report."""
        lines = []
        lines.append('=' * 70)
        lines.append('STEP 11 — DILIGENCE CHECK')
        lines.append('=' * 70)
        # Group by step
        by_step = {}
        for step, sev, summ, det in self.findings:
            by_step.setdefault(step, []).append((sev, summ, det))
        for step in sorted(by_step.keys()):
            entries = by_step[step]
            # Worst severity in this group
            worst = max((_SEVERITY_ORDER[s] for s, _, _ in entries),
                        default=0)
            label = [k for k, v in _SEVERITY_ORDER.items() if v == worst][0]
            lines.append(f'  [{label:4}] {step}')
            for sev, summ, det in entries:
                lines.append(f'           {sev:4} — {summ}')
                if det:
                    for ln in det.splitlines():
                        lines.append(f'                  {ln}')
        lines.append('=' * 70)
        ov = self.overall()
        lines.append(f'  OVERALL: {ov}')
        if ov == FAIL:
            lines.append('  ACTION:  At least one step was skipped or failed. '
                         'Fix before delivery.')
        elif ov == WARN:
            lines.append('  ACTION:  Recoverable warnings — review each WARN '
                         'and confirm the choice was intentional.')
        else:
            lines.append('  ACTION:  All checks passed. Deliver with confidence.')
        lines.append('=' * 70)
        return '\n'.join(lines)


# ---------------------------------------------------------------------------
# Step-specific check functions

def check_step_1a(report, mode):
    """Step 1a: the session was tested and can do the work. Phase 4: the step tests three capabilities and the
    finding is declared here, so that a run whose operator decided it silently does not end on a clean report."""
    label = 'Step 1a: the session can do the work'
    if mode == 'workspace':
        report.add(label, PASS, 'declared: the scripts run, the working folder persists, the file can be handed over')
    elif mode == 'chat':
        report.add(label, FAIL, 'declared --mode chat: a shell, a persisting folder or a way to hand over the file is '
                                'missing',
                   'This skill does not translate in such a session: do not deliver.\nStop with the message of '
                   'Step 1a and start again where all three are there.')
    else:
        report.add(label, WARN, 'not declared: nobody said whether the three tests of Step 1a passed',
                   'Run them (skill-docs/01-setup-and-extract.md), then re-run this audit with --mode workspace.')


def check_step_1c(report, workdir):
    """Step 1c: the source language was declared. Branch 12 slice 12b (Wouter, 2026-10-09 and
    2026-10-12): every language-dependent check reads the declaration, so a run that skipped it
    ran every one of them on a guess -- and nothing at the end of the pipeline said so."""
    label = 'Step 1c: source language declared'
    language, state, why = read_declared_language(workdir)
    if state == 'supported' and declared_target(workdir) != TARGET_LANGUAGE:
        report.add(label, PASS, f'declared: {language}, translated into {declared_target(workdir)}')
    elif state == 'supported':
        report.add(label, PASS, f'declared: {language}')
    elif declared_mode(workdir) == VARIANT_CONVERSION:
        # SUB-STEP 13.4 (H1, H3): English opens a mode of its own, and the WARN below asks for a reading the
        # mode makes moot - in a conversion there is no source language for text to be left in.
        report.add(label, PASS, f'declared: {language} — the variant-conversion mode, converted, not translated')
    elif state == 'unsupported' and language == TARGET_LANGUAGE:
        report.add(label, WARN, f'declared: {language}, with no variant-conversion mode recorded',
                   f'{why}.\nThe declaration predates the mode or was written by hand: run '
                   'source_language_markers.py --declare english <workdir> to open it.')
    elif state == 'unsupported':
        report.add(label, WARN, f'declared: {language}, which no script in this skill can check',
                   f'{why}.\nNo script looked for text left in the source language: read the '
                   'output yourself before delivery.')
    else:
        report.add(label, FAIL, 'Step 1c was skipped or its declaration cannot be read',
                   f'{why}.\nEvery language-dependent check ran on a guess. Declare it with '
                   'source_language_markers.py --declare <language> <workdir>, then re-run '
                   'every step from 4d onwards.')


def check_step_4_4b(report, workdir):
    """Step 4 + 4b: paragraphs.json exists; .validate-state.json shows full
    coverage; max recorded batch ≤35 (or accept_large_batch flag set)."""
    para_path = os.path.join(workdir, 'paragraphs.json')
    state_path = os.path.join(workdir, '.validate-state.json')
    label = 'Step 4 + 4b: per-batch validation'

    if not os.path.isfile(para_path):
        report.add(label, FAIL, 'paragraphs.json not found in workdir',
                   f'expected: {para_path}')
        return
    try:
        with open(para_path, encoding='utf-8') as f:
            paras = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        report.add(label, FAIL, f'paragraphs.json unreadable: {e}')
        return

    # C4: count what was DECLARED - source text and a non-empty `en`, with an
    # idx - which is the population validate_translations records in
    # `validated_indices`. Counting only paragraphs whose string changed left
    # every paragraph correctly kept as the source unaudited: D07 read "all 11
    # validated" where 52 were declared. C32: a paragraph whose whole text is a
    # tracked deletion is declared by the English of its deleted text.
    def said(p):
        """(source, English) of one paragraph, as validate_translations reads them."""
        text, deleted = (p.get('text') or '').strip(), (p.get('deleted_text') or '').strip()
        if text or not deleted:
            return text, (p.get('en') or '').strip()
        segs = [s for s in p.get('en_segments') or [] if isinstance(s, dict)]
        kind = 'del' if any(s.get('type') == 'del' for s in segs) else 'ins_then_del'
        return deleted, ((p.get('en_deleted') or '').strip()
                         or ''.join(s.get('en') or '' for s in segs if s.get('type') == kind).strip())

    declared = [p for p in paras if isinstance(p, dict) and all(said(p)) and p.get('idx') is not None]
    kept = [p for p in declared if said(p)[0] == said(p)[1]]
    translated_idx = sorted(p['idx'] for p in declared)
    n_translated = len(translated_idx)
    n_kept = len(kept)
    n_changed = n_translated - n_kept

    if not os.path.isfile(state_path):
        report.add(label, FAIL,
                   f'.validate-state.json missing — '
                   f'validate_translations.py was never run',
                   f'expected: {state_path}\n'
                   f'declared paragraphs in JSON: {n_translated} '
                   f'({n_changed} changed, {n_kept} kept as the source)')
        return
    try:
        with open(state_path, encoding='utf-8') as f:
            state = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        report.add(label, FAIL, f'.validate-state.json unreadable: {e}')
        return

    validated = set(state.get('validated_indices', []))
    # A RESET IS RECORDED, NOT A BATCH (register C31): named below, and no part of the batch count.
    resets = [h for h in state.get('history', []) if h.get('reset')]
    history = [h for h in state.get('history', []) if not h.get('reset')]
    if resets:
        report.add(label, WARN, f'{len(resets)} reset(s) of the validation record',
                   f"last at {resets[-1].get('timestamp', '?')}: every paragraph validated before it was "
                   'to be validated again; confirm the reset was intended')

    missing_idx = [i for i in translated_idx if i not in validated]
    if missing_idx:
        sample = ', '.join(str(i) for i in missing_idx[:10])
        more = (f' (+{len(missing_idx) - 10} more)'
                if len(missing_idx) > 10 else '')
        report.add(label, FAIL,
                   f'{len(missing_idx)} of {n_translated} declared paragraphs '
                   f'missing from .validate-state.json (skipped per-batch '
                   f'validation)',
                   f'first missing idx: {sample}{more}')
    else:
        report.add(label, PASS,
                   f'all {n_translated} declared paragraphs validated — '
                   f'{n_changed} changed, {n_kept} kept as the source')

    # Batch-cap audit
    if not history:
        report.add(label, WARN,
                   '.validate-state.json has no history entries '
                   '(coverage matches but audit trail empty)')
    else:
        oversize = [h for h in history
                    if h.get('count', 0) > 35
                    and not h.get('accept_large_batch')]
        max_batch = max((h.get('count', 0) for h in history), default=0)
        if oversize:
            ts = oversize[0].get('timestamp', '?')
            report.add(label, FAIL,
                       f'{len(oversize)} batch(es) exceeded the 35-paragraph '
                       f'cap WITHOUT --accept-large-batch override',
                       f'first oversize batch: {oversize[0].get("count")} '
                       f'paragraphs at {ts}')
        else:
            report.add(label, PASS,
                       f'{len(history)} batch invocation(s); '
                       f'max batch size {max_batch} paragraphs (≤35 cap '
                       f'respected)')


def check_step_5(report, workdir):
    """Step 5: apply produced final/word/document.xml."""
    label = 'Step 5: apply'
    final_doc = os.path.join(workdir, 'final', 'word', 'document.xml')
    if not os.path.isfile(final_doc):
        # Some pipelines write the final XML to a different path
        # (e.g. <workdir>/output.xml). Look for a likely fallback.
        candidates = [
            os.path.join(workdir, 'output.xml'),
            os.path.join(workdir, 'translated.xml'),
        ]
        for c in candidates:
            if os.path.isfile(c):
                report.add(label, WARN,
                           f'document.xml not at the expected path '
                           f'(<workdir>/final/word/document.xml) but found at '
                           f'{c} — non-standard layout',
                           '')
                return
        report.add(label, FAIL,
                   'no apply output found; expected '
                   '<workdir>/final/word/document.xml',
                   f'workdir: {workdir}')
        return
    size = os.path.getsize(final_doc)
    if size < 200:
        report.add(label, FAIL,
                   f'final document.xml is suspiciously small ({size} bytes)')
        return
    report.add(label, PASS,
               f'final document.xml present ({size:,} bytes)')


def check_step_8(report, workdir, orig_docx):
    """Step 8: if source had aux files, translated copies exist."""
    label = 'Step 8: aux-file translation'
    if not orig_docx or not os.path.isfile(orig_docx):
        report.add(label, NA,
                   '--orig-docx not provided; Step 8 audit skipped')
        return

    final_word_dir = os.path.join(workdir, 'final', 'word')
    if not os.path.isdir(final_word_dir):
        report.add(label, FAIL,
                   f'<workdir>/final/word/ does not exist '
                   f'(apply produced no output)')
        return

    # What aux files does the source have?
    try:
        with zipfile.ZipFile(orig_docx) as zf:
            src_names = set(zf.namelist())
            src_parts = {n: zf.read(n) for n in src_names       # the parts Step 8 lists, alone
                         if n.endswith('.xml') and (n.startswith(('word/header', 'word/footer'))
                                                    or n in ('word/numbering.xml', 'word/comments.xml',
                                                             'word/footnotes.xml', 'word/endnotes.xml'))}
    except (zipfile.BadZipFile, OSError) as e:
        report.add(label, WARN,
                   f'cannot inspect source .docx: {e}')
        return

    aux_to_check = []
    if 'word/numbering.xml' in src_names:
        aux_to_check.append(('word/numbering.xml', 'numbering'))
    for n in sorted(src_names):
        if (n.startswith('word/header') or n.startswith('word/footer')) \
                and n.endswith('.xml'):
            aux_to_check.append((n, 'headers/footers'))
    if 'word/comments.xml' in src_names:
        aux_to_check.append(('word/comments.xml', 'comments'))
    if 'word/footnotes.xml' in src_names:
        aux_to_check.append(('word/footnotes.xml', 'footnotes'))
    if 'word/endnotes.xml' in src_names:
        aux_to_check.append(('word/endnotes.xml', 'endnotes'))

    if not aux_to_check:
        report.add(label, NA,
                   'source has no aux files (numbering / headers / footers / '
                   'comments / footnotes / endnotes) — Step 8 N/A')
        return

    # A PART THAT CARRIES NO TEXT NEEDS NO TRANSLATED COPY (register C10). Skill Step 8
    # asks for a copy of a part only "whenever the part carries text" (C7, branch 11
    # slice 3b), so an operator who rightly left an empty header, or a footnotes part
    # holding only Word's separators, alone was failed here for skipping the step.
    # Numbering is the exception: Step 8a is mandatory whenever numbering.xml exists.
    missing = []
    present = []
    empty = []
    for src_path, kind in aux_to_check:
        out_path = os.path.join(workdir, 'final', src_path)
        if os.path.isfile(out_path):
            present.append((src_path, kind))
        elif kind != 'numbering' and not _part_carries_text(src_parts.get(src_path, b'')):
            empty.append((src_path, kind))
        else:
            missing.append((src_path, kind))
    not_required = (f'; {len(empty)} part(s) carrying no text need no copy: '
                    f'{", ".join(p for p, _ in empty[:10])}' if empty else '')

    if missing:
        kinds = sorted(set(k for _, k in missing))
        names = ', '.join(p for p, _ in missing[:10])
        more = f' (+{len(missing) - 10} more)' if len(missing) > 10 else ''
        report.add(label, FAIL,
                   f'{len(missing)} aux file(s) missing from '
                   f'<workdir>/final/word/ — Step 8 substep skipped for: '
                   f'{", ".join(kinds)}',
                   f'missing: {names}{more}{not_required}')
    else:
        kinds = sorted(set(k for _, k in present))
        report.add(label, PASS,
                   f'all {len(present) + len(empty)} source-side aux file(s) accounted for: {len(present)} present in '
                   f'<workdir>/final/word/ ({", ".join(kinds) or "none"}){not_required}')


def _part_carries_text(raw):
    """True when an auxiliary part holds a non-space character in any w:t or w:delText,
    anywhere in it -- a text box or a table included -- or in a picture's alt text or
    title (a descr, title or alt attribute), or when it will not parse, so that a damaged
    part is never waved through as empty. Read with the standard library and never
    written back."""
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return True
    w = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    if any((el.text or '').strip() for tag in ('t', 'delText') for el in root.iter(w + tag)):
        return True
    return any((el.get(a) or '').strip() for el in root.iter() for a in ('descr', 'title', 'alt'))


def check_step_9(report, workdir, variant, orig_docx=None):
    """Step 9: quality_check.py runs clean on the final document.xml."""
    label = 'Step 9: quality_check'
    final_doc = os.path.join(workdir, 'final', 'word', 'document.xml')
    if not os.path.isfile(final_doc):
        report.add(label, FAIL,
                   'cannot run quality_check — final document.xml missing')
        return
    qc = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      'quality_check.py')
    if not os.path.isfile(qc):
        report.add(label, WARN,
                   f'quality_check.py not found alongside this script')
        return
    para_path = os.path.join(workdir, 'paragraphs.json')
    aux_dir = os.path.join(workdir, 'final')
    args = [sys.executable, qc, final_doc, '--variant', variant]
    if os.path.isfile(para_path):
        args.extend(['--with-source', para_path])
    if os.path.isdir(aux_dir):
        args.extend(['--aux-dir', aux_dir])
    # Sub-step 3.9 (register G15): without the original, quality_check cannot tell what the document
    # ARRIVED with - a doubled full stop in a dotted rule, a list that opens at level 2 - from what
    # the translation added, and this audit failed faithful documents on both.
    if orig_docx and os.path.isfile(orig_docx):
        args.extend(['--original', orig_docx])
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        report.add(label, FAIL,
                   'quality_check.py timed out (120s) — re-run with --verbose')
        return
    if 'FILE INTEGRITY CHECK FAILED' in (r.stdout + r.stderr):
        report.add(label, FAIL,
                   'quality_check.py integrity check fired — '
                   're-install the skill')
        return
    if r.returncode == 0:
        report.add(label, PASS,
                   'quality_check.py exited 0 (no issues)')
    else:
        # quality_check.py exits 2 when it reports issues — and until now it did
        # not. This comment asserted that while the script had no sys.exit at all,
        # so the PASS branch above ran on EVERY document and this branch on none:
        # the audit printed "[PASS] Step 9 — quality_check.py exited 0 (no issues)"
        # minutes after quality_check itself had printed "*** FAILED: 32 issues
        # must be resolved ***". The comment was an accurate description of the
        # intent and an inaccurate description of the code, which is the worst of
        # the two ways a comment can be wrong: it reassured every reader who
        # checked.
        #
        # THIS BRANCH IS LOAD-BEARING FOR TWO STEPS, NOT ONE. Step 7's only cover
        # anywhere in the tree is quality_check's definition_order check, and Step 6
        # has no check at all — so for as long as this branch was unreachable, both
        # were silently absent from the audit whose stated purpose is catching
        # skipped steps.
        first_lines = (r.stdout + r.stderr).splitlines()[:8]
        report.add(label, FAIL,
                   f'quality_check.py reported issues (exit {r.returncode})',
                   '\n'.join(first_lines))


def check_step_10_11(report, workdir, docx_path):
    """Step 10 + 11: repacked .docx exists and is non-trivially sized."""
    label = 'Step 10 + 11: repack + final validate'
    if not docx_path:
        report.add(label, NA,
                   '--docx not provided; final repacked .docx existence '
                   'check skipped (run with --docx <path> for full audit)')
        return
    if not os.path.isfile(docx_path):
        report.add(label, FAIL,
                   f'final .docx does not exist at {docx_path}')
        return
    size = os.path.getsize(docx_path)
    if size < 1024:
        report.add(label, FAIL,
                   f'final .docx is suspiciously small ({size} bytes)')
        return
    # Validate it opens as a ZIP
    try:
        with zipfile.ZipFile(docx_path) as zf:
            names = zf.namelist()
            has_doc = 'word/document.xml' in names
    except (zipfile.BadZipFile, OSError) as e:
        report.add(label, FAIL,
                   f'final .docx is not a valid ZIP: {e}')
        return
    if not has_doc:
        report.add(label, FAIL,
                   'final .docx is missing word/document.xml')
        return
    report.add(label, PASS,
               f'final .docx present and valid ({size:,} bytes, '
               f'{len(names)} entries)')


# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(
        description='Step 11 diligence audit — verifies the 11-step '
                    'pipeline actually ran end-to-end.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument('workdir', help='workdir containing paragraphs.json')
    ap.add_argument('--docx', dest='docx', default=None,
                    help='path to the final repacked .docx for Step 10/11 audit')
    ap.add_argument('--orig-docx', dest='orig_docx', default=None,
                    help='path to the ORIGINAL source .docx for the Step 8 audit and the '
                         'Step 9 re-run')
    ap.add_argument('--variant', choices=('uk', 'us'), default='us',
                    help='target English variant for the quality_check re-run '
                         '(default: us; pass uk only if Step 6 used --variant uk)')
    ap.add_argument('--mode', choices=('workspace', 'chat'), default=None,
                    help='what the three tests of Step 1a found: workspace '
                         '(all passed) or chat (one is missing, a FAIL); '
                         'left out, the audit warns')
    ap.add_argument('--strict', action='store_true',
                    help='treat WARN as FAIL')
    ap.add_argument('--report-only', action='store_true',
                    help='produce the report but always exit 0')
    args = ap.parse_args(argv)

    workdir = os.path.abspath(args.workdir)
    if not os.path.isdir(workdir):
        print(f'[diligence] workdir not found: {workdir}', file=sys.stderr)
        return 2

    report = Report()
    check_step_1a(report, args.mode)
    check_step_1c(report, workdir)
    check_step_4_4b(report, workdir)
    check_step_5(report, workdir)
    check_step_8(report, workdir, args.orig_docx)
    check_step_9(report, workdir, args.variant, args.orig_docx)
    check_step_10_11(report, workdir, args.docx)

    print(report.render())

    if args.report_only:
        return 0
    overall = report.overall()
    if overall == FAIL:
        return 2
    if overall == WARN:
        # `2 if strict else 1` — which is the contract this script's OWN docstring
        # documents (0 PASS / 1 WARN / 2 FAIL) and the effect --strict's own help
        # text claims ("treat WARN as FAIL"). It returned `1 if strict else 0`,
        # which implements NEITHER: without --strict a WARN was indistinguishable
        # from a PASS, and with it a WARN became 1 rather than the documented FAIL
        # code. One line contradicted both the exit-code table above and the flag
        # description below it.
        return 2 if args.strict else 1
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
