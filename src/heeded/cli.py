import typer

app = typer.Typer()


@app.callback()
def main() -> None:
    pass


@app.command()
def scan() -> None:
    print('Performing scan')