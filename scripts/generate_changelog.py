"""Generate CHANGELOG.md from release tags and their non-merge commits.

Run from anywhere with Python 3.9+: python scripts/generate_changelog.py [VERSION]
It reads only the local Git repository and writes CHANGELOG.md at its root.
With VERSION (the tag you are about to create, e.g. 3.6.0), it adds a section
for that version holding the commits after the latest tag. Commit the file,
then tag that commit with the same VERSION.
"""

# Postponed annotations let "str | None" run on system Python 3.9.
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from time import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.check_release import release_version

MARKDOWN_SPECIAL = re.compile(r"([\\`*_\[\]<>])")
GITHUB_REMOTE = re.compile(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$")


def git(*args: str) -> str:
    """Run git in the repository root without interpreting messages as shell code."""
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def github_repository() -> str:
    """Return OWNER/REPO from the origin remote URL, for commit and compare links."""
    url = git("remote", "get-url", "origin")
    match = GITHUB_REMOTE.search(url)
    if not match:
        raise ValueError(f"The origin remote is not a GitHub repository: {url}")
    return match.group(1)


def utc_date(timestamp: float) -> str:
    """Format a Unix timestamp as a UTC date."""
    # timezone.utc, not datetime.UTC (3.11+), keeps system Python 3.9 working.
    return f"{datetime.fromtimestamp(timestamp, timezone.utc):%Y-%m-%d}"  # noqa: UP017


def version_key(version: str) -> tuple[int, ...]:
    """Order major.minor.patch versions numerically."""
    return tuple(map(int, version.split(".")))


def release_tags() -> list[tuple[str, str]]:
    """Return (tag, UTC tag date) pairs for every release tag, oldest first."""
    raw = git(
        "for-each-ref", "--format=%(refname:short)%00%(creatordate:unix)", "refs/tags"
    )
    tags = []
    for line in raw.splitlines():
        tag, created = line.split("\0")
        release_version(tag)
        tags.append((tag, utc_date(int(created))))
    return sorted(tags, key=lambda item: version_key(item[0]))


def commit_lines(repository: str, revision: str) -> list[str]:
    """List the non-merge commit subjects of a revision range, newest first.

    Commits that change only CHANGELOG.md are left out, so the commit that
    updates it before tagging does not appear when the file is regenerated.
    --full-history keeps commits that history simplification would drop.
    """
    raw = git(
        "log",
        "--no-merges",
        "--topo-order",
        "--full-history",
        "--format=%H%x00%s%x00",
        revision,
        "--",
        ".",
        ":(exclude)CHANGELOG.md",
    )
    parts = raw.split("\0")
    lines = []
    for index in range(0, len(parts) - 1, 2):
        sha, subject = parts[index].strip(), parts[index + 1].strip()
        subject = MARKDOWN_SPECIAL.sub(r"\\\1", subject)
        lines.append(
            f"- {subject} ([{sha[:7]}](https://github.com/{repository}/commit/{sha}))"
        )
    return lines


def changelog(repository: str, upcoming: str | None = None) -> str:
    """Render every release tag with its commits, newest first.

    Untagged commits are left out unless upcoming names the next tag: then
    they form a section for that version, dated today.
    """
    url = f"https://github.com/{repository}"
    tags = release_tags()
    sections = []
    if upcoming:
        release_version(upcoming)
        if not tags:
            raise ValueError("A new version needs at least one existing release tag.")
        latest = tags[-1][0]
        if version_key(upcoming) <= version_key(latest):
            raise ValueError(
                f"Version {upcoming} must be higher than the latest tag {latest}."
            )
        lines = commit_lines(repository, f"{latest}..HEAD")
        if not lines:
            raise ValueError(f"No commits to release since {latest}.")
        link = f"{url}/compare/{latest}...{upcoming}"
        sections.append((f"## [{upcoming}]({link})", utc_date(time()), lines))
    for index in reversed(range(len(tags))):
        tag, date = tags[index]
        previous = tags[index - 1][0] if index else None
        link = (
            f"{url}/compare/{previous}...{tag}" if previous else f"{url}/commits/{tag}"
        )
        revision = f"{previous}..{tag}" if previous else tag
        sections.append(
            (f"## [{tag}]({link})", date, commit_lines(repository, revision))
        )
    notes = [
        "# Changelog",
        "",
        "Generated from Git history by `python scripts/generate_changelog.py`.",
        "Each release lists its non-merge commits, newest first, except commits",
        "that change only CHANGELOG.md; dates are tag dates in UTC.",
        "",
        *([] if sections else ["No release tags yet.", ""]),
    ]
    for heading, date, lines in sections:
        notes.extend([f"{heading} - {date}", "", *lines, ""])
    return "\n".join(notes).rstrip("\n") + "\n"


def main() -> None:
    """Write CHANGELOG.md at the repository root."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "version",
        nargs="?",
        help="tag about to be created; adds its section with the untagged commits",
    )
    args = parser.parse_args()
    output = ROOT / "CHANGELOG.md"
    try:
        output.write_text(
            changelog(github_repository(), args.version), encoding="utf-8"
        )
    except subprocess.CalledProcessError as error:
        sys.exit(f"Git command failed: {error.stderr or error}")
    except (ValueError, OSError) as error:
        sys.exit(f"Changelog generation failed: {error}")
    print(f"Wrote {output}")
    if args.version:
        print(f"Commit CHANGELOG.md, then tag that commit {args.version}.")


if __name__ == "__main__":
    main()
