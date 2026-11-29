"""Release versioning and the CHANGELOG.md / landing changelog sync (spec 0062)."""

from __future__ import annotations

import importlib
import os
import re
import subprocess
import tomllib
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import yaml


class _Release:
    """Imports scripts/release.py on first use.

    A missing module then fails the test instead of its collection.
    """

    def __getattr__(self, name: str) -> Any:
        module: ModuleType = importlib.import_module("release")
        return getattr(module, name)


release = _Release()

REPO = Path(__file__).resolve().parents[2]
TODAY = date(2026, 12, 2)

CHANGELOG = """# Changelog

Intro text.

## [Unreleased]

### Added
- **New thing:** players can do a new thing.

## [1.2.0] - 2026-11-28

### Added
- Landing site.

## [1.1.0] - 2026-11-27

### Fixed
- A fix.
"""


def _entry(
    version: str, day: str, title: str = "A title", badge: str = "Launch", body: str = "Summary."
) -> str:
    return f"---\nversion: {version}\ndate: {day}\nbadge: {badge}\ntitle: {title}\n---\n{body}\n"


def _write_entry(root: Path, lang: str, version: str, day: str, **kwargs: str) -> Path:
    path = root / "apps" / "landing" / "content" / lang / "changelog" / f"{version}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_entry(version, day, **kwargs))
    return path


def _project(root: Path, changelog: str = CHANGELOG) -> Path:
    (root / "CHANGELOG.md").write_text(changelog)
    for lang in ("en", "ms"):
        _write_entry(
            root,
            lang,
            "v1.2.0",
            "2026-11-28",
            title=f"Launch {lang}",
            body=f"Landing summary {lang}.",
        )
        _write_entry(
            root, lang, "v1.1.0", "2026-11-27", title=f"Fixes {lang}", body=f"Fix summary {lang}."
        )
    return root


@dataclass
class FakeGit:
    tags: set[str] = field(default_factory=set)
    branch_name: str = "feat/x"
    clean: bool = True
    commits: list[str] = field(default_factory=list)
    created: list[tuple[str, str]] = field(default_factory=list)
    pushed: list[str] = field(default_factory=list)

    def branch(self) -> str:
        return self.branch_name

    def is_clean(self) -> bool:
        return self.clean

    def existing_tags(self) -> set[str]:
        return set(self.tags)

    def commit(self, message: str, paths: list[str]) -> None:
        self.commits.append(message)

    def create_tag(self, tag: str, sha: str) -> None:
        self.tags.add(tag)
        self.created.append((tag, sha))

    def push_tag(self, tag: str) -> None:
        self.pushed.append(tag)


@dataclass
class FakeGitHub:
    releases: dict[str, tuple[str, str, str]] = field(default_factory=dict)

    def release_exists(self, tag: str) -> bool:
        return tag in self.releases

    def create_release(self, tag: str, sha: str, title: str, notes: str) -> None:
        self.releases[tag] = (sha, title, notes)


def _env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def _git(root: Path, *args: str) -> str:
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false")
    return subprocess.run(
        ["git", *identity, *args], cwd=root, env=_env(), check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture(autouse=True)
def _isolated_git(monkeypatch: pytest.MonkeyPatch) -> None:
    # Git hooks export GIT_DIR and similar; the throwaway repository must not inherit them.
    for name in list(os.environ):
        if name.startswith("GIT_"):
            monkeypatch.delenv(name)
    # CI runners have no git identity; the throwaway commits need one.
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "t")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "t@example.com")


@pytest.fixture
def git_project(tmp_path: Path) -> Path:
    root = _project(tmp_path)
    for lang in ("en", "ms"):
        _write_entry(
            root,
            lang,
            "v1.3.0",
            TODAY.isoformat(),
            title=f"New {lang}",
            body=f"New summary {lang}.",
        )
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    _git(root, "checkout", "-qb", "release/1.3.0")
    return root


def _state(root: Path) -> tuple[str, str, str]:
    return (
        _git(root, "rev-parse", "HEAD"),
        _git(root, "status", "--porcelain"),
        (root / "CHANGELOG.md").read_text(),
    )


# --- prepare --------------------------------------------------------------------


