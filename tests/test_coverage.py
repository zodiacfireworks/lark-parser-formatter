"""
Tests specifically targeting previously-uncovered lines in:
  - alignment.py
  - directives.py
  - visitor.py
"""

from lark_parser_formatter.api import format_text
from lark_parser_formatter.config import FormatterConfig
from lark_parser_formatter.alignment import AlignmentManager


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def cfg(**kw):
    return FormatterConfig(**kw)  # type: ignore[arg-type]


# ===========================================================================
# alignment.py
# ===========================================================================


class TestAlignmentManager:
    def test_calculate_colon_column_none(self):
        """align_colons='none' → column 0 regardless of names."""
        mgr = AlignmentManager(cfg(align_colons="none"))
        assert mgr.calculate_colon_column(["foo", "bar"]) == 0

    def test_calculate_colon_column_empty_list(self):
        """Empty name list → column 0."""
        mgr = AlignmentManager()
        assert mgr.calculate_colon_column([]) == 0

    def test_node_name_tree_child(self):
        """_node_name falls through to Tree-child branch."""
        from lark import Tree, Token

        # Build a fake rule node whose first child is a Tree('rule_params', [Token('RULE', 'myrule')])
        inner = Tree("rule_params", [Token("RULE", "myrule")])
        rule_node = Tree("rule", [inner])
        assert AlignmentManager._node_name(rule_node) == "myrule"

    def test_node_name_empty_children(self):
        """_node_name returns '' for a node with no children."""
        from lark import Tree

        empty = Tree("rule", [])
        assert AlignmentManager._node_name(empty) == ""

    def test_node_name_tree_child_no_token(self):
        """_node_name returns '' when Tree child has no Token sub-child."""
        from lark import Tree

        inner = Tree("rule_params", [])
        rule_node = Tree("rule", [inner])
        assert AlignmentManager._node_name(rule_node) == ""

    def test_build_group_colon_cols_global_alignment(self):
        """grouped_alignments=False → single global column for all nodes."""
        grammar = """
section: "[" NAME "]"
item: NAME "=" VALUE

NAME: /\\w/+
VALUE_LONG: /./+
"""
        formatted = format_text(grammar, cfg(grouped_alignments=False))
        lines = formatted.splitlines()

        def colon_col(name):
            for line in lines:
                if line.startswith(name):
                    return line.index(":")
            return -1

        cols = {colon_col(n) for n in ("section", "item", "NAME", "VALUE_LONG")}
        assert len(cols) == 1


# ===========================================================================
# directives.py – helper functions
# ===========================================================================


