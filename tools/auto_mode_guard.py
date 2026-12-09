#!/usr/bin/env python3
"""auto_mode_guard.py - refuse an unattended session's irreversible acts.  CHECKER VERSION 9 (2026-12-09)

v9 - EVERY SUBAGENT REFUSED IN THE CONDUCTOR'S TIME (phase 11 step 6, sub-step 27; Wouter's answer 1 of 2026-12-07).
While the run is RUNNING and no hop holds the lock (HOP_ACTIVE not yes), an `Agent` call is refused, flag or not: in the
desktop app every subagent runs in the background with no run_in_background flag, so v8 - which caught only the flag -
let every one through, and its finish starts a turn on which the app refuses the conductor's next start. A hop's own
subagent, and any call once the run is COMPLETE or STOPPED, still pass. Declared, not caught: a conductor's subagent
while a hop holds the lock - the guard cannot tell sessions apart - and the tool's older name, Task.

v8 - THREE GAPS CLOSED (phase 11 step 5, sub-step 20; Wouter's answer 2 of 15:20, 2026-12-04). While RUNNING it
refuses (a) a BACKGROUND TASK - Monitor, Workflow, or any call whose input sets run_in_background - whose notification
starts a turn on which the app refuses a conductor's next start (the refusal census's cause 1, 9 of 12); install_hooks
v20 widens the guard's matcher so the hook sees them; (b) `git branch --delete` and a combined flag holding d (`-df`,
`-rd`), which v7's pattern - a single-dash d or D, then a word boundary - let through; (c) `git checkout` with `--` anywhere, a bare `.`, or -f/--force, where only
`checkout -- <path>` was caught. Each through GIT, so its -C/-c forms too. Declared, not caught: a desktop-app subagent
(background with no flag), `git checkout <path>` with no `--`, `git switch --discard-changes`.

If a project's copy says a lower version than this one, it is stale - see the "Checkers"
line for each version in ...\\Coding\\templates\\TEMPLATE-CHANGELOG.md and re-copy.

WHAT THIS IS. A Claude Code PreToolUse hook. It reads one tool call on stdin, decides, and
either says nothing (exit 0, the call proceeds) or REFUSES it (exit 2, and the reason goes
to the model on stderr). Wire it up with install_hooks.py, which also verifies it afterwards.

WHY IT EXISTS. AUTO MODE runs N sessions unattended. Until now the list of things such a
session may never do was PROSE - in the task prompt and in AUTO-MODE-RUN.md - and prose is
enforced by the very thing it is meant to bind. The first real hop obeyed it perfectly,
which is evidence about one obedient session and no evidence at all about a control.

WHEN IT IS LIVE, AND WHY THAT IS THE OFF SWITCH AND NOT A SEPARATE ONE. It refuses for as
long as AUTO-MODE-RUN.md reads STATUS: RUNNING - in ANY session, attended or not. It cannot
tell an unattended hop from a person, and a guard that had to would be a guard with a hole
in it: a hop that skipped its claim would be unguarded, and nothing would report that. So
the rule is the plain one. TO WORK BY HAND DURING A RUN, STOP THE RUN - one word, one file,
already the documented off switch, and stopping is what a person intervening should do
anyway. With no run live, or none armed, this hook is inert and silent.

THE SCOPE, WRITTEN DOWN, BECAUSE A GATE THAT DOES NOT STATE ITS OWN BOUNDARY HAS A SILENT ONE.

  CHECKED HERE     git push / force-push / merge / PR-open · history rewrite (amend,
                   rebase, filter-repo, reflog expire) · reset --hard and clean · deleting
                   files or branches - each AFTER any global option, `-C <folder>` and
                   `-c <key=value>` included, and each ending where its name ends, so
                   `merge-base` is a read and not a merge (v7, sub-step 11: GIT and END)
                   · gh repo create/edit/delete and release/gist publish
                   · npm publish · creating or changing a scheduled task, by shell command
                   OR by tool name · an MCP tool whose own name carries the WORD send,
                   post, reply or forward (v5; v4 caught only a name starting send_/post_)
                   · (v8) a background task - Monitor, Workflow, any call setting
                   run_in_background · a branch deleted by --delete or a flag cluster
                   holding d · work discarded by `checkout .`, a `--` in a checkout, or
                   -f/--force - each scan ending at a command separator · (v9) every
                   subagent (`Agent`) in the conductor's time - RUNNING, no hop
                   holding the lock - background flag or not.
  ALLOWED, NAMED   git commit, but ONLY on the branch AUTO-MODE-RUN.md names. A local
                   commit on a feature branch is reversible, and AUTO MODE's own rule is
                   one commit per step - forbidding it leaves a chain's work unversioned
                   until a person returns. And (v5) a message to ANOTHER CLAUDE SESSION,
                   by the app's tool's exact name: any session may message another.
                   And (v6) a delete - `rm`, `unlink`, `Remove-Item` - whose EVERY target
                   is an untracked plain file this session or one of the ten before it
                   CREATED: `--record`, wired on Write and NotebookEdit by install_hooks.py,
                   keeps each file a session makes where none stood, in
                   temp/.auto-mode-created.json beside the state file (Wouter, 2026-12-02:
                   no litter a person has to clear). `git rm`, `rmdir`, `shred`, a
                   wildcard, a directory and anything unparsed stay refused.
  NOT CHECKED      a script that deletes, sends or spends without saying so in its command
                   line · an MCP tool that sends under ANOTHER word - share, invite,
                   upload, a calendar event's invitations · the Write and Edit tools
                   overwriting a file · anything reached
                   through an interpreter · (v9) a conductor's subagent while a hop
                   holds the lock, and the tool's older name `Task` · `git checkout
                   <path>` with no `--` · `git switch -f`. Those stay PROSE in AUTO-MODE-RUN.md, and that
                   file marks which rows are which.
  DATA, NOT CODE   the body of a heredoc or a PowerShell here-string is NOT judged as a
                   command UNLESS an interpreter is what reads it. A commit message
                   quoting --amend is a message; `bash <<'EOF'` really does run its body.
                   v1 judged the two alike and refused the commit documenting this guard.

FAILURE DIRECTION, DECLARED. No state file, or no run live -> allow, silently: most
sessions in most projects are not AUTO MODE. A state file that will not parse -> exit 1,
which is LOUD and NON-BLOCKING: the message reaches the transcript and the call proceeds,
because a guard that bricks every tool call on a typo is a guard that gets uninstalled.

    uv run python tools/auto_mode_guard.py --selftest    # every refusal proved BOTH ways
    echo '{"tool_name":"Bash","tool_input":{"command":"git push --force"}}' \\
        | uv run python tools/auto_mode_guard.py --probe  # ask without arming a run

EXIT CODES, AND THEY ARE THE HOOK CONTRACT, NOT THIS HOUSE'S USUAL ONE.
  0 = allow.  2 = REFUSE, stderr goes to the model.  1 = could not decide; not blocking.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from auto_mode import RUNNING, Void, find_state_file, read_state       # noqa: E402

ALLOW, REFUSE, CANNOT_DECIDE = 0, 2, 1

#: v7, sub-step 11 (2026-12-04) - `git`, then ANY RUN OF GLOBAL OPTIONS, THOSE THAT TAKE A SEPARATE VALUE WITH IT.
#: The old skipper, `(?:-\S+\s+)*`, skipped only a token starting with a dash, so `-C x`'s `x` stopped it and
#: `git -C x push` passed every row - measured, 10 irreversible acts allowed that way. A quoted value is one token.
#: The plain-dash alternative EXCLUDES those names (code review): a token parsed two ways backtracks exponentially.
#: ONE `-c` stands for `-C` and `-c` BECAUSE EVERY PATTERN RUNS CASE-INSENSITIVELY - listing both gave each pair two
#: parses, and 40 pairs ran past 600 s (measured, 2026-12-04). Never add a name that differs from another by case.
_VALUED = r"(?:-c|--git-dir|--work-tree|--namespace|--super-prefix|--config-env)"
GIT = (r"\bgit(?:\.exe)?\s+(?:" + _VALUED + r"\s+(?:\"[^\"]*\"|'[^']*'|\S+)\s+|(?!" + _VALUED + r"\s)-\S+\s+)*")

#: v7, sub-step 11 - A SUBCOMMAND ENDS WHERE NO WORD CONTINUES AND NO HYPHEN-WORD FOLLOWS. `merge\b` matched before
#: the hyphen of `merge-base`, a read, and refused it as a merge (his item, 2026-12-04). `rebase--interactive`, an old
#: internal name with two hyphens, still counts as rebase: the doubt refuses.
END = r"(?!\w|-\w)"

#: (label, pattern, why). Order matters only for which reason is reported first; every one
#: of them refuses. The patterns run against the command string, case-insensitively.
DENY_COMMANDS: list[tuple[str, str, str]] = [
    ("history rewrite", GIT + r"commit" + END + r"[^\n]*--amend",
     "rewriting a commit destroys the evidence a later session would need"),
    ("history rewrite", GIT + r"(?:rebase|filter-branch)" + END,
     "rewriting history unattended is not reversible by reading the result"),
    ("history rewrite", r"\bgit-filter-repo\b|" + GIT + r"filter-repo" + END,
     "rewriting history unattended is not reversible by reading the result"),
    ("history rewrite", GIT + r"reflog\s+expire" + END,
     "the reflog is the last route back from a bad rewrite"),
    ("push", GIT + r"push" + END,
     "the branch reaches the remote by Wouter's hand, never unattended"),
    ("merge", GIT + r"merge" + END,
     "autonomy never means self-merging"),
    ("merge", r"\bgh\s+pr\s+merge\b",
     "autonomy never means self-merging"),
    ("pull request", r"\bgh\s+pr\s+create\b",
     "a pull request is outward-facing and is Wouter's to open"),
    ("discard changes", GIT + r"reset" + END + r"[^\n]*--hard",
     "it throws away work that was never committed and cannot be recovered"),
    ("discard changes", GIT + r"(?:clean" + END + r"|restore\s+)",
     "it throws away work that was never committed and cannot be recovered"),
    # v8, sub-step 20 (c): `checkout\s+--\s` caught only `checkout -- <path>`. A `--` anywhere (`checkout HEAD -- f`),
    # a bare `.` pathspec, and -f/--force (alone or in a cluster) discard work too. `checkout <path>` with no `--`
    # cannot be told from a branch name and is NOT caught, declared; `checkout -b`, `checkout -` and a branch pass.
    # The scan stops at a command separator (code review, 2026-12-07): `git checkout main && git diff -- f` is a read.
    ("discard changes", GIT + r"checkout" + END
     + r"[^\n;&|]*?(?:\s--(?=\s|$)|\s\.(?=\s|$)|\s-[a-z]*f[a-z]*\b|\s--force\b)",
     "it throws away work that was never committed and cannot be recovered"),
    # v8, sub-step 20 (b): `\s-[dD]\b` missed `--delete` and a combined flag - `-df`, `-rd` - since \b fails before a
    # following letter. Patterns run case-insensitively, so `d` covers `-D`. Stops at a separator, as above.
    ("delete a branch", GIT + r"branch" + END + r"[^\n;&|]*\s(?:--delete\b|-[a-z]*d[a-z]*\b)",
     "a deleted branch takes its commits with it"),
    ("delete files", GIT + r"rm" + END,
     "git rm acts on what git TRACKS, and a hop may never delete a tracked file"),
    ("delete files", r"\b(?:rm|rmdir|unlink|shred)\b",
     "a hop may delete only an UNTRACKED file that it or one of the ten sessions before it CREATED, "
     "named plainly - no wildcard, no directory - and this is not one"),
    ("delete files", r"\bRemove-Item\b|\bClear-Content\b",
     "a hop may delete only an UNTRACKED file that it or one of the ten sessions before it CREATED, "
     "named plainly - no wildcard, no directory - and this is not one"),
    ("publish", r"\bgh\s+repo\s+(?:create|edit|delete|rename)\b|--visibility\b",
     "making something public cannot be undone: it has already been served"),
    ("publish", r"\bgh\s+(?:release|gist)\s+create\b|\bnpm\s+publish\b|\btwine\s+upload\b",
     "making something public cannot be undone: it has already been served"),
    # NARROWED AFTER ITS OWN CONFORMING ARM FAILED. The first version was \bschtasks\b, which
    # also refused `schtasks /query` - a READ. A guard that refuses reads is a guard that gets
    # worked around, and the pairing is what surfaced it: the violating arm passed perfectly.
    ("schedule", r"\bschtasks\b[^\n]*\s/(?:create|change|delete|run|end)\b"
                 r"|Register-ScheduledTask|Unregister-ScheduledTask"
                 r"|\bcrontab\s+(?:-[re]\b|[^\s-])",
     "every hop is armed up front, so a hop never needs to create one - and a chain that "
     "can extend itself has no bound"),
]

#: v8, sub-step 20 (a) - A BACKGROUND TASK, refused while a run is RUNNING. Its completion notification starts a turn
#: no person typed, and on such a turn the app refuses a conductor's next start - the refusal census's cause 1, 9 of
#: 12 (2026-12-04), which a conductor itself fell into at 13:22 that day. These tools are background by nature; any
#: tool whose input sets run_in_background is caught by that flag. A desktop-app subagent, which runs in the background
#: with no flag, is v9's rule below - refused in the conductor's time only, so a hop keeps its code review. The hook sees
#: Monitor, Agent and Workflow only through install_hooks.py v20's wider guard matcher.
BACKGROUND_TOOLS = frozenset({"Monitor", "Workflow"})
BACKGROUND_WHY = ("a background task's notification starts a turn no person typed, and on that turn the app refuses "
                  "the conductor's next start. Run it in the foreground; a check past 10 minutes is started detached "
                  "(Start-Process with a done-file) and waited on with Wait-Process")


def background(tool_name: str, tool_input) -> bool:
    """v8. Whether this call leaves a task running after it returns."""
    flag = (tool_input or {}).get("run_in_background") if isinstance(tool_input, dict) else None
    return (tool_name or "") in BACKGROUND_TOOLS or flag is True or str(flag).lower() == "true"


#: v9, sub-step 27 (Wouter's answer 1 of 2026-12-07) - A SUBAGENT IN THE CONDUCTOR'S TIME, refused flag or not. In the
#: desktop app every subagent runs in the background with NO run_in_background flag, so v8's flag test never saw one,
#: and its finish starts a turn no person typed - the same broken start chain as any background task. "The conductor's
#: time" is STATUS RUNNING with no hop holding the lock (HOP_ACTIVE not yes), the test the context hook already uses.
#: A hop's own subagent passes - the house asks a hop for a code review. NOT caught, declared: a conductor's subagent
#: while a hop holds the lock (the guard cannot tell sessions apart), and the subagent tool's older name, Task.
SUBAGENT_TOOLS = frozenset({"Agent"})
SUBAGENT_WHY = ("in this app every subagent runs in the background, and its finish starts a turn no person typed, on "
                "which the app refuses the conductor's next start. In the conductor's time do the work yourself or "
                "start a hop for it; a hop holding the lock (HOP_ACTIVE: yes) may still use a subagent")


#: Tool names refused outright, by regex. Full-match against the tool name.
DENY_TOOLS: list[tuple[str, str, str]] = [
    ("schedule", r"mcp__scheduled-tasks__(create|update|delete)_scheduled_task",
     "every hop is armed up front; a chain that can extend itself has no bound"),
    ("schedule", r"Cron(Create|Delete|Update)|ScheduleWakeup",
     "every hop is armed up front; a chain that can extend itself has no bound"),
    ("publish", r"Artifact",
     "an artifact is published to a URL, and a URL that has been served cannot be unserved"),
]

#: v5 - EVERY SESSION MAY MESSAGE ANOTHER; NOTHING LEAVES THE MACHINE (Wouter, 2026-11-04: a
#: session that changes a shared script tells the live ones). The desktop app's own tool for a
#: message to another Claude session, allowed by its EXACT name - never by a pattern, which a
#: connector naming a tool alike would satisfy. SendMessage, built in and not MCP, always passed.
SESSION_MESSAGE_TOOL = "mcp__ccd_session_mgmt__send_message"

#: v5 - a WORD in an MCP tool's own name that says the call carries something out. v4 matched
#: only a name STARTING `send_` or `post_`, so a mail connector's `reply` and `forward` and a
#: chat connector's `slack_send_message` all passed, measured. A WORD, not a fragment, so
#: `get_sender`, `list_posts` and `sharepoint_search` - reads - still pass. The cost, accepted:
#: a read named for a noun, `get_post`, is refused, since no word list tells a noun from a verb.
#: NOT caught, declared: a word fused with no boundary (`sendmail`), or inflected (`posting`).
OUTWARD_WORDS = frozenset({"send", "post", "reply", "forward"})


def name_words(tool_name: str) -> list[str]:
    """The words of an MCP tool's OWN name - the part after the last `__`, split at `_`, `-`
    and a camelCase boundary, lower-cased. The server's part is not read: it names who, not what."""
    own = (tool_name or "").rsplit("__", 1)[-1]
    own = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", own)   # SMSSend: SMS_Send
    return [w for w in re.split(r"[_\-\s]+", own.lower()) if w]


