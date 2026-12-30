import sys
from pathlib import Path

import typer

from heeded import claude_code
from heeded import linter

app = typer.Typer()

COLUMNS = ("harness", "source", "kind", "load", "chars", "lines", "path")


@app.callback()
def main() -> None:
    pass


@app.command()
def scan() -> None:
    """List the setup files the agent sees when it starts in this folder."""
    # A path may hold characters the Windows console encoding lacks.
    sys.stdout.reconfigure(errors="replace")

    inventory = claude_code.scan(Path.cwd())
    if inventory.files:
        rows = [
            (
                f.harness,
                f.source,
                f.kind,
                f.load,
                str(f.chars),
                str(f.lines),
                _short(f.path),
            )
            for f in inventory.files
        ]
        widths = [max(map(len, column)) for column in zip(COLUMNS, *rows, strict=True)]
        for row in (COLUMNS, *rows):
            cells = [cell.ljust(w) for cell, w in zip(row, widths, strict=True)]
            typer.echo("  ".join(cells).rstrip())
        typer.echo(f"\n{len(rows)} files")
    else:
        typer.echo("No setup files found.")

    if inventory.warnings:
        typer.echo("\nWarnings:")
        for warning in inventory.warnings:
            typer.echo(f"  {warning}")


@app.command
def lint() -> None:
    inventory = claude_code.scan(Path.cwd())
    if not inventory.files :
        typer.echo("No setup files found.")
        exit(0)
    findings = linter.lint(inventory)
    if findings :
        typer.echo("todo: wyświetlić błędy")
    else :
        typer.echo("No lint findings in setup files.")



def _short(path: Path) -> str:
    home = Path.home()
    return (
        f"~/{path.relative_to(home).as_posix()}"
        if path.is_relative_to(home)
        else str(path)
    )
