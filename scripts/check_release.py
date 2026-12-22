"""Require both distributions to carry the project name and the tag's version.

Run from anywhere: python -m scripts.check_release TAG DIRECTORY
The project name comes from [project].name in pyproject.toml at the repository
root, so the file has no project-specific values. release_version runs on
Python 3.9+; checking distributions needs Python 3.11+ for tomllib.
"""

import argparse
import re
import tarfile
import zipfile
from email.parser import BytesParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def release_version(tag: str) -> str:
    """Validate a canonical release tag and return its package version."""
    version = tag.removeprefix("v")
    number = r"(?:0|[1-9][0-9]*)"
    if not re.fullmatch(
        rf"{number}\.{number}\.{number}(?:(?:a|b|rc){number})?", version
    ):
        raise ValueError("Use a tag such as 0.5.7, v0.5.7, or 0.5.7rc1")
    return version


def normalized_name(name: str) -> str:
    """Normalize a distribution name as PyPI does (PEP 503)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def project_name() -> str:
    """Return [project].name from the repository's pyproject.toml."""
    # Imported here so release_version still runs on Python 3.9 and 3.10.
    import tomllib

    with (ROOT / "pyproject.toml").open("rb") as file:
        name = tomllib.load(file).get("project", {}).get("name")
    if not isinstance(name, str) or not name:
        raise ValueError("pyproject.toml has no [project] name")
    return name


def check_release(tag: str, directory: Path, project: str) -> None:
    """Validate a canonical release tag and the wheel/sdist prepared for upload."""
    version = release_version(tag)
    wheels = list(directory.glob("*.whl"))
    sdists = list(directory.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        raise ValueError("Expected exactly one wheel and one source distribution")

    with zipfile.ZipFile(wheels[0]) as archive:
        metadata_files = [
            name for name in archive.namelist() if name.endswith(".dist-info/METADATA")
        ]
        if len(metadata_files) != 1:
            raise ValueError("Expected one wheel metadata file")
        wheel_metadata = archive.read(metadata_files[0])
    with tarfile.open(sdists[0], "r:gz") as archive:
        metadata_files = [
            item
            for item in archive.getmembers()
            if len(Path(item.name).parts) == 2 and item.name.endswith("/PKG-INFO")
        ]
        if len(metadata_files) != 1:
            raise ValueError("Expected one source distribution metadata file")
        stream = archive.extractfile(metadata_files[0])
        if stream is None:
            raise ValueError("Source distribution metadata is not a file")
        with stream:
            sdist_metadata = stream.read()

    for path, raw in zip((wheels[0], sdists[0]), (wheel_metadata, sdist_metadata)):
        metadata = BytesParser().parsebytes(raw)
        name = metadata.get("Name") or ""
        if (
            normalized_name(name) != normalized_name(project)
            or metadata.get("Version") != version
        ):
            raise ValueError(f"{path.name}: expected {project} {version}")
        print(f"Verified {path.name}: {project} {version}")


def main() -> None:
    """Check release artifacts without uploading or modifying them."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        check_release(args.tag, args.directory, project_name())
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Release validation failed: {exc}\n")


if __name__ == "__main__":
    main()

