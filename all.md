# Source Code: codeForLLM

### `README.md`

```md
# codeForLLM

`codeForLLM` is a small command-line tool that converts a source-code directory into a single Markdown file that can be given to an LLM.

The main idea is simple:

```text
Source code directory
        │
        ▼
   codeForLLM
        │
        ├── respects .gitignore
        ├── skips binary files
        ├── scans source files
        ├── redacts secrets
        │
        ▼
    codebase.md
```

The resulting Markdown file contains the source tree as Markdown code blocks, making it convenient to provide an entire codebase as context to an AI assistant.

## Installation

If the project is hosted on GitHub, it can be installed directly with pip:

```bash
python3 -m pip install "git+https://github.com/Mahfa/codeForLLM.git"
```

After installation, the `codeForLLM` command is available from the terminal.

## Basic Usage

Run the tool against a project directory:

```bash
codeForLLM ./my-project
```

By default, this creates:

```text
codebase.md
```

You can specify the output file:

```bash
codeForLLM ./my-project -o all.md
```

For example:

```text
my-project/
├── README.md
├── setup.py
├── requirements.txt
├── src/
│   ├── main.py
│   └── utils.py
└── .gitignore
```

Running:

```bash
codeForLLM ./my-project -o all.md
```

produces a Markdown document containing sections similar to:

````markdown
# Source Code: my-project

### `setup.py`

```py
from setuptools import setup

...
```

### `src/main.py`

```py
def main():
    ...
```
````

## Why Use It?

When asking an LLM to understand an existing project, it is often useful to provide the source code as one document.

Instead of manually copying files one by one, `codeForLLM` collects the project into a single Markdown file.

This is useful for:

- Code reviews
- Debugging
- Architecture discussions
- Refactoring
- Documentation generation
- Understanding an unfamiliar project
- Asking an LLM to explain an entire codebase
- Feeding source code into AI coding tools

## `.gitignore` Support

`codeForLLM` respects `.gitignore` files.

The root `.gitignore` is loaded, and nested `.gitignore` files are also recognized while walking through the project.

The `.git` directory is always ignored.

This means files and directories that are intentionally excluded from the repository are not automatically included in the generated Markdown.

For example, if your project contains:

```gitignore
node_modules/
build/
dist/
.env
*.log
```

those paths will be excluded when they match the active ignore rules.

## Secret Redaction

One of the most important features of `codeForLLM` is automatic secret redaction.

Source code frequently contains credentials such as:

```python
password="<REDACTED_PASSWORD>"
api_key="<REDACTED_API_KEY>"
client_secret="<REDACTED_SECRET>"
```

Sending these values to an LLM can unintentionally expose credentials.

Before writing source code into the generated Markdown file, `codeForLLM` scans the content and replaces recognized sensitive values with descriptive placeholders.

For example:

```python
database_password = "<REDACTED_PASSWORD>"
api_key="<REDACTED_API_KEY>"
```

becomes:

```python
database_password = "<REDACTED_PASSWORD>"
api_key="<REDACTED_API_KEY>"
```

The purpose of using descriptive placeholders instead of a generic string such as `THIS_IS_A_SECRET_I_REMOVE_IT` is to preserve useful context for the LLM.

For example:

```python
database_password = "<REDACTED_PASSWORD>"
```

tells the LLM both:

1. There is a value here.
2. The value is a password.

This allows the LLM to understand the structure of the application without receiving the actual credential.

### Types of Sensitive Information

The sanitizer recognizes several common categories, including:

- Passwords
- API keys
- Secrets
- Access tokens
- Authentication tokens
- Bearer tokens
- Authorization values
- Refresh tokens
- Session tokens
- Private keys
- Signing keys
- Encryption keys
- Credentials
- Database connection credentials
- JWTs
- AWS access keys
- Google API keys
- GitHub tokens
- Slack tokens
- Credentials embedded in URLs

Private-key blocks such as:

```text
<REDACTED_PRIVATE_KEY>
```

are replaced with:

```text
<REDACTED_PRIVATE_KEY>
```

### Examples

This:

```yaml
database:
  username: "admin"
  password: "<REDACTED_PASSWORD>"
