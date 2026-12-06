# Contributing to xontrib-brexp

Thank you for your interest in contributing. This guide explains how to ask questions, report bugs, propose changes, and submit pull requests.

## Ways to contribute

- Report a bug
- Suggest a feature or improvement
- Improve documentation
- Fix an issue labeled `good first issue` or `help wanted`

## Questions and proposals

- **Questions:** Use GitHub Discussions. Please reserve the issue tracker for bugs and feature requests.
- **Features and large changes:** Open an issue first describing the problem you want to solve, who it affects, and your proposed approach. Discuss ideas before writing code—it is completely fine to change your mind or decide not to do the work.

## Reporting bugs

1. Search [existing issues](https://github.com/Alex-V69/xontrib-brexp/issues) to check whether the bug has already been reported.
2. If not, open a new issue using the bug report template.
3. Include your `xonsh` and `brexp` versions, operating system, steps to reproduce, expected behavior (if applicable), and actual behavior.

## Development setup and checks

**Requirements:** Python >= 3.11, `xonsh`, `pre-commit`, `pytest`, and `ruff`.

In your fork, install the `pre-commit` hooks and verify that the test suite runs:

```bash
pre-commit install
xpython -m pytest
```

## Making changes

Fork the repository and branch from dev: `git checkout -b <type>/<short-description>`
where <type> is one of feat (or feature), bugfix, or hotfix.

Keep changes focused and touch only the files needed for the task.

Favor simple, readable solutions over clever complexity.

Add docstrings and comments where the logic is not immediately obvious.

Add or update tests for your changes, and update documentation when behavior changes.

## Before opening a pull request, run:

Formatting: `ruff format`

Linting: `ruff check`

Tests: `xpython -m pytest`

## Opening a pull request

Target the dev branch.

Keep each pull request focused on a single logical change.

Describe what changed and why, and link the related issue (for example, Closes #123).

## Review process

I aim to review pull requests within a week. Reviews are a space for discussion and refinement, and addressing requested changes is required before a PR can be merged.

Please do not expect a merge if I am not confident the change fits the project. Plenty of people are smarter than I am — and there is a good chance you are one of them — however, I want to stay in control of how the project evolves.
