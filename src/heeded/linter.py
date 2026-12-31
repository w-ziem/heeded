"""Problems in setup files that show without running an agent."""

import io
from dataclasses import dataclass, field
from pathlib import Path

from heeded.finding import Finding
from heeded.setup_file import Inventory


@dataclass
class LintResult:
    findings: list[Finding] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def lint(inventory: Inventory, start: Path) -> LintResult:
    return LintResult(warnings=list(inventory.warnings))


def paths_in(text: str) -> list[(int, str)]:
    """(line number, path) for every path in backticks only. TODO: imports @ and links"""
    line_counter = 1
    inside_code_block = False
    paths_found = list()
    for line in io.StringIO(text):
        # detect code blocks
        if "```" in line:
            inside_code_block = not inside_code_block
            line_counter += 1
            continue

        # backticks
        if "`" in line and not inside_code_block:
            start = line.find("`") + 1
            path = line[start : line.find("`", start)]
            paths_found.append((line_counter, path))

        # @ imports
        if "@" in line and not inside_code_block:
            start = line.find("@") + 1
            path = line[start:].split()[0]
            paths_found.append((line_counter, path))

        line_counter += 1
    return paths_found
