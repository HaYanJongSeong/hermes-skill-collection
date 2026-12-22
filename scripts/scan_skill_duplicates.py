#!/usr/bin/env python3
"""Scan every skill location for duplicate copies and version drift.

Run after `hermes update` or any bulk skill change:

    python3 ~/.hermes/tools/bin/scan_skill_duplicates.py            # report only
    python3 ~/.hermes/tools/bin/scan_skill_duplicates.py --apply    # sync older duplicates to the newest

Locations: the base skills dir (the shared original) and the Hermes install tree.
Profile dirs are only reported when they still hold a copy of a base skill
(profiles normally share base via skills.external_dirs and keep only their own).
Exit code 1 means duplicates or drift were found.
"""
import argparse
import hashlib
import os
import shutil
import sys

HOME = os.path.expanduser("~")
BASE = os.environ.get("SKILLS_BASE", f"{HOME}/.hermes/skills")
INSTALL = os.environ.get("SKILLS_INSTALL", f"{HOME}/ShareDrive/Hermes/.hermes/hermes-agent/skills")
PROFILES_ROOT = os.environ.get("SKILLS_PROFILES", f"{HOME}/.hermes/profiles")


def skill_dirs(root):
    out = {}
    if not os.path.isdir(root):
        return out
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith((".", "__pycache__"))]
        if "SKILL.md" in filenames:
            out[os.path.basename(dirpath)] = dirpath
    return out


def tree_files(d):
    """rel path -> (md5, mtime) for a skill directory."""
    out = {}
    for dirpath, dirnames, filenames in os.walk(d):
        dirnames[:] = [x for x in dirnames if not x.startswith((".", "__pycache__"))]
        for f in filenames:
            fp = os.path.join(dirpath, f)
            rel = os.path.relpath(fp, d)
            with open(fp, "rb") as fh:
                out[rel] = (hashlib.md5(fh.read()).hexdigest(), os.path.getmtime(fp))
    return out


def has_lines_missing_from(copy_path, base_path):
    """True when the copy has non-blank lines the base lacks (content, not mtime)."""
    try:
        c = [l for l in open(copy_path, encoding="utf-8", errors="replace").read().splitlines() if l.strip()]
        bset = set(open(base_path, encoding="utf-8", errors="replace").read().splitlines())
    except OSError:
        return False
    return any(l not in bset for l in c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="copy files that are newer in a duplicate over the base copy")
    ap.add_argument("--prune-install", action="store_true", help="delete duplicates from the Hermes install tree (base is canonical)")
    args = ap.parse_args()

    base = skill_dirs(BASE)
    others = {"install": skill_dirs(INSTALL)}
    for p in sorted(os.listdir(PROFILES_ROOT)) if os.path.isdir(PROFILES_ROOT) else []:
        others[p] = skill_dirs(os.path.join(PROFILES_ROOT, p, "skills"))

    dup_count = 0
    drift = []
    for label, found in others.items():
        for name, d in sorted(found.items()):
            if name not in base:
                continue
            dup_count += 1
            b = tree_files(base[name])
            o = tree_files(d)
            newer = [rel for rel, (h, mt) in o.items() if rel in b and h != b[rel][0] and has_lines_missing_from(os.path.join(d, rel), os.path.join(base[name], rel))]
            stale = [rel for rel, (h, mt) in o.items() if rel in b and h != b[rel][0] and has_lines_missing_from(os.path.join(base[name], rel), os.path.join(d, rel))]
            only = [rel for rel in o if rel not in b]
            if newer or only or stale:
                drift.append((label, name, newer, only))
                print(f"DRIFT {label}:{name} newer={len(newer)} only={len(only)} stale={len(stale)}")
                for rel in newer[:5]:
                    print(f"   newer  {rel}")
                for rel in only[:5]:
                    print(f"   only   {rel}")
                for rel in stale[:5]:
                    print(f"   stale  {rel} (base is newer)")
                if args.apply:
                    for rel in newer + only:
                        src = os.path.join(d, rel)
                        dst = os.path.join(base[name], rel)
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        shutil.copy2(src, dst)
                    print(f"   applied -> {base[name]}")

    if args.prune_install:
        removed = 0
        for name, d in sorted(others.get("install", {}).items()):
            if name in base:
                shutil.rmtree(d)
                removed += 1
        for dirpath, dirnames, filenames in os.walk(INSTALL, topdown=False):
            if dirpath != INSTALL and not os.listdir(dirpath):
                os.rmdir(dirpath)
        print(f"pruned from install tree: {removed}")

    print(f"duplicate skill copies: {dup_count} | with drift: {len(drift)}")
    if dup_count == 0:
        print("clean: every skill lives in one place")
    return 1 if dup_count or drift else 0


if __name__ == "__main__":
    sys.exit(main())
