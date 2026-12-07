#!/usr/bin/env python3
"""cycle_evidence.py - did VERIFY and TEST actually run, against the content being committed?
CHECKER VERSION 10 (2026-12-07)

v10 - REDO ONLY THE FAILED PART OF A FULL RUN, EVEN AFTER A CHANGE (phase 11 step 5, sub-step 19; Wouter's ruling of
2026-12-04, for every project). `full --resume` no longer refuses another TREE: it lists, per earlier tree of the run,
the paths changed since (`git diff-tree --no-renames`, paths unquoted) and writes them into its piece line, and
run_tests.py v11 keeps only the passes those paths do not reach - the --fast selection - re-running the failed groups
and every group a change reaches, and REFUSING the piece, running nothing, for a changed path that is not a document
and that nothing selects. Another interpreter, no record or a run past RESUME_HOURS still refuse here. A group that
timed out and then passed is named: the full record keeps `rerun`, `made` says "re-run after a time-out: <names>", and
`full` prints a `Full-Run: ...` line for the PR body and the squash commit. A refused piece is not told to resume
again. Measured cause: a project's 3-hour full run lost to one suite's load time-out, then a second whole run started
to re-prove 131 suites that had passed - "the house rules and the check-push hook treat a full run as all-or-nothing".

v9 - A STEP CLOSE CARRIES A CURRENT CHARTER AND PLAN (phase 11 step 4, sub-steps 16-17; Wouter's answers of 11:45,
2026-12-03). `check-push` REFUSES a push whose range holds a `Step-Closed:` commit, in every project, adopted or not,
unless step_currency passes it: SECTIONS 2, 3 AND 6 of the root CLAUDE.md each changed in the step (whitespace folded)
or carry a `re-read ... still true` line dated no earlier than its start - a section the charter lacks is skipped -
and the live PLAN-*.md has a step row turned DONE, every sub-step that row names DONE or N/A, and its status row moved
and naming what is next. The step runs from the nearest earlier `Step-Closed:` commit. `step-close [<commit>]` prints
the same verdict - for the index when no commit is named, read BEFORE the closing commit. `currency [--root DIR]
[--since YYYY-MM-DD]` is the per-section report, read-only: changes and last date per section, CURRENT or STALE for
2, 3 and 6, each plan file, beside the repository's own activity; exit 1 on STALE. No override: a re-read line or an
N/A with its reason is the honest way through. Measured cause: a project's charter commits touched section 7 in 36 of
46 and sections 2 and 6 in none, and this repository's step closes 1-3 all left sections 2 and 6 unread, two of them a
step BUILT after its merge - read back by `step-close` over the real history, 3 of 3 refused.

v8 -`--selftest quick`, A NAMED SUBSET UNDER A MINUTE (phase 11 step 3, sub-step 7; a project's quick check ran this
selftest past 900 s). Measured here, one part at a time, 2026-12-03: the whole selftest 221 s - the case table 133 s
over 40 cases of 1-11 s each (each builds a git repository), _assert_push_rule 43 s, _assert_resume 28 s, the other
ten under 6 s. QUICK_CASES and QUICK_ASSERTS name the subset: THE GATE'S FOUR CORE REFUSALS (no record, stale
content, a failing command, a one-word N/A), the ledger cap, and the two cheapest assertions. CUT 2026-12-04 from
eight cases and five assertions: re-measured beside another project's full suite (CPU 59-74%) that set took 64 s
whole and 85 s part by part - over the minute - while these parts summed to about 41 s at the same load. The tracked
store, a push with no full run, a plan file without section 7 and three assertions run in `--selftest` alone. A name
in either set that no longer exists FAILS the quick run, so a renamed case cannot drop out of it silently. `--selftest` alone is unchanged, every part; run_tests.py v10 runs quick under --fast only, on the
SELFTEST_QUICK line below.

v7 - THE FAST CHECK NARROWED WITH A REASON (phase 11 step 2, sub-step 3; Wouter's "Override with a reason", 2026-12-03).
`fast --narrow "<reason>" -- <cmd>` - the reason 15+ characters, else REFUSED with nothing run - hands the reason to the
command in HOUSE_FAST_NARROW and names a file in HOUSE_FAST_NARROWED where run_tests.py (v9) writes what it narrowed
over. The fast record keeps `narrowed` {reason, paths} when the runner narrowed, `narrow_unused` when it did not - what
happened, not what was asked - and check-push's ALLOWED line names a narrowed pass and its reason. Both variables are
popped when --narrow is not given, so an inherited one never narrows a run. Measured cause: a project's settings-only
pushes each cost its whole suite, 50 to 80 minutes.

v6 - SECTION 7 MOVES WITH THE HANDOFF (phase 11, sub-step 2; Wouter's answer 2 of 2026-12-02). `check` has a fourth
row: a commit that stages a change to a `PLAN-*.md` (not a `*-TEMPLATE.md`), to `AUTO-MODE-RUN.md` or `HISTORY.md` at
the root, or to section 3 of the root `CLAUDE.md` FAILS unless section 7 of that charter changes in the same commit -
one problem per trigger, naming the file. A plan-file change confined to SESSION PURPOSE blocks is no trigger: such a
line says what a session is about to do, not where the project stands. The override is `na handoff "<reason>"`, 15+
characters, bound to the content like any declared N/A; the row is N/A where the index holds no root `CLAUDE.md` with
a `## 7` heading. Measured cause: a project's section 7 went 2.5 hours stale across a hop run, a merge, an install and
a log fold-in - every one a commit, none a session close, so no closing ritual could fire.

v5 - A STOPPED FULL RUN PICKS UP WHERE IT STOPPED (phase 10, sub-step 3). `full` now keys its run - the staged tree
plus a 12-character hash of this interpreter's path and version - and hands the key and a record file to the command
in HOUSE_RUN_KEY and HOUSE_RUN_RECORD, with the piece number in HOUSE_RUN_PIECE; run_tests.py (v8) appends a plan line
and one line per group as each ends. `full -- <cmd>` starts a NEW run, rewriting the record; `full --resume -- <cmd>`
continues the LATEST one - HOUSE_RUN_RESUME=1, so the runner skips every group already passed under the key - and
REFUSES, running nothing, when there is no record, when its key is another (a content change, which covers every
tracked tool and config, or another interpreter: both keys are named) or when it is older than RESUME_HOURS. A
failure and a time-out are FAIL and run again. On exit 0 the record decides: every planned group of every root must
have a passing LAST line, one plan per root and one interpreter across the pieces, or nothing is recorded (exit 2,
naming what is missing); the gate prints "one run, N of N groups" or "combined from K pieces, N of N groups", and the
full record keeps both numbers for the push check. A command that writes no group lines is recorded as before, as
one run. verify and test never pass the variables on, so they can never write into a full run's record.

v5 also - THE FAST RECORD AND THE PUSH RULE (phase 10, sub-step 5). `fast -- <cmd>` runs on a clean or fully staged
tree, as `full` does, and records under FAST_KEY by that tree, naming the full run it builds on - the nearest ancestor
of HEAD with a full record, handed to the command as HOUSE_FAST_BASE so run_tests.py --fast builds on the same one.
It records no TEST: a fast pick is not a covering set. `check-push <commit> [--remote N] [--ref R] [--from SHA]`, the
pre-push hook's call, then decides for a project that has ADOPTED the fast check - a tracked verify.config.json whose
`tests` has a `fast` key; any other keeps today's rule exactly. A FULL RUN IS OWED, and the refusal names which, when
a pushed commit carries a `Step-Closed:` line (the range is --from..commit, or the commits on no remote-tracking ref),
when the remote ref is a tag or the remote is named in `git config --get-all house.fullremotes`, when
HOUSE_PUSH_FULL=1, or when the nearest full run is more than SAFETY_DAYS old or there is none; owed, today's rule
decides. Not owed, a fast record on exactly this content passes - or on the nearest ancestor when only documents
changed since - as does anything today's rule passes. A full pass names how it was made: one run, or combined from K
pieces. Wouter's design and his answers 1, 3 and 6 of 2026-12-01; evidence/EVIDENCE-fast-push.md section 8.

If a project's copy says a lower version than this one, it is stale - see the "Checkers"
line for each version in ...\\Coding\\templates\\TEMPLATE-CHANGELOG.md and re-copy.

THE GAP THIS FILLS. The house cycle requires VERIFY and TEST to produce artefacts rather
than intentions, and until now that requirement was carried entirely by prose. Every other
checker here answers "is this thing sound?"; none of them answers "was it checked, and was
it checked in the state you are about to commit?" That question cannot be answered by
reading the tree, only by recording something at the moment a command runs.

    uv run python tools/cycle_evidence.py verify -- <the verify command>
    uv run python tools/cycle_evidence.py test   -- <the test command>
    uv run python tools/cycle_evidence.py na verify "<why it does not apply, 15+ chars>"
    uv run python tools/cycle_evidence.py check          # what a pre-commit hook calls
    uv run python tools/cycle_evidence.py full -- <the full test command>   # v4: clean or FULLY STAGED
    uv run python tools/cycle_evidence.py full --resume -- <the same command>   # v5: only the groups left; v10: after a fix too
    uv run python tools/cycle_evidence.py check-push <commit>   # v2: what a pre-push hook calls
    uv run python tools/cycle_evidence.py fast -- <the fast command>   # v5: run_tests.py --fast, recorded by tree
    uv run python tools/cycle_evidence.py fast --narrow "<reason, 15+ chars>" -- <the fast command>   # v7
    uv run python tools/cycle_evidence.py check-push <commit> --remote <name> --ref <remote ref> --from <sha> [--name-only]
    uv run python tools/cycle_evidence.py step-close [<commit>]   # v9: sections 2, 3, 6 and the plan at a step close
    uv run python tools/cycle_evidence.py currency [--root <project>] [--since YYYY-MM-DD]   # v9: where it fell behind
    uv run python tools/cycle_evidence.py status
    uv run python tools/cycle_evidence.py status --passes [--since 2026-11-12T09:30]   # v4
    uv run python tools/cycle_evidence.py --selftest     # prove every check can FAIL
    uv run python tools/cycle_evidence.py --write-config

WHY THE CONTENT HASH IS THE WHOLE DESIGN. A commit-message trailer saying "Verified: yes"
costs nothing to type and proves nothing. Evidence here is bound to a hash of the working
tree, so EDITING A FILE AFTER TESTING IT INVALIDATES THE EVIDENCE AUTOMATICALLY. A record
that cannot be typed is the only kind worth keeping.

AND BOTH READINGS ARE PRINTED, WHICH IS THE CAPABILITY RATHER THAN A COURTESY. The weaker
reading - "a command ran and exited 0" - is a row of its own, beside the content-bound one.
It has to be, because those two rows disagreeing IS the finding: a run that passes the first
and fails the second says you tested something, just not this. One row saying FAIL cannot
tell you that, and the pair is also what shows the new check is not decoration on the old.

THE HASH IS THE WORKTREE'S, NOT THE INDEX'S, and the reason is a repair this design already
needed once. Recording against the worktree while checking against the staged tree makes the
two differ the moment anything is unstaged, so evidence can never match and the gate refuses
everything - found only by a negative test. The worktree is the right anchor because it is
what the commands actually ran against: A PARTIALLY STAGED COMMIT IS A SUBSET OF WHAT WAS
TESTED, which is safe, and the unsafe case - committing something never tested - cannot
happen while the worktree hash matches.

THE PUSH RECORD, v2 - THE FULL SUITE ONCE BEFORE A PUSH, NEVER ONCE PER COMMIT. A commit's own
evidence is the test groups covering what it changed; the whole suite is what a PUSH must carry,
because a push is where work leaves the machine. Measured before this existed: a gate that wanted
the full suite as each code commit's test made a session run it once per commit, against the
house rule that it runs once. `full` records a full run, and `check-push` answers for a commit:
  * A FULL RUN IS RECORDED ONLY ON A CLEAN OR FULLY STAGED TREE, AND ONLY IF NOTHING MOVED WHILE
    IT RAN. The record vouches for a commit, so it must be taken on exactly that commit's
    content: a run over unstaged edits - or one that edited the tree while it ran - vouches for
    something no commit holds. FULLY STAGED means nothing unstaged and nothing untracked outside
    the ignore rules (v4; v2 to v3 refused anything staged too), so the index IS the next commit.
  * IT IS KEYED BY THE TREE, NOT THE COMMIT - the tree `git write-tree` names, which on a clean
    tree is HEAD's. A reworded or rebased commit with the same content is the same thing to a
    test; a commit id would make a message edit cost a whole run, and a staged tree has none.
  * A PUSH PASSES ON ITS OWN TREE'S RECORD, OR ON THE NEAREST ANCESTOR'S WHEN EVERY PATH CHANGED
    SINCE ENDS IN .md - documents cannot break a script except by crashing a checker the
    commit's own evidence already ran. The suffix is FIXED, for the reason PHASES is.
  * THE RECORDS SIT IN THE SAME UNCOMMITTABLE STORE, under a key git refuses as a branch name,
    so they can never be mistaken for a branch's verify and test.

ONE RUN FOR TEST AND FULL, v4. A session that pushes ran TEST before its commit and the whole
suite after it, on one tree, because TEST binds the worktree before a commit and `full` took
only a clean tree after one - measured, about ten minutes a pushing session, and the house rule
asks for the full run ONCE. So a full run on a FULLY STAGED tree records TEST too, bound to the
worktree hash like any record - the whole suite being a superset of any covering group, run on
exactly what the commit carries - and its full record under the staged tree, which the commit
made next carries unchanged, so the push finds it. An edit after it goes STALE for both. Not on
a clean tree, which has nothing to commit. VERIFY is untouched: a different question, still run.

THE PASS LEDGER, v4. The records above keep the LAST run per phase, and full runs only when they
passed - so no command could say how many times a session ran its checks. The before-figure that
asked for this took a transcript to count it: 39 runs, ten of them whole repeats, a third of the
session's wall. Every run this script wraps - verify, test, full; red or green; recorded or not -
is appended under a key git refuses as a branch, with its phase, start, seconds, exit code,
whether it was recorded and the content hash's first 12, LEDGER_CAP per branch. `status --passes`
prints them and, per phase, runs and WHOLE REPEATS - every run of a phase after its first -
`--since` counting one session on a branch that outlives it. A declared N/A and a refused full
run ran nothing, so neither is a pass. It COUNTS and never refuses: a second whole pass is
sometimes what a real red needs, so a hook refusing it was declined, and the count is the control.

  CHECKED HERE    that a command was recorded for verify and for test, or one of them
                   declared N/A with a reason of real length - the weaker reading, reported
                   as its own row * that every record's content hash still equals the
                   current worktree hash, so nothing was edited after being checked * that
                   the evidence store is BOTH covered by an ignore rule AND untracked.
  ALLOWED, NAMED   a declared N/A, which discharges a phase - with a reason of 15 characters
                   or more, because a one-word excuse reads as a decision nobody made * the
                   command running in the directory it was TYPED in rather than at the
                   repository root, with that directory written into the record: the store
                   and the hash are repository-scoped, a command is not * a
                   partially staged commit, for the reason above * evidence going stale on a
                   declared N/A too: if the change grew, the judgement that it did not apply
                   has to be made again * an UNTRACKED file being invisible to the hash when
                   a command is recorded. It becomes visible the moment it is staged, so the
                   hash then differs and the gate says STALE - it errs closed, which is the
                   safe direction, and the selftest asserts it.
  NOT CHECKED      WHETHER THE COMMAND WAS ANY GOOD. Nothing can check that, and it is the
                   one thing a reader is most likely to assume: a negative test can pass
                   while failing to make its own violation, and no gate would see it. This
                   proves a command ran against this content and exited 0 - strictly more
                   than nothing, strictly less than a guarantee, and the blocking message
                   says which * whether the command was the RIGHT one for the change * the
                   evidence of any branch but the current one * anything at all outside a
                   git repository, which is VOID rather than a pass.

EXIT CODES.  0 = both phases have evidence matching this content.  1 = blocked.
2 = could not run at all (not a git repository, or the store is unreadable).
check-push: 0 = the push may go, 1 = refused, 2 = not a commit, so nothing was decided.
full: 0 = recorded; the command's own exit code if it failed; 2 = nothing recorded though the
command may have passed - the tree was not clean or fully staged before, or the run changed it.
status --passes: 0 = printed; 2 = an argument it does not take, or a --since that is no date.
"""
from __future__ import annotations

import atexit
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from house_common import (                                          # noqa: E402
    FAIL, NA, PASS, RC_COULD_NOT_RUN, RC_FAILED, RC_OK, VOID, Case, Report,
    load_section, report_pairing, run_cases, safe_stdout, selftest_config, write_section,
)

#: The two stages of the cycle that produce evidence. NOT CONFIGURABLE, deliberately: the
#: pair is the house rule, and a project able to drop one would drop the one that was
#: failing. The done-when for this script is that ONLY the store path is parameterised.
PHASES = ("verify", "test")

MIN_REASON = 15

#: v2. The store key for full runs - one git refuses as a branch name, ':' being barred from a
#: ref, so the push records can never collide with a branch's verify and test.
FULL_KEY = "full-runs:"

#: v2. What counts as a document for a push after the last full run. FIXED, for the reason
#: PHASES is: a project able to widen it would widen it to whatever was failing.
DOC_SUFFIXES = (".md",)

#: v2. How far back a push looks for the nearest full run before it refuses.
SEARCH_DEPTH = 200

#: v4. The store key for the pass ledger - like FULL_KEY, a name git refuses as a branch, so the
#: ledger can never collide with a branch's verify and test.
LEDGER_KEY = "passes:"

#: v4. How many runs the ledger keeps PER BRANCH, oldest dropped first. The session whose count
#: asked for the ledger ran 39 checks in four and a half hours, so this keeps several sessions
#: and still leaves the store a small file read on every commit.
LEDGER_CAP = 200

#: v4. The phases the ledger counts - the two of PHASES and the push record's full run; v5 adds the fast check.
LEDGER_PHASES = PHASES + ("full", "fast")

#: v5. The store key for fast checks - like FULL_KEY, a name git refuses as a branch.
FAST_KEY = "fast-runs:"

#: v5. The safety net: past this many days since the nearest full run, a push owes one - Wouter's answer 3.
SAFETY_DAYS = 14

#: v5. The line that says a commit closes a STEP - written only on the step's last sub-step (Wouter's answer 1).
STEP_CLOSED_RE = re.compile(r"^Step-Closed:[ \t]*(\S.*)$", re.M)

#: v5. The variables `full` hands its command - and that verify and test strip, so neither writes into a full run.
RUN_ENV = ("HOUSE_RUN_RECORD", "HOUSE_RUN_KEY", "HOUSE_RUN_PIECE", "HOUSE_RUN_RESUME")

#: v5. How old a run's record may be and still be resumed - Wouter's A1, 2026-12-01.
RESUME_HOURS = 72

#: v5. The statuses a group passed with - the three the runner's exit code treats as passing.
GROUP_PASSED = ("PASS", "JUDGE", "N/A")

DEFAULT_CONFIG = {
    "store": "temp/.cycle-evidence.json",
}

CONFIG_COMMENT = {
    "store": ("Where the evidence lives, RELATIVE TO THE REPOSITORY ROOT. It must be "
              "gitignored and untracked - checked, not assumed: a committed pass is a pass "
              "someone else inherits without earning. This is the ONLY project-specific "
              "setting; everything else about the gate is the house rule."),
}


# --------------------------------------------------------------------------- git plumbing

def git_bytes(root: Path, *args):
    """git, returning RAW BYTES, with stdin closed.

    IT CANNOT USE house_common.git, AND THE REASON IS THE HASH. That helper decodes to text,
    which on this platform also normalises line endings - so the same tree would hash
    differently depending on how a file happened to be written, and an evidence record would
    go stale for a reason nobody changed. A hash has to be taken over bytes.

    stdin=DEVNULL for the reason the shared helper gives: git will open a pager or prompt for
    credentials against an inherited terminal, and a gate that stops to ask a question inside
    an unattended run hangs it rather than failing it.
    """
    return subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                          stdin=subprocess.DEVNULL)


def git_text(root: Path, *args):
    """The same call where the answer is a name rather than content."""
    r = git_bytes(root, *args)
    return r.returncode, r.stdout.decode("utf-8", "replace").strip()


def repo_root(start: Path):
    """(root, error) - the repository top level, or why there is none.

    RESOLVED ONCE AND PASSED IN, never read from the working directory inside a function.
    Two separate reasons, and the second is why this script differs from its siblings:

      * cwd bit an earlier checker in this set - it read the repository root from wherever it
        happened to be invoked, so calling it from another directory reported on the wrong
        tree WITHOUT FAILING, which is the shape of defect this house treats as worst.
      * the evidence store and the worktree hash are intrinsically REPOSITORY-scoped. One
        repository has one worktree and therefore one hash; a store resolved per directory
        would record two answers for one tree. So the config is read from the repository
        root as well, which is a DECLARED divergence from the other checkers here - they
        read it from the current directory - and the resolved paths are printed on every run
        rather than left to be inferred.
    """
    rc, out = git_text(start, "rev-parse", "--show-toplevel")
    if rc != 0 or not out:
        return None, (f"{start} is not inside a git repository, so there is no worktree to "
                      f"hash and nothing to bind evidence to - not every project is a repo")
    return Path(out).resolve(), None


