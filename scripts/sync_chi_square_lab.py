"""Mirror the Chi-square teaching resource into the static GitHub Pages tree.

The hosted resource uses absolute asset paths because the backend mounts those
directories at the server root.  The static snapshot must stay relative so it
works from any GitHub Pages project path without a backend.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "frontend" / "resources" / "chi-square-test-lab.html"
TARGET = ROOT / "site" / "resources" / "chi-square-test-lab.html"

REPLACEMENTS = (
    ('href="/vendor/', 'href="../vendor/'),
    ('src="/vendor/', 'src="../vendor/'),
    ('fetch("/resources/data/statistical-tables.json"', 'fetch("./data/statistical-tables.json"'),
)


def build_static_html(text: str) -> str:
    for old, new in REPLACEMENTS:
        text = text.replace(old, new)
    return text


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    TARGET.write_text(build_static_html(text), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
