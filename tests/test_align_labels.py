from lark_parser_formatter.api import format_text
from lark_parser_formatter.config import FormatterConfig


def test_align_labels():
    grammar = """
rule: "a" -> a
    | "bb" -> b
    | "ccc" -> c
"""
    config = FormatterConfig(
        align_labels=True,
        align_colons="hanging",
        indent_width=4,
        allow_short_rules_on_a_single_line=False,
    )
    formatted = format_text(grammar, config).splitlines()

    # max length is "ccc", so "a" should be padded
    assert 'rule: "a"   -> a' in formatted
    assert '    | "bb"  -> b' in formatted
    assert '    | "ccc" -> c' in formatted


def test_align_labels_trailing():
    grammar = """
rule1: "a" -> a
rule2long: "b" -> b
"""
    config = FormatterConfig(
        align_labels=True,
        align_colons="trailing",
        allow_short_rules_on_a_single_line=False,
    )
    formatted = format_text(grammar, config).splitlines()
    assert 'rule1     : "a" -> a' in formatted
    assert 'rule2long : "b" -> b' in formatted