def worktree_hash(root: Path):
    """A hash of everything this change has done to tracked content.

    `git diff HEAD --binary` covers modifications AND anything already staged, including a
    new file once it is added - which is the state a pre-commit hook actually sees.
    """
    return hashlib.sha256(git_bytes(root, "diff", "HEAD", "--binary").stdout).hexdigest()


def branch(root: Path):
    return git_text(root, "branch", "--show-current")[1]


# --------------------------------------------------------------------------- the store

def store_path(root: Path, cfg) -> Path:
    return root / cfg["store"]


def load(store: Path):
    """The record, or an empty one. A corrupt store is EMPTY, never half-read: a partial
    record would silently discharge a phase nobody checked."""
    if store.exists():
        try:
            return json.loads(store.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def save(store: Path, d) -> None:
    store.parent.mkdir(parents=True, exist_ok=True)
    # BYTES, and newline="" would do as well - what must not happen is write_text() on this
    # platform, which opens in text mode and turns every \n into \r\n. Here that is only
    # untidy; the same call on a document silently rewrites every line in the file.
    store.write_bytes((json.dumps(d, indent=1, sort_keys=True) + "\n").encode("utf-8"))


def ledger_entry(phase: str, start: str, seconds: float, rc: int, recorded: bool, content: str):
    """One run as the ledger keeps it: no command text and no path, so it can never carry a name."""
    return {"phase": phase, "start": start, "seconds": round(seconds, 1), "exit": rc,
            "recorded": recorded, "hash": (content or "")[:12]}


def ledger_append(d, name: str, entry) -> None:
    """v4. Append one run to branch `name`'s ledger in the loaded store `d`, keeping the last
    LEDGER_CAP - THE PASS LEDGER, in the module docstring.

    A RUN THAT FAILED GOES IN TOO, and that is the half the phase records could never show: they
    keep a phase's LAST passing run, so a gate run five times to get one green left one record."""
    runs = d.setdefault(LEDGER_KEY, {}).setdefault(name, [])
    runs.append(entry)
    del runs[:-LEDGER_CAP]


def record(root: Path, store: Path, phase: str, cmd, cwd: Path | None = None) -> int:
    """Run the command, and record it ONLY if it exits 0.

    A FAILING COMMAND IS NOT EVIDENCE, and saying so is half of what this file is for. The
    record is written after the run, from the exit code, so there is no path on which a
    failure leaves something behind that a later `check` would accept. (v4: it leaves a LEDGER
    line - a pass counted, never a pass vouched for - and `check` does not read the ledger.)

    THE COMMAND RUNS WHERE IT WAS TYPED, NOT AT THE REPOSITORY ROOT, and that split was found
    by wiring this into a real project rather than by reasoning about it. The store and the
    hash are repository-scoped because a repository has one worktree; a COMMAND is not.
    Forcing the root on it silently breaks every project whose test runner lives in a
    subdirectory and expects to be run from there - measured here, where the suite reads its
    config from the directory it sits in and reports VOID from anywhere else. So cwd defaults
    to root only when a caller gives none.

    PYTHONDONTWRITEBYTECODE, because a wrapped command inherits THIS process's environment
    rather than the environment whoever wrote the command chose. Importing a module drops a
    __pycache__ beside it; those are gitignored, so they never appear in a diff, and a
    packaging step that zips a directory ships them. The general form of the hazard: a
    wrapper changes the environment its payload runs in, and the difference is invisible
    exactly where it does damage.

    stdin=DEVNULL for the reason a sibling script bought at 900 seconds: an inherited stdin
    let a payload that reads one block the whole run instead of failing it. A verify or test
    command that genuinely needs a human at the keyboard is not evidence anybody can re-run.
    """
    where = Path(cwd) if cwd else root
    print(f"  [{phase}] {' '.join(cmd)}")
    print(f"  [{phase}] in {where}")
    sys.stdout.flush()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for k in RUN_ENV:                      # v5: a verify or test run never writes into a full run's record
        env.pop(k, None)
    start, t0 = time.strftime("%Y-%m-%dT%H:%M:%S"), time.monotonic()
    rc = subprocess.run(cmd, cwd=str(where), env=env, stdin=subprocess.DEVNULL).returncode
    seconds, content, name = time.monotonic() - t0, worktree_hash(root), branch(root)
    d = load(store)
    if rc != 0:
        # v4: the LEDGER keeps the run; the phase record does not, so `check` still sees nothing.
        ledger_append(d, name, ledger_entry(phase, start, seconds, rc, False, content))
        save(store, d)
        print(f"  [{phase}] exit {rc} - NOT recorded. A failing command is not evidence.")
        return rc
    d.setdefault(name, {})[phase] = {
        "command": " ".join(cmd),
        # THE DIRECTORY IS PART OF THE RECORD. The same command name means different things
        # in two folders, and `status` is read by whoever has to believe the evidence.
        "cwd": str(where),
        "exit": rc,
        "content": content,
        "when": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "declared_na": False,
    }
    ledger_append(d, name, ledger_entry(phase, start, seconds, rc, True, content))
    save(store, d)
    print(f"  [{phase}] exit 0 - recorded against the current content.")
    return RC_OK


def declare_na(root: Path, store: Path, phase: str, reason: str) -> int:
    """A declared N/A discharges the requirement. Silence does not.

    THE LENGTH FLOOR IS THE POINT. "n/a", "-", "later" all read on a report as a decision
    somebody made, and none of them is one. Refusing a one-word excuse is the template's
    declared-N/A rule made mechanical instead of hoped for.
    """
    reason = (reason or "").strip()
    if len(reason) < MIN_REASON:
        print(f"  a declared N/A needs a REASON, not a word - {MIN_REASON} characters or "
              f"more, and this was {len(reason)}. Refused, and nothing was recorded.")
        return RC_FAILED
    d = load(store)
    d.setdefault(branch(root), {})[phase] = {
        "command": None, "exit": None, "content": worktree_hash(root),
        "when": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "declared_na": True, "reason": reason,
    }
    save(store, d)
    print(f"  [{phase}] declared N/A: {reason}")
    return RC_OK


# --------------------------------------------------------------------------- the push record, v2

def tree_of(root: Path, rev: str):
    """The tree id of the commit `rev` names, or None if it names no commit. A name beginning
    with '-' is refused rather than handed to git, which would read it as an option."""
    if not rev or rev.startswith("-"):
        return None
    rc, out = git_text(root, "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}")
    if rc != 0 or not out:
        return None
    rc, tree = git_text(root, "rev-parse", f"{out}^{{tree}}")
    return tree if rc == 0 and tree else None


def not_fully_staged(root: Path):
    """v4. None if the worktree equals the INDEX and nothing is untracked outside the ignore
    rules - a clean tree, or one whose every change is staged - else why not, as a count.

    PORCELAIN READ AS BYTES, NEVER THROUGH git_text: that strips the output, and the leading
    space of the first line IS the answer - ' M' is unstaged, 'M ' staged. Column two names the
    worktree against the index, so anything there but a space, or an untracked '??', means the
    index - what a commit would carry - is not what the run would test."""
    r = git_bytes(root, "status", "--porcelain")
    if r.returncode != 0:
        return f"git status exited {r.returncode}, so the tree could not be read"
    lines = [ln for ln in r.stdout.decode("utf-8", "replace").splitlines() if ln.strip()]
    loose = [ln for ln in lines if ln.startswith("??") or ln[1:2] != " "]
    return (f"{len(loose)} path(s) unstaged, partly staged or untracked - a full run tests what a "
            f"commit would carry, so stage everything or stash it") if loose else None


def staged_tree(root: Path):
    """v4. The tree the next commit would carry - `git write-tree` of the index - or None.
    On a clean tree it is HEAD's own tree, so one name serves both."""
    rc, out = git_text(root, "write-tree")
    return out if rc == 0 and out else None


# --------------------------------------------------------------------------- resume, v5

def groups_path(store: Path) -> Path:
    """v5. The group record, beside the store and ignored with it. A record placed where the ignore rules do not
    reach is an untracked file, which the full run's own after-check refuses - so a misplacement fails closed."""
    return store.with_name(store.stem + "-groups.jsonl")


def interpreter_id() -> str:
    """v5. A 12-character hash of this interpreter's path and version - the same formula as run_tests.py's, and
    never the path, which can carry a username and is printed in a refusal."""
    return hashlib.sha256(f"{sys.executable}|{sys.version.split()[0]}".encode("utf-8")).hexdigest()[:12]


def run_key(tree: str) -> str:
    return f"{tree}:{interpreter_id()}"


def short_key(key: str) -> str:
    """A key as a refusal prints it: the tree's first 12 and the interpreter hash."""
    tree, _, py = (key or "").partition(":")
    return f"{tree[:12]}:{py}" if py else (key or "")[:12]


def group_lines(path: Path) -> list:
    """Every whole JSON object line in the group record - a line cut by a hand stop is skipped, an absent file []."""
    try:
        raw = path.read_bytes().decode("utf-8", "replace")
    except OSError:
        return []
    out = []
    for ln in raw.splitlines():
        try:
            d = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict):
            out.append(d)
    return out


def _line(d: dict) -> bytes:
    return (json.dumps(d, sort_keys=True) + "\n").encode("utf-8")


def earlier_trees(lines, key: str) -> list:
    """v10. Every tree but KEY's own that a line of this run names - its key's tree, or a carried pass's `passed_on`."""
    own = key.partition(":")[0]
    seen = []
    for d in lines:
        for t in (str(d.get("key") or "").partition(":")[0], d.get("passed_on")):
            if t and t != own and t not in seen:
                seen.append(t)
    return seen


def open_piece(path: Path, key: str, resume: bool, root: Path | None = None):
    """(piece number, None) with the record ready for the command, or (None, why it may not run).

    A NEW run REWRITES the record with one header, so a resume can only ever continue the latest run. A resume
    appends a piece line - and refuses, running nothing, on no record, another interpreter, or a header too old (A1,
    A4). v10: ANOTHER TREE no longer refuses here. The piece line names, in `changed`, the paths changed since each
    earlier tree of the run, and the runner (run_tests.py v11) keeps only the passes those paths do not reach - or
    refuses the piece itself, naming a changed path that is not a document and that nothing selects."""
    now = time.time()
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
    if not resume:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_line({"t": "run", "key": key, "piece": 1, "epoch": now, "when": stamp}))
        return 1, None
    lines = group_lines(path)
    head = next((d for d in lines if d.get("t") == "run"), None)
    if head is None:
        return None, "there is no stopped run to resume here - start one with `full -- <cmd>`"
    py = key.partition(":")[2]
    others = {str(d.get("key")).partition(":")[2] for d in lines if d.get("key")} - {py}
    if others:
        return None, (f"the stopped run was on {short_key(head.get('key'))} and this is {short_key(key)} "
                      f"(tree:interpreter) - the interpreter changed, so no group it passed counts here; start a "
                      f"new run with `full -- <cmd>`")
    age = (now - float(head.get("epoch") or 0)) / 3600
    if age > RESUME_HOURS:
        return None, (f"the stopped run began {age:.0f} hours ago, past the {RESUME_HOURS} a resume may span - "
                      f"start a new run with `full -- <cmd>`")
    changed = {}
    for t in earlier_trees(lines, key):
        # core.quotePath=false: a path with an accent must arrive as a path, never as a quoted string nothing matches.
        rc, out = git_text(root, "-c", "core.quotePath=false", "diff-tree", "-r", "--no-renames", "--name-only", t,
                           key.partition(":")[0]) if root is not None else (1, "")
        if rc != 0:
            return None, (f"git could not list what changed since the stopped run's tree {t[:12]}, so no group it "
                          f"passed can be shown to stand; start a new run with `full -- <cmd>`")
        changed[t] = [p for p in out.splitlines() if p.strip()]
    if changed:
        print(f"  [full] resuming across a content change: the stopped run was on {short_key(head.get('key'))} and "
              f"this is {short_key(key)} - {sum(len(v) for v in changed.values())} changed path(s) since "
              f"{len(changed)} earlier tree(s); the runner re-runs every group they reach")
    piece = 1 + max(int(d.get("piece") or 0) for d in lines if d.get("t") in ("run", "piece"))
    with open(path, "ab") as f:
        f.write(_line({"t": "piece", "key": key, "piece": piece, "epoch": now, "when": stamp,
                       **({"changed": changed} if changed else {})}))
    return piece, None


def combine(path: Path, key: str):
    """(pieces, groups, why-not) from the record under KEY; pieces is 0 when the command wrote no plan at all.

    THE GATE'S HALF OF COMBINING, read off the record, beside the runner's exit code: every planned group of every
    root has a line and its LAST line passed; each root planned the same groups in every piece; one interpreter ran
    them all. Any miss names itself, and nothing is recorded."""
    everything = group_lines(path)
    lines = [d for d in everything if d.get("key") == key]
    plans = [d for d in lines if d.get("t") == "plan"]
    if not plans:
        return 0, 0, None
    # v10: the pieces are every piece of the run that planned, on any tree - a resume across a change is still one run.
    planned, pieces = {}, {d.get("piece") for d in everything if d.get("t") == "plan"}
    for p in plans:
        groups = tuple(tuple(g) for g in p.get("groups") or [])
        if planned.setdefault(p.get("root"), groups) != groups:
            return len(pieces), 0, (f"the groups planned under {Path(str(p.get('root'))).name} differ between "
                                    f"pieces, so the pieces are not one run")
    pythons = {d.get("python") for d in everything if d.get("t") in ("plan", "group")}
    if len(pythons) > 1:
        return len(pieces), 0, f"the pieces ran under {len(pythons)} interpreters, so they are not one run"
    last = {}
    for d in lines:
        if d.get("t") == "group":
            last[(d.get("root"), d.get("name"), d.get("command"))] = d
    total = sum(len(g) for g in planned.values())
    missing = [n for r, gs in planned.items() for n, c in gs if (r, n, c) not in last]
    failed = [n for r, gs in planned.items() for n, c in gs
              if (r, n, c) in last and last[(r, n, c)].get("status") not in GROUP_PASSED]
    if missing or failed:
        return len(pieces), total, (f"{total - len(missing) - len(failed)} of {total} groups passed - "
                                    + "; ".join(x for x in (
                                        f"{len(missing)} never ran ({', '.join(missing[:5])})" if missing else "",
                                        f"{len(failed)} last failed ({', '.join(failed[:5])})" if failed else "")
                                        if x))
    return len(pieces), total, None


def reruns(path: Path, key: str) -> list:
    """v10. The groups that TIMED OUT in some piece of this run and whose last line under KEY passed - so a composed
    pass names which suites were re-run on their own after a time-out, never only how many pieces it took."""
    everything = [d for d in group_lines(path) if d.get("t") == "group"]
    timed = {(d.get("root"), d.get("name"), d.get("command")) for d in everything if d.get("timed_out")}
    last = {}
    for d in everything:
        if d.get("key") == key:
            last[(d.get("root"), d.get("name"), d.get("command"))] = d
    return sorted({g[1] for g in timed if g in last and last[g].get("status") in GROUP_PASSED})


def ran_in_piece(path: Path, key: str, piece: int) -> bool:
    """v10. Whether PIECE ran any group of its own - a refused piece ran none, and must not be told to resume again."""
    return any(d.get("t") == "group" and d.get("key") == key and d.get("piece") == piece
               and not d.get("carried_from") for d in group_lines(path))


def record_full(root: Path, store: Path, cmd, cwd: Path | None = None, resume: bool = False) -> int:
    """Run the FULL suite and record it against the TREE THE NEXT COMMIT WOULD CARRY - only on a
    FULLY STAGED tree, only on exit 0, and only if the index, the worktree and HEAD are all
    unmoved afterwards (THE PUSH RECORD and ONE RUN FOR TEST AND FULL, above).

    THE AFTER-CHECK IS NOT BELT-AND-BRACES. A suite that writes a tracked file while it runs - a
    regenerated fixture, a rewritten config - passes against content that is in no commit, and
    a record taken then would vouch for a tree it never saw. v4 adds the index to it: a run that
    STAGES something leaves nothing unstaged, and only the tree id shows that it moved.

    v5: RESUME continues the latest run under the same key, or refuses having run nothing (open_piece); on exit 0
    the group record must combine (combine) before anything is recorded.
    """
    why = not_fully_staged(root)
    if why:
        print(f"  [full] REFUSED - {why}. A full run vouches for a commit, so it runs on exactly "
              f"a commit's content. Nothing was run or recorded.")
        return RC_COULD_NOT_RUN
    if not tree_of(root, "HEAD"):
        print("  [full] REFUSED - there is no commit yet, so there is no tree to vouch for.")
        return RC_COULD_NOT_RUN
    tree = staged_tree(root)
    if not tree:
        print("  [full] REFUSED - git write-tree named no tree, so there is nothing to vouch for.")
        return RC_COULD_NOT_RUN
    head = git_text(root, "rev-parse", "HEAD")[1]
    staged = tree != tree_of(root, "HEAD")
    where = Path(cwd) if cwd else root
    key, gpath = run_key(tree), groups_path(store)
    piece, why = open_piece(gpath, key, resume, root)
    if why:
        print(f"  [full] RESUME REFUSED - {why}. Nothing was run or recorded.")
        return RC_COULD_NOT_RUN
    print(f"  [full] {' '.join(cmd)}")
    print(f"  [full] in {where}, on tree {tree[:12]}"
          + (f" - piece {piece} of a resumed run" if resume else ""))
    sys.stdout.flush()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", HOUSE_RUN_RECORD=str(gpath), HOUSE_RUN_KEY=key,
               HOUSE_RUN_PIECE=str(piece))
    if resume:
        env["HOUSE_RUN_RESUME"] = "1"
    else:
        env.pop("HOUSE_RUN_RESUME", None)  # an inherited flag must not turn a new run into a resume
    start, t0 = time.strftime("%Y-%m-%dT%H:%M:%S"), time.monotonic()
    rc = subprocess.run(cmd, cwd=str(where), env=env, stdin=subprocess.DEVNULL).returncode
    seconds, name = time.monotonic() - t0, branch(root)
    d = load(store)
    if rc != 0:
        ledger_append(d, name, ledger_entry("full", start, seconds, rc, False, tree))
        save(store, d)
        print(f"  [full] exit {rc} - NOT recorded. A failing command is not evidence.")
        if combine(gpath, key)[0] and ran_in_piece(gpath, key, piece):
            # v10: a fix in between no longer costs the whole run - only what the change reaches runs again.
            print("  [full] the groups that passed are kept: `full --resume -- <the same command>` runs only the "
                  "rest - on this content, or after a fix, with every group the change reaches.")
        elif resume:
            print(f"  [full] piece {piece} ran no group - the command's own reason is above.")
        return rc
    pieces, groups, short = combine(gpath, key)
    if short:
        ledger_append(d, name, ledger_entry("full", start, seconds, rc, False, tree))
        save(store, d)
        # 2, NOT 1, as below: the command passed; what is missing is a group the record cannot vouch for.
        print(f"  [full] exit 0 but NOT recorded - the pieces do not make one full run: {short}.")
        return RC_COULD_NOT_RUN
    after = not_fully_staged(root)
    moved = ("HEAD moved" if git_text(root, "rev-parse", "HEAD")[1] != head else
             "the index moved" if staged_tree(root) != tree else None)
    if after or moved:
        ledger_append(d, name, ledger_entry("full", start, seconds, rc, False, tree))
        save(store, d)
        # 2, NOT 1: the suite PASSED, and an exit 1 would read as a failing suite and send
        # someone hunting a red test that does not exist.
        print(f"  [full] exit 0 but NOT recorded - the run changed what it was testing "
              f"({after or moved}), so it vouches for no commit.")
        return RC_COULD_NOT_RUN
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    d.setdefault(FULL_KEY, {})[tree] = {
        # A STAGED run has no commit yet: it names the one it was staged on, and the TREE is
        # the key a push is checked by, so the commit made next finds this record unchanged.
        "commit": None if staged else head, "staged_on": head if staged else None,
        "command": " ".join(cmd), "cwd": str(where), "exit": rc, "when": now,
        # v5: how the pass was made - 1 piece for one run, more for a combined one; 0 groups when the command kept
        # no group record. The push check reads these to say which (sub-step 5).
        "pieces": max(pieces, 1), "groups": groups,
        # v10: the groups that timed out and passed when re-run - safeguard 4, said wherever the record is.
        "rerun": reruns(gpath, key),
    }
    if staged:
        # ONE RUN FOR TEST AND FULL. The whole suite is a superset of any covering group, run
        # on exactly the content the commit carries, so it IS the commit's TEST - bound to the
        # worktree hash like every other record, so an edit after it goes STALE as any would.
        # NOT on a clean tree: there is nothing to commit, and a TEST for it would only replace
        # the record a branch already has.
        d.setdefault(name, {})["test"] = {
            "command": " ".join(cmd), "cwd": str(where), "exit": rc,
            "content": worktree_hash(root), "when": now, "declared_na": False,
            "from_full": tree,
        }
    ledger_append(d, name, ledger_entry("full", start, seconds, rc, True, tree))
    save(store, d)
    print("  [full] " + (made(d[FULL_KEY][tree]) if groups else "one run - the command kept no group record"))
    # v10, safeguard 5: the line a composed pass travels on - the PR body and the squash commit carry it.
    print(f"  [full] for the PR body and the squash commit: Full-Run: {made(d[FULL_KEY][tree])} (tree {tree[:12]})")
    print(f"  [full] exit 0 - recorded for tree {tree[:12]} "
          + (f"(staged on {head[:12]}) - and as TEST for this content, so the commit needs no "
             f"separate TEST run." if staged else f"(commit {head[:12]})."))
    return RC_OK


