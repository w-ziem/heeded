import os

import pytest

START = "start"
ON_DEMAND = "on_demand"


# Managed and user


def test_managed_and_user_files(setup):
    setup.write("managed/CLAUDE.md")
    setup.write("managed/managed-settings.json", {})
    setup.write(".claude/CLAUDE.md")
    setup.write(".claude/settings.json", {})
    setup.write(".claude/rules/style/python.md")
    setup.write(".claude/rules/api.md", '---\npaths:\n  - "src/**"\n---\nrule')

    assert setup.found() == {
        "managed/CLAUDE.md": ("managed", "instructions", START),
        "managed/managed-settings.json": ("managed", "settings", "indirect"),
        ".claude/CLAUDE.md": ("user", "instructions", START),
        ".claude/settings.json": ("user", "settings", "indirect"),
        ".claude/rules/style/python.md": ("user", "rule", START),
        ".claude/rules/api.md": ("user", "rule", ON_DEMAND),
    }


def test_length_counts_characters_not_bytes(setup):
    setup.write(".claude/CLAUDE.md", "żółw\ndruga\n")

    [file] = setup.scan().files

    assert (file.harness, file.chars, file.lines) == ("claude", 11, 2)


def test_paths_mentioned_outside_header_do_not_scope_a_rule(setup):
    setup.write(".claude/rules/a.md", "# Rule\npaths: use forward slashes")

    assert setup.found()[".claude/rules/a.md"][2] == START


# Project, up and down


def test_monorepo_from_a_service(setup):
    setup.write("code/repo/CLAUDE.md")
    setup.write("code/repo/.claude/rules/root.md")
    setup.write("code/repo/services/api/CLAUDE.md")
    setup.write("code/repo/services/api/CLAUDE.local.md")
    setup.write("code/repo/services/api/auth/tokens/CLAUDE.md")
    setup.write("code/repo/services/billing/CLAUDE.md")

    assert setup.found("code/repo/services/api") == {
        "code/repo/CLAUDE.md": ("project", "instructions", START),
        "code/repo/.claude/rules/root.md": ("project", "rule", START),
        "code/repo/services/api/CLAUDE.md": ("project", "instructions", START),
        "code/repo/services/api/CLAUDE.local.md": ("local", "instructions", START),
        "code/repo/services/api/auth/tokens/CLAUDE.md": (
            "project",
            "instructions",
            ON_DEMAND,
        ),
    }


def test_home_claude_md_is_listed_once_as_user(setup):
    setup.write(".claude/CLAUDE.md")
    setup.write("code/repo/.claude/CLAUDE.md")

    assert setup.found() == {
        ".claude/CLAUDE.md": ("user", "instructions", START),
        "code/repo/.claude/CLAUDE.md": ("project", "instructions", START),
    }


def test_walk_down_skips_dependencies_and_worktrees(setup):
    setup.write("code/repo/node_modules/lib/CLAUDE.md")
    setup.write("code/repo/.venv/lib/CLAUDE.md")
    setup.write("code/repo/.claude/worktrees/copy/CLAUDE.md")
    setup.write("code/repo/app/.claude/rules/app.md")
    setup.write("code/repo/app/.claude/skills/deploy/SKILL.md")

    assert setup.found() == {
        "code/repo/app/.claude/rules/app.md": ("project", "rule", ON_DEMAND),
        "code/repo/app/.claude/skills/deploy/SKILL.md": (
            "project",
            "skill",
            ON_DEMAND,
        ),
    }


def test_looped_links_do_not_hang(setup):
    setup.write("code/repo/app/CLAUDE.md")
    setup.write("code/repo/.claude/rules/a.md")
    setup.link("code/repo/app/loop", "code/repo")
    setup.link("code/repo/.claude/rules/loop", "code/repo/.claude/rules")

    assert set(setup.found()) == {
        "code/repo/app/CLAUDE.md",
        "code/repo/.claude/rules/a.md",
    }


def test_project_settings(setup):
    setup.write("code/repo/.claude/settings.json", {})
    setup.write("code/repo/.claude/settings.local.json", {})

    assert setup.found() == {
        "code/repo/.claude/settings.json": ("project", "settings", "indirect"),
        "code/repo/.claude/settings.local.json": ("local", "settings", "indirect"),
    }


