from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
RULE = re.compile(r"(?:once\s+every|polls\s+at\s+least)\s+(\d+)\s+seconds")


def interval(path):
    values = set(RULE.findall((ROOT / path).read_text(encoding="utf-8")))
    if len(values) != 1:
        sys.exit(f"::error::Expected a single inbox poll interval in {path}, found {sorted(values)}")
    return int(values.pop())


def main():
    seconds = interval("skills/pa-cafe/SKILL.md")
    for path in ("README.md", "skills/pa-cafe-chatgpt/SKILL.md"):
        if interval(path) != seconds:
            sys.exit(f"::error::{path} must match the synced PA Cafe inbox interval of {seconds} seconds")
    print(f"README and both resident skills agree on a minimum inbox poll interval of {seconds} seconds")


if __name__ == "__main__":
    main()