```

becomes:

```yaml
database:
  username: "admin"
  password: "<REDACTED_PASSWORD>"
```

And:

```http
Authorization: Bearer <REDACTED_BEARER_TOKEN>
```

becomes:

```http
Authorization: Bearer <REDACTED_BEARER_TOKEN>
```

## Original Files Are Not Modified

Secret redaction happens only while generating the Markdown document.

The original source files are **not changed**.

For example:

```text
project/
├── config.py       ← unchanged
├── main.py         ← unchanged
└── ...
```

Only the generated file contains the redacted versions:

```text
all.md              ← secrets removed
```

This is important because `codeForLLM` is intended to create a safe representation of your source code for sharing with an LLM.

## Disable Secret Redaction

Secret redaction is enabled by default.

If you explicitly want the original source content in the generated Markdown, use:

```bash
codeForLLM ./my-project -o all.md --no-redact
```

### Warning

Using `--no-redact` can put passwords, API keys, tokens, private keys, and other credentials into the generated Markdown file.

Only use it when you understand the security implications.

## Command-Line Options

### Directory

The first argument is the source directory:

```bash
codeForLLM ./my-project
```

### Output

Use `-o` or `--output` to select the Markdown output file:

```bash
codeForLLM ./my-project -o all.md
```

The default output file is:

```text
codebase.md
```

### Disable Redaction

Use:

```bash
--no-redact
```

to disable secret sanitization:

```bash
codeForLLM ./my-project --no-redact
```

## How It Works

The tool performs the following steps:

1. Resolves the source directory.
2. Loads the root `.gitignore`.
3. Always ignores the `.git` directory.
4. Walks through the source tree.
5. Loads nested `.gitignore` files when encountered.
6. Removes ignored directories from traversal.
7. Skips ignored files.
8. Skips hidden files such as `.gitignore` and `.DS_Store`.
9. Reads text source files as UTF-8.
10. Detects and redacts recognized secrets.
11. Determines the file's extension.
12. Writes the file into the Markdown document as a fenced code block.
13. Skips files that cannot be decoded as UTF-8, which generally avoids including binary files.

## Output Format

Each source file becomes a Markdown section:

````markdown
### `path/to/file.py`

```py
# source code
```
````

The generated document starts with:

```markdown
# Source Code: project-name
```

This makes the resulting file easy for both humans and LLMs to navigate.

## Security Considerations

Secret redaction is designed to reduce accidental credential exposure, but it should **not** be considered a perfect security boundary.

No pattern-based scanner can guarantee detection of every possible secret.

For example, a secret may be:

- Stored under an unusual variable name
- Split across multiple values
- Encoded or encrypted
- Constructed dynamically
- Stored in an unusual file format
- Embedded in data that looks like normal application data

Therefore, you should still review the generated Markdown before sharing it with an external service or LLM.

A good workflow is:

```text
Source repository
       │
       ▼
   codeForLLM
       │
       ▼
   all.md
       │
       ▼
 Review generated file
       │
       ▼
 Send to LLM
```

## Example Workflow

Install:

```bash
python3 -m pip install "git+https://github.com/Mahfa/codeForLLM.git"
```

Generate the Markdown:

```bash
codeForLLM ./my-project -o all.md
```

Inspect it:

```bash
less all.md
```

Then provide `all.md` to your preferred LLM or AI coding workflow.

## Requirements

The package requires Python 3 and uses `pathspec` for `.gitignore` matching.

The package is installed from the Git repository with pip, so pip will install the declared Python dependency automatically.

## Project Structure

The project currently has a small structure:

```text
codeForLLM/
├── codeForLLM/
│   ├── __init__.py
│   └── main.py
├── setup.py
└── ...
```

The command-line entry point is:

```text
codeForLLM = codeForLLM.main:main
```

## Philosophy

The goal of `codeForLLM` is not to replace source-control tools, code search systems, or dedicated AI coding environments.

It is a simple bridge between a source-code directory and an LLM.

The desired workflow is:

```text
Your repository
      │
      │  codeForLLM
      ▼
