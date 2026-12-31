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
    ("skills", "skill", "description"),
    ("commands", "command", "description"),
    ("agents", "agent", "description"),
    ("settings.json", "settings", "indirect"),
)
INSTRUCTIONS = {"instructions", "rule"}
CAPABILITIES = {"skill", "command", "agent"}
WITH_HEADER = CAPABILITIES | {"rule"}

# AGENTS.md counts only in the absence of these.
PROJECT_INSTRUCTIONS = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")

# .claude is read through LOCATIONS only: .claude/worktrees can hold whole repo copies.
NOT_WALKED = {".git", "node_modules", ".venv", ".claude"}

MAX_IMPORT_DEPTH = 4
# A code block fence, also inside a list item or a quote.
FENCE = re.compile(r"\s*(?:(?:>|[-*+]|\d+[.)])\s+)*(`{3,}|~{3,})(.*)")
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`)(?:(?!\n\s*\n).)+?(?<!`)\1(?!`)", re.DOTALL)
IMPORT = re.compile(r"(?<!\S)@((?:\\ |\S)+)")


def scan(
    start: Path, user_dir: Path | None = None, managed_dir: Path | None = None
) -> Inventory:
    scanner = _Scanner(
        Path(os.path.abspath(start)),
        user_dir or _default_user_dir(),
        managed_dir or _default_managed_dir(),
    )
    scanner.run()
    return Inventory(list(scanner.files.values()), scanner.warnings, scanner.repo)


class _Scanner:
    def __init__(self, start: Path, user_dir: Path, managed_dir: Path) -> None:
        self.start = start
        self.user_dir = user_dir
        self.managed_dir = managed_dir
        self.above = _ancestors(start)
        self.files: dict[Path, SetupFile] = {}
        self.texts: dict[Path, str] = {}  # instructions and rules, for their imports
        self.warnings: list[str] = []
        self.repo = next((d for d in self.above if self.exists(d / ".git")), None)

    def run(self) -> None:
        # Order matters: the first source to claim a path keeps it, so ~/.claude
        # stays "user" even when the walk up from the repo passes the home folder.
        self.add(self.managed_dir / "CLAUDE.md", "managed", "instructions", "start")
        self.claude_dir(self.managed_dir / ".claude", "managed", CAPABILITIES)
        self.claude_dir(self.user_dir, "user")
        self.project_above()
        self.project_below()
        self.imports()
        settings = self.settings()
        if settings.get("autoMemoryEnabled") is not False:
            self.memory()
        self.installed_plugins(settings["enabledPlugins"])
        self.synced_plugins(settings["enabledPlugins"])
        self.synced_skills()

    # Reading

    def add(self, path: Path, source: str, kind: str, load: str) -> None:
        if path in self.files:
            return
        if not self.exists(path) or not os.path.isfile(path):
            return
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as error:
            self.warn(path, error.strerror or "cannot read")
            return

        if kind in WITH_HEADER:
            header = _frontmatter(text)
            # Claude Code ignores an agent file without these two fields.
            if kind == "agent" and not {"name", "description"} <= header.keys():
                return
            load = _load_for(kind, header, load)

        self.files[path] = SetupFile(
            "claude", source, kind, path, len(text), len(text.splitlines()), load
        )
        if kind in INSTRUCTIONS:
            self.texts[path] = text

    def imports(self) -> None:
        """Follow @imports, after every file with its own place is listed.

        Files loaded at start go first and each round is one hop, so a file reached
        by two routes gets the earliest load and the shortest depth.
        """
        for load in ("start", "on_demand"):
            files = [self.files[path] for path in self.texts]
            files = [file for file in files if file.load == load]
            seen = {file.path for file in files}
            for _ in range(MAX_IMPORT_DEPTH):
                reached = []
                for file in files:
                    for target in _imports(self.texts[file.path], file.path.parent):
                        if target in seen:
                            continue
                        seen.add(target)
                        self.add(target, file.source, file.kind, load)
                        if target in self.texts:
                            reached.append(self.files[target])
                files = reached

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

    def skills(self, folder: Path, source: str, load: str) -> None:
        for child in self.children(folder):
            # Dot folders are Claude Code's trash; "synced" is read from its manifest.
            if child.name.startswith(".") or child.name == "synced":
                continue
            if self.exists(child):
                self.add(child / "SKILL.md", source, "skill", load)

    def exists(self, path: Path) -> bool:
        """Like Path.exists(), but reports a denied path or a broken link."""
        try:
            os.stat(path)
        except (FileNotFoundError, NotADirectoryError):
            if os.path.lexists(path):
                self.warn(path, "broken link")
            return False
        except OSError as error:
            self.warn(path, error.strerror or "cannot read")
            return False
        return True

    def children(self, folder: Path) -> list[Path]:
        try:
            return sorted(folder.iterdir())
        except OSError as error:
            self.walk_error(error)
            return []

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
        warning = f"{path}: {reason}"
        if warning not in self.warnings:
            self.warnings.append(warning)

    def walk_error(self, error: OSError) -> None:
        if not isinstance(error, (FileNotFoundError, NotADirectoryError)):
            self.warn(error.filename, error.strerror or "cannot read")

    # Managed, user and project levels

    def claude_dir(
        self,
        folder: Path,
        source: str,
        only: set[str] | None = None,
        load_override: str | None = None,
    ) -> None:
        """Add what a `.claude` folder holds, or `only` the given kinds of it."""
        for name, kind, default_load in LOCATIONS:
            if only is not None and kind not in only:
                continue
            load = load_override or default_load
            if kind == "skill":
                self.skills(folder / name, source, load)
            elif kind in {"instructions", "settings"}:
                self.add(folder / name, source, kind, load)
            else:
                self.markdown(folder / name, source, kind, load)

    def instructions(self, folder: Path, load: str) -> None:
        self.add(folder / "CLAUDE.md", "project", "instructions", load)
        self.claude_dir(folder / ".claude", "project", INSTRUCTIONS, load)
        self.add(folder / "CLAUDE.local.md", "local", "instructions", load)

    def agents_md(self, folder: Path, load: str) -> None:
        self.add(folder / "AGENTS.md", "project", "instructions", load)
        self.add(folder / ".claude" / "AGENTS.md", "project", "instructions", load)

    def project_above(self) -> None:
        for folder in reversed(self.above):
            self.instructions(folder, "start")
        self.uses_agents_md = not any(
            f.source in {"project", "local"} and f.kind == "instructions"
            for f in self.files.values()
        )
        if self.uses_agents_md:
            for folder in reversed(self.above):
                self.agents_md(folder, "start")

        # Skills, commands and agents are searched only up to the repo root.
        for folder in self.above:
            if folder == self.start or (self.repo and folder.is_relative_to(self.repo)):
                self.claude_dir(folder / ".claude", "project", CAPABILITIES)

    def project_below(self) -> None:
        for name, subfolders, files in os.walk(self.start, onerror=self.walk_error):
            folder = Path(name)
            has_setup = ".claude" in subfolders or any(
                f.startswith(("CLAUDE", "AGENTS")) for f in files
            )
            if folder != self.start and has_setup:
                self.instructions(folder, "on_demand")
                has_claude_md = any(
                    os.path.isfile(folder / name) for name in PROJECT_INSTRUCTIONS
                )
                if self.uses_agents_md and not has_claude_md:
                    self.agents_md(folder, "on_demand")
                self.skills(folder / ".claude" / "skills", "project", "on_demand")
            # os.walk skips symlinked folders here, but enters Windows junctions.
            subfolders[:] = sorted(
                d
                for d in subfolders
                if d not in NOT_WALKED and not os.path.isjunction(folder / d)
            )

    def settings(self) -> dict:
        """List settings files and merge the keys the scan needs, weakest first."""
        project = self.start / ".claude" / "settings.json"
        local = self.local_settings_dir() / ".claude" / "settings.local.json"
        managed = [
            self.managed_dir / "managed-settings.json",
            *sorted((self.managed_dir / "managed-settings.d").glob("*.json")),
        ]
        merged: dict = {}
        enabled: dict = {}
        for path, source in [
            (self.user_dir / "settings.json", "user"),
            (project, "project"),
            (local, "local"),
            *((path, "managed") for path in managed),
        ]:
            self.add(path, source, "settings", "indirect")
            if path not in self.files:
                continue
            data = self.read_json(path)
            merged |= data
            if isinstance(data.get("enabledPlugins"), dict):
                enabled |= data["enabledPlugins"]
        return merged | {"enabledPlugins": enabled}

    def local_settings_dir(self) -> Path:
        # Claude Code keeps this file at the repo root, except in these cases.
        if self.repo is None or os.name == "nt" or self.repo == Path.home():
            return self.start
        return self.main_checkout(self.repo)

    def main_checkout(self, repo: Path) -> Path:
        """The main checkout when `repo` is a git worktree, else `repo` itself."""
        git = repo / ".git"
        if not os.path.isfile(git):
            return repo
        try:
            text = git.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            self.warn(git, "cannot read")
            return repo
        target = text.removeprefix("gitdir:").strip()
        git_dir = Path(os.path.normpath(repo / target))
        return git_dir.parents[2] if git_dir.parent.name == "worktrees" else repo

    def memory(self) -> None:
        project = self.main_checkout(self.repo) if self.repo else self.start
        slug = re.sub(r"[^a-zA-Z0-9]", "-", str(project))
        folder = self.user_dir / "projects" / slug / "memory"
        self.add(folder / "MEMORY.md", "user", "memory", "start")
        self.markdown(folder, "user", "memory", "on_demand")

    # Plugins

    def installed_plugins(self, enabled: dict) -> None:
        path = self.user_dir / "plugins" / "installed_plugins.json"
        if not self.exists(path):
            return
        plugins = self.read_json(path).get("plugins", {})
        if not isinstance(plugins, dict):
            self.warn(path, "unknown format")
            return
        for plugin_id, installs in plugins.items():
            for install in installs if isinstance(installs, list) else [installs]:
                try:
                    root = Path(install["installPath"])
                    project = install.get("projectPath")
                    elsewhere = project and Path(project) not in (self.start, self.repo)
                except (AttributeError, KeyError, TypeError):
                    self.warn(path, f"unknown format of {plugin_id}")
                    continue
                if not elsewhere:
                    self.plugin(root, plugin_id.split("@")[0], plugin_id, enabled)

    def synced_plugins(self, enabled: dict) -> None:
        """Plugins downloaded from the claude.ai account. The layout is undocumented."""
        folder, entries = self.synced_entries("plugins")
        for entry in entries:
            try:
                generation = entry.get("generation", 1)
                suffix = f"~g{generation}" if generation > 1 else ""
                root = folder / (entry["name"] + suffix)
            except (AttributeError, KeyError, TypeError):
                self.warn(folder / "manifest.json", "unknown format of an entry")
                continue
            self.plugin(root, None, None, enabled)

    def synced_skills(self) -> None:
        folder, entries = self.synced_entries("skills")
        for entry in entries:
            try:
                path = folder / entry["name"] / "SKILL.md"
            except (KeyError, TypeError):
                self.warn(folder / "manifest.json", "unknown format of an entry")
                continue
            if not os.path.exists(path):
                self.warn(path, "listed in manifest.json but missing")
            self.add(path, "claude.ai", "skill", "description")

    def synced_entries(self, name: str) -> tuple[Path, list]:
        """The synced account folder and what its manifest lists."""
        synced = self.user_dir / name / "synced"
        accounts = []
        for folder in self.children(synced):
            if os.path.isdir(folder) and not folder.name.startswith("."):
                manifest = self.read_json(folder / "manifest.json")
                if isinstance(manifest.get(name), list):
                    accounts.append((folder, manifest))
                elif manifest:
                    self.warn(folder / "manifest.json", "unknown format")
        if not accounts:
            return synced, []
        if len(accounts) > 1:
            self.warn(
                synced,
                "more than one claude.ai account, using the most recently synced one",
            )
        folder, manifest = max(accounts, key=lambda a: str(a[1].get("lastUpdated", "")))
        return folder, manifest[name]

    def plugin(
        self, root: Path, name: str | None, plugin_id: str | None, enabled: dict
    ) -> None:
        if not os.path.isdir(root):
            self.warn(root, "plugin folder is missing")
            return
        manifest_path = root / ".claude-plugin" / "plugin.json"
        manifest = self.read_json(manifest_path) if self.exists(manifest_path) else {}
        # A synced plugin's folder can be a bare UUID, so its name is in the manifest.
        name = name or manifest.get("name", root.name)
        plugin_id = plugin_id or f"{name}@synced"
        if enabled.get(plugin_id, manifest.get("defaultEnabled", True)) is False:
            return

        source = f"plugin:{name}"
        extra_skills = _strings(manifest.get("skills"))
        for folder in [root / "skills", *(root / p for p in extra_skills)]:
            self.add(folder / "SKILL.md", source, "skill", "description")
            self.skills(folder, source, "description")
        if not extra_skills and not os.path.isdir(root / "skills"):
            self.add(root / "SKILL.md", source, "skill", "description")

        commands = manifest.get("commands", "commands")
        if isinstance(commands, dict):
            entries = commands.values()
            if not all(isinstance(entry, dict) for entry in entries):
                self.warn(manifest_path, "unknown format of commands")
            commands = [e.get("source") for e in entries if isinstance(e, dict)]
        for path in _strings(commands):
            self.markdown(root / path, source, "command", "description")
        for path in _strings(manifest.get("agents", "agents")):
            self.markdown(root / path, source, "agent", "description")

        hooks = manifest.get("hooks")
        for path in ["hooks/hooks.json", *_strings(hooks)]:
            self.add(root / path, source, "hooks", "indirect")
        inline = hooks if isinstance(hooks, list) else [hooks]
        if any(isinstance(h, dict) for h in inline):
            self.add(manifest_path, source, "hooks", "indirect")


def _default_user_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def _default_managed_dir() -> Path:
    if sys.platform == "win32":
        return Path("C:/Program Files/ClaudeCode")
    if sys.platform == "darwin":
        return Path("/Library/Application Support/ClaudeCode")
    return Path("/etc/claude-code")


def _ancestors(start: Path) -> list[Path]:
    """The folder and everything above it, without the filesystem root."""
    return [start, *start.parents][:-1]


def _load_for(kind: str, header: dict[str, str], load: str) -> str:
    """When the agent sees a file, after the YAML header had its say."""
    if kind == "rule" and "paths" in header:
        return "on_demand"
    if (
        kind in {"skill", "command"}
        and header.get("disable-model-invocation") == "true"
    ):
        return "manual"
    return load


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
            value = (match[2] or "").split(" #")[0].strip()
            keys[match[1]] = value.strip("\"'").lower()
    return {}


def without_fences(text: str) -> str:
    """Blank out fenced code blocks. Line numbers stay the same."""
    kept = []
    fence = ""
    for line in text.splitlines():
        match = FENCE.match(line)
        if fence:
            # Only a fence of the same kind, at least as long, closes the block.
            if match and match[1].startswith(fence) and not match[2].strip():
                fence = ""
            kept.append("")
        elif match and not (match[1][0] == "`" and "`" in match[2]):
            fence = match[1]
            kept.append("")
        else:
            kept.append(line)
    return "\n".join(kept)


def _without_code(text: str) -> str:
    return CODE_SPAN.sub("`", without_fences(text))


def _imports(text: str, folder: Path) -> list[Path]:
    targets = []
    for raw in IMPORT.findall(_without_code(text)):
        name = raw.replace("\\ ", " ")
        if "\\" in name:  # Claude Code does not load backslash paths
            continue
        for candidate in (name, name.rstrip(".,;:!?)")):
            path = Path(os.path.normpath(folder / os.path.expanduser(candidate)))
            if os.path.isfile(path):
                targets.append(path)
                break
    return targets


def _strings(value: object) -> list[str]:
    items = value if isinstance(value, list) else [value]
    return [item for item in items if isinstance(item, str)]