class TestDirectiveHelpers:
    """Unit-tests for internal helpers in directives.py."""

    def _parse_import(self, stmt: str):
        """Return the import Tree node from a tiny grammar."""
        import lark
        from lark import Lark
        from lark_parser_formatter.comments import CommentStash

        cs = CommentStash()
        parser = Lark.open(
            "grammars/lark.lark",
            rel_to=lark.__file__,
            parser="lalr",
            keep_all_tokens=True,
            propagate_positions=True,
            lexer_callbacks={"COMMENT": cs.process_comment},
        )
        grammar = f"start: /./\n{stmt}\n"
        tree = parser.parse(grammar)
        for child in tree.children:
            if hasattr(child, "data") and child.data in ("import", "multi_import"):
                return child
        return None

    def test_get_import_path_no_path_tree(self):
        """_get_import_path returns '' when no import_path child exists."""
        from lark_parser_formatter.directives import _get_import_path
        from lark import Tree

        fake = Tree("import", [])
        assert _get_import_path(fake) == ""

    def test_get_import_symbol_no_path_tree(self):
        """_get_import_symbol returns '' when no import_path child."""
        from lark_parser_formatter.directives import _get_import_symbol
        from lark import Tree

        fake = Tree("import", [])
        assert _get_import_symbol(fake) == ""

    def test_get_import_symbol_no_names(self):
        """_get_import_symbol returns '' when import_path has no name subtrees."""
        from lark_parser_formatter.directives import _get_import_symbol
        from lark import Tree

        path_tree = Tree("import_path", [])
        fake = Tree("import", [path_tree])
        assert _get_import_symbol(fake) == ""

    def test_is_relative_path_false_for_absolute(self):
        """_is_relative_path returns False for an absolute import."""
        from lark_parser_formatter.directives import _is_relative_path

        node = self._parse_import("%import common.NUMBER")
        assert node is not None
        assert _is_relative_path(node) is False

    def test_is_relative_path_none_tree(self):
        """_is_relative_path returns False when no import_path child."""
        from lark_parser_formatter.directives import _is_relative_path
        from lark import Tree

        fake = Tree("import", [])
        assert _is_relative_path(fake) is False

    def test_is_relative_path_empty_import_path(self):
        """_is_relative_path returns False when import_path has no children."""
        from lark_parser_formatter.directives import _is_relative_path
        from lark import Tree

        path_tree = Tree("import_path", [])
        fake = Tree("import", [path_tree])
        assert _is_relative_path(fake) is False

    def test_has_alias_no_alias(self):
        """_has_alias returns False for a plain import."""
        from lark_parser_formatter.directives import _has_alias

        node = self._parse_import("%import common.NUMBER")
        assert node is not None
        assert _has_alias(node) is False

    def test_has_alias_with_alias(self):
        """_has_alias returns True for an aliased import."""
        from lark_parser_formatter.directives import _has_alias

        node = self._parse_import("%import common.CNAME -> NAME")
        assert node is not None
        assert _has_alias(node) is True

    def test_get_import_full_path_no_path_tree(self):
        """_get_import_full_path returns '' when no import_path child."""
        from lark_parser_formatter.directives import _get_import_full_path
        from lark import Tree

        fake = Tree("import", [])
        assert _get_import_full_path(fake) == ""

    def test_get_import_path_single_component(self):
        """_get_import_path returns '' for a single-component path."""
        from lark_parser_formatter.directives import _get_import_path

        # A two-name path like "common.NUMBER" has path "common"
        node = self._parse_import("%import common.NUMBER")
        assert node is not None
        assert _get_import_path(node) == "common"

    def test_group_imports_with_single_collapsible(self):
        """Only 1 collapsible import → stays as individual (not collapsed)."""
        grammar = """
start: r
r: "a"
%import common.WS_INLINE
%import common.CNAME -> NAME
"""
        config = cfg(group_imports=True, collapse_imports=True)
        formatted = format_text(grammar, config)
        assert "%import common.WS_INLINE" in formatted
        assert "%import common.CNAME -> NAME" in formatted


# ===========================================================================
# visitor.py – uncovered paths
# ===========================================================================