def test_agents_md_is_ignored_next_to_claude_md(setup):
    setup.write("code/repo/CLAUDE.md")
    setup.write("code/repo/AGENTS.md")

    assert set(setup.found()) == {"code/repo/CLAUDE.md"}


def test_agents_md_replaces_missing_claude_md(setup):
    setup.write(".claude/CLAUDE.md")
    setup.write("code/repo/AGENTS.md")
    setup.write("code/repo/app/AGENTS.md")

    found = setup.found()

    assert found["code/repo/AGENTS.md"] == ("project", "instructions", START)
    assert found["code/repo/app/AGENTS.md"] == ("project", "instructions", ON_DEMAND)


def test_nested_agents_md_is_ignored_next_to_an_imported_claude_md(setup):
    setup.write("code/repo/AGENTS.md", "@app/CLAUDE.md")
    setup.write("code/repo/app/CLAUDE.md")
    setup.write("code/repo/app/AGENTS.md")

    assert "code/repo/app/AGENTS.md" not in setup.found()


def test_nested_agents_md_is_listed_next_to_rules_only(setup):
    setup.write("code/repo/app/AGENTS.md")
    setup.write("code/repo/app/.claude/rules/a.md")

    assert "code/repo/app/AGENTS.md" in setup.found()


# Imports


def test_import_is_relative_to_the_importing_file(setup):
    setup.write("code/repo/CLAUDE.md", "See @docs/rules.md, then work.")
    setup.write("code/repo/docs/rules.md", "@more.md")
    setup.write("code/repo/docs/more.md")

    assert set(setup.found()) == {
        "code/repo/CLAUDE.md",
        "code/repo/docs/rules.md",
        "code/repo/docs/more.md",
    }


def test_import_stops_after_four_hops(setup):
    setup.write("code/repo/CLAUDE.md", "@1.md")
    for n in range(1, 6):
        setup.write(f"code/repo/{n}.md", f"@{n + 1}.md")

    found = setup.found()

    assert "code/repo/4.md" in found
    assert "code/repo/5.md" not in found


def test_import_cycle(setup):
    setup.write("code/repo/CLAUDE.md", "@other.md")
    setup.write("code/repo/other.md", "@CLAUDE.md")

    assert len(setup.scan().files) == 2


def test_import_in_code_or_plain_mention_is_not_an_import(setup):
    setup.write("code/repo/a.md")
    setup.write(
        "code/repo/CLAUDE.md", "`@a.md`\n\n```\n@a.md\n```\nAsk @someone or me@a.md"
    )

    inventory = setup.scan()

    assert len(inventory.files) == 1
    assert inventory.warnings == []


def test_import_reached_twice_uses_the_earliest_load(setup):
    setup.write(
        ".claude/rules/scoped.md", "---\npaths: src\n---\n@../../code/repo/shared.md"
    )
    setup.write("code/repo/CLAUDE.md", "@shared.md")
    setup.write("code/repo/shared.md")

    assert setup.found()["code/repo/shared.md"] == ("project", "instructions", START)


def test_import_reached_twice_uses_the_shortest_route(setup):
    setup.write("code/repo/CLAUDE.md", "@1.md @x.md")
    setup.write("code/repo/1.md", "@2.md")
    setup.write("code/repo/2.md", "@3.md")
    setup.write("code/repo/3.md", "@x.md")
    setup.write("code/repo/x.md", "@y.md")
    setup.write("code/repo/y.md")

    assert "code/repo/y.md" in setup.found()


def test_imported_rule_stays_a_rule(setup):
    setup.write("code/repo/CLAUDE.md", "@.claude/rules/a.md")
    setup.write("code/repo/.claude/rules/a.md")

    assert setup.found()["code/repo/.claude/rules/a.md"] == ("project", "rule", START)


def test_import_inherits_source_and_load(setup):
    setup.write("code/repo/CLAUDE.local.md", "@mine.md")
    setup.write("code/repo/mine.md")
    setup.write("code/repo/app/CLAUDE.md", "@app.md")
    setup.write("code/repo/app/app.md")

    found = setup.found()

    assert found["code/repo/mine.md"] == ("local", "instructions", START)
    assert found["code/repo/app/app.md"] == ("project", "instructions", ON_DEMAND)


