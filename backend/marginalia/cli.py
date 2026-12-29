"""Operations commands (`marginalia`)."""

import typer
import uvicorn

from marginalia.api.app import create_app
from marginalia.core.migrations import migrate as run_migrations
from marginalia.core.settings import get_settings

app = typer.Typer(help="Marginalia: operations commands.", no_args_is_help=True)


@app.callback()
def _callback() -> None:
    """Marginalia: operations commands."""
    # Typer collapses a single-command app into a default command (no subcommand name
    # needed); this callback keeps `marginalia api` requiring "api" as more commands land.


@app.command()
def api(host: str = "0.0.0.0", port: int = 8000) -> None:
    """Run the HTTP API (FastAPI)."""
    uvicorn.run(create_app(get_settings()), host=host, port=port)


@app.command()
def migrate() -> None:
    """Apply pending Postgres migrations (`backend/migrations/*.sql`)."""
    applied = run_migrations(get_settings().database_url)
    if applied:
        typer.echo(f"Applied: {', '.join(applied)}")
    else:
        typer.echo("Already up to date.")


if __name__ == "__main__":
    app()
