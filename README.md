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
password = "my-real-password"
api_key = "my-real-api-key"
client_secret = "my-real-secret"
```

Sending these values to an LLM can unintentionally expose credentials.

Before writing source code into the generated Markdown file, `codeForLLM` scans the content and replaces recognized sensitive values with descriptive placeholders.

For example:

```python
database_password = "SuperSecretPassword123"
api_key = "sk_live_abcdef123456"
```

becomes:

```python
database_password = "<REDACTED_PASSWORD>"
api_key = "<REDACTED_API_KEY>"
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
-----BEGIN PRIVATE KEY-----
...
-----END PRIVATE KEY-----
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
  password: "secret-password"
```

becomes:

```yaml
database:
  username: "admin"
  password: "<REDACTED_PASSWORD>"
```

And:

```http
Authorization: Bearer eyJhbGciOi...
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