One readable Markdown file
      │
      │  review / share
      ▼
LLM
```

The generated document keeps the original file paths and programming-language information while removing many common forms of sensitive information.
```

### `all.md`

```md
# Source Code: codeForLLM

### `README.md`

```md
# codeForLLM

`codeForLLM` is a small command-line tool that converts a source-code directory into a single Markdown file that can be given to an LLM.

The main idea is simple:

```text
Source code directory
        │
        ▼
   codeForLLM
        │
        ├── respects .gitignore
        ├── skips binary files
        ├── scans source files
        ├── redacts secrets
        │
        ▼
    codebase.md
```

The resulting Markdown file contains the source tree as Markdown code blocks, making it convenient to provide an entire codebase as context to an AI assistant.

## Installation

If the project is hosted on GitHub, it can be installed directly with pip:

```bash
python3 -m pip install "git+https://github.com/Mahfa/codeForLLM.git"
```

After installation, the `codeForLLM` command is available from the terminal.

## Basic Usage

Run the tool against a project directory:

```bash
codeForLLM ./my-project
```

By default, this creates:

```text
codebase.md
```

You can specify the output file:

```bash
codeForLLM ./my-project -o all.md
```

For example:

```text
my-project/
├── README.md
├── setup.py
├── requirements.txt
├── src/
│   ├── main.py
│   └── utils.py
└── .gitignore
```

Running:

```bash
codeForLLM ./my-project -o all.md
```

produces a Markdown document containing sections similar to:

````markdown
# Source Code: my-project

### `setup.py`

```py
from setuptools import setup

...
```

### `src/main.py`

```py
def main():
    ...
```
````

## Why Use It?

When asking an LLM to understand an existing project, it is often useful to provide the source code as one document.

Instead of manually copying files one by one, `codeForLLM` collects the project into a single Markdown file.

This is useful for:

- Code reviews
- Debugging
- Architecture discussions
- Refactoring
- Documentation generation
- Understanding an unfamiliar project
- Asking an LLM to explain an entire codebase
- Feeding source code into AI coding tools

## `.gitignore` Support

`codeForLLM` respects `.gitignore` files.

The root `.gitignore` is loaded, and nested `.gitignore` files are also recognized while walking through the project.

The `.git` directory is always ignored.

This means files and directories that are intentionally excluded from the repository are not automatically included in the generated Markdown.

For example, if your project contains:

```gitignore
node_modules/
build/
dist/
.env
*.log
```

those paths will be excluded when they match the active ignore rules.

## Secret Redaction

One of the most important features of `codeForLLM` is automatic secret redaction.

Source code frequently contains credentials such as:

```python
password="<REDACTED_PASSWORD>"
api_key="<REDACTED_API_KEY>"
client_secret="<REDACTED_SECRET>"
```

Sending these values to an LLM can unintentionally expose credentials.

Before writing source code into the generated Markdown file, `codeForLLM` scans the content and replaces recognized sensitive values with descriptive placeholders.

For example:

```python
database_password = "<REDACTED_PASSWORD>"
api_key="<REDACTED_API_KEY>"
```

becomes:

```python
database_password = "<REDACTED_PASSWORD>"
api_key="<REDACTED_API_KEY>"
```

The purpose of using descriptive placeholders instead of a generic string such as `THIS_IS_A_SECRET_I_REMOVE_IT` is to preserve useful context for the LLM.

For example:

```python
database_password = "<REDACTED_PASSWORD>"
```

