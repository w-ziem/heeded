from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class SetupFile:
    harness: str
    source: str
    kind: str
    path: Path
    chars: int
    lines: int
    load: str


@dataclass
class Inventory:
    files: list[SetupFile] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    repo: Path | None = None


def short_path(path: Path) -> str:
    home = Path.home()
    return (
        f"~/{path.relative_to(home).as_posix()}"
        if path.is_relative_to(home)
        else str(path)
    )