#: v7. The two variables `fast --narrow` sets for the command, and pops when it was not given.
NARROW_ENV = ("HOUSE_FAST_NARROW", "HOUSE_FAST_NARROWED")


def record_fast(root: Path, store: Path, cmd, cwd: Path | None = None, narrow: str | None = None) -> int:
    """v5. Run the FAST check and record it against the tree the next commit would carry - the same three conditions
    as record_full (fully staged, exit 0, nothing moved), under FAST_KEY, naming the full run it builds on. That full
    run's commit goes to the command as HOUSE_FAST_BASE, so the runner chooses from the same base the record names.

    v7: NARROW, a person's reason, goes to the command in HOUSE_FAST_NARROW, with a file named in HOUSE_FAST_NARROWED
    where the runner writes what it narrowed over. The record keeps `narrowed` {reason, paths} when the runner wrote
    it and `narrow_unused` when it did not - what HAPPENED, never only what was asked."""
    if narrow is not None and len(narrow.strip()) < MIN_REASON:
        print(f"  [fast] REFUSED - a narrowing reason needs {MIN_REASON} characters or more, and this was "
              f"{len(narrow.strip())}. Nothing was run or recorded.")
        return RC_COULD_NOT_RUN
    why = not_fully_staged(root)
    if why:
        print(f"  [fast] REFUSED - {why}. A fast check vouches for a commit, so it runs on exactly a commit's "
              f"content. Nothing was run or recorded.")
        return RC_COULD_NOT_RUN
    tree = staged_tree(root) if tree_of(root, "HEAD") else None
    if not tree:
        print("  [fast] REFUSED - there is no commit or no tree yet, so there is nothing to vouch for.")
        return RC_COULD_NOT_RUN
    head = git_text(root, "rev-parse", "HEAD")[1]
    staged = tree != tree_of(root, "HEAD")
    near = nearest_record(root, load(store).get(FULL_KEY, {}), "HEAD")
    where = Path(cwd) if cwd else root
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for k in RUN_ENV:
        env.pop(k, None)
    if near:
        env["HOUSE_FAST_BASE"] = near[0]
    else:
        env.pop("HOUSE_FAST_BASE", None)
    for k in NARROW_ENV:                   # v7: an inherited reason must never narrow a run nobody gave one for
        env.pop(k, None)
    told = store.parent / ".fast-narrowed.json"
    if narrow is not None:
        narrow = narrow.strip()
        try:
            told.unlink()                  # the gate's own scratch file: a stale one would claim a narrowing
        except OSError:
            pass
        try:
            told.parent.mkdir(parents=True, exist_ok=True)   # or the runner's answer is lost and reads as unused
        except OSError:
            pass
        env.update(HOUSE_FAST_NARROW=narrow, HOUSE_FAST_NARROWED=str(told))
        print(f"  [fast] --narrow given: '{narrow}' - the runner may skip widening for configuration only")
    print(f"  [fast] {' '.join(cmd)}")
    print(f"  [fast] in {where}, on tree {tree[:12]}, "
          + (f"building on the full run at {near[0][:12]} ({near[1].get('when', '?')})" if near else
             "with NO full run to build on - the fast command should widen to the whole suite"))
    sys.stdout.flush()
    start, t0 = time.strftime("%Y-%m-%dT%H:%M:%S"), time.monotonic()
    rc = subprocess.run(cmd, cwd=str(where), env=env, stdin=subprocess.DEVNULL).returncode
    seconds, name = time.monotonic() - t0, branch(root)
    d = load(store)
    moved = (not_fully_staged(root) or ("HEAD moved" if git_text(root, "rev-parse", "HEAD")[1] != head else
                                        "the index moved" if staged_tree(root) != tree else None)) if rc == 0 else None
    recorded = rc == 0 and not moved
    ledger_append(d, name, ledger_entry("fast", start, seconds, rc, recorded, tree))
    if recorded:
        entry = d.setdefault(FAST_KEY, {})[tree] = {
            "commit": None if staged else head, "staged_on": head if staged else None,
            "base": near[0] if near else None, "base_when": near[1].get("when") if near else None,
            "command": " ".join(cmd), "cwd": str(where), "exit": rc, "when": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        if narrow is not None:
            try:
                said = json.loads(told.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                said = None
            # A root that WIDENED (said["widened"]) makes the whole command not narrowed: several roots may answer.
            if (isinstance(said, dict) and said.get("reason") == narrow and isinstance(said.get("paths"), list)
                    and said.get("paths") and not said.get("widened")):
                entry["narrowed"] = {"reason": narrow, "paths": [str(p) for p in said["paths"]]}
                print(f"  [fast] NARROWED over {len(said['paths'])} configuration path(s): "
                      f"{', '.join(map(str, said['paths']))}")
            else:
                entry["narrow_unused"] = narrow
                print("  [fast] --narrow was given and the runner did not narrow - nothing widened, or code did")
    save(store, d)
    if rc != 0:
        print(f"  [fast] exit {rc} - NOT recorded. A failing command is not evidence.")
        return rc
    if moved:
        print(f"  [fast] exit 0 but NOT recorded - the run changed what it was testing ({moved}).")
        return RC_COULD_NOT_RUN
    print(f"  [fast] exit 0 - recorded for tree {tree[:12]}. It passes a push unless a full run is owed.")
    return RC_OK


def nearest_record(root: Path, records, rev: str):
    """v5. (commit, record) of the nearest commit from REV back - REV itself first - whose tree RECORDS holds, or None."""
    rc, out = git_text(root, "log", f"--max-count={SEARCH_DEPTH}", "--format=%H %T", rev)
    for ln in out.splitlines() if rc == 0 else []:
        parts = ln.split()
        if len(parts) == 2 and parts[1] in records:
            return parts[0], records[parts[1]]
    return None


def made(rec) -> str:
    """v5. How a full pass was made, as the push check names it (A3)."""
    pieces, groups = int(rec.get("pieces") or 1), int(rec.get("groups") or 0)
    again = rec.get("rerun") or []
    tail = f"; re-run after a time-out: {', '.join(again)}" if again else ""   # v10, safeguard 4
    if pieces > 1:
        return f"combined from {pieces} pieces, {groups} of {groups} groups{tail}"
    return (f"one run, {groups} of {groups} groups" if groups else "one run") + tail


def fast_adopted(root: Path) -> bool:
    """v5. True when a TRACKED verify.config.json has a `fast` key under `tests` - the project has chosen its fast
    list, so a push may go on a fast check. Any other project keeps the full run per push, exactly as before."""
    rc, out = git_text(root, "-c", "core.quotePath=false", "ls-files")
    for p in out.splitlines() if rc == 0 else []:
        if p == "verify.config.json" or p.endswith("/verify.config.json"):
            try:
                tests = json.loads((root / p).read_text(encoding="utf-8-sig")).get("tests")
            except (OSError, ValueError, AttributeError):
                continue
            if isinstance(tests, dict) and "fast" in tests:
                return True
    return False


def age_days(when) -> float | None:
    """Days since a record's 'when' (local time, as this script writes it), or None if it is no such time."""
    try:
        return (time.time() - time.mktime(time.strptime(str(when), "%Y-%m-%dT%H:%M:%S"))) / 86400
    except (ValueError, OverflowError):
        return None


def pushed_commits(root: Path, rev: str, remote=None, frm=None):
    """(error or None, [(sha, message)]) - the commits a push of REV carries: --from..REV, or those on no
    remote-tracking ref. v9: shared by full_owed and step_close_refusal, so the two can never read different ranges."""
    if frm and set(frm) - {"0"}:
        span = [f"{frm}..{rev}"]
    else:
        span = [rev, "--not", f"--remotes={remote}" if remote else "--remotes"]
    rc, out = git_text(root, "log", "--format=%H%x00%B%x01", *span)
    if rc != 0:
        return f"the pushed range could not be read (git exit {rc})", []
    return None, [(sha, body) for sha, _, body in (e.strip().partition("\x00") for e in out.split("\x01")) if sha]


def full_owed(root: Path, runs, rev: str, remote=None, ref=None, frm=None):
    """v5. Why this push owes a full run, or None - THE FOUR CASES, in the module docstring, first found named."""
    err, commits = pushed_commits(root, rev, remote, frm)
    if err:
        return f"{err}, so whether it closes a step is unknown"
    for sha, body in commits:
        m = STEP_CLOSED_RE.search(body)
        if m:
            return f"commit {sha[:12]} closes a step (Step-Closed: {m.group(1).strip()})"
    if ref and ref.startswith("refs/tags/"):
        return f"it pushes the tag {ref[len('refs/tags/'):]} - a publication"
    if remote:
        names = set(git_text(root, "config", "--get-all", "house.fullremotes")[1].replace(",", " ").split())
        if remote in names:
            return f"the remote {remote} is named in house.fullremotes - a publication"
    if os.environ.get("HOUSE_PUSH_FULL") == "1":
        return "HOUSE_PUSH_FULL=1 asks for it"
    near = nearest_record(root, runs, rev)
    if near is None:
        return f"no full run has passed on this history - the {SAFETY_DAYS}-day safety net"
    age = age_days(near[1].get("when"))
    if age is None or age > SAFETY_DAYS:
        return (f"the last full run passed {'at an unreadable time' if age is None else f'{age:.0f} days ago'}, "
                f"past the {SAFETY_DAYS}-day safety net")
    return None


def narrowed(rec) -> str:
    """v7. What a push check adds for a fast pass that was NARROWED: the reason and the paths, so whoever reads the
    ALLOWED line sees that configuration was taken on a person's word. Empty for any other record."""
    n = rec.get("narrowed") if isinstance(rec, dict) else None
    if not isinstance(n, dict):
        return ""
    paths = n.get("paths") or []
    return (f" - NARROWED with a reason, '{n.get('reason', '?')}', over {len(paths)} configuration path(s)"
            + (f": {', '.join(map(str, paths[:4]))}" if paths else ""))


def walk_rule(root: Path, records, rev: str, tree: str, what: str):
    """(ok, why) for RECORDS of one kind: a record on exactly this tree, or on the nearest recorded ancestor when every
    path changed since ends in .md. WHAT names the kind in the answer."""
    if tree in records:
        return True, f"a {what} passed on exactly this content ({records[tree].get('when', '?')})" + narrowed(
            records[tree])
    # ONE git call for the whole walk, commit and tree per line - not one process per ancestor.
    rc, out = git_text(root, "log", f"--max-count={SEARCH_DEPTH}", "--format=%H %T", rev)
    if rc != 0:
        return False, f"git could not walk the history (exit {rc}), so no earlier {what} can be found"
    for c, t in (ln.split() for ln in out.splitlines()[1:] if ln.strip()):
        if t not in records:
            continue
        rc2, changed = git_text(root, "-c", "core.quotePath=false", "diff", "--no-renames", "--name-only", c, rev)
        if rc2 != 0:
            return False, f"git diff exited {rc2}, so what changed since the last {what} is unknown"
        paths = [p for p in changed.splitlines() if p]
        code = [p for p in paths if not p.lower().endswith(DOC_SUFFIXES)]
        if not code:
            return True, (f"the last {what} passed at {c[:12]}; since then only {len(paths)} document(s) changed"
                          + narrowed(records[t]))
        return False, (f"the last {what} passed at {c[:12]}, and {len(code)} non-document path(s) changed since")
    return False, f"no {what} is recorded on this commit or its last {SEARCH_DEPTH} ancestors"


def check_push(root: Path, store: Path, rev: str, remote=None, ref=None, frm=None, name_only=False):
    """(True, why) the push may go · (False, why) it is refused · (None, why) no commit named.

    v5: a project that has adopted the fast check may push on a FAST record unless a full run is OWED (full_owed);
    any other project, and any owed push, is decided by THE FULL RULE below, unchanged. NAME_ONLY is the hook saying
    the ref carries no commit the remote lacks - a tag on pushed work: today's rule lets that go unchecked, and still
    does for a project with no fast key; an adopted one treats every tag push as a publication (Wouter's answer 6).
    """
    tree = tree_of(root, rev)
    if not tree:
        return None, f"'{rev}' names no commit here, so nothing was decided"
    adopted = fast_adopted(root)
    if name_only and not adopted:
        return True, "it carries no commit the remote lacks - a name only, not checked"
    # v9: A STEP CLOSE CARRIES A CURRENT CHARTER AND PLAN, adopted or not, before any full-run rule. A name-only push
    # carries no commit, so no step close.
    refusal = None if name_only else step_close_refusal(root, rev, remote, frm)
    if refusal:
        return False, refusal
    d = load(store)
    runs = d.get(FULL_KEY, {})
    if adopted:
        owed = full_owed(root, runs, rev, remote, ref, frm)
        ok, why = full_rule(root, runs, rev, tree)
        if owed:
            # Worded by the outcome (code review, 2026-12-02): an allowed push said "a full run is owed" after ALLOWED.
            return ok, (f"a full run was owed - {owed} - and one covers it: {why}" if ok else
                        f"a full run is owed - {owed}; {why}")
        if ok:
            return True, why
        fok, fwhy = walk_rule(root, d.get(FAST_KEY, {}), rev, tree, "fast check")
        if fok:
            return True, fwhy
        return False, (f"{fwhy}, and no full run covers it - run the fast check on this commit "
                       f"(`cycle_evidence.py fast -- <the fast command>`)")
    return full_rule(root, runs, rev, tree)


def full_rule(root: Path, runs, rev: str, tree: str):
    """THE FULL RULE, v2: (ok, why) on the full records alone.

    THE NEAREST RECORDED ANCESTOR, NOT ANY ONE: the question is what changed since the content a
    full run last saw, and an older run saw less of it. The NET diff from there to the pushed
    commit decides, because that is exactly what the push carries beyond what was tested.
    """
    if tree in runs:
        return True, f"a full run passed on exactly this content ({runs[tree]['when']}) - {made(runs[tree])}"
    # ONE git call for the whole walk, commit and tree per line - not one process per ancestor.
    rc, out = git_text(root, "log", f"--max-count={SEARCH_DEPTH}", "--format=%H %T", rev)
    if rc != 0:
        return False, f"git could not walk the history (exit {rc}), so no earlier full run can be found"
    for c, t in (ln.split() for ln in out.splitlines()[1:] if ln.strip()):
        if t not in runs:
            continue
        # --no-renames: with rename detection a script renamed to a .md path lists only the new
        # name, and the deletion of the script would pass as a documents-only change.
        rc2, changed = git_text(root, "-c", "core.quotePath=false", "diff", "--no-renames",
                                "--name-only", c, rev)
        if rc2 != 0:
            return False, f"git diff exited {rc2}, so what changed since the last full run is unknown"
        paths = [p for p in changed.splitlines() if p]
        code = [p for p in paths if not p.lower().endswith(DOC_SUFFIXES)]
        if not code:
            return True, (f"the last full run passed at {c[:12]}; since then only {len(paths)} "
                          f"document(s) changed")
        return False, (f"the last full run passed at {c[:12]}, and {len(code)} non-document "
                       f"path(s) changed since - run the full suite on this commit")
    return False, (f"no full run is recorded on this commit or its last {SEARCH_DEPTH} "
                   f"ancestors - run the full suite on this commit")


# --------------------------------------------------------------------------- the checks

def check_ran(rep, records) -> None:
    """THE WEAKER READING, reported as its own row: is there a record at all?

    This is the whole of what a "Verified: yes" trailer or a checklist tick can ever assert,
    and it is here so that the pair of rows can disagree. A run that passes this and fails
    the next one is telling you something neither row says alone.
    """
    absent = [p for p in PHASES if not records.get(p)]
    rep.record("a command ran and exited 0", len(PHASES),
               [f"nothing recorded for {p} on this branch" for p in absent])


def check_matches(rep, records, current: str) -> None:
    """THE CONTENT-BOUND READING, and the capability this script exists for."""
    present = [p for p in PHASES if records.get(p)]
    stale = [p for p in present if records[p]["content"] != current]
    rep.record(
        "evidence matches the current content", len(present),
        [f"{p} ran against different content - it was checked, but not in this state"
         for p in stale],
        # A DENOMINATOR OF ZERO IS VOID AND MUST NOT BE MISTAKEN FOR THE OTHER ROW'S FAIL.
        # With nothing recorded there is nothing to compare, and "no stale evidence found"
        # over 0 records is not a result. The row above already blocks, so nothing is lost.
        void_reason=None if present else
        "no evidence at all, so no hash was compared - the row above is the finding")


def check_store_safe(rep, root: Path, store: Path) -> None:
    """THE STORE MUST BE UNCOMMITTABLE, AND THAT IS A GUARD RATHER THAN A COMMENT.

    A committed pass is a pass someone else inherits without earning - and the version of
    this idea worth having is not a note beside the path saying "gitignored". A project
    adopting this points the store wherever it likes, and both ways of getting it wrong are
    silent: an ignore rule that does not cover it, and a file already tracked from before the
    rule existed. So both are tested, and the row names whichever it was.
    """
    rel = store.relative_to(root).as_posix() if store.is_relative_to(root) else None
    if rel is None:
        rep.record("the evidence store is uncommittable", 0, [],
                   void_reason=(f"the store {store} is outside the repository, so no ignore "
                                f"rule can be tested - it is also unreachable by a commit"))
        return
    problems = []
    rc, _ = git_text(root, "check-ignore", "-q", "--", rel)
    if rc == 1:
        problems.append(f"{rel} is not covered by any ignore rule - one `git add` and the "
                        f"evidence becomes committable")
    elif rc not in (0, 1):
        rep.record("the evidence store is uncommittable", 0, [],
                   void_reason=f"git check-ignore exited {rc} for {rel} - nothing was tested")
        return
    if git_text(root, "ls-files", "--error-unmatch", "--", rel)[0] == 0:
        problems.append(f"{rel} is already TRACKED - an ignore rule does not untrack a file "
                        f"that was added before it")
    rep.record("the evidence store is uncommittable", 1, problems)


#: v6. The charter, the state file and the history, each at the repository root - the files the handoff row reads.
CHARTER, STATE_FILE, HISTORY_FILE = "CLAUDE.md", "AUTO-MODE-RUN.md", "HISTORY.md"

#: v6. The store key the handoff override is declared under - `na handoff "<reason>"`. Not a phase: check_ran and
#: check_matches iterate PHASES, so a declared override can never stand in for VERIFY or TEST.
HANDOFF_KEY = "handoff"
HANDOFF_NAME = "section 7 moves with the handoff"

_PLAN_NAME = re.compile(r"^PLAN-.+\.md$")
_PURPOSE_STOP = ("|", "#", ">", "**")


def staged_blob(root: Path, spec: str):
    """v6. A file's text at HEAD (`HEAD:path`) or in the index (`:path`), or None where it is absent there."""
    r = git_bytes(root, "show", spec)
    return r.stdout.decode("utf-8", "replace").replace("\r\n", "\n") if r.returncode == 0 else None


def section(text, n: int):
    """v6. A charter's section n - from its `## n` heading to the next level-2 heading - or None without one."""
    if text is None:
        return None
    m = re.search(rf"^##[ \t]+{n}\b.*$", text, re.M)
    if not m:
        return None
    nxt = re.search(r"^##[ \t]+\S", text[m.end():], re.M)
    return text[m.start(): m.end() + nxt.start()] if nxt else text[m.start():]


def without_purpose(text):
    """v6. A plan file with every SESSION PURPOSE block removed - the line and the lines wrapped under it, up to a
    blank line or one opening a table, heading, quote or bold lead. Purpose lines say what a session is ABOUT to do,
    so a change confined to them owes section 7 nothing. Declared blind spot: an edit inside the wrapped lines."""
    if text is None:
        return None
    out, inside = [], False
    for line in text.split("\n"):
        if line.startswith("SESSION PURPOSE"):
            inside = True
        elif inside and (not line.strip() or line.startswith(_PURPOSE_STOP)):
            inside = False
        if not inside:
            out.append(line)
    return "\n".join(out)


def staged_paths(root: Path) -> list:
    """v6. Every path the next commit changes, a rename read as its two halves - quotePath off (hazard 9)."""
    r = git_bytes(root, "-c", "core.quotePath=false", "diff", "--cached", "--name-only", "--no-renames", "-z")
    return [p for p in r.stdout.decode("utf-8", "replace").split("\0") if p]


def handoff_triggers(root: Path, paths) -> list:
    """v6. The staged changes that say where the project stands - each owing section 7 a change beside it."""
    found = []
    for p in paths:
        name = p.rsplit("/", 1)[-1]
        if p in (STATE_FILE, HISTORY_FILE):
            found.append(p)
        elif _PLAN_NAME.match(name) and not name.endswith("-TEMPLATE.md"):
            if without_purpose(staged_blob(root, f"HEAD:{p}")) != without_purpose(staged_blob(root, f":{p}")):
                found.append(p)
        elif p == CHARTER and section(staged_blob(root, f"HEAD:{p}"), 3) != section(staged_blob(root, f":{p}"), 3):
            found.append(f"{p} section 3")
    return found


def check_handoff(rep, root: Path, records, current: str) -> None:
    """v6. A COMMIT THAT MOVES THE PLAN, THE STATE FILE, THE HISTORY OR SECTION 3 MOVES SECTION 7 WITH IT.

    The fault it closes was measured in a project: section 7 replaced at 10:25 and 12:08, then not for 2.5 hours
    while a hop run, a merge, an install and a log fold-in landed - every one a commit, none touching the handoff,
    and a person had to ask. A closing ritual fires only where a session closes; this fires at every commit, so it
    catches the long attended session too. N/A where the index holds no root CLAUDE.md with a `## 7` heading;
    an override is `na handoff "<reason>"`, bound to the content like any declared N/A."""
    new = staged_blob(root, f":{CHARTER}")
    if section(new, 7) is None:
        rep.record(HANDOFF_NAME, 0, [], na_reason=(
            f"no {CHARTER} at the root" if new is None else f"{CHARTER} has no `## 7` heading") +
            " - no seven-section handoff for this row to ask for")
        return
    triggers = handoff_triggers(root, staged_paths(root))
    moved = section(staged_blob(root, f"HEAD:{CHARTER}"), 7) != section(new, 7)
    if triggers and not moved:
        o = records.get(HANDOFF_KEY)
        if o and o.get("declared_na") and o.get("content") == current:
            rep.record(HANDOFF_NAME, 1, [], na_reason=f"OVERRIDDEN - {o['reason']}")
            return
        stale = " (an override was declared, but against other content)" if o else ""
        rep.record(HANDOFF_NAME, 1, [
            f"{t} is staged but section 7 of {CHARTER} is not - replace the handoff, or "
            f"`na handoff \"<why it need not move>\"`{stale}" for t in triggers])
        return
    rep.record(HANDOFF_NAME, 1, [])


# --------------------------------------------------------------------------- v9: charter and plan-file currency

#: v9. The charter sections a step close reviews - Wouter's answer of 11:45, 2026-12-03: the description (2), the plan
#: (3) and the structure (6). Section 7 has its own row (v6), every commit. FIXED, for the reason PHASES is.
REVIEW_SECTIONS = (2, 3, 6)
#: v9. A section unchanged in a step passes on a line holding both phrases and a date no earlier than the step's start.
_REREAD = re.compile(r"re-read.*still true|still true.*re-read", re.I)
_DAY = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
_SUBSTEPS = re.compile(r"sub-steps?\s+(\d+)(?:\s*(?:[–-]|to)\s*(\d+))?", re.I)
#: v9. The report's window when no Step-Closed: commit marks where the current step began.
CURRENCY_DAYS = 30


def flat(text):
    """v9. TEXT with its whitespace folded - a re-wrapped paragraph or a trailing space is not a review."""
    return None if text is None else " ".join(text.split())


def reread_day(text):
    """v9. The latest date on a line of TEXT holding both `re-read` and `still true`, or None."""
    days = [d for line in (text or "").split("\n") if _REREAD.search(line) for d in _DAY.findall(line)]
    return max(days) if days else None


def step_start(root: Path, rev: str, inclusive: bool = False):
    """v9. (sha, YYYY-MM-DD) of the nearest commit carrying `Step-Closed:` at or before REV - REV itself only when
    INCLUSIVE - which is where the step REV closes began; (None, None) when none is found in SEARCH_DEPTH commits, the
    whole history then being the step (declared)."""
    rc, out = git_text(root, "log", f"--max-count={SEARCH_DEPTH}", "--format=%H%x00%cs%x00%B%x01",
                       rev if inclusive else f"{rev}^")
    if rc != 0:
        return None, None
    for entry in out.split("\x01"):
        sha, _, rest = entry.strip().partition("\x00")
        day, _, body = rest.partition("\x00")
        if sha and STEP_CLOSED_RE.search(body):
            return sha, day
    return None, None


def plan_rows(text, kind: str) -> dict:
    """v9. {number: (status cell, whole row)} from every table whose header reads `| # | KIND |` - KIND `step` or
    `sub-step`, PLAN-TEMPLATE.md's two tables, the status being the LAST cell."""
    rows, inside = {}, False
    for line in (text or "").split("\n"):
        if not line.startswith("|"):
            inside = False
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0] == "#":
            inside = cells[1].strip("* ").lower() == kind
        elif inside and cells[0].strip("* ").isdigit():
            rows[int(cells[0].strip("* "))] = (cells[-1], line)
    return rows


def reads_done(status) -> bool:
    """v9. A status cell that opens with DONE or N/A, emphasis ignored. Declared blind spot: `DONE save X` reads DONE."""
    s = (status or "").replace("*", "").replace("_", "").strip().upper()
    return s.startswith("DONE") or s.startswith("N/A")


def status_cell(text):
    """v9. The plan header's `| **status** | ... |` cell, or None."""
    m = re.search(r"^\|\s*\*{0,2}status\*{0,2}\s*\|(.*)$", text or "", re.M | re.I)
    return m.group(1).strip().rstrip("|").strip() if m else None


def named_substeps(row: str) -> list:
    """v9. The sub-step numbers a step row names - `sub-steps 15–17`, `sub-step 4`."""
    found = set()
    for a, b in _SUBSTEPS.findall(row or ""):
        lo, hi = int(a), int(b) if b else int(a)
        found.update(range(lo, hi + 1) if 0 <= hi - lo < 100 else (lo,))
    return sorted(found)


def _at(rev):
    """v9. The blob spec prefix for REV - None meaning the index, the commit about to be made."""
    return ":" if rev is None else f"{rev}:"


def live_plans(root: Path, rev, start) -> list:
    """v9. The plan files a step close reads: every root `PLAN-*.md` but a template at REV (None: the index); none
    there, an `archive/PLAN-*.md` the step changed and REV still holds - a phase's last close archives its plan."""
    rc, out = (git_text(root, "-c", "core.quotePath=false", "ls-files") if rev is None else
               git_text(root, "-c", "core.quotePath=false", "ls-tree", "--name-only", "-r", rev))
    paths = out.splitlines() if rc == 0 else []
    live = [p for p in paths if "/" not in p and _PLAN_NAME.match(p) and not p.endswith("-TEMPLATE.md")]
    if live:
        return live
    archived = [p for p in paths if p.startswith("archive/") and _PLAN_NAME.match(p.rsplit("/", 1)[-1])
                and not p.endswith("-TEMPLATE.md")]
    # No step start: no archived plan is read - without one, which the step changed cannot be told (declared).
    return [p for p in archived if staged_blob(root, f"{start}:{p}") != staged_blob(root, f"{_at(rev)}{p}")] \
        if start else []


def section_verdict(new, old, n: int, day, where: str = "the step"):
    """v9. (ok, words) for charter section N: CHANGED between OLD and NEW, whitespace folded, or carrying a dated
    re-read line no earlier than DAY; ok None where NEW has no section N - skipped, the house rule for a missing one."""
    s = section(new, n)
    if s is None:
        return None, "the charter has none - skipped, nothing plays its part"
    if flat(s) != flat(section(old, n)):
        return True, f"changed in {where}"
    d = reread_day(s)
    if d and (day is None or d >= day):
        return True, f"unchanged, re-read {d}"
    return False, (f"did not change in {where} and carries no `re-read ... still true` line dated "
                   f"{day or 'in it'} or later")


def step_currency(root: Path, rev=None, at=None):
    """v9. THE REVIEW STAMP AND THE PLAN AT A STEP CLOSE - Wouter's answers of 11:45, 2026-12-03. (problems, notes)
    for REV, a commit that closes a step, or None for the index - the commit about to be made. AT, when given, is the
    commit whose CONTENT is read - the pushed tip - so a commit after a stale close repairs it, never a rewrite.

    The step is every commit since the nearest earlier `Step-Closed:` commit. SECTIONS 2, 3 AND 6 of the root CLAUDE.md
    each changed in it or carry a dated re-read line (section_verdict). THE LIVE PLAN FILE has a step row turned DONE
    in it - the closed step, found by what the plan SAYS, since the `Step-Closed:` line's name matched its plan row in
    0 of 2 real closes - every sub-step that row names reading DONE or N/A (a row naming none: every sub-step row), and
    its status row changed in the step and naming what is `next`. Measured cause: a project's charter commits touched
    section 7 in 36 of 46 and sections 2 and 6 in none, and this repository's plan carried a step `BUILT` after its
    merge and a status row naming the step before as next - each through a step close. No override: the re-read line
    is the honest way through for a section, N/A with its reason for a sub-step."""
    problems, notes = [], []
    start, day = step_start(root, "HEAD", inclusive=True) if rev is None else step_start(root, rev)
    notes.append(f"the step began after {start[:12]} ({day})" if start else
                 f"no earlier Step-Closed: commit in {SEARCH_DEPTH} - the whole history is the step")
    if at is not None:
        rev = at                            # the content read from here on; the step's start is fixed above
        notes.append(f"read at {at[:12]}, the pushed tip")
    new = staged_blob(root, f"{_at(rev)}{CHARTER}")
    old = staged_blob(root, f"{start}:{CHARTER}") if start else None
    if new is None:
        notes.append(f"no {CHARTER} at the root - no section to review")
    else:
        for n in REVIEW_SECTIONS:
            ok, words = section_verdict(new, old, n, day)
            (notes if ok is not False else problems).append(f"{CHARTER} section {n}: {words}")
    plans = live_plans(root, rev, start)
    if not plans:
        notes.append("no live PLAN-*.md - no plan file to read")
    for p in plans:
        text = staged_blob(root, f"{_at(rev)}{p}")
        before = staged_blob(root, f"{start}:{p}") if start else None
        steps, was = plan_rows(text, "step"), plan_rows(before, "step")
        subs = plan_rows(text, "sub-step")
        closed = [k for k, (st, _) in sorted(steps.items()) if reads_done(st) and not reads_done(was.get(k, ("",))[0])]
        if not closed:
            problems.append(f"{p}: no step row turned DONE in the step - mark the step this commit closes DONE")
        for k in closed:
            named = named_substeps(steps[k][1]) or sorted(subs)
            open_ = [i for i in named if not reads_done(subs.get(i, ("",))[0])]
            notes.append(f"{p}: step {k} turned DONE - {len(named) - len(open_)} of {len(named)} of its sub-steps "
                         f"read DONE or N/A")
            problems += [f"{p}: step {k} is DONE but sub-step {i} " + ("has no row" if i not in subs else
                         "does not read DONE or N/A") for i in open_]
        now, then = status_cell(text), status_cell(before)
        if now is None:
            problems.append(f"{p}: no `| **status** |` row")
        elif flat(now) == flat(then):
            problems.append(f"{p}: the status row did not change in the step - say where the phase stands and what is next")
        elif not re.search(r"\bnext\b", now, re.I):
            problems.append(f"{p}: the status row does not name what is next")
        else:
            notes.append(f"{p}: the status row moved and names what is next")
    return problems, notes


def step_close_refusal(root: Path, rev: str, remote=None, frm=None):
    """v9. Why the push of REV is refused for a step close whose charter or plan is not current, or None. Every
    project, adopted or not - the one place every step close passes through. An unreadable range refuses nothing
    here; the full-run rules below decide it as before.

    TWO RULES FROM THE CODE REVIEW (2026-12-04). A close is judged on the PUSHED TIP's content, so a follow-up commit
    repairs a stale close - judged on its own tree, no commit could, and the only way out was a history rewrite the
    AUTO MODE guard forbids. And a close already on ANY remote-tracking ref is never re-judged: a push to a new remote
    has a range of the whole history, and a close pushed before v9 cannot be changed by anyone."""
    err, commits = pushed_commits(root, rev, remote, frm)
    rc, out = git_text(root, "rev-list", rev, "--not", "--remotes")
    fresh = set(out.split()) if rc == 0 else None
    for sha, body in [] if err else commits:
        m = STEP_CLOSED_RE.search(body)
        if not m or (fresh is not None and sha not in fresh):
            continue
        problems, _ = step_currency(root, sha, at=git_text(root, "rev-parse", rev)[1] or rev)
        if problems:
            return (f"commit {sha[:12]} closes a step (Step-Closed: {m.group(1).strip()}), and the charter or plan "
                    f"is not current - {'; '.join(problems)}. `cycle_evidence.py step-close {sha[:12]}` prints the "
                    f"whole verdict")
    return None


def charter_history(root: Path, *span) -> list:
    """v9. [(sha, YYYY-MM-DD, text before, text after)] for every commit in SPAN that changed the root CLAUDE.md, newest
    first - in TWO git calls, `log --raw` for the blob ids and one `cat-file --batch` for their text, since a process
    per commit cost 219 s over this repository's history (measured 2026-12-04). A merge, which `--raw` lists without a
    diff, is skipped: its change is its parents'."""
    rc, out = git_text(root, "-c", "core.quotePath=false", "log", "--format=%x01%H %cs", "--raw", "--no-abbrev",
                       "--no-renames", *span, "--", CHARTER)
    if rc != 0:
        return []
    entries = []
    for chunk in out.split("\x01"):
        lines = [ln for ln in chunk.split("\n") if ln.strip()]
        raw = [ln for ln in lines[1:] if ln.startswith(":") and ln.split("\t", 1)[-1] == CHARTER]
        if lines and raw:
            sha, day = lines[0].split()
            meta = raw[0].split("\t", 1)[0].split()
            entries.append((sha, day, meta[2], meta[3]))
    ids = sorted({b for e in entries for b in e[2:] if set(b) != {"0"}})
    r = subprocess.run(["git", "cat-file", "--batch"], cwd=str(root), input="\n".join(ids).encode("ascii") + b"\n",
                       capture_output=True)
    blobs, data = {}, r.stdout
    while data:
        head, _, data = data.partition(b"\n")
        parts = head.split()
        if len(parts) < 3 or parts[1] != b"blob":
            continue
        size = int(parts[2])
        blobs[parts[0].decode("ascii")] = data[:size].decode("utf-8", "replace").replace("\r\n", "\n")
        data = data[size + 1:]
    return [(sha, day, blobs.get(old), blobs.get(new)) for sha, day, old, new in entries]


def currency_report(root: Path, since=None):
    """v9 (phase 11, sub-step 17). (exit code, lines): where a charter fell behind its repository - read-only.

    THE WINDOW is the current step - since the nearest `Step-Closed:` commit, the step HEAD closes when HEAD carries
    one - else CURRENCY_DAYS days, or SINCE (YYYY-MM-DD). Per top-level section: the commits in it that changed the
    section and the date it last changed (whitespace folded); for REVIEW_SECTIONS a verdict, CURRENT or STALE, by
    step_currency's own rule, QUIET where the window holds no commit; per live plan file, whether it moved and whether
    its status row names what is next; beside them the repository's own activity. Exit 1 when anything reads STALE."""
    rc, head = git_text(root, "rev-parse", "--verify", "-q", "HEAD")
    if rc != 0:
        return RC_COULD_NOT_RUN, ["VOID: no commit here, so there is no history to read"]
    if since:
        rc, base = git_text(root, "rev-list", "-1", f"--before={since}T00:00:00", "HEAD")
        base, day, how = (base or None), since, f"since {since}, as asked"
    else:
        _, body = git_text(root, "log", "-1", "--format=%B", "HEAD")
        base, day = step_start(root, "HEAD", inclusive=not STEP_CLOSED_RE.search(body))
        how = (f"the current step, since {base[:12]} ({day})" if base else "")
        if not base:
            day = time.strftime("%Y-%m-%d", time.localtime(time.time() - CURRENCY_DAYS * 86400))
            rc, base = git_text(root, "rev-list", "-1", f"--before={day}T00:00:00", "HEAD")
            base, how = base or None, f"no Step-Closed: commit, so the last {CURRENCY_DAYS} days, since {day}"
    span = [f"{base}..HEAD"] if base else ["HEAD"]
    rc, out = git_text(root, "-c", "core.quotePath=false", "log", "--format=%x01%H %cs", "--name-only",
                       "--no-renames", *span)
    if rc != 0:
        return RC_COULD_NOT_RUN, [f"VOID: git log exited {rc}, so the window could not be read"]
    commits = [c.strip().split("\n") for c in out.split("\x01") if c.strip()]
    other = sum(1 for c in commits if any(p and p != CHARTER for p in c[1:]))
    lines = [f"CHARTER CURRENCY - {root.name}", f"  window: {how}",
             f"  activity: {len(commits)} commit(s) in the window, {other} touching more than {CHARTER}"]
    new, old = staged_blob(root, f"HEAD:{CHARTER}"), staged_blob(root, f"{base}:{CHARTER}") if base else None
    if new is None:
        return RC_COULD_NOT_RUN, lines + [f"VOID: no {CHARTER} at the root, so no section to read"]
    names = [int(m.group(1)) for m in re.finditer(r"^##[ \t]+(\d+)\b", new, re.M)]
    changed, last = {n: 0 for n in names}, {}
    inside = {c[0].split()[0] for c in commits}
    # ONE WALK, newest first, at most SEARCH_DEPTH charter commits: inside the window it counts, and a section untouched
    # there still gets its real last date from before it - the number a reader needs to see how far it fell behind.
    for sha, cday, b, a in charter_history(root, f"--max-count={SEARCH_DEPTH}", "HEAD"):
        for n in names:
            if flat(section(a, n)) != flat(section(b, n)):
                if sha in inside:
                    changed[n] += 1
                last.setdefault(n, cday)
        if not (sha in inside) and all(n in last for n in names):
            break
    stale = 0
    for n in names:
        verdict = ""
        if n in REVIEW_SECTIONS:
            ok, words = section_verdict(new, old, n, day, "the step" if not since and "step" in how else "the window")
            verdict = "QUIET - nothing happened" if not commits else ("CURRENT" if ok else "STALE") + f" - {words}"
            stale += bool(commits) and ok is False
        lines.append(f"  section {n:<2} changed in {changed[n]:>3} commit(s) of the window; last "
                     f"{last.get(n, f'not in {SEARCH_DEPTH} charter commits')}" + (f"   {verdict}" if verdict else ""))
    for p in live_plans(root, "HEAD", base):
        text, before = staged_blob(root, f"HEAD:{p}"), staged_blob(root, f"{base}:{p}") if base else None
        moved = flat(text) != flat(before)
        st = status_cell(text)
        nxt = bool(st and re.search(r"\bnext\b", st, re.I))
        bad = bool(commits) and (not moved or not nxt)
        stale += bad
        subs = plan_rows(text, "sub-step")
        lines.append(f"  plan {p}: {'moved' if moved else 'did NOT move'} in the window; status row "
                     f"{'names what is next' if nxt else 'names nothing next'}; "
                     f"{sum(not reads_done(s) for s, _ in subs.values())} of {len(subs)} sub-step rows open"
                     + ("   STALE" if bad else ""))
    lines.append(f"  VERDICT: {'STALE - ' + str(stale) + ' item(s) behind the work' if stale else 'CURRENT'}")
    return (RC_FAILED if stale else RC_OK), lines


def check(root: Path, store: Path) -> Report:
    """The four rows a pre-commit hook reads. Building the Report is all this does."""
    rep = Report()
    records = load(store).get(branch(root), {})
    current = worktree_hash(root)
    check_ran(rep, records)
    check_matches(rep, records, current)
    check_store_safe(rep, root, store)
    check_handoff(rep, root, records, current)
    return rep


# --------------------------------------------------------------------------- the report

def print_phases(root: Path, records, current: str) -> None:
    """One line per phase, in a reader's words rather than the report's."""
    for p in PHASES:
        e = records.get(p)
        if not e:
            state = "MISSING - nothing has been recorded"
        elif e["content"] != current:
            state = "STALE - the content changed after this ran"
        elif e["declared_na"]:
            state = f"declared N/A - {e['reason'][:52]}"
        else:
            state = f"ok - {e['command'][:52]}"
        print(f"  {p.upper():<7} {state}")


#: v4. What `status --passes --since` accepts: an ISO date, to the second at most. Compared as
#: TEXT against each run's start, which is the same format, so a prefix such as a bare date works.
SINCE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}(:\d{2}(:\d{2})?)?)?$")


