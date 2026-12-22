# skill-consolidation

Keep one canonical copy of every Hermes skill and make all profiles read it,
instead of copying skill folders between profiles. Also covers splitting a
skill that mixes unrelated jobs.

## Contents

- `SKILL.md` — the workflow (when to use, merge/split procedure, pitfalls, verification).
- `scripts/scan_skill_duplicates.py` — scans the base skills dir, the Hermes
  install tree and every profile for same-named copies, compares files by hash
  and mtime, and reports which copies hold newer content.

## Install

Copy (or symlink) this folder into a skills directory, e.g.
`~/.hermes/skills/skill-consolidation/`, then start a new Hermes session so the
skill loader picks it up.

## Scan duplicates

```bash
python3 scripts/scan_skill_duplicates.py            # report only
python3 scripts/scan_skill_duplicates.py --apply    # copy newer duplicate files into the canonical copy
```

Exit code 1 means duplicates or version drift were found; 0 means every skill
lives in one place.

The script assumes the default layout (`~/.hermes/skills`,
`~/.hermes/profiles/<name>/skills`, and the hermes-agent checkout under
`~/ShareDrive/Hermes/.hermes/hermes-agent/skills`); edit the constants at the
top for another machine.
