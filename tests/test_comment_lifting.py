"""
Tests for lift_inline_comments behaviour.
"""

from lark_parser_formatter.api import format_text
from lark_parser_formatter.config import FormatterConfig


def _cfg(**kw):
    defaults = dict(allow_short_rules_on_a_single_line=False)
    defaults.update(kw)
    return FormatterConfig(**defaults)  # type: ignore[arg-type]


def test_lift_rule_trailing_comment():
    """A trailing comment on a rule line is lifted to a leading comment."""
    grammar = """
NOUN: "flies" | "bananas" // end of rule
"""
    config = _cfg(lift_inline_comments=True, align_colons="hanging")
    formatted = format_text(grammar, config)

    # Comment appears BEFORE the rule name
    idx_comment = formatted.index("// end of rule")
    idx_noun = formatted.index("NOUN")
    assert idx_comment < idx_noun


def test_lift_alternative_trailing_comment():
    """
    A trailing comment on the last alternative of a rule is lifted to
    before the rule definition.
    """
    grammar = """
VERB: "like"
    | "flies"  // last alternative comment
"""
    config = _cfg(lift_inline_comments=True, align_colons="hanging")
    formatted = format_text(grammar, config)

    idx_comment = formatted.index("// last alternative comment")
    idx_verb = formatted.index("VERB")
    assert idx_comment < idx_verb


def test_no_lift_inline_comments():
    """When lift_inline_comments=False, comments stay at end of line."""
    grammar = """
NOUN: "flies" | "bananas" // end of rule
"""
    config = _cfg(lift_inline_comments=False, align_colons="hanging")
    formatted = format_text(grammar, config)

    # Comment appears AFTER the content (on the last alternative line, not lifted)
    assert "// end of rule" in formatted
    idx_comment = formatted.index("// end of rule")
    idx_noun = formatted.index("NOUN")
    # Comment is AFTER the NOUN definition starts (not lifted above it)
    assert idx_comment > idx_noun


def test_lift_uses_comment_style():
    """Lifted comments honour the comment_style config option."""
    grammar = """
VERB: "like"
    | "flies"  // remark
"""
    config = _cfg(lift_inline_comments=True, comment_style="#", align_colons="hanging")
    formatted = format_text(grammar, config)

    assert "# remark" in formatted
    assert "// remark" not in formatted
