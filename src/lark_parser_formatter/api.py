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

    # Squash more than 2 consecutive newlines to exactly 2 to ensure idempotency
    formatted = re.sub(r"\n{3,}", "\n\n", formatted)

    return formatted.strip() + "\n"
