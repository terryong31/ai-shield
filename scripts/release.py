"""Release versioning for ai-shield (spec 0062).

One product version, kept in two hand-written sources:

- ``CHANGELOG.md``: one ``## [X.Y.Z] - YYYY-MM-DD`` section per version, for developers.
- ``apps/landing/content/{en,ms}/changelog/vX.Y.Z.md``: one entry per version, for players.

Subcommands:

- ``prepare <x.y.z>``: moves ``[Unreleased]`` into a dated section and commits it.
- ``check``: fails when the two sources disagree.
- ``publish``: on ``main``, plans the tag and GitHub Release for the newest version.
- ``backfill``: tags and releases the versions that shipped before this tool existed.

Standard library only, so the release workflow runs it with the runner's ``python3``.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Protocol

ROOT = Path(__file__).resolve().parent.parent
CHANGELOG = "CHANGELOG.md"
LANDING = Path("apps/landing/content")
LANGUAGES = ("en", "ms")
DEFAULT_REPOSITORY = "terryong31/ai-shield"

UNRELEASED = "## [Unreleased]"
VERSION_HEADING = re.compile(r"^## \[(\d+)\.(\d+)\.(\d+)\] - (\d{4}-\d{2}-\d{2})$")
VERSION_TEXT = re.compile(r"v?(\d+)\.(\d+)\.(\d+)")
FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n?(.*)\Z", re.DOTALL)

# The versions players saw before releases existed, on the commits that shipped them.
BACKFILL: tuple[tuple[str, str, str], ...] = (
    ("1.0.0", "f9c41faf839811bd71f791e94792599a21569ec2", "2026-11-25"),
    ("1.1.0", "ea6bf79e0b8ddb54f6afb485538e41d6ed07dee8", "2026-11-28"),
    ("1.2.0", "1277c3c4188491123222fcc1b47efe8789e855c7", "2026-11-28"),
)


class ReleaseError(Exception):
    """A release step refused to run; the message is shown to the person."""


@dataclass(frozen=True, order=True)
class Version:
    major: int
    minor: int
    patch: int

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"

    @property
    def tag(self) -> str:
        return f"v{self}"


def parse_version(text: str) -> Version:
    match = VERSION_TEXT.fullmatch(text.strip())
    if not match:
        raise ReleaseError(f'release: "{text}" is not a version like 1.3.0')
    major, minor, patch = (int(part) for part in match.groups())
    return Version(major, minor, patch)


@dataclass(frozen=True)
class LandingEntry:
    path: Path
    version: str
    date: str
    badge: str
    title: str
    body: str


class Git(Protocol):
    def branch(self) -> str: ...
    def is_clean(self) -> bool: ...
    def existing_tags(self) -> set[str]: ...
    def commit(self, message: str, paths: list[str]) -> None: ...
    def create_tag(self, tag: str, sha: str) -> None: ...
    def push_tag(self, tag: str) -> None: ...


class GitHub(Protocol):
    def release_exists(self, tag: str) -> bool: ...
    def create_release(self, tag: str, sha: str, title: str, notes: str) -> None: ...


class SubprocessGit:
    """The real ``git``, run in ``root``."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def _run(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout.strip()

    def branch(self) -> str:
        return self._run("rev-parse", "--abbrev-ref", "HEAD")

    def is_clean(self) -> bool:
        return self._run("status", "--porcelain") == ""

    def existing_tags(self) -> set[str]:
        return set(self._run("tag", "--list").split())

    def commit(self, message: str, paths: list[str]) -> None:
        self._run("add", "--", *paths)
        self._run("commit", "--quiet", "--message", message)

    def create_tag(self, tag: str, sha: str) -> None:
        self._run("tag", tag, sha)

    def push_tag(self, tag: str) -> None:
        self._run("push", "origin", f"refs/tags/{tag}")


class GhCli:
    """The real GitHub, through the ``gh`` CLI and its own sign-in."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def release_exists(self, tag: str) -> bool:
        result = subprocess.run(
            ["gh", "release", "view", tag], cwd=self.root, capture_output=True, text=True
        )
        return result.returncode == 0

    def create_release(self, tag: str, sha: str, title: str, notes: str) -> None:
        subprocess.run(
            ["gh", "release", "create", tag, "--verify-tag", "--title", title, "--notes-file", "-"],
            cwd=self.root,
            input=notes,
            check=True,
            text=True,
        )


# --- reading the sources ---------------------------------------------------------


def released_versions(changelog: str) -> list[tuple[Version, str]]:
    """Every ``## [X.Y.Z] - DATE`` heading, in file order."""
    found: list[tuple[Version, str]] = []
    for line in changelog.splitlines():
        match = VERSION_HEADING.match(line)
        if match:
            major, minor, patch, day = match.groups()
            found.append((Version(int(major), int(minor), int(patch)), day))
    return found