def test_tilde_in_prose_does_not_stop_the_scan(setup, monkeypatch):
    # With a different user name, expanding "~5" fails on Windows as on Linux.
    monkeypatch.setenv("USERNAME", "somebody")
    setup.write("code/repo/CLAUDE.md", "costs @~5 ms")

    assert len(setup.scan().files) == 1


@pytest.mark.parametrize(
    "text",
    [
        "````\n```py\n@a.md\n```\n````",
        "- step\n\n    ```\n    @a.md\n\n    more\n    ```",
        "~~~\n```\n@a.md\n~~~",
        "``` ` @a.md ```",
        "```\nnever closed\n\n@a.md",
    ],
)
def test_import_in_unusual_code_is_not_an_import(setup, text):
    setup.write("code/repo/a.md")
    setup.write("code/repo/CLAUDE.md", text)

    assert len(setup.scan().files) == 1


def test_import_after_code_still_counts(setup):
    setup.write("code/repo/a.md")
    setup.write("code/repo/CLAUDE.md", "```\ncode\n```\nRun `x`, see @a.md")

    assert len(setup.scan().files) == 2


# Memory


def test_memory(setup):
    slug = "".join(c if c.isalnum() and c.isascii() else "-" for c in str(setup.repo))
    setup.write(f".claude/projects/{slug}/memory/MEMORY.md")
    setup.write(f".claude/projects/{slug}/memory/topic.md")
    setup.write(".claude/projects/other/memory/MEMORY.md")

    assert setup.found() == {
        f".claude/projects/{slug}/memory/MEMORY.md": ("user", "memory", START),
        f".claude/projects/{slug}/memory/topic.md": ("user", "memory", ON_DEMAND),
    }


def test_disabled_memory_is_not_listed(setup):
    slug = "".join(c if c.isalnum() and c.isascii() else "-" for c in str(setup.repo))
    setup.write(f".claude/projects/{slug}/memory/MEMORY.md")
    setup.write(".claude/settings.json", {"autoMemoryEnabled": False})

    assert set(setup.found()) == {".claude/settings.json"}


# Skills, commands, agents


def test_skills_commands_and_agents(setup):
    setup.write(".claude/skills/a/SKILL.md", "---\ndescription: a\n---\n")
    setup.write(".claude/skills/a/notes.md")
    setup.write(
        ".claude/skills/b/SKILL.md", "---\ndisable-model-invocation: true\n---\n"
    )
    setup.write(".claude/skills/.trash/x/old/SKILL.md")
    setup.write(".claude/agents/README.md")
    setup.write(".claude/agents/r.md", "---\nname: r\ndescription: reviews\n---\n")
    setup.write("code/repo/.claude/commands/web/page.md")

    assert setup.found("code/repo/services") == {
        ".claude/skills/a/SKILL.md": ("user", "skill", "description"),
        ".claude/skills/b/SKILL.md": ("user", "skill", "manual"),
        ".claude/agents/r.md": ("user", "agent", "description"),
        "code/repo/.claude/commands/web/page.md": (
            "project",
            "command",
            "description",
        ),
    }


def test_quoted_flag_hides_a_skill_from_the_model(setup):
    setup.write(
        ".claude/skills/a/SKILL.md", '---\ndisable-model-invocation: "true"\n---\n'
    )

    assert setup.found()[".claude/skills/a/SKILL.md"][2] == "manual"


def test_linked_skill_is_listed_under_the_path_the_agent_sees(setup):
    setup.write(".agents/skills/plan/SKILL.md", "12345")
    setup.link(".claude/skills/plan", ".agents/skills/plan")

    [file] = setup.scan().files

    assert file.path == setup.user / "skills" / "plan" / "SKILL.md"
    assert file.chars == 5


def test_broken_skill_link_is_a_warning(setup):
    setup.write(".claude/skills/ok/SKILL.md")
    setup.link(".claude/skills/gone", ".agents/skills/gone")

    inventory = setup.scan()

    assert len(inventory.files) == 1
    assert "gone: broken link" in inventory.warnings[0]


# Plugins


def install(setup, name, manifest=None, **extra):
    root = f"cache/{name}"
    setup.write(
        f"{root}/.claude-plugin/plugin.json", {"name": name, **(manifest or {})}
    )
    entry = {"scope": "user", "installPath": str(setup.root / root), **extra}
    setup.write(
        ".claude/plugins/installed_plugins.json",
        {"version": 2, "plugins": {f"{name}@market": [entry]}},
    )
    return root


