import os
import argparse
from pathlib import Path
import pathspec

def load_gitignore(dir_path):
    """Reads a .gitignore file if present and returns its lines."""
    gitignore_file = dir_path / '.gitignore'
    if gitignore_file.is_file():
        try:
            with open(gitignore_file, 'r', encoding='utf-8') as f:
                return f.readlines()
        except Exception:
            pass
    return []

def is_ignored(rel_path, is_dir, active_specs):
    """Checks if rel_path is ignored by any active ancestor .gitignore spec."""
    path_posix = rel_path.as_posix()
    if is_dir and not path_posix.endswith('/'):
        path_posix += '/'

    # Check against root spec and any ancestor folder specs
    for base_path, spec in active_specs.items():
        if base_path == Path('.'):
            check_path = path_posix
        else:
            try:
                check_path = rel_path.relative_to(base_path).as_posix()
                if is_dir and not check_path.endswith('/'):
                    check_path += '/'
            except ValueError:
                # base_path is not an ancestor of rel_path
                continue

        if spec.match_file(check_path):
            return True

    return False

def generate_markdown(source_dir, output_file):
    source_path = Path(source_dir).resolve()
    active_specs = {}

    # Initialize root spec (always ignore the .git folder)
    root_lines = ['.git/'] + load_gitignore(source_path)
    active_specs[Path('.')] = pathspec.PathSpec.from_lines('gitwildmatch', root_lines)

    with open(output_file, 'w', encoding='utf-8') as out_f:
        out_f.write(f"# Source Code: {source_path.name}\n\n")

        for root, dirs, files in os.walk(source_path):
            rel_root = Path(root).relative_to(source_path)

            # Dynamically load nested .gitignore files encountered along the way
            if rel_root != Path('.') and rel_root not in active_specs:
                lines = load_gitignore(Path(root))
                if lines:
                    active_specs[rel_root] = pathspec.PathSpec.from_lines('gitwildmatch', lines)

            # 1. Filter directories in-place so os.walk skips ignored folders
            valid_dirs = []
            for d in dirs:
                dir_rel_path = rel_root / d
                if not is_ignored(dir_rel_path, is_dir=True, active_specs=active_specs):
                    valid_dirs.append(d)
            dirs[:] = valid_dirs

            # 2. Process valid files
            for file in sorted(files):
                # Skip hidden files like .DS_Store or .gitignore itself
                if file.startswith('.'):
                    continue

                file_rel_path = rel_root / file

                if is_ignored(file_rel_path, is_dir=False, active_specs=active_specs):
                    continue

                file_path = Path(root) / file

                try:
                    with open(file_path, 'r', encoding='utf-8') as in_f:
                        content = in_f.read()

                    ext = file_path.suffix.lstrip('.') or 'text'

                    out_f.write(f"### `{file_rel_path.as_posix()}`\n\n")
                    out_f.write(f"```{ext}\n")
                    out_f.write(content)
                    if not content.endswith('\n'):
                        out_f.write("\n")
                    out_f.write("```\n\n")

                except UnicodeDecodeError:
                    pass  # Silently skip binary files
                except Exception as e:
                    print(f"Skipped {file_rel_path}: {e}")

def main():
    parser = argparse.ArgumentParser(description="Convert a source code directory to a Markdown file.")
    parser.add_argument("directory", help="The source code directory to scan")
    parser.add_argument("-o", "--output", default="codebase.md", help="The output file")

    args = parser.parse_args()

    if not os.path.isdir(args.directory):
        print(f"Error: Directory '{args.directory}' does not exist.")
        return

    print(f"Scanning {args.directory}...")
    generate_markdown(args.directory, args.output)
    print(f"Done! Created {args.output}")

if __name__ == "__main__":
    main()