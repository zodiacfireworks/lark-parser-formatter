"""
Lark formatting API and entry points.
"""

from typing import Optional
import lark
from lark import Lark

from .config import FormatterConfig
from .comments import CommentStash
from .visitor import LarkFormatterVisitor


def format_text(source: str, config: Optional[FormatterConfig] = None) -> str:
    """
    Format a piece of text that conforms to Lark syntax.

    Args:
        source: The string text of the `.lark` grammar definition.
        config: Optional formatting configuration.

    Returns:
        The formatted `.lark` text.
    """
    config = config or FormatterConfig()
    comments = CommentStash()

    parser = Lark.open(
        "grammars/lark.lark",
        rel_to=lark.__file__,
        parser="lalr",
        keep_all_tokens=True,
        propagate_positions=True,
        lexer_callbacks={"COMMENT": comments.process_comment},
    )

    tree = parser.parse(source)

    visitor = LarkFormatterVisitor(config, comments)
    formatted = visitor.format(tree)

    import re

    # Squash blank lines exceeding max_empty_lines_to_keep while never producing
    # more than max(max_empty_lines_to_keep, min_empty_lines) blank lines.
    # This ensures min_empty_lines can work up to max_empty_lines_to_keep.
    max_empty = getattr(config, "max_empty_lines_to_keep", 1)
    if max_empty >= 0:
        newlines_to_match = max_empty + 2
        replace_with = "\n" * (max_empty + 1)
        formatted = re.sub(rf"\n{{{newlines_to_match},}}", replace_with, formatted)

    # Strip trailing whitespaces universally across generated format lines
    formatted = "\n".join(line.rstrip() for line in formatted.splitlines())

    return formatted.strip() + "\n"