def _sections(changelog: str) -> dict[str, str]:
    """Body of each ``## [...]`` section, keyed by the text in the brackets."""
    sections: dict[str, str] = {}
    name: str | None = None
    lines: list[str] = []
    for line in changelog.splitlines():
        if line.startswith("## ["):
            if name is not None:
                sections[name] = "\n".join(lines).strip()
            name = line[4 : line.index("]")]
            lines = []
        elif name is not None:
            lines.append(line)
    if name is not None:
        sections[name] = "\n".join(lines).strip()
    return sections


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def read_landing_entry(path: Path) -> LandingEntry:
    match = FRONT_MATTER.match(path.read_text(encoding="utf-8"))
    if not match:
        raise ReleaseError(f"release:check: {path} has no front matter")
    front, body = match.groups()
    meta: dict[str, str] = {}
    for line in front.splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = _unquote(value)
    return LandingEntry(
        path=path,
        version=meta.get("version", ""),
        date=meta.get("date", ""),
        badge=meta.get("badge", ""),
        title=meta.get("title", ""),
        body=body.strip(),
    )


def landing_entries(root: Path) -> dict[str, dict[str, LandingEntry]]:
    """Landing entries per language, keyed by the file name (``vX.Y.Z``)."""
    entries: dict[str, dict[str, LandingEntry]] = {}
    for lang in LANGUAGES:
        folder = root / LANDING / lang / "changelog"
        files = sorted(folder.glob("*.md")) if folder.is_dir() else []
        entries[lang] = {path.stem: read_landing_entry(path) for path in files}
    return entries


def _relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


# --- check -----------------------------------------------------------------------


def check(root: Path) -> list[str]:
    """Every way ``CHANGELOG.md`` and the landing entries disagree; empty means in sync."""
    changelog = (root / CHANGELOG).read_text(encoding="utf-8")
    errors: list[str] = []

    for line in changelog.splitlines():
        if line.startswith("## [") and line != UNRELEASED and not VERSION_HEADING.match(line):
            errors.append(f'release:check: "{line}" is not a "## [X.Y.Z] - YYYY-MM-DD" heading')

    released = released_versions(changelog)
    seen: set[Version] = set()
    for index, (version, _) in enumerate(released):
        if version in seen:
            errors.append(f"release:check: {version} appears more than once")
        seen.add(version)
        before = released[index - 1][0] if index else None
        if before is not None and version > before:
            errors.append(f"release:check: {version} appears after {before}")

    entries = landing_entries(root)
    dates = {version.tag: day for version, day in released}
    for lang in LANGUAGES:
        for name, entry in entries[lang].items():
            where = _relative(root, entry.path)
            if not VERSION_TEXT.fullmatch(name) or not name.startswith("v"):
                errors.append(f'release:check: {where} is not named like "v1.3.0.md"')
            if entry.version != name:
                errors.append(
                    f"release:check: {where} has version {entry.version}, expected {name}"
                )
            if name not in dates:
                errors.append(f"release:check: landing entry {name} has no CHANGELOG.md section")
            for field_name in ("title", "badge", "body"):
                if not getattr(entry, field_name).strip():
                    errors.append(f"release:check: {name} {lang} {field_name} is empty")

    for version, day in released:
        for lang in LANGUAGES:
            entry = entries[lang].get(version.tag)
            if entry is None:
                errors.append(f"release:check: {version} has no landing entry in {lang}/")
            elif entry.date != day:
                errors.append(
                    f"release:check: {version.tag} date differs: "
                    f"CHANGELOG {day}, {lang} {entry.date}"
                )
    return list(dict.fromkeys(errors))


# --- prepare ---------------------------------------------------------------------


def prepare(root: Path, version: Version, today: date, git: Git) -> None:
    """Move ``[Unreleased]`` into ``## [X.Y.Z] - today`` and commit it. No tag, no push."""
    path = root / CHANGELOG
    changelog = path.read_text(encoding="utf-8")
    released = released_versions(changelog)
    if released:
        newest = max(found for found, _ in released)
        if version <= newest:
            raise ReleaseError(f"release: {version} is not newer than {newest}")
    if not _sections(changelog).get("Unreleased", "").strip():
        raise ReleaseError("release: [Unreleased] is empty; nothing to release")
    if git.branch() == "main":
        raise ReleaseError("release: run this on a branch, not main")
    if not git.is_clean():
        raise ReleaseError("release: commit or stash your changes first")
    for lang in LANGUAGES:
        entry_path = root / LANDING / lang / "changelog" / f"{version.tag}.md"
        where = _relative(root, entry_path)
        if not entry_path.is_file():
            raise ReleaseError(f"release: landing entry {where} is missing")
        entry = read_landing_entry(entry_path)
        if entry.date != today.isoformat():
            raise ReleaseError(
                f"release: landing entry {where} has date {entry.date}, "
                f"expected {today.isoformat()}"
            )

    heading = f"## [{version}] - {today.isoformat()}"
    path.write_text(
        changelog.replace(UNRELEASED, f"{UNRELEASED}\n\n{heading}", 1), encoding="utf-8"
    )
    problems = check(root)
    if problems:
        path.write_text(changelog, encoding="utf-8")
        raise ReleaseError("\n".join(problems))
    git.commit(f"chore(release): {version.tag}", [CHANGELOG])


# --- publish ---------------------------------------------------------------------


