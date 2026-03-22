# AGENTS.md - Lark Parser Formatter

## Project Overview

**Lark Parser Formatter** is a code formatter for Lark grammar files. It is a command-line tool that can be used to format Lark grammar files in-place or to check for formatting issues.

## Development Conventions

* Use `uv` for python version management, package management and running
  commands.
* Do not modify manually dependecies not `[dependency-groups]` from
  `pyproject.toml`.
* Do not modify the `tests/grammars` directory unless explicitly asked to do so.
