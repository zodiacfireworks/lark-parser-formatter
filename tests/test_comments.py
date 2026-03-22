import pytest
from lark import Token
from lark_parser_formatter.comments import CommentStash

def test_comment_stash_logic():
    stash = CommentStash()
    
    # Simulate lexer callback
    t1 = Token("COMMENT", "// Leading comment")
    t1.line, t1.column, t1.end_line, t1.end_column = 1, 1, 1, 19
    
    t2 = Token("COMMENT", "// Inline comment")
    t2.line, t2.column, t2.end_line, t2.end_column = 2, 20, 2, 38
    
    t3 = Token("COMMENT", "// Trailing comment")
    t3.line, t3.column, t3.end_line, t3.end_column = 4, 1, 4, 20
    
    stash.process_comment(t1)
    stash.process_comment(t2)
    stash.process_comment(t3)
    
    assert len(stash.comments) == 3
    
    # Extract comments before line 2
    before_2 = stash.get_comments_before_line(2)
    assert len(before_2) == 1
    assert before_2[0].text == "// Leading comment"
    
    # Extract inline for line 2
    inline_2 = stash.get_inline_comment(2)
    assert inline_2 is not None
    assert inline_2.text == "// Inline comment"
    
    # Only 1 comment left
    assert len(stash.comments) == 1
    
    # Extract before line 10
    remaining = stash.get_comments_before_line(10)
    assert len(remaining) == 1
    assert remaining[0].text == "// Trailing comment"
    assert len(stash.comments) == 0
