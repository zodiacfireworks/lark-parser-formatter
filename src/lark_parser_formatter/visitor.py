"""
CST Visitor for formatting Lark grammars.
"""

from typing import List
from lark import Tree, Token
from lark.visitors import Interpreter

from .alignment import AlignmentManager
from .config import FormatterConfig
from .comments import CommentStash


class LarkFormatterVisitor(Interpreter):
    def __init__(self, config: FormatterConfig, comments: CommentStash):
        self.config = config
        self.comments = comments
        self.alignment = AlignmentManager(config)
        self.output: List[str] = []
        self.current_indent = 0

        # Determine rule names for colon alignment padding
        self.rule_names: List[str] = []

    def format(self, tree: Tree) -> str:
        # Pre-pass to find all rule names for colon alignment group
        self._collect_rule_names(tree)
        self.colon_col = self.alignment.calculate_colon_column(self.rule_names)

        self.visit(tree)

        for c in self.comments.get_remaining():
            text = c.text.strip()
            if text.startswith("//"):
                clean = text[2:].strip()
            elif text.startswith("#"):
                clean = text[1:].strip()
            else:
                clean = text

            style = getattr(self.config, "comment_style", "//")
            if clean:
                self.write(f"\n{style} {clean}\n")
            else:
                self.write(f"\n{style}\n")

        return "".join(self.output)

    def _collect_rule_names(self, tree: Tree) -> None:
        for child in tree.children:
            if isinstance(child, Tree):
                if child.data in ("rule", "token"):
                    name_token = child.children[0]
                    if isinstance(name_token, Token):
                        self.rule_names.append(name_token.value)
                    elif isinstance(name_token, Tree) and name_token.children:
                        first = name_token.children[0]
                        if isinstance(first, Token):
                            self.rule_names.append(first.value)
                self._collect_rule_names(child)

    def write(self, text: str) -> None:
        self.output.append(text)

    def write_indent(self) -> None:
        if getattr(self.config, "use_tab", False):
            tabs = self.current_indent // getattr(self.config, "indent_width", 4)
            self.write("\t" * tabs)
        else:
            self.write(" " * self.current_indent)

    def _enforce_min_empty_lines(self) -> None:
        if not self.output:
            return

        min_empty = getattr(self.config, "min_empty_lines", 1)
        if min_empty < 0:
            return

        trailing_text = "".join(self.output[-5:])
        newlines = len(trailing_text) - len(trailing_text.rstrip("\n"))

        required_newlines = min_empty + 1
        if newlines < required_newlines:
            self.write("\n" * (required_newlines - newlines))

    def handle_comments(self, line: int) -> None:
        # Drain comments before or on this line
        for c in self.comments.get_comments_before_line(line):
            text = c.text.strip()
            if text.startswith("//"):
                clean = text[2:].strip()
            elif text.startswith("#"):
                clean = text[1:].strip()
            else:
                clean = text

            style = getattr(self.config, "comment_style", "//")
            self.write_indent()
            if clean:
                self.write(f"{style} {clean}\n")
            else:
                self.write(f"{style}\n")

    def rule(self, tree: Tree) -> None:
        """Format a parser rule."""
        self._format_definition(tree)

    def token(self, tree: Tree) -> None:
        """Format a terminal definition."""
        self._format_definition(tree)

    def ignore(self, tree: Tree) -> None:
        """Format %ignore directive."""
        self._enforce_min_empty_lines()
        if tree.meta.line:
            self.handle_comments(tree.meta.line)

        self.write("%ignore ")
        for child in tree.children[1:]:  # Skip %ignore token itself
            if isinstance(child, Tree):
                self.visit(child)
            elif isinstance(child, Token):
                self.write(child.value)
        self.write("\n")

    def _format_definition(self, tree: Tree) -> None:
        # Generic handling for rules and tokens
        self._enforce_min_empty_lines()
        name_node = tree.children[0]
        if isinstance(name_node, Token):
            name = name_node.value
            line = name_node.line
        elif isinstance(name_node, Tree) and name_node.children:
            # Usually Tree('rule', [Token('RULE', 'start')])
            first_child = name_node.children[0]
            if isinstance(first_child, Token):
                name = first_child.value
                line = first_child.line
            else:
                name = ""
                line = getattr(tree.meta, "line", getattr(name_node.meta, "line", 0))
        else:
            name = ""
            line = getattr(tree.meta, "line", getattr(name_node.meta, "line", 0))

        if line:
            self.handle_comments(line)

        self.write(name)

        # Calculate padding to colon
        if self.config.align_colons == "hanging":
            self.write(": ")
        else:
            padding = max(1, self.colon_col - len(name))
            self.write(" " * padding + ": ")

        # Traverse rule definition body right after the colon
        found_colon = False
        for child in tree.children:
            if not found_colon:
                if isinstance(child, Token) and child.value == ":":
                    found_colon = True
                continue

            self.current_indent = getattr(self.config, "indent_width", 4)
            if isinstance(child, Token):
                if child.value == "|":
                    self.write("\n")
                    self.write_indent()
                    self.write("| ")
                else:
                    self.write(child.value)
            elif isinstance(child, Tree):
                self.visit(child)
            self.current_indent = 0

        self.write("\n")

    def expansions(self, tree: Tree) -> None:
        for child in tree.children:
            if isinstance(child, Token) and child.value.strip() == "|":
                self.write("\n")
                line_to_extract = getattr(child, "end_line", getattr(child, "line", 0))
                if line_to_extract:
                    self.handle_comments(line_to_extract)
                self.write_indent()
                self.write("| ")
            elif isinstance(child, Tree):
                self.visit(child)

    def alias(self, tree: Tree) -> None:
        # Usually expr and maybe an alias name
        for child in tree.children:
            if getattr(child, "value", "") == "->":
                self.write(" -> ")
            elif isinstance(child, Tree):
                self.visit(child)
            elif isinstance(child, Token):
                self.write(child.value + " ")

    def expr(self, tree: Tree) -> None:
        for child in tree.children:
            if isinstance(child, Tree):
                self.visit(child)
            elif isinstance(child, Token):
                self.write(child.value)

    def expansion(self, tree: Tree) -> None:
        first = True
        for child in tree.children:
            if child is None:
                continue
            if not first:
                self.write(" ")
            if isinstance(child, Tree):
                self.visit(child)
            elif isinstance(child, Token):
                self.write(child.value)
            first = False

    def multi_import(self, tree: Tree) -> None:
        self._enforce_min_empty_lines()
        if getattr(tree.meta, "line", 0):
            self.handle_comments(tree.meta.line)
        self.write("%import ")
        for child in tree.children[1:]:
            if child is None:
                continue
            if isinstance(child, Tree):
                self.visit(child)
                if child.data == "import_path":
                    self.write(" ")
            elif isinstance(child, Token):
                self.write(child.value)
        self.write("\n")

    def name_list(self, tree: Tree) -> None:
        for child in tree.children:
            if child is None:
                continue
            if isinstance(child, Token):
                if child.value == ",":
                    self.write(", ")
                else:
                    self.write(child.value)
            elif isinstance(child, Tree):
                self.visit(child)

    # Fallback visitor for other tree types (literal, literal_range, etc.)
    def __default__(self, tree: Tree) -> None:
        if tree.data == "import":
            self._enforce_min_empty_lines()
            if getattr(tree.meta, "line", 0):
                self.handle_comments(tree.meta.line)
            self.write("%import ")
            for child in tree.children[1:]:
                if child is None:
                    continue
                if isinstance(child, Tree):
                    self.visit(child)
                elif isinstance(child, Token):
                    if child.value == "->":
                        self.write(" -> ")
                    else:
                        self.write(child.value)
            self.write("\n")
            return

        for child in tree.children:
            if isinstance(child, Tree):
                self.visit(child)
            elif isinstance(child, Token):
                if child.type == "_nl":
                    continue
                self.write(child.value)
