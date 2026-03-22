import pytest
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