tells the LLM both:

1. There is a value here.
2. The value is a password.

This allows the LLM to understand the structure of the application without receiving the actual credential.

### Types of Sensitive Information

The sanitizer recognizes several common categories, including:

- Passwords
- API keys
- Secrets
- Access tokens
- Authentication tokens
- Bearer tokens
- Authorization values
- Refresh tokens
- Session tokens
- Private keys
- Signing keys
- Encryption keys
- Credentials
- Database connection credentials
- JWTs
- AWS access keys
- Google API keys
- GitHub tokens
- Slack tokens
- Credentials embedded in URLs

Private-key blocks such as:

```text
<REDACTED_PRIVATE_KEY>
```

are replaced with:

```text
<REDACTED_PRIVATE_KEY>
```

### Examples

This:

```yaml
database:
  username: "admin"
  password: "<REDACTED_PASSWORD>"
```

becomes:

```yaml
database:
  username: "admin"
  password: "<REDACTED_PASSWORD>"
```

And:

```http
Authorization: Bearer <REDACTED_BEARER_TOKEN>
```

becomes:

```http
Authorization: Bearer <REDACTED_BEARER_TOKEN>
```

## Original Files Are Not Modified

Secret redaction happens only while generating the Markdown document.

The original source files are **not changed**.

For example:

```text
project/
├── config.py       ← unchanged
├── main.py         ← unchanged
└── ...
```

Only the generated file contains the redacted versions:

```text
all.md              ← secrets removed
```

This is important because `codeForLLM` is intended to create a safe representation of your source code for sharing with an LLM.

## Disable Secret Redaction

Secret redaction is enabled by default.

If you explicitly want the original source content in the generated Markdown, use:

```bash
codeForLLM ./my-project -o all.md --no-redact
```

### Warning

Using `--no-redact` can put passwords, API keys, tokens, private keys, and other credentials into the generated Markdown file.

Only use it when you understand the security implications.

## Command-Line Options

### Directory

The first argument is the source directory:

```bash
codeForLLM ./my-project
```

### Output

Use `-o` or `--output` to select the Markdown output file:

```bash
codeForLLM ./my-project -o all.md
```

The default output file is:

```text
codebase.md
```

### Disable Redaction

Use:

```bash
--no-redact
```

to disable secret sanitization:

```bash
codeForLLM ./my-project --no-redact
```

## How It Works

The tool performs the following steps:

1. Resolves the source directory.
2. Loads the root `.gitignore`.
3. Always ignores the `.git` directory.
4. Walks through the source tree.
5. Loads nested `.gitignore` files when encountered.
6. Removes ignored directories from traversal.
7. Skips ignored files.
8. Skips hidden files such as `.gitignore` and `.DS_Store`.
9. Reads text source files as UTF-8.
10. Detects and redacts recognized secrets.
11. Determines the file's extension.
12. Writes the file into the Markdown document as a fenced code block.
13. Skips files that cannot be decoded as UTF-8, which generally avoids including binary files.

## Output Format

Each source file becomes a Markdown section:

````markdown
### `path/to/file.py`

```py
# source code
```
````

The generated document starts with:

```markdown
# Source Code: project-name
```

This makes the resulting file easy for both humans and LLMs to navigate.

## Security Considerations

Secret redaction is designed to reduce accidental credential exposure, but it should **not** be considered a perfect security boundary.

No pattern-based scanner can guarantee detection of every possible secret.

For example, a secret may be:

- Stored under an unusual variable name
- Split across multiple values
- Encoded or encrypted
- Constructed dynamically
- Stored in an unusual file format
- Embedded in data that looks like normal application data

Therefore, you should still review the generated Markdown before sharing it with an external service or LLM.

A good workflow is:

```text
Source repository
       │
       ▼
   codeForLLM
       │
       ▼
   all.md
       │
       ▼
 Review generated file
       │
       ▼
 Send to LLM
```

