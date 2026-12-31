import sys
from pathlib import Path

import typer

from heeded import claude_code, linter
from heeded.setup_file import short_path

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
                short_path(f.path),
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

    _print_warnings(inventory.warnings)


@app.command()
def lint() -> None:
    """Report broken references in your own setup files."""
    sys.stdout.reconfigure(errors="replace")

    start = Path.cwd()
    inventory = claude_code.scan(start)
    result = linter.lint(inventory, start)
    for finding in result.findings:
        typer.echo(finding.subject)
        typer.echo(f"  {finding.evidence}")
        typer.echo(f"  {finding.action}\n")

    if not inventory.files:
        typer.echo("No setup files found.")
    elif result.findings:
        typer.echo(f"{len(result.findings)} findings")
    else:
        typer.echo("No findings.")
    if result.skipped_hooks:
        typer.echo(f"Skipped hooks: {result.skipped_hooks} of {result.hooks}")
    _print_warnings(result.warnings)


def _print_warnings(warnings: list[str]) -> None:
    if warnings:
        typer.echo("\nWarnings:")
        for warning in warnings:
            typer.echo(f"  {warning}")
