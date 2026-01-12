import re
import time
from dataclasses import dataclass

from git import Repo
from todoist_api_python.api import TodoistAPI

from .config import Config

BUG_PATTERN = re.compile(r"Bug (\d+)")


@dataclass
class SyncResult:
    synced_count: int
    last_commit: str | None
    error: str | None = None


class KohaSyncer:
    def __init__(self, config: Config):
        self.config = config
        self.api = TodoistAPI(config.todoist.api_key)
        self.repo = Repo(config.git.koha_clone_path)

    def get_last_synced_commit(self) -> str | None:
        checkpoint = self.config.git.checkpoint_file
        if checkpoint.exists():
            return checkpoint.read_text().strip() or None
        return None

    def save_checkpoint(self, commit_sha: str) -> None:
        self.config.git.checkpoint_file.write_text(commit_sha)

    def enrich_summary(self, summary: str, commit_sha: str) -> str:
        enriched = summary

        bug_match = BUG_PATTERN.search(summary)
        if bug_match:
            bug_id = bug_match.group(1)
            bugzilla_link = self.config.links.bugzilla_url.format(bug_id=bug_id)
            enriched += f" [(Bugzilla)]({bugzilla_link})"

        commit_link = self.config.links.commit_url.format(commit_id=commit_sha)
        enriched += f" [(Commit)]({commit_link})"

        return enriched

    def get_commits_to_sync(self, start_commit: str | None) -> list[tuple[str, str]]:
        remote = self.config.git.remote
        branch = self.config.git.branch

        print(f"Fetching from {remote}...")
        self.repo.remotes[remote].fetch()

        if start_commit is None:
            raise ValueError(
                "No checkpoint found and no --start commit specified. "
                "Use --start <commit-sha> to bootstrap."
            )

        remote_branch = f"{remote}/{branch}"
        commit_range = f"{start_commit}..{remote_branch}"
        commits = list(self.repo.iter_commits(commit_range))
        commits.reverse()

        return [
            (
                c.hexsha,
                c.summary.decode() if isinstance(c.summary, bytes) else c.summary,
            )
            for c in commits
        ]

    def create_task(self, content: str, commit_sha: str, summary: str) -> bool:
        if self.config.sync.dry_run:
            print(f"[DRY RUN] {commit_sha[:8]} - {summary}")
            return True

        try:
            self.api.add_task(
                content=content,
                project_id=self.config.todoist.project_id,
                priority=self.config.todoist.priority,
                due_string=self.config.todoist.due_string,
                due_lang=self.config.todoist.due_lang,
            )
            print(f"{commit_sha[:8]} - {summary}")
            return True
        except Exception as e:
            print(f"Error creating task for {commit_sha[:8]}: {e}")
            return False

    def sync(self, start_commit: str | None = None) -> SyncResult:
        last_synced = start_commit or self.get_last_synced_commit()

        try:
            commits = self.get_commits_to_sync(last_synced)
        except ValueError as e:
            return SyncResult(synced_count=0, last_commit=None, error=str(e))

        if not commits:
            print("No new commits to sync.")
            return SyncResult(synced_count=0, last_commit=last_synced)

        synced_count = 0
        last_successful_commit = None

        for commit_sha, summary in commits:
            enriched = self.enrich_summary(summary, commit_sha)

            if not self.create_task(enriched, commit_sha, summary):
                return SyncResult(
                    synced_count=synced_count,
                    last_commit=last_successful_commit,
                    error=f"Failed to create task for commit {commit_sha}",
                )

            last_successful_commit = commit_sha
            if not self.config.sync.dry_run:
                self.save_checkpoint(commit_sha)
            synced_count += 1

            if synced_count < len(commits):
                time.sleep(self.config.sync.delay_seconds)

        return SyncResult(synced_count=synced_count, last_commit=last_successful_commit)