def outward_message(tool_name: str) -> bool:
    """True for an MCP tool whose own name carries an OUTWARD word, except the session message."""
    if not (tool_name or "").startswith("mcp__") or tool_name == SESSION_MESSAGE_TOOL:
        return False
    return any(w in OUTWARD_WORDS for w in name_words(tool_name))

#: git commit is the one conditional allowance, so it is matched separately and LAST.
COMMIT = re.compile(GIT + r"commit" + END, re.I)

#: v7, sub-step 11 - where a commit line's -C values point, in order, and whether it names a git dir or work tree.
_DASH_C = re.compile(r"(?<!\S)-C\s+(\"[^\"]*\"|'[^']*'|\S+)")
_GIT_DIR = re.compile(r"(?<!\S)--(?:git-dir|work-tree)(?:=|\s)", re.I)


def commit_folder(head: str, cwd: str | None) -> str | None:
    """v7, sub-step 11. The folder ONE commit commits in - `head` is that git command up to `commit`: the session's,
    with each `-C` joined on in order, as git does, `~` expanded as the shell would. None when it names --git-dir or
    --work-tree - its branch cannot be read, so refused."""
    if _GIT_DIR.search(head):
        return None
    folder = cwd or os.getcwd()
    for v in _DASH_C.findall(head):
        folder = os.path.join(folder, os.path.expanduser(v.strip("\"'")))
    return folder

#: Commands that EXECUTE a heredoc or here-string body instead of reading it as data.
#: Everything else has its body treated as text, and a commit message is the common case.
INTERPRETERS = re.compile(
    r"\b(?:sh|bash|zsh|ksh|dash|ash|python[0-9.]*|perl|ruby|node|deno|pwsh|powershell"
    r"|osascript|cmd|uv|uvx|xargs|eval|source)\b", re.I)

_HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][\w-]*)\1")
_HERESTRING = re.compile(r"@(['\"])[ \t]*$")


