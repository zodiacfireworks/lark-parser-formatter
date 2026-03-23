"""
Configuration structures for Lark Formatter.
"""

from dataclasses import dataclass
from typing import Literal

AlignMethod = Literal["none", "trailing", "hanging"]
CommentStyle = Literal["//", "#"]


@dataclass
class FormatterConfig:
    align_colons: AlignMethod = "trailing"
    indent_width: int = 4
    column_limit: int = 100
    grouped_alignments: bool = True
    comment_style: CommentStyle = "//"
