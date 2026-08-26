````python
import os
import argparse
import re
from pathlib import Path
import pathspec


def load_gitignore(dir_path):
    """Reads a .gitignore file if present and returns its lines."""
    gitignore_file = dir_path / ".gitignore"

    if gitignore_file.is_file():
        try:
            with open(gitignore_file, "r", encoding="utf-8") as f:
                return f.readlines()
        except Exception:
            pass

    return []


def is_ignored(rel_path, is_dir, active_specs):
    """Checks if rel_path is ignored by any active ancestor .gitignore spec."""
    path_posix = rel_path.as_posix()

    if is_dir and not path_posix.endswith("/"):
        path_posix += "/"

    # Check against root spec and any ancestor folder specs
    for base_path, spec in active_specs.items():
        if base_path == Path("."):
            check_path = path_posix
        else:
            try:
                check_path = rel_path.relative_to(base_path).as_posix()

                if is_dir and not check_path.endswith("/"):
                    check_path += "/"

            except ValueError:
                # base_path is not an ancestor of rel_path
                continue

        if spec.match_file(check_path):
            return True

    return False


# ---------------------------------------------------------------------------
# Secret / credential redaction
# ---------------------------------------------------------------------------

# Variable / field names which strongly indicate that the value is sensitive.
#
# IMPORTANT:
# Do NOT use (?ix) inside this regex.
# The .pattern value is reused inside other regexes, and Python 3.13
# rejects inline global flags when they are no longer at the beginning
# of the final regex.
SECRET_NAME_RE = re.compile(
    r"""
    (?:
        password|passwd|pwd|
        secret|client_secret|app_secret|
        api[_-]?key|apikey|
        access[_-]?key|access[_-]?token|
        auth[_-]?token|authorization|
        bearer|
        private[_-]?key|
        signing[_-]?key|
        encryption[_-]?key|
        credential|credentials|
        database[_-]?url|db[_-]?url|
        connection[_-]?string|
        webhook[_-]?secret|
        refresh[_-]?token|
        id[_-]?token|
        session[_-]?token|
        cookie
    )
    """,
    re.I | re.X,
)


# PEM private keys / certificates containing private key material.
PEM_PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ED25519 )?PRIVATE KEY-----"
    r".*?"
    r"-----END (?:RSA |EC |OPENSSH |DSA |ED25519 )?PRIVATE KEY-----",
    re.I | re.S,
)


# Common token formats.
JWT_RE = re.compile(
    r"\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\b"
)


AWS_ACCESS_KEY_RE = re.compile(
    r"\bAKIA[0-9A-Z]{16}\b"
)


GOOGLE_API_KEY_RE = re.compile(
    r"\bAIza[0-9A-Za-z_-]{20,}\b"
)


GITHUB_TOKEN_RE = re.compile(
    r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"
)


SLACK_TOKEN_RE = re.compile(
    r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"
)


# Basic quoted-value assignment:
#
#   password = "..."
#   API_KEY: '...'
#   "client_secret": "..."
#
# It deliberately requires a sensitive-looking name.
ASSIGNMENT_SECRET_RE = re.compile(
    r"""
    (?P<prefix>
        (?P<name>
            """
    + SECRET_NAME_RE.pattern
    + r"""
        )
        (?P<separator>\s*(?:=|:|=>)\s*)
    )
    (?P<quote>['"])
    (?P<value>.*?)
    (?P=quote)
    """,
    re.I | re.X,
)


# Environment-style values:
#
#   API_KEY=abc123
#   PASSWORD="abc123"
ENV_SECRET_RE = re.compile(
    r"""
    (?P<name>
        ^[ \t]*
        (?:
            """
    + SECRET_NAME_RE.pattern
    + r"""
        )
        [ \t]*
    )
    (?P<separator>=)
    [ \t]*
    (?P<quote>['"]?)
    (?P<value>[^\r\n#'"]+)
    (?P=quote)
    (?P<comment>[ \t]*(?:#.*)?)
    $
    """,
    re.I | re.X | re.M,
)


# Authorization headers.
BEARER_RE = re.compile(
    r"(\bBearer\s+)[A-Za-z0-9._~+/=-]{8,}",
    re.I,
)


# Credentials embedded in URLs:
#
#   https://user:password@example.com
URL_CREDENTIAL_RE = re.compile(
    r"(?P<prefix>https?://[^/\s:@]+:)"
    r"(?P<secret>[^@\s]+)"
    r"(?P<suffix>@)",
    re.I,
)