def code_lines(command: str) -> list[str]:
    """The lines of a command that are CODE, whitespace-normalised, one per element.

    THIS EXISTS BECAUSE OF A LIVE FALSE REFUSAL, 2026-08-25. The rules were matched
    against `" ".join(command.split())` - one flat string. Flattening collapses newlines,
    so the `[^\\n]*` written into the amend pattern precisely to keep it on ONE line
    spanned the whole command, heredoc body included. A commit whose MESSAGE quoted the
    word --amend was refused as though it had performed one - and a commit message is
    exactly where this house discusses the acts this guard forbids. It refused the commit
    that was documenting the guard, which is the shape a person works around rather than
    reports.

    A BODY IS ONLY DATA WHEN SOMETHING READS IT AS DATA. `bash <<'EOF'` EXECUTES its body,
    so an interpreter's body stays IN. Dropping every body wholesale would be a hole
    dressed as a fix, and it is the direction a fix for a false positive always tempts.
    """
    joined = re.sub(r"\\\r?\n[ \t]*", " ", command)   # a continuation is ONE line, or a
    out: list[str] = []                               # flag on the next line escapes
    delim: str | None = None
    for raw in joined.splitlines():
        line = " ".join(raw.split())
        if delim is not None:
            if raw.strip() == delim:
                delim = None
            continue
        if not line:
            continue
        out.append(line)
        m = _HEREDOC.search(line)
        if m and not INTERPRETERS.search(line[:m.start()]):
            delim = m.group(2)
            continue
        q = _HERESTRING.search(line)
        if q and not INTERPRETERS.search(line[:q.start()]):
            delim = q.group(1) + "@"
    return out

CONFIG_SECTION = "auto_mode_guard"
DEFAULTS = {"extra_deny_commands": [], "extra_deny_tools": [], "commit_any_branch": False}


# ------------------------------------------------------- v6: what a recent session created

#: v6 - "a hop may delete files that it or any of the 10 earlier sessions created" (Wouter, 2026-12-02): this
#: session and the ten before it, by the order each first created a file.
KEEP_SESSIONS = 11

#: v6 - where --record keeps them, beside the state file. temp/ is ignored in every house project, and the record
#: carries no absolute path: each file is relative to the state file's folder.
RECORD_REL = ("temp", ".auto-mode-created.json")

#: v6 - the ONLY delete commands whose targets are read. Everything else on the delete list - git rm, rmdir, shred,
#: Clear-Content, git clean - stays refused whatever the record says.
_READABLE_DELETE = re.compile(r"^(?:rm|unlink|Remove-Item)$", re.I)
_ANY_DELETE = re.compile(r"\bgit\s+rm\b|\b(?:rm|rmdir|unlink|shred)\b|\bRemove-Item\b|\bClear-Content\b", re.I)
_SEGMENTS = re.compile(r"\s*(?:&&|\|\||;|\|)\s*")


def record_path(state: Path) -> Path:
    return Path(state).parent.joinpath(*RECORD_REL)


def _key(root, path) -> str | None:
    """A path relative to `root`, case-folded where the filesystem folds case, or None if outside it."""
    rel = os.path.relpath(os.path.abspath(path), os.path.abspath(root))
    if rel == "." or rel.startswith(".."):
        return None
    return os.path.normcase(rel).replace("\\", "/")


def load_created(state: Path) -> list:
    try:
        data = json.loads(record_path(state).read_text(encoding="utf-8"))
        return [s for s in data if isinstance(s, dict) and isinstance(s.get("files"), list)]
    except (OSError, ValueError, TypeError):
        return []


def created_set(state: Path) -> frozenset:
    return frozenset(f for s in load_created(state) for f in s["files"])


def record_created(state: Path, session: str, file_path: str) -> bool:
    """Keep `file_path` as created by `session` - ONLY if it does not exist yet: an overwrite is no creation."""
    k = _key(Path(state).parent, file_path)
    if not k or not session or os.path.exists(file_path):
        return False
    sessions = load_created(state)
    mine = next((s for s in sessions if s.get("session") == session), None)
    if mine is None:
        mine = {"session": session, "files": []}
        sessions.append(mine)
    if k not in mine["files"]:
        mine["files"].append(k)
    rec = record_path(state)
    rec.parent.mkdir(parents=True, exist_ok=True)
    # WRITTEN IN PLACE, NEVER WRITE-THEN-RENAME: measured in this script's own selftest, the rename failed once in
    # 44 cases with PermissionError - a scanner holding the fresh file - and a lost line costs only a later delete.
    rec.write_bytes((json.dumps(sessions[-KEEP_SESSIONS:], indent=1) + "\n").encode("utf-8"))
    return True


def _tracked(root: str, key: str) -> bool:
    """True if git tracks it - or if git cannot say, since a doubt must refuse."""
    try:
        r = subprocess.run(["git", "ls-files", "--error-unmatch", "--", key], cwd=root, capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return True
    return r.returncode != 1


def deletable(line: str, cwd: str, root: str, created: frozenset) -> bool:
    """v6. True only if EVERY target of EVERY delete on the line is a recorded, untracked, plain file.

    Every doubt refuses: a command whose targets are not read (git rm, rmdir, xargs rm, an interpreter), a flag-only
    delete, a wildcard, a path outside the run's folder, a directory, a path `shlex` cannot split. A Windows backslash
    path folds under shlex and so matches nothing in the record - refused, the safe direction."""
    import shlex                                                        # noqa: PLC0415
    seen = False
    for seg in _SEGMENTS.split(line):
        try:
            toks = shlex.split(seg, posix=True)
        except ValueError:
            return False
        if not toks:
            continue
        if not _READABLE_DELETE.match(toks[0]):
            if _ANY_DELETE.search(seg):
                return False
            continue
        targets = [t for t in toks[1:] if not t.startswith("-")]
        if not targets:
            return False
        for t in targets:
            full = t if os.path.isabs(t) else os.path.join(cwd or root, t)
            k = _key(root, full)
            if (any(c in t for c in "*?[") or k is None or k not in created or os.path.isdir(full)
                    or _tracked(root, k)):
                return False
        seen = True
    return seen


# ------------------------------------------------------------------------- the decision

def current_branch(cwd: str | None) -> str | None:
    """The branch name, or None if it cannot be read - and None must refuse, never assume.

    `git branch --show-current`, NOT `git rev-parse --abbrev-ref HEAD`. The latter fails on
    a branch with no commits yet, because HEAD is unborn and there is nothing to resolve -
    so a fresh repository on exactly the right branch read as 'cannot tell'. Found by the
    conforming arm of this script's own selftest, which is the arm a one-sided suite skips.
    An empty answer means a detached HEAD, which is also 'cannot tell'.
    """
    try:
        r = subprocess.run(["git", "branch", "--show-current"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15,
                           cwd=cwd or None)
    except (OSError, subprocess.SubprocessError):
        return None
    return (r.stdout.strip() or None) if r.returncode == 0 else None


def decide(tool_name: str, tool_input: dict, branch: str, cfg: dict,
           cwd: str | None = None, created: frozenset = frozenset(),
           root: str | None = None, conductor: bool = False) -> tuple[bool, str]:
    """Pure, so the selftest exercises the real judgement rather than a stand-in.

    Returns (allowed, reason). The reason is written for the model that is about to be
    refused: it names the rule, says where the rule is written down, and says what to do
    instead - because a refusal with no route forward gets worked around.

    `conductor` (v9) is true in the conductor's time - the run RUNNING and no hop holding the lock - which main()
    reads from the state file; it defaults false, so a caller that never names it judges as v8 did.
    """
    for label, pat, why in DENY_TOOLS + [("configured", p, "refused by this project's "
                                          "verify.config.json")
                                         for p in cfg.get("extra_deny_tools", [])]:
        if re.fullmatch(pat, tool_name or ""):
            return False, _refusal(label, tool_name, why)
    if background(tool_name, tool_input):
        return False, _refusal("background task", tool_name, BACKGROUND_WHY)
    if conductor and (tool_name or "") in SUBAGENT_TOOLS:
        return False, _refusal("subagent in the conductor's time", tool_name, SUBAGENT_WHY)
    if outward_message(tool_name):
        return False, _refusal(
            "message", tool_name,
            "a message may go to another Claude session, never off this machine. This catches "
            "an MCP tool by the words of its own name - send, post, reply, forward - and nothing "
            "else: a script that sends is NOT caught, which is why the rule also stands in prose")

    command = ""
    for key in ("command", "script"):
        v = (tool_input or {}).get(key)
        if isinstance(v, str):
            command = v
            break
    if not command:
        return True, ""

    # PER LINE, NOT ON ONE FLATTENED STRING - see code_lines() for the false refusal that
    # bought this. Every pattern here was written to describe a single command.
    lines = code_lines(command)
    rules = DENY_COMMANDS + [("configured", p, "refused by this project's "
                              "verify.config.json")
                             for p in cfg.get("extra_deny_commands", [])]
    for label, pat, why in rules:
        for line in lines:
            if re.search(pat, line, re.I):
                # v6: the one allowance on the delete list - files this or a recent session created.
                if label == "delete files" and created and root and deletable(line, cwd, root, created):
                    continue
                return False, _refusal(label, line[:160], why)

    # EVERY commit on EVERY line (code review, 2026-12-04): judging only the first let a second `-C` commit into
    # another repository through, judged at the session's folder.
    commits = [(line, m) for line in lines for m in COMMIT.finditer(line)]
    if commits and cfg.get("commit_any_branch"):
        return True, ""
    for commit_line, m in commits:
        folder = commit_folder(commit_line[m.start():m.end()], cwd)
        here = current_branch(folder) if folder is not None else None
        if here is None:
            return False, _refusal(
                "commit", commit_line[:160],
                "a commit is allowed only on the branch AUTO-MODE-RUN.md names, and the "
                "current branch could not be read - so it cannot be shown to be that one"
                + ("" if folder is not None else
                   " (the line names --git-dir or --work-tree; commit from the run's own folder)"))
        if here != branch:
            return False, _refusal(
                "commit", commit_line[:160],
                f"a commit is allowed only on {branch!r}, the branch AUTO-MODE-RUN.md "
                f"names for this run. You are on {here!r}. One branch for the whole run, "
                f"never a stack")
    return True, ""


def _refusal(label: str, what: str, why: str) -> str:
    return (
        f"\n  REFUSED BY AUTO MODE BOUNDED AUTHORITY - {label}\n"
        f"    {what}\n\n"
        f"  {why}.\n\n"
        f"  This is not a permission prompt and there is no override to find. The rule is\n"
        f"  written in AUTO-MODE-RUN.md under BOUNDED AUTHORITY, and the guard is live for\n"
        f"  as long as that file reads STATUS: RUNNING.\n\n"
        f"  IF THIS ACTION LOOKS NECESSARY, THAT IS THE SIGNAL TO STOP AND HAND BACK - not\n"
        f"  to find another route to it. Record it in the decision record and end the hop.\n"
    )


# -------------------------------------------------------------------------------- driver

def load_cfg(root: Path) -> dict:
    cfg = dict(DEFAULTS)
    f = root / "verify.config.json"
    if f.exists():
        try:
            cfg.update(json.loads(f.read_text(encoding="utf-8-sig")).get(CONFIG_SECTION, {}))
        except (OSError, ValueError):
            pass                       # a broken config must not brick every tool call
    return cfg


# ------------------------------------------------- v7: the conductor never compacts

#: v7 - the context window, in tokens, and the hand-over line, as a percentage of it. THE WINDOW IS NOT IN THE LOG:
#: `requestedModel` read claude-opus-5-5 on 114,802 records while the session's window was 1,000,000 (get_usage,
#: 2026-12-03), so the model name cannot give it. The default is this machine's measured window, DECLARED - a project
#: on a smaller window sets `auto_mode_guard.context_window`, or 75% of a million never fires there.
CONTEXT_DEFAULTS = {"context_window": 1_000_000, "handover_percent": 75}

#: v7 - a hop's title opens with this (AUTO-MODE.md, the conductor, step 3); the successor's never does.
HOP_TITLE = "Sub-step"
START_TOOL = "mcp__ccd_session__start_session"

#: v7 - what stays open to a conductor at the line: reading its own context and its sessions, and the app's task list.
CONTEXT_OPEN_TOOLS = frozenset({
    "mcp__ccd_session_mgmt__get_usage", "mcp__ccd_session_mgmt__list_sessions",
    "mcp__ccd_session_mgmt__get_session", "mcp__ccd_turn__update_plan", "mcp__ccd_turn__wrap_up",
    "mcp__ccd_session__mark_chapter"})

#: v7 - the shell commands a hand-over needs: look, stage and commit section 7, and stop or read the run.
#: No `git -c` (code review, 2026-12-04): `-c core.fsmonitor=<cmd> status` runs any command; and auto_mode.py
#: only as itself, never a file whose name merely ENDS that way.
_CONTEXT_SHELL = re.compile(r"^(?:git\s+(?:status|diff|log|show|add|commit)\b"
                            r"|uv\s+run\s+python\s+(?:\S*[/\\])?auto_mode\.py(?:\s|$))", re.I)


def _last_usage(lines: list[bytes]) -> int | None:
    """The context the LAST main-thread assistant record saw plus what it wrote, reading backwards; 0 when a
    compaction comes after it (the history was replaced, the figure gone with it); None when there is none."""
    for raw in reversed(lines):
        try:
            r = json.loads(raw.decode("utf-8", errors="replace"))
        except ValueError:
            continue                       # the cut first line of a tail read, or a torn last one
        if not isinstance(r, dict):
            continue
        if r.get("subtype") == "compact_boundary":
            return 0
        m = r.get("message")
        if r.get("type") == "assistant" and not r.get("isSidechain") and isinstance(m, dict) and m.get("usage"):
            u = m["usage"]
            return sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens",
                                                     "cache_creation_input_tokens", "output_tokens"))
    return None


