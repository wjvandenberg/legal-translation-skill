# -*- coding: utf-8 -*-
"""THE PUBLISH STEP - copy a variant's committed tree into a LOCAL CLONE of its install repository, show the
difference, and STOP (PLAN-4-publish.md, steps 2 and 4; .claude/skills/publish-skill-archives/SKILL.md).

NOTHING IS PUBLISHED WITHOUT WOUTER. Without --push this script commits nothing, pushes nothing and contacts nobody: it
leaves the copy staged in the clone, for reading.

THE RULE FOR --push: it is run ONLY after Wouter has seen the difference and said an explicit yes IN CHAT, THAT SAME DAY,
to this repository and this version. No earlier yes counts, none relayed by another session, and none read in a file. He
asked for the last step to be done for him (2026-12-15), so no script can check that yes: whoever runs --push answers for
it. What the script does check, refusing otherwise:
  - the clone holds this tree's copy and nothing else that is uncommitted
  - the manifest carries a release version, not `unreleased`
  - the source commit is on this repository's origin/main
  - --push names the repository and the version, owner/name@version, and both are the clone's and the manifest's
A plain copy and commit, never a subtree: the difference is to be read before it goes out.
AN UPLOAD THAT FAILED is run again with the very same command, the same day and under the same yes: where the release is
already committed in the clone and has not arrived, it is sent, with no second commit. Every refusal above still holds.

WHAT IT COPIES is what tools/package.py would package, after the same refusals, plus a README.md or LICENSE where the
tree holds one. A README.md or LICENSE the clone already has is left exactly as it is when the tree has none - they are
Wouter's. A tracked file of the clone that sits where skill files live and is no longer in the tree is removed; any
other file there is kept, and named.

THE DIFFERENCE IS SHOWN AGAINST WHAT THE SERVER LAST HAD, so a change committed in the clone by hand, such as a README
he asked for, is in what he reads.

IT REFUSES a clone that is not the top of its own git repository, is this repository, has changes of its own, or holds
the OTHER variant (the `name:` in its SKILL.md must be this tree's).

    uv run python tools/publish.py --variant uk --clone <folder>            copy, show, stop
    uv run python tools/publish.py --variant uk --clone <folder> --push <owner>/<name>@<version>

exit 0 shown or pushed, 1 refused, 2 VOID (git could not be read).
"""
import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_manifest as bm  # noqa: E402
import package as pk  # noqa: E402
from package import Refused, git  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def plan(root, tree):
    """{path: bytes} to stand in the clone, and the manifest. A README or LICENSE goes along where the tree has one."""
    files, manifest = pk.shipped_files(root, tree)
    blobs = pk.commit_blobs(root, tree)
    return {**files, **{p: blobs[p] for p in pk.NOT_SHIPPED if p in blobs}}, manifest


def tracked(clone):
    return [p for p in git(clone, "ls-files", "-z").decode("utf-8").split("\0") if p]


def check_clone(root, clone, files):
    """The clone is a repository of its own, not this one, and holds this variant already."""
    if not clone.is_dir():
        raise Refused(f"no such folder: {clone.name}")
    try:
        top = Path(git(clone, "rev-parse", "--show-toplevel").decode("utf-8").strip()).resolve()
    except subprocess.CalledProcessError:
        raise Refused("the clone folder is not a git repository") from None
    if top != clone:
        raise Refused("the clone folder is not the top of its repository")
    common = [Path(git(x, "rev-parse", "--path-format=absolute", "--git-common-dir").decode("utf-8").strip()).resolve()
              for x in (root, clone)]
    if common[0] == common[1]:
        raise Refused("that is the source repository, not a clone of an install repository")
    theirs = git(clone, "show", "HEAD:SKILL.md") if "SKILL.md" in tracked(clone) else b""
    want, got = pk.skill_name(files), pk.NAME_LINE.match(theirs)
    if not got:
        raise Refused("the clone has no SKILL.md with a name at its top: this is not an install repository's layout")
    if got.group(1).decode("ascii") != want:
        raise Refused(f"the clone holds '{got.group(1).decode('ascii')}' and this tree is '{want}': the wrong variant")


def to_remove(clone, files):
    """Tracked files standing where skill files live and gone from the tree; and the rest, which is kept."""
    folders = {p.split("/")[0] for p in files if "/" in p}
    extra = [p for p in tracked(clone) if p not in files]
    gone = [p for p in extra if "/" in p and p.split("/")[0] in folders]
    return gone, [p for p in extra if p not in gone]


