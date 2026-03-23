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
    use_tab: bool = False
    tab_width: int = 4
    max_empty_lines_to_keep: int = 1
    min_empty_lines: int = 1
    column_limit: int = 100
    grouped_alignments: bool = True
    comment_style: CommentStyle = "//"
