from lark_parser_formatter.api import format_text
from lark_parser_formatter.config import FormatterConfig


def test_short_rules_on_single_line():
    grammar = """
short_rule: "a"
          | "b"
          | "c"

long_rule: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" | "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
"""
    # 1. Allow short rules = True
    config_allow = FormatterConfig(
        allow_short_rules_on_a_single_line=True, column_limit=80
    )
    formatted = format_text(grammar, config_allow)
    assert 'short_rule : "a" | "b" | "c"' in formatted

    # 2. Allow short rules = False
    config_disallow = FormatterConfig(
        allow_short_rules_on_a_single_line=False, column_limit=80
    )
    formatted_no = format_text(grammar, config_disallow)
    assert 'short_rule : "a"\n' in formatted_no


def test_single_line_overrules_hanging_colon():
    grammar = """
short_rule: "a" | "b"
"""
    # 1. overrules = True (Hanging becomes trailing essentially if it fits)
    config_overrule = FormatterConfig(
        align_colons="hanging",
        single_line_overrules_hanging_colon=True,
        allow_short_rules_on_a_single_line=True,
    )
    f = format_text(grammar, config_overrule)
    assert 'short_rule: "a" | "b"' in f or 'short_rule : "a" | "b"' in f

    # 2. overrules = False (Hanging prevents single line)
    config_no_overrule = FormatterConfig(
        align_colons="hanging",
        single_line_overrules_hanging_colon=False,
        allow_short_rules_on_a_single_line=True,
    )
    f_no = format_text(grammar, config_no_overrule)
    assert 'short_rule: "a"\n' in f_no
