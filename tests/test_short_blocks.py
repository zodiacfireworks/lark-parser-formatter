from lark_parser_formatter.api import format_text
from lark_parser_formatter.config import FormatterConfig


def test_short_blocks_on_single_line():
    grammar = """
long_rule: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" ( "b" | "c" | "d" ) "e"
"""
    config = FormatterConfig(
        allow_short_rules_on_a_single_line=False,
        allow_short_blocks_on_a_single_line=True,
        column_limit=200,
    )
    formatted = format_text(grammar, config).splitlines()
    assert any('("b" | "c" | "d")' in line for line in formatted)

    # Turn off logic
    config_off = FormatterConfig(
        allow_short_rules_on_a_single_line=False,
        allow_short_blocks_on_a_single_line=False,
        column_limit=80,
    )
    formatted_no = format_text(grammar, config_off).splitlines()
    assert any('| "c"' in line for line in formatted_no)
