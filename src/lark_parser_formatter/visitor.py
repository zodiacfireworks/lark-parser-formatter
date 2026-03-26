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

        self.is_dry_run = False
        self.force_single_line = False
        self.is_root_rule_expansions = False
        self.target_first_token_col = 0
        self.last_node_end_line = 0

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

    def get_current_column(self) -> int:
        col = 0
        for chunk in reversed(self.output):
            idx = chunk.rfind("\n")
            if idx != -1:
                col += len(chunk) - idx - 1
                break
            col += len(chunk)
        return col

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
        if not self.output or self.is_dry_run:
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
        if self.is_dry_run:
            return

        # Drain comments before this line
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

    def handle_inline_comment(self, line: int) -> None:
        if not line or self.is_dry_run:
            return
        c = self.comments.get_inline_comment(line)
        if c:
            text = c.text.strip()
            if text.startswith("//"):
                clean = text[2:].strip()
            elif text.startswith("#"):
                clean = text[1:].strip()
            else:
                clean = text
            style = getattr(self.config, "comment_style", "//")

            if getattr(self.config, "align_trailing_comments", False):
                target = getattr(self, "max_line_length", 0)
                current = self.get_current_column()
                pad = max(1, target - current + 1)
                self.write(" " * pad + f"{style} {clean}")
            else:
                self.write(f"  {style} {clean}")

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
        self.handle_inline_comment(getattr(tree.meta, "end_line", 0))
        self.write("\n")

    def _check_single_line(
        self, name: str, expansions_children: list
    ) -> tuple[bool, str]:
        temp_visitor = type(self)(self.config, self.comments)
        temp_visitor.is_dry_run = True
        temp_visitor.force_single_line = True
        temp_visitor.colon_col = getattr(self, "colon_col", 0)
        temp_visitor.target_first_token_col = getattr(self, "target_first_token_col", 0)

        for child in expansions_children:
            if isinstance(child, Tree):
                temp_visitor.visit(child)
            elif isinstance(child, Token):
                if getattr(child, "value", "") == "|":
                    temp_visitor.write(" | ")
                else:
                    temp_visitor.write(getattr(child, "value", ""))

        content = "".join(temp_visitor.output)
        if "\n" in content:
            return False, ""

        limit = getattr(self.config, "column_limit", 100) * (2 / 3)
        offset = len(name) + 3 if name else self.get_current_column()
        if offset + len(content) <= limit:
            return True, content
        return False, ""

    def _calculate_max_label_column(self, name: str, expansions_children: list) -> int:
        if not self.config.align_labels:
            return 0

        temp_visitor = type(self)(self.config, self.comments)
        temp_visitor.is_dry_run = True
        temp_visitor.colon_col = getattr(self, "colon_col", 0)
        temp_visitor.target_first_token_col = getattr(self, "target_first_token_col", 0)

        if self.config.align_colons == "hanging":
            temp_visitor.write(name + ": ")
        else:
            padding = max(1, self.colon_col - len(name))
            temp_visitor.write(name + " " * padding + ": ")

        for child in expansions_children:
            temp_visitor.current_indent = getattr(self.config, "indent_width", 4)
            if isinstance(child, Tree):
                temp_visitor.visit(child)
            temp_visitor.current_indent = 0

        lines = "".join(temp_visitor.output).splitlines()
        max_col = 0
        for line in lines:
            if "->" in line:
                idx = line.find("->")
                if idx > max_col:
                    max_col = idx

        return max_col

    def _format_definition(self, tree: Tree) -> None:
        self._enforce_min_empty_lines()
        name_node = tree.children[0]
        if isinstance(name_node, Token):
            name = name_node.value
            line = name_node.line
        elif isinstance(name_node, Tree) and name_node.children:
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

        found_colon = False
        expansions_children = []
        for child in tree.children:
            if not found_colon:
                if isinstance(child, Token) and child.value == ":":
                    found_colon = True
                continue
            expansions_children.append(child)

        self.current_label_col = 0
        if expansions_children:
            self.current_label_col = self._calculate_max_label_column(
                name, expansions_children
            )

        is_single_line = False
        single_line_content = ""
        allow_short = getattr(self.config, "allow_short_rules_on_a_single_line", True)
        overrules = getattr(self.config, "single_line_overrules_hanging_colon", True)

        if allow_short and expansions_children:
            if (
                getattr(self.config, "align_colons", "trailing") == "hanging"
                and not overrules
            ):
                pass
            else:
                is_single_line, single_line_content = self._check_single_line(
                    name, expansions_children
                )

        if is_single_line:
            if getattr(self.config, "align_colons", "trailing") in [
                "trailing",
                "hanging",
            ]:
                padding = max(1, getattr(self, "colon_col", 0) - len(name))
                self.write(" " * padding + ": ")
            else:
                self.write(" : ")

            self.write(single_line_content)
            self.handle_inline_comment(getattr(tree.meta, "end_line", 0))
            self.write("\n")
            return

        if self.config.align_colons == "hanging":
            self.write(": ")
            self.target_first_token_col = len(name) + 2
        else:
            padding = max(1, self.colon_col - len(name))
            self.write(" " * padding + ": ")
            self.target_first_token_col = self.colon_col + 2

        for child in expansions_children:
            self.current_indent = getattr(self.config, "indent_width", 4)
            if isinstance(child, Token):
                if child.value == "|":
                    self.write("\n")
                    self.write_indent()
                    if getattr(self.config, "align_first_tokens", False):
                        target_col = getattr(self, "target_first_token_col", 0)
                        current_col = self.get_current_column()
                        pad = max(1, target_col - current_col - 1)
                        self.write("|" + " " * pad)
                    else:
                        self.write("| ")
                else:
                    self.write(child.value)
            elif isinstance(child, Tree):
                old_root = getattr(self, "is_root_rule_expansions", False)
                if child.data == "expansions":
                    self.is_root_rule_expansions = True
                self.visit(child)
                self.is_root_rule_expansions = old_root
            self.current_indent = 0

        self.handle_inline_comment(getattr(tree.meta, "end_line", 0))
        self.write("\n")

    def expansions(self, tree: Tree) -> None:
        is_single_line = getattr(self, "force_single_line", False)
        is_root = getattr(self, "is_root_rule_expansions", False)
        allow_blocks = getattr(self.config, "allow_short_blocks_on_a_single_line", True)

        if not is_single_line and allow_blocks and not is_root:
            is_single_line, _ = self._check_single_line("", tree.children)

        old_force = getattr(self, "force_single_line", False)
        self.force_single_line = is_single_line

        old_root = getattr(self, "is_root_rule_expansions", False)
        self.is_root_rule_expansions = False

        for child in tree.children:
            if isinstance(child, Token) and child.value.strip() == "|":
                if self.force_single_line:
                    self.write(" | ")
                else:
                    line_to_extract = getattr(child, "line", 0)
                    if line_to_extract:
                        # Extract the trailing comment of the previous line BEFORE creating the newline
                        self.handle_inline_comment(line_to_extract - 1)

                    self.write("\n")
                    if line_to_extract:
                        self.handle_comments(line_to_extract)

                    self.write_indent()
                    if getattr(self.config, "align_first_tokens", False):
                        target_col = getattr(self, "target_first_token_col", 0)
                        current_col = self.get_current_column()
                        pad = max(1, target_col - current_col - 1)
                        self.write("|" + " " * pad)
                    else:
                        self.write("| ")
            elif isinstance(child, Tree):
                self.visit(child)

        self.force_single_line = old_force
        self.is_root_rule_expansions = old_root

    def alias(self, tree: Tree) -> None:
        for child in tree.children:
            if getattr(child, "value", "") == "->":
                col = getattr(self, "current_label_col", 0)
                if (
                    isinstance(col, int)
                    and col > 0
                    and not getattr(self, "is_dry_run", False)
                ):
                    pad = max(1, col - self.get_current_column())
                    self.write(" " * pad + "-> ")
                else:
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
        self.handle_inline_comment(getattr(tree.meta, "end_line", 0))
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
            self.handle_inline_comment(getattr(tree.meta, "end_line", 0))
            self.write("\n")
            return

        for child in tree.children:
            if isinstance(child, Tree):
                self.visit(child)
            elif isinstance(child, Token):
                if child.type == "_nl":
                    continue
                self.write(child.value)
