# Lark Parser Formatter

**Code formatter for Lark grammar files.**

[![Community-Project][dynova-banner-community]][dynova-homepage]

![PyPI - Supported versions][pypi:badge:python]
![PyPI - License][pypi:badge:license]

A robust, CST-based code formatter for [Lark](https://github.com/lark-parser/lark) grammar files (`.lark`), designed to bring structural parity and clean visual layouts to your parser definitions.

## ✨ Features

- **CST-First Strategy**: Uses Lark's Concrete Syntax Tree (`keep_all_tokens=True`) to re-emit grammars without losing structural punctuation (`|`, `:`, `()`).
- **Comment Retention**: Identifies and heuristically re-attaches inline, trailing, and leading comments to grammar rules using lexer callbacks.
- **Colon Alignment**: Automatically calculates and applies padding for rule colons (`:`) up to the maximum rule identifier length to keep expansions perfectly aligned.
- **Syntactic Equivalence**: Formatted output is fully compatible with Lark. Parsing the formatted output yields the exact same logical AST as the original unformatted design.
- **Idempotency**: Formatting a file multiple times will cause no continuous drift in layout or newlines.

## 📦 Installation

Using `uv` (recommended) or `pip`:

```bash
uv pip install lark-parser-formatter
```

## 💻 CLI Usage

The package exposes the `lark-format` command-line utility.

### 📝 Basic Formatting

By default, the formatted result is printed to standard output:

```bash
lark-format path/to/grammar.lark
```

### ✏️ Modifying Files In-place

To overwrite the file directly:

```bash
lark-format -i path/to/grammar.lark
lark-format --inplace path/to/grammar.lark
```

### ✅ Checking for CI Pipelines

Return an exit code of `1` if the file does not match the chosen formatting standard:

```bash
lark-format --check path/to/grammar.lark
```

### 🔍 Viewing Diffs

View a unified diff of the required changes:

```bash
lark-format --diff path/to/grammar.lark
```

### ⚙️ Configuration

`lark-format` can be customized using a TOML configuration file. The CLI resolves configuration applying the following order of precedence:

1. **Explicit Config File:** Passed via the `--config` flag (`lark-format --config my-config.toml ...`).
2. **Local Config File:** A file named `.lark-formatter.toml` located in the current working directory.
3. **Project Config File:** The `[tool.lark.format]` table inside your project's `pyproject.toml` file.

#### Supported Options

All options below can be set in any of the three supported TOML sources.

---

##### Whitespace & Tabs

| Option | Type | Default | Description |
|---|---|---|---|
| `indent_width` | `int` | `4` | Number of spaces per indentation level (when `use_tab` is `false`). |
| `use_tab` | `bool` | `false` | Use hard tab characters (`\t`) instead of spaces. |
| `tab_width` | `int` | `4` | Number of spaces a tab represents. Only relevant when `use_tab` is `true`. |
| `max_empty_lines_to_keep` | `int` | `1` | Maximum consecutive blank lines preserved between rules. Extra lines are collapsed. |
| `min_empty_lines` | `int` | `1` | Minimum blank lines guaranteed between rule definitions. Missing lines are inserted. |

---

##### Alignment & Grouping

| Option | Type | Default | Description |
|---|---|---|---|
| `align_colons` | `string` | `"trailing"` | How to position the `:` between a rule name and its body. One of `"none"`, `"trailing"`, or `"hanging"` (see below). |
| `grouped_alignments` | `bool` | `true` | Calculate colon alignment globally across all rules. When `false`, each rule aligns independently. |
| `align_labels` | `bool` | `true` | Vertically align `-> alias` labels across the alternatives of a rule. |
| `align_first_tokens` | `bool` | `false` | Align the first token after each `\|` to the same column as the first token on the opening line, producing a visual grid. |
| `align_trailing_comments` | `bool` | `false` | Pad trailing inline comments so they start at the same column across consecutive lines. |
| `single_line_overrules_hanging_colon` | `bool` | `true` | Keep a rule on one line even when `align_colons = "hanging"`, if the rule fits within the column limit. |

**`align_colons` values:**

- `"none"` — colon placed directly after the rule name with no padding (`rule: ...`).
- `"trailing"` *(default)* — all colons are right-padded to align vertically (`rule   : ...`).
- `"hanging"` — colon placed immediately after the name; continuation lines are indented.

---

##### Breaking & Wrapping

| Option | Type | Default | Description |
|---|---|---|---|
| `column_limit` | `int` | `100` | Soft column limit. Rules whose content exceeds roughly two-thirds of this value are expanded to multiple lines. |
| `allow_short_rules_on_a_single_line` | `bool` | `true` | Collapse simple rules onto one line (e.g. `rule : "A" \| "B"`) when they fit within the column limit. |
| `allow_short_blocks_on_a_single_line` | `bool` | `true` | Collapse inline grouping blocks `( ... )` to one line when they fit within the column limit. |

---

##### Comments

| Option | Type | Default | Description |
|---|---|---|---|
| `comment_style` | `string` | `"//"` | Output style for formatted comments: `"//"` (C-style) or `"#"` (Python-style). Both styles are always accepted on input. |

---

#### Example `.lark-formatter.toml`

```toml
align_colons      = "trailing"
indent_width      = 4
use_tab           = false
column_limit      = 100
comment_style     = "//"
align_labels      = true
align_first_tokens = false
allow_short_rules_on_a_single_line  = true
allow_short_blocks_on_a_single_line = true
min_empty_lines          = 1
max_empty_lines_to_keep  = 1
```

#### Example `pyproject.toml`

```toml
[tool.lark.format]
align_colons      = "trailing"
indent_width      = 4
use_tab           = false
column_limit      = 100
comment_style     = "//"
align_labels      = true
allow_short_rules_on_a_single_line  = true
allow_short_blocks_on_a_single_line = true
```

## 🛠️ Programmatic API

You can also use the formatter programmatically within your Python scripts:

```python
from lark_parser_formatter import format_text, FormatterConfig

grammar = """
// My Grammar
start: "a" | "b"
     | "c"
TERMINAL: "A".."Z"
%ignore " "
"""

config = FormatterConfig(
    align_colons="trailing",
    indent_width=4
)

formatted_grammar = format_text(grammar, config=config)
print(formatted_grammar)
```

## 🚀 Development

This project uses `uv` for dependency and environment management.

1. Clone the repository
2. Sync the dependencies:

   ```bash
   uv sync
   ```

3. Run the test suite (validates semantic idempotency and structural equivalence):

   ```bash
   uv run pytest
   ```

## 📄 License

This project is licensed under the Apache 2.0 License - see the [LICENSE.txt](LICENSE.txt) file for details.

[dynova-homepage]: https://dynova.io
[dynova-banner-community]: https://gitlab.com/softbutterfly/open-source/open-source-office/-/raw/master/assets/dynova/dynova-open-source--banner--community-project.png
[pypi:badge:python]: https://img.shields.io/badge/python-3.10+-blue.svg
[pypi:badge:license]: https://img.shields.io/badge/license-Apache%202.0-blue.svg