def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def tally(runs, repeats: int) -> str:
    """One phase's line: runs, whole repeats, red, recorded, seconds."""
    red = sum(1 for e in runs if e.get("exit") != 0)
    kept = sum(1 for e in runs if e.get("recorded"))
    secs = sum(e.get("seconds", 0) for e in runs)
    return (f"{_plural(len(runs), 'run')}, {_plural(repeats, 'repeat')}, {red} red, "
            f"{kept} recorded, {secs:.1f} s")


def print_passes(root: Path, store: Path, since: str | None) -> None:
    """v4. `status --passes`: every run the ledger kept for this branch, then each phase's tally.

    A REPEAT IS EVERY WHOLE RUN OF A PHASE AFTER ITS FIRST, red or green, on any content - the
    measure the before-figure used, and the one HEAVY CHECKS ONCE A SESSION is about. Whether a
    repeat was NEEDED is a judgement this cannot make; it makes the count impossible to miss.
    `n of N` is printed against everything kept, so a --since filter never hides runs silently."""
    name = branch(root)
    kept = load(store).get(LEDGER_KEY, {}).get(name, [])
    shown = [e for e in kept if not since or e.get("start", "") >= since]
    print(f"PASSES - branch {name or '(detached)'} - store {store}")
    print(f"  {len(shown)} of {len(kept)} runs in the ledger for this branch"
          f"{f' since {since}' if since else ''} - it keeps the last {LEDGER_CAP}")
    for e in shown:
        print(f"  {e.get('start', '?'):<19}  {e.get('phase', '?').upper():<6} "
              f"{e.get('seconds', 0):>8.1f} s  exit {e.get('exit', '?')!s:<4} "
              f"{'recorded' if e.get('recorded') else 'NOT recorded':<13} {e.get('hash', '')}")
    print("  per phase - a REPEAT is every whole run of a phase after its first:")
    total = 0
    for p in LEDGER_PHASES:
        mine = [e for e in shown if e.get("phase") == p]
        total += max(0, len(mine) - 1)
        print(f"  {p.upper():<7} {tally(mine, max(0, len(mine) - 1))}")
    print(f"  {'ALL':<7} {tally(shown, total)}")


