import pytest
from typer.testing import CliRunner

from heeded import claude_code
from heeded.cli import app


@pytest.fixture
def run(setup, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(setup.user))
    monkeypatch.setattr(claude_code, "_default_managed_dir", lambda: setup.managed)
    monkeypatch.chdir(setup.repo)
    return lambda: CliRunner().invoke(app, ["scan"])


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
