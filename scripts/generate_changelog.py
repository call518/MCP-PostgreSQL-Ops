"""Generate CHANGELOG.md from release tags and their non-merge commits.

Run from anywhere with Python 3.9+: python scripts/generate_changelog.py TAG
TAG is an existing release tag, e.g. 5.2.0. The script reads only the local Git
repository and writes CHANGELOG.md at its root: one section per release tag up
to and including TAG, newest first. Keep CHANGELOG.md out of Git: the release
workflow runs this for the pushed tag and attaches the file to its GitHub Release.
Without TAG it prints this help and writes nothing.
Release tags are those scripts/check_release.py accepts (0.5.7, v0.5.7,
0.5.7rc1); other tags are skipped and named on stderr. Copy both scripts
together; nothing in them is specific to one project.
"""

import argparse
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.check_release import release_version

MARKDOWN_SPECIAL = re.compile(r"([\\`*_\[\]<>])")
# The whole URL must be a GitHub remote: https://, ssh:// or scp-like user@host:.
GITHUB_REMOTE = re.compile(
    r"(?:(?:https?://|ssh://)(?:[^/@]+@)?github\.com/|(?:[^/@]+@)?github\.com:)"
    r"([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?"
)
VERSION_PARTS = re.compile(r"(\d+)\.(\d+)\.(\d+)(?:(a|b|rc)(\d+))?")
# A final release sorts after its a, b and rc pre-releases.
PRERELEASE_RANK = {"a": 0, "b": 1, "rc": 2, None: 3}


def git(*args: str) -> str:
    """Run git in the repository root without interpreting messages as shell code."""
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def github_repository() -> str:
    """Return OWNER/REPO from the origin remote URL, for commit and compare links."""
    match = GITHUB_REMOTE.fullmatch(git("remote", "get-url", "origin"))
    if not match:
        # The URL is not echoed: it may hold credentials (https://user:token@...).
        raise ValueError("The origin remote is not a GitHub repository.")
    return match.group(1)


def utc_date(timestamp: float) -> str:
    """Format a Unix timestamp as a UTC date."""
    # timezone.utc, not datetime.UTC (3.11+), keeps system Python 3.9 working.
    return f"{datetime.fromtimestamp(timestamp, timezone.utc):%Y-%m-%d}"  # noqa: UP017


def version_key(tag: str) -> tuple[int, ...]:
    """Order release tags numerically, pre-releases before their final release."""
    match = VERSION_PARTS.fullmatch(release_version(tag))
    if not match:
        raise ValueError(f"Not a release version: {tag}")
    major, minor, patch, label, number = match.groups()
    return (
        int(major),
        int(minor),
        int(patch),
        PRERELEASE_RANK[label],
        int(number or 0),
    )


def release_tags() -> list[tuple[str, str]]:
    """Return (tag, UTC tag date) pairs for every release tag, oldest first.

    Tags the release workflow would reject are skipped and named on stderr.
    """
    # lstrip=2, unlike short, never yields "tags/X" when a branch is also named X.
    raw = git(
        "for-each-ref",
        "--format=%(refname:lstrip=2)%00%(creatordate:unix)",
        "refs/tags",
    )
    tags = []
    for line in raw.splitlines():
        tag, created = line.split("\0")
        try:
            release_version(tag)
        except ValueError:
            print(f"Skipped non-release tag: {tag}", file=sys.stderr)
            continue
        tags.append((tag, utc_date(int(created))))
    return sorted(tags, key=lambda item: version_key(item[0]))


def commit_lines(repository: str, revision: str) -> list[str]:
    """List the non-merge commit subjects of a revision range, newest first.

    Commits that change only CHANGELOG.md are left out: releases made while
    the file was committed end with such a commit.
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


def changelog(repository: str, tag: str) -> str:
    """Render release tags up to and including tag with their commits, newest first.

    Commits after tag, including later tags, are left out.
    """
    url = f"https://github.com/{repository}"
    tags = release_tags()
    names = [name for name, _ in tags]
    if tag not in names:
        raise ValueError(f"{tag} is not an existing release tag.")
    tags = tags[: names.index(tag) + 1]
    sections = []
    for index in reversed(range(len(tags))):
        name, date = tags[index]
        previous = tags[index - 1][0] if index else None
        link = (
            f"{url}/compare/{previous}...{name}"
            if previous
            else f"{url}/commits/{name}"
        )
        # Full ref names keep a branch with a tag's name from being used instead.
        current = f"refs/tags/{name}"
        revision = f"refs/tags/{previous}..{current}" if previous else current
        sections.append(
            (f"## [{name}]({link})", date, commit_lines(repository, revision))
        )
    notes = [
        "# Changelog",
        "",
        "Generated from Git history by `python scripts/generate_changelog.py TAG`.",
        "Each release lists its non-merge commits, newest first, except commits",
        "that change only CHANGELOG.md; dates are tag dates in UTC.",
        "",
    ]
    for heading, date, lines in sections:
        notes.extend([f"{heading} - {date}", "", *lines, ""])
    return "\n".join(notes).rstrip("\n") + "\n"


def main() -> None:
    """Write CHANGELOG.md at the repository root; without TAG, only show help."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "tag", nargs="?", help="existing release tag the changelog ends with"
    )
    args = parser.parse_args()
    if not args.tag:
        parser.print_help()
        return
    output = ROOT / "CHANGELOG.md"
    try:
        output.write_text(changelog(github_repository(), args.tag), encoding="utf-8")
    except subprocess.CalledProcessError as error:
        sys.exit(f"Git command failed: {error.stderr or error}")
    except (ValueError, OSError) as error:
        sys.exit(f"Changelog generation failed: {error}")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