## Example Workflow

Install:

```bash
python3 -m pip install "git+https://github.com/Mahfa/codeForLLM.git"
```

Generate the Markdown:

```bash
codeForLLM ./my-project -o all.md
```

Inspect it:

```bash
less all.md
```

Then provide `all.md` to your preferred LLM or AI coding workflow.

## Requirements

The package requires Python 3 and uses `pathspec` for `.gitignore` matching.

The package is installed from the Git repository with pip, so pip will install the declared Python dependency automatically.

## Project Structure

The project currently has a small structure:

```text
codeForLLM/
├── codeForLLM/
│   ├── __init__.py
│   └── main.py
├── setup.py
└── ...
```

The command-line entry point is:

```text
codeForLLM = codeForLLM.main:main
```

## Philosophy

The goal of `codeForLLM` is not to replace source-control tools, code search systems, or dedicated AI coding environments.

It is a simple bridge between a source-code directory and an LLM.

The desired workflow is:

```text
Your repository
      │
      │  codeForLLM
      ▼
One readable Markdown file
      │
      │  review / share
      ▼
LLM
```

The generated document keeps the original file paths and programming-language information while removing many common forms of sensitive information.
```

### `setup.py`

```py
from setuptools import setup, find_packages

setup(
    name="codeForLLM",
    version="1.6.0",
    packages=find_packages(),
    install_requires=[
        "pathspec", # Added to parse .gitignore files
    ],
    entry_points={
        "console_scripts": [
            "codeForLLM = codeForLLM.main:main",
        ],
    },
)
```

### `codeForLLM/__init__.py`

```py

```

### `codeForLLM/main.py`

```py
import os
import argparse
import re
from pathlib import Path

import pathspec


# ---------------------------------------------------------------------------
# Gitignore
# ---------------------------------------------------------------------------

def load_gitignore(dir_path):
    """Read a .gitignore file if present and return its lines."""
    gitignore_file = dir_path / ".gitignore"

    if gitignore_file.is_file():
        try:
            with open(gitignore_file, "r", encoding="utf-8") as f:
                return f.readlines()
        except Exception:
            pass

    return []


def is_ignored(rel_path, is_dir, active_specs):
    """Check whether a path is ignored by an active .gitignore spec."""
    path_posix = rel_path.as_posix()

    if is_dir and not path_posix.endswith("/"):
        path_posix += "/"

    for base_path, spec in active_specs.items():

        if base_path == Path("."):
            check_path = path_posix

        else:
            try:
                check_path = rel_path.relative_to(base_path).as_posix()

                if is_dir and not check_path.endswith("/"):
                    check_path += "/"

            except ValueError:
                continue

        if spec.match_file(check_path):
            return True

    return False


# ---------------------------------------------------------------------------
# Secret / credential redaction
# ---------------------------------------------------------------------------

# IMPORTANT:
#
# This is a STRING, not a compiled regex.
#
# We reuse it inside other regexes. Keeping it as a plain string prevents
# Python 3.13 from encountering nested inline/global regex flags.
#
SECRET_NAME_PATTERN = (
    r"(?:"
    r"password|passwd|pwd|"
    r"secret|client_secret|app_secret|"
    r"api[_-]?key|apikey|"
    r"access[_-]?key|access[_-]?token|"
    r"auth[_-]?token|authorization|"
    r"bearer|"
    r"private[_-]?key|"
    r"signing[_-]?key|"
    r"encryption[_-]?key|"
    r"credential|credentials|"
    r"database[_-]?url|db[_-]?url|"
    r"connection[_-]?string|"
    r"webhook[_-]?secret|"
    r"refresh[_-]?token|"
    r"id[_-]?token|"
    r"session[_-]?token|"
    r"cookie"
    r")"
)


