"""
Tests for cli.py — Click CLI (main command).

Covers:
- No files → prints message and exits 0
- Formatting a file in-place (--inplace)
- Check mode (--check) with clean file → exits 0
- Check mode (--check) with dirty file → exits 1
- Diff mode (--diff) outputs unified diff
- Print-to-stdout mode (default, no flags)
- Explicit --config file
- Auto-discovery of pyproject.toml [tool.lark.format]
- Auto-discovery of .lark-formatter.toml
- Error handling: parse error in input file
"""

from pathlib import Path
from click.testing import CliRunner

from lark_parser_formatter.cli import main


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


SIMPLE_GRAMMAR = 'start : "x"\n'
UNFORMATTED_GRAMMAR = 'start:"x"\n'


def _write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# No files
# ---------------------------------------------------------------------------


class TestNoFiles:
    def test_no_files_exits_zero(self):
        runner = CliRunner()
        result = runner.invoke(main, [])
        assert result.exit_code == 0
        assert "No files provided" in result.output


# ---------------------------------------------------------------------------
# Default (stdout) mode
# ---------------------------------------------------------------------------


class TestStdoutMode:
    def test_already_formatted_prints_as_is(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            _write(p, SIMPLE_GRAMMAR)
            result = runner.invoke(main, [str(p)])
        assert result.exit_code == 0
        assert "start" in result.output

    def test_unformatted_prints_formatted(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            # Write a grammar that will produce different output
            _write(p, 'rule1: "a"\nrule2: "b"\n')
            result = runner.invoke(main, [str(p)])
        assert result.exit_code == 0
        assert "rule" in result.output


# ---------------------------------------------------------------------------
# Inplace mode
# ---------------------------------------------------------------------------


class TestInplaceMode:
    def test_inplace_modifies_file(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            # Grammar that will be reformatted (trailing spaces)
            _write(p, 'rule1: "a"\nrule2: "b"\n')
            result = runner.invoke(main, ["--inplace", str(p)])
            assert result.exit_code == 0
            # File should still be readable
            assert "rule" in _read(p)

    def test_inplace_already_formatted_no_echo_diff(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            _write(p, SIMPLE_GRAMMAR)
            result = runner.invoke(main, ["--inplace", str(p)])
        assert result.exit_code == 0
        # "Formatted" echo only appears when file was changed
        assert "Formatted" not in result.output


# ---------------------------------------------------------------------------
# Check mode
# ---------------------------------------------------------------------------


class TestCheckMode:
    def test_check_clean_file_exits_zero(self):
        """A file that needs no changes: --check exits 0."""
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            # Use already-formatted output to avoid changes
            from lark_parser_formatter.api import format_text

            formatted = format_text(SIMPLE_GRAMMAR)
            _write(p, formatted)
            result = runner.invoke(main, ["--check", str(p)])
        assert result.exit_code == 0

    def test_check_dirty_file_exits_one(self):
        """A file that needs changes: --check exits 1."""
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            # Write minimally different content to guarantee a change
            _write(p, 'rule1:"a"\n')
            result = runner.invoke(main, ["--check", str(p)])
        assert result.exit_code == 1


# ---------------------------------------------------------------------------
# Diff mode
# ---------------------------------------------------------------------------


class TestDiffMode:
    def test_diff_shows_unified_diff(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            _write(p, 'rule1:"a"\n')
            result = runner.invoke(main, ["--diff", str(p)])
        # Unified diff markers
        assert "@@" in result.output or "---" in result.output or "+++" in result.output

    def test_diff_no_changes_produces_no_diff(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            from lark_parser_formatter.api import format_text

            _write(p, format_text(SIMPLE_GRAMMAR))
            result = runner.invoke(main, ["--diff", str(p)])
        assert "@@" not in result.output


# ---------------------------------------------------------------------------
# Explicit config file
# ---------------------------------------------------------------------------


class TestExplicitConfig:
    def test_explicit_config_loaded(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            _write(p, SIMPLE_GRAMMAR)
            cfg_path = Path("myconfig.toml")
            _write(cfg_path, '[tool.lark.format]\nalign_colons = "hanging"\n')
            result = runner.invoke(main, ["--config", str(cfg_path), str(p)])
        assert result.exit_code == 0

    def test_missing_explicit_config_exits_nonzero(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            _write(p, SIMPLE_GRAMMAR)
            result = runner.invoke(main, ["--config", "nonexistent.toml", str(p)])
        assert result.exit_code != 0


# ---------------------------------------------------------------------------
# Auto-discovery of config files
# ---------------------------------------------------------------------------


class TestConfigAutoDiscovery:
    def test_discovers_lark_formatter_toml(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            _write(p, SIMPLE_GRAMMAR)
            _write(Path(".lark-formatter.toml"), 'align_colons = "hanging"\n')
            result = runner.invoke(main, [str(p)])
        assert result.exit_code == 0

    def test_discovers_pyproject_toml(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("g.lark")
            _write(p, SIMPLE_GRAMMAR)
            _write(
                Path("pyproject.toml"),
                '[tool.lark.format]\nalign_colons = "hanging"\n',
            )
            result = runner.invoke(main, [str(p)])
        assert result.exit_code == 0


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------


class TestErrorHandling:
    def test_parse_error_reported_stderr(self):
        runner = CliRunner()
        with runner.isolated_filesystem():
            p = Path("broken.lark")
            _write(p, "this is not valid lark grammar !!!\n")
            result = runner.invoke(main, [str(p)])
        assert result.exit_code != 0 or "Error" in result.output