def print_blocked(store_hint: str) -> None:
    """The blocking message, WITH THE LIMITS OF THE GATE INSIDE IT.

    Stating what this does not prove belongs here and nowhere else: a docstring is read by
    whoever maintains the script, and this text by whoever is being stopped by it. The second
    reader is the one who might otherwise take a green gate for a guarantee.
    """
    print()
    print("  COMMIT BLOCKED.")
    print()
    print(f"    {store_hint} verify -- <your verify command>")
    print(f"    {store_hint} test   -- <your test command>")
    print(f"    {store_hint} na verify \"<why it does not apply>\"")
    print()
    print("  This proves a command RAN against this content and exited 0. It does NOT prove")
    print("  the command was a good one - nothing can. A negative test can pass while")
    print("  failing to make its own violation, and no gate would see it.")


def load_config(root: Path):
    return load_section(root, "cycle", DEFAULT_CONFIG)


def main(argv):
    """A FLAG IS ONLY A FLAG IN FIRST POSITION, and that is a fix rather than a style.

    This script's other subcommands take a whole command line after `--`, so the usual house
    idiom - `if "--selftest" in argv` - scans the PAYLOAD as well as the wrapper. Measured on
    the first real use: recording `test -- ... run_tests.py --selftest` ran THIS script's own
    selftest, printed PASS, exited 0, and recorded nothing. Every signal said it had worked.
    The defect is general to any wrapper whose arguments include another program's.
    """
    safe_stdout()
    flag = argv[0] if argv else ""
    if flag == "--selftest":
        return selftest_quick() if argv[1:2] == ["quick"] else selftest()

    root, err = repo_root(Path.cwd())
    if err:
        print(f"VOID: {err}. Nothing was checked.")
        return RC_COULD_NOT_RUN

    if flag == "--write-config":
        write_section(root, "cycle", DEFAULT_CONFIG, CONFIG_COMMENT)
        return RC_OK

    cfg = load_config(root)
    store = store_path(root, cfg)
    hint = "uv run python <path to>/cycle_evidence.py"

    if not argv:
        print(__doc__.strip())
        return RC_COULD_NOT_RUN

    cmd, rest = argv[0], argv[1:]

    if cmd == "status":
        if rest and rest[0] == "--passes":
            since = None
            if len(rest) == 3 and rest[1] == "--since" and SINCE_RE.match(rest[2]):
                since = rest[2]
            elif len(rest) != 1:
                print("  status --passes takes nothing, or --since YYYY-MM-DD[THH[:MM[:SS]]]")
                return RC_COULD_NOT_RUN
            print_passes(root, store, since)
            return RC_OK
        print(f"root  {root}")
        print(f"store {store}")
        print(json.dumps(load(store).get(branch(root), {}), indent=1))
        print(f"full runs recorded: {len(load(store).get(FULL_KEY, {}))}")
        print(f"runs in the pass ledger on this branch: "
              f"{len(load(store).get(LEDGER_KEY, {}).get(branch(root), []))} - status --passes lists them")
        return RC_OK

    if cmd == "na":
        if len(rest) < 1 or rest[0] not in PHASES + (HANDOFF_KEY,):
            print(f"  na needs a phase: {' or '.join(PHASES)} - or {HANDOFF_KEY}, the section 7 override (v6)")
            return RC_COULD_NOT_RUN
        return declare_na(root, store, rest[0], " ".join(rest[1:]))

    if cmd in PHASES:
        if rest and rest[0] == "--":
            rest = rest[1:]
        if not rest:
            print("  give a command to run after --")
            return RC_COULD_NOT_RUN
        return record(root, store, cmd, rest, cwd=Path.cwd())

    if cmd == "full":
        resume = bool(rest) and rest[0] == "--resume"     # v5: a flag only BEFORE the --, never in the payload
        if resume:
            rest = rest[1:]
        if rest and rest[0] == "--":
            rest = rest[1:]
        if not rest:
            print("  give the full test command after --")
            return RC_COULD_NOT_RUN
        return record_full(root, store, rest, cwd=Path.cwd(), resume=resume)

    if cmd == "fast":
        narrow = None
        if rest and rest[0] == "--narrow":     # v7: a flag only BEFORE the --, never in the payload
            if len(rest) < 2 or rest[1] == "--":
                print('  fast --narrow needs a reason: fast --narrow "<15+ characters>" -- <the fast command>')
                return RC_COULD_NOT_RUN
            narrow, rest = rest[1], rest[2:]
        if rest and rest[0] == "--":
            rest = rest[1:]
        if not rest:
            print("  give the fast test command after --")
            return RC_COULD_NOT_RUN
        return record_fast(root, store, rest, cwd=Path.cwd(), narrow=narrow)

    if cmd == "check-push":
        if not rest:
            print("  check-push needs exactly one commit")
            return RC_COULD_NOT_RUN
        commit, opts, kw = rest[0], rest[1:], {}
        while opts:                        # v5: what the pre-push hook knows about this ref, each optional
            if opts[0] in ("--remote", "--ref", "--from") and len(opts) >= 2:
                kw[opts[0][2:]] = opts[1]
                opts = opts[2:]
            elif opts[0] == "--name-only":
                kw["name_only"] = True
                opts = opts[1:]
            else:
                print("  check-push takes <commit> [--remote <name>] [--ref <remote ref>] [--from <remote sha>] "
                      "[--name-only]")
                return RC_COULD_NOT_RUN
        ok, why = check_push(root, store, commit, remote=kw.get("remote"), ref=kw.get("ref"), frm=kw.get("from"),
                             name_only=kw.get("name_only", False))
        print(f"  PUSH {'ALLOWED' if ok else 'REFUSED' if ok is False else 'VOID'} - {why}")
        return RC_OK if ok else RC_FAILED if ok is False else RC_COULD_NOT_RUN

    if cmd == "step-close":                # v9: the review stamp and the plan, read BEFORE a step-closing push
        if len(rest) > 1:
            print("  step-close takes one commit, or nothing for the commit about to be made (the index)")
            return RC_COULD_NOT_RUN
        rev = rest[0] if rest else None
        if rev is None and STEP_CLOSED_RE.search(git_text(root, "log", "-1", "--format=%B", "HEAD")[1]):
            rev = "HEAD"                   # code review: the close is already made - read ITS step, not an empty one
            print("  HEAD already closes a step, so its step is read - name a commit to read another")
        if rev is not None and not tree_of(root, rev):
            print(f"  VOID - '{rev}' names no commit here, so nothing was read")
            return RC_COULD_NOT_RUN
        problems, notes = step_currency(root, rev)
        print(f"STEP CLOSE - {'the index, the commit about to be made' if rev is None else rev}")
        for line in notes:
            print(f"  ok    {line}")
        for line in problems:
            print(f"  STALE {line}")
        print(f"VERDICT: {'REFUSED - ' + str(len(problems)) + ' item(s) behind the work' if problems else 'CURRENT'}")
        return RC_FAILED if problems else RC_OK

    if cmd == "currency":                  # v9: the per-section report, read-only (phase 11, sub-step 17)
        target, since = root, None
        while rest:
            if rest[0] == "--root" and len(rest) >= 2:
                target, err = repo_root(Path(rest[1]))
                if err:
                    print(f"VOID: {err}. Nothing was read.")
                    return RC_COULD_NOT_RUN
                rest = rest[2:]
            elif rest[0] == "--since" and len(rest) >= 2 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", rest[1]):
                since, rest = rest[1], rest[2:]
            else:
                print("  currency takes [--root <project folder>] [--since YYYY-MM-DD]")
                return RC_COULD_NOT_RUN
        rc, lines = currency_report(target, since)
        print("\n".join(lines))
        return rc

    if cmd != "check":
        print(f"  unknown: {cmd}")
        return RC_COULD_NOT_RUN

    rep = check(root, store)
    print("=" * 88)
    print(f"CYCLE EVIDENCE - branch {branch(root) or '(detached)'}")
    print(f"  root  {root}")
    print(f"  store {store}")
    print("=" * 88)
    print_phases(root, load(store).get(branch(root), {}), worktree_hash(root))
    print()
    print(rep.render(name_width=38))
    if rep.failed:
        print_blocked(hint)
    else:
        print("\n  Both phases have evidence matching the current working tree.")
    print("=" * 88)
    print(f"VERDICT: {rep.verdict()}")
    line = rep.judge_line()
    if line:
        print(line)
    return rep.exit_code


# ------------------------------------------------------------------------------ selftest

def _fixture_config(git_dir: Path, settings: dict) -> None:
    """Write ONE FIXTURE repository's settings into its own config FILE, without a git process.

    Each `git config` call is a process of its own - measured, three per fixture, 123 in this
    selftest - and after every commit git starts `git maintenance run --auto`, which in a
    throwaway repository of a few objects finds nothing to do - 48. So both go into the config
    file init made, and the repository ends as the calls left it, which is all a check reads.
    NOT BY ENVIRONMENT: git_bytes is shared with the checks under test, whose own git calls must
    not change, and a case commits again later, so the identity has to live in the repository.
    Every value is quoted, so a space, `#` or `;` in it stays part of it. Raises if init made no
    config, so a fixture that did not set up is named rather than every case after it failing
    for a reason nobody gave."""
    cfg = git_dir / "config"
    if not cfg.is_file():
        raise FileNotFoundError(f"no git config at {cfg} - the fixture's init did not make one")
    sections: dict = {}
    for key, value in settings.items():
        section, name = key.split(".")
        quoted = value.replace("\\", "\\\\").replace('"', '\\"')
        sections.setdefault(section, []).append(f'\t{name} = "{quoted}"\n')
    block = "".join(f"[{s}]\n" + "".join(lines) for s, lines in sections.items())
    body = cfg.read_bytes()
    cfg.write_bytes(body + (b"" if body.endswith(b"\n") else b"\n") + block.encode("utf-8"))


_BASE: list = []          # the base repository's .git, once _base_git() has built it


def _base_git() -> Path:
    """THE ONE `git init` A SELFTEST RUN MAKES: a base repository, initialised and configured
    once, whose `.git` every fixture copies. Measured, each of 41 fixtures here started its own
    `init` for an empty repository that is the same every time. Built on first use in a folder
    of its own, OUTSIDE the selftest's, so no case sees it, and removed at exit. A copy is what
    `init` gave - the same files, config and branch, made on the same filesystem - and each
    fixture still runs its own `add` and `commit`, so every commit is made as before."""
    if not _BASE:
        home = Path(tempfile.mkdtemp(prefix="cycle_evidence_base_"))
        atexit.register(shutil.rmtree, home, True)
        git_bytes(home, "init", "-q")
        _fixture_config(home / ".git", {"maintenance.auto": "false", "user.email": "noreply@example.invalid",
                                        "user.name": "selftest", "commit.gpgsign": "false"})
        _BASE.append(home / ".git")
    return _BASE[0]


def _repo(tmp: Path, name: str, ignore: str = "temp/\n") -> Path:
    """A real, tiny git repository. REAL because every claim here is about git's answers -
    a stub would test the stub. Identity is set locally so a machine with no global config
    can still commit, and it is a noreply address for the reason this house always gives.
    Automatic housekeeping is off, and both go in by file - _fixture_config says why. The
    empty repository is a copy of one built once - _base_git says why."""
    d = tmp / name
    d.mkdir(parents=True, exist_ok=True)
    shutil.copytree(_base_git(), d / ".git")
    (d / ".gitignore").write_bytes(ignore.encode("utf-8"))
    (d / "tracked.txt").write_bytes(b"content A\n")
    git_bytes(d, "add", "-A")
    git_bytes(d, "commit", "-q", "-m", "base")
    return d


def _store(d: Path) -> Path:
    return store_path(d, DEFAULT_CONFIG)


def _recorded(d: Path) -> None:
    """Evidence for both phases, against whatever the content is NOW."""
    for p in PHASES:
        h = worktree_hash(d)
        s = _store(d)
        rec = load(s)
        rec.setdefault(branch(d), {})[p] = {
            "command": f"echo {p}", "exit": 0, "content": h,
            "when": "2026-01-01T00:00:00", "declared_na": False}
        save(s, rec)


def _status(d: Path, row: str) -> str:
    return check(d, _store(d)).status_of(row)


def _has_record(d: Path, phase: str) -> str:
    """PASS if something was recorded for this phase, FAIL if not.

    A ROW STATUS WOULD NOT DO HERE, and that is not fussiness. "Nothing was recorded" and
    "the wrong thing was recorded" both surface as one FAIL on the report, so a case reading
    the row cannot show which of the two it caught - and both arms of the pair would read
    FAIL, which is precisely the one-sided case this house refuses.
    """
    return PASS if load(_store(d)).get(branch(d), {}).get(phase) else FAIL


RAN = "a command ran and exited 0"
MATCHES = "evidence matches the current content"
SAFE = "the evidence store is uncommittable"


def _stale(tmp: Path, name: str) -> Path:
    """Recorded, THEN the content changed. THE ONE FIXTURE THE WHOLE SCRIPT IS FOR, and it
    is a named function rather than a closure because the acceptance assertion needs the
    same fixture the case table uses - two builders that agree today are two builders."""
    d = _repo(tmp, name)
    _recorded(d)
    (d / "tracked.txt").write_bytes(b"content B\n")
    return d


def _full_count(d: Path) -> int:
    return len(load(_store(d)).get(FULL_KEY, {}))


def _has_full(d: Path) -> str:
    """PASS if a full run was recorded, FAIL if not - read off the store, for _has_record's reason."""
    return PASS if _full_count(d) else FAIL


def _push(d: Path, rev: str = "HEAD") -> str:
    ok, _why = check_push(d, _store(d), rev)
    return PASS if ok else FAIL if ok is False else VOID


def _commit(d: Path, name: str, body: bytes, *extra: str) -> None:
    (d / name).write_bytes(body)
    git_bytes(d, "add", "-A")
    git_bytes(d, "commit", "-q", *extra, "-m", "next")


#: v4. The file the CLI cases run - this one, unless a red-first or mutant harness points it at
#: a copy, which is the only reason it is a name rather than __file__ inline.
_SCRIPT = Path(__file__).resolve()


def _cli(d: Path, *a):
    """v4. THIS SCRIPT RUN AS A PERSON OR A HOOK RUNS IT - its own process, in the fixture - so a
    case reads what `status --passes` PRINTS, the only thing anyone counting passes ever sees."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, str(_SCRIPT), *a], cwd=str(d), capture_output=True,
                       stdin=subprocess.DEVNULL, env=env, timeout=120)
    return r.returncode, r.stdout.decode("utf-8", "replace")


_SUMMARY_RE = re.compile(r"^\s*(VERIFY|TEST|FULL|ALL)\s+(\d+ runs?, \d+ repeats?, \d+ red, \d+ recorded)",
                         re.M)
_KEPT_RE = re.compile(r"(\d+ of \d+) runs in the ledger")


def _passes_arg(arg):
    """A builder returns the fixture, or (fixture, the extra arguments `status --passes` takes)."""
    return arg if isinstance(arg, tuple) else (arg, [])


def _summary(phase: str):
    """v4. The per-phase line `status --passes` prints for `phase`: runs, repeats, red, recorded."""
    def probe(arg):
        d, extra = _passes_arg(arg)
        rc, out = _cli(d, "status", "--passes", *extra)
        for m in _SUMMARY_RE.finditer(out):
            if m.group(1) == phase.upper():
                return m.group(2)
        return f"no {phase.upper()} summary line (exit {rc})"
    return probe


def _kept(arg) -> str:
    """v4. The `n of N` `status --passes` prints - shown against kept, so a filter is never silent."""
    d, extra = _passes_arg(arg)
    rc, out = _cli(d, "status", "--passes", *extra)
    m = _KEPT_RE.search(out)
    return m.group(1) if m else f"no 'n of N' line (exit {rc})"


def _passes_exit(arg) -> str:
    d, extra = _passes_arg(arg)
    return f"exit {_cli(d, 'status', '--passes', *extra)[0]}"


def _staged(d: Path, name: str = "tracked.txt", body: bytes = b"content S, staged\n") -> Path:
    """v4. A change written and STAGED, not committed - the state a pre-commit gate sees."""
    (d / name).write_bytes(body)
    git_bytes(d, "add", "--", name)
    return d


def _recorded_one(d: Path, phase: str) -> None:
    """Evidence for ONE phase against the content now - _recorded's twin, for a case that must
    leave the other phase to the run under test."""
    s = _store(d)
    rec = load(s)
    rec.setdefault(branch(d), {})[phase] = {
        "command": f"echo {phase}", "exit": 0, "content": worktree_hash(d),
        "when": "2026-01-01T00:00:00", "declared_na": False}
    save(s, rec)


def _phase_state(d: Path, phase: str) -> str:
    """MISSING, STALE or ok - print_phases' three words, off the store, for one phase."""
    e = load(_store(d)).get(branch(d), {}).get(phase)
    if not e:
        return "MISSING"
    return "ok" if e["content"] == worktree_hash(d) else "STALE"


HANDOFF = HANDOFF_NAME

#: v6. A seven-section charter in miniature: section 3 and section 7, each with a line to change.
_CHARTER = (b"# CLAUDE.md\n\n## 3 \xe2\x80\x94 Plan of action\n\nphase 1 open\n\n## 6 \xe2\x80\x94 Files\n\n"
            b"one folder\n\n## 7 \xe2\x80\x94 Current status\n\n### HANDOFF\n\nhop 0 handed over\n")
_PLAN = (b"# PLAN\n\nSESSION PURPOSE 2026-01-01 \xe2\x80\x94 Sub-step 1, a thing \xe2\x80\x94 what: x\n"
         b"wrapped under it \xc2\xb7 how: y\n\n| # | step | status |\n| --- | --- | --- |\n| 1 | a thing | open |\n")


