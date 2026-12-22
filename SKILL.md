---
name: skill-consolidation
description: Merge or split skill copies into one source of truth.
version: 0.1.0
author: Seong (HaYanJongSeong), Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [skills, consolidation, deduplication, external_dirs]
    related_skills: [hermes-agent-skill-authoring]
---

# Skill Consolidation

Keep one canonical copy per skill and make every profile read it, instead of
copying skill folders between profiles. Also covers the opposite case: when a
skill mixes unrelated jobs, split it into separate skills rather than growing
one file.

## When to Use

- The same skill exists in several places (profile dirs, install tree) and the
  copies have drifted.
- A skill change must reach several profiles (bots) without manual copying.
- A skill does two unrelated jobs and one half is slowing down the other.
- Don't use for: a single personal skill in one profile (edit it in place), or
  in-repo bundled skills (see `hermes-agent-skill-authoring`).

## Prefer One Source Over Copies

- Canonical home: `~/.hermes/skills/<category>/<name>/`. Profiles read it via
  `skills.external_dirs` in each profile's `config.yaml`:
  `external_dirs: [/home/<user>/.hermes/skills]`.
- Precedence is project > local > create_dir > external_dirs, so a leftover
  local copy with the same name shadows the canonical one. Delete or update the
  copy before trusting the shared version.
- External dirs are read-only. Skill creation still writes to the profile-local
  dir unless `skills.create_dir` redirects it.

## Merge Procedure

1. Inventory every copy: walk each skills root and group `SKILL.md` dirs by
   basename. `~/.hermes/tools/bin/scan_skill_duplicates.py` does this and reports
   per-file drift (newer-in-copy vs missing-in-base).
2. Pick the newest copy per file, not per folder: compare content hashes and
   mtimes file by file; a folder's mtime does not prove its `SKILL.md` is newer.
3. Merge newest-only content into the canonical copy and keep every line the
   canonical copy had that the copy lacks (union, not overwrite). Verify after:
   every non-blank line of both inputs is present in the result.
4. Delete the merged-away copies only after the union check passes.
5. Check for leftover conflict markers (`<<<<<<<`, `=======`, `>>>>>>>`) in every
   touched file before declaring done.
6. Re-run the scanner; expect `duplicate skill copies: 0`.

## Split Procedure

1. List the distinct jobs in the skill (each `When to Use` trigger that needs a
   different tool set or a different runtime).
2. Give each job its own skill with its own description, and move shared
   reference files into the skill that owns the concept.
3. In each new skill, reference the sibling by name in prose; do not duplicate
   the same block in both.

## Pitfalls

- A profile copy newer by mtime can still be a subset of the canonical one; a
  full-file diff decides, not the timestamp.
- `diff3 -m BASE COPY BASE` keeps both sides but can leave conflict markers when
  a hunk overlaps; always resolve and then grep for markers.
- Merging a skill also merges its scripts and assets. Compare binary files by
  hash, never by mtime.
- The install tree (`$HERMES_INSTALL_DIR/skills`) is tracked by git: deleting
  duplicates there needs a commit (or `git checkout` to undo).

## Verification

- [ ] `scan_skill_duplicates.py` reports 0 duplicates with 0 drift
- [ ] Every merged file contains all non-blank lines from each input
- [ ] No conflict markers remain (`grep -rlE '^(<<<<<<< |>>>>>>> )'` is empty)
- [ ] Each profile still lists the skill as loaded (`hermes -p <profile> skills list`)
