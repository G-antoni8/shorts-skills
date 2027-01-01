"""Copies the skills in this repository to Claude's skills folder.

Usage: python install.py                installs only download-video
       python install.py --optional     also installs analyze-channel and find-source
       python install.py --update       replaces the ones already installed (combine with --optional if needed)
"""
import argparse
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description="Installs the skills in Claude Code.")
    p.add_argument("--optional", action="store_true", help="also install the optional part")
    p.add_argument("--update", action="store_true", help="replace skills that are already installed")
    p.add_argument("--target", default="~/.claude/skills", help="skills folder (default: ~/.claude/skills)")
    a = p.parse_args()
    target = Path(a.target).expanduser()
    target.mkdir(parents=True, exist_ok=True)
    skipped = 0
    for group in ["skills"] + (["optional"] if a.optional else []):
        for source in sorted(x for x in (HERE / group).iterdir() if (x / "SKILL.md").exists()):
            dest = target / source.name
            if dest.exists() and not a.update:
                print(f"ALREADY EXISTS  {dest}  (use --update to replace it)")
                skipped += 1
                continue
            shutil.copytree(source, dest, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
            print(f"OK              {dest}")
    print("Close and reopen Claude so it can see the skills.")
    sys.exit(1 if skipped else 0)


if __name__ == "__main__":
    main()
