# Koha Release Sync

Sync Koha git commits to Todoist for release maintenance tracking.

## Setup

```bash
cp config.example.toml config.toml
# Edit config.toml with your values
uv sync
```

## Usage

```bash
# First run - specify starting commit
uv run koha-sync --start <commit-sha>

# Subsequent runs
uv run koha-sync

# Dry run
uv run koha-sync --dry-run
```