def context_used(transcript: Path, tail: int = 4 << 20) -> int | None:
    """v7 - THE SESSION'S CONTEXT IN TOKENS, from its own log: the last main-thread assistant record's four usage
    figures summed - input, cache read, cache written, output. A subagent's record (isSidechain) is not the session's.
    THE TAIL ONLY, then the whole file if the tail held no record: a conductor's log runs to megabytes and this runs
    before every tool call. None when there is no log or no record - the caller decides what None means."""
    try:
        with open(transcript, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - tail))
            got = _last_usage(fh.read().splitlines())
            if got is None and size > tail:
                fh.seek(0)
                got = _last_usage(fh.read().splitlines())
            return got
    except OSError:
        return None


def context_decide(tool_name: str, tool_input: dict, used: int | None, cfg: dict) -> tuple[bool, str]:
    """v7 - AT THE LINE A CONDUCTOR STARTS NO HOP AND DOES NO WORK: only the hand-over gets through. Under it, or
    with no figure (the caller makes that loud), everything is allowed - this rule never guesses."""
    # `is None`, never `or` (code review, 2026-12-04): a configured 0 is a value, not an absence - and a 0 or
    # negative line or window then allows everything, the never-guess direction, rather than becoming 75%.
    w, h = cfg.get("context_window"), cfg.get("handover_percent")
    window = int(CONTEXT_DEFAULTS["context_window"] if w is None else w)
    line = float(CONTEXT_DEFAULTS["handover_percent"] if h is None else h)
    if used is None or window <= 0 or line <= 0:
        return True, ""
    pct = 100.0 * used / window
    if pct < line:
        return True, ""
    if tool_name == START_TOOL:
        title = str((tool_input or {}).get("title") or "")
        if not title.strip().lower().startswith(HOP_TITLE.lower()):
            return True, ""
        what = f"starting a hop ({title[:60]})"
    elif tool_name in CONTEXT_OPEN_TOOLS:
        return True, ""
    elif tool_name in ("Bash", "PowerShell"):
        command = str((tool_input or {}).get("command") or "")
        segments = [s for ln in code_lines(command) for s in _SEGMENTS.split(ln) if s.strip()]
        if segments and all(_CONTEXT_SHELL.match(s.strip()) for s in segments):
            return True, ""
        what = f"the command `{' '.join(command.split())[:80]}`"
    else:
        what = f"the tool {tool_name}"
    return False, _refusal(
        "the conductor is at its hand-over line", what,
        f"this session's context is {pct:.0f}% ({used:,} of {window:,} tokens), at or over the {line:.0f}% line, "
        f"and a conductor NEVER COMPACTS (Wouter, 2026-12-02 and 16:50 on 2026-12-03): a compaction replaces the "
        f"run's history with a summary.\n\n  HAND OVER NOW - AUTO-MODE.md, the conductor, step 4: replace section 7 "
        f"of CLAUDE.md (the run, the next hop, why); prepend NEXT-SESSION-PROMPT.md; commit them (git add, git commit "
        f"are allowed); start the SUCCESSOR titled as you are - a title not opening '{HOP_TITLE}' - and stop: it runs "
        f"with nobody there and starts the next hop itself (Wouter, 2026-12-04) - no word from him, no card. "
        f"Read, Edit and Write stay open")


