"""Notebook dataset path regression checks.

Run from the repository root with:
    uv sync --locked
    uv run python -m unittest discover -s tests -v

Notebook cells are parsed as JSON; they are never executed by this test.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = sorted(ROOT.glob("*.ipynb"))
LOADER_PATH = re.compile(
    r"""(?:read_csv|read_excel|read_table|open)\s*\(\s*["']([^"']+)["']"""
)


def resolve_case_sensitive(relative_path: str) -> Path:
    """Resolve a repository-root-relative path while checking exact casing."""
    candidate = Path(relative_path)
    if candidate.is_absolute():
        raise AssertionError(f"absolute dataset path is not portable: {relative_path}")

    current = ROOT
    for part in candidate.parts:
        if part in ("", "."):
            continue
        if part == "..":
            raise AssertionError(f"dataset path escapes repository root: {relative_path}")
        if not current.is_dir():
            raise AssertionError(f"not a directory while resolving {relative_path}: {current}")
        entries = {entry.name for entry in current.iterdir()}
        if part not in entries:
            case_match = next((name for name in entries if name.casefold() == part.casefold()), None)
            if case_match:
                raise AssertionError(
                    f"incorrect path casing in {relative_path}: {part!r} should be {case_match!r}"
                )
            raise AssertionError(f"missing dataset path: {relative_path}")
        current = current / part

    if not current.is_file():
        raise AssertionError(f"dataset path is not a file: {relative_path}")
    return current


class NotebookDatasetPathTests(unittest.TestCase):
    def test_notebooks_exist(self):
        self.assertTrue(NOTEBOOKS, "expected at least one top-level notebook")

    def test_all_literal_local_dataset_paths_resolve_from_repository_root(self):
        checked = 0
        for notebook in NOTEBOOKS:
            document = json.loads(notebook.read_text(encoding="utf-8"))
            for cell_number, cell in enumerate(document.get("cells", []), start=1):
                if cell.get("cell_type") != "code":
                    continue
                source = "".join(cell.get("source", []))
                for match in LOADER_PATH.finditer(source):
                    value = match.group(1)
                    if value.startswith(("http://", "https://")):
                        continue
                    with self.subTest(notebook=notebook.name, cell=cell_number, path=value):
                        resolve_case_sensitive(value)
                    checked += 1
        self.assertGreater(checked, 0, "expected to inspect at least one dataset reference")


if __name__ == "__main__":
    unittest.main()