# Variable / field assignments:
#
# password = "<REDACTED_PASSWORD>"
# API_KEY: "<REDACTED_API_KEY>"
# client_secret => "<REDACTED_SECRET>"
ASSIGNMENT_SECRET_RE = re.compile(
    r"(?P<prefix>"
    r"(?P<name>" + SECRET_NAME_PATTERN + r")"
    r"(?P<separator>\s*(?:=|:|=>)\s*)"
    r")"
    r"(?P<quote>['\"])(?P<value>.*?)(?P=quote)",
    re.IGNORECASE,
)


# Environment-style assignments:
#
# API_KEY=abc123
# PASSWORD="<REDACTED_PASSWORD>"
# SECRET='<REDACTED_SECRET>'
ENV_SECRET_RE = re.compile(
    r"(?P<name>"
    r"^[ \t]*"
    + SECRET_NAME_PATTERN
    + r"[ \t]*"
    r")"
    r"(?P<separator>=)"
    r"[ \t]*"
    r"(?P<quote>['\"]?)"
    r"(?P<value>[^\r\n#'\"]+)"
    r"(?P=quote)"
    r"(?P<comment>[ \t]*(?:#.*)?)"
    r"$",
    re.IGNORECASE | re.MULTILINE,
)


# PEM private keys.
PEM_PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ED25519 )?PRIVATE KEY-----"
    r".*?"
    r"-----END (?:RSA |EC |OPENSSH |DSA |ED25519 )?PRIVATE KEY-----",
    re.IGNORECASE | re.DOTALL,
)


# JWT tokens.
JWT_RE = re.compile(
    r"\b"
    r"eyJ[A-Za-z0-9_-]{5,}"
    r"\."
    r"[A-Za-z0-9_-]{5,}"
    r"\."
    r"[A-Za-z0-9_-]{5,}"
    r"\b"
)


# AWS access keys.
AWS_ACCESS_KEY_RE = re.compile(
    r"\bAKIA[0-9A-Z]{16}\b"
)


# Google API keys.
GOOGLE_API_KEY_RE = re.compile(
    r"\bAIza[0-9A-Za-z_-]{20,}\b"
)


# GitHub tokens.
GITHUB_TOKEN_RE = re.compile(
    r"\b(?:"
    r"gh[pousr]_[A-Za-z0-9_]{20,}"
    r"|"
    r"github_pat_[A-Za-z0-9_]{20,}"
    r")\b"
)


# Slack tokens.
SLACK_TOKEN_RE = re.compile(
    r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"
)


# Authorization headers.
BEARER_RE = re.compile(
    r"(\bBearer\s+)[A-Za-z0-9._~+/=-]{8,}",
    re.IGNORECASE,
)


# Credentials embedded in URLs:
#
# https://user:<REDACTED_PASSWORD>@example.com
URL_CREDENTIAL_RE = re.compile(
    r"(?P<prefix>https?://[^/\s:@]+:)"
    r"(?P<secret>[^@\s]+)"
    r"(?P<suffix>@)",
    re.IGNORECASE,
)


def _redaction_for_name(name):
    """Return an appropriate redaction placeholder."""
    normalized = re.sub(
        r"[^a-z0-9]",
        "",
        name.lower(),
    )

    if "password" in normalized or normalized in {"passwd", "pwd"}:
        return "<REDACTED_PASSWORD>"

    if "username" in normalized or normalized == "user":
        return "<REDACTED_USERNAME>"

    if "apikey" in normalized or "accesskey" in normalized:
        return "<REDACTED_API_KEY>"

    if "privatekey" in normalized or "signingkey" in normalized:
        return "<REDACTED_PRIVATE_KEY>"

    if "secret" in normalized:
        return "<REDACTED_SECRET>"

    if "bearer" in normalized or "authorization" in normalized:
        return "<REDACTED_BEARER_TOKEN>"

    if "token" in normalized:
        return "<REDACTED_TOKEN>"

    if "cookie" in normalized:
        return "<REDACTED_COOKIE>"

    if "credential" in normalized:
        return "<REDACTED_CREDENTIAL>"

    if "url" in normalized:
        return "<REDACTED_CREDENTIAL_URL>"

    return "<REDACTED_SENSITIVE_VALUE>"