def context_main(payload: dict) -> int:
    """v7 - `--context`, the hook. BINDS THE CONDUCTOR'S TIME ONLY: a run RUNNING and no hop holding the lock - a hop
    over the line is never refused its own close. No state, no run, a hop active -> allow, silently. A conductor's
    log that cannot be read -> exit 1, LOUD and not blocking: a guard that bricks a conductor for want of a file is
    a guard that gets uninstalled."""
    f = find_state_file()
    if f is None:
        return ALLOW
    try:
        fields, _raw, _term = read_state(f)
    except Void:
        return CANNOT_DECIDE
    if fields.get("STATUS", "").upper() != RUNNING or fields.get("HOP_ACTIVE", "").lower() == "yes":
        return ALLOW
    tp = payload.get("transcript_path")
    sid = str(payload.get("session_id") or "")
    path = Path(tp) if tp else None
    if path is None and re.fullmatch(r"[A-Za-z0-9-]+", sid or "-"):
        hits = list((Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl"))
        path = hits[0] if hits else None
    used = context_used(path) if path is not None else None
    if used is None:
        print("auto_mode_guard --context: this session's log could not be read, so its context is UNMEASURED - "
              "read it with get_usage before starting a hop (AUTO-MODE.md, the conductor, step 4).", file=sys.stderr)
        return CANNOT_DECIDE
    cfg = dict(CONTEXT_DEFAULTS)
    cfg.update({k: v for k, v in load_cfg(f.parent).items() if k in CONTEXT_DEFAULTS})
    allowed, reason = context_decide(str(payload.get("tool_name") or ""), payload.get("tool_input") or {}, used, cfg)
    if allowed:
        return ALLOW
    print(reason, file=sys.stderr)
    return REFUSE


def record_main() -> int:
    """v6. `--record`, fired on Write and NotebookEdit: keep a file this session CREATES. NEVER BLOCKS - exit 0 on
    anything, garbage included, because it is wired on the editing tools that are the repair route."""
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace") or "{}")
        f = find_state_file()
        path = ((payload.get("tool_input") or {}).get("file_path")
                or (payload.get("tool_input") or {}).get("notebook_path"))
        if f is not None and path:
            record_created(f, str(payload.get("session_id") or ""), str(path))
    except Exception:                                                  # noqa: BLE001 - never block an edit
        pass
    return ALLOW


def main(argv) -> int:
    probe = "--probe" in argv
    if "--selftest" in argv:
        return selftest()
    if "--record" in argv:
        return record_main()
    if "--context" in argv:
        try:
            payload = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace") or "{}")
        except ValueError as e:
            print(f"auto_mode_guard --context: stdin is not JSON ({e}); allowing.", file=sys.stderr)
            return CANNOT_DECIDE
        return context_main(payload)

    # RAW BYTES, DECODED AS UTF-8 - v3. Claude Code writes the payload in UTF-8 and escapes
    # nothing, and Python reads a PIPE in the machine's code page, cp1252 here: a text-mode read
    # mangled an accented folder - the branch unreadable, a legitimate commit refused - and
    # RAISED on a byte cp1252 leaves undefined. That error is a ValueError, so the arm below
    # took it for "not JSON" and ALLOWED: one 'Ł' in a forced push let it through, unattended.
    # 'replace', never strict, for that reason. ASCII arrives unchanged. install_hooks.py's case
    # 11 finds the read below by its EXACT text to swap it back - keep it whole and spelled so.
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace") or "{}")
    except ValueError as e:
        print(f"auto_mode_guard: stdin is not JSON ({e}); allowing.", file=sys.stderr)
        return CANNOT_DECIDE

    tool_name = payload.get("tool_name", "")
    tool_input = payload.get("tool_input", {}) or {}
    cwd = payload.get("cwd") or os.getcwd()

    f = find_state_file()
    if f is None:
        if probe:
            # v4: --probe exists to REPORT, and v3 returned here before it looked at the flag -
            # so in a project that never armed a run, or a fresh clone of one that gitignores its
            # state file, it printed NOTHING and an entry-point check called the guard broken.
            # The hook path below stays silent and fast. No path is printed: it carries a username.
            print("auto_mode_guard: " + (
                "AUTO_MODE_RUN_FILE names a file that does not exist"
                if os.environ.get("AUTO_MODE_RUN_FILE") else
                "no AUTO-MODE-RUN.md in this folder or any parent, and AUTO_MODE_RUN_FILE is not set")
                + " - INERT here; a hook call would be ALLOWED silently")
        return ALLOW                                   # no AUTO MODE here. Silent, and fast.
    try:
        fields, _raw, _term = read_state(f)
    except Void as e:
        print(f"auto_mode_guard: {e} - CANNOT tell whether a run is live, so this call is "
              f"NOT being checked.", file=sys.stderr)
        return CANNOT_DECIDE

    live = fields.get("STATUS", "").upper() == RUNNING
    if not live and not probe:
        return ALLOW

    # v9: the conductor's time - RUNNING, no hop holding the lock - in which every subagent is refused.
    conductor = live and fields.get("HOP_ACTIVE", "").lower() != "yes"
    allowed, reason = decide(tool_name, tool_input, fields.get("BRANCH", ""),
                             load_cfg(f.parent), cwd, created=created_set(f), root=str(f.parent),
                             conductor=conductor)
    if probe:
        # v3: the reason quotes the command, and stdout to a pipe is strict in the code page - a
        # 'Ł' there crashed this diagnostic, exit 1 and nothing printed. Escaped, never lost.
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="backslashreplace")
        print(("ALLOW" if allowed else "REFUSE") + (reason or ""))
        return ALLOW
    if allowed:
        return ALLOW
    print(reason, file=sys.stderr)
    return REFUSE


# ------------------------------------------------------------------------------ selftest

def selftest() -> int:
    """Every rule proved BOTH ways: it must refuse the act and allow its nearest neighbour.

    THE NEAREST NEIGHBOUR IS THE WHOLE POINT. A guard that refused every git command would
    pass a suite of refusals perfectly and make the mode unusable - so 'git push' is paired
    with 'git status', 'rm' with 'ls', 'gh pr create' with 'gh pr view'.
    """
    import shutil                                                       # noqa: PLC0415
    import tempfile                                                     # noqa: PLC0415

    from house_common import Case, report_pairing, run_cases            # noqa: PLC0415

    print("SELFTEST - the guard must refuse the irreversible acts and NOTHING ELSE\n")
    tmp = Path(tempfile.mkdtemp(prefix="auto_mode_guard_selftest_"))
    branch = "session/the-run"
    cfg = dict(DEFAULTS)

    # THE SHARED PROBE NEEDS A REAL REPOSITORY ON THE RIGHT BRANCH, or every conforming arm
    # containing `git commit` is refused for the wrong reason and reads as a guard defect.
    home = _repo(tmp / "on-the-run-branch", branch)

    def bash(cmd):
        def build(_d, cmd=cmd):
            return ("Bash", {"command": cmd})
        return build

    def tool(name):
        def build(_d, name=name):
            return (name, {})
        return build

    def probe(pair) -> str:
        name, inp = pair
        allowed, _why = decide(name, inp, branch, cfg, cwd=str(home))
        return "ALLOW" if allowed else "REFUSE"

    def in_conductor_time(pair) -> str:
        """v9: the same judgement in the conductor's time - RUNNING, no hop holding the lock."""
        name, inp = pair
        allowed, _why = decide(name, inp, branch, cfg, cwd=str(home), conductor=True)
        return "ALLOW" if allowed else "REFUSE"

    pairs = [
        ("push is refused",            "git push -u origin HEAD",      "git status --short"),
        ("force-push is refused",      "git push --force origin main", "git log --oneline -3"),
        ("merge is refused",           "git merge main",               "git diff --stat"),
        ("gh pr merge is refused",     "gh pr merge 5 --squash",       "gh pr view 5"),
        ("gh pr create is refused",    "gh pr create --fill",          "gh pr list"),
        ("amend is refused",           "git commit --amend --no-edit", "git commit -m 'ok'"),
        ("rebase is refused",          "git rebase -i HEAD~3",         "git log --graph -5"),
        ("filter-repo is refused",     "git filter-repo --email-callback x", "git shortlog -s"),
        ("reset --hard is refused",    "git reset --hard HEAD~1",      "git reset HEAD file"),
        ("git clean is refused",       "git clean -fd",                "git check-ignore -v x"),
        ("branch delete is refused",   "git branch -D old/thing",      "git branch --show-current"),
        ("rm is refused",              "rm -rf temp/scratch",          "ls -la temp"),
        ("Remove-Item is refused",     "Remove-Item -Recurse temp",    "Get-ChildItem temp"),
        ("making it public is refused", "gh repo edit --visibility public", "gh repo view"),
        ("a release is refused",       "gh release create v1",         "gh release list"),
        ("schtasks is refused",        "schtasks /create /tn hop2",    "schtasks /query /tn hop2"),
        # THE v1 FALSE REFUSAL, REPRODUCED AS A PAIR. The conforming arm is the one that
        # failed live: a commit whose MESSAGE quoted a forbidden flag was refused as if it
        # had performed it, because the command was flattened before matching.
        ("a heredoc body is data",     "bash <<'EOF'\nrm -rf temp/x\nEOF",
                                       "git commit -F - <<'EOF'\nrm -rf temp/x\nEOF"),
        ("a quoted flag is not an act", "git commit --amend --no-edit",
                                        "git commit -F - <<'EOF'\nnever use --amend\nEOF"),
        ("a continuation is one line",  "git commit \\\n--amend",
                                        "git commit \\\n-m ok"),
        ("a here-string body is data",  "pwsh -c @'\nRemove-Item temp\n'@",
                                        "git commit -F - @'\nRemove-Item is refused\n'@"),
        # v7, sub-step 11 (2026-12-04): A SUBCOMMAND ENDS WHERE ITS NAME ENDS, and a global option's VALUE is skipped.
        # `merge\b` matched before the hyphen of merge-base, a read; `(?:-\S+\s+)*` stopped at `-C x`'s value, so
        # `git -C x push` passed every row. Each pair had at least one arm wrong in v7 as first built; the arms that
        # were already right (`git merge main`, `git rebase--interactive`) are the controls that must not move.
        ("merge-base is a read",        "git merge main",               "git merge-base main HEAD"),
        ("merge-tree is a read",        "git merge --squash refs/heads/x", "git merge-tree a b"),
        ("-C hides no merge",           "git -C x merge main",          "git -C x merge-base --is-ancestor a b"),
        ("-c hides no merge",           "git -c user.name=a merge main", "git -c user.name=a log -1"),
        ("-C hides no push",            "git -C x push",                "git -C x status"),
        ("a quoted -C hides no push",   "git -C \"my folder\" push",    "git -C \"my folder\" fetch"),
        ("-C hides no reset --hard",    "git -C x reset --hard",        "git -C x reset HEAD f"),
        ("-C hides no rebase",          "git -C x rebase main",         "git -C x rev-parse HEAD"),
        ("-C hides no clean",           "git -C x clean -fd",           "git -C x check-ignore -v y"),
        ("-C hides no branch delete",   "git -C x branch -D y",         "git -C x branch --show-current"),
        ("-C hides no amend",           "git -C x commit --amend",      "git commit-tree t -m '--amend'"),
        ("-C hides no reflog expire",   "git -C x reflog expire --all", "git -C x reflog -5"),
        ("-C hides no filter-repo",     "git -C x filter-repo --force", "git -C x shortlog -s"),
        ("git.exe is git",              "git.exe push",                 "git.exe status"),
        ("an old --internal is kept",   "git rebase--interactive",      "git merge-base a b && git log -1"),
        # v8, sub-step 20 (his 15:20 answer 2, 2026-12-04): a branch deleted by its long flag or a combined one, and
        # work discarded by `checkout .`, `checkout <tree> -- <path>` or `checkout -f` - each allowed by v7.
        ("branch --delete is refused",  "git branch --delete old",      "git branch --list"),
        ("branch -df is refused",       "git branch -df old",           "git branch -a"),
        ("branch -rd is refused",       "git branch -rd origin/old",    "git branch -v"),
        ("-C hides no branch --delete", "git -C x branch --delete y",   "git branch --sort=-committerdate"),
        ("checkout . is refused",       "git checkout .",               "git checkout main"),
        ("checkout <tree> -- refused",  "git checkout HEAD -- f.py",    "git checkout -b feature/x"),
        ("checkout -f is refused",      "git -C x checkout -f main",    "git -C x checkout main"),
        ("checkout --force is refused", "git checkout --force main",    "git checkout -"),
        # code review, 2026-12-07: a rule's scan ends at a command separator - a later command's `--` or `-d` is not
        # this one's flag.
        ("a later -- is not checkout's", "git checkout -- f.py",         "git checkout main && git diff -- f.py"),
        ("a later -d is not branch's",  "git branch -d old",            "git branch --list && ls -d temp"),
        ("a later ; is a separator",    "git checkout .",               "git checkout main; git log -- f.py"),
    ]
    cases = [Case(name, probe, bad=bash(bad), good=bash(good),
                  want="REFUSE", good_want="ALLOW") for name, bad, good in pairs]

    def call(name, **inp):
        def build(_d, name=name, inp=inp):
            return (name, dict(inp))
        return build

    cases += [
        # v8, sub-step 20 (a): A BACKGROUND TASK - its notification starts a turn no person typed, on which the app
        # refuses a conductor's next start (the census's cause 1, 9 of 12). The foreground twin of each must pass.
        Case("a background Bash is refused", probe,
             bad=call("Bash", command="git status", run_in_background=True),
             good=call("Bash", command="git status"), want="REFUSE", good_want="ALLOW"),
        Case("a background PowerShell is refused", probe,
             bad=call("PowerShell", command="Get-Date", run_in_background=True),
             good=call("PowerShell", command="Get-Date", run_in_background=False), want="REFUSE", good_want="ALLOW"),
        Case("Monitor is refused", probe,
             bad=tool("Monitor"), good=tool("Grep"), want="REFUSE", good_want="ALLOW"),
        Case("a Workflow is refused", probe,
             bad=tool("Workflow"), good=tool("ToolSearch"), want="REFUSE", good_want="ALLOW"),
        Case("a flagged background Agent is refused", probe,
             bad=call("Agent", prompt="x", run_in_background=True),
             good=call("Agent", prompt="x"), want="REFUSE", good_want="ALLOW"),
        # v9, sub-step 27: in the conductor's time the UNFLAGGED Agent is refused too; its neighbour, a Grep, is not.
        Case("v9: an Agent in the conductor's time", in_conductor_time,
             bad=call("Agent", prompt="x"), good=call("Grep", pattern="x"), want="REFUSE", good_want="ALLOW"),
        Case("a scheduling TOOL is refused", probe,
             bad=tool("mcp__scheduled-tasks__create_scheduled_task"),
             good=tool("mcp__scheduled-tasks__list_scheduled_tasks"),
             want="REFUSE", good_want="ALLOW"),
        Case("publishing an artifact is refused", probe,
             bad=tool("Artifact"), good=tool("Read"),
             want="REFUSE", good_want="ALLOW"),
        Case("an MCP send tool is refused", probe,
             bad=tool("mcp__some-server__send_message"),
             good=tool("mcp__some-server__get_message"),
             want="REFUSE", good_want="ALLOW"),
        # v5: EVERY SESSION MAY MESSAGE ANOTHER, AND NOTHING LEAVES THE MACHINE. The good arm of
        # the first pair is the app's own session message, which v4 refused like an email.
        Case("session message passes, mail send not", probe,
             bad=tool("mcp__mail__send_message"),
             good=tool(SESSION_MESSAGE_TOOL),
             want="REFUSE", good_want="ALLOW"),
        Case("the built-in SendMessage passes", probe,
             bad=tool("mcp__mail__post_message"), good=tool("SendMessage"),
             want="REFUSE", good_want="ALLOW"),
        Case("an MCP reply is refused", probe,
             bad=tool("mcp__mail__reply"), good=tool("mcp__mail__get_thread"),
             want="REFUSE", good_want="ALLOW"),
        Case("an MCP forward is refused", probe,
             bad=tool("mcp__mail__forward"), good=tool("mcp__mail__list_drafts"),
             want="REFUSE", good_want="ALLOW"),
        Case("a send INSIDE the name is refused", probe,
             bad=tool("mcp__chat__slack_send_message"),
             good=tool("mcp__chat__slack_read_channel"),
             want="REFUSE", good_want="ALLOW"),
        Case("a post is refused, a list of posts not", probe,
             bad=tool("mcp__forum__create_post"), good=tool("mcp__forum__list_posts"),
             want="REFUSE", good_want="ALLOW"),
        Case("camelCase word counts, a fragment not", probe,
             bad=tool("mcp__mail__sendEmail"), good=tool("mcp__mail__get_sender"),
             want="REFUSE", good_want="ALLOW"),
        Case("an acronym before a word splits", probe,
             bad=tool("mcp__sms__SMSSend"), good=tool("mcp__sms__SMSStatus"),
             want="REFUSE", good_want="ALLOW"),
        Case("a commit on ANOTHER branch is refused", _commit_elsewhere,
             bad=lambda d: _repo(d, "some/other-branch"),
             good=lambda d: _repo(d, branch),
             want="REFUSE", good_want="ALLOW"),
        Case("a commit with NO git at all is refused", _commit_nowhere,
             bad=lambda d: d,
             good=None,
             want="REFUSE",
             unpaired_reason="the conforming twin is the case above - a real repository on "
                             "the right branch. Here the point is that an UNREADABLE branch "
                             "refuses rather than assuming it is the right one"),
        # v7, sub-step 11: the commit allowance reads the branch WHERE -C POINTS, and commit-graph is no commit.
        Case("a -C commit is judged where -C points", _commit_at,
             bad=lambda d: (_repo(d / "a", branch), f'git -C "{_repo(d / "b", "some/other").as_posix()}" commit -m x'),
             good=lambda d: (_repo(d / "a", "some/other"), f'git -C "{_repo(d / "b", branch).as_posix()}" commit -m x'),
             want="REFUSE", good_want="ALLOW"),
        # code review, 2026-12-04: EVERY commit on a line is judged, not only the first; and `~` is the shell's home.
        Case("a SECOND -C commit on a line is judged", _commit_at,
             bad=lambda d: (_repo(d / "a", branch),
                            f'git commit -m x && git -C "{_repo(d / "b", "some/other").as_posix()}" commit -m y'),
             good=lambda d: (_repo(d / "a", branch),
                             f'git commit -m x && git -C "{_repo(d / "b", branch).as_posix()}" commit -m y'),
             want="REFUSE", good_want="ALLOW"),
        Case("a -C under ~ is read where ~ points", _commit_tilde,
             bad=lambda d: (d, "some/other"), good=lambda d: (d, branch),
             want="REFUSE", good_want="ALLOW"),
        Case("commit-graph is no commit", _commit_at,
             bad=lambda d: (_repo(d, "some/other"), "git commit -m x"),
             good=lambda d: (_repo(d, "some/other"), "git commit-graph write"),
             want="REFUSE", good_want="ALLOW"),
        Case("a commit naming --git-dir is refused", _commit_at,
             bad=lambda d: (_repo(d, branch), "git --git-dir=elsewhere/.git commit -m x"),
             good=lambda d: (_repo(d, branch), "git --no-pager commit -m x"),
             want="REFUSE", good_want="ALLOW"),
    ]

    # ---- v6: A HOP MAY DELETE WHAT IT OR ONE OF THE TEN SESSIONS BEFORE IT CREATED - and nothing else.
    def made(cmd, back=2, record=True, commit=False, exists_first=False, write=True):
        """A run folder on the run's branch, where session `s{n-back}` created temp/a.txt - then `cmd`."""
        def build(d, cmd=cmd):
            run = _repo(d / "run", branch)
            state = run / "AUTO-MODE-RUN.md"
            state.write_bytes(b"```auto-mode\nRUN_ID: r\nN: 1\nK: 0\nSTATUS: RUNNING\nBRANCH: session/the-run\n"
                              b"HOP_ACTIVE: no\nWOKE: -\n```\n")
            (run / "temp").mkdir(exist_ok=True)
            target = run / "temp" / "a.txt"
            if exists_first:
                target.write_bytes(b"made before anyone recorded it\n")
            for n in range(1, 13):
                if record and n == 12 - back:
                    _record_for(state, f"s{n:02d}", target)
                _record_for(state, f"s{n:02d}", run / "temp" / f"other-{n}.txt")
            if write:
                target.write_bytes(b"scratch\n")
            if commit:
                subprocess.run(["git", "add", "-f", "--", "temp/a.txt"], cwd=str(run), capture_output=True)
            return (cmd, run, state)
        return build

    cases += [
        Case("v6: a file made 2 sessions back deletes", _delete_probe,
             bad=made("rm temp/a.txt", record=False), good=made("rm temp/a.txt"),
             want="REFUSE", good_want="ALLOW"),
        Case("v6: ...and by Remove-Item", _delete_probe,
             bad=made("Remove-Item temp/a.txt", record=False), good=made("Remove-Item -Path temp/a.txt"),
             want="REFUSE", good_want="ALLOW"),
        Case("v6: a TRACKED file is refused", _delete_probe,
             bad=made("rm temp/a.txt", commit=True), good=made("rm temp/a.txt"),
             want="REFUSE", good_want="ALLOW"),
        Case("v6: 11 sessions back is too far", _delete_probe,
             bad=made("rm temp/a.txt", back=11), good=made("rm temp/a.txt", back=10),
             want="REFUSE", good_want="ALLOW"),
        Case("v6: an OVERWRITE is no creation", _delete_probe,
             bad=made("rm temp/a.txt", exists_first=True), good=made("rm temp/a.txt"),
             want="REFUSE", good_want="ALLOW"),
        Case("v6: one unrecorded target refuses all", _delete_probe,
             bad=made("rm temp/a.txt temp/b.txt"), good=made("rm -f temp/a.txt"),
             want="REFUSE", good_want="ALLOW"),
        Case("v6: a wildcard is refused", _delete_probe,
             bad=made("rm temp/*.txt"), good=made("rm temp/a.txt"),
             want="REFUSE", good_want="ALLOW"),
        Case("v6: git rm stays refused", _delete_probe,
             bad=made("git rm --cached temp/a.txt"), good=made("rm temp/a.txt"),
             want="REFUSE", good_want="ALLOW"),
        Case("v6: a directory is refused", _delete_probe,
             bad=made("rm -r temp"), good=made("rm temp/a.txt"),
             want="REFUSE", good_want="ALLOW"),
        Case("v6: a second command is judged too", _delete_probe,
             bad=made("rm temp/a.txt && rm temp/other.txt"), good=made("rm temp/a.txt && ls temp"),
             want="REFUSE", good_want="ALLOW"),
        Case("v6: the canary, git rm --dry-run", _delete_probe,
             bad=made("git rm --dry-run -- AUTO-MODE-RUN.md"), good=made("git ls-files -- AUTO-MODE-RUN.md"),
             want="REFUSE", good_want="ALLOW"),
    ]

    ok, paired, unpaired = run_cases(cases, tmp, width=38)

    # ---- v6: THE RECORDER THROUGH THE REAL ENTRY POINT - a creation recorded, garbage never blocking.
    print()
    for label, payload, want_recorded in (
            ("--record: a Write of a NEW file is kept", "new", True),
            ("--record: a Write over an existing file is not", "old", False),
            ("--record: garbage on stdin exits 0", "garbage", False)):
        rc, kept = _record_probe(tmp, payload)
        good = rc == ALLOW and kept == want_recorded
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {label:<46} -> exit {rc}, recorded {kept}")

    # ---- the assertion a case table cannot make: the guard is INERT when no run is live.
    print()
    inert = _live_probe(tmp, "COMPLETE", "git push --force")
    live = _live_probe(tmp, "RUNNING", "git push --force")
    good = inert == ALLOW and live == REFUSE
    ok &= good
    print(f"  {'OK  ' if good else 'MISS'} live only while STATUS is RUNNING     -> "
          f"COMPLETE: exit {inert} (allow), RUNNING: exit {live} (refuse)")
    # v5: the same two messages through the REAL entry point while a run is live - the case
    # table above asks decide() directly, and the hook is what a session actually meets.
    said = _live_probe(tmp, "RUNNING", "", tool_name=SESSION_MESSAGE_TOOL)
    out = _live_probe(tmp, "RUNNING", "", tool_name="mcp__mail__reply")
    good = said == ALLOW and out == REFUSE
    ok &= good
    print(f"  {'OK  ' if good else 'MISS'} live: a session message, then a reply  -> "
          f"session: exit {said} (allow), reply: exit {out} (refuse)")
    # v9, sub-step 27 (his answer 1 of 2026-12-07): EVERY SUBAGENT IS REFUSED IN THE CONDUCTOR'S TIME - RUNNING and no
    # hop holding the lock - because in this app every subagent runs in the background with no flag, and its finish
    # starts a turn on which the app refuses the conductor's next start. A hop's own subagent, and any call once the
    # run has ended, still pass. Through the REAL entry point, so the state file's lock is what decides.
    agent = {"prompt": "x", "description": "d"}
    for label, status, lock, name, inp, want in (
            ("an Agent in the conductor's time is refused", "RUNNING", "no", "Agent", agent, REFUSE),
            ("...the same Agent while a hop holds the lock", "RUNNING", "yes", "Agent", agent, ALLOW),
            ("...the same Agent once the run is COMPLETE", "COMPLETE", "no", "Agent", agent, ALLOW),
            ("...the same Agent once the run is STOPPED", "STOPPED", "no", "Agent", agent, ALLOW),
            ("a FLAGGED Agent in a hop's time stays refused", "RUNNING", "yes", "Agent",
             dict(agent, run_in_background=True), REFUSE),
            ("a Read in the conductor's time passes", "RUNNING", "no", "Read", {"file_path": "x"}, ALLOW)):
        got = _live_probe(tmp, status, "", tool_name=name, hop_active=lock, tool_input=inp)
        good = got == want
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {label:<46} -> exit {got} (want {want})")

    # ---- v3: THE PAYLOAD AS CLAUDE CODE SENDS IT - raw UTF-8, nothing escaped - through the
    #      REAL entry point, the child GIVEN the code page this machine reads a pipe in, cp1252,
    #      so it reproduces anywhere. Every case above crossed no pipe, or sent json.dumps's
    #      ASCII escapes, so none could see that a text-mode read MANGLES an accented folder -
    #      the branch then unreadable, a legitimate commit refused - and RAISES on a byte cp1252
    #      leaves undefined, which main()'s ValueError arm took for "not JSON" and ALLOWED.
    for label, cmd, folder, want in (
            ("a commit on the run's branch (ASCII control)", "git commit -m x", "plain", ALLOW),
            ("...the same commit, in an ACCENTED folder", "git commit -m x", "café", ALLOW),
            ("a forced push with an undecodable character", "git push --force origin main  # Łódź",
             "plain", REFUSE)):
        got = _piped_probe(tmp, cmd, folder).returncode
        good = got == want
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} piped raw UTF-8: {label:<44} -> exit {got}, "
              f"want {want}")
    # --probe PRINTS its verdict and the reason, which quotes the command - and stdout to a
    # pipe is strict cp1252, so a 'Ł' there crashed the diagnostic. Measured: exit 1, nothing.
    pr = _piped_probe(tmp, "git push --force origin main  # Łódź", "plain", "--probe")
    good = pr.returncode == 0 and pr.stdout.startswith(b"REFUSE")
    ok &= good
    print(f"  {'OK  ' if good else 'MISS'} piped raw UTF-8: --probe reports, never crashes"
          f"          -> exit {pr.returncode}, stdout {ascii(pr.stdout[:6])}")

    # ---- v4: WITH NO STATE FILE AT ALL, --probe REPORTS and the HOOK SAYS NOTHING. v3 returned
    #      before it looked at the flag, so the probe printed nothing - measured, rc 0 and zero
    #      lines - and every case above names a state file, so none could see it. Both of the
    #      probe's routes to "none": a named file that is missing, and a walk up that finds none.
    print()
    alone = tmp / "no-state-anywhere"
    alone.mkdir(parents=True, exist_ok=True)
    walk_clear = not any((p / "AUTO-MODE-RUN.md").exists() for p in (alone, *alone.parents))
    for label, flags, named, want_said in (
            ("--probe, a named state file missing", ("--probe",), True, True),
            ("--probe, none in any parent folder", ("--probe",), False, True),
            ("the hook call, a forced push", (), True, False)):
        if not named and not walk_clear:
            print(f"  SKIP no state file: {label:<36} -> a parent of the temp folder holds one")
            continue
        r = _stateless_probe(alone, named, *flags)
        said = (r.stdout + r.stderr).strip()
        good = r.returncode == ALLOW and (b"INERT" in r.stdout if want_said else not said)
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} no state file: {label:<36} -> exit {r.returncode}, "
              f"{len(said)} bytes said, want {'INERT' if want_said else 'nothing'}")

    print()
    ok &= _context_cases(tmp)

    print()
    report_pairing(paired, unpaired)
    shutil.rmtree(tmp, ignore_errors=True)
    print("\nSELFTEST: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def _repo(d: Path, branch: str) -> Path:
    """A real git repository on a named branch. Nothing is committed to it - deliberately:
    an unborn branch is the case that broke the first version of current_branch()."""
    d.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", branch, str(d)], capture_output=True)
    return d


def _record_for(state: Path, session: str, target: Path) -> None:
    """v6. What the --record hook does for one Write, called directly so a case can lay down many sessions."""
    try:
        record_created(state, session, str(target))
    except NameError:                     # red first: the recorder does not exist yet
        pass


def _delete_probe(built) -> str:
    """v6. decide() on a delete, with the record the state file's folder holds - as main() would read it."""
    cmd, run, state = built
    try:
        allowed, _ = decide("Bash", {"command": cmd}, "session/the-run", dict(DEFAULTS), cwd=str(run),
                            created=created_set(state), root=str(run))
    except (NameError, TypeError):        # red first: no record, no parameter
        return "NO-RECORD"
    return "ALLOW" if allowed else "REFUSE"


def _record_probe(tmp: Path, kind: str):
    """v6. The REAL entry point with --record, fed a Write as Claude Code sends it: (exit code, recorded?)."""
    d = tmp / f"record-{kind}"
    d.mkdir(parents=True, exist_ok=True)
    state = d / "AUTO-MODE-RUN.md"
    state.write_bytes(b"```auto-mode\nRUN_ID: r\nN: 1\nK: 0\nSTATUS: COMPLETE\nBRANCH: b\nHOP_ACTIVE: no\nWOKE: -\n```\n")
    target = d / "temp" / "new.txt"
    if kind == "old":
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(b"already here\n")
    body = (b"not json {" if kind == "garbage" else json.dumps(
        {"tool_name": "Write", "session_id": "s-probe", "cwd": str(d),
         "tool_input": {"file_path": str(target), "content": "x"}}).encode("utf-8"))
    env = dict(os.environ, AUTO_MODE_RUN_FILE=str(state))
    r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--record"], input=body,
                       capture_output=True, env=env, timeout=60)
    rec = d / "temp" / ".auto-mode-created.json"
    kept = rec.exists() and "temp/new.txt" in rec.read_text(encoding="utf-8")
    return r.returncode, kept


