# -*- coding: utf-8 -*-
"""THE PACKAGE - one zip per variant, to share and to install, from the COMMITTED tree (PLAN-4-publish.md, step 2; the release
procedure is .claude/skills/publish-skill-archives/SKILL.md).

What goes in is exactly what the tree's own manifest.json lists, plus the manifest - never the
folder on disk, where an ignored or a half-edited file can sit. README.md and LICENSE are not part of a skill: a tree
that holds one, at its root, is packaged without it, and a manifest that lists one is refused, since the installed copy
would then fail its own install check.

IT REFUSES, writing nothing, when:
  - uk/ or us/ has a change that is not committed, or a file git does not know
  - the tree has no manifest.json, or the manifest is not the one tools/build_manifest.py makes of the same commit
  - the file list is not the manifest's, or the package would hold more than 199 files (an install takes fewer than 200)
  - a file is anything but an ordinary file (a symbolic link, a submodule)
After writing, the archive is read back and every name and every byte compared with the commit.

THE SAME COMMIT GIVES THE SAME BYTES: names sorted, one fixed date, one fixed system mark and permission. The one
thing outside its control is the zlib library that compresses; on another machine compare the contents, which the
manifest fixes, and not the archive's own fingerprint.

The top folder in the archive is the skill's `name` in SKILL.md, as the published archives have it. The file is named
for the variant and the version, legal-translation-UK-2.0.zip for a release 2.0; the version is read from the manifest,
which has it from VERSION in tools/build_manifest.py, the one place it is set. An `unreleased` package carries eight
characters of its tree id as well, so that two test packages cannot be mistaken for each other.

    uv run python tools/package.py                          both variants, into dist/ (ignored by git)
    uv run python tools/package.py --variant uk --out DIR

exit 0 written, 1 refused, 2 VOID (git could not be read).
"""
import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_manifest as bm  # noqa: E402
from size_budget import LIMIT  # noqa: E402  the one place the number stands

ROOT = Path(__file__).resolve().parent.parent
NOT_SHIPPED = ("README.md", "LICENSE")
UNRELEASED = "unreleased"      # the plain word: build_manifest.VERSION becomes the release's own when one is made
NAME_LINE = re.compile(rb"\A---\r?\n(?:.*\r?\n)*?name:[ \t]*([A-Za-z0-9._-]+)[ \t]*\r?\n")


class Refused(Exception):
    """The tree is not fit to ship; the message says why and what to do."""


def git(root, *args, data=None):
    return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=root, input=data, capture_output=True,
                          check=True).stdout


def commit_blobs(root, tree, ref="HEAD"):
    """{tree-relative path: bytes} of every file of a tree in a commit. One git process reads them all."""
    paths, oids = [], []
    for row in git(root, "ls-tree", "-r", "-z", ref, "--", tree + "/").split(b"\0"):
        if not row:
            continue
        meta, path = row.split(b"\t", 1)
        mode, kind, oid = meta.decode("ascii").split()
        rel = path.decode("utf-8")[len(tree) + 1:]
        if kind != "blob" or mode not in ("100644", "100755"):
            raise Refused(f"{tree}/{rel} is not an ordinary file (mode {mode}): it cannot be shipped")
        paths.append(rel)
        oids.append(oid)
    if not paths:
        raise Refused(f"{tree}/ holds no file at {ref}")
    stream = io.BytesIO(git(root, "cat-file", "--batch", data=("\n".join(oids) + "\n").encode("ascii")))
    out = {}
    for rel, oid in zip(paths, oids):
        head = stream.readline().split()
        if len(head) != 3 or head[0].decode("ascii") != oid:
            raise Refused(f"{tree}/{rel} could not be read from the commit")
        out[rel] = stream.read(int(head[2]))
        stream.read(1)
    return out


