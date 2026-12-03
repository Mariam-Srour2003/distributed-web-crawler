"""Search the repository for phone numbers and e-mail addresses.

Every tracked text file is read with the contact rules of the crawler
(`crawler.core.contacts.find_contacts`). A number made only of zeros
after its prefix (70 000 000, 81/000000) is an invented example and is
not reported; everything else is listed as file, line and the shape of
what was found, with every digit masked, so that no real number is
printed.

Usage:
    python scripts/find_real_numbers.py [path ...]    (default: the whole repository)

Exit code 1 if anything is reported. It reports look-alikes too: on
2026-12-03 its 269 matches were times, hashes and listing numbers in
URLs of the sample export, drawing coordinates of SVG files, page sizes
and book IDs in the research notes, and the invented numbers of the
tests; read each one before acting on it.
"""

import re
import subprocess
import sys
from pathlib import Path

from crawler.core.contacts import find_contacts

TEXT = {
    ".py",
    ".md",
    ".yaml",
    ".yml",
    ".json",
    ".jsonl",
    ".ts",
    ".tsx",
    ".css",
    ".html",
    ".txt",
    ".toml",
    ".mmd",
    ".sh",
    ".mjs",
    ".example",
    ".ini",
    ".cfg",
    ".svg",
}
# An invented number: a prefix (and maybe a country code) and then only zeros.
INVENTED = re.compile(r"^\+?(?:00)?(?:961)?[\s.\-/]*0?\d{1,2}[\s.\-/()]*(?:0[\s.\-/]*){5,}$")
EXAMPLE_EMAIL = re.compile(r"@example\.(?:com|org|test)(?:\.\w+)?$", re.I)


def tracked(paths: list[str]) -> list[Path]:
    # A fixed command; the paths are those given on the command line.
    command = ["git", "ls-files", *paths]
    out = subprocess.run(command, capture_output=True, text=True, check=True)  # noqa: S603, S607
    return [Path(line) for line in out.stdout.splitlines()]


def main(paths: list[str]) -> int:
    reported = 0
    for path in tracked(paths):
        if path.suffix.lower() not in TEXT and path.name != ".env.example":
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(lines, start=1):
            for start, end, kind in find_contacts(line):
                found = line[start:end]
                if kind == "phone" and INVENTED.match(found.strip()):
                    continue
                if kind == "email" and EXAMPLE_EMAIL.search(found):
                    continue
                reported += 1
                shape = re.sub(r"\d", "N", found)
                context = re.sub(r"\d", "N", line[max(0, start - 40) : start]).strip()
                print(f"{path}:{number}: {kind} {shape!r} after {context[-40:]!r}")
    print(f"{reported} reported")
    return 1 if reported else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