def _handoff_repo(tmp: Path, name: str, charter: bytes | None = _CHARTER) -> Path:
    """v6. A repository carrying everything the handoff row reads, committed - so a case stages ONE change on top."""
    d = _repo(tmp, name)
    files = {"PLAN-1-thing.md": _PLAN, "AUTO-MODE-RUN.md": b"# run\n\nK: 0\n", "HISTORY.md": b"# history\n\n- one\n",
             "templates/PLAN-TEMPLATE.md": b"# template\n"}
    if charter is not None:
        files["CLAUDE.md"] = charter
    for rel, body in files.items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_bytes(body)
    git_bytes(d, "add", "-A")
    git_bytes(d, "commit", "-q", "-m", "charter")
    return d


def _stage_edit(d: Path, rel: str, old: bytes, new: bytes) -> None:
    """v6. Replace one span in a committed file and stage it - the shape of every handoff case."""
    p = d / rel
    p.write_bytes(p.read_bytes().replace(old, new, 1))
    git_bytes(d, "add", "--", rel)


def _section7(d: Path) -> None:
    _stage_edit(d, "CLAUDE.md", b"hop 0 handed over", b"hop 1 handed over")


def _ledger_span(d) -> str:
    """v4. How many runs one branch's ledger kept, and which is the oldest - read off a store dict."""
    runs = d.get(LEDGER_KEY, {}).get("b", [])
    return f"{len(runs)} kept, oldest {runs[0].get('start', '?') if runs else '-'}"


def cases(tmp: Path):
    seq = iter(range(1, 999))

    def fresh(**kw):
        return _repo(tmp, f"r{next(seq):03d}", **kw)

    def stale(_):
        return _stale(tmp, f"r{next(seq):03d}")

    def matching(_):
        d = fresh()
        _recorded(d)
        return d

    def nothing(_):
        return fresh()

    def na_short(_):
        d = fresh()
        declare_na(d, _store(d), "verify", "n/a")
        return d

    def na_real(_):
        d = fresh()
        declare_na(d, _store(d), "verify", "documentation only, no code path touched")
        return d

    def failing(_):
        """A command that exits non-zero must leave NOTHING behind."""
        d = fresh()
        record(d, _store(d), "verify", [sys.executable, "-c", "raise SystemExit(3)"])
        return d

    def passing(_):
        d = fresh()
        record(d, _store(d), "verify", [sys.executable, "-c", "pass"])
        return d

    def store_tracked(_):
        """Ignored AND tracked - the failure an ignore rule alone does not prevent, because
        a rule added after the file does not untrack it."""
        d = fresh()
        save(_store(d), {})
        git_bytes(d, "add", "-f", "--", DEFAULT_CONFIG["store"])
        git_bytes(d, "commit", "-q", "-m", "oops")
        return d

    def store_unignored(_):
        """Untracked, but no rule covers it - one `git add` from being committable."""
        d = fresh(ignore="\n")
        save(_store(d), {})
        return d

    def store_ignored(_):
        d = fresh()
        save(_store(d), {})
        return d

    # ---- v6: section 7 moves with the handoff. Each trigger is its own case, red without section 7 and green beside it.
    def hn():
        return _handoff_repo(tmp, f"r{next(seq):03d}")

    def staged(rel, old, new, with7=False, na_reason=None):
        def build(_):
            d = hn()
            _stage_edit(d, rel, old, new)
            if with7:
                _section7(d)
            if na_reason:
                declare_na(d, _store(d), "handoff", na_reason)
            return d
        return build

    plan_row = staged("PLAN-1-thing.md", b"| a thing | open |", b"| a thing | DONE |")
    plan_row7 = staged("PLAN-1-thing.md", b"| a thing | open |", b"| a thing | DONE |", with7=True)
    plan_purpose = staged("PLAN-1-thing.md", b"wrapped under it", b"wrapped, re-dated under it")
    plan_override = staged("PLAN-1-thing.md", b"| a thing | open |", b"| a thing | DONE |",
                           na_reason="a typo in the plan, the project has not moved")
    state_only = staged("AUTO-MODE-RUN.md", b"K: 0", b"K: 1")
    state7 = staged("AUTO-MODE-RUN.md", b"K: 0", b"K: 1", with7=True)
    history_only = staged("HISTORY.md", b"- one", b"- one\n- two")
    history7 = staged("HISTORY.md", b"- one", b"- one\n- two", with7=True)
    section3 = staged("CLAUDE.md", b"phase 1 open", b"phase 1 closed")
    section3_7 = staged("CLAUDE.md", b"phase 1 open", b"phase 1 closed", with7=True)
    section6 = staged("CLAUDE.md", b"one folder", b"two folders")
    template = staged("templates/PLAN-TEMPLATE.md", b"# template", b"# template, edited")

    def no_charter(_):
        d = _handoff_repo(tmp, f"r{next(seq):03d}", charter=None)
        _stage_edit(d, "PLAN-1-thing.md", b"| a thing | open |", b"| a thing | DONE |")
        return d

    def no_section7(_):
        d = _handoff_repo(tmp, f"r{next(seq):03d}", charter=_CHARTER.split(b"## 7")[0])
        _stage_edit(d, "PLAN-1-thing.md", b"| a thing | open |", b"| a thing | DONE |")
        return d

    def override_stale(_):
        d = plan_override(_)
        _stage_edit(d, "HISTORY.md", b"- one", b"- one\n- later")
        return d

    # ---- v2: the push record. Every "records nothing" case is PAIRED with one that records,
    #      because a version that records nothing passes each of them by doing nothing.
    ok_cmd = [sys.executable, "-c", "pass"]

    def full_clean(_):
        d = fresh()
        record_full(d, _store(d), ok_cmd)
        return d

    def full_dirty(_):
        d = fresh()
        (d / "tracked.txt").write_bytes(b"edited, not committed\n")
        record_full(d, _store(d), ok_cmd)
        return d

    # THE BEFORE-CHECK HAS A CASE OF ITS OWN because the after-check alone also refuses to RECORD
    # on a dirty tree - measured by a mutant that removed it and stayed green. What only the
    # before-check buys is that the suite never STARTS, so the case reads a marker the command
    # leaves in an ignored folder: absent on a dirty tree, present on a clean one.
    marker_cmd = [sys.executable, "-c",
                  "import pathlib; p = pathlib.Path('temp'); p.mkdir(exist_ok=True); "
                  "(p / 'ran').write_bytes(b'1')"]

    def marker_dirty(_):
        d = fresh()
        (d / "tracked.txt").write_bytes(b"edited, not committed\n")
        record_full(d, _store(d), marker_cmd)
        return d

    def marker_clean(_):
        d = fresh()
        record_full(d, _store(d), marker_cmd)
        return d

    def full_untracked(_):
        d = fresh()
        (d / "new.txt").write_bytes(b"never added\n")
        record_full(d, _store(d), ok_cmd)
        return d

    def full_failing(_):
        d = fresh()
        record_full(d, _store(d), [sys.executable, "-c", "raise SystemExit(3)"])
        return d

    def full_edits_tree(_):
        d = fresh()
        record_full(d, _store(d), [sys.executable, "-c",
                                   "open('tracked.txt', 'wb').write(b'written by the run\\n')"])
        return d

    def push_code_after(_):
        d = full_clean(_)
        _commit(d, "tracked.txt", b"content B\n")
        return d

    def push_docs_after(_):
        d = full_clean(_)
        _commit(d, "notes.md", b"# notes\n")
        return d

    def push_renamed_to_md(_):
        """A non-document RENAMED to a .md name: with rename detection only the new name is
        listed, and the deletion would pass as documents-only - the code review's catch."""
        d = full_clean(_)
        git_bytes(d, "mv", "tracked.txt", "tracked.md")
        git_bytes(d, "commit", "-q", "-m", "renamed")
        return d

    def push_content_amend(_):
        d = full_clean(_)
        _commit(d, "tracked.txt", b"amended content\n", "--amend")
        return d

    def push_message_amend(_):
        d = full_clean(_)
        git_bytes(d, "commit", "-q", "--amend", "-m", "reworded only")
        return d

    # ---- v4: the pass ledger. Every run goes through the REAL entry point, _cli, because what
    #      is under test is what a person reads, and a case reading the store would test the store.
    pass_cmd = ("--", sys.executable, "-c", "pass")
    red_cmd = ("--", sys.executable, "-c", "raise SystemExit(1)")

    def ledger_two(_):
        """THE CASE THE PLAN NAMES: two runs of one phase, one red - 2 runs, 1 repeat."""
        d = fresh()
        _cli(d, "verify", *red_cmd)
        _cli(d, "verify", *pass_cmd)
        return d

    def ledger_one(_):
        d = fresh()
        _cli(d, "verify", *pass_cmd)
        return d

    def ledger_since(_):
        """Three runs, the first moved into the past, counted from a time after it - a SESSION
        on a branch that outlives it, which is every session that commits straight to main."""
        d = fresh()
        for _n in range(3):
            _cli(d, "test", *pass_cmd)
        s = _store(d)
        rec = load(s)
        runs = rec.get(LEDGER_KEY, {}).get(branch(d), [])
        if runs:
            runs[0]["start"] = "2000-01-01T00:00:00"
            save(s, rec)
        return d, ["--since", "2001-01-01"]

    def ledger_all(_):
        d = fresh()
        for _n in range(3):
            _cli(d, "test", *pass_cmd)
        return d, []

    def since_malformed(_):
        return fresh(), ["--since", "yesterday"]

    def since_iso(_):
        return fresh(), ["--since", "2026-01-01T09:30"]

    def ledger_over_cap(_):
        d: dict = {}
        for n in range(1, LEDGER_CAP + 6):
            ledger_append(d, "b", ledger_entry("test", f"#{n}", 0.1, 0, True, "0" * 64))
        return d

    def ledger_under_cap(_):
        d: dict = {}
        for n in range(1, 4):
            ledger_append(d, "b", ledger_entry("test", f"#{n}", 0.1, 0, True, "0" * 64))
        return d

    def ledger_full_refused(_):
        """A refused full run never starts, so it is no run - only what RAN is a pass."""
        d = fresh()
        (d / "tracked.txt").write_bytes(b"edited, not committed\n")
        _cli(d, "full", *pass_cmd)
        return d

    def ledger_full_ran(_):
        d = fresh()
        _cli(d, "full", *pass_cmd)
        return d

    # ---- v4: ONE RUN FOR TEST AND FULL - a full run on a FULLY STAGED tree carries the commit's
    #      TEST and the push's full record. Each "refused" arm is PAIRED with staged_full, which
    #      records, because a version that refuses every staged tree passes each of them alone.
    def staged_full(_):
        d = _staged(fresh())
        record_full(d, _store(d), ok_cmd)
        return d

    def staged_full_fails(_):
        d = _staged(fresh())
        record_full(d, _store(d), [sys.executable, "-c", "raise SystemExit(3)"])
        return d

    def staged_verify_only(_):
        d = _staged(fresh())
        _recorded_one(d, "verify")
        return d

    def staged_verify_full(_):
        d = staged_full(_)
        _recorded_one(d, "verify")
        return d

    def staged_full_commit(_):
        d = staged_full(_)
        git_bytes(d, "commit", "-q", "-m", "next")
        return d

    def staged_full_edit_commit(_):
        """Edited AND staged after the run, then committed - the push carries a tree no run saw."""
        d = staged_full(_)
        _staged(d, body=b"edited after the run\n")
        git_bytes(d, "commit", "-q", "-m", "next")
        return d

    def staged_full_then_edit(_):
        d = staged_full(_)
        (d / "tracked.txt").write_bytes(b"edited after the run\n")
        return d

    def staged_untracked(_):
        d = _staged(fresh())
        (d / "new.txt").write_bytes(b"never added\n")
        record_full(d, _store(d), ok_cmd)
        return d

    def staged_then_edited(_):
        """Staged, then edited again - partly staged, so the index is not what was tested."""
        d = _staged(fresh())
        (d / "tracked.txt").write_bytes(b"edited again, not staged\n")
        record_full(d, _store(d), ok_cmd)
        return d

    def staged_run_stages(_):
        """A run that stages more while it runs: nothing unstaged after, but the index moved."""
        d = _staged(fresh())
        record_full(d, _store(d), [sys.executable, "-c",
                                   "import pathlib, subprocess; pathlib.Path('more.txt').write_bytes(b'x\\n'); "
                                   "subprocess.run(['git', 'add', 'more.txt'])"])
        return d

    return [
        Case("v2: full on a MODIFIED tree", _has_full, full_dirty, full_clean,
             want=FAIL, good_want=PASS),
        Case("v2: a dirty tree never STARTS the run",
             lambda d: PASS if (d / "temp" / "ran").exists() else FAIL, marker_dirty, marker_clean,
             want=FAIL, good_want=PASS),
        Case("v2: full with an UNTRACKED file", _has_full, full_untracked, full_clean,
             want=FAIL, good_want=PASS),
        Case("v2: a FAILING full run", _has_full, full_failing, full_clean,
             want=FAIL, good_want=PASS),
        Case("v2: a run that EDITS the tree", _has_full, full_edits_tree, full_clean,
             want=FAIL, good_want=PASS),
        Case("v2: a push with no full run", _push, nothing, full_clean,
             want=FAIL, good_want=PASS),
        Case("v2: CODE after the run, not DOCS", _push, push_code_after, push_docs_after,
             want=FAIL, good_want=PASS),
        Case("v2: a RENAME to .md is not docs-only", _push, push_renamed_to_md, push_docs_after,
             want=FAIL, good_want=PASS),
        Case("v2: by TREE - content, not message", _push, push_content_amend, push_message_amend,
             want=FAIL, good_want=PASS),
        Case("stale content -> the hash row FAILS", lambda d: _status(d, MATCHES),
             stale, matching, want=FAIL, good_want=PASS),
        Case("no record -> the ran row FAILS", lambda d: _status(d, RAN),
             nothing, matching, want=FAIL, good_want=PASS),
        Case("nothing recorded -> hash row is VOID", lambda d: _status(d, MATCHES),
             nothing, matching, want=VOID, good_want=PASS),
        Case("a failing command records nothing", lambda d: _has_record(d, "verify"),
             failing, passing, want=FAIL, good_want=PASS),
        Case("a one-word N/A is refused", lambda d: _has_record(d, "verify"),
             na_short, na_real, want=FAIL, good_want=PASS),
        Case("a TRACKED store -> FAIL", lambda d: _status(d, SAFE),
             store_tracked, store_ignored, want=FAIL, good_want=PASS),
        Case("an UNIGNORED store -> FAIL", lambda d: _status(d, SAFE),
             store_unignored, store_ignored, want=FAIL, good_want=PASS),
        Case("v4: two runs, one red -> 2 runs, 1 repeat", _summary("verify"), ledger_two, ledger_one,
             want="2 runs, 1 repeat, 1 red, 1 recorded", good_want="1 run, 0 repeats, 0 red, 1 recorded"),
        Case("v4: --since counts a session, n of N", _kept, ledger_since, ledger_all,
             want="2 of 3", good_want="3 of 3"),
        Case("v4: a malformed --since is refused", _passes_exit, since_malformed, since_iso,
             want="exit 2", good_want="exit 0"),
        Case("v4: the ledger keeps the last CAP", _ledger_span, ledger_over_cap, ledger_under_cap,
             want=f"{LEDGER_CAP} kept, oldest #6", good_want="3 kept, oldest #1"),
        Case("v4: a full run is a pass, a refusal not", _summary("full"),
             ledger_full_refused, ledger_full_ran,
             want="0 runs, 0 repeats, 0 red, 0 recorded", good_want="1 run, 0 repeats, 0 red, 1 recorded"),
        Case("v4: a STAGED tree's full run records TEST", lambda d: _has_record(d, "test"),
             staged_full_fails, staged_full, want=FAIL, good_want=PASS),
        Case("v4: ...its commit needs no TEST run", lambda d: check(d, _store(d)).verdict(),
             staged_verify_only, staged_verify_full, want=FAIL, good_want=PASS),
        Case("v4: ...its push passes on the same record", _push,
             staged_full_edit_commit, staged_full_commit, want=FAIL, good_want=PASS),
        Case("v4: ...an edit after it is STALE", lambda d: _phase_state(d, "test"),
             staged_full_then_edit, staged_full, want="STALE", good_want="ok"),
        Case("v4: staged, an UNTRACKED file refuses", _has_full, staged_untracked, staged_full,
             want=FAIL, good_want=PASS),
        Case("v4: staged, an UNSTAGED edit refuses", _has_full, staged_then_edited, staged_full,
             want=FAIL, good_want=PASS),
        Case("v4: a run that STAGES more is no record", _has_full, staged_run_stages, staged_full,
             want=FAIL, good_want=PASS),
        Case("v4: a CLEAN tree's full run is no TEST", lambda d: _has_record(d, "test"),
             full_clean, staged_full, want=FAIL, good_want=PASS),
        Case("v6: a PLAN file without section 7", lambda d: _status(d, HANDOFF), plan_row, plan_row7,
             want=FAIL, good_want=PASS),
        Case("v6: the STATE FILE without section 7", lambda d: _status(d, HANDOFF), state_only, state7,
             want=FAIL, good_want=PASS),
        Case("v6: HISTORY without section 7", lambda d: _status(d, HANDOFF), history_only, history7,
             want=FAIL, good_want=PASS),
        Case("v6: SECTION 3 without section 7", lambda d: _status(d, HANDOFF), section3, section3_7,
             want=FAIL, good_want=PASS),
        Case("v6: section 6 alone is no trigger", lambda d: _status(d, HANDOFF), section3, section6,
             want=FAIL, good_want=PASS),
        Case("v6: a PURPOSE-only plan diff is none", lambda d: _status(d, HANDOFF), plan_row, plan_purpose,
             want=FAIL, good_want=PASS),
        Case("v6: a TEMPLATE is no plan file", lambda d: _status(d, HANDOFF), plan_row, template,
             want=FAIL, good_want=PASS),
        Case("v6: the OVERRIDE, with its reason", lambda d: _status(d, HANDOFF), plan_row, plan_override,
             want=FAIL, good_want=NA),
        Case("v6: an override goes STALE", lambda d: _status(d, HANDOFF), override_stale, plan_override,
             want=FAIL, good_want=NA),
        Case("v6: NO CHARTER is N/A", lambda d: _status(d, HANDOFF), plan_row, no_charter,
             want=FAIL, good_want=NA),
        Case("v6: no SECTION 7 heading is N/A", lambda d: _status(d, HANDOFF), plan_row, no_section7,
             want=FAIL, good_want=NA),
    ]


def _assert_acceptance_pair(tmp: Path) -> bool:
    """THE ACCEPTANCE CONDITION, AND A CASE ROW CANNOT STATE IT.

    The claim this capability rests on is not "the new row fires" - a check the old path
    already caught is decoration. It is that the new row fires WHERE THE OLD READING PASSES
    AS CLEAN. That is a relation between two rows off ONE fixture, and a case table reports
    one row per case, so it goes here. Third time this shape has been needed in this set.

    The fixture: evidence recorded against content A, then the file becomes content B. The
    old reading - a command ran and exited 0 - is still perfectly true, and still passes.
    """
    d = _stale(tmp, "acceptance")
    rep = check(d, _store(d))
    ran, matches = rep.status_of(RAN), rep.status_of(MATCHES)
    good = ran == PASS and matches == FAIL
    print(f"  {'OK  ' if good else 'MISS'} {'ACCEPTANCE: old PASS, new FAIL':<42} -> "
          f"ran {ran}, matches {matches} (want {PASS} then {FAIL})")
    return good


def _assert_command_runs_where_typed(tmp: Path) -> bool:
    """THE COMMAND'S DIRECTORY IS THE CALLER'S, THE STORE'S IS THE REPOSITORY'S.

    Both halves in one assertion, because getting either alone right is what made this wrong
    in the first version: the repository root is correct for the hash and wrong for the
    command. The probe is a command that can only succeed in a subdirectory, run twice.
    """
    d = _repo(tmp, "cwd")
    sub = d / "runner"
    sub.mkdir(parents=True, exist_ok=True)
    (sub / "marker.txt").write_bytes(b"here\n")
    probe = [sys.executable, "-c",
             "import os,sys; sys.exit(0 if os.path.exists('marker.txt') else 7)"]
    at_root = record(d, _store(d), "verify", probe)
    from_sub = record(d, _store(d), "verify", probe, cwd=sub)
    good = at_root != 0 and from_sub == RC_OK and _has_record(d, "verify") == PASS
    print(f"  {'OK  ' if good else 'MISS'} {'the command runs where it was typed':<42} -> "
          f"root exit {at_root}, subdir exit {from_sub} (want non-zero then 0)")
    return good