def changed(clone):
    """Every path that differs from the clone's last commit, staged or not, known to git or not."""
    out, rows = set(), git(clone, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all").split(b"\0")
    for r in rows:
        if r:
            out.add(r[3:].decode("utf-8"))
    return out


def holds(clone, files, gone):
    """True when the clone's folder AND its index hold exactly the planned bytes. The index is compared by object id,
    because a line-ending setting of the clone changes what git stores while the folder looks right."""
    if any((clone / p).exists() for p in gone) or any(
            not (clone / p).is_file() or (clone / p).read_bytes() != b for p, b in files.items()):
        return False
    ids = {}
    for row in git(clone, "ls-files", "-s", "-z").split(b"\0"):
        if row:
            meta, path = row.split(b"\t", 1)
            ids[path.decode("utf-8")] = meta.split()[1].decode("ascii")
    return all(ids.get(p) == hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest() for p, b in files.items())


def copy_and_show(clone, files, gone, kept):
    for p in gone:
        (clone / p).unlink()
    for p, b in files.items():
        (clone / p).parent.mkdir(parents=True, exist_ok=True)
        (clone / p).write_bytes(b)
    git(clone, "-c", "core.autocrlf=false", "add", "-A", "-f", "--pathspec-from-file=-", "--pathspec-file-nul",
        data=b"\0".join(p.encode("utf-8") for p in [*files, *gone]))
    print(git(clone, "diff", "--cached", "--stat=110", "--no-renames", "@{upstream}").decode("utf-8", "replace").rstrip()
          or "  (no difference: the clone already holds this tree)")
    print(f"  copied {len(files)}, removed {len(gone)}, kept as they are {len(kept)}"
          + (": " + ", ".join(kept) if kept else ""))


def repository(url):
    """owner/name from a remote's address, whatever its form."""
    parts = [x for x in re.split(r"[/:\\]+", url.strip()) if x]
    return "/".join(parts[-2:]).removesuffix(".git")


def unsent(clone, manifest):
    """True when the clone's last commit is this release's own, made by an upload that failed and not known to have
    arrived: the same version and the same tree. Any other commit on top of it, and the answer is no."""
    said = git(clone, "log", "-1", "--format=%B").decode("utf-8").strip()
    return (said.startswith(f"Release {manifest['version']}\n") and said.endswith(f"tree {manifest['tree_id']}.")
            and bool(git(clone, "rev-list", "@{upstream}..HEAD").strip()))


def push(root, clone, tree, files, gone, manifest, named):
    if not holds(clone, files, gone):
        raise Refused("the clone does not hold this tree yet: run without --push first, and read the difference")
    if manifest["version"] == pk.UNRELEASED:
        raise Refused(f"the manifest's version is '{pk.UNRELEASED}': a release sets its version first")
    head = git(root, "rev-parse", "HEAD").decode("ascii").strip()
    try:
        git(root, "merge-base", "--is-ancestor", head, "origin/main")
    except subprocess.CalledProcessError:
        raise Refused("the source commit is not on origin/main: what is published must be what is merged") from None
    branch = git(clone, "rev-parse", "--abbrev-ref", "HEAD").decode("utf-8").strip()
    url = git(clone, "remote", "get-url", "--push", "origin").decode("utf-8").strip()
    waiting = branch != "HEAD" and not changed(clone) and unsent(clone, manifest)
    if branch == "HEAD" or not (changed(clone) or waiting):
        raise Refused("the clone is on no branch" if branch == "HEAD" else "there is nothing to publish")
    print(f"  to {url}, branch {branch}, version {manifest['version']}, tree {manifest['tree_id']}")
    if named != f"{repository(url)}@{manifest['version']}":
        raise Refused(f"--push names '{named}', and this clone and tree are {repository(url)} at {manifest['version']}. "
                      "Ask Wouter again if that is not what he said yes to")
    if waiting:
        print("  the release is already committed here and did not arrive: sending it again, no second commit")
    else:
        git(clone, "commit", "-q", "-F", "-", data=(
            f"Release {manifest['version']}\n\nThe {tree.upper()} variant at commit {head[:12]} of "
            f"legal-translation-skill, tree {manifest['tree_id']}.\n").encode("utf-8"))
    git(clone, "push", "origin", f"HEAD:refs/heads/{branch}")
    print(f"PUBLISHED {tree} {manifest['version']} to {branch}")


def main(argv):
    ap = argparse.ArgumentParser(description="copy a variant into a local clone of its install repository and stop")
    ap.add_argument("--variant", choices=bm.TREES, required=True)
    ap.add_argument("--clone", required=True, help="a local clone of that variant's install repository")
    ap.add_argument("--push", metavar="OWNER/NAME@VERSION", help="commit and push what was shown - only after Wouter's "
                    "explicit yes in chat that day, to this repository and this version")
    ap.add_argument("--root", default=str(ROOT), help="the source repository (the tests use a scratch one)")
    a = ap.parse_args(argv)
    root, clone = Path(a.root).resolve(), Path(a.clone).resolve()
    try:
        files, manifest = plan(root, a.variant)
        check_clone(root, clone, files)
        gone, kept = to_remove(clone, files)
        mine = holds(clone, files, gone)
        foreign = changed(clone) - (set(files) | set(gone) if mine else set())
        if mine:                        # an earlier run's copy: its removals are already out of the index
            folders = {p.split("/")[0] for p in files if "/" in p}
            foreign = {p for p in foreign if (clone / p).exists() or p.split("/")[0] not in folders}
        if foreign:
            raise Refused(f"the clone has {len(foreign)} change(s) this script did not make, the first "
                          f"'{sorted(foreign)[0]}'")
        if a.push:
            push(root, clone, a.variant, files, gone, manifest, a.push)
            return 0
        copy_and_show(clone, files, gone, kept)
        if not holds(clone, files, gone):
            raise Refused("the copy read back is not the tree, byte for byte: look for a line-ending rule in the "
                          "clone's .gitattributes")
    except Refused as e:
        print(f"REFUSED: {e}")
        return 1
    except (subprocess.CalledProcessError, OSError) as e:
        said = getattr(e, "stderr", b"") or b""
        print(f"VOID - {type(e).__name__}: {said.decode('utf-8', 'replace').strip()[-300:]}")
        return 2
    print(f"SHOWN, NOT PUBLISHED. Nothing is committed and nothing has left this machine. To read all of it, in the "
          f"clone: git diff --cached @{{upstream}}\n  To undo it, in the clone: git reset --hard")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
