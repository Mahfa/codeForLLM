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
    r"secret|client[_-]?secret|app[_-]?secret|"
    r"api[_-]?key|apikey|"
    r"app[_-]?key|"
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
    r"cookie|"
    # OAuth / social
    r"client[_-]?id|"
    r"app[_-]?id|"
    # Ad / monetization / unit IDs (AdMob, Appodeal, etc.)
    # Require a meaningful prefix so plain "id" does not match.
    r"(?:ad|banner|interstitial|rewarded|native|app[_-]?open)[_-]?(?:unit[_-]?)?id|"
    r"ad[_-]?unit(?:[_-]?id)?|"
    r"unit[_-]?id|"
    r"placement[_-]?id|"
    r"publisher[_-]?id|"
    r"admob[_-]?(?:app[_-]?)?id"
    r")"
)


# Variable / field assignments (bare names), including short intermediate
# expressions on the same line (ternaries, etc.):
#
# password = "..."
# API_KEY: "..."
# client_secret => "..."
# homePageBannerUnitId = Platform.isAndroid ? 'ca-app-pub-...' : '...'
ASSIGNMENT_SECRET_RE = re.compile(
    r"(?P<prefix>"
    r"(?P<name>" + SECRET_NAME_PATTERN + r")"
    r"(?P<separator>\s*(?:=|:|=>)\s*)"
    r")"
    r"(?:[^'\"\n]{0,200})?"
    r"(?P<quote>['\"])(?P<value>[^'\"\n]*)(?P=quote)",
    re.IGNORECASE,
)


# JSON / appsettings-style quoted keys:
#
# "Password": "..."
# "ConnectionString": "mongodb://..."
# "ClientSecret": "..."
JSON_SECRET_RE = re.compile(
    r'(?P<prefix>"(?P<name>' + SECRET_NAME_PATTERN + r')"\s*:\s*)'
    r'(?P<quote>["\'])(?P<value>[^"\'\n]*)(?P=quote)',
    re.IGNORECASE,
)


# Named arguments in function / method calls:
#
# Appodeal.initialize(appKey: "...", ...)
# someCall(apiKey = '...')
NAMED_ARG_SECRET_RE = re.compile(
    r"(?P<name>" + SECRET_NAME_PATTERN + r")"
    r"\s*[:=]\s*"
    r"(?:[^'\"\n]{0,120})?"
    r"(?P<quote>['\"])(?P<value>[^'\"\n]*)(?P=quote)",
    re.IGNORECASE,
)


# Environment-style assignments (including docker-compose / .NET hierarchical):
#
# PASSWORD=secret
# MongoDbSettings__ConnectionString=mongodb://user:pass@host/db
# RabbitMQSettings__Password=password
# - ASPNETCORE_...=...
ENV_SECRET_RE = re.compile(
    r"(?P<prefix>"
    r"^[ \t]*(?:-\s*)?"                     # optional YAML list dash
    r"(?P<name>"
    r"[A-Za-z0-9_.-]*?"                     # optional prefix (MongoDbSettings__)
    + SECRET_NAME_PATTERN +
    r")"
    r"[ \t]*"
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


# Google AdMob / Ad Manager unit & app IDs.
ADMOB_RE = re.compile(
    r"\bca-app-pub-\d+/\d+\b",
    re.IGNORECASE,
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


# Credentials embedded in URLs (http, https, mongodb, amqp, redis, postgres, …):
#
# https://user:password@example.com
# mongodb://user:pass@host:27017/db
URL_CREDENTIAL_RE = re.compile(
    r"(?P<prefix>"
    r"(?:https?|mongodb(?:\+srv)?|amqps?|rediss?|postgres(?:ql)?|mysql|ftp|sftp|ssh)"
    r"://[^/\s:@]+:"
    r")"
    r"(?P<secret>[^@\s]+)"
    r"(?P<suffix>@)",
    re.IGNORECASE,
)


# Long opaque quoted strings that look like SDK / app keys.
# Conservative length (≥ 40) to keep false positives low.
OPAQUE_KEY_RE = re.compile(
    r"(['\"])([A-Za-z0-9+/_-]{40,})(['\"])",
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

    if (
        "apikey" in normalized
        or "accesskey" in normalized
        or "appkey" in normalized
    ):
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

    if "connectionstring" in normalized or "url" in normalized:
        return "<REDACTED_CONNECTION_STRING>"

    if "clientid" in normalized or "appid" in normalized:
        return "<REDACTED_CLIENT_ID>"

    if (
        "unitid" in normalized
        or "adunit" in normalized
        or "placementid" in normalized
        or "publisherid" in normalized
        or "admob" in normalized
    ):
        return "<REDACTED_AD_UNIT_ID>"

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
    # JSON / appsettings quoted keys  ("Password": "...", "ConnectionString": "...")
    # -----------------------------------------------------------------------

    def replace_json(match):
        name = match.group("name")
        quote = match.group("quote")
        return (
            match.group("prefix")
            + quote
            + _redaction_for_name(name)
            + quote
        )

    content = JSON_SECRET_RE.sub(
        replace_json,
        content,
    )

    # -----------------------------------------------------------------------
    # Named assignments (including short intermediate expressions)
    # -----------------------------------------------------------------------

    def replace_assignment(match):
        name = match.group("name")
        quote = match.group("quote")
        full = match.group(0)
        # prefix = name + separator; keep any intermediate expression
        # that sits between the separator and the opening quote.
        after_prefix = full[len(match.group("prefix")):]
        intermediate = after_prefix.split(quote, 1)[0]
        return (
            match.group("prefix")
            + intermediate
            + quote
            + _redaction_for_name(name)
            + quote
        )

    content = ASSIGNMENT_SECRET_RE.sub(
        replace_assignment,
        content,
    )

    # -----------------------------------------------------------------------
    # Named arguments in calls (appKey: "...", apiKey = '...')
    # -----------------------------------------------------------------------

    def replace_named_arg(match):
        name = match.group("name")
        quote = match.group("quote")
        full = match.group(0)
        after_name = full[len(name):]
        sep_and_ws = after_name.split(quote, 1)[0]
        return (
            name
            + sep_and_ws
            + quote
            + _redaction_for_name(name)
            + quote
        )

    content = NAMED_ARG_SECRET_RE.sub(
        replace_named_arg,
        content,
    )

    # -----------------------------------------------------------------------
    # Environment variables (docker-compose, .NET hierarchical, .env, …)
    # -----------------------------------------------------------------------

    def replace_env(match):
        name = match.group("name")
        quote = match.group("quote")
        return (
            match.group("prefix")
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
    # Known token / key formats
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

    content = ADMOB_RE.sub(
        "<REDACTED_AD_UNIT_ID>",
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
    # Passwords / credentials embedded in URLs (mongodb://, amqp://, …)
    # -----------------------------------------------------------------------

    content = URL_CREDENTIAL_RE.sub(
        lambda match:
            match.group("prefix")
            + "<REDACTED_PASSWORD>"
            + match.group("suffix"),
        content,
    )

    # -----------------------------------------------------------------------
    # Long opaque quoted keys (SDK app keys, etc.)
    # Applied last so more specific patterns win.
    # -----------------------------------------------------------------------

    content = OPAQUE_KEY_RE.sub(
        lambda m: m.group(1) + "<REDACTED_API_KEY>" + m.group(3),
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