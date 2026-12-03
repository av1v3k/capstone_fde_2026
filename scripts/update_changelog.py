"""Add commits that are not yet listed to changelog.md, newest first.

Run by .github/workflows/changelog.yml when the develop branch changes. Merge commits and the
changelog's own commits are skipped. Each commit is listed once, found by its full hash.

Usage: python scripts/update_changelog.py [--file changelog.md]
"""
import argparse
import re
import subprocess
from datetime import date
from pathlib import Path

TITLE = "# Changelog\n\nEvery commit on the `develop` branch, newest first.\n"
SKIP = "chore(changelog):"


def git_log() -> list[tuple[str, str, str]]:
    out = subprocess.run(["git", "log", "--no-merges", "--format=%H%x1f%an%x1f%s"],
                         check=True, capture_output=True, text=True).stdout
    return [tuple(line.split("\x1f", 2)) for line in out.splitlines() if line]


def update(old: str, commits: list[tuple[str, str, str]], day: str) -> str:
    listed = set(re.findall(r"<!-- ([0-9a-f]{40}) -->", old))
    new = [c for c in commits if c[0] not in listed and not c[2].startswith(SKIP)]
    if not new:
        return old or TITLE
    body = old.removeprefix(TITLE).strip("\n") if old else ""
    lines = [f"- {subject} (`{sha[:7]}`, {author}) <!-- {sha} -->" for sha, author, subject in new]
    section = f"## {day}\n\n" + "\n".join(lines)
    return TITLE + "\n" + section + ("\n\n" + body if body else "") + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="changelog.md")
    path = Path(ap.parse_args().file)
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    path.write_text(update(old, git_log(), date.today().isoformat()), encoding="utf-8")


if __name__ == "__main__":
    main()