@pytest.mark.spec("DEV-REL-001")
def test_prepare_moves_unreleased_into_a_dated_section_and_commits_without_a_tag(
    git_project: Path,
) -> None:
    git = release.SubprocessGit(git_project)

    code = release.cli(["prepare", "1.3.0"], root=git_project, today=TODAY, git=git)

    assert code == 0
    changelog = (git_project / "CHANGELOG.md").read_text()
    assert re.search(
        r"## \[Unreleased\]\n\n## \[1\.3\.0\] - 2026-12-02\n\n### Added\n- \*\*New thing:\*\*",
        changelog,
    )
    assert changelog.index("## [1.3.0]") < changelog.index("## [1.2.0]")
    assert _git(git_project, "log", "-1", "--format=%s") == "chore(release): v1.3.0"
    assert _git(git_project, "status", "--porcelain") == ""
    assert _git(git_project, "tag") == ""


@pytest.mark.spec("DEV-REL-001")
def test_prepare_accepts_a_leading_v(git_project: Path) -> None:
    code = release.cli(
        ["prepare", "v1.3.0"], root=git_project, today=TODAY, git=release.SubprocessGit(git_project)
    )

    assert code == 0
    assert "## [1.3.0] - 2026-12-02" in (git_project / "CHANGELOG.md").read_text()


@pytest.mark.spec("DEV-REL-002")
@pytest.mark.parametrize(
    ("argument", "message"),
    [
        ("1.3", 'release: "1.3" is not a version like 1.3.0'),
        ("banana", 'release: "banana" is not a version like 1.3.0'),
        ("1.2.0", "release: 1.2.0 is not newer than 1.2.0"),
        ("1.1.5", "release: 1.1.5 is not newer than 1.2.0"),
    ],
)
def test_prepare_rejects_bad_versions(
    git_project: Path, capsys: pytest.CaptureFixture[str], argument: str, message: str
) -> None:
    before = _state(git_project)

    code = release.cli(
        ["prepare", argument], root=git_project, today=TODAY, git=release.SubprocessGit(git_project)
    )

    assert code == 1
    assert message in capsys.readouterr().err
    assert _state(git_project) == before


