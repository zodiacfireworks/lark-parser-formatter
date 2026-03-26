from lark_parser_formatter.config import FormatterConfig
from lark_parser_formatter.api import format_text


def test_align_first_tokens():
    grammar = """
rule: "a"
    | "bbbbbb"
"""
    # with align_colons = trailing
    config = FormatterConfig(
        align_colons="trailing",
        align_first_tokens=True,
        allow_short_rules_on_a_single_line=False,
    )
    formatted = format_text(grammar, config).splitlines()
    assert 'rule : "a"' in formatted
    assert '    |  "bbbbbb"' in formatted

    # with align_colons = hanging
    config2 = FormatterConfig(
        align_colons="hanging",
        align_first_tokens=True,
        allow_short_rules_on_a_single_line=False,
    )
    formatted2 = format_text(grammar, config2).splitlines()
    assert 'rule: "a"' in formatted2
    assert '    | "bbbbbb"' in formatted2


def test_align_first_tokens_long():
    grammar = """
short: "a"
     | "b"
very_long_rule: "c"
              | "d"
"""
    config = FormatterConfig(
        align_colons="trailing",
        align_first_tokens=True,
        allow_short_rules_on_a_single_line=False,
    )
    formatted = format_text(grammar, config).splitlines()
    print(formatted)
    assert 'short          : "a"' in formatted
    assert '    |            "b"' in formatted
    assert 'very_long_rule : "c"' in formatted
    assert '    |            "d"' in formatted
