"""Operations commands (`marginalia`)."""

import typer
import uvicorn

from marginalia.api.app import create_app
from marginalia.core.settings import get_settings

app = typer.Typer(help="Marginalia: operations commands.", no_args_is_help=True)


@app.callback()
def _callback() -> None:
    """Marginalia: operations commands."""


@app.command()
def api(host: str = "0.0.0.0", port: int = 8000) -> None:
    """Run the HTTP API (FastAPI)."""
    uvicorn.run(create_app(get_settings()), host=host, port=port)


if __name__ == "__main__":
    app()