def shipped_files(root, tree):
    """Every check, then {path: bytes} of what ships, the manifest included, and the manifest as read."""
    dirty = [x for x in git(root, "status", "--porcelain", "-z", "--untracked-files=all", "--", tree + "/")
             .decode("utf-8").split("\0") if x]
    if dirty:
        raise Refused(f"{tree}/ is not clean: {len(dirty)} change(s) not committed, the first '{dirty[0]}'. Commit or "
                      "remove them; only a commit is packaged")
    files = {p: b for p, b in commit_blobs(root, tree).items() if p not in NOT_SHIPPED}
    raw = files.get(bm.NAME)
    if raw is None:
        raise Refused(f"{tree}/{bm.NAME} is missing: run tools/build_manifest.py --write and commit it")
    try:
        manifest = json.loads(raw.decode("utf-8"))
        listed, version = set(manifest["entries"]), manifest["version"]
    except (ValueError, KeyError, TypeError):
        raise Refused(f"{tree}/{bm.NAME} cannot be read as a manifest") from None
    others = {p: b for p, b in files.items() if p != bm.NAME}
    if listed != set(others):
        odd = sorted(listed ^ set(others))
        raise Refused(f"{tree}/{bm.NAME} and the tree do not list the same files: {len(odd)} differ, the first "
                      f"'{odd[0]}'")
    if raw != bm.build(tree, others, version=version):
        raise Refused(f"{tree}/{bm.NAME} is stale: run tools/build_manifest.py --write and commit it")
    return files, manifest


def skill_name(files):
    m = NAME_LINE.match(files.get("SKILL.md", b""))
    if not m:
        raise Refused("SKILL.md has no `name:` in its front matter")
    return m.group(1).decode("ascii")


def file_name(tree, manifest):
    """legal-translation-UK-2.0.zip; an unreleased package also carries its tree id."""
    test = f"-{manifest['tree_id'][:8]}" if manifest["version"] == UNRELEASED else ""
    return f"{manifest['skill']}-{tree.upper()}-{manifest['version']}{test}.zip"


def archive(files, top):
    """The zip's bytes: the same files give the same bytes."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel in sorted(files):
            info = zipfile.ZipInfo(f"{top}/{rel}", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, files[rel])
    return buf.getvalue()


def check_archive(data, files, top):
    """Read an archive back: the same names, once each, and the same bytes. Raises Refused on any difference."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        if sorted(names) != sorted(f"{top}/{r}" for r in files) or z.testzip() is not None:
            raise Refused("the archive read back does not hold the files it was given")
        wrong = [r for r in files if z.read(f"{top}/{r}") != files[r]]
    if len(names) > LIMIT:
        raise Refused(f"the archive holds {len(names)} files and the limit is {LIMIT}: an install takes fewer than 200")
    if wrong:
        raise Refused(f"the archive read back differs in {len(wrong)} file(s), the first '{wrong[0]}'")
    return len(names)


def main(argv):
    ap = argparse.ArgumentParser(description="make one zip per variant from the committed tree")
    ap.add_argument("--variant", choices=("uk", "us", "both"), default="both")
    ap.add_argument("--out", default=None, help="the folder to write into (default: dist/ in the repository)")
    ap.add_argument("--root", default=str(ROOT), help="the repository to read (the tests use a scratch one)")
    a = ap.parse_args(argv)
    root, out = Path(a.root).resolve(), Path(a.out) if a.out else Path(a.root).resolve() / "dist"
    ready = []
    try:
        head = git(root, "rev-parse", "HEAD").decode("ascii").strip()
        for tree in bm.TREES if a.variant == "both" else (a.variant,):
            files, manifest = shipped_files(root, tree)
            top = skill_name(files)
            data = archive(files, top)
            n = check_archive(data, files, top)
            ready.append((out / file_name(tree, manifest), data, tree, n, manifest))
    except Refused as e:
        print(f"REFUSED - nothing written: {e}")
        return 1
    except (subprocess.CalledProcessError, OSError) as e:
        print(f"VOID - the repository could not be read: {type(e).__name__}")
        return 2
    out.mkdir(parents=True, exist_ok=True)
    for path, data, tree, n, manifest in ready:          # every variant passed before either is written
        path.write_bytes(data)
        if path.read_bytes() != data:
            print(f"REFUSED - {path.name} did not arrive whole on disk")
            return 1
        print(f"  WROTE {path.name}: {n} files, {len(data):,} bytes, commit {head[:8]}, tree {manifest['tree_id']}")
        print(f"        sha256 {hashlib.sha256(data).hexdigest()}")
        if manifest["version"] == UNRELEASED:
            print(f"        version '{UNRELEASED}': for testing; a release sets its version first")
    print(f"PACKAGE: {len(ready)} archive(s), each read back and equal to its manifest")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
