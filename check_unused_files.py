import re
from pathlib import Path


def check_unused_files(src_dir):
    src_path = Path(src_dir)
    all_files = list(src_path.rglob("*.py"))
    file_names = {
        f.stem: f for f in all_files if f.name != "__init__.py" and f.name != "main.py"
    }

    usage_counts = {name: 0 for name in file_names}

    for file_path in all_files:
        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception as e:
            print(f"Error reading {file_path}: {e}")
            continue

        for name in file_names:
            # Check if the file is not checking itself
            if file_path.stem == name:
                continue

            # Simple regex to find "import name", "from name",
            # "import ... as ...", or usage in code. This is a heuristic.
            if re.search(r"\b" + re.escape(name) + r"\b", content):
                usage_counts[name] += 1

    print("Unused files candidates (0 references in other files):")
    for name, count in usage_counts.items():
        if count == 0:
            print(f"- {file_names[name]}")


if __name__ == "__main__":
    check_unused_files("src")
