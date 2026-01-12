from dataclasses import dataclass, field
from pathlib import Path
from typing import Self
import os
import tomllib


@dataclass
class TodoistConfig:
    api_key: str
    project_id: str
    priority: int = 4
    due_string: str = "next Monday"
    due_lang: str = "en"


@dataclass
class GitConfig:
    koha_clone_path: Path
    remote: str = "origin"
    branch: str = "main"
    checkpoint_file: Path = field(default_factory=lambda: Path(".last_sync_commit"))


@dataclass
class LinksConfig:
    bugzilla_url: str = (
        "https://bugs.koha-community.org/bugzilla3/show_bug.cgi?id={bug_id}"
    )
    commit_url: str = "https://gitlab.com/openfifth/Koha/commit/{commit_id}"


@dataclass
class SyncConfig:
    delay_seconds: float = 1.0
    dry_run: bool = False


@dataclass
class Config:
    todoist: TodoistConfig
    git: GitConfig
    links: LinksConfig
    sync: SyncConfig

    @classmethod
    def from_file(cls, path: Path) -> Self:
        with open(path, "rb") as f:
            data = tomllib.load(f)

        api_key = data.get("todoist", {}).get("api_key") or os.environ.get(
            "TODOIST_API_KEY"
        )
        if not api_key:
            raise ValueError(
                "Todoist API key must be set in config or TODOIST_API_KEY environment variable"
            )

        project_id = data.get("todoist", {}).get("project_id")
        if not project_id:
            raise ValueError("Todoist project_id must be set in config")

        koha_clone_path = data.get("git", {}).get("koha_clone_path")
        if not koha_clone_path:
            raise ValueError("git.koha_clone_path must be set in config")

        todoist_data = data.get("todoist", {})
        git_data = data.get("git", {})
        links_data = data.get("links", {})
        sync_data = data.get("sync", {})

        checkpoint_raw = git_data.get("checkpoint_file", ".last_sync_commit")
        checkpoint_path = Path(checkpoint_raw).expanduser()
        if not checkpoint_path.is_absolute():
            checkpoint_path = path.parent / checkpoint_path

        return cls(
            todoist=TodoistConfig(
                api_key=api_key,
                project_id=str(project_id),
                priority=todoist_data.get("priority", 4),
                due_string=todoist_data.get("due_string", "next Monday"),
                due_lang=todoist_data.get("due_lang", "en"),
            ),
            git=GitConfig(
                koha_clone_path=Path(koha_clone_path).expanduser(),
                remote=git_data.get("remote", "origin"),
                branch=git_data.get("branch", "main"),
                checkpoint_file=checkpoint_path,
            ),
            links=LinksConfig(
                bugzilla_url=links_data.get("bugzilla_url", LinksConfig.bugzilla_url),
                commit_url=links_data.get("commit_url", LinksConfig.commit_url),
            ),
            sync=SyncConfig(
                delay_seconds=sync_data.get("delay_seconds", 1.0),
                dry_run=sync_data.get("dry_run", False),
            ),
        )
