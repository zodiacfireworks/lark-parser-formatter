from lark_parser_formatter.api import format_text
from lark_parser_formatter.config import FormatterConfig


def test_use_tab():
    grammar = """
rule: "a"
    | "b"
"""
    config = FormatterConfig(
        use_tab=True, indent_width=4, allow_short_rules_on_a_single_line=False
    )
    formatted = format_text(grammar, config).splitlines()
    assert '\t| "b"' in formatted


def test_max_empty_lines():
    grammar = """
rule1: "a"





rule2: "b"
"""
    # Test setting max to 0
    config_0 = FormatterConfig(max_empty_lines_to_keep=0)
    formatted_0 = format_text(grammar, config_0)
    assert "\n\n" not in formatted_0

    # Test setting max to 2
    config_2 = FormatterConfig(max_empty_lines_to_keep=2)
    formatted_2 = format_text(grammar, config_2)
    assert "\n\n\n" in formatted_2
    assert "\n\n\n\n" not in formatted_2


def test_min_empty_lines():
    grammar = """
rule1: "a"
rule2: "b"
%ignore WS
"""
    # Test setting min to 2
    config_2 = FormatterConfig(min_empty_lines=2, max_empty_lines_to_keep=5)
    formatted_2 = format_text(grammar, config_2)
    assert "\n\n\nrule2" in formatted_2
    assert "\n\n\n%ignore" in formatted_2