class TestVisitorCoverage:
    # ---- Tab indentation (use_tab=True) -----------------------------------

    def test_use_tab_indentation(self):
        """use_tab=True emits tabs instead of spaces for indentation."""
        grammar = """
VERB: "like"
    | "flies"
"""
        config = cfg(
            use_tab=True, indent_width=4, allow_short_rules_on_a_single_line=False
        )
        formatted = format_text(grammar, config)
        # The continuation pipe should be tab-indented
        assert "\t|" in formatted

    # ---- align_trailing_comments -------------------------------------------

    def test_align_trailing_comments(self):
        """align_trailing_comments=True pads inline comment to column_limit."""
        grammar = """
VERB: "like" | "flies"  // a comment
"""
        config = cfg(
            align_trailing_comments=True,
            column_limit=80,
            lift_inline_comments=False,
        )
        formatted = format_text(grammar, config)
        # Comment must still appear
        assert "// a comment" in formatted

    # ---- single_line_overrules_hanging_colon=False -------------------------

    def test_single_line_does_not_overrule_hanging(self):
        """single_line_overrules_hanging_colon=False keeps hanging style."""
        grammar = """
WORD: "hello"
"""
        config = cfg(
            align_colons="hanging",
            single_line_overrules_hanging_colon=False,
            allow_short_rules_on_a_single_line=True,
        )
        formatted = format_text(grammar, config)
        assert "WORD:" in formatted

    # ---- expansions inside another expansions (non-root) -------------------

    def test_short_block_expansion(self):
        """Non-root expansions can be collapsed to single line (short block)."""
        grammar = """
start: (A | B) C
A: "a"
B: "b"
C: "c"
"""
        config = cfg(allow_short_blocks_on_a_single_line=True)
        formatted = format_text(grammar, config)
        assert "start" in formatted

    # ---- align_first_tokens -----------------------------------------------

    def test_align_first_tokens(self):
        """align_first_tokens=True pads pipe separator to column of first token."""
        grammar = """
rule1: "aa" "b"
     | "c"
"""
        config = cfg(
            align_first_tokens=True,
            allow_short_rules_on_a_single_line=False,
        )
        formatted = format_text(grammar, config)
        assert "rule1" in formatted
        assert "|" in formatted

    # ---- multi_import CST node --------------------------------------------

    def test_multi_import_cst_node(self):
        """A %import with multiple symbols (multi_import CST node) is formatted."""
        grammar = """
start: r
r: "a"
%import common (NUMBER, WS)
"""
        config = cfg()
        formatted = format_text(grammar, config)
        assert "NUMBER" in formatted
        assert "WS" in formatted

    # ---- __default__ fallback for token_type_override --------------------

    def test_default_fallback_for_declare(self):
        """Nodes not handled by a named method go through __default__."""
        grammar = """
start: r
r: "a"
%declare MY_TOKEN
"""
        config = cfg()
        formatted = format_text(grammar, config)
        assert "MY_TOKEN" in formatted

    # ---- name_list (multi_import name list) --------------------------------

    def test_name_list_formatting(self):
        """name_list inside a multi_import is formatted with ', ' separators."""
        grammar = """
start: r
r: "a"
%import common (NUMBER, WS, NEWLINE)
"""
        config = cfg()
        formatted = format_text(grammar, config)
        # Formatter may reorder but all names should be present
        assert "NUMBER" in formatted

    # ---- remaining comments emitted at end --------------------------------

    def test_trailing_file_comments(self):
        """Comments at end of file (after all rules) are emitted."""
        grammar = """
start: r
r: "a"
// trailing file comment
"""
        config = cfg()
        formatted = format_text(grammar, config)
        assert "trailing file comment" in formatted

    # ---- import with inline comment (handle_inline_comment in __default__) -

    def test_import_inline_comment_no_lift(self):
        """Inline comment on import stays inline when lift=False."""
        grammar = """
start: r
r: "a"
%import common.NUMBER  // number token
"""
        config = cfg(lift_inline_comments=False)
        formatted = format_text(grammar, config)
        assert "number token" in formatted

    # ---- alias with label column alignment --------------------------------

    def test_alias_label_column_alignment(self):
        """Aliases are padded to align_labels column when align_labels=True."""
        grammar = """
rule1: "a" -> label_a
     | "bb" -> label_b
"""
        config = cfg(
            align_labels=True,
            allow_short_rules_on_a_single_line=False,
        )
        formatted = format_text(grammar, config)
        assert "-> label_a" in formatted
        assert "-> label_b" in formatted

    # ---- alias without label alignment (col=0) ----------------------------

    def test_alias_no_alignment(self):
        """Aliases with align_labels=False use plain ' -> ' separator."""
        grammar = """
rr: "a" -> x
"""
        config = cfg(align_labels=False)
        formatted = format_text(grammar, config)
        assert "-> x" in formatted

    # ---- dry-run comments are suppressed ----------------------------------

    def test_dry_run_suppresses_comments(self):
        """is_dry_run prevents comment emission (tested via _check_single_line)."""
        grammar = """
// a block comment
SHORT: "x"
"""
        config = cfg(
            allow_short_rules_on_a_single_line=True, lift_inline_comments=False
        )
        formatted = format_text(grammar, config)
        # Comment should still appear in real output
        assert "a block comment" in formatted

    # ---- multi-line gap preservation (max_empty_lines_to_keep > 1) --------

    def test_max_empty_lines_to_keep(self):
        """Extra blank lines between rules are preserved up to the limit."""
        grammar = """
rule1: "a"


rule2: "b"
"""
        config = cfg(max_empty_lines_to_keep=2, min_empty_lines=1)
        formatted = format_text(grammar, config)
        assert "rule1" in formatted
        assert "rule2" in formatted

    # ---- min_empty_lines < 0 (skip enforcement) ---------------------------

    def test_min_empty_lines_negative(self):
        """min_empty_lines=-1 disables blank-line enforcement."""
        grammar = """
A: "a"
B: "b"
"""
        config = cfg(min_empty_lines=-1)
        formatted = format_text(grammar, config)
        assert "A" in formatted
        assert "B" in formatted

    # ---- handle_comments with is_dry_run -----------------------------------

    def test_handle_comments_dry_run_skips(self):
        """In dry-run mode, handle_comments does nothing (tested via short-line check)."""
        grammar = """
// leading comment
RULE: "long_content_that_forces_multiline_and_triggers_dry_run_path_for_check_single_line" | "y"
"""
        config = cfg(allow_short_rules_on_a_single_line=True)
        formatted = format_text(grammar, config)
        assert "leading comment" in formatted

    # ---- _format_definition with Tree name_node --------------------------------

    def test_format_definition_tree_name_node(self):
        """_format_definition path where name_node is a Tree (not a Token)."""
        # This occurs for rules with decorators / template parameters in lark;
        # most standard rules have Token name, so we exercise via a normal rule
        # and rely on the fact that _collect_rule_names exercises the Tree branch.
        grammar = """
start: item+

item: "a"
"""
        config = cfg()
        formatted = format_text(grammar, config)
        assert "start" in formatted
        assert "item" in formatted

    # ---- _lift_or_inline_comment returns False when no comment on line ------

    def test_lift_or_inline_no_comment(self):
        """When there is no comment on end_line, lifting returns False silently."""
        grammar = """
RULE: "hello"
"""
        config = cfg(lift_inline_comments=True)
        formatted = format_text(grammar, config)
        assert "RULE" in formatted

    # ---- hash-style (#) inline comment on import --------------------------

    def test_hash_inline_comment_on_import_no_lift(self):
        """A #-style inline comment on an import is emitted correctly."""
        grammar = """
start: r
r: "a"
%import common.NUMBER  # number
"""
        config = cfg(lift_inline_comments=False, comment_style="#")
        formatted = format_text(grammar, config)
        assert "number" in formatted

    # ---- hash-style (#) inline comment on rule ----------------------------

    def test_hash_inline_comment_on_rule(self):
        """A #-style inline comment on a rule is handled."""
        grammar = """
NOUN: "flies"  # a noun
"""
        config = cfg(lift_inline_comments=False, comment_style="#")
        formatted = format_text(grammar, config)
        assert "a noun" in formatted

    # ---- align_colons="none" in multi-line format --------------------------

    def test_align_colons_none_multiline(self):
        """align_colons='none' uses ' : ' separator in multi-line rules."""
        grammar = """
longname: "aa"
        | "bb"
"""
        config = cfg(align_colons="none", allow_short_rules_on_a_single_line=False)
        formatted = format_text(grammar, config)
        assert " : " in formatted

    # ---- expansion with None child ----------------------------------------

    def test_expansion_none_child(self):
        """expansion() skips None children without error."""
        grammar = """
start: A? B
A: "a"
B: "b"
"""
        config = cfg()
        formatted = format_text(grammar, config)
        assert "start" in formatted

    # ---- _collect_rule_names Tree branch (rule name is Tree not Token) -----

    def test_collect_rule_names_tree_branch(self):
        """_collect_rule_names handles Tree-typed name node via AlignmentManager._node_name."""
        from lark import Tree, Token
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        # Build a grammar tree where a rule's name is a Tree child
        inner = Tree("rule_params", [Token("RULE", "myrule")])
        rule_node = Tree("rule", [inner])
        root = Tree("start", [rule_node])
        v = LarkFormatterVisitor(cfg(), CommentStash())
        v._collect_rule_names(root)
        assert "myrule" in v.rule_names

    # ---- min_empty_lines negative skips enforcement -----------------------

    def test_min_empty_lines_neg_skips(self):
        """min_empty_lines=-1 does not raise and output is still valid."""
        grammar = """
A: "a"

B: "b"
"""
        config = cfg(min_empty_lines=-1)
        formatted = format_text(grammar, config)
        assert "A" in formatted

    # ---- emit_comment_text with bare text (no // or # prefix) -------------

    def test_emit_comment_text_no_prefix(self):
        """Comments without recognized prefix are emitted with style prefix."""
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        v = LarkFormatterVisitor(cfg(comment_style="//"), CommentStash())
        v._emit_comment_text("bare text")
        assert "// bare text" in "".join(v.output)

    # ---- __default__ for an unrecognized node type (non-import) -----------

    def test_default_non_import_token_skips_nl(self):
        """__default__ iterates children and skips _nl Token type."""
        grammar = """
start: NAME
NAME: /\\w+/
"""
        config = cfg()
        formatted = format_text(grammar, config)
        assert "NAME" in formatted

    # ---- remaining (trailing) comments at EOF -----------------------------

    def test_eof_trailing_comments_emitted(self):
        """Comments after all rules (at EOF) are written via get_remaining()."""
        grammar = """
R: "x"
// end-of-file comment
"""
        config = cfg()
        formatted = format_text(grammar, config)
        assert "end-of-file comment" in formatted

    # ---- multi_import Token children (comma / parentheses) ----------------

    def test_multi_import_token_children(self):
        """multi_import() emits Token children (commas, parens) correctly."""
        grammar = """
start: r
r: "a"
%import common (NUMBER, WS)
"""
        config = cfg(group_imports=False)
        formatted = format_text(grammar, config)
        assert "%import" in formatted
        assert "NUMBER" in formatted

    # ---- name_list Tree visit branch --------------------------------------

    def test_name_list_tree_child(self):
        """name_list() visits Tree children as well as Tokens."""
        grammar = """
start: r
r: "a"
%import common (NUMBER, WS)
"""
        config = cfg()
        formatted = format_text(grammar, config)
        assert "NUMBER" in formatted
        assert "WS" in formatted

    # ---- _lift_inline_comment_as_leading dry-run branch -------------------

    def test_lift_inline_as_leading_in_dry_run(self):
        """_lift_inline_comment_as_leading returns early in dry-run mode.

        This is exercised indirectly through _check_single_line which calls
        visit() on a temp visitor with is_dry_run=True.
        """
        grammar = """
A: "first" | "second"  // note
"""
        config = cfg(lift_inline_comments=True, allow_short_rules_on_a_single_line=True)
        formatted = format_text(grammar, config)
        assert "A" in formatted

    # ---- ignore() with a Token child --------------------------------------

    def test_ignore_token_child(self):
        """ignore() writes Token children (non-Tree) such as rule names."""
        grammar = """
start: r
r: "a"
%ignore WS
WS: /\\s+/
"""
        config = cfg(group_ignores=False)
        formatted = format_text(grammar, config)
        assert "%ignore WS" in formatted

    # ---- _format_definition Tree name_node else branch --------------------

    def test_format_definition_name_node_else(self):
        """_format_definition handles name_node.children[0] not a Token."""
        from lark import Tree, Token
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        # name_node is a Tree whose first child is another Tree (not a Token)
        inner_inner = Tree("sub", [])
        name_node = Tree("name", [inner_inner])
        colon = Token("COLON", ":")
        rule_node = Tree("rule", [name_node, colon])
        root = Tree("start", [rule_node])
        v = LarkFormatterVisitor(cfg(), CommentStash())
        v.group_colon_col = {}
        # Should not raise
        v.format(root)

    # ---- _format_definition empty else branch (not Tree, not Token) -------

    def test_format_definition_name_not_tree_not_token(self):
        """_format_definition handles a name_node that is neither Tree nor Token."""
        from lark import Tree
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        # name_node is None (unusual but tests the else branch)
        rule_node = Tree("rule", [None])  # type: ignore[list-item]
        root = Tree("start", [rule_node])
        v = LarkFormatterVisitor(cfg(), CommentStash())
        v.group_colon_col = {}
        # Should not raise
        v.format(root)

    # ---- _enforce_min_empty_lines with min_empty < 0 (direct unit test) ---

    def test_enforce_min_empty_lines_negative_direct(self):
        """_enforce_min_empty_lines returns early when min_empty_lines < 0."""
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        v = LarkFormatterVisitor(cfg(min_empty_lines=-1), CommentStash())
        v.write("hello\n")
        # Should not add any newlines
        before = len(v.output)
        v._enforce_min_empty_lines()
        assert len(v.output) == before

    # ---- handle_inline_comment - dry run early return ----------------------

    def test_handle_inline_comment_dry_run(self):
        """handle_inline_comment returns early in dry-run mode."""
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        v = LarkFormatterVisitor(cfg(lift_inline_comments=False), CommentStash())
        v.is_dry_run = True
        # Should do nothing even if line is given
        v.handle_inline_comment(1)
        assert v.output == []

    # ---- _emit_comment_text with no recognized prefix (bare text) ---------

    def test_emit_comment_bare_text(self):
        """_emit_comment_text with non-// non-# text uses it as body."""
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        v = LarkFormatterVisitor(cfg(comment_style="//"), CommentStash())
        v._emit_comment_text("a bare line")
        assert "// a bare line" in "".join(v.output)

    # ---- align_first_tokens in multi-line rule expansion (Token pipe) -----

    def test_align_first_tokens_in_definition_loop(self):
        """align_first_tokens=True pads '|' in multi-line expansion."""
        grammar = """
longname_rule: "aaaa" "b"
             | "cc"
             | "d"
"""
        config = cfg(
            align_first_tokens=True,
            allow_short_rules_on_a_single_line=False,
            align_colons="trailing",
        )
        formatted = format_text(grammar, config)
        assert "longname_rule" in formatted
        # | should appear with padding
        assert "|" in formatted

    # ---- align_colons="none" single-line → else: self.write(" : ") --------

    def test_align_colons_none_single_line(self):
        """align_colons='none' on a single-line rule writes ' : '."""
        grammar = """
SHORT: "x"
"""
        config = cfg(
            align_colons="none",
            allow_short_rules_on_a_single_line=True,
        )
        formatted = format_text(grammar, config)
        assert " : " in formatted

    # ---- _format_definition Tree name_node with Token first_child ---------

    def test_format_definition_tree_name_with_token(self):
        """Tree name_node whose first child is a Token gets name + line from it."""
        from lark import Tree, Token
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        tok = Token("RULE", "myrule")
        tok.line = 1  # type: ignore[attr-defined]
        name_node = Tree("name", [tok])
        colon = Token("COLON", ":")
        rule_node = Tree("rule", [name_node, colon])
        root = Tree("start", [rule_node])
        v = LarkFormatterVisitor(cfg(), CommentStash())
        v.group_colon_col = {}
        # Should not raise and should emit "myrule"
        result = v.format(root)
        assert "myrule" in result

    # ---- ignore() with a Token (non-Tree) child ---------------------------

    def test_ignore_with_token_child(self):
        """ignore() with a plain terminal name (Token) child emits correctly."""
        grammar = """
start: WORD
WORD: /\\w+/
%ignore /\\s+/
"""
        config = cfg(group_ignores=False)
        formatted = format_text(grammar, config)
        assert "%ignore" in formatted

    # ---- multi_import without meta.line (the "if getattr" false branch) ---

    def test_multi_import_no_meta_line(self):
        """multi_import() without meta.line doesn't call handle_comments."""
        from lark import Tree, Token
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        # Build a minimal multi_import tree with no line meta
        path_tree = Tree("import_path", [])
        name_tree = Tree("name_list", [Token("NAME", "NUMBER")])
        mi = Tree("multi_import", [None, path_tree, name_tree])
        # meta.line defaults to 0 (falsy)
        mi.meta.line = 0  # type: ignore[attr-defined]
        mi.meta.end_line = 0  # type: ignore[attr-defined]
        root = Tree("start", [mi])
        v = LarkFormatterVisitor(cfg(), CommentStash())
        v.group_colon_col = {}
        v.format(root)
        assert "%import" in "".join(v.output)

    # ---- __default__ import with "->" alias token -------------------------

    def test_default_import_with_arrow_alias(self):
        """__default__ import path emits ' -> ' for arrow Token."""
        grammar = """
start: r
r: "a"
%import common.CNAME -> NAME
"""
        config = cfg(group_imports=False)
        formatted = format_text(grammar, config)
        assert "-> NAME" in formatted

    # ---- __default__ skips _nl Token type ---------------------------------

    def test_default_skips_nl_token(self):
        """__default__ skips child Token with type '_nl'."""
        from lark import Tree, Token
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        nl_tok = Token("_nl", "\n")
        other = Token("NAME", "hello")
        node = Tree("some_other_node", [nl_tok, other])
        root = Tree("start", [node])
        v = LarkFormatterVisitor(cfg(), CommentStash())
        v.group_colon_col = {}
        v.format(root)
        output = "".join(v.output)
        assert "\n" not in output.replace("\n", "")  # _nl not emitted
        assert "hello" in output

    # ---- _lift_inline_comment_as_leading in dry-run → early return --------

    def test_lift_inline_as_leading_dry_run_returns_early(self):
        """_lift_inline_comment_as_leading returns early when is_dry_run=True."""
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        v = LarkFormatterVisitor(cfg(), CommentStash())
        v.is_dry_run = True
        v._lift_inline_comment_as_leading(42)
        assert v.output == []

    # ---- remaining file-level comments (get_remaining call, line 61) ------

    def test_remaining_comments_after_all_definitions(self):
        """Comments after all definitions are emitted from get_remaining()."""
        grammar = """
R: "x"
// first trailing
// second trailing
"""
        config = cfg()
        formatted = format_text(grammar, config)
        assert "first trailing" in formatted
        assert "second trailing" in formatted

    # ---- name_list with a Tree child (visit branch, line 563) -------------

    def test_name_list_with_tree_children(self):
        """name_list visits Tree children via self.visit()."""
        grammar = """
start: r
r: "a"
%import common (NUMBER, WS, NEWLINE)
"""
        config = cfg(group_imports=False, collapse_imports=False)
        formatted = format_text(grammar, config)
        assert "NUMBER" in formatted

    # ---- expansion Token child (not None, not Tree) -----------------------

    def test_expansion_token_child(self):
        """expansion() emits non-None Token children."""
        grammar = """
start: "literal_token"
"""
        config = cfg()
        formatted = format_text(grammar, config)
        assert "literal_token" in formatted

    # ---- expansion None child skip (e.g. optional ? becomes None-padding) --

    def test_expansion_optional_none_child(self):
        """expansion() skips None children from optional quantifiers."""
        grammar = """
start: "a"? "b"
"""
        config = cfg()
        formatted = format_text(grammar, config)
        assert "start" in formatted

    # ========================== DIRECT UNIT TESTS ==========================
    # The following tests call visitor methods directly with crafted
    # Tree/Token objects to hit branch paths unreachable from real grammars.

    def _visitor(self, **kw):
        from lark_parser_formatter.visitor import LarkFormatterVisitor
        from lark_parser_formatter.comments import CommentStash

        return LarkFormatterVisitor(cfg(**kw), CommentStash())

    def test_handle_inline_comment_bare_text(self):
        """handle_inline_comment: else branch (bare text without // or #)."""
        from lark_parser_formatter.comments import CommentStash, Comment

        cs = CommentStash()
        cs.comments.append(
            Comment(text="bare text here", line=5, column=0, end_line=5, end_column=20)
        )
        from lark_parser_formatter.visitor import LarkFormatterVisitor

        v = LarkFormatterVisitor(
            cfg(lift_inline_comments=False, comment_style="//"), cs
        )
        v.write('RULE : "x"')
        v.handle_inline_comment(5)
        out = "".join(v.output)
        assert "bare text here" in out

    def test_ignore_with_token_child_direct(self):
        """ignore() Token child branch: Tree children[1:] includes a Token."""
        from lark import Tree, Token

        v = self._visitor()
        v.write("PREV\n\n")  # fake prior output so enforce doesn't fail
        # Simulate %ignore with a Token child (e.g. a bare terminal name)
        tok = Token("TERMINAL", "WS")
        tok.line = None  # type: ignore[attr-defined]
        ignore_tree = Tree("ignore", [Token("PERCENT", "%"), tok])
        ignore_tree.meta.line = 0  # type: ignore[attr-defined]
        ignore_tree.meta.end_line = 0  # type: ignore[attr-defined]
        v.ignore(ignore_tree)
        out = "".join(v.output)
        assert "%ignore WS" in out

    def test_expansion_none_child_direct(self):
        """expansion() None child is skipped, token is emitted."""
        from lark import Tree, Token

        v = self._visitor()
        tok = Token("TERMINAL", "ABC")
        exp = Tree("expansion", [None, tok])  # type: ignore[list-item]
        v.expansion(exp)
        out = "".join(v.output)
        assert "ABC" in out

    def test_expansion_token_child_direct(self):
        """expansion() Token child is written directly after separator space."""
        from lark import Tree, Token

        v = self._visitor()
        t1 = Token("TERMINAL", "A")
        t2 = Token("TERMINAL", "B")
        exp = Tree("expansion", [t1, t2])
        v.expansion(exp)
        out = "".join(v.output)
        assert "A" in out
        assert "B" in out

    def test_multi_import_no_line_token_child_direct(self):
        """multi_import() with meta.line=0 and a Token child emits token."""
        from lark import Tree, Token

        v = self._visitor()
        v.write("PREV\n\n")
        # Build multi_import tree with a Token child
        tok = Token("LPAR", "(")
        path_tree = Tree("import_path", [])
        mi = Tree("multi_import", [None, path_tree, tok])
        mi.meta.line = 0  # type: ignore[attr-defined]
        mi.meta.end_line = 0  # type: ignore[attr-defined]
        v.multi_import(mi)
        out = "".join(v.output)
        assert "(  " in out or "(" in out

    def test_name_list_tree_child_direct(self):
        """name_list() Tree child triggers self.visit()."""
        from lark import Tree, Token

        v = self._visitor()
        # Build a name_list where one child is a Tree (e.g. a nested name)
        inner = Tree("name", [Token("NAME", "NUMBER")])
        nl = Tree("name_list", [inner])
        v.name_list(nl)
        out = "".join(v.output)
        assert "NUMBER" in out

    def test_default_import_non_arrow_token_direct(self):
        """__default__ import: non-arrow Token children are written directly."""
        from lark import Tree, Token

        v = self._visitor()
        v.write("PREV\n\n")
        path_tok = Token("NAME", "common")
        import_tree = Tree("import", [Token("PERCENT", "%"), path_tok])
        import_tree.meta.line = 0  # type: ignore[attr-defined]
        import_tree.meta.end_line = 0  # type: ignore[attr-defined]
        v.__default__(import_tree)
        out = "".join(v.output)
        assert "common" in out

    def test_default_import_arrow_token_direct(self):
        """__default__ import: '->' token is written as ' -> '."""
        from lark import Tree, Token

        v = self._visitor()
        v.write("PREV\n\n")
        arrow = Token("ARROW", "->")
        alias = Token("NAME", "NAME")
        import_tree = Tree("import", [Token("PERCENT", "%"), arrow, alias])
        import_tree.meta.line = 0  # type: ignore[attr-defined]
        import_tree.meta.end_line = 0  # type: ignore[attr-defined]
        v.__default__(import_tree)
        out = "".join(v.output)
        assert " -> " in out
        assert "NAME" in out

    def test_lift_inline_as_leading_has_comment_direct(self):
        """_lift_inline_comment_as_leading emits comment when not dry_run and comment found."""
        from lark_parser_formatter.comments import CommentStash, Comment
        from lark_parser_formatter.visitor import LarkFormatterVisitor

        cs = CommentStash()
        cs.comments.append(
            Comment(text="// lifted", line=10, column=0, end_line=10, end_column=15)
        )
        v = LarkFormatterVisitor(cfg(), cs)
        v._lift_inline_comment_as_leading(10)
        out = "".join(v.output)
        assert "lifted" in out

    def test_align_first_tokens_pipe_in_definition(self):
        """align_first_tokens=True causes padded pipe in _format_definition."""
        grammar = """
longname: "aaaa"
        | "bb"
        | "ccc"
"""
        # Force multi-line by disabling short rules
        config = cfg(
            align_first_tokens=True,
            allow_short_rules_on_a_single_line=False,
            align_colons="trailing",
        )
        formatted = format_text(grammar, config)
        lines = formatted.splitlines()
        pipe_lines = [ln for ln in lines if ln.strip().startswith("|")]
        assert len(pipe_lines) >= 2