@pytest.mark.spec("DEV-REL-002")
def test_prepare_refuses_an_empty_unreleased_section(
    git_project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    changelog = CHANGELOG.replace("### Added\n- **New thing:** players can do a new thing.\n\n", "")
    (git_project / "CHANGELOG.md").write_text(changelog)
    _git(git_project, "commit", "-qam", "empty")
    before = _state(git_project)

    code = release.cli(
        ["prepare", "1.3.0"], root=git_project, today=TODAY, git=release.SubprocessGit(git_project)
    )

    assert code == 1
    assert "release: [Unreleased] is empty; nothing to release" in capsys.readouterr().err
    assert _state(git_project) == before


@pytest.mark.spec("DEV-REL-002")
def test_prepare_refuses_to_run_on_main(
    git_project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _git(git_project, "checkout", "-q", "main")
    before = _state(git_project)

    code = release.cli(
        ["prepare", "1.3.0"], root=git_project, today=TODAY, git=release.SubprocessGit(git_project)
    )

    assert code == 1
    assert "release: run this on a branch, not main" in capsys.readouterr().err
    assert _state(git_project) == before


@pytest.mark.spec("DEV-REL-002")
def test_prepare_refuses_a_dirty_tree(
    git_project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (git_project / "notes.txt").write_text("wip")
    before = _state(git_project)

    code = release.cli(
        ["prepare", "1.3.0"], root=git_project, today=TODAY, git=release.SubprocessGit(git_project)
    )

    assert code == 1
    assert "release: commit or stash your changes first" in capsys.readouterr().err
    assert _state(git_project) == before


@pytest.mark.spec("DEV-REL-003")
@pytest.mark.parametrize("lang", ["en", "ms"])
def test_prepare_names_a_missing_landing_entry(
    git_project: Path, capsys: pytest.CaptureFixture[str], lang: str
) -> None:
    (git_project / "apps" / "landing" / "content" / lang / "changelog" / "v1.3.0.md").unlink()
    _git(git_project, "commit", "-qam", "drop")
    before = _state(git_project)

    code = release.cli(
        ["prepare", "1.3.0"], root=git_project, today=TODAY, git=release.SubprocessGit(git_project)
    )

    assert code == 1
    assert (
        f"release: landing entry apps/landing/content/{lang}/changelog/v1.3.0.md is missing"
        in capsys.readouterr().err
    )
    assert _state(git_project) == before


@pytest.mark.spec("DEV-REL-003")
def test_prepare_names_a_landing_entry_with_the_wrong_date(
    git_project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_entry(git_project, "ms", "v1.3.0", "2026-12-01", title="New ms", body="New summary ms.")
    _git(git_project, "commit", "-qam", "date")
    before = _state(git_project)

    code = release.cli(
        ["prepare", "1.3.0"], root=git_project, today=TODAY, git=release.SubprocessGit(git_project)
    )

    assert code == 1
    assert (
        "release: landing entry apps/landing/content/ms/changelog/v1.3.0.md "
        "has date 2026-12-01, expected 2026-12-02" in capsys.readouterr().err
    )
    assert _state(git_project) == before


# --- check ------------------------------------------------------------------------


@pytest.mark.spec("DEV-REL-004")
def test_check_passes_when_the_sources_agree(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _project(tmp_path)

    assert release.check(root) == []
    assert release.cli(["check"], root=root, today=TODAY, git=FakeGit()) == 0


@pytest.mark.spec("DEV-REL-004")
def test_check_passes_on_this_repository() -> None:
    assert release.check(REPO) == []


@pytest.mark.spec("DEV-REL-004")
def test_check_reports_a_version_without_a_landing_entry(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _project(tmp_path)
    (root / "apps/landing/content/ms/changelog/v1.2.0.md").unlink()

    assert "release:check: 1.2.0 has no landing entry in ms/" in release.check(root)
    assert release.cli(["check"], root=root, today=TODAY, git=FakeGit()) == 1
    assert "release:check: 1.2.0 has no landing entry in ms/" in capsys.readouterr().err


@pytest.mark.spec("DEV-REL-004")
def test_check_reports_a_landing_entry_without_a_changelog_section(tmp_path: Path) -> None:
    root = _project(tmp_path)
    _write_entry(root, "en", "v9.9.9", "2026-11-30")

    assert "release:check: landing entry v9.9.9 has no CHANGELOG.md section" in release.check(root)


@pytest.mark.spec("DEV-REL-004")
def test_check_reports_a_date_that_differs(tmp_path: Path) -> None:
    root = _project(tmp_path)
    _write_entry(root, "ms", "v1.2.0", "2026-11-26", title="Launch ms", body="Landing summary ms.")

    assert (
        "release:check: v1.2.0 date differs: CHANGELOG 2026-11-28, ms 2026-11-26"
        in release.check(root)
    )


@pytest.mark.spec("DEV-REL-004")
def test_check_reports_a_front_matter_version_that_differs_from_the_file_name(
    tmp_path: Path,
) -> None:
    root = _project(tmp_path)
    path = root / "apps/landing/content/en/changelog/v1.2.0.md"
    path.write_text(_entry("v1.2.1", "2026-11-28"))

    errors = release.check(root)

    assert any("apps/landing/content/en/changelog/v1.2.0.md" in e and "v1.2.1" in e for e in errors)


@pytest.mark.spec("DEV-REL-004")
def test_check_reports_versions_out_of_order(tmp_path: Path) -> None:
    changelog = CHANGELOG.replace("## [1.2.0] - 2026-11-28", "## [1.0.0] - 2026-11-28")
    root = _project(tmp_path, changelog)
    for lang in ("en", "ms"):
        (root / f"apps/landing/content/{lang}/changelog/v1.2.0.md").unlink()
        _write_entry(root, lang, "v1.0.0", "2026-11-28")

    assert "release:check: 1.1.0 appears after 1.0.0" in release.check(root)


@pytest.mark.spec("DEV-REL-004")
def test_check_reports_a_duplicate_version(tmp_path: Path) -> None:
    changelog = CHANGELOG.replace("## [1.1.0] - 2026-11-27", "## [1.2.0] - 2026-11-28")
    root = _project(tmp_path, changelog)
    for lang in ("en", "ms"):
        (root / f"apps/landing/content/{lang}/changelog/v1.1.0.md").unlink()

    assert "release:check: 1.2.0 appears more than once" in release.check(root)


@pytest.mark.spec("DEV-REL-004")
def test_check_reports_a_heading_that_is_not_semver(tmp_path: Path) -> None:
    root = _project(tmp_path, CHANGELOG + "\n## [1.0] - 2026-11-20\n\n- Old.\n")

    assert any("release:check:" in e and "[1.0]" in e for e in release.check(root))


@pytest.mark.spec("DEV-REL-004")
@pytest.mark.parametrize("empty", ["title", "badge", "body"])
def test_check_reports_an_empty_field(tmp_path: Path, empty: str) -> None:
    root = _project(tmp_path)
    fields = {"title": "Launch ms", "badge": "Launch", "body": "Landing summary ms."}
    fields[empty] = ""
    _write_entry(root, "ms", "v1.2.0", "2026-11-28", **fields)

    assert f"release:check: v1.2.0 ms {empty} is empty" in release.check(root)


@pytest.mark.spec("DEV-REL-005")
def test_the_full_gate_and_ci_run_release_check() -> None:
    tasks = tomllib.loads((REPO / "mise.toml").read_text())["tasks"]

    assert "release:check" in tasks["check"]["depends"]
    assert "scripts/release.py check" in tasks["release:check"]["run"]
    ci = yaml.safe_load((REPO / ".github/workflows/ci.yml").read_text())
    steps = ci["jobs"]["spec-contract"]["steps"]
    assert "if" not in ci["jobs"]["spec-contract"]
    assert any(step.get("run") == "mise run release:check" and "if" not in step for step in steps)


# --- publish ----------------------------------------------------------------------


@pytest.mark.spec("DEV-REL-006")
def test_publish_plans_a_release_for_an_untagged_version(tmp_path: Path) -> None:
    root = _project(tmp_path)

    plan = release.plan_publish(root, "abc123", FakeGit(tags={"v1.1.0"}))

    assert isinstance(plan, release.CreateRelease)
    assert plan.tag == "v1.2.0"
    assert plan.sha == "abc123"
    assert plan.title == "v1.2.0 — Launch en"
    assert "Landing summary en." in plan.notes
    assert "- Landing site." in plan.notes
    assert "Fix summary" not in plan.notes
    assert "/compare/v1.1.0...v1.2.0" in plan.notes


@pytest.mark.spec("DEV-REL-006")
def test_publish_cli_writes_the_notes_and_the_step_outputs(tmp_path: Path) -> None:
    root = _project(tmp_path)
    notes = tmp_path / "notes.md"
    output = tmp_path / "github_output"

    code = release.cli(
        ["publish", "--sha", "abc123", "--notes-file", str(notes), "--github-output", str(output)],
        root=root,
        today=TODAY,
        git=FakeGit(tags={"v1.1.0"}),
    )

    assert code == 0
    assert "Landing summary en." in notes.read_text()
    assert output.read_text().splitlines() == [
        "create=true",
        "tag=v1.2.0",
        "title=v1.2.0 — Launch en",
    ]


@pytest.mark.spec("DEV-REL-006")
def test_release_workflow_tags_the_pushed_commit_with_the_planned_notes() -> None:
    text = (REPO / ".github/workflows/release.yml").read_text()
    workflow = yaml.safe_load(text)

    assert workflow[True]["push"]["branches"] == ["main"]
    assert "workflow_dispatch" in workflow[True]
    assert "scripts/release.py publish" in text
    assert re.search(r'gh release create "\$TAG"[^\n]*--target "\$SHA"[^\n]*--notes-file', text)
    assert "${{" not in "".join(
        line
        for line in text.splitlines()
        if "gh release create" in line or "release.py publish" in line
    )


@pytest.mark.spec("DEV-REL-007")
def test_publish_does_nothing_when_the_newest_tag_exists(tmp_path: Path) -> None:
    root = _project(tmp_path)
    output = tmp_path / "github_output"
    git = FakeGit(tags={"v1.1.0", "v1.2.0"})

    plan = release.plan_publish(root, "abc123", git)
    code = release.cli(
        [
            "publish",
            "--sha",
            "abc123",
            "--notes-file",
            str(tmp_path / "n.md"),
            "--github-output",
            str(output),
        ],
        root=root,
        today=TODAY,
        git=git,
    )

    assert isinstance(plan, release.NoOp)
    assert code == 0
    assert output.read_text().splitlines() == ["create=false"]
    assert git.created == []


@pytest.mark.spec("DEV-REL-007")
def test_release_workflow_only_creates_when_planned_and_never_moves_tags() -> None:
    text = (REPO / ".github/workflows/release.yml").read_text()
    workflow = yaml.safe_load(text)
    steps = workflow["jobs"]["release"]["steps"]

    create = next(step for step in steps if "gh release create" in step.get("run", ""))
    assert "create == 'true'" in create["if"]
    assert not re.search(r"--force|tag -d|tag --delete|git push[^\n]*--delete|-f\b", text)


@pytest.mark.spec("DEV-REL-008")
def test_release_workflow_grants_write_only_to_the_release_job_and_pins_actions() -> None:
    text = (REPO / ".github/workflows/release.yml").read_text()
    workflow = yaml.safe_load(text)

    assert workflow["permissions"] == {"contents": "read"}
    for name, job in workflow["jobs"].items():
        permissions = job.get("permissions", {})
        if name == "release":
            assert permissions == {"contents": "write"}
        else:
            assert "write" not in permissions.values()
    uses = re.findall(r"uses:\s*(\S+)", text)
    assert uses
    for ref in uses:
        assert re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", ref), ref


# --- backfill ---------------------------------------------------------------------


@pytest.mark.spec("DEV-REL-009")
def test_backfill_tags_the_mapped_commits_once() -> None:
    git = FakeGit()
    github = FakeGitHub()

    first = release.backfill(REPO, git, github)
    second = release.backfill(REPO, git, github)

    assert first == ["v1.0.0", "v1.1.0", "v1.2.0"]
    assert git.created == [
        ("v1.0.0", "f9c41faf839811bd71f791e94792599a21569ec2"),
        ("v1.1.0", "ea6bf79e0b8ddb54f6afb485538e41d6ed07dee8"),
        ("v1.2.0", "1277c3c4188491123222fcc1b47efe8789e855c7"),
    ]
    assert git.pushed == ["v1.0.0", "v1.1.0", "v1.2.0"]
    assert set(github.releases) == {"v1.0.0", "v1.1.0", "v1.2.0"}
    assert "/compare/v1.1.0...v1.2.0" in github.releases["v1.2.0"][2]
    assert second == []
    assert len(git.created) == 3


@pytest.mark.spec("DEV-REL-009")
def test_backfill_versions_and_dates_match_the_changelog() -> None:
    released = dict(release.released_versions((REPO / "CHANGELOG.md").read_text()))

    for version, sha, day in release.BACKFILL:
        assert released[release.parse_version(version)] == day
        # CI checks out one commit, so the older commits are present only in a full clone.
        known = subprocess.run(
            ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
            cwd=REPO,
            env=_env(),
            capture_output=True,
        )
        if known.returncode == 0:
            assert _git(REPO, "log", "-1", "--format=%ad", "--date=short", sha) == day


# --- docs -------------------------------------------------------------------------


@pytest.mark.spec("DEV-REL-010")
def test_docs_describe_the_release_tasks() -> None:
    reference = (REPO / "docs/reference/cli-and-tasks.md").read_text()
    howto = REPO / "docs/how-to/cut-a-release.md"
    agents = (REPO / "AGENTS.md").read_text()

    for task in ("`release", "`release:check`", "`release:backfill`"):
        assert task in reference
    assert howto.exists()
    assert "mise run release" in howto.read_text()
    commands = agents.split("\n## Commands", 1)[1].split("\n## ", 1)[0]
    assert "mise run release <x.y.z>" in commands
    done = agents.split("\n## Definition of done", 1)[1].split("\n## ", 1)[0]
    assert "mise run release" in done
    tasks = tomllib.loads((REPO / "mise.toml").read_text())["tasks"]
    assert {"release", "release:check", "release:backfill"} <= set(tasks)
