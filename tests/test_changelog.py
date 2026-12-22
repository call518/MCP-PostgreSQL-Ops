"""CHANGELOG generation checks against a faked git history."""

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.generate_changelog import changelog, github_repository, main

URL = "https://github.com/owner/repo"
# 1765411326 is 2025-12-11 00:02:06 UTC (2025-12-11 09:02:06 +0900).
TAG_DATE = 1765411326
LOG_PATHSPEC = ("--", ".", ":(exclude)CHANGELOG.md")


def fake_git(tags: list[str], logs: dict[str, list[tuple[str, str]]]):
    """Answer for-each-ref with the tags and git log with commits per revision."""

    def git(*args: str) -> str:
        if args[0] == "for-each-ref":
            assert args[1] == "--format=%(refname:lstrip=2)%00%(creatordate:unix)"
            return "\n".join(f"{tag}\0{TAG_DATE}" for tag in tags)
        assert args[-3:] == LOG_PATHSPEC
        assert "--full-history" in args
        # Every end of a range is a full tag ref, never a bare (ambiguous) name.
        ends = args[-4].split("..")
        assert all(end.startswith("refs/tags/") for end in ends)
        revision = "..".join(end.removeprefix("refs/tags/") for end in ends)
        return "".join(f"{sha}\0{subject}\0" for sha, subject in logs[revision])

    return git


def render(tags, logs, tag) -> str:
    with patch("scripts.generate_changelog.git", fake_git(tags, logs)):
        return changelog("owner/repo", tag)


def headings(notes: str) -> list[str]:
    return [line for line in notes.splitlines() if line.startswith("## ")]


@pytest.mark.parametrize(
    "url",
    [
        "git@github.com:owner/repo.git",
        "git@github.com:owner/repo",
        "https://github.com/owner/repo.git",
        "https://github.com/owner/repo/",
        "ssh://git@github.com/owner/repo.git",
        "https://user:token@github.com/owner/repo.git",
        "http://github.com/owner/repo",
    ],
)
def test_repository_comes_from_origin(url):
    with patch("scripts.generate_changelog.git", return_value=url) as git:
        assert github_repository() == "owner/repo"
    git.assert_called_once_with("remote", "get-url", "origin")


@pytest.mark.parametrize(
    "url",
    [
        "git@gitlab.com:o/r.git",
        # github.com only inside another host or path must not match.
        "https://notgithub.com/o/r.git",
        "https://github.com.example.org/o/r.git",
        "https://example.org/github.com/o/r.git",
        "https://github.com/o/r/extra",
    ],
)
def test_non_github_origin_fails_without_echoing_url(url):
    with (
        patch("scripts.generate_changelog.git", return_value=url),
        pytest.raises(ValueError, match="not a GitHub repository") as error,
    ):
        github_repository()
    assert url not in str(error.value)


def test_releases_are_newest_first_without_untagged_commits():
    # No "0.10.0..HEAD" entry: a lookup of untagged commits would raise KeyError.
    notes = render(
        ["0.10.0", "0.9.0", "0.1.0"],
        {
            "0.9.0..0.10.0": [("b" * 40, "Second")],
            "0.1.0..0.9.0": [("a" * 40, "First fix")],
            "0.1.0": [("9" * 40, "first commit")],
        },
        "0.10.0",
    )
    assert headings(notes) == [
        f"## [0.10.0]({URL}/compare/0.9.0...0.10.0) - 2025-12-11",
        f"## [0.9.0]({URL}/compare/0.1.0...0.9.0) - 2025-12-11",
        f"## [0.1.0]({URL}/commits/0.1.0) - 2025-12-11",
    ]
    assert f"- Second ([bbbbbbb]({URL}/commit/{'b' * 40}))" in notes
    assert notes.index("Second") < notes.index("First fix")
    assert "Unreleased" not in notes


def test_prefixed_and_prerelease_tags_sort_numerically():
    # Pre-releases sort a < b < rc < final; a "v" prefix does not change order.
    notes = render(
        ["1.0.0", "v1.0.1", "1.0.1rc1", "1.0.1b2", "1.0.1a1"],
        {
            "1.0.1rc1..v1.0.1": [],
            "1.0.1b2..1.0.1rc1": [],
            "1.0.1a1..1.0.1b2": [],
            "1.0.0..1.0.1a1": [],
            "1.0.0": [],
        },
        "v1.0.1",
    )
    assert [heading.split("]")[0] for heading in headings(notes)] == [
        "## [v1.0.1",
        "## [1.0.1rc1",
        "## [1.0.1b2",
        "## [1.0.1a1",
        "## [1.0.0",
    ]


@pytest.mark.parametrize(
    ("subject", "rendered"),
    [
        ("Fix list_* tools", r"Fix list\_\* tools"),
        ("Use `x` and <tag> [link]", r"Use \`x\` and \<tag\> \[link\]"),
        ("Plain #17 issue", "Plain #17 issue"),
    ],
)
def test_subjects_escape_markdown(subject, rendered):
    notes = render(["1.0.0"], {"1.0.0": [("a" * 40, subject)]}, "1.0.0")
    assert f"- {rendered} ([aaaaaaa]" in notes


def test_non_release_tag_is_skipped_and_reported(capsys):
    # Commits under a skipped tag fall into the next release's range.
    notes = render(
        ["1.0.0", "1.0.0-dev-someone", "1.0.1"],
        {"1.0.0..1.0.1": [("b" * 40, "After dev tag")], "1.0.0": []},
        "1.0.1",
    )
    assert "dev-someone" not in notes
    assert f"## [1.0.1]({URL}/compare/1.0.0...1.0.1) - 2025-12-11" in notes
    assert "After dev tag" in notes
    assert "Skipped non-release tag: 1.0.0-dev-someone" in capsys.readouterr().err


@pytest.mark.parametrize("tag", ["3.5.5", "v3.5.5", "3.5.5rc1"])
def test_tag_ends_changelog_without_later_tags_or_commits(tag):
    # No log entry for "3.5.6" or HEAD: a lookup of either would raise KeyError.
    notes = render(
        ["3.5.4", tag, "3.5.6"],
        {
            f"3.5.4..{tag}": [("b" * 40, "Released")],
            "3.5.4": [("a" * 40, "Older")],
        },
        tag,
    )
    assert headings(notes) == [
        f"## [{tag}]({URL}/compare/3.5.4...{tag}) - 2025-12-11",
        f"## [3.5.4]({URL}/commits/3.5.4) - 2025-12-11",
    ]
    assert notes.index("Released") < notes.index("Older")


@pytest.mark.parametrize(
    ("tags", "tag"),
    [
        (["1.0.0"], "1.0.1"),
        ([], "1.0.0"),
        # A skipped non-release tag cannot end the changelog.
        (["1.0.0", "1.0.0-dev"], "1.0.0-dev"),
        # Tag names must match exactly; "v1.0.0" is a different tag.
        (["1.0.0"], "v1.0.0"),
    ],
)
def test_tag_must_be_existing_release_tag(tags, tag):
    with pytest.raises(ValueError, match="is not an existing release tag"):
        render(tags, {}, tag)


def test_no_tag_shows_help_and_writes_nothing(capsys):
    with (
        patch.object(sys, "argv", ["generate_changelog.py"]),
        patch("scripts.generate_changelog.changelog") as generate,
        patch.object(Path, "write_text") as write,
    ):
        main()
    generate.assert_not_called()
    write.assert_not_called()
    assert "usage:" in capsys.readouterr().out