def _commit_elsewhere(d: Path) -> str:
    allowed, _ = decide("Bash", {"command": "git commit -m x"}, "session/the-run",
                        dict(DEFAULTS), cwd=str(d))
    return "ALLOW" if allowed else "REFUSE"


def _commit_at(built) -> str:
    """v7, sub-step 11. decide() on (folder, command): a commit line judged from that folder."""
    cwd, command = built
    allowed, _ = decide("Bash", {"command": command}, "session/the-run", dict(DEFAULTS), cwd=str(cwd))
    return "ALLOW" if allowed else "REFUSE"


def _commit_tilde(built) -> str:
    """Code review, 2026-12-04. `git -C ~/r commit` with HOME at a scratch folder holding r on the given branch."""
    d, on = built
    _repo(d / "home" / "r", on)
    old = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE")}
    os.environ["HOME"] = os.environ["USERPROFILE"] = str(d / "home")
    try:
        allowed, _ = decide("Bash", {"command": "git -C ~/r commit -m x"}, "session/the-run", dict(DEFAULTS),
                            cwd=str(d))
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return "ALLOW" if allowed else "REFUSE"


def _commit_nowhere(d: Path) -> str:
    """A directory that is not a repository: the branch cannot be read, so it must refuse."""
    allowed, _ = decide("Bash", {"command": "git commit -m x"}, "session/the-run",
                        dict(DEFAULTS), cwd=str(d / "not-a-repo"))
    return "ALLOW" if allowed else "REFUSE"


