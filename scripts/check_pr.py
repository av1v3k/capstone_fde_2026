"""Check a pull request description. The title is checked by commitlint.

Reads PR_BODY from the environment, so text in a pull request is never run as a command.
"""
import os
import re
import sys

REQUIRED = {"What changed": 20, "Checked": 10}  # heading -> fewest characters of real text


def problems(body: str) -> list[str]:
    body = re.sub(r"<!--.*?-->", "", body or "", flags=re.S).replace("\r\n", "\n")
    if not body.strip():
        return ["The description is empty."]
    sections, current = {}, None
    for line in body.split("\n"):
        heading = re.match(r"#{2,3}\s+(.+?)\s*#*$", line)
        if heading:
            current = heading.group(1).strip().lower()
            sections.setdefault(current, "")
        elif current:
            sections[current] += line + "\n"
    found = []
    for name, least in REQUIRED.items():
        text = sections.get(name.lower())
        if text is None:
            found.append(f'Add a "## {name}" section.')
        elif len(re.sub(r"[\s\-*_\[\]]|\b(TODO|TBC|TBD|N/A)\b", "", text, flags=re.I)) < least:
            found.append(f'Write more under "## {name}".')
    return found


if __name__ == "__main__":
    errors = problems(os.environ.get("PR_BODY", ""))
    for e in errors:
        print(f"::error::{e}")
    if not errors:
        print("The description is complete.")
    sys.exit(bool(errors))
