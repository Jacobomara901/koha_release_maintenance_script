from pathlib import Path

import click

from .config import Config
from .syncer import KohaSyncer


@click.command()
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True, path_type=Path),
    default="config.toml",
    help="Path to config file (default: config.toml)",
)
@click.option(
    "--start",
    "-s",
    type=str,
    default=None,
    help="Starting commit SHA (for first run or reset)",
)
@click.option(
    "--dry-run",
    "-n",
    is_flag=True,
    default=False,
    help="Don't actually create tasks, just print what would be done",
)
def main(config: Path, start: str | None, dry_run: bool) -> None:
    try:
        cfg = Config.from_file(config)
    except FileNotFoundError:
        raise click.ClickException(
            f"Config file not found: {config}\n"
            "Copy config.example.toml to config.toml and fill in your values."
        )
    except ValueError as e:
        raise click.ClickException(str(e))

    if dry_run:
        cfg.sync.dry_run = True

    syncer = KohaSyncer(cfg)
    result = syncer.sync(start_commit=start)

    if result.error:
        raise click.ClickException(result.error)

    click.echo(f"Todoist Synced: {result.synced_count} commits")


if __name__ == "__main__":
    main()
