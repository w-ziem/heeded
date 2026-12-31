import pytest

from heeded import linter


@pytest.fixture
def lint(setup, monkeypatch):
    """Lint the invented setup. Gives (subject, evidence) pairs."""
    monkeypatch.setenv("HOME", str(setup.root))
    monkeypatch.setenv("USERPROFILE", str(setup.root))

    def run(start="code/repo"):
        result = linter.lint(setup.scan(start), setup.root / start)
        return [(f.subject, f.evidence) for f in result.findings]

    return run


def test_paths_in_backticks():
    text = """Text with `~/some/path/`
        and a `sample instruction`.
        No path here.
        Two in one line: `src/a.py` and `src/b.py:42`"""

    assert linter.paths_in(text) == [
        (1, "~/some/path/"),
        (4, "src/a.py"),
        (4, "src/b.py"),
    ]


@pytest.mark.parametrize(
    "span",
    ["Java/Python", ".env", "build.py", "src/*.py", "https://example.com/a.html"]
    + ["docs/<name>.md", "@docs/x.md", "/doctor", "origin/main", "v1/2.0"],
)
def test_backticks_that_are_not_paths(span):
    assert linter.paths_in(f"See `{span}`.") == []


@pytest.mark.parametrize("fence", ["```", "~~~", "````"])
def test_code_blocks_are_skipped(fence):
    text = f"{fence}java\n`ai/a.py` @api.ts [x](b.md)\n{fence}\n`src/a.py`"

    assert linter.paths_in(text) == [(4, "src/a.py")]


def test_code_span_over_two_lines_does_not_shift_the_next_one():
    assert linter.paths_in("a `b\nc` d `src/a.py`") == [(2, "src/a.py")]


def test_imports():
    text = "Import @api.ts\nsee @services/ai.py.\nand @../CLAUDE.md file"

    assert linter.paths_in(text) == [
        (1, "api.ts"),
        (2, "services/ai.py"),
        (3, "../CLAUDE.md"),
    ]


def test_at_sign_that_is_not_an_import():
    assert linter.paths_in("Ask @someone or a@b.pl, use @types/node @") == []


def test_links():
    text = "[a](build.md) and [b](docs/x.md#part)\n![c](my%20img.png 'title')"

    assert linter.paths_in(text) == [
        (1, "build.md"),
        (1, "docs/x.md"),
        (2, "my img.png"),
    ]


def test_links_that_are_not_paths():
    text = "[a](https://x.com/a.html) [b](#part) [c](mailto:a@b.pl) `[d](e.md)`"

    assert linter.paths_in(text) == []


def test_missing_path_is_reported_with_its_line(setup, lint):
    setup.write("code/repo/CLAUDE.md", "a\nb\nSee `docs/gone.md` please")

    assert lint() == [("~/code/repo/CLAUDE.md:3", "docs/gone.md does not exist")]


def test_path_counts_from_the_file_or_the_repo(setup, lint):
    setup.write("code/repo/.claude/rules/a.md", "`docs/x.md` and [y](y.md)")
    setup.write("code/repo/docs/x.md")
    setup.write("code/repo/.claude/rules/y.md")

    assert lint() == []


def test_start_folder_is_not_a_base(setup, lint):
    setup.write("code/repo/CLAUDE.md", "`scripts/build.py`")
    setup.write("code/repo/api/scripts/build.py")

    assert len(lint("code/repo/api")) == 1


def test_user_file_has_only_absolute_and_home_paths(setup, lint):
    gone = (setup.root / "gone.md").as_posix()
    setup.write(".claude/CLAUDE.md", f"`docs/x.md` `~/notes/y.md` `~/z.md` `{gone}`")
    setup.write("z.md")

    assert [evidence for _, evidence in lint()] == [
        f"{gone} does not exist",
        "~/notes/y.md does not exist",
    ]


def test_plugin_files_are_not_checked(setup, lint):
    plugin = setup.root / "cache" / "tool"
    setup.write("cache/tool/skills/s/SKILL.md", "`~/gone.md`")
    setup.write(
        ".claude/plugins/installed_plugins.json",
        {"plugins": {"tool@market": [{"installPath": str(plugin)}]}},
    )

    assert len(setup.scan().files) == 1
    assert lint() == []


def test_file_that_vanished_after_the_scan_is_a_warning(setup):
    gone = setup.write("code/repo/CLAUDE.md")
    setup.write("code/repo/CLAUDE.local.md", "`docs/gone.md`")
    inventory = setup.scan()
    gone.unlink()

    result = linter.lint(inventory, setup.repo)

    assert len(result.findings) == 1
    assert str(gone) in result.warnings[0]
