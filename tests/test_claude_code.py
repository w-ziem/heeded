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
