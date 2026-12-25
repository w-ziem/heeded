"""Which setup files Claude Code sees when it starts in a given folder."""

import json
import os
import re
import sys
from pathlib import Path

from heeded.setup_file import Inventory, SetupFile

# What a `.claude` folder can hold: name, kind, when the agent sees it.
LOCATIONS = (
    ("CLAUDE.md", "instructions", "start"),
    ("rules", "rule", "start"),
    ("settings.json", "settings", "indirect"),
)


def scan(
    start: Path, user_dir: Path | None = None, managed_dir: Path | None = None
) -> Inventory:
    scanner = _Scanner(
        Path(os.path.abspath(start)),
        user_dir or _default_user_dir(),
        managed_dir or _default_managed_dir(),
    )
    scanner.run()
    return Inventory(list(scanner.files.values()), scanner.warnings)


class _Scanner:
    def __init__(self, start: Path, user_dir: Path, managed_dir: Path) -> None:
        self.start = start
        self.user_dir = user_dir
        self.managed_dir = managed_dir
        self.files: dict[Path, SetupFile] = {}
        self.warnings: list[str] = []

    def run(self) -> None:
        self.add(self.managed_dir / "CLAUDE.md", "managed", "instructions", "start")
        self.claude_dir(self.user_dir, "user")
        self.settings()

    # Reading

    def add(self, path: Path, source: str, kind: str, load: str) -> None:
        if path in self.files:
            return
        if not os.path.isfile(path):
            if os.path.lexists(path) and not os.path.exists(path):
                self.warn(path, "broken link")
            return
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as error:
            self.warn(path, error.strerror or "cannot read")
            return

        header = _frontmatter(text)
        if kind == "rule" and "paths" in header:
            load = "on_demand"

        self.files[path] = SetupFile(
            "claude", source, kind, path, len(text), len(text.splitlines()), load
        )

    def markdown(self, path: Path, source: str, kind: str, load: str) -> None:
        """Add one .md file, or every .md file in a folder, following links."""
        if os.path.isfile(path):
            self.add(path, source, kind, load)
            return
        seen = {os.path.realpath(path)}
        for folder, subfolders, names in os.walk(
            path, followlinks=True, onerror=self.walk_error
        ):
            for name in sorted(names):
                if name.endswith(".md"):
                    self.add(Path(folder, name), source, kind, load)
            unseen = []
            for name in sorted(subfolders):
                real = os.path.realpath(os.path.join(folder, name))
                if real not in seen:
                    seen.add(real)
                    unseen.append(name)
            subfolders[:] = unseen

    def read_json(self, path: Path) -> dict:
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except OSError as error:
            self.warn(path, error.strerror or "cannot read")
            return {}
        except ValueError:
            self.warn(path, "not valid JSON")
            return {}
        if not isinstance(data, dict):
            self.warn(path, "unknown format")
            return {}
        return data

    def warn(self, path: Path | str, reason: str) -> None:
        self.warnings.append(f"{path}: {reason}")

    def walk_error(self, error: OSError) -> None:
        if not isinstance(error, (FileNotFoundError, NotADirectoryError)):
            self.warn(error.filename, error.strerror or "cannot read")

    # Managed and user levels

    def claude_dir(
        self,
        folder: Path,
        source: str,
    ) -> None:
        for name, kind, load in LOCATIONS:
            if kind in {"instructions", "settings"}:
                self.add(folder / name, source, kind, load)
            else:
                self.markdown(folder / name, source, kind, load)

    def settings(self) -> None:
        """List settings files, weakest first."""
        managed = [
            self.managed_dir / "managed-settings.json",
            *sorted((self.managed_dir / "managed-settings.d").glob("*.json")),
        ]
        for path, source in [
            (self.user_dir / "settings.json", "user"),
            *((path, "managed") for path in managed),
        ]:
            self.add(path, source, "settings", "indirect")
            if path in self.files:
                self.read_json(path)


def _default_user_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def _default_managed_dir() -> Path:
    if sys.platform == "win32":
        return Path("C:/Program Files/ClaudeCode")
    if sys.platform == "darwin":
        return Path("/Library/Application Support/ClaudeCode")
    return Path("/etc/claude-code")


def _frontmatter(text: str) -> dict[str, str]:
    """Top-level keys of the YAML header. Nested values are not needed here."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    keys = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return keys
        if match := re.match(r"([\w-]+):(?:\s+(.*))?$", line):
            keys[match[1]] = (match[2] or "").split(" #")[0].strip().lower()
    return {}
