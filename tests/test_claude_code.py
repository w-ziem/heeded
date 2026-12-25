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

    assert setup.found() == {
        "code/repo/app/.claude/rules/app.md": ("project", "rule", ON_DEMAND),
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
