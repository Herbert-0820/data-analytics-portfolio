#!/usr/bin/env python3
"""Fast, dependency-free validation for the heterogeneous portfolio."""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = ROOT / "projects"
EXPECTED_PROJECTS = 23
FORBIDDEN_PARTS = {".git", "__pycache__", ".ipynb_checkpoints", "node_modules"}
SECRET_PATTERNS = {
    "GitHub token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "AWS access key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "hard-coded password": re.compile(
        r"(?im)^\s*(?:db_)?password\s*=\s*[\"']?[^\s\"']+[\"']?\s*$"
    ),
}
TEXT_SUFFIXES = {".md", ".py", ".js", ".html", ".css", ".sql", ".yml", ".yaml", ".txt"}


def fail(message: str, failures: list[str]) -> None:
    failures.append(message)


def main() -> int:
    failures: list[str] = []
    project_dirs = sorted(path for path in PROJECTS.iterdir() if path.is_dir())
    if len(project_dirs) != EXPECTED_PROJECTS:
        fail(f"expected {EXPECTED_PROJECTS} projects, found {len(project_dirs)}", failures)

    for project in project_dirs:
        if not (project / "README.md").is_file():
            fail(f"missing README: {project.relative_to(ROOT)}", failures)

    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if relative.parts[0] == ".git":
            continue
        if any(part in FORBIDDEN_PARTS for part in relative.parts):
            fail(f"forbidden generated path: {relative}", failures)
            continue
        if not path.is_file():
            continue
        if path.suffix == ".py":
            try:
                ast.parse(path.read_text(encoding="utf-8"), filename=str(relative))
            except (SyntaxError, UnicodeDecodeError) as error:
                fail(f"invalid Python file {relative}: {error}", failures)
        if path.suffix == ".ipynb":
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as error:
                fail(f"invalid notebook JSON {relative}: {error}", failures)
        if path.suffix in TEXT_SUFFIXES and path.stat().st_size <= 2_000_000:
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for name, pattern in SECRET_PATTERNS.items():
                if pattern.search(text):
                    fail(f"possible {name} in {relative}", failures)

    if failures:
        print("Portfolio validation failed:")
        for item in failures:
            print(f"- {item}")
        return 1

    print(f"Validated {len(project_dirs)} projects.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