def _assert_payload_flags_do_not_hijack(tmp: Path) -> bool:
    """A FLAG IN THE WRAPPED COMMAND MUST NOT BE READ AS THE WRAPPER'S OWN.

    Reproduced before the fix and kept afterwards, because this is the failure mode with the
    least visible symptom in the whole script: recording a command whose own arguments
    include `--selftest` ran this file's selftest, printed SELFTEST: PASS, exited 0, and
    wrote no evidence at all. A caller reading the exit code learns nothing.

    main() is called directly rather than through a subprocess so the assertion tests the
    dispatch, which is where the defect was, and not a shell's word-splitting.
    """
    d = _repo(tmp, "hijack")
    cwd = Path.cwd()
    try:
        os.chdir(d)
        # `--selftest` is genuinely IN the wrapper's argv here - as the payload's own
        # argument, which is exactly how it arrived in the real invocation that failed.
        rc = main(["verify", "--", sys.executable, "-c", "pass", "--selftest"])
    finally:
        os.chdir(cwd)
    good = rc == RC_OK and _has_record(d, "verify") == PASS
    print(f"  {'OK  ' if good else 'MISS'} {'a payload flag does not hijack':<42} -> "
          f"exit {rc}, recorded {_has_record(d, 'verify')} (want 0 and {PASS})")
    return good


def _assert_untracked_errs_closed(tmp: Path) -> bool:
    """A NEW FILE IS INVISIBLE UNTIL STAGED, AND THE GATE MUST ERR CLOSED ON IT.

    `git diff HEAD` cannot see an untracked file, so a command recorded while one exists is
    recorded against a hash that ignores it. Asserted rather than assumed, because the whole
    claim in the docstring rests on which DIRECTION the error goes: staging the file changes
    the hash, so the gate says STALE. Erring closed is the safe direction; if this ever
    reversed, the gate would pass a file nothing had run against.
    """
    d = _repo(tmp, "untracked")
    (d / "new.txt").write_bytes(b"never tested\n")
    _recorded(d)
    before = _status(d, MATCHES)
    git_bytes(d, "add", "new.txt")
    after = _status(d, MATCHES)
    good = before == PASS and after == FAIL
    print(f"  {'OK  ' if good else 'MISS'} {'staging a new file goes STALE':<42} -> "
          f"unstaged {before}, staged {after} (want {PASS} then {FAIL})")
    return good


def _assert_na_can_go_stale(tmp: Path) -> bool:
    """A DECLARED N/A IS A JUDGEMENT ABOUT A CHANGE, so it expires with the change.

    Without this, "verify does not apply" declared over a one-line edit would still stand
    after the branch grew a thousand lines - which is the one route by which a declared N/A
    becomes the silence the rule exists to forbid.
    """
    d = _repo(tmp, "nastale")
    for p in PHASES:
        declare_na(d, _store(d), p, "nothing in this change touches a code path")
    before = _status(d, MATCHES)
    (d / "tracked.txt").write_bytes(b"much more content\n")
    after = _status(d, MATCHES)
    good = before == PASS and after == FAIL
    print(f"  {'OK  ' if good else 'MISS'} {'a declared N/A expires with the change':<42} -> "
          f"{before} then {after} (want {PASS} then {FAIL})")
    return good


def _assert_not_a_repo_is_void(tmp: Path) -> bool:
    """OUTSIDE A REPOSITORY THERE IS NOTHING TO BIND TO, and not every project is a repo.

    VOID with its reason rather than a crash or a pass: a gate that reports clean where it
    cannot look at all is the failure this house names most often.
    """
    d = tmp / "norepo"
    d.mkdir(parents=True, exist_ok=True)
    root, err = repo_root(d)
    good = root is None and bool(err)
    print(f"  {'OK  ' if good else 'MISS'} {'outside a repo -> a reason, not a pass':<42} -> "
          f"{err if err else root}")
    return good


def _assert_store_is_repo_scoped(tmp: Path) -> bool:
    """RESOLVED FROM THE REPOSITORY ROOT, NOT FROM WHEREVER IT WAS INVOKED.

    The defect this forecloses was measured on a sibling checker: the root read from the
    working directory, so a call from another folder reported on a different tree and said
    nothing about it. One repository has one worktree and therefore one evidence store.
    """
    d = _repo(tmp, "scoped")
    sub = d / "deep" / "deeper"
    sub.mkdir(parents=True, exist_ok=True)
    root, err = repo_root(sub)
    good = err is None and root == d.resolve() and _store(root) == _store(d.resolve())
    print(f"  {'OK  ' if good else 'MISS'} {'the store is per REPOSITORY':<42} -> "
          f"{'same root from a subdirectory' if good else f'{root} vs {d}'}")
    return good


def _assert_full_key_is_no_branch(tmp: Path) -> bool:
    """THE RESERVED KEY'S CLAIM, ASKED OF GIT rather than asserted in a comment: git must refuse
    it as a branch name, and accept an ordinary one - the control that the question works."""
    d = _repo(tmp, "refname")
    bad = git_bytes(d, "check-ref-format", "--branch", FULL_KEY).returncode
    ctl = git_bytes(d, "check-ref-format", "--branch", "main").returncode
    good = bad != 0 and ctl == 0
    print(f"  {'OK  ' if good else 'MISS'} {'v2: the full-run key is no branch name':<42} -> "
          f"git refuses it: exit {bad}; control 'main': exit {ctl}")
    return good


def _assert_push_cli(tmp: Path) -> bool:
    """THE ENTRY POINT A HOOK CALLS, run as a hook runs it: 1 for a commit with no full run, 0
    once one is recorded, 2 for a name that is no commit - three codes a shell can branch on."""
    d = _repo(tmp, "pushcli")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

    def run(*a):
        return subprocess.run([sys.executable, str(Path(__file__).resolve()), *a], cwd=str(d),
                              capture_output=True, stdin=subprocess.DEVNULL, env=env,
                              timeout=120).returncode
    got = (run("check-push", "HEAD"), run("full", "--", sys.executable, "-c", "pass"),
           run("check-push", "HEAD"), run("check-push", "no-such-commit"))
    good = got == (1, 0, 0, 2)
    print(f"  {'OK  ' if good else 'MISS'} {'v2: check-push exit codes, real entry':<42} -> "
          f"none, full, recorded, bogus: {got} (want (1, 0, 0, 2))")
    return good


def _assert_full_runs_leave_check_alone(tmp: Path) -> bool:
    """A FULL-RUN RECORD CHANGES NOTHING THE PRE-COMMIT CHECK SAYS - v2's must-not, measured."""
    d = _repo(tmp, "coexist")
    _recorded(d)
    before = check(d, _store(d)).verdict()
    record_full(d, _store(d), [sys.executable, "-c", "pass"])
    after = check(d, _store(d)).verdict()
    good = before == after == PASS and _full_count(d) == 1
    print(f"  {'OK  ' if good else 'MISS'} {'v2: a full record leaves check alone':<42} -> "
          f"check {before} before, {after} after, {_full_count(d)} full record(s)")
    return good


_GROUP_SUITE = ('import sys\nfrom pathlib import Path\n'
                'with open("temp/ran.log", "a", encoding="utf-8") as f:\n    f.write("{n}\\n")\n'
                'mode = Path("temp/mode.txt").read_text(encoding="utf-8").strip() '
                'if Path("temp/mode.txt").exists() else ""\n'
                'if mode == "fail-{n}":\n    sys.exit(1)\n'
                'if mode == "slow-{n}":\n    import time\n    time.sleep(30)\n'
                'print("PASS {n}")\n')


def _resume_repo(tmp: Path, name: str, timeout: int = 900) -> Path:
    """v5. A real repository of FOUR suites that stops at its first failure; temp/mode.txt makes one fail, or
    (v10) sleep 30 s, past a TIMEOUT the caller sets low."""
    d = _repo(tmp, name)
    (d / "tests").mkdir()
    suites = []
    for i in range(1, 5):
        (d / "tests" / f"s{i}.py").write_bytes(_GROUP_SUITE.replace("{n}", f"s{i}").encode("utf-8"))
        suites.append({"name": f"s{i}", "command": f'"{sys.executable}" "tests/s{i}.py"'})
    (d / "verify.config.json").write_bytes(json.dumps({"tests": {
        "suites": suites, "selftest_globs": [], "stop_on_first_failure": True,
        "timeout_seconds": timeout}}).encode("utf-8"))
    git_bytes(d, "add", "-A")
    git_bytes(d, "commit", "-q", "-m", "suites")
    (d / "temp").mkdir(exist_ok=True)
    return d


def _ran_log(d: Path) -> list:
    p = d / "temp" / "ran.log"
    return p.read_text(encoding="utf-8").split() if p.exists() else []


def _assert_resume(tmp: Path) -> bool:
    """v5 RESUME - phase 10 sub-step 3's done-when at the gate, through the real entry point and the real runner
    beside this copy: each claim beside the run that would break it. A copy with no run_tests.py beside it says so
    and is not failed, the claim then resting on run_tests.py's own selftest."""
    runner = HERE / "run_tests.py"
    if not runner.is_file():
        print(f"  N/A  {'v5: resume, through the real runner':<42} -> no run_tests.py beside this copy, so the "
              f"contract was not exercised here")
        return True
    rows = []
    full = ["--", sys.executable, str(runner)]
    # 1. piece 1 stops at s3's FAIL (s4 never runs); the resume runs s3 and s4 only, and the gate combines.
    d = _resume_repo(tmp, "resume1")
    (d / "temp" / "mode.txt").write_bytes(b"fail-s3")
    rc1, _ = _cli(d, "full", *full)
    (d / "temp" / "mode.txt").write_bytes(b"")
    n1 = len(_ran_log(d))
    rc2, out2 = _cli(d, "full", "--resume", *full)
    rec = load(_store(d)).get(FULL_KEY, {}).get(tree_of(d, "HEAD"), {})
    rows.append(("v5: resume runs only what is left", rc1 == 1 and _ran_log(d)[n1:] == ["s3", "s4"] and rc2 == 0
                 and "combined from 2 pieces, 4 of 4 groups" in out2
                 and (rec.get("pieces"), rec.get("groups")) == (2, 4),
                 f"piece 1 exit {rc1}; piece 2 ran {_ran_log(d)[n1:]}, exit {rc2}, record "
                 f"{rec.get('pieces')} pieces {rec.get('groups')} groups"))
    # 2. a changed tree between pieces refuses, naming both keys, running nothing.
    d2 = _resume_repo(tmp, "resume2")
    (d2 / "temp" / "mode.txt").write_bytes(b"fail-s3")
    _cli(d2, "full", *full)
    (d2 / "temp" / "mode.txt").write_bytes(b"")
    _commit(d2, "tracked.txt", b"content C\n")
    n2 = len(_ran_log(d2))
    rc, out = _cli(d2, "full", "--resume", *full)
    # v10 (N1): the refusal now comes from the runner, which alone knows the groups - and it names the path.
    rows.append(("v5: other content refuses, both keys", rc == RC_COULD_NOT_RUN and len(_ran_log(d2)) == n2
                 and len(re.findall(r"[0-9a-f]{12}:[0-9a-f]{12}", out)) == 2 and "tracked.txt" in out
                 and "ran no group" in out, f"exit {rc}, ran {len(_ran_log(d2)) - n2}"))
    # 3. nothing to resume refuses; 4. a run older than RESUME_HOURS refuses.
    d3 = _resume_repo(tmp, "resume3")
    rc3, _ = _cli(d3, "full", "--resume", *full)
    d4 = _resume_repo(tmp, "resume4")
    (d4 / "temp" / "mode.txt").write_bytes(b"fail-s3")
    _cli(d4, "full", *full)
    (d4 / "temp" / "mode.txt").write_bytes(b"")
    gp = groups_path(_store(d4))
    lines = group_lines(gp)
    lines[0]["epoch"] = float(lines[0]["epoch"]) - (RESUME_HOURS + 1) * 3600
    gp.write_bytes(b"".join(_line(x) for x in lines))
    n4 = len(_ran_log(d4))
    rc4, out4 = _cli(d4, "full", "--resume", *full)
    rows.append(("v5: no stopped run refuses", rc3 == RC_COULD_NOT_RUN and not _ran_log(d3), f"exit {rc3}"))
    rows.append(("v5: a run past 72 hours refuses", rc4 == RC_COULD_NOT_RUN and len(_ran_log(d4)) == n4
                 and "hours ago" in out4, f"exit {rc4}"))
    # 5. a command that exits 0 with a planned group never run records NOTHING, and says which.
    d5 = _repo(tmp, "resume5")
    short = ("import json, os\np = os.environ['HOUSE_RUN_RECORD']; k = os.environ['HOUSE_RUN_KEY']\n"
             "f = open(p, 'a')\n"
             "f.write(json.dumps({'t': 'plan', 'key': k, 'piece': 1, 'root': 'R', 'python': 'x',"
             " 'groups': [['g1', 'c1'], ['g2', 'c2']]}) + '\\n')\n"
             "f.write(json.dumps({'t': 'group', 'key': k, 'piece': 1, 'root': 'R', 'python': 'x',"
             " 'name': 'g1', 'command': 'c1', 'status': 'PASS'}) + '\\n')\n")
    rc5, out5 = _cli(d5, "full", "--", sys.executable, "-c", short)
    rows.append(("v5: a group never run records nothing", rc5 == RC_COULD_NOT_RUN and _full_count(d5) == 0
                 and "1 never ran (g2)" in out5, f"exit {rc5}, {_full_count(d5)} record(s)"))
    # 6. verify and test never hand the variables on, even when this process has them.
    d6 = _repo(tmp, "resume6")
    probe = [sys.executable, "-c", "import os, sys; sys.exit(1 if os.environ.get('HOUSE_RUN_RECORD') else 0)"]
    saved = os.environ.get("HOUSE_RUN_RECORD")
    os.environ["HOUSE_RUN_RECORD"] = str(d6 / "temp" / "leak.jsonl")
    try:
        rc6 = record(d6, _store(d6), "verify", probe)
    finally:
        if saved is None:
            os.environ.pop("HOUSE_RUN_RECORD", None)
        else:
            os.environ["HOUSE_RUN_RECORD"] = saved
    rows.append(("v5: verify never passes the record on", rc6 == RC_OK, f"probe exit {rc6}"))

    # v10 - A RESUME ACROSS A CONTENT CHANGE (phase 11 step 5, sub-step 19), through the real CLI and runner.
    def stopped_at_s3(name, mode=b"fail-s3", timeout=900):
        dd = _resume_repo(tmp, name, timeout=timeout)
        (dd / "temp" / "mode.txt").write_bytes(mode)
        r1, o1 = _cli(dd, "full", *full)
        (dd / "temp" / "mode.txt").write_bytes(b"")
        return dd, r1, o1
    # 7. (N4) a documentation-only commit between the pieces: accepted, only s3 and s4 run, recorded on the new tree.
    d7, _, _ = stopped_at_s3("resume7")
    _commit(d7, "notes.md", b"a document\n")
    n7 = len(_ran_log(d7))
    rc7, out7 = _cli(d7, "full", "--resume", *full)
    rec7 = load(_store(d7)).get(FULL_KEY, {}).get(tree_of(d7, "HEAD"), {})
    rows.append(("v10: a document change resumes", rc7 == RC_OK and _ran_log(d7)[n7:] == ["s3", "s4"]
                 and (rec7.get("pieces"), rec7.get("groups")) == (2, 4) and "Full-Run: combined from 2" in out7,
                 f"exit {rc7}, ran {_ran_log(d7)[n7:]}, record {rec7.get('pieces')} pieces {rec7.get('groups')} groups"))
    # 8. (P1) a fix to s2's own file: s2 runs again beside s3 and s4; s1 stands.
    d8, _, _ = stopped_at_s3("resume8")
    _commit(d8, "tests/s2.py", (d8 / "tests" / "s2.py").read_bytes() + b"# fixed\n")
    n8 = len(_ran_log(d8))
    rc8, _ = _cli(d8, "full", "--resume", *full)
    rows.append(("v10: a fix re-runs what it reaches", rc8 == RC_OK and _ran_log(d8)[n8:] == ["s2", "s3", "s4"],
                 f"exit {rc8}, ran {_ran_log(d8)[n8:]}"))
    # 9. (N3, P2) s3 times out at 3 s; the resume passes it, and the record and the line name it - or a red.
    d9, rc9a, _ = stopped_at_s3("resume9", mode=b"slow-s3", timeout=3)
    rc9, out9 = _cli(d9, "full", "--resume", *full)
    rec9 = load(_store(d9)).get(FULL_KEY, {}).get(tree_of(d9, "HEAD"), {})
    rows.append(("v10: a time-out re-run is named", rc9a == 1 and rc9 == RC_OK and rec9.get("rerun") == ["s3"]
                 and "re-run after a time-out: s3" in out9,
                 f"piece 1 exit {rc9a}; piece 2 exit {rc9}, rerun {rec9.get('rerun')}"))
    d10, _, _ = stopped_at_s3("resume10", mode=b"slow-s3", timeout=3)
    (d10 / "temp" / "mode.txt").write_bytes(b"fail-s3")
    rc10, out10 = _cli(d10, "full", "--resume", *full)
    rows.append(("v10: failing again is a red", rc10 == 1 and _full_count(d10) == 0 and "NOT recorded" in out10,
                 f"exit {rc10}, {_full_count(d10)} record(s)"))
    # 11. another interpreter still refuses, running nothing - planted by rewriting the record's interpreter hash.
    d11, _, _ = stopped_at_s3("resume11")
    gp11 = groups_path(_store(d11))
    planted = [dict(x, key=str(x.get("key")).partition(":")[0] + ":000000000000") if x.get("key") else x
               for x in group_lines(gp11)]
    gp11.write_bytes(b"".join(_line(x) for x in planted))
    n11 = len(_ran_log(d11))
    rc11, out11 = _cli(d11, "full", "--resume", *full)
    rows.append(("v10: another interpreter still refuses", rc11 == RC_COULD_NOT_RUN and len(_ran_log(d11)) == n11
                 and "interpreter changed" in out11, f"exit {rc11}, ran {len(_ran_log(d11)) - n11}"))
    ok = True
    for label, good, detail in rows:
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {label:<42} -> {detail}")
    return ok


def _ts(days: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - days * 86400))


def _put(d: Path, key: str, tree: str, **rec) -> None:
    s = _store(d)
    x = load(s)
    x.setdefault(key, {})[tree] = dict({"when": _ts(0)}, **rec)
    save(s, x)


def _adopted(tmp: Path, name: str, full_days: float = 1, msg: str = "", fast=True, key=True) -> Path:
    """v5. A project that has adopted the fast check (unless KEY is False): a full run FULL_DAYS old on the commit
    holding the config, then a code commit (its message MSG first) carrying a fast record of its own (unless FAST)."""
    d = _repo(tmp, name)
    _commit(d, "verify.config.json", json.dumps({"tests": {"fast": {"always": []}} if key else {}}).encode("utf-8"))
    _put(d, FULL_KEY, tree_of(d, "HEAD"), when=_ts(full_days))
    _commit(d, "code.py", b"X = 1\n", *(("-m", msg) if msg else ()))
    if fast:
        _put(d, FAST_KEY, tree_of(d, "HEAD"))
    return d


