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

| Option         | Type     | Default      | Description                                                                                               |
|----------------|----------|--------------|-----------------------------------------------------------------------------------------------------------|
| `align_colons` | `string` | `"trailing"` | Either `"trailing"` or `"hanging"` to specify how colons are spaced and aligned across grammar rules.     |
| `indent_width` | `int`    | `4`          | The number of spaces to use for multi-line block and pipe (`\|`) indentation.                             |
| `comment_style`| `string` | `"//"`       | Preferred style for emitted comments. Allowed properties: `"//"` (C-like) or `"#"` (Python-like).         |

#### Example using `.lark-formatter.toml`

```toml
align_colons = "trailing"
indent_width = 4
comment_style = "//"
```

#### Example using `pyproject.toml`

```toml
[tool.lark.format]
align_colons = "trailing"
indent_width = 4
comment_style = "//"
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
