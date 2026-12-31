import pytest
from typer.testing import CliRunner

from heeded import claude_code
from heeded.cli import app


@pytest.fixture
def run(setup, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(setup.user))
    monkeypatch.setattr(claude_code, "_default_managed_dir", lambda: setup.managed)
    monkeypatch.chdir(setup.repo)
    return lambda command="scan": CliRunner().invoke(app, [command])


def test_table(setup, run):
    setup.write(".claude/CLAUDE.md", "12345")
    setup.write("code/repo/CLAUDE.md")

    result = run()

    assert result.exit_code == 0
    header, user, project = result.output.splitlines()[:3]
    assert header.split() == [
        "harness",
        "source",
        "kind",
        "load",
        "chars",
        "lines",
        "path",
    ]
    assert user.split()[:6] == ["claude", "user", "instructions", "start", "5", "1"]
    assert project.split()[1] == "project"
    assert "2 files" in result.output


def test_no_setup(run):
    result = run()

    assert result.exit_code == 0
    assert "No setup files found." in result.output


def test_broken_settings_are_listed_with_a_warning(setup, run):
    setup.write(".claude/settings.json", '{"env": {"KEY": "sk-invented"')

    result = run()

    assert result.exit_code == 0
    assert "1 files" in result.output
    assert "settings.json: not valid JSON" in result.output
    assert "sk-invented" not in result.output


def test_file_content_never_reaches_the_output(setup, run):
    setup.write(".claude/settings.json", {"env": {"KEY": "sk-invented"}})
    setup.write(".claude/CLAUDE.md", "private rule")

    result = run()

    assert "settings.json" in result.output
    assert "sk-invented" not in result.output
    assert "private rule" not in result.output


def test_lint_without_findings(setup, run):
    setup.write("code/repo/CLAUDE.md")

    result = run("lint")

    assert result.exit_code == 0
    assert "No findings." in result.output


def test_lint_shows_scan_warnings(setup, run):
    setup.write(".claude/settings.json", "{broken")

    result = run("lint")

    assert result.exit_code == 0
    assert "settings.json: not valid JSON" in result.output


def test_lint_shows_findings_but_no_file_content(setup, run):
    command = "KEY=sk-invented python gone.py"
    hooks = [{"command": command}, {"command": "$X/a.sh"}]
    setup.write("code/repo/CLAUDE.md", "a\nb\nprivate rule `docs/gone.md`")
    setup.write(
        "code/repo/.claude/settings.json", {"hooks": {"Stop": [{"hooks": hooks}]}}
    )

    result = run("lint")

    assert result.exit_code == 0
    assert "CLAUDE.md:3" in result.output
    assert "docs/gone.md does not exist" in result.output
    assert "hook script gone.py does not exist" in result.output
    assert "2 findings" in result.output
    assert "Skipped hooks: 1 of 2" in result.output
    assert "sk-invented" not in result.output
    assert "private rule" not in result.output