@dataclass(frozen=True)
class NoOp:
    reason: str


@dataclass(frozen=True)
class CreateRelease:
    tag: str
    sha: str
    title: str
    notes: str


def release_notes(
    root: Path, version: Version, previous: Version | None, repository: str = DEFAULT_REPOSITORY
) -> str:
    entry = read_landing_entry(root / LANDING / "en" / "changelog" / f"{version.tag}.md")
    section = _sections((root / CHANGELOG).read_text(encoding="utf-8")).get(str(version), "")
    if previous is None:
        link = f"https://github.com/{repository}/commits/{version.tag}"
    else:
        link = f"https://github.com/{repository}/compare/{previous.tag}...{version.tag}"
    return f"{entry.body}\n\n## Changes\n\n{section}\n\n**Full changelog:** {link}\n"


def _previous(released: Sequence[tuple[Version, str]], version: Version) -> Version | None:
    older = [found for found, _ in released if found < version]
    return max(older) if older else None


def _title(root: Path, version: Version) -> str:
    entry = read_landing_entry(root / LANDING / "en" / "changelog" / f"{version.tag}.md")
    return f"{version.tag} — {entry.title}"


def plan_publish(
    root: Path, sha: str, git: Git, repository: str = DEFAULT_REPOSITORY
) -> NoOp | CreateRelease:
    released = released_versions((root / CHANGELOG).read_text(encoding="utf-8"))
    if not released:
        return NoOp("CHANGELOG.md has no released version")
    newest = max(found for found, _ in released)
    if newest.tag in git.existing_tags():
        return NoOp(f"{newest.tag} is already tagged")
    problems = check(root)
    if problems:
        raise ReleaseError("\n".join(problems))
    return CreateRelease(
        tag=newest.tag,
        sha=sha,
        title=_title(root, newest),
        notes=release_notes(root, newest, _previous(released, newest), repository),
    )


# --- backfill --------------------------------------------------------------------


def backfill(
    root: Path, git: Git, github: GitHub, repository: str = DEFAULT_REPOSITORY
) -> list[str]:
    """Tag and release each ``BACKFILL`` version once; return the tags it created."""
    released = released_versions((root / CHANGELOG).read_text(encoding="utf-8"))
    created: list[str] = []
    for text, sha, _ in BACKFILL:
        version = parse_version(text)
        if version.tag in git.existing_tags():
            continue
        git.create_tag(version.tag, sha)
        git.push_tag(version.tag)
        if not github.release_exists(version.tag):
            notes = release_notes(root, version, _previous(released, version), repository)
            github.create_release(version.tag, sha, _title(root, version), notes)
        created.append(version.tag)
    return created


# --- command line ----------------------------------------------------------------


def cli(
    argv: Sequence[str],
    *,
    root: Path,
    today: date,
    git: Git,
    github: GitHub | None = None,
) -> int:
    parser = argparse.ArgumentParser(prog="release", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_parser = commands.add_parser("prepare", help="prepare a release commit")
    prepare_parser.add_argument("version")
    commands.add_parser("check", help="check CHANGELOG.md against the landing entries")
    publish_parser = commands.add_parser("publish", help="plan the release for the newest version")
    publish_parser.add_argument("--sha", required=True)
    publish_parser.add_argument("--notes-file", required=True, type=Path)
    publish_parser.add_argument("--github-output", type=Path)
    commands.add_parser("backfill", help="tag and release the versions before this tool")
    args = parser.parse_args(list(argv))
    repository = os.environ.get("GITHUB_REPOSITORY", DEFAULT_REPOSITORY)

    try:
        if args.command == "check":
            problems = check(root)
            for problem in problems:
                print(problem, file=sys.stderr)
            if problems:
                return 1
            print("release:check: CHANGELOG.md and the landing changelog agree")
            return 0
        if args.command == "prepare":
            version = parse_version(args.version)
            prepare(root, version, today, git)
            print(
                f"Prepared {version.tag}. Next: push this branch, open a pull request titled "
                f'"chore(release): {version.tag}", and merge it. CI tags and releases it on main.'
            )
            return 0
        if args.command == "publish":
            plan = plan_publish(root, args.sha, git, repository)
            if isinstance(plan, NoOp):
                outputs = ["create=false"]
                print(f"release: nothing to publish ({plan.reason})")
            else:
                args.notes_file.write_text(plan.notes, encoding="utf-8")
                outputs = ["create=true", f"tag={plan.tag}", f"title={plan.title}"]
                print(f"release: publish {plan.tag} on {plan.sha}")
            if args.github_output is not None:
                with args.github_output.open("a", encoding="utf-8") as handle:
                    handle.write("".join(f"{line}\n" for line in outputs))
            return 0
        created = backfill(root, git, github or GhCli(root), repository)
        print(f"release: backfilled {', '.join(created) if created else 'nothing'}")
        return 0
    except ReleaseError as error:
        print(error, file=sys.stderr)
        return 1


def main() -> int:
    return cli(sys.argv[1:], root=ROOT, today=date.today(), git=SubprocessGit(ROOT))


if __name__ == "__main__":
    raise SystemExit(main())