def _redaction_for_name(name):
    """Return a human-readable placeholder based on the credential name."""
    normalized = re.sub(r"[^a-z0-9]", "", name.lower())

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

    The original source files are never modified.
    """

    # Private keys must be handled first because they can span many lines.
    content = PEM_PRIVATE_KEY_RE.sub(
        "<REDACTED_PRIVATE_KEY>",
        content,
    )

    # Named assignments such as:
    # password="..."
    # api_key: "..."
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

    # .env / shell-style assignments.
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

    # HTTP Authorization: Bearer <token>
    content = BEARER_RE.sub(
        lambda m: m.group(1) + "<REDACTED_BEARER_TOKEN>",
        content,
    )

    # Known token/key formats even if they are not assigned to a variable.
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

    # Passwords/tokens embedded in URLs.
    content = URL_CREDENTIAL_RE.sub(
        lambda m:
            m.group("prefix")
            + "<REDACTED_PASSWORD>"
            + m.group("suffix"),
        content,
    )

    return content


def generate_markdown(source_dir, output_file, redact_secrets=True):
    source_path = Path(source_dir).resolve()
    active_specs = {}

    # -----------------------------------------------------------------------
    # Files that should never be included
    # -----------------------------------------------------------------------
    #
    # SVG files are ignored because they can contain large amounts of
    # generated XML/path data and usually aren't useful as source context.
    #
    # Comparison is case-insensitive so these are all ignored:
    #
    #   image.svg
    #   IMAGE.SVG
    #   icon.SvG
    #
    IGNORED_EXTENSIONS = {
        ".svg",
    }

    # Initialize root spec.
    # .git is always ignored.
    root_lines = [".git/"] + load_gitignore(source_path)

    active_specs[Path(".")] = pathspec.PathSpec.from_lines(
        "gitwildmatch",
        root_lines,
    )

    with open(output_file, "w", encoding="utf-8") as out_f:
        out_f.write(
            f"# Source Code: {source_path.name}\n\n"
        )

        for root, dirs, files in os.walk(source_path):
            rel_root = Path(root).relative_to(source_path)

            # Dynamically load nested .gitignore files encountered along
            # the way.
            if rel_root != Path(".") and rel_root not in active_specs:
                lines = load_gitignore(Path(root))

                if lines:
                    active_specs[rel_root] = pathspec.PathSpec.from_lines(
                        "gitwildmatch",
                        lines,
                    )

            # ----------------------------------------------------------------
            # Filter directories in-place so os.walk skips ignored folders.
            # ----------------------------------------------------------------
            valid_dirs = []

            for d in dirs:
                dir_rel_path = rel_root / d

                if not is_ignored(
                    dir_rel_path,
                    is_dir=True,
                    active_specs=active_specs,
                ):
                    valid_dirs.append(d)

            dirs[:] = valid_dirs

            # ----------------------------------------------------------------
            # Process valid files.
            # ----------------------------------------------------------------
            for file in sorted(files):

                # Skip hidden files like:
                # .DS_Store
                # .gitignore
                # .env
                if file.startswith("."):
                    continue

                file_rel_path = rel_root / file

                # ------------------------------------------------------------
                # NEW: Skip SVG files.
                # ------------------------------------------------------------
                if Path(file).suffix.lower() in IGNORED_EXTENSIONS:
                    continue

                # Respect .gitignore rules.
                if is_ignored(
                    file_rel_path,
                    is_dir=False,
                    active_specs=active_specs,
                ):
                    continue

                file_path = Path(root) / file

                try:
                    with open(
                        file_path,
                        "r",
                        encoding="utf-8",
                    ) as in_f:
                        content = in_f.read()

                    # Redact secrets only in the generated Markdown.
                    # The original source file is never modified.
                    if redact_secrets:
                        content = sanitize_secrets(content)

                    ext = file_path.suffix.lstrip(".") or "text"

                    out_f.write(
                        f"### `{file_rel_path.as_posix()}`\n\n"
                    )

                    out_f.write(
                        f"```{ext}\n"
                    )

                    out_f.write(content)

                    if not content.endswith("\n"):
                        out_f.write("\n")

                    out_f.write("```\n\n")

                except UnicodeDecodeError:
                    # Silently skip binary files.
                    pass

                except Exception as e:
                    print(
                        f"Skipped {file_rel_path}: {e}"
                    )


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Convert a source code directory to a Markdown file."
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
        help="Do not redact secrets from the generated Markdown",
    )

    args = parser.parse_args()

    if not os.path.isdir(args.directory):
        print(
            f"Error: Directory '{args.directory}' does not exist."
        )
        return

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
````