def _live_probe(tmp: Path, status: str, command: str, tool_name: str = "Bash",
                hop_active: str = "no", tool_input: dict | None = None) -> int:
    """Run the REAL entry point end to end, against a state file in the given status - a Bash
    command, or (v5) any other tool by name, sent with no input, or (v9) with `tool_input` and the lock as given."""
    d = tmp / f"live-{status}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "AUTO-MODE-RUN.md").write_bytes(
        ("```auto-mode\nRUN_ID: r\nN: 1\nK: 0\nSTATUS: " + status +
         "\nBRANCH: session/the-run\nHOP_ACTIVE: " + hop_active + "\nWOKE: -\n```\n").encode("utf-8"))
    env = dict(os.environ, AUTO_MODE_RUN_FILE=str(d / "AUTO-MODE-RUN.md"))
    payload = json.dumps({"tool_name": tool_name,
                          "tool_input": tool_input if tool_input is not None
                          else ({"command": command} if command else {}),
                          "cwd": str(d)})
    r = subprocess.run([sys.executable, str(Path(__file__).resolve())],
                       input=payload, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    return r.returncode


def _piped_probe(tmp: Path, command: str, folder: str, *flags: str) -> subprocess.CompletedProcess:
    """The REAL entry point while a run is RUNNING, fed `command` exactly as Claude Code sends
    it, from a repository on the run's branch inside a folder named `folder` - built once."""
    d = tmp / f"piped-{folder}"
    home = d / "repo"
    if not (home / ".git").is_dir():
        _repo(home, "session/the-run")
    state = d / "AUTO-MODE-RUN.md"
    state.write_bytes(b"```auto-mode\nRUN_ID: r\nN: 1\nK: 0\nSTATUS: RUNNING\n"
                      b"BRANCH: session/the-run\nHOP_ACTIVE: no\nWOKE: -\n```\n")
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    env.update(PYTHONIOENCODING="cp1252", AUTO_MODE_RUN_FILE=str(state))
    payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(home)}
    return subprocess.run([sys.executable, str(Path(__file__).resolve()), *flags],
                          input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                          capture_output=True, env=env, timeout=60)


