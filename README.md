# 📖 lark-parser-formatter

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)

A robust, CST-based code formatter for [Lark](https://github.com/lark-parser/lark) grammar files (`.lark`), designed to bring structural parity and clean visual layouts to your parser definitions (similar to tools like `Antlr4Formatter`).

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