def _assert_push_rule(tmp: Path) -> bool:
    """v5 THE PUSH RULE - phase 10 sub-step 5's done-when: the four owed cases each refuse a push a fast record would
    otherwise pass, each beside the push it allows; a fast record for other content refuses; a project with no fast
    key keeps today's rule; a full pass names how it was made."""
    rows = []
    n = iter(range(100))

    def name():
        return f"push{next(n):02d}"

    def push(d, **kw):
        ok, why = check_push(d, _store(d), "HEAD", **kw)
        return ("ALLOWED" if ok else "REFUSED" if ok is False else "VOID"), why

    a = push(_adopted(tmp, name()))
    rows.append(("v5: a fast record passes a push", a[0] == "ALLOWED" and "fast check passed" in a[1], a[0]))
    s = push(_adopted(tmp, name(), msg="Step-Closed: build the fast push check"))
    rows.append(("v5: owed - a commit says Step-Closed", s[0] == "REFUSED" and "closes a step" in s[1], s[0]))
    t = push(_adopted(tmp, name()), ref="refs/tags/v1")
    rows.append(("v5: owed - a tag push", t[0] == "REFUSED" and "tag v1" in t[1], t[0]))
    d = _adopted(tmp, name())
    git_bytes(d, "config", "house.fullremotes", "pub mirror")
    r1, r2 = push(d, remote="pub"), push(d, remote="origin")
    rows.append(("v5: owed - a house.fullremotes remote", r1[0] == "REFUSED" and "house.fullremotes" in r1[1]
                 and r2[0] == "ALLOWED", f"pub {r1[0]}, origin {r2[0]}"))
    d = _adopted(tmp, name())
    saved = os.environ.get("HOUSE_PUSH_FULL")
    os.environ["HOUSE_PUSH_FULL"] = "1"
    try:
        f1 = push(d)
    finally:
        if saved is None:
            os.environ.pop("HOUSE_PUSH_FULL", None)
        else:
            os.environ["HOUSE_PUSH_FULL"] = saved
    rows.append(("v5: owed - HOUSE_PUSH_FULL=1", f1[0] == "REFUSED" and "HOUSE_PUSH_FULL" in f1[1]
                 and push(d)[0] == "ALLOWED", f1[0]))
    old, young = push(_adopted(tmp, name(), full_days=15)), push(_adopted(tmp, name(), full_days=13))
    rows.append(("v5: owed - a full run 15 days old", old[0] == "REFUSED" and "15 days ago" in old[1]
                 and young[0] == "ALLOWED", f"15 days {old[0]}, 13 days {young[0]}"))
    d = _adopted(tmp, name())
    _commit(d, "code2.py", b"Y = 2\n")
    o = push(d)
    rows.append(("v5: a fast record for other content", o[0] == "REFUSED", o[0]))
    nk = push(_adopted(tmp, name(), key=False))
    rows.append(("v5: no fast key keeps today's rule", nk[0] == "REFUSED" and "fast" not in nk[1].split(" - ")[0],
                 nk[0]))
    d = _adopted(tmp, name(), msg="Step-Closed: build it")
    _put(d, FULL_KEY, tree_of(d, "HEAD"), pieces=2, groups=4)
    c = push(d)
    rows.append(("v5: an owed push passes on a full run", c[0] == "ALLOWED"
                 and "combined from 2 pieces, 4 of 4 groups" in c[1] and "a full run was owed" in c[1]
                 and "is owed" not in c[1], c[0]))
    # the RANGE: a Step-Closed already pushed (before --from) owes nothing now; one inside the range does.
    d = _adopted(tmp, name(), msg="Step-Closed: an earlier step", fast=False)
    closed = git_text(d, "rev-parse", "HEAD")[1]
    before = git_text(d, "rev-parse", "HEAD~1")[1]
    _commit(d, "code3.py", b"Z = 3\n")
    _put(d, FAST_KEY, tree_of(d, "HEAD"))
    after_it, with_it = push(d, frm=closed), push(d, frm=before)
    rows.append(("v5: the range decides, from --from", after_it[0] == "ALLOWED" and with_it[0] == "REFUSED",
                 f"from after it {after_it[0]}, from before it {with_it[0]}"))
    # a NAME-ONLY tag (the hook's --name-only): today's skip without a fast key, a publication with one.
    ok1, _ = check_push(*(lambda x: (x, _store(x)))(_adopted(tmp, name(), key=False, fast=False)), "HEAD",
                        ref="refs/tags/v1", name_only=True)
    ok2, why2 = check_push(*(lambda x: (x, _store(x)))(_adopted(tmp, name())), "HEAD", ref="refs/tags/v1",
                           name_only=True)
    rows.append(("v5: a name-only tag: skipped, owed if adopted", ok1 is True and ok2 is False and "tag v1" in why2,
                 f"no key {ok1}, adopted {ok2}"))
    # the fast CLI: records by tree, naming the full run it builds on, and hands that base to the command.
    d = _adopted(tmp, name(), fast=False)
    base = git_text(d, "rev-parse", "HEAD~1")[1]
    probe = f"import os, sys; sys.exit(0 if os.environ.get('HOUSE_FAST_BASE') == '{base}' else 1)"
    rc, _ = _cli(d, "fast", "--", sys.executable, "-c", probe)
    rec = load(_store(d)).get(FAST_KEY, {}).get(tree_of(d, "HEAD"), {})
    rows.append(("v5: fast records its base and passes it on", rc == 0 and rec.get("base") == base,
                 f"exit {rc}, base {str(rec.get('base'))[:12]}"))
    # v7 --narrow (phase 11 step 2, sub-step 3): the reason goes to the runner, the runner says what it narrowed over,
    # the record keeps what HAPPENED, and check-push names it. A probe stands in for the runner here; the real one is
    # driven by evidence/EVIDENCE-hop-fixes.md section 8.3's probe.
    reason = "settings only: permissions list"
    tells = ("import json, os, sys\n"
             "r = os.environ.get('HOUSE_FAST_NARROW'); f = os.environ.get('HOUSE_FAST_NARROWED')\n"
             "if r and f: open(f, 'w').write(json.dumps({'reason': r, 'paths': ['.claude/settings.json']}))\n"
             "sys.exit(0 if r == sys.argv[1] else 3)\n")
    d = _adopted(tmp, name(), fast=False)
    rc, out = _cli(d, "fast", "--narrow", reason, "--", sys.executable, "-c", tells, reason)
    rec = load(_store(d)).get(FAST_KEY, {}).get(tree_of(d, "HEAD"), {})
    p = push(d)
    rows.append(("v7: --narrow reaches the runner, recorded", rc == 0
                 and (rec.get("narrowed") or {}).get("reason") == reason
                 and (rec.get("narrowed") or {}).get("paths") == [".claude/settings.json"], f"exit {rc}, {rec}"))
    rows.append(("v7: check-push names the narrowed pass", p[0] == "ALLOWED" and "NARROWED" in p[1]
                 and reason in p[1], f"{p[0]} - {p[1][:90]}"))
    silent = "import os, sys; sys.exit(0 if os.environ.get('HOUSE_FAST_NARROW') else 3)"
    d = _adopted(tmp, name(), fast=False)
    rc, _ = _cli(d, "fast", "--narrow", reason, "--", sys.executable, "-c", silent)
    rec = load(_store(d)).get(FAST_KEY, {}).get(tree_of(d, "HEAD"), {})
    p = push(d)
    rows.append(("v7: asked, not narrowed: recorded so", rc == 0 and not rec.get("narrowed")
                 and rec.get("narrow_unused") == reason and "NARROWED" not in p[1], f"exit {rc}, {p[0]}"))
    d = _adopted(tmp, name(), fast=False)
    rc, _ = _cli(d, "fast", "--narrow", "too short", "--", sys.executable, "-c", "pass")
    rows.append(("v7: a reason under 15 refused, unrun", rc == RC_COULD_NOT_RUN
                 and not load(_store(d)).get(FAST_KEY), f"exit {rc}"))
    # MUST NOT: an inherited HOUSE_FAST_NARROW never reaches a run given no --narrow.
    leak = "import os, sys; sys.exit(3 if os.environ.get('HOUSE_FAST_NARROW') or os.environ.get('HOUSE_FAST_NARROWED') else 0)"
    d = _adopted(tmp, name(), fast=False)
    saved = os.environ.get("HOUSE_FAST_NARROW")
    os.environ["HOUSE_FAST_NARROW"] = reason
    try:
        rc, _ = _cli(d, "fast", "--", sys.executable, "-c", leak)
    finally:
        os.environ.pop("HOUSE_FAST_NARROW", None) if saved is None else os.environ.__setitem__("HOUSE_FAST_NARROW", saved)
    rows.append(("v7: an inherited reason is not passed on", rc == 0, f"exit {rc}"))
    # a line under ANOTHER key never fills a gap in a full run.
    d = _repo(tmp, name())
    forged = ("import json, os\np = os.environ['HOUSE_RUN_RECORD']; k = os.environ['HOUSE_RUN_KEY']\n"
              "f = open(p, 'a')\n"
              "f.write(json.dumps({'t': 'plan', 'key': k, 'piece': 1, 'root': 'R', 'python': 'x',"
              " 'groups': [['g1', 'c1'], ['g2', 'c2']]}) + '\\n')\n"
              "f.write(json.dumps({'t': 'group', 'key': k, 'piece': 1, 'root': 'R', 'python': 'x',"
              " 'name': 'g1', 'command': 'c1', 'status': 'PASS'}) + '\\n')\n"
              "f.write(json.dumps({'t': 'group', 'key': 'other', 'piece': 1, 'root': 'R', 'python': 'x',"
              " 'name': 'g2', 'command': 'c2', 'status': 'PASS'}) + '\\n')\n")
    rc, _ = _cli(d, "full", "--", sys.executable, "-c", forged)
    rows.append(("v5: another key's line fills no gap", rc == RC_COULD_NOT_RUN and _full_count(d) == 0,
                 f"exit {rc}, {_full_count(d)} record(s)"))
    ok = True
    for label, good, detail in rows:
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {label:<42} -> {detail}")
    return ok


#: v9. A charter and a plan in miniature: sections 2, 3, 6 and 7, a status row, two steps, three sub-steps.
_C9 = ("# CLAUDE.md\n\n## 2 — Overview\n\nwhat it is\n\n## 3 — Plan\n\nphase 1 open\n\n## 6 — Files\n\n"
       "one folder\n\n## 7 — Status\n\nhop 0\n")
_P9 = ("# PLAN\n\n| | |\n| --- | --- |\n| **status** | OPEN - step 1 in hand |\n\n| # | step | status |\n"
       "| --- | --- | --- |\n| 1 | **build it** - sub-steps 1–2 below | open |\n| 2 | **ship it** - sub-step 3 | open |\n"
       "\n| # | sub-step | status |\n| --- | --- | --- |\n| 1 | one | open |\n| 2 | two | open |\n| 3 | three | open |\n")
#: v9. The honest step close: every review section moved, step 1 and its two sub-steps DONE, the status row naming next.
_HONEST = {"CLAUDE.md": [("what it is", "what it is, grown"), ("phase 1 open", "phase 1, step 1 done"),
                         ("one folder", "two folders"), ("hop 0", "hop 1")],
           "PLAN-1-it.md": [("sub-steps 1–2 below | open |", "sub-steps 1–2 below | **DONE** |"),
                            ("| one | open |", "| one | DONE |"), ("| two | open |", "| two | DONE |"),
                            ("OPEN - step 1 in hand", "OPEN - step 1 DONE; NEXT: step 2")]}


def _step_repo(tmp: Path, name: str, edits=None, drop=(), charter=_C9, close=True) -> Path:
    """v9. A repository whose first commit closes a step, then one commit making the HONEST edits but those in DROP
    plus EDITS - its message `Step-Closed:` when CLOSE - so each case moves one thing off the honest close."""
    d = _repo(tmp, name)
    (d / "CLAUDE.md").write_bytes(charter.encode("utf-8"))
    (d / "PLAN-1-it.md").write_bytes(_P9.encode("utf-8"))
    git_bytes(d, "add", "-A")
    git_bytes(d, "commit", "-q", "-m", "Step-Closed: step zero")
    plan = {k: [p for p in v if p[0] not in drop] for k, v in _HONEST.items()}
    for k, v in (edits or {}).items():          # ADDED to the honest edits of the same file, never replacing them
        plan[k] = plan.get(k, []) + list(v)
    for rel, pairs in plan.items():
        text = (d / rel).read_bytes().decode("utf-8")
        for old, new in pairs:
            text = text.replace(old, new, 1)
        (d / rel).write_bytes(text.encode("utf-8"))
    git_bytes(d, "add", "-A")
    git_bytes(d, "commit", "-q", "-m", "Step-Closed: build it" if close else "work")
    return d


def _assert_currency(tmp: Path) -> bool:
    """v9 (phase 11, sub-steps 16-17) - THE REVIEW STAMP, THE PLAN AT A STEP CLOSE, AND THE REPORT. Each refusal beside
    the honest close it must pass: a stale section, a whitespace touch, an old re-read line, a sub-step left open, a
    status row unmoved or naming nothing next, no step row DONE - through step_currency, `step-close`, check-push and
    `currency`. A push that closes no step is untouched: the must-not."""
    rows, n = [], iter(range(100))
    today = time.strftime("%Y-%m-%d")

    def sr(**kw):
        return _step_repo(tmp, f"cur{next(n):02d}", **kw)

    def probs(d):
        return step_currency(d, "HEAD")[0]

    def one(label, d, needle):
        p = probs(d)
        rows.append((label, len(p) == 1 and needle in p[0], f"{len(p)} problem(s): {'; '.join(p)[:80]}"))

    p = probs(sr())
    rows.append(("v9: the honest step close passes", not p, f"{len(p)} problem(s)"))
    one("v9: section 6 unmoved is refused", sr(drop=("one folder",)), "section 6")
    one("v9: a whitespace touch is no review", sr(drop=("one folder",), edits={"CLAUDE.md": [("one folder",
                                                  "one  folder\n")]}), "section 6")
    fresh_ = _C9.replace("one folder", f"one folder\n\n*Re-read {today}, still true.*")
    p = probs(sr(drop=("one folder",), charter=fresh_))
    rows.append(("v9: a re-read line dated in the step passes", not p, f"{len(p)} problem(s)"))
    one("v9: a re-read line dated before it fails", sr(drop=("one folder",), charter=_C9.replace(
        "one folder", "one folder\n\n*Re-read 2020-01-01, still true.*")), "section 6")
    p = probs(sr(drop=("one folder",), charter=_C9.split("## 6")[0] + "## 7 — Status\n\nhop 0\n"))
    rows.append(("v9: a section the charter lacks is skipped", not p, f"{len(p)} problem(s)"))
    one("v9: a sub-step left open is refused", sr(drop=("| two | open |",)), "sub-step 2")
    p = probs(sr(drop=("| two | open |",), edits={"PLAN-1-it.md": [("| two | open |", "| two | N/A - folded into one |")]}))
    rows.append(("v9: a sub-step N/A counts as done", not p, f"{len(p)} problem(s)"))
    one("v9: no step row turned DONE is refused", sr(drop=("sub-steps 1–2 below | open |",)), "no step row")
    one("v9: an unmoved status row is refused", sr(drop=("OPEN - step 1 in hand",)), "did not change")
    one("v9: a status row naming nothing next fails", sr(drop=("OPEN - step 1 in hand",), edits={"PLAN-1-it.md": [
        ("OPEN - step 1 in hand", "OPEN - step 1 DONE")]}), "does not name what is next")
    # THE REAL ENTRY POINTS: check-push (a full run on the tree, so only the step close can refuse) and step-close.
    def push(d):            # --from the step before, as the hook hands it: the pushed range is the last commit
        _put(d, FULL_KEY, tree_of(d, "HEAD"))
        ok, why = check_push(d, _store(d), "HEAD", frm=git_text(d, "rev-parse", "HEAD~1")[1])
        return ("ALLOWED" if ok else "REFUSED" if ok is False else "VOID"), why
    good, bad, plain = push(sr()), push(sr(drop=("one folder",))), push(sr(drop=("one folder",), close=False))
    rows.append(("v9: check-push refuses a stale step close", bad[0] == "REFUSED" and "section 6" in bad[1]
                 and "not current" in bad[1] and good[0] == "ALLOWED", f"stale {bad[0]}, honest {good[0]}"))
    rows.append(("v9: a push closing no step is untouched", plain[0] == "ALLOWED", plain[0]))
    # CODE REVIEW (2026-12-04): a follow-up commit repairs a stale close - judged at the pushed tip; and a close already
    # on a remote-tracking ref is never re-judged, even pushed to a remote that has nothing yet.
    d = sr(drop=("one folder",))
    start = git_text(d, "rev-parse", "HEAD~1")[1]
    _commit(d, "CLAUDE.md", (d / "CLAUDE.md").read_bytes().replace(b"one folder", b"one folder, re-read"))
    _put(d, FULL_KEY, tree_of(d, "HEAD"))
    ok_fix, why_fix = check_push(d, _store(d), "HEAD", frm=start)
    rows.append(("v9: a follow-up commit repairs a stale close", ok_fix is True, f"{ok_fix} - {why_fix[:70]}"))
    d = sr(drop=("one folder",))
    git_bytes(d, "update-ref", "refs/remotes/old/main", "HEAD")
    _commit(d, "tracked.txt", b"content C\n")
    _put(d, FULL_KEY, tree_of(d, "HEAD"))
    ok_old, why_old = check_push(d, _store(d), "HEAD", remote="mirror")
    rows.append(("v9: a close already pushed is not re-judged", ok_old is True, f"{ok_old} - {why_old[:70]}"))
    d = sr(drop=("one folder",))
    rc_bad, out = _cli(d, "step-close", "HEAD")
    rc_good, _ = _cli(sr(), "step-close", "HEAD")
    rows.append(("v9: the step-close CLI, both ways", rc_bad == RC_FAILED and "STALE" in out and rc_good == RC_OK,
                 f"stale exit {rc_bad}, honest exit {rc_good}"))
    # THE REPORT (sub-step 17): a step's work with no charter or plan edit reads STALE; the honest one CURRENT; an
    # empty window QUIET. Read through the CLI, as the conductor runs it.
    rc_s, out_s = _cli(sr(drop=tuple(o for v in _HONEST.values() for o, _ in v), close=False,
                          edits={"tracked.txt": [("content A", "content B")]}), "currency")
    rc_h, out_h = _cli(sr(close=False), "currency")
    tomorrow = time.strftime("%Y-%m-%d", time.localtime(time.time() + 86400))    # git reads no year like 2999
    rc_q, out_q = _cli(sr(close=False), "currency", "--since", tomorrow)
    rows.append(("v9: currency - untouched charter is STALE", rc_s == RC_FAILED and out_s.count("STALE - did not") == 3
                 and "did NOT move" in out_s, f"exit {rc_s}, {out_s.count('STALE - did not')} sections STALE"))
    rows.append(("v9: currency - the honest update CURRENT", rc_h == RC_OK and out_h.count("CURRENT - changed") == 3
                 and "VERDICT: CURRENT" in out_h, f"exit {rc_h}"))
    rows.append(("v9: currency - an empty window is QUIET", rc_q == RC_OK and out_q.count("QUIET") == 3,
                 f"exit {rc_q}, {out_q.count('QUIET')} QUIET"))
    ok = True
    for label, good_, detail in rows:
        ok &= good_
        print(f"  {'OK  ' if good_ else 'MISS'} {label:<42} -> {detail}")
    return ok


#: v8. run_tests.py runs `--selftest quick` under --fast for a script carrying this name at the start of a line.
SELFTEST_QUICK = True

#: v8. The quick subset, by NAME - each case's `name`, each assertion's function name. Chosen from the part timings
#: (docstring), and cut to the gate's core on 2026-12-04's loaded re-measurement: about 41 s at CPU 74%.
QUICK_CASES = frozenset({
    "no record -> the ran row FAILS", "stale content -> the hash row FAILS", "a failing command records nothing",
    "a one-word N/A is refused", "v4: the ledger keeps the last CAP"})
QUICK_ASSERTS = ("_assert_not_a_repo_is_void", "_assert_full_key_is_no_branch")


def selftest_quick() -> int:
    """v8. The named subset - see QUICK_CASES. A name that matches nothing is a FAIL, never a smaller run."""
    safe_stdout()
    print("SELFTEST QUICK - the named subset; `--selftest` alone runs every part")
    print()
    tmp = Path(tempfile.mkdtemp(prefix="cycle_evidence_quick_"))
    try:
        table = [c for c in cases(tmp) if c.name in QUICK_CASES]
        lost = sorted(QUICK_CASES - {c.name for c in table})
        ok, paired, unpaired = run_cases(table, tmp, width=42)
        report_pairing(paired, unpaired)
        print()
        for name in QUICK_ASSERTS:
            fn = globals().get(name)
            if fn is None:
                lost.append(name)
                continue
            ok &= fn(tmp)
        ok &= selftest_config(tmp, "cycle", "store", load_config, width=42)
        if lost:
            ok = False
            print(f"  FAIL the quick set names {len(lost)} part(s) that no longer exist: {', '.join(lost)}")
        print(f"  quick set: {len(table)} of {len(cases(tmp))} cases, {len(QUICK_ASSERTS)} of 13 assertions")
        print("  run `--selftest` alone for every part: the quick set is the gate's core, not its proof")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print()
    print("SELFTEST: " + ("PASS" if ok else "FAIL"))
    return RC_OK if ok else RC_FAILED


def selftest() -> int:
    safe_stdout()
    print("SELFTEST - each check must fire on a bad input AND stay quiet on a good one")
    print()
    tmp = Path(tempfile.mkdtemp(prefix="cycle_evidence_selftest_"))
    try:
        ok, paired, unpaired = run_cases(cases(tmp), tmp, width=42)
        report_pairing(paired, unpaired)
        print()
        ok &= _assert_acceptance_pair(tmp)
        ok &= _assert_command_runs_where_typed(tmp)
        ok &= _assert_payload_flags_do_not_hijack(tmp)
        ok &= _assert_untracked_errs_closed(tmp)
        ok &= _assert_na_can_go_stale(tmp)
        ok &= _assert_not_a_repo_is_void(tmp)
        ok &= _assert_store_is_repo_scoped(tmp)
        ok &= _assert_full_key_is_no_branch(tmp)
        ok &= _assert_push_cli(tmp)
        ok &= _assert_full_runs_leave_check_alone(tmp)
        ok &= _assert_resume(tmp)
        ok &= _assert_push_rule(tmp)
        ok &= _assert_currency(tmp)
        ok &= selftest_config(tmp, "cycle", "store", load_config, width=42)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print()
    print("SELFTEST: " + ("PASS" if ok else "FAIL"))
    return RC_OK if ok else RC_FAILED


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
