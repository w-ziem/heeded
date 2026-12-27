import json
import sys
from pathlib import Path

import pytest

from heeded import claude_code


class Setup:
    """An invented home folder with a repo inside, as on a real machine."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.user = root / ".claude"
        self.repo = root / "code" / "repo"
        self.managed = root / "managed"
        (self.repo / ".git").mkdir(parents=True)

    def write(self, path: str, content: str | dict | list = "text") -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        text = content if isinstance(content, str) else json.dumps(content)
        target.write_text(text, encoding="utf-8")
        return target

    def link(self, path: str, target: str) -> None:
        link = self.root / path
        link.parent.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            # Unlike a symlink, a junction needs no administrator rights.
            import _winapi

            # A junction needs an existing target, so a broken one is made in two steps.
            folder = self.root / target
            missing = not folder.exists()
            folder.mkdir(parents=True, exist_ok=True)
            _winapi.CreateJunction(str(folder), str(link))
            if missing:
                folder.rmdir()
        else:
            link.symlink_to(self.root / target, target_is_directory=True)

    def scan(self, start: str = "code/repo") -> claude_code.Inventory:
        return claude_code.scan(self.root / start, self.user, self.managed)

    def found(self, start: str = "code/repo") -> dict[str, tuple[str, str, str]]:
        """Path relative to the invented home -> (source, kind, load)."""
        return {
            f.path.relative_to(self.root).as_posix(): (f.source, f.kind, f.load)
            for f in self.scan(start).files
        }


@pytest.fixture
def setup(tmp_path, monkeypatch):
    # tmp_path usually sits below the real home folder. Without this limit the walk up
    # would read the real ~/.claude.
    ancestors = claude_code._ancestors
    monkeypatch.setattr(
        claude_code,
        "_ancestors",
        lambda start: [d for d in ancestors(start) if d.is_relative_to(tmp_path)],
    )
    return Setup(tmp_path)
