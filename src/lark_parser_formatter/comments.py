"""
Comment handling and attachment logic for Lark grammars.
"""

from dataclasses import dataclass
from typing import List, Optional
from lark import Token

@dataclass
class Comment:
    text: str
    line: int
    column: int
    end_line: int
    end_column: int

class CommentStash:
    def __init__(self) -> None:
        self.comments: List[Comment] = []
        
    def process_comment(self, token: Token) -> Token:
        """Lexer callback to intercept and store comments."""
        # Lark tokens have line, column, end_line, end_column if propagate_positions=True
        self.comments.append(
            Comment(
                text=token.value,
                line=token.line or 0,
                column=token.column or 0,
                end_line=token.end_line or 0,
                end_column=token.end_column or 0
            )
        )
        return token
        
    def get_comments_before_line(self, line: int) -> List[Comment]:
        """Return and remove comments that appear strictly before the given line."""
        matching = []
        remaining = []
        for c in self.comments:
            if c.end_line < line:
                matching.append(c)
            else:
                remaining.append(c)
        self.comments = remaining
        return matching
        
    def get_inline_comment(self, line: int) -> Optional[Comment]:
        """Return and remove a comment that appears on the exact same line."""
        for i, c in enumerate(self.comments):
            if c.line == line:
                return self.comments.pop(i)
        return None
        
    def get_remaining(self) -> List[Comment]:
        """Return the unconsumed comments."""
        return self.comments
