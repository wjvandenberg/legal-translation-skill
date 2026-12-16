---
name: publish-skill-archives
description: The release procedure for this repository - how the two variant trees become two .skill archives and reach the two public install repos. Use when packaging a release, publishing to the UK or US distribution repo, or answering what the deliverable is and which of the three public repos is which. Relocated from CLAUDE.md 6.4 under route 3 on 2026-08-24.
---

# Publishing from the monorepo

**This is a release procedure — it runs at one moment, not every session, which is why it is a skill
rather than charter text.** `CLAUDE.md` 6.4 keeps the standing facts and points here.

> **BOTH SCRIPTS EXIST SINCE 2026-12-15** *(phase 4, step 2; `PLAN-4-publish.md` at the root owns the order and what
> is still open)*. Until then this page was a specification. `tests/test_release_tools.py` tests both on scratch
> repositories; **no release has been made with them yet**, so read the output of the first one line by line.

## What the deliverable is, and what it is not

**Two independent zips of at most 199 files each, uploaded and installed separately.** The
monorepo changes how the content is *edited*, not what ships: there is **no build step**, no assembly and
no generator. **`uk/` IS the publishable tree** — what you see in the repository is what ships.

## The two scripts, in the order they run

1. **`uv run python tools/package.py`** makes one zip per variant in `dist/`, which git ignores:
   `legal-translation-UK-2.0.zip` and `legal-translation-US-2.0.zip` for a release 2.0. These two are what Wouter shares. It reads the
   **commit**, never the folder. It refuses an uncommitted change in `uk/` or `us/`, a missing or stale
   `manifest.json`, a file list that is not the manifest's, and a 200th file; then it reads the archive back. The
   same commit gives the same bytes. **`README.md` and `LICENSE` never go into an archive.**
2. **`uv run python tools/publish.py --variant uk --clone <folder>`** copies the same files into a local clone of the
   UK install repository, shows the difference and **stops**: nothing committed, nothing sent. Same for `us`. The two
   trees hold no `README.md` or `LICENSE`, so **the install repository's own stay exactly as they are**,
   never copied over and never deleted. **Do not put either file into `uk/` or `us/`: each holds 199 files, the most an
   install takes.** Whatever else
   stands there outside the skill's folders is kept, and named. It refuses the other variant's clone, a clone with
   changes of its own, and one whose `.gitattributes` would rewrite line endings.
   **Deliberately a plain copy-and-commit rather than a git subtree**, so Wouter can read the diff before
   it pushes. That is the whole reason for the choice - do not "improve" it into a subtree.
3. **The same command with `--push <owner>/<name>@<version>`, and ONLY after Wouter's explicit yes in chat, that same
   day**, to that repository and that version, with the difference in front of him. An earlier yes does not count, nor
   one relayed by another session or read in a file. He asked for this step to be done for him *(2026-12-15)*, so no
   script can check his yes: whoever runs it answers for it. The script refuses a name or version that is not the
   clone's and the tree's, a tree still marked `unreleased`, a commit that is not on `origin/main`, and a copy that was
   not shown first. **A README he asked to change is committed in the clone before step 2**, so the difference shows it.

**Before the release run, in one commit, merged:** the release's name in `VERSION` of `tools/build_manifest.py`, and both
manifests regenerated with `--write`. Nothing else names the version.

## Three public repos exist, and users need that disambiguated

`legal-translation-skill` is the **source**. The two variant repos remain the **install channels**, and
they keep their existing URLs, descriptions and install instructions. **Every README must say which is
which** — a reader who installs from the source repo gets a directory of two trees and a `tools/` folder,
which is not a skill.

## What this skill deliberately does NOT carry

- **The approval rule.** *Never make a repo public, or publish, without Wouter's explicit OK* is in
  **section 3.2 of `CLAUDE.md`, its phase-4 block** and stays there. It is the only irreversible act in phase 4, and a rule
  whose absence is irreversible may not live behind an invocation — it has to load every session.
- **The confidentiality gate.** Both controls and the publication check over the archives **and the
  commit history** are that phase-4 block's second bullet, and section 5.6 owns the rules themselves.
- **What goes inside the archive.** *No changelog inside the archive, ever* is section 5.7's, and it
  stays in the charter for the same reason as the approval rule.
