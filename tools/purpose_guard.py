#!/usr/bin/env python3
"""purpose_guard.py - refuse a session's edits until it has written down what it is FOR.

CHECKER VERSION 7 (2026-12-04)

If a project's copy says a lower version than this one, it is stale - see the "Checkers"
line for each version in ...\\Coding\\templates\\TEMPLATE-CHANGELOG.md and re-copy.

WHAT THIS IS. A Claude Code PreToolUse hook on Write / Edit / NotebookEdit. It reads one
tool call on stdin and either says nothing (exit 0, the call proceeds) or REFUSES it
(exit 2, and the reason goes to the model on stderr). Wire it up with install_hooks.py.

WHY IT EXISTS, AND IT IS THE THIRD HALF OF A RULE THAT HAD ONLY TWO. The house rule
(Opening, rule 4) is: say what you are about to do, HOW, and WHICH PURPOSE it serves.
On 2026-09-11 a session skipped it, and NOTHING COULD HAVE REPORTED THAT, because the
rule said only "say" - it left no artefact. Its own pair, the closing ritual, had been
given section 7 for exactly this reason, with the argument written down beside it: a
report that exists only in chat dies with the transcript. The opening ritual was given
nothing, so it was a rule built unable to fail loudly, and it duly failed silently.

Three things were wrong and this hook answers the third:
  1 THE TRIGGER LISTS HAD DRIFTED - the status board fired at four triggers and the
    purpose statement at one, so a mid-session instruction produced a board with no
    purpose beside it, BOTH RULES OBEYED AS WRITTEN. Fixed in prose; the lists now
    declare each other.
  2 THE ANCHOR WAS A NEGATIVE CONDITION - "before the first edit" is detectable only
    once crossed. Fixed in prose: immediately after the rollback tag, nothing between.
  3 THERE WAS NO ARTEFACT. That is this file. Prose enforced by the very thing it binds
    is not enforcement, which is route 1's own wording.

WHAT IT LOOKS FOR. One line in the LIVE plan file - PLAN-*.md in the repository root, the
house naming convention - carrying the marker SESSION PURPOSE and TODAY's date. Content
beyond that is not judged: whether a purpose is any GOOD is a judgement no script can
make, and pretending otherwise is how a gate becomes a form to be filled in.

THE BOOTSTRAP, AND IT IS THE ONE HOLE THAT HAD TO BE CUT ON PURPOSE. The purpose line is
itself written with Edit or Write. A guard refusing every edit until the line exists would
deadlock the session that is trying to comply. SO A WRITE TO THE PLAN FILE ITSELF IS
ALWAYS ALLOWED - narrowly, by exact path, and never by a name the caller supplies. It is
declared here rather than discovered later, because an undocumented hole is indistinguish-
able from a bug. AND (v7, sub-step 13, 2026-12-04) THE ROOT'S AUTO-MODE-RUN.md, ONCE A RUN IS
ARMED, by the same exact-path test: a conductor writes it while its hop owns the purpose line,
and was refused live doing so - "the conductor may always write" (Wouter).

FAILURE DIRECTION, DECLARED, AND IT IS THE SAME AS auto_mode_guard's FOR THE SAME REASON.
  no live plan file            -> ALLOW, silently. Most projects have none, and a guard
                                  that bricks them is a guard somebody uninstalls.
  a plan file that will not
  read                         -> exit 1: LOUD and NON-BLOCKING. The message reaches the
                                  transcript and the call proceeds.
  purpose line present         -> ALLOW, silently, for the rest of the session.
  purpose line absent          -> REFUSE with the exact line to write.

A WRITE OUTSIDE EVERY REPOSITORY IS NOT JUDGED (v6, 2026-12-02) - a memory note in
~/.claude/projects/ was refused by a repository's plan file it has nothing to do with, and
the lesson was lost. Outside means: where the write RESOLVES is in no repository and not
under the hook's root. lands_outside() says what stays judged and why.

A WRITE TO A PATH GIT IGNORES IS NOT JUDGED EITHER (v7, 2026-12-04) - a conductor's scratch in
temp/ was refused while a hop owned the purpose line. Ignored means `git check-ignore` says so of
where the write resolves, which never calls a tracked file ignored. lands_ignored() says why.

WHAT IT DOES NOT CATCH, SAID PLAINLY. A file written through Bash, through an interpreter,
or by any tool other than the three matched here. And since v7 any file git IGNORES - which
in a repository that ignores them includes `.claude/settings.local.json` and `.env`: this
guard asks what a session is FOR, it is not a lock on settings. This gate raises the cost of skipping
the ritual; it does not make it impossible, and a session determined to route around it
can. That is a boundary, not a defect - but an unstated boundary is a silent one.

    uv run python tools/purpose_guard.py --selftest   # both arms proved
    uv run python tools/purpose_guard.py --probe      # report this project's state, exit 0
    echo '{"tool_name":"Edit","tool_input":{"file_path":"x.py"}}' \\
        | uv run python tools/purpose_guard.py        # ask it as the hook does

EXIT CODES - THE HOOK CONTRACT, NOT THIS HOUSE'S USUAL ONE.
  0 = allow.  2 = REFUSE, stderr goes to the model.  1 = could not decide; not blocking.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

MARKER = "SESSION PURPOSE"
WATCHED_TOOLS = {"Write", "Edit", "NotebookEdit", "MultiEdit"}
PLAN_GLOB = "PLAN-*.md"

ALLOW, REFUSE, UNDECIDED = 0, 2, 1


def today() -> str:
    """From the CLOCK, never inferred from a file's modification time - house rule: a
    date read off an artefact put thirteen stamps into a document nine days early."""
    return _dt.date.today().isoformat()


def live_plans(root: Path) -> list[Path]:
    """The LIVE plan files: PLAN-*.md in the ROOT only.

    archive/ is deliberately not searched - a closed plan file is finished, and finding a
    purpose line in one would let last month's work discharge this session's rule.
    """
    try:
        return sorted(p for p in root.glob(PLAN_GLOB) if p.is_file())
    except OSError:
        return []


def purpose_recorded(root: Path, when: str | None = None) -> tuple[bool, str | None]:
    """(is it there, error). A read that FAILS is an error, never a quiet False - a scan
    whose denominator can shrink in silence is not a scan."""
    when = when or today()
    plans = live_plans(root)
    if not plans:
        return False, None                      # no plan file: caller allows
    for p in plans:
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            return False, f"could not read {p.name}: {e}"
        for line in text.splitlines():
            if MARKER in line and when in line:
                return True, None
    return False, None


def target_of(payload: dict) -> Path | None:
    ti = payload.get("tool_input") or {}
    for key in ("file_path", "notebook_path", "path"):
        v = ti.get(key)
        if isinstance(v, str) and v:
            try:
                return Path(v)
            except (ValueError, OSError):
                return None
    return None


def is_plan_file(target: Path | None, root: Path) -> bool:
    """THE DECLARED BOOTSTRAP HOLE. True only for a path that IS one of the live plan
    files, resolved and compared as a path - never by matching the caller's string, which
    a caller controls."""
    if target is None:
        return False
    try:
        resolved = (root / target).resolve() if not target.is_absolute() else target.resolve()
    except (OSError, RuntimeError):
        return False
    return any(resolved == p.resolve() for p in live_plans(root))


#: v7, sub-step 13 - the AUTO MODE run file, which the conductor writes while its hop holds the purpose line.
RUN_FILE = "AUTO-MODE-RUN.md"


def is_run_file(target: Path | None, root: Path) -> bool:
    """v7, sub-step 13. True only for the ROOT's AUTO-MODE-RUN.md, and only once a run is armed (it exists) - resolved
    and compared as a path, as is_plan_file does. "The conductor may always write" the plan AND the run file (Wouter,
    2026-12-04), and a conductor's edit of this one was refused live while a hop's purpose line stood."""
    run = root / RUN_FILE
    if target is None or not run.is_file():
        return False
    try:
        resolved = (root / target).resolve() if not target.is_absolute() else target.resolve()
        return resolved == run.resolve()
    except (OSError, RuntimeError):
        return False


STATE_REL = ("temp", "purpose_guard_state.json")


def purpose_fingerprint(root: Path, when: str) -> str:
    """A hash of TODAY's purpose line(s), so a second session on the same day can be told
    from the first. Empty string when there is none to hash."""
    import hashlib
    found = []
    for pf in live_plans(root):
        try:
            text = pf.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        found += [ln.strip() for ln in text.splitlines() if MARKER in ln and when in ln]
    if not found:
        return ""
    return hashlib.sha256("\n".join(sorted(found)).encode("utf-8")).hexdigest()


def _state_path(root: Path) -> Path:
    return root.joinpath(*STATE_REL)


def read_state(root: Path) -> dict:
    try:
        return json.loads(_state_path(root).read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def write_state(root: Path, session: str, fingerprint: str) -> None:
    """Best effort. A guard that cannot write its own note must still allow the call -
    a script that fails to start exits like a refusal and blocks every tool."""
    try:
        sp = _state_path(root)
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(json.dumps({"session": session, "purpose": fingerprint}),
                      encoding="utf-8", newline="")
    except OSError:
        pass


def inherited_purpose(root: Path, session: str, when: str) -> bool:
    """TRUE when the purpose line present is the one a DIFFERENT session left behind.

    GAP 87. v1 asked only for the MARKER and TODAY's date, so on any day carrying more
    than one session every session after the first inherited the previous one's line and
    the hook read as satisfied - measured on the fourth session of a single day, whose
    first write landed before it had stated a purpose at all. A control that fires on the
    first session of a day and sleeps for the rest of it is a control whose coverage
    nobody has measured.

    DEGRADES TO v1 BEHAVIOUR WHEN THERE IS NO SESSION ID, AND SAYS SO RATHER THAN
    GUESSING: without one the two sessions are genuinely indistinguishable from in here,
    and refusing every call would brick a harness that does not send it.
    """
    if not session:
        return False
    fp = purpose_fingerprint(root, when)
    if not fp:
        return False
    st = read_state(root)
    return bool(st.get("session")) and st["session"] != session and st.get("purpose") == fp


def root_for(payload: dict, fallback: Path) -> Path:
    """THE CHECKOUT THE EDIT LANDS IN, NOT THE ONE THE SESSION WAS OPENED FROM (v4).

    v2 took its root from CLAUDE_PROJECT_DIR, and in a git WORKTREE session that names the
    MAIN checkout - so it judged the worktree's edits by another checkout's plan file and by
    whichever session's purpose line stood there. Measured 2026-10-08: a session that had
    written its own line in its worktree was REFUSED, because the main checkout's line and
    state file belonged to a concurrent session - and the same mistake the other way round
    lets a session through on a line it never wrote. The git top-level of the edited file's
    folder is the plan that governs the edit. A target outside any repository, or none,
    keeps the old root, so a project with no repository behaves exactly as before."""
    t = resolved_target(payload, fallback)
    if t is None:
        # A path that will not resolve keeps v4's routing by its unresolved folder, so a
        # worktree edit is never handed to another checkout's plan.
        raw = target_of(payload)
        if raw is None:
            return fallback
        t = raw if raw.is_absolute() else fallback / raw
    top = git_toplevel(t)
    return Path(top) if top else fallback


def resolved_target(payload: dict, hook_root: Path) -> Path | None:
    """WHERE THE WRITE LANDS, NOT WHERE ITS PATH SAYS (v6): '..' collapsed, symlinks and junctions
    followed, a relative path taken from the hook's root. None when there is no target or it will
    not resolve - and the callers treat None as 'judge as before', never as 'allow'."""
    t = target_of(payload)
    if t is None:
        return None
    try:
        return (t if t.is_absolute() else hook_root / t).resolve()
    except (OSError, RuntimeError, ValueError):
        return None


def _rev_parse(target: Path) -> tuple[int | None, str, str]:
    """(git's exit code, top-level, stderr) for the nearest folder of `target` that exists - a
    Write usually creates its file and sometimes its folder. (None, "", "") when git will not run."""
    d = target.parent
    while not d.exists() and d != d.parent:
        d = d.parent
    try:
        r = subprocess.run(["git", "-C", str(d), "rev-parse", "--show-toplevel"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                           timeout=15)
    except (OSError, subprocess.SubprocessError):
        return None, "", ""
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "")


def git_toplevel(target: Path) -> str | None:
    """The repository holding `target`, or None."""
    rc, top, _ = _rev_parse(target)
    return top if rc == 0 and top else None


def lands_outside(payload: dict, hook_root: Path) -> bool:
    """TRUE ONLY FOR A WRITE THAT LANDS IN NO REPOSITORY AND OUTSIDE THE HOOK'S ROOT (v6).

    WHY. Measured 2026-12-02: a conductor's memory note - ~/.claude/projects/<slug>/memory/, in
    no repository - fell back to the hook's root, was judged by THAT repository's plan file, read
    the hop's purpose line there as a different session's, and was REFUSED. A memory note is a
    lesson, and this guard's question - what is this session FOR, in this repository - has no
    answer for a file in no repository. So such a write is not judged at all.

    WHAT STAYS JUDGED, and every doubt falls this way: anything under the hook's root, which is
    how a project with NO repository keeps its guard; anything in a repository, judged by that
    repository's plan (v4); a target that will not resolve; git that will not run. The test is
    where the write RESOLVES, so a '..' or a link that only looks outside is judged where it lands.
    The converse is declared: a link INSIDE the repository pointing out lands outside, and passes."""
    t = resolved_target(payload, hook_root)
    if t is None:
        return False
    try:
        hr = hook_root.resolve()
    except (OSError, RuntimeError):
        return False
    if t == hr or hr in t.parents:
        return False
    rc, top, err = _rev_parse(t)
    # git answers 128 for "not a repository" - AND for other fatal errors, such as a repository
    # it refuses to read (safe.directory's "dubious ownership"). So the exit code alone is not
    # enough: its own words must say no repository. Git not running (None), any other code, or
    # a message in another language is a doubt, and a doubt is judged, never allowed.
    return rc == 128 and not top and "not a git repository" in err.lower()


def lands_ignored(payload: dict, hook_root: Path) -> bool:
    """TRUE ONLY FOR A WRITE THAT LANDS ON A PATH ITS REPOSITORY'S GIT IGNORES (v7).

    WHY. Wouter's answer 3, 2026-12-03 16:50: a conductor's scratch in temp/ was refused while a hop
    owned the purpose line - this guard keys on the SESSION, and the conductor's write read the hop's
    line as another session's. A git-ignored file is scratch nothing publishes or reviews, so what
    this session is FOR in the repository has no bearing on it.

    `git check-ignore` WITHOUT --no-index never calls a TRACKED file ignored, so a tracked file inside
    an ignored folder stays judged with no code here. Judged where the write RESOLVES, as in
    lands_outside: a 'temp/..' path is judged where it lands. Every doubt is judged, never allowed -
    no target, no repository, git not running, and any answer but 0 (1 = not ignored, 128 = error)."""
    t = resolved_target(payload, hook_root)
    if t is None:
        return False
    top = git_toplevel(t)
    if not top:
        return False
    try:
        rel = t.relative_to(Path(top).resolve()).as_posix()
    except (ValueError, OSError, RuntimeError):
        return False
    try:
        r = subprocess.run(["git", "-C", top, "check-ignore", "-q", "--", rel], capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0


def judge(payload: dict, hook_root: Path, when: str | None = None) -> tuple[int, str]:
    """THE HOOK'S WHOLE DECISION (v7): a watched write landing outside every repository and the
    hook's root passes (v6), and so does one landing on a path git ignores (v7); everything else is
    decided by the plan of the checkout it lands in."""
    if (payload.get("tool_name") or "") in WATCHED_TOOLS and (
            lands_outside(payload, hook_root) or lands_ignored(payload, hook_root)):
        return ALLOW, ""
    return decide(payload, root_for(payload, hook_root), when)


def decide(payload: dict, root: Path, when: str | None = None) -> tuple[int, str]:
    # DEFAULTED HERE AS WELL AS IN purpose_recorded, and the omission is why: v1's first
    # BITE TEST against a real repository printed "SESSION PURPOSE None" as the line to
    # write. purpose_recorded defaulted its own copy, so the DECISION was right and only
    # the instruction was wrong - a refusal telling the reader to write a line that would
    # never satisfy it. The selftest missed it by asserting the MARKER was in the message
    # and never the date, which is the assertion that now exists.
    when = when or today()
    tool = payload.get("tool_name") or ""
    if tool not in WATCHED_TOOLS:
        return ALLOW, ""
    target = target_of(payload)
    if is_plan_file(target, root) or is_run_file(target, root):
        return ALLOW, ""                        # writing the purpose line itself, or (v7) the run's state
    ok, err = purpose_recorded(root, when)
    if err:
        return UNDECIDED, f"purpose_guard could not read the plan file: {err}"
    session = str(payload.get("session_id") or "")
    if ok and not inherited_purpose(root, session, when):
        write_state(root, session, purpose_fingerprint(root, when))
        return ALLOW, ""
    if ok:
        # The line is there and dated today, and it belongs to an EARLIER session.
        plan0 = live_plans(root)[0].name
        return REFUSE, (
            f"REFUSED: the {MARKER} line in {plan0} was written by a DIFFERENT session "
            f"earlier today, so it does not say what THIS session is for.\n"
            f"A date cannot tell two sessions of one day apart - that is gap 87, and it "
            f"is why this guard keys on the session and not the calendar.\n"
            f"REPLACE the line (do not append one) before editing anything else:\n"
            f"  **{MARKER} {when}** - WHAT: <what you are about to do> - HOW: <how> - "
            f"PURPOSE: <which purpose it serves>\n"
            f"Writing {plan0} is always allowed."
        )
    if not live_plans(root):
        return ALLOW, ""                        # no live plan file: inert by design
    plan = live_plans(root)[0].name
    return REFUSE, (
        f"REFUSED: this session has not recorded what it is FOR.\n"
        f"The house rule (Opening, rule 4) says the purpose statement lands IMMEDIATELY "
        f"after the rollback tag, nothing in between - and leaves a line behind, because "
        f"a rule with no artefact cannot be reported missing.\n"
        f"Add one line to {plan} before editing anything else:\n"
        f"  **{MARKER} {when}** - WHAT: <what you are about to do> - HOW: <how> - "
        f"PURPOSE: <which purpose it serves>\n"
        f"Then say the same thing in the conversation. Writing {plan} is always allowed."
    )


def read_payload() -> dict:
    # RAW BYTES, DECODED AS UTF-8 - v5. Claude Code writes the payload in UTF-8 and escapes
    # nothing, and Python reads a PIPE in the machine's code page, cp1252 here: so a text-mode
    # read mangled every accented character in a path - the bootstrap then refusing the plan
    # file itself - and RAISED on a byte cp1252 leaves undefined (the second of 'Ł'), a crash
    # that blocks nothing. 'replace', never strict, for that reason. ASCII arrives unchanged.
    # install_hooks.py's case 11 finds this read by its EXACT text - keep it whole and spelled so.
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    if not raw.strip():
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def main(argv) -> int:
    if "--selftest" in argv:
        return selftest()
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd())
    if "--probe" in argv:
        # REPORTS, NEVER GATES, AND NEVER READS STDIN. This is the entry point run_tests
        # exercises, and an entry point that blocked on stdin would HANG the suite rather
        # than fail it - the worst failure shape there is, because a hung run and a slow
        # one look identical from outside. It always exits 0: the entry-point arm asserts
        # the checker STARTED and deliberately ignores what it found.
        plans = live_plans(root)
        if not plans:
            print(f"purpose_guard: no live {PLAN_GLOB} in {root} - INERT here")
            return 0
        ok, err = purpose_recorded(root)
        names = ", ".join(p.name for p in plans)
        if err:
            print(f"purpose_guard: {err}")
        print(f"purpose_guard: live plan file(s) {names}; purpose for {today()} "
              f"{'RECORDED - edits allowed' if ok else 'NOT recorded - edits would be REFUSED'}")
        return 0
    payload = read_payload()
    code, msg = judge(payload, root)
    if msg:
        print(msg, file=sys.stderr)
    return code


# --------------------------------------------------------------------- selftest
def selftest() -> int:
    """EVERY REFUSAL PROVED BOTH WAYS. A guard proved only to refuse has not been shown
    to stay quiet, and one proved only to stay quiet has not been shown to bite."""
    cases, ok = [], True
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        edit = {"tool_name": "Edit", "tool_input": {"file_path": "src/thing.py"}}

        # 1. NO PLAN FILE -> inert. Most projects have none.
        cases.append(("no live plan file -> ALLOW", decide(edit, root)[0] == ALLOW))

        plan = root / "PLAN-5-propagation.md"
        plan.write_bytes(b"# PLAN\n\n| status | open |\n")

        # 2. A plan file with NO purpose line -> REFUSE, and the reason names the file.
        code, msg = decide(edit, root)
        cases.append(("plan file, no purpose line -> REFUSE", code == REFUSE))
        cases.append(("...and the refusal names the plan file",
                      "PLAN-5-propagation.md" in msg))
        cases.append(("...and it quotes the exact line to write", MARKER in msg))
        # THE ASSERTION THAT WOULD HAVE CAUGHT v1's BITE-TEST BUG. Asserting the MARKER is
        # present passes on "SESSION PURPOSE None" - a refusal instructing the reader to
        # write a line that can never satisfy it. Assert the LINE IS USABLE, not that it
        # merely mentions the marker.
        cases.append(("...with TODAY's date in it, not None", today() in msg))
        cases.append(("...and no literal None anywhere in the refusal", "None" not in msg))

        # 3. THE BOOTSTRAP: writing the plan file itself is allowed even while refusing.
        to_plan = {"tool_name": "Edit",
                   "tool_input": {"file_path": str(plan)}}
        cases.append(("writing the plan file itself -> ALLOW",
                      decide(to_plan, root)[0] == ALLOW))
        rel_plan = {"tool_name": "Edit",
                    "tool_input": {"file_path": "PLAN-5-propagation.md"}}
        cases.append(("...by RELATIVE path too", decide(rel_plan, root)[0] == ALLOW))

        # 4. Purpose line present -> quiet.
        plan.write_bytes(
            f"# PLAN\n\n**{MARKER} {today()}** - WHAT: x - HOW: y - PURPOSE: z\n"
            .encode("utf-8"))
        cases.append(("purpose line for TODAY -> ALLOW", decide(edit, root)[0] == ALLOW))

        # 5. YESTERDAY'S line does not discharge today. This is the arm that matters:
        #    a stale purpose is exactly what a plan file accumulates.
        stale = (_dt.date.today() - _dt.timedelta(days=1)).isoformat()
        plan.write_bytes(
            f"# PLAN\n\n**{MARKER} {stale}** - WHAT: x - HOW: y - PURPOSE: z\n"
            .encode("utf-8"))
        cases.append(("YESTERDAY's purpose line -> REFUSE", decide(edit, root)[0] == REFUSE))

        # 5b. GAP 87 - THE SAME DAY, A DIFFERENT SESSION. v1 asked only for the MARKER
        #     and TODAY's date, so every session after the first on any given day
        #     inherited the previous one's line and the hook read as satisfied. These
        #     four cases are the whole of the fix: the middle one is RED against v1.
        (root / "temp").mkdir(exist_ok=True)
        line_a = f"# PLAN\n\n**{MARKER} {today()}** - WHAT: a - HOW: y - PURPOSE: z\n"
        plan.write_bytes(line_a.encode("utf-8"))
        s1 = dict(edit, session_id="session-one")
        cases.append(("session 1 writes its own purpose -> ALLOW",
                      decide(s1, root)[0] == ALLOW))
        s2 = dict(edit, session_id="session-two")
        code2, msg2 = decide(s2, root)
        cases.append(("GAP 87: session 2, SAME day, INHERITED line -> REFUSE",
                      code2 == REFUSE))
        cases.append(("...and the refusal says to REPLACE, not to append",
                      "REPLACE" in msg2))
        # v7, sub-step 13 (2026-12-04) - THE RUN FILE IS WRITABLE AS THE PLAN FILE IS. A conductor's edit of
        # AUTO-MODE-RUN.md was refused live while its hop's purpose line stood; "the conductor may always write".
        # Only the ROOT's, and only once armed (it exists): a file of that name anywhere else stays judged.
        (root / "AUTO-MODE-RUN.md").write_bytes(b"# AUTO-MODE-RUN\n")
        (root / "sub").mkdir(exist_ok=True)
        (root / "sub" / "AUTO-MODE-RUN.md").write_bytes(b"# not the run file\n")
        cases.append(("v7: session 2 writes the ROOT run file -> ALLOW",
                      decide(dict(s2, tool_input={"file_path": str(root / "AUTO-MODE-RUN.md")}), root)[0]
                      == ALLOW))
        cases.append(("...by relative path too -> ALLOW",
                      decide(dict(s2, tool_input={"file_path": "AUTO-MODE-RUN.md"}), root)[0] == ALLOW))
        cases.append(("...but one of that NAME in a subfolder -> REFUSE",
                      decide(dict(s2, tool_input={"file_path": "sub/AUTO-MODE-RUN.md"}), root)[0] == REFUSE))
        cases.append(("...and a path that only LOOKS like it -> REFUSE",
                      decide(dict(s2, tool_input={"file_path": "sub/../sub/AUTO-MODE-RUN.md"}), root)[0]
                      == REFUSE))
        plan.write_bytes(
            f"# PLAN\n\n**{MARKER} {today()}** - WHAT: b - HOW: y - PURPOSE: z\n"
            .encode("utf-8"))
        cases.append(("...session 2 writes its OWN line -> ALLOW",
                      decide(s2, root)[0] == ALLOW))
        # DEGRADATION IS DECLARED, NOT ASSUMED: with no session id the two are genuinely
        # indistinguishable from in here, so the guard falls back to v1 rather than
        # refusing every call and bricking a harness that does not send one.
        plan.write_bytes(line_a.encode("utf-8"))
        cases.append(("no session_id -> v1 behaviour, ALLOW",
                      decide(edit, root)[0] == ALLOW))
        try:
            (root / "temp" / "purpose_guard_state.json").unlink()
        except OSError:
            pass
        plan.write_bytes(
            f"# PLAN\n\n**{MARKER} {today()}** - WHAT: x - HOW: y - PURPOSE: z\n"
            .encode("utf-8"))

        # 6. An unwatched tool is never judged.
        cases.append(("Bash is not watched -> ALLOW",
                      decide({"tool_name": "Bash",
                              "tool_input": {"command": "ls"}}, root)[0] == ALLOW))
        cases.append(("Read is not watched -> ALLOW",
                      decide({"tool_name": "Read",
                              "tool_input": {"file_path": "x"}}, root)[0] == ALLOW))

        # 7. An ARCHIVED plan file must not discharge the rule.
        (root / "archive").mkdir()
        (root / "archive" / "PLAN-1-old.md").write_bytes(
            f"**{MARKER} {today()}**\n".encode("utf-8"))
        plan.write_bytes(b"# PLAN\n\nno purpose here\n")
        cases.append(("a purpose line in archive/ -> still REFUSE",
                      decide(edit, root)[0] == REFUSE))

        # 8. Malformed stdin is not a pass and not a brick.
        cases.append(("empty payload -> ALLOW (no tool named)",
                      decide({}, root)[0] == ALLOW))

    # 9. v4: A WORKTREE IS JUDGED BY ITS OWN PLAN. Two real repositories: MAIN carries a purpose
    #    line claimed by session A in its state file; WT carries session B's own line. B edits a
    #    file in WT while the hook's root (CLAUDE_PROJECT_DIR) names MAIN.
    with tempfile.TemporaryDirectory() as td2:
        main_r, wt_r, loose = Path(td2) / "main", Path(td2) / "wt", Path(td2) / "loose"
        for r_ in (main_r, wt_r):
            r_.mkdir()
            subprocess.run(["git", "init", "-q", str(r_)], capture_output=True)
            (r_ / "PLAN-2-x.md").write_bytes(
                f"| status | {MARKER} {today()} - {r_.name}'s own purpose |\n".encode("utf-8"))
        loose.mkdir()
        write_state(main_r, "session-A", purpose_fingerprint(main_r, today()))
        edit_b = {"tool_name": "Edit", "session_id": "session-B",
                  "tool_input": {"file_path": str(wt_r / "src" / "thing.py")}}
        cases.append(("v2's root - the MAIN checkout - REFUSES session B (the defect, reproduced)",
                      decide(edit_b, main_r)[0] == REFUSE))
        cases.append(("an edit inside a worktree is judged by THAT checkout's plan",
                      root_for(edit_b, main_r).resolve() == wt_r.resolve()))
        cases.append(("...so session B, whose line is in its own checkout, is ALLOWED",
                      decide(edit_b, root_for(edit_b, main_r))[0] == ALLOW))
        out = {"tool_name": "Edit", "tool_input": {"file_path": str(loose / "x.py")}}
        cases.append(("a target in no repository keeps the hook's root",
                      root_for(out, main_r) == main_r))
        cases.append(("no target keeps the hook's root", root_for({}, main_r) == main_r))

    # 10. v5: THE PAYLOAD AS CLAUDE CODE SENDS IT, through the REAL entry point. Claude Code
    #     writes raw UTF-8 and escapes nothing, and every case above built its dict in-process,
    #     so none ever crossed a pipe - where Python reads in the machine's code page, cp1252
    #     here (measured 2026-10-08). The child is GIVEN that code page, so the case reproduces
    #     on any machine and under any override the caller set. The arm a mangled path breaks is
    #     the bootstrap: writing the plan file itself must be ALLOWED, and is only if its path
    #     arrived intact. The ASCII folder is the control - it passes before the fix and after.
    for label, folder in (("an ASCII folder (the control)", "plain"),
                          ("an accented folder, which cp1252 MANGLES", "café"),
                          ("a folder cp1252 cannot decode at all", "Łódź")):
        cases.append((f"piped raw UTF-8, {label}: the plan's own path arrives intact,"
                      f" so writing it is ALLOWED", _piped_bootstrap(folder) == ALLOW))

    # 11. v6: A WRITE OUTSIDE THE REPOSITORY IS NOT THIS GUARD'S. Measured 2026-12-02: a conductor's
    #     memory note - ~/.claude/projects/<slug>/memory/, in NO repository - was judged by the
    #     repository's plan file, read a hop's purpose line as a DIFFERENT session's, and was REFUSED,
    #     losing the lesson. Each case names where the write RESOLVES, which is what is judged.
    _judge = judge        # red first against v5's decide(payload, root_for(...)): 4 MISS (evidence 7.3)
    with tempfile.TemporaryDirectory() as td3:
        base = Path(td3)
        repo, home = base / "repo", base / "home"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
        (repo / "PLAN-3-x.md").write_bytes(b"# PLAN\n\nno purpose recorded here\n")
        memory = home / ".claude" / "projects" / "C--slug" / "memory"
        memory.mkdir(parents=True)

        def _w(path) -> dict:
            return {"tool_name": "Write", "session_id": "conductor",
                    "tool_input": {"file_path": str(path)}}
        cases.append(("v6: a MEMORY-FOLDER note, in no repository -> ALLOW (v5 REFUSED it)",
                      _judge(_w(memory / "lesson.md"), repo)[0] == ALLOW))
        cases.append(("v6: ...and MEMORY.md, an Edit of an existing file -> ALLOW",
                      _judge(dict(_w(memory / "MEMORY.md"), tool_name="Edit"), repo)[0] == ALLOW))
        cases.append(("v6: a write INSIDE the repository, no purpose line -> still REFUSE",
                      _judge(_w(repo / "src" / "x.py"), repo)[0] == REFUSE))
        cases.append(("v6: a RELATIVE path inside the repository -> still REFUSE",
                      _judge(_w("src/x.py"), repo)[0] == REFUSE))
        looks_out = home / ".." / "repo" / "src" / "x.py"
        cases.append(("v6: a '..' path that only LOOKS outside, resolving inside -> still REFUSE",
                      _judge(_w(looks_out), repo)[0] == REFUSE))
        link = home / "link-into-repo"
        linked = _make_dir_link(link, repo)
        cases.append(("v6: a LINK outside the repository, pointing INTO it -> still REFUSE",
                      linked and _judge(_w(link / "src" / "x.py"), repo)[0] == REFUSE))
        # NO REPOSITORY AT ALL - Daily Digest's shape: the hook's root is a plain folder, and an
        # edit inside it must still be judged, or v6 would switch the guard off there entirely.
        plain = base / "plain-project"
        plain.mkdir()
        (plain / "PLAN-1-y.md").write_bytes(b"# PLAN\n\nno purpose recorded here\n")
        cases.append(("v6: no repository, an edit INSIDE the project folder -> still REFUSE",
                      _judge(_w(plain / "notes.md"), plain)[0] == REFUSE))
        cases.append(("v6: no repository, the memory folder -> ALLOW",
                      _judge(_w(memory / "lesson.md"), plain)[0] == ALLOW))
        # WHERE RESOLVING IS THE ONLY DEFENCE. In a repository git itself follows '..' and links,
        # so the two cases above pass with or without resolve(); with NO repository git answers
        # 128 either way, and only the resolved path shows the write landing inside the folder.
        cases.append(("v6: no repository, a '..' path resolving INTO the folder -> still REFUSE",
                      _judge(_w(home / ".." / "plain-project" / "notes.md"), plain)[0] == REFUSE))
        link2 = home / "link-into-plain"
        linked2 = _make_dir_link(link2, plain)
        cases.append(("v6: no repository, a LINK pointing INTO the folder -> still REFUSE",
                      linked2 and _judge(_w(link2 / "notes.md"), plain)[0] == REFUSE))
        # GIT'S 128 IS NOT ALWAYS "NO REPOSITORY" (code review, 2026-12-03): it is also a repository
        # git refuses to read - safe.directory's dubious ownership, a broken .git. A .git FILE of
        # garbage gives 128 with "invalid gitfile format"; such a write is a doubt, and is judged.
        odd = base / "unreadable-repo"
        odd.mkdir()
        (odd / ".git").write_bytes(b"garbage, not a gitdir line\n")
        rc_odd, _, err_odd = _rev_parse(odd / "x.md")
        cases.append(("v6: git's 128 that is NOT 'no repository' -> judged, still REFUSE",
                      rc_odd == 128 and "not a git repository" not in err_odd.lower()
                      and _judge(_w(odd / "x.md"), repo)[0] == REFUSE))
    cases.append(("v6: piped raw, as Claude Code sends it: a memory-folder note -> ALLOW",
                  _piped_outside() == ALLOW))

    # 12. v7: A WRITE TO A PATH GIT IGNORES IS NOT THIS GUARD'S (Wouter, answer 3, 2026-12-03 16:50): a
    #     conductor's scratch in temp/ was refused while a hop owned the purpose line. Ignored means
    #     `git check-ignore` says so of where the write RESOLVES - which never calls a TRACKED file ignored.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td4:
        repo = Path(td4) / "repo"
        repo.mkdir()
        g = ["git", "-C", str(repo), "-c", "user.name=selftest", "-c", "user.email=selftest@example.invalid"]
        subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
        (repo / ".gitignore").write_bytes(b"temp/\n")
        (repo / "PLAN-3-x.md").write_bytes(b"# PLAN\n\nno purpose recorded here\n")
        (repo / "temp").mkdir()
        (repo / "temp" / "kept.txt").write_bytes(b"tracked on purpose\n")
        subprocess.run(g + ["add", ".gitignore", "PLAN-3-x.md"], capture_output=True)
        subprocess.run(g + ["add", "-f", "temp/kept.txt"], capture_output=True)
        subprocess.run(g + ["commit", "-qm", "one"], capture_output=True)

        def _w4(path, tool="Write") -> dict:
            return {"tool_name": tool, "session_id": "conductor", "tool_input": {"file_path": str(path)}}
        cases.append(("v7: a temp/ write, git-ignored, no purpose line -> ALLOW (v6 REFUSED it)",
                      judge(_w4(repo / "temp" / "scratch.py"), repo)[0] == ALLOW))
        cases.append(("v7: a NEW file in a folder not yet made, under temp/ -> ALLOW",
                      judge(_w4(repo / "temp" / "new" / "deep" / "x.py"), repo)[0] == ALLOW))
        cases.append(("v7: a TRACKED file inside the ignored folder -> still REFUSE",
                      judge(_w4(repo / "temp" / "kept.txt", "Edit"), repo)[0] == REFUSE))
        cases.append(("v7: an untracked file git does NOT ignore -> still REFUSE",
                      judge(_w4(repo / "src" / "x.py"), repo)[0] == REFUSE))
        cases.append(("v7: a 'temp/..' path that only LOOKS ignored -> still REFUSE",
                      judge(_w4(repo / "temp" / ".." / "src" / "x.py"), repo)[0] == REFUSE))
        cases.append(("v7: piped raw, as Claude Code sends it: a temp/ write -> ALLOW",
                      _piped_ignored(repo) == ALLOW))

    print("purpose_guard selftest")
    for name, good in cases:
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {name}")
    print(f"\n  {len(cases)} cases, {sum(1 for _, g in cases if g)} passed")
    print("SELFTEST: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def _piped_bootstrap(folder: str) -> int:
    """The REAL hook's exit code, asked as Claude Code asks it to write a plan file in a
    repository named `folder`, with no purpose recorded - so only the bootstrap can allow it."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td) / f"pg-{folder}"
        root.mkdir()
        subprocess.run(["git", "init", "-q", str(root)], capture_output=True)
        plan = root / "PLAN-1-x.md"
        plan.write_bytes(b"# PLAN\n\nno purpose recorded here\n")
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
        env.update(PYTHONIOENCODING="cp1252", CLAUDE_PROJECT_DIR=str(root))
        payload = {"tool_name": "Edit", "tool_input": {"file_path": str(plan)}}
        r = subprocess.run([sys.executable, str(Path(__file__).resolve())],
                           input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                           capture_output=True, env=env, timeout=60)
        return r.returncode


def _make_dir_link(link: Path, target: Path) -> bool:
    """A directory link, by symlink where the machine allows one and by JUNCTION where it does
    not (a Windows symlink needs developer mode; a junction needs nothing). False if neither."""
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except (OSError, NotImplementedError, AttributeError):
        pass
    try:
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
        return True
    except (ImportError, OSError, AttributeError):
        return False


def _piped_outside() -> int:
    """The REAL hook's exit code for a memory-folder note, the hook's root a repository whose
    plan file carries no purpose line - so only the v6 rule can allow it."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td) / "repo"
        root.mkdir()
        subprocess.run(["git", "init", "-q", str(root)], capture_output=True)
        (root / "PLAN-1-x.md").write_bytes(b"# PLAN\n\nno purpose recorded here\n")
        memory = Path(td) / "home" / ".claude" / "projects" / "C--slug" / "memory"
        memory.mkdir(parents=True)
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(root))
        payload = {"tool_name": "Write", "session_id": "conductor",
                   "tool_input": {"file_path": str(memory / "lesson.md")}}
        r = subprocess.run([sys.executable, str(Path(__file__).resolve())],
                           input=json.dumps(payload).encode("utf-8"),
                           capture_output=True, env=env, timeout=60)
        return r.returncode


def _piped_ignored(repo: Path) -> int:
    """v7. The REAL hook's exit code for a write to an ignored temp/ file in REPO, whose plan file carries no
    purpose line - so only the v7 rule can allow it."""
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(repo))
    payload = {"tool_name": "Write", "session_id": "conductor",
               "tool_input": {"file_path": str(repo / "temp" / "piped.py")}}
    r = subprocess.run([sys.executable, str(Path(__file__).resolve())],
                       input=json.dumps(payload).encode("utf-8"), capture_output=True, env=env, timeout=60)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