def test_plugin_components(setup):
    root = install(setup, "tool")
    setup.write(f"{root}/skills/s/SKILL.md")
    setup.write(f"{root}/commands/c.md")
    setup.write(f"{root}/commands/c.toml")
    setup.write(f"{root}/agents/a.md", "---\nname: a\ndescription: d\n---\n")
    setup.write(f"{root}/hooks/hooks.json", {})
    setup.write(f"{root}/CLAUDE.md")

    assert setup.found() == {
        f"{root}/skills/s/SKILL.md": ("plugin:tool", "skill", "description"),
        f"{root}/commands/c.md": ("plugin:tool", "command", "description"),
        f"{root}/agents/a.md": ("plugin:tool", "agent", "description"),
        f"{root}/hooks/hooks.json": ("plugin:tool", "hooks", "indirect"),
    }


def test_disabled_plugin_is_not_listed(setup):
    root = install(setup, "tool")
    setup.write(f"{root}/skills/s/SKILL.md")
    setup.write(".claude/settings.json", {"enabledPlugins": {"tool@market": True}})
    setup.write(
        "code/repo/.claude/settings.json", {"enabledPlugins": {"tool@market": False}}
    )

    assert not any(f.source == "plugin:tool" for f in setup.scan().files)


def test_plugin_disabled_by_default_needs_an_explicit_yes(setup):
    root = install(setup, "tool", {"defaultEnabled": False})
    setup.write(f"{root}/skills/s/SKILL.md")
    assert setup.found() == {}

    setup.write(".claude/settings.json", {"enabledPlugins": {"tool@market": True}})
    assert f"{root}/skills/s/SKILL.md" in setup.found()


def test_plugin_installed_for_another_project_is_not_listed(setup):
    root = install(setup, "tool", scope="project", projectPath=str(setup.root / "else"))
    setup.write(f"{root}/skills/s/SKILL.md")

    assert setup.found() == {}


def test_plugin_custom_paths(setup):
    root = install(
        setup,
        "tool",
        {
            "skills": "./more",
            "commands": ["./cmd/one.md"],
            "hooks": ["./my-hooks.json", {"Stop": []}],
        },
    )
    setup.write(f"{root}/skills/s/SKILL.md")
    setup.write(f"{root}/more/m/SKILL.md")
    setup.write(f"{root}/cmd/one.md")
    setup.write(f"{root}/commands/replaced.md")
    setup.write(f"{root}/my-hooks.json", {})

    assert set(setup.found()) == {
        f"{root}/skills/s/SKILL.md",
        f"{root}/more/m/SKILL.md",
        f"{root}/cmd/one.md",
        f"{root}/my-hooks.json",
        f"{root}/.claude-plugin/plugin.json",
    }


def test_broken_plugin_does_not_hide_the_next_one(setup):
    setup.write("cache/bad/.claude-plugin/plugin.json", {"commands": {"x": "text"}})
    setup.write("cache/bad/skills/s/SKILL.md")
    setup.write("cache/good/skills/s/SKILL.md")
    path = str(setup.root / "cache")
    setup.write(
        ".claude/plugins/installed_plugins.json",
        {
            "plugins": {
                "no-path@m": [{"scope": "user"}],
                "no-list@m": 5,
                "bad@m": [{"installPath": f"{path}/bad"}],
                "good@m": [{"installPath": f"{path}/good"}],
            }
        },
    )

    inventory = setup.scan()

    assert {f.source for f in inventory.files} == {"plugin:bad", "plugin:good"}
    assert len(inventory.warnings) == 3
    assert any("plugin.json: unknown format" in w for w in inventory.warnings)


# claude.ai


def test_synced_plugins_use_the_generation_from_the_manifest(setup):
    account = ".claude/plugins/synced/account"
    setup.write(f"{account}/tender/skills/t/SKILL.md")
    setup.write(f"{account}/tender~g2/skills/t/SKILL.md")
    setup.write(f"{account}/3eb1-uuid/skills/h/SKILL.md")
    setup.write(f"{account}/3eb1-uuid/.claude-plugin/plugin.json", {"name": "human"})
    setup.write(
        f"{account}/manifest.json",
        {"plugins": [{"name": "tender", "generation": 2}, {"name": "3eb1-uuid"}]},
    )

    found = setup.found()

    assert set(found) == {
        f"{account}/tender~g2/skills/t/SKILL.md",
        f"{account}/3eb1-uuid/skills/h/SKILL.md",
    }
    assert found[f"{account}/3eb1-uuid/skills/h/SKILL.md"][0] == "plugin:human"

    setup.write(".claude/settings.json", {"enabledPlugins": {"human@synced": False}})
    assert f"{account}/3eb1-uuid/skills/h/SKILL.md" not in setup.found()


