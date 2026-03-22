"""
Lark Parser Formatter.

A code formatter for Lark grammar files, providing syntactical parity 
with tools like Antlr4Formatter.
"""

from .api import format_text, FormatterConfig

__all__ = ["format_text", "FormatterConfig"]
