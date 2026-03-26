"""
Tests for %import grouping/sorting and %ignore grouping.
"""

from lark_parser_formatter.api import format_text
from lark_parser_formatter.config import FormatterConfig


def _cfg(**kw):
    defaults = dict(allow_short_rules_on_a_single_line=False)
    defaults.update(kw)
    return FormatterConfig(**defaults)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# %import grouping
# ---------------------------------------------------------------------------


def test_group_imports_sort_and_group():
    """Imports are sorted alphabetically and grouped by path prefix."""
    grammar = """
start: rule1

rule1: "a"

%import units.WS_INLINE
%import common.CNAME
%import units.NUMBER
"""
    config = _cfg(group_imports=True)
    formatted = format_text(grammar, config)

    # common comes before units
    idx_common = formatted.index("%import common.CNAME")
    idx_units_n = formatted.index("%import units.NUMBER")
    idx_units_w = formatted.index("%import units.WS_INLINE")

    assert idx_common < idx_units_n < idx_units_w

    # A blank line separates the two path groups
    between = formatted[idx_common:idx_units_n]
    assert "\n\n" in between


def test_group_imports_relative_first():
    """Relative-path imports appear before absolute-path imports."""
    grammar = """
start: rule1

rule1: "a"

%import import_path_a.CNAME
%import import_path_a.NUMBER
%import .relative.WS_INLINE
"""
    config = _cfg(group_imports=True)
    formatted = format_text(grammar, config)

    idx_rel = formatted.index("%import .relative.WS_INLINE")
    idx_abs = formatted.index("%import import_path_a.CNAME")

    assert idx_rel < idx_abs


def test_group_imports_disabled():
    """When group_imports=False, import order matches the source."""
    grammar = """
start: rule1

rule1: "a"

%import units.WS_INLINE
%import common.CNAME
"""
    config = _cfg(group_imports=False)
    formatted = format_text(grammar, config)

    idx_ws = formatted.index("%import units.WS_INLINE")
    idx_cn = formatted.index("%import common.CNAME")

    assert idx_ws < idx_cn


def test_collapse_imports():
    """Same-path non-aliased imports collapse into multi-import form."""
    grammar = """
start: rule1

rule1: "a"

%import common.NUMBER
%import common.WS_INLINE
"""
    config = _cfg(group_imports=True, collapse_imports=True)
    formatted = format_text(grammar, config)

    assert "%import common (NUMBER, WS_INLINE)" in formatted
    # Individual lines should not appear
    assert "%import common.NUMBER\n" not in formatted
    assert "%import common.WS_INLINE\n" not in formatted


def test_collapse_imports_aliased_stays_separate():
    """Aliased imports are never collapsed."""
    grammar = """
start: rule1

rule1: "a"

%import common.CNAME -> NAME
%import common.WS_INLINE
"""
    config = _cfg(group_imports=True, collapse_imports=True)
    formatted = format_text(grammar, config)

    # Only WS_INLINE collapses (just 1 non-aliased → stays individual)
    assert "%import common.CNAME -> NAME" in formatted


# ---------------------------------------------------------------------------
# %ignore grouping
# ---------------------------------------------------------------------------


def test_group_ignores_at_end():
    """All %ignore directives are moved to the end of the file."""
    grammar = """
%ignore WS

rule1: "a"

rule2: "b"
"""
    config = _cfg(group_ignores=True)
    formatted = format_text(grammar, config)

    idx_rule1 = formatted.index("rule1")
    idx_rule2 = formatted.index("rule2")
    idx_ignore = formatted.index("%ignore WS")

    assert idx_rule1 < idx_rule2 < idx_ignore


def test_group_ignores_no_blank_between():
    """Multiple %ignore lines have no blank lines between them."""
    grammar = """
rule1: "a"

%ignore WS
%ignore COMMENT
"""
    config = _cfg(group_ignores=True)
    formatted = format_text(grammar, config)

    idx_ws = formatted.index("%ignore WS")
    idx_comment = formatted.index("%ignore COMMENT")

    # The text between must not contain a blank line
    between = formatted[idx_ws:idx_comment]
    assert "\n\n" not in between


def test_group_ignores_disabled():
    """When group_ignores=False, %ignore stays in its source position."""
    grammar = """
%ignore WS

rule1: "a"
"""
    config = _cfg(group_ignores=False)
    formatted = format_text(grammar, config)

    idx_ignore = formatted.index("%ignore WS")
    idx_rule1 = formatted.index("rule1")

    assert idx_ignore < idx_rule1