def sanitize_secrets(content):
    """
    Remove secrets and credentials from source code before putting it into
    the generated Markdown file.

    Original source files are never modified.
    """

    # -----------------------------------------------------------------------
    # Private keys
    # -----------------------------------------------------------------------

    content = PEM_PRIVATE_KEY_RE.sub(
        "<REDACTED_PRIVATE_KEY>",
        content,
    )

    # -----------------------------------------------------------------------
    # Named assignments
    # -----------------------------------------------------------------------

    def replace_assignment(match):
        name = match.group("name")
        quote = match.group("quote")

        return (
            match.group("prefix")
            + quote
            + _redaction_for_name(name)
            + quote
        )

    content = ASSIGNMENT_SECRET_RE.sub(
        replace_assignment,
        content,
    )

    # -----------------------------------------------------------------------
    # Environment variables
    # -----------------------------------------------------------------------

    def replace_env(match):
        name = match.group("name").strip()
        quote = match.group("quote")

        return (
            name
            + match.group("separator")
            + quote
            + _redaction_for_name(name)
            + quote
            + match.group("comment")
        )

    content = ENV_SECRET_RE.sub(
        replace_env,
        content,
    )

    # -----------------------------------------------------------------------
    # Bearer tokens
    # -----------------------------------------------------------------------

    content = BEARER_RE.sub(
        lambda match:
            match.group(1) + "<REDACTED_BEARER_TOKEN>",
        content,
    )

    # -----------------------------------------------------------------------
    # Known token formats
    # -----------------------------------------------------------------------

    content = JWT_RE.sub(
        "<REDACTED_JWT>",
        content,
    )

    content = AWS_ACCESS_KEY_RE.sub(
        "<REDACTED_AWS_ACCESS_KEY>",
        content,
    )

    content = GOOGLE_API_KEY_RE.sub(
        "<REDACTED_GOOGLE_API_KEY>",
        content,
    )

    content = GITHUB_TOKEN_RE.sub(
        "<REDACTED_GITHUB_TOKEN>",
        content,
    )

    content = SLACK_TOKEN_RE.sub(
        "<REDACTED_SLACK_TOKEN>",
        content,
    )

    # -----------------------------------------------------------------------
    # Passwords embedded in URLs
    # -----------------------------------------------------------------------

    content = URL_CREDENTIAL_RE.sub(
        lambda match:
            match.group("prefix")
            + "<REDACTED_PASSWORD>"
            + match.group("suffix"),
        content,
    )

    return content


# ---------------------------------------------------------------------------
# Markdown generation
# ---------------------------------------------------------------------------

