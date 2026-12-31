"""Problems in setup files that show without running an agent."""

import os
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

from heeded.claude_code import CODE_SPAN, IMPORT, without_fences
from heeded.finding import Finding
from heeded.setup_file import Inventory, SetupFile, short_path

# Plugins and claude.ai are left out: the user cannot fix their files.
OWN_SOURCES = {"user", "project", "local"}

LINK = re.compile(r"\]\(\s*<?([^)\s>]+)")
URL = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]+:|//")  # two letters, so C:/ is a path
PLACEHOLDER = re.compile(r"[*<>{}$]")
EXTENSION = re.compile(r"[^/]\.[a-zA-Z]\w*$")
# src/a.py:42 and tests/test_a.py::test_b point inside a file.
INSIDE_FILE = re.compile(r"(::.*|:\d+(-\d+)?)$")


@dataclass
class LintResult:
    findings: list[Finding] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def lint(inventory: Inventory, start: Path) -> LintResult:
    result = LintResult(warnings=list(inventory.warnings))
    for file in inventory.files:
        if file.source not in OWN_SOURCES:
            continue
        try:
            text = file.path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as error:
            result.warnings.append(f"{file.path}: {error.strerror or 'cannot read'}")
            continue
        if file.kind != "settings":
            result.findings += check_paths(file, text, inventory.repo)
    return result


# Paths


def check_paths(file: SetupFile, text: str, repo: Path | None) -> list[Finding]:
    bases = _bases(file, repo)
    return [
        Finding(
            f"{short_path(file.path)}:{line}",
            f"{path} does not exist",
            "Correct the path or remove the reference.",
        )
        for line, path in paths_in(text)
        if _is_missing(path, bases)
    ]


def paths_in(text: str) -> list[tuple[int, str]]:
    """(line number, path) for links, @imports and paths in backticks."""
    text = without_fences(text)
    found = [(line, s) for line, s in _code_spans(text) if _looks_like_path(s)]

    # Links and imports inside backticks are examples. Newlines stay, for line numbers.
    prose = CODE_SPAN.sub(lambda m: re.sub(r"[^\n]", " ", m[0]), text)
    for match in LINK.finditer(prose):
        target = unquote(re.split("[#?]", match[1])[0])
        if target and not URL.match(match[1]) and not PLACEHOLDER.search(target):
            found.append((_line_of(prose, match), target))
    for match in IMPORT.finditer(prose):
        target = match[1].replace("\\ ", " ").rstrip(".,;:!?)")
        # Without an extension it is rather a @person or an @npm/package.
        if EXTENSION.search(target) and not PLACEHOLDER.search(target):
            found.append((_line_of(prose, match), target))
    unique = dict.fromkeys((line, INSIDE_FILE.sub("", path)) for line, path in found)
    return sorted(unique)


def _code_spans(text: str) -> Iterator[tuple[int, str]]:
    for match in CODE_SPAN.finditer(text):
        yield _line_of(text, match), match[0].strip("`").strip()


def _line_of(text: str, match: re.Match) -> int:
    return text.count("\n", 0, match.start()) + 1


def _looks_like_path(span: str) -> bool:
    if re.search(r"\s", span) or PLACEHOLDER.search(span):
        return False
    if URL.match(span) or span.startswith("@") or "/" not in span:
        return False
    path = INSIDE_FILE.sub("", span)
    return path.endswith("/") or bool(EXTENSION.search(path))


def _bases(file: SetupFile, repo: Path | None) -> list[Path]:
    """Folders a relative path may start from.

    A user file serves every project, so its relative paths have no base to check.
    """
    if file.source == "user":
        return []
    return [file.path.parent, *([repo] if repo else [])]


def _is_missing(path: str, bases: list[Path]) -> bool:
    if path.startswith("~/"):
        return _absent(Path(os.path.expanduser(path)))
    if path.startswith("/") or re.match(r"[a-zA-Z]:", path):
        # A path from another system cannot be checked here.
        return Path(path).is_absolute() and _absent(Path(path))
    return bool(bases) and all(_absent(base / path) for base in bases)


def _absent(path: Path) -> bool:
    """Unlike not Path.exists(), a denied or malformed path does not count as absent."""
    try:
        os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        return True
    except (OSError, ValueError):
        return False
    return False
