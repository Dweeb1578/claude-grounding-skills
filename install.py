#!/usr/bin/env python3
"""Install the SOTA grounding skills into the global Claude Code skills dir.

Links (Windows directory junction / POSIX symlink) each skill under ``skills/``
into ``~/.claude/skills/<name>`` so Claude Code picks them up in every project.
Falls back to copying if linking fails. Then installs each skill's Python deps
and the Playwright Chromium browser used by design-extractor.

Usage:
    python install.py                # link skills, install deps + chromium
    python install.py --copy         # copy instead of link
    python install.py --no-deps      # skip pip + playwright install
    python install.py --force        # replace an existing unrelated dir at target
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent
SRC_SKILLS = REPO / "skills"
DEST_SKILLS = Path.home() / ".claude" / "skills"
SKILLS = ["sota-scout", "design-extractor"]


def _is_our_link(target: Path, source: Path) -> bool:
    """True if ``target`` is a symlink/junction that resolves to ``source``."""
    try:
        return target.is_symlink() or target.resolve() == source.resolve()
    except OSError:
        return False


def _remove_existing(target: Path, source: Path, force: bool) -> bool:
    """Clear an existing target. Return True if it's safe to (re)create it.

    Removes our own previous link/copy; refuses to delete an unrelated real
    directory unless ``--force`` is given (protects against clobbering user data).
    """
    if not (target.exists() or target.is_symlink()):
        return True
    if target.is_symlink():
        target.unlink()
        return True
    if _is_our_link(target, source):
        try:
            target.rmdir()  # removes a junction link without touching source contents
        except OSError:
            shutil.rmtree(target)  # was a plain copy of ours
        return True
    if force:
        shutil.rmtree(target)
        return True
    print(f"  ! {target} exists and isn't managed by us - skipping (use --force to replace)")
    return False


def _link_or_copy(source: Path, target: Path, copy: bool) -> str:
    """Create a junction/symlink from target -> source, or copy on failure."""
    if copy:
        shutil.copytree(source, target)
        return "copied"
    try:
        if os.name == "nt":
            # Directory junction works without admin / Developer Mode.
            res = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(target), str(source)],
                capture_output=True,
                text=True,
            )
            if res.returncode != 0:
                raise OSError(res.stderr.strip() or "mklink failed")
        else:
            os.symlink(source, target, target_is_directory=True)
        return "linked"
    except OSError as exc:
        print(f"  ! link failed ({exc}); copying instead")
        shutil.copytree(source, target)
        return "copied"


def install_skills(copy: bool, force: bool) -> None:
    DEST_SKILLS.mkdir(parents=True, exist_ok=True)
    for name in SKILLS:
        source = SRC_SKILLS / name
        target = DEST_SKILLS / name
        if not source.is_dir():
            print(f"  x source missing: {source}")
            continue
        if not _remove_existing(target, source, force):
            continue
        how = _link_or_copy(source, target, copy)
        print(f"  + {name}: {how} -> {target}")


def install_deps() -> None:
    for name in SKILLS:
        req = SRC_SKILLS / name / "scripts" / "requirements.txt"
        if req.is_file():
            print(f"  pip install -r {req}")
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "-q", "-r", str(req)],
                check=False,
            )
    print("  playwright install chromium")
    subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=False)


def main() -> int:
    ap = argparse.ArgumentParser(description="Install SOTA grounding skills globally.")
    ap.add_argument("--copy", action="store_true", help="copy instead of link")
    ap.add_argument("--no-deps", action="store_true", help="skip pip + playwright install")
    ap.add_argument("--force", action="store_true", help="replace an existing unrelated dir at target")
    args = ap.parse_args()

    print(f"Installing skills from {SRC_SKILLS}")
    print(f"             into      {DEST_SKILLS}\n")
    install_skills(args.copy, args.force)
    if not args.no_deps:
        print("\nInstalling dependencies...")
        install_deps()
    print("\nDone. Start a new Claude Code session to pick up the skills.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