def generate_markdown(
    source_dir,
    output_file,
    redact_secrets=True,
):
    """Convert a source directory into a Markdown file."""

    source_path = Path(source_dir).resolve()

    active_specs = {}

    # -----------------------------------------------------------------------
    # File extensions to ignore
    # -----------------------------------------------------------------------

    IGNORED_EXTENSIONS = {
        ".svg",
    }

    # Root .gitignore.
    #
    # .git is always ignored regardless of .gitignore.
    root_lines = [
        ".git/",
    ]

    root_lines.extend(
        load_gitignore(source_path)
    )

    active_specs[Path(".")] = pathspec.PathSpec.from_lines(
        "gitwildmatch",
        root_lines,
    )

    # -----------------------------------------------------------------------
    # Generate Markdown
    # -----------------------------------------------------------------------

    with open(
        output_file,
        "w",
        encoding="utf-8",
    ) as out_f:

        out_f.write(
            f"# Source Code: {source_path.name}\n\n"
        )

        for root, dirs, files in os.walk(source_path):

            rel_root = Path(root).relative_to(
                source_path
            )

            # ---------------------------------------------------------------
            # Load nested .gitignore files
            # ---------------------------------------------------------------

            if (
                rel_root != Path(".")
                and rel_root not in active_specs
            ):
                lines = load_gitignore(
                    Path(root)
                )

                if lines:
                    active_specs[rel_root] = (
                        pathspec.PathSpec.from_lines(
                            "gitwildmatch",
                            lines,
                        )
                    )

            # ---------------------------------------------------------------
            # Filter directories
            # ---------------------------------------------------------------

            valid_dirs = []

            for directory in dirs:

                dir_rel_path = (
                    rel_root / directory
                )

                if not is_ignored(
                    dir_rel_path,
                    is_dir=True,
                    active_specs=active_specs,
                ):
                    valid_dirs.append(directory)

            dirs[:] = valid_dirs

            # ---------------------------------------------------------------
            # Process files
            # ---------------------------------------------------------------

            for file in sorted(files):

                # Skip hidden files.
                #
                # Examples:
                # .DS_Store
                # .gitignore
                # .env
                if file.startswith("."):
                    continue

                file_path = Path(root) / file
                file_rel_path = rel_root / file

                # -----------------------------------------------------------
                # Skip SVG files
                # -----------------------------------------------------------

                if file_path.suffix.lower() in IGNORED_EXTENSIONS:
                    continue

                # -----------------------------------------------------------
                # Respect .gitignore
                # -----------------------------------------------------------

                if is_ignored(
                    file_rel_path,
                    is_dir=False,
                    active_specs=active_specs,
                ):
                    continue

                # -----------------------------------------------------------
                # Read file
                # -----------------------------------------------------------

                try:

                    with open(
                        file_path,
                        "r",
                        encoding="utf-8",
                    ) as in_f:

                        content = in_f.read()

                    # -------------------------------------------------------
                    # Redact secrets
                    # -------------------------------------------------------

                    if redact_secrets:
                        content = sanitize_secrets(
                            content
                        )

                    # -------------------------------------------------------
                    # Determine Markdown code fence
                    # -------------------------------------------------------

                    ext = (
                        file_path.suffix.lstrip(".")
                        or "text"
                    )

                    # -------------------------------------------------------
                    # Write file to Markdown
                    # -------------------------------------------------------

                    out_f.write(
                        f"### `{file_rel_path.as_posix()}`\n\n"
                    )

                    out_f.write(
                        f"```{ext}\n"
                    )

                    out_f.write(content)

                    if not content.endswith("\n"):
                        out_f.write("\n")

                    out_f.write(
                        "```\n\n"
                    )

                except UnicodeDecodeError:
                    # Binary/non-UTF-8 files are skipped.
                    pass

                except Exception as e:
                    print(
                        f"Skipped {file_rel_path}: {e}"
                    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Convert a source code directory "
            "to a Markdown file."
        )
    )

    parser.add_argument(
        "directory",
        help="The source code directory to scan",
    )

    parser.add_argument(
        "-o",
        "--output",
        default="codebase.md",
        help="The output file",
    )

    parser.add_argument(
        "--no-redact",
        action="store_true",
        help=(
            "Do not redact secrets "
            "from the generated Markdown"
        ),
    )

    args = parser.parse_args()

    # -----------------------------------------------------------------------
    # Validate source directory
    # -----------------------------------------------------------------------

    if not os.path.isdir(args.directory):

        print(
            f"Error: Directory "
            f"'{args.directory}' does not exist."
        )

        return

    # -----------------------------------------------------------------------
    # Generate Markdown
    # -----------------------------------------------------------------------

    print(
        f"Scanning {args.directory}..."
    )

    generate_markdown(
        args.directory,
        args.output,
        redact_secrets=not args.no_redact,
    )

    print(
        f"Done! Created {args.output}"
    )


if __name__ == "__main__":
    main()
```

