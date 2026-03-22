"""
Lark formatting CLI powered by Click.
"""

import sys
import click
import difflib
from pathlib import Path
from .api import format_text, FormatterConfig


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.argument(
    "files", nargs=-1, type=click.Path(exists=True, dir_okay=False, path_type=Path)
)
@click.option("-i", "--inplace", is_flag=True, help="Modify files directly.")
@click.option(
    "--check", is_flag=True, help="Return error code 1 if file needs changes (for CI)."
)
@click.option(
    "--diff", is_flag=True, help="Show a unified diff of the proposed changes."
)
@click.option(
    "--config",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="Path to config file.",
)
def main(files, inplace, check, diff, config):
    """Format Lark grammar files."""
    if not files:
        click.echo("No files provided.")
        sys.exit(0)

    # Simplified config loading placeholder
    formatter_config = FormatterConfig()

    has_diffs = False

    for file in files:
        original = file.read_text(encoding="utf-8")
        try:
            formatted = format_text(original, formatter_config)
        except Exception as e:
            click.echo(f"Error formatting {file}: {e}", err=True)
            has_diffs = True
            continue

        if original != formatted:
            has_diffs = True

            if diff:
                diff_output = difflib.unified_diff(
                    original.splitlines(keepends=True),
                    formatted.splitlines(keepends=True),
                    fromfile=str(file.name),
                    tofile=str(file.name) + " (formatted)",
                )
                click.echo("".join(diff_output))

            if inplace:
                file.write_text(formatted, encoding="utf-8")
                click.echo(f"Formatted {file}")
            elif not diff and not check:
                click.echo(formatted, nl=False)
        else:
            if not diff and not check and not inplace:
                click.echo(original, nl=False)

    if check and has_diffs:
        sys.exit(1)


if __name__ == "__main__":
    main()
