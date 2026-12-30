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
    repo: Path
    files: list[SetupFile] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
