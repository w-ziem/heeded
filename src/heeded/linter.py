"""Problems in setup files that show without running an agent."""

import json
import os
import re
import shlex
import shutil
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

from heeded.claude_code import CAPABILITIES, CODE_SPAN, IMPORT, without_fences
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

# No dot: `export.mjs --all` names a file. The length limit keeps a pasted token out of
# the report.
PROGRAM = re.compile(r"[a-z][a-z0-9_-]{0,30}")
# shutil.which does not see these.
SHELL_BUILTINS = set(
    """
    alias bg bind break builtin case cd command continue declare dir do echo eval exec
    exit export fg for function getopts hash help history if jobs local popd printf
    pushd read readonly return set shift source test time times trap type typeset ulimit
    umask unalias unset until wait while
    """.split()  # noqa: SIM905
)
SCRIPT = re.compile(r"\.(py|sh|bash|js|mjs|cjs|ts|ps1|rb|pl|bat|cmd)$", re.IGNORECASE)
MAKEFILES = ("GNUmakefile", "makefile", "Makefile")
MAKE_TARGETS = re.compile(r"^([^\s:#=][^:=#]*?)\s*::?(?!=)", re.MULTILINE)


@dataclass
class LintResult:
    findings: list[Finding] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    hooks: int = 0
    skipped_hooks: int = 0


def lint(inventory: Inventory, start: Path) -> LintResult:
    result = LintResult(warnings=list(inventory.warnings))
    names = _setup_names(inventory)
    for file in inventory.files:
        if file.source not in OWN_SOURCES:
            continue
        try:
            text = file.path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as error:
            result.warnings.append(f"{file.path}: {error.strerror or 'cannot read'}")
            continue
        if file.kind == "settings":
            _check_hooks(file, text, start, result)
        else:
            result.findings += check_paths(file, text, inventory.repo)
            result.findings += check_commands(file, text, inventory.repo, names)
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


# Commands


def check_commands(
    file: SetupFile, text: str, repo: Path | None, setup_names: set[str]
) -> list[Finding]:
    bases = _bases(file, repo)
    commands = [
        (line, span.split())
        for line, span in dict.fromkeys(_code_spans(without_fences(text)))
        if len(span.split()) > 1 and PROGRAM.fullmatch(span.split()[0])
    ]
    # `new change` in a file that also has `openspec new change` is a shortened form.
    subcommands = {words[1] for _, words in commands if shutil.which(words[0])}
    not_programs = SHELL_BUILTINS | setup_names | subcommands

    findings = []
    for line, words in commands:
        subject = f"{short_path(file.path)}:{line}"
        program = words[0]
        if program not in not_programs and not shutil.which(program):
            findings.append(
                Finding(
                    subject,
                    f"{program} is not in PATH",
                    "Install the program or correct the command.",
                )
            )
        if script := _missing_script(words, bases):
            findings.append(
                Finding(
                    subject,
                    f"{script} is not defined in this project",
                    "Correct the name or remove the command.",
                )
            )
    return findings


def _setup_names(inventory: Inventory) -> set[str]:
    """Skills, commands and agents: `my-skill add-auth` does not run a program."""
    return {
        file.path.parent.name if file.kind == "skill" else file.path.stem
        for file in inventory.files
        if file.kind in CAPABILITIES
    }


def _missing_script(words: list[str], bases: list[Path]) -> str | None:
    """`npm run X` or `make X` when the project has no X."""
    if words[:2] == ["npm", "run"] and len(words) > 2:
        prefix, name, defined = "npm run", words[2], _npm_scripts(bases)
    elif words[0] == "make":
        prefix, name, defined = "make", words[1], _make_targets(bases)
    else:
        return None
    if defined is None or name in defined or not re.fullmatch(r"\w[\w:./-]*", name):
        return None
    return f"{prefix} {name}"


def _npm_scripts(bases: list[Path]) -> set[str] | None:
    """Scripts from every package.json, or None when they cannot be known."""
    files = [base / "package.json" for base in bases]
    files = [file for file in files if file.is_file()]
    scripts: set[str] = set()
    for file in files:
        try:
            scripts |= json.loads(file.read_text(encoding="utf-8-sig"))[
                "scripts"
            ].keys()
        except KeyError:
            continue
        except (OSError, ValueError, TypeError, AttributeError):
            return None
    return scripts if files else None


def _make_targets(bases: list[Path]) -> set[str] | None:
    """Targets from every Makefile, or None when they cannot be known."""
    files = [base / name for base in bases for name in MAKEFILES]
    files = [file for file in files if file.is_file()]
    targets: set[str] = set()
    for file in files:
        try:
            text = file.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            return None
        # Included files and pattern or computed targets can define any name.
        if re.search(r"^\s*[-s]?include\b", text, re.MULTILINE):
            return None
        names = " ".join(MAKE_TARGETS.findall(text))
        if "%" in names or "$" in names:
            return None
        targets |= set(names.split())
    return targets if files else None


# Hooks


def _check_hooks(file: SetupFile, text: str, start: Path, result: LintResult) -> None:
    project = start if file.source == "user" else file.path.parent.parent
    for hook in _command_hooks(text):
        result.hooks += 1
        scripts = _hook_scripts(hook)
        missing = [s for s in scripts if _script_is_missing(s, project)]
        if not missing and (not scripts or any("$" in _expand(s, "") for s in scripts)):
            result.skipped_hooks += 1
        for script in missing:
            # Only the script: the rest of the command may hold a secret.
            result.findings.append(
                Finding(
                    short_path(file.path),
                    f"hook script {script} does not exist",
                    "Correct the path or remove the hook.",
                )
            )


def _command_hooks(text: str) -> list[dict]:
    """Hooks that run a command. A malformed part is ignored, like in Claude Code."""
    try:
        events = json.loads(text)["hooks"].values()
    except (ValueError, KeyError, TypeError, AttributeError):
        return []  # invalid JSON is already a scan warning
    groups = [g for event in events if isinstance(event, list) for g in event]
    hooks = [g.get("hooks") for g in groups if isinstance(g, dict)]
    return [
        hook
        for group in hooks
        if isinstance(group, list)
        for hook in group
        if isinstance(hook, dict) and isinstance(hook.get("command"), str)
    ]


def _hook_scripts(hook: dict) -> list[str]:
    """Script paths in a hook, or nothing when the command is not a simple one."""
    command, args = hook["command"], hook.get("args")
    if isinstance(args, list):
        words = [command, *(arg for arg in args if isinstance(arg, str))]
    else:
        # The shell decides what a backslash, a new line or `...` means.
        if re.search(r"[\\\n`]|\$\(", command):
            return []
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        lexer.commenters = ""
        try:
            words = list(lexer)
        except ValueError:
            return []
        if any(word and set(word) <= set("();<>|&") for word in words):
            return []
    # The program itself can be a script without an extension.
    program = [w for w in words[:1] if "/" in w and not SCRIPT.search(w)]
    scripts = [w for w in words if SCRIPT.search(w) and not re.search(r"^-|\s-", w)]
    return program + scripts[:1]


def _expand(script: str, project: Path | str) -> str:
    return re.sub(
        r"\$(\{CLAUDE_PROJECT_DIR\}|CLAUDE_PROJECT_DIR\b)",
        lambda _: str(project),
        script,
    )


def _script_is_missing(script: str, project: Path) -> bool:
    path = _expand(script, project)
    return "$" not in path and _is_missing(path, [project])