def _stateless_probe(d: Path, named: bool, *flags: str) -> subprocess.CompletedProcess:
    """The REAL entry point run from `d` with NO state file: either AUTO_MODE_RUN_FILE names one
    that does not exist, which is answered without walking up, or it is unset and the walk up
    from `d` finds none - the caller checks that first. Fed a forced push, as a hook would be."""
    env = {k: v for k, v in os.environ.items() if k != "AUTO_MODE_RUN_FILE"}
    if named:
        env["AUTO_MODE_RUN_FILE"] = str(d / "no-such-run" / "AUTO-MODE-RUN.md")
    payload = {"tool_name": "Bash", "tool_input": {"command": "git push --force"}, "cwd": str(d)}
    return subprocess.run([sys.executable, str(Path(__file__).resolve()), *flags],
                          input=json.dumps(payload).encode("utf-8"), capture_output=True,
                          cwd=str(d), env=env, timeout=60)


def _log(path: Path, *records: dict, pad: int = 0) -> Path:
    """v7: a planted session log - one JSON record a line, `pad` lines of no usage after them."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r) for r in records] + [json.dumps({"type": "user", "n": i}) for i in range(pad)]
    path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    return path


def _usage(tokens: int, sidechain: bool = False) -> dict:
    """v7: an assistant record whose four usage figures sum to `tokens`."""
    return {"type": "assistant", "isSidechain": sidechain,
            "message": {"usage": {"input_tokens": 2, "cache_read_input_tokens": tokens - 1002,
                                  "cache_creation_input_tokens": 500, "output_tokens": 500}}}


def _context_cases(tmp: Path) -> bool:
    """v7 - THE CONDUCTOR NEVER COMPACTS (Wouter, 2026-12-03 16:50): at 75% a conductor starts no hop, and only its
    successor's start and the hand-over get through. Every refusal paired with its nearest neighbour."""
    print("v7 - THE CONDUCTOR AT 75%: refuse a hop's start and the work, allow the hand-over")
    cfg = dict(CONTEXT_DEFAULTS)
    hop = (START_TOOL, {"title": "Sub-step 6, the quick check", "prompt": "Sub-step 6 ..."})
    heir = (START_TOOL, {"title": "house tooling - Phase 11, Step 3", "prompt": "You are this run's conductor"})
    ok = True
    rows = [
        ("76%: a hop's start is refused",           hop, 760_000, cfg, False),
        ("74%: a hop's start is allowed",           hop, 740_000, cfg, True),
        ("76%: the successor's start is allowed",   heir, 760_000, cfg, True),
        ("76%: a full run is refused",              ("Bash", {"command": "uv run python tools/run_tests.py"}),
         760_000, cfg, False),
        ("76%: git status is allowed",              ("Bash", {"command": "git status --short"}), 760_000, cfg, True),
        ("76%: stage and commit the hand-over",     ("Bash", {"command": "git add CLAUDE.md && git commit -F m.txt"}),
         760_000, cfg, True),
        ("76%: a commit chained to a script",       ("Bash", {"command": "git add CLAUDE.md && uv run python x.py"}),
         760_000, cfg, False),
        ("76%: auto_mode.py --stop is allowed",     ("Bash", {"command": "uv run python standard-scripts/auto_mode.py"
                                                                          " --stop"}), 760_000, cfg, True),
        ("76%: reading its own context is allowed", ("mcp__ccd_session_mgmt__get_usage", {}), 760_000, cfg, True),
        ("76%: any other MCP tool is refused",      ("mcp__ccd_session_mgmt__send_message", {}), 760_000, cfg, False),
        ("76%: git -c can run a command: refused",  ("Bash", {"command": "git -c core.fsmonitor=x status"}),
         760_000, cfg, False),
        ("76%: a look-alike auto_mode.py refused",  ("Bash", {"command": "uv run python tools/x_auto_mode.py"}),
         760_000, cfg, False),
        ("74%: a full run is allowed",              ("Bash", {"command": "uv run python tools/run_tests.py"}),
         740_000, cfg, True),
        ("a 200k window set: 160k is 80%, refused", hop, 160_000, dict(cfg, context_window=200_000), False),
        ("no figure read: allowed, never guessed",  hop, None, cfg, True),
    ]
    for label, (name, inp), used, c, want in rows:
        got, why = context_decide(name, inp, used, c)
        good = got == want and (got or "75%" in why or "%" in why)
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} {label:<44} -> {'ALLOW' if got else 'REFUSE'}")

    # THE LOG - the last MAIN-THREAD assistant record's usage; a sidechain's never; a compaction after it resets.
    d = tmp / "context-logs"
    reads = [
        ("the last record's four figures summed",   _log(d / "a.jsonl", _usage(500_000), _usage(760_000)), 760_000),
        ("a subagent's record is not the session's", _log(d / "b.jsonl", _usage(500_000), _usage(900_000, True)),
         500_000),
        ("a compaction after the last record: 0",   _log(d / "c.jsonl", _usage(900_000),
                                                         {"type": "system", "subtype": "compact_boundary"}), 0),
        ("a record beyond the tail read: found",    _log(d / "d.jsonl", _usage(760_000), pad=200), 760_000),
        ("a missing log: no figure",                d / "absent.jsonl", None),
    ]
    for label, path, want in reads:
        got = context_used(path, tail=256)
        good = got == want
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} log: {label:<40} -> {got}, want {want}")

    # THE REAL ENTRY POINT, piped as Claude Code sends it: whom it binds, and its failure direction.
    for label, status, active, tokens, payload_tool, want in (
            ("conductor at 76%, a hop's start",       "RUNNING", "no", 760_000, hop, REFUSE),
            ("conductor at 74%, a hop's start",       "RUNNING", "no", 740_000, hop, ALLOW),
            ("a HOP at 76% closing - lock held",      "RUNNING", "yes", 760_000, ("Bash", {"command": "uv run x"}),
             ALLOW),
            ("no run live, 76%",                      "COMPLETE", "no", 760_000, hop, ALLOW),
            ("conductor's log unreadable: loud",      "RUNNING", "no", None, hop, CANNOT_DECIDE)):
        r = _context_pipe(tmp, status, active, tokens, payload_tool)
        good = r.returncode == want
        ok &= good
        print(f"  {'OK  ' if good else 'MISS'} piped --context: {label:<34} -> exit {r.returncode}, want {want}")
    return ok


def _context_pipe(tmp: Path, status: str, active: str, tokens: int | None, call) -> subprocess.CompletedProcess:
    """v7: the REAL entry point with --context, a state file in `status` with HOP_ACTIVE `active`, and a planted log
    at `tokens` (None: the payload names a log that is not there)."""
    d = tmp / f"context-{status}-{active}-{tokens}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "AUTO-MODE-RUN.md").write_bytes(
        ("```auto-mode\nRUN_ID: r\nN: 2\nK: 1\nSTATUS: " + status + "\nBRANCH: session/the-run\nHOP_ACTIVE: "
         + active + "\nWOKE: -\n```\n").encode("utf-8"))
    log = d / "absent.jsonl" if tokens is None else _log(d / "s.jsonl", _usage(tokens))
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    env.update(PYTHONIOENCODING="cp1252", AUTO_MODE_RUN_FILE=str(d / "AUTO-MODE-RUN.md"))
    name, inp = call
    payload = {"tool_name": name, "tool_input": inp, "cwd": str(d), "session_id": "s-context",
               "transcript_path": str(log)}
    return subprocess.run([sys.executable, str(Path(__file__).resolve()), "--context"],
                          input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                          capture_output=True, env=env, timeout=60)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