def test_synced_skills(setup):
    account = ".claude/skills/synced/account"
    setup.write(f"{account}/pdf/SKILL.md")
    setup.write(f"{account}/removed/SKILL.md")
    setup.write(f"{account}/manifest.json", {"skills": [{"name": "pdf"}]})

    assert setup.found() == {
        f"{account}/pdf/SKILL.md": ("claude.ai", "skill", "description")
    }


def test_broken_synced_entry_does_not_hide_the_next_one(setup):
    skills = ".claude/skills/synced/account"
    plugins = ".claude/plugins/synced/account"
    setup.write(f"{skills}/pdf/SKILL.md")
    setup.write(f"{skills}/manifest.json", {"skills": [{"id": 1}, {"name": "pdf"}]})
    setup.write(f"{plugins}/tool/skills/t/SKILL.md")
    setup.write(f"{plugins}/manifest.json", {"plugins": ["x", {"name": "tool"}]})

    inventory = setup.scan()

    assert len(inventory.files) == 2
    assert len(inventory.warnings) == 2


def test_unreadable_manifests_are_warnings(setup):
    setup.write(".claude/CLAUDE.md")
    setup.write(".claude/plugins/synced/account/manifest.json", "{")
    setup.write(".claude/skills/synced/account/manifest.json", {"items": []})
    setup.write(".claude/plugins/installed_plugins.json", {"plugins": ["x"]})

    inventory = setup.scan()

    assert len(inventory.files) == 1
    assert len(inventory.warnings) == 3


# Read errors


@pytest.fixture
def deny(monkeypatch):
    """Make the system refuse access to every path with the given name."""
    real_stat = os.stat

    def deny(name):
        def stat(path, *args, **kwargs):
            if os.path.basename(path) == name:
                raise PermissionError(13, "Permission denied", str(path))
            return real_stat(path, *args, **kwargs)

        monkeypatch.setattr(os, "stat", stat)

    return deny


@pytest.mark.parametrize(
    "locked",
    [
        ".claude/skills/locked/SKILL.md",
        ".claude/skills/other/locked",
        "code/repo/.claude/rules/locked/a.md",
    ],
)
def test_denied_path_does_not_stop_the_scan(setup, deny, locked):
    setup.write("code/repo/CLAUDE.md")
    setup.write(locked)
    deny("locked")

    assert "code/repo/CLAUDE.md" in setup.found()


@pytest.mark.parametrize("name", ["CLAUDE.md", ".git", "installed_plugins.json"])
def test_denied_known_path_is_a_warning(setup, deny, name):
    setup.write("code/repo/CLAUDE.md")
    setup.write(".claude/rules/a.md")
    setup.write(".claude/plugins/installed_plugins.json", {"plugins": {}})
    deny(name)

    inventory = setup.scan()

    assert any(f.path.name == "a.md" for f in inventory.files)
    assert any(f"{name}: Permission denied" in w for w in inventory.warnings)


def test_inventory_knows_the_repo(setup):
    assert setup.scan("code/repo/api").repo == setup.repo
    assert setup.scan("code").repo is None


def test_unreadable_git_file_is_a_warning(setup):
    setup.write("code/repo/CLAUDE.md")
    (setup.repo / ".git").rmdir()
    (setup.repo / ".git").write_bytes(b"gitdir: \xb3")

    inventory = setup.scan()

    assert len(inventory.files) == 1
    assert ".git: cannot read" in inventory.warnings[0]


def test_worktree_uses_the_memory_of_the_main_checkout(setup):
    slug = "".join(c if c.isalnum() and c.isascii() else "-" for c in str(setup.repo))
    setup.write(f".claude/projects/{slug}/memory/MEMORY.md")
    main = setup.repo.as_posix()
    setup.write("code/tree/.git", f"gitdir: {main}/.git/worktrees/tree\n")

    assert set(setup.found("code/tree")) == {
        f".claude/projects/{slug}/memory/MEMORY.md"
    }
