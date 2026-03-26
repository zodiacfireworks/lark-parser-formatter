"""
Tests for per-group colon alignment.
"""

from lark_parser_formatter.api import format_text
from lark_parser_formatter.config import FormatterConfig


def _cfg(**kw):
    defaults = dict(
        allow_short_rules_on_a_single_line=False,
        grouped_alignments=True,
    )
    defaults.update(kw)
    return FormatterConfig(**defaults)  # type: ignore[arg-type]


def test_grouped_colon_alignment_rules():
    """
    Rules separated by a blank line form distinct alignment groups.
    Each group aligns its colon to the longest name in that group, not
    the longest name across all rules.
    """
    grammar = """
section: "[" NAME "]"
item: NAME "=" VALUE

NAME: /\\w/+
VALUE: /./+
"""
    config = _cfg()
    formatted = format_text(grammar, config)
    lines = formatted.splitlines()

    # Find the colon columns for each rule
    def colon_col(name):
        for line in lines:
            if line.startswith(name):
                return line.index(":")
        return -1

    # 'section' and 'item' are in the same group (no blank line between)
    assert colon_col("section") == colon_col(
        "item"
    ), "'section' and 'item' should share the same colon column"

    # 'NAME' and 'VALUE' form a separate group
    assert colon_col("NAME") == colon_col(
        "VALUE"
    ), "'NAME' and 'VALUE' should share the same colon column"

    # The two groups must NOT share the same colon column (different name widths)
    rule_col = colon_col("section")
    term_col = colon_col("NAME")
    assert (
        rule_col != term_col
    ), "Rule group and terminal group should have different colon columns"


def test_grouped_colon_alignment_terminals():
    """
    Terminal definitions with different lengths in two groups align
    independently within each group.
    """
    grammar = """
A: "a"
BB: "bb"

CCC: "ccc"
DDDD: "dddd"
"""
    config = _cfg()
    formatted = format_text(grammar, config)
    lines = formatted.splitlines()

    def colon_col(name):
        for line in lines:
            if line.startswith(name + " ") or line.lstrip().startswith(name + " "):
                return line.index(":")
        return -1

    assert colon_col("A") == colon_col("BB"), "Group 1 should align colons"
    assert colon_col("CCC") == colon_col("DDDD"), "Group 2 should align colons"

    # Group 2 (longer longest name) should have a wider colon column than group 1
    assert colon_col("DDDD") > colon_col(
        "BB"
    ), "Group 2 colon column should be wider than group 1"


def test_global_alignment_disabled():
    """
    When grouped_alignments=False, a single global colon column is used.
    """
    grammar = """
section: "[" NAME "]"
item: NAME "=" VALUE

NAME: /\\w/+
VALUE_LONG: /./+
"""
    config = _cfg(grouped_alignments=False)
    formatted = format_text(grammar, config)
    lines = formatted.splitlines()

    def colon_col(name):
        for line in lines:
            if line.startswith(name):
                return line.index(":")
        return -1

    # All definitions should share a single colon column
    cols = {colon_col(n) for n in ("section", "item", "NAME", "VALUE_LONG")}
    assert len(cols) == 1, f"Expected single colon column; got {cols}"
