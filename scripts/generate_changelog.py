"""Generate CHANGELOG.md from release tags and their non-merge commits.

Run from anywhere with Python 3.9+: python scripts/generate_changelog.py
It reads only the local Git repository and writes CHANGELOG.md at its root.
"""

import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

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


def release_tags() -> list[tuple[str, str]]:
    """Return (tag, UTC tag date) pairs for every release tag, oldest first."""
    raw = git(
        "for-each-ref", "--format=%(refname:short)%00%(creatordate:unix)", "refs/tags"
    )
    tags = []
    for line in raw.splitlines():
        tag, created = line.split("\0")
        release_version(tag)
        # timezone.utc, not datetime.UTC (3.11+), keeps system Python 3.9 working.
        date = datetime.fromtimestamp(int(created), timezone.utc)  # noqa: UP017
        tags.append((tag, f"{date:%Y-%m-%d}"))
    return sorted(tags, key=lambda item: tuple(map(int, item[0].split("."))))


def commit_lines(repository: str, revision: str) -> list[str]:
    """List the non-merge commit subjects of a revision range, newest first."""
    raw = git(
        "log", "--no-merges", "--topo-order", "--format=%H%x00%s%x00", revision, "--"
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


def changelog(repository: str) -> str:
    """Render every release tag with its commits; untagged commits are left out."""
    url = f"https://github.com/{repository}"
    tags = release_tags()
    notes = [
        "# Changelog",
        "",
        "Generated from Git history by `python scripts/generate_changelog.py`.",
        "Each release lists its non-merge commits, newest first;",
        "dates are tag dates in UTC.",
        "",
        *([] if tags else ["No release tags yet.", ""]),
    ]
    for index in reversed(range(len(tags))):
        tag, date = tags[index]
        previous = tags[index - 1][0] if index else None
        link = (
            f"{url}/compare/{previous}...{tag}" if previous else f"{url}/commits/{tag}"
        )
        revision = f"{previous}..{tag}" if previous else tag
        notes.extend(
            [
                f"## [{tag}]({link}) - {date}",
                "",
                *commit_lines(repository, revision),
                "",
            ]
        )
    return "\n".join(notes).rstrip("\n") + "\n"


def main() -> None:
    """Write CHANGELOG.md at the repository root."""
    output = ROOT / "CHANGELOG.md"
    try:
        output.write_text(changelog(github_repository()), encoding="utf-8")
    except subprocess.CalledProcessError as error:
        sys.exit(f"Git command failed: {error.stderr or error}")
    except (ValueError, OSError) as error:
        sys.exit(f"Changelog generation failed: {error}")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
