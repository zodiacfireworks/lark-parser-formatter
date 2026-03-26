from lark import Lark
from lark_parser_formatter.api import format_text


def test_idempotency():
    grammar = """
// leading
start: "a"     | "b"
     | "c"
TERMINAL: "A" .. "Z"
%ignore " "
"""
    formatted = format_text(grammar)
    formatted_twice = format_text(formatted)

    assert formatted == formatted_twice


def test_syntactic_equivalence():
    grammar = """
rule1: "x" | "y"
  | "z"
rule2: "a"
"""
    formatted = format_text(grammar)

    # Parse both with standard Lark and compare AST structures (pretty output)
    parser = Lark(grammar, start="rule1")
    tree1 = parser.parse("z")

    parser2 = Lark(formatted, start="rule1")
    tree2 = parser2.parse("z")

    assert tree1 == tree2


def test_align_colons_hanging():
    from lark_parser_formatter.config import FormatterConfig

    grammar = """
foo: "a"
long_rule: "b"
"""
    config = FormatterConfig(
        align_colons="hanging", allow_short_rules_on_a_single_line=False
    )
    formatted = format_text(grammar, config)
    assert 'foo: "a"' in formatted
    assert 'long_rule: "b"' in formatted


def test_align_colons_trailing():
    from lark_parser_formatter.config import FormatterConfig

    grammar = """
foo: "a"
long_rule: "b"
"""
    config = FormatterConfig(align_colons="trailing")
    formatted = format_text(grammar, config).splitlines()
    assert any("foo       :" in line for line in formatted)
    assert any("long_rule :" in line for line in formatted)


def test_comment_formatting():
    from lark_parser_formatter.config import FormatterConfig

    grammar = """
NOUN: "flies" | "bananas" // end rule comment
VERB: "like"
    | "flies"  // end expansion comment
%import common.WS // directive comment
"""
    config = FormatterConfig(
        align_colons="hanging", indent_width=4, allow_short_rules_on_a_single_line=False
    )
    formatted = format_text(grammar, config)

    # lift_inline_comments=True (default): comments become leading block comments
    assert '// end rule comment\nNOUN: "flies"' in formatted
    assert '// end expansion comment\nVERB: "like"' in formatted
    assert "%import common.WS  // directive comment" in formatted


def test_comment_formatting_python_style():
    from lark_parser_formatter.config import FormatterConfig

    grammar = """
NOUN: "flies" | "bananas" // end rule comment
VERB: "like"
    | "flies"  # end expansion comment
"""
    config = FormatterConfig(
        align_colons="hanging",
        indent_width=4,
        comment_style="#",
        allow_short_rules_on_a_single_line=False,
    )
    formatted = format_text(grammar, config)

    # lift_inline_comments=True (default): comments become leading block comments
    assert '# end rule comment\nNOUN: "flies"' in formatted
    assert '# end expansion comment\nVERB: "like"' in formatted
