"""Simple lint runner for compliance-copilot.

This script checks the repository for common Python lint issues without external dependencies.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Set

ROOT = Path(__file__).resolve().parent.parent
IGNORE_DIRS = {".venv", "__pycache__"}
MAX_LINE_LENGTH = 120


@dataclass(frozen=True)
class LintError:
    path: Path
    line: int
    column: int
    rule: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}:{self.column}: {self.rule}: {self.message}"


class LintRunner:
    def __init__(self, root: Path):
        self.root = root

    def iter_python_files(self) -> Iterable[Path]:
        for path in self.root.rglob("*.py"):
            if any(part in IGNORE_DIRS for part in path.parts):
                continue
            yield path

    def run(self) -> List[LintError]:
        errors: List[LintError] = []

        for path in sorted(self.iter_python_files()):
            errors.extend(self.check_file(path))

        return errors

    def check_file(self, path: Path) -> List[LintError]:
        text = path.read_text(encoding="utf-8")
        errors: List[LintError] = []

        # Check line-level whitespace and length issues.
        for number, raw_line in enumerate(text.splitlines(keepends=True), start=1):
            line = raw_line.rstrip("\r\n")
            if line.endswith(" "):
                errors.append(
                    LintError(
                        path,
                        number,
                        len(line),
                        "TRAILING_WHITESPACE",
                        "Line has trailing whitespace",
                    )
                )
            if "\t" in line:
                errors.append(
                    LintError(
                        path,
                        number,
                        line.index("\t") + 1,
                        "TAB_INDENTATION",
                        "Tab character found; use spaces",
                    )
                )
            if len(line) > MAX_LINE_LENGTH:
                errors.append(
                    LintError(
                        path,
                        number,
                        MAX_LINE_LENGTH + 1,
                        "LINE_TOO_LONG",
                        f"Line exceeds {MAX_LINE_LENGTH} characters ({len(line)})",
                    )
                )

        # Check Python syntax and AST-level issues.
        try:
            tree = ast.parse(text, filename=str(path))
        except SyntaxError as exc:
            errors.append(
                LintError(
                    path,
                    exc.lineno or 0,
                    exc.offset or 0,
                    "SYNTAX_ERROR",
                    exc.msg,
                )
            )
            return errors

        errors.extend(self.check_ast(path, tree))
        return errors

    def check_ast(self, path: Path, tree: ast.AST) -> List[LintError]:
        errors: List[LintError] = []

        import_names = self.collect_import_names(tree)
        used_names = self.collect_used_names(tree)

        for name, line, col in import_names:
            if name in {"__future__", "__annotations__"}:
                continue
            if name not in used_names:
                errors.append(
                    LintError(
                        path,
                        line,
                        col,
                        "UNUSED_IMPORT",
                        f"Imported name '{name}' is not used",
                    )
                )

        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                errors.append(
                    LintError(
                        path,
                        node.lineno,
                        node.col_offset + 1,
                        "BARE_EXCEPT",
                        "Avoid bare except clauses; catch explicit exception types",
                    )
                )

        errors.extend(self.check_fstring_without_placeholders(path, tree))
        errors.extend(self.check_dataclass_none_default(path, tree))
        errors.extend(self.check_override_signature_mismatch(path, tree))

        return errors

    def check_fstring_without_placeholders(
        self, path: Path, tree: ast.AST
    ) -> List[LintError]:
        errors: List[LintError] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.JoinedStr):
                if not any(
                    isinstance(value, ast.FormattedValue) for value in node.values
                ):
                    errors.append(
                        LintError(
                            path,
                            node.lineno,
                            node.col_offset + 1,
                            "FSTRING_WITHOUT_PLACEHOLDERS",
                            "F-string contains no placeholder expressions",
                        )
                    )

        return errors

    def check_dataclass_none_default(
        self, path: Path, tree: ast.AST
    ) -> List[LintError]:
        errors: List[LintError] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                if not any(
                    isinstance(decorator, ast.Name) and decorator.id == "dataclass"
                    for decorator in node.decorator_list
                ):
                    continue

                for child in node.body:
                    if not isinstance(child, ast.AnnAssign):
                        continue
                    if (
                        not isinstance(child.value, ast.Constant)
                        or child.value.value is not None
                    ):
                        continue
                    annotation = child.annotation
                    if annotation is None:
                        continue
                    if not self.is_optional_annotation(annotation):
                        errors.append(
                            LintError(
                                path,
                                child.lineno,
                                child.col_offset + 1,
                                "DATACLASS_NONE_DEFAULT_WITHOUT_OPTIONAL",
                                "Dataclass field has default None but annotation is not Optional",
                            )
                        )

        return errors

    def is_optional_annotation(self, annotation: ast.AST) -> bool:
        if isinstance(annotation, ast.Name):
            return annotation.id in {"Optional", "Any", "Union"}
        if isinstance(annotation, ast.Subscript):
            if (
                isinstance(annotation.value, ast.Name)
                and annotation.value.id == "Optional"
            ):
                return True
            if (
                isinstance(annotation.value, ast.Name)
                and annotation.value.id == "Union"
            ):
                return True
            if (
                isinstance(annotation.value, ast.Name)
                and annotation.value.id == "Annotated"
            ):
                return True
        return False

    def check_override_signature_mismatch(
        self, path: Path, tree: ast.AST
    ) -> List[LintError]:
        errors: List[LintError] = []

        imported_files: dict[str, Path] = self.resolve_imported_files(path, tree)
        base_signatures = {}
        if "BaseAgent" in imported_files:
            base_tree = ast.parse(
                imported_files["BaseAgent"].read_text(encoding="utf-8")
            )
            base_signatures = self.collect_class_signatures(base_tree)

        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue

            if not any(
                isinstance(base, ast.Name) and base.id == "BaseAgent"
                for base in node.bases
            ):
                continue

            for child in node.body:
                if not isinstance(child, ast.FunctionDef):
                    continue
                if child.name not in base_signatures.get("BaseAgent", {}):
                    continue

                base_args = base_signatures["BaseAgent"][child.name]
                child_args = [arg.arg for arg in child.args.args]
                if len(base_args) == len(child_args) and base_args != child_args:
                    errors.append(
                        LintError(
                            path,
                            child.lineno,
                            child.col_offset + 1,
                            "INCOMPATIBLE_OVERRIDE",
                            f"Method '{child.name}' overrides BaseAgent with a different argument list",
                        )
                    )

        return errors

    def resolve_imported_files(self, path: Path, tree: ast.AST) -> dict[str, Path]:
        imported_files: dict[str, Path] = {}

        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    if alias.name != "BaseAgent":
                        continue
                    if module in {"base_agent", ".base_agent", "agents.base_agent"}:
                        imported_files[alias.name] = ROOT / "agents" / "base_agent.py"
        return imported_files

    def collect_class_signatures(
        self, tree: ast.AST
    ) -> dict[str, dict[str, list[str]]]:
        signatures: dict[str, dict[str, list[str]]] = {}

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                methods: dict[str, list[str]] = {}
                for child in node.body:
                    if isinstance(child, ast.FunctionDef):
                        methods[child.name] = [arg.arg for arg in child.args.args]
                signatures[node.name] = methods

        return signatures

    @staticmethod
    def collect_import_names(tree: ast.AST) -> List[tuple[str, int, int]]:
        imports: List[tuple[str, int, int]] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname or alias.name.split(".")[0]
                    imports.append((name, node.lineno, node.col_offset + 1))
            elif isinstance(node, ast.ImportFrom):
                if node.module == "__future__":
                    continue
                for alias in node.names:
                    name = alias.asname or alias.name
                    imports.append((name, node.lineno, node.col_offset + 1))

        return imports

    @staticmethod
    def collect_used_names(tree: ast.AST) -> Set[str]:
        used_names: Set[str] = set()

        class NameVisitor(ast.NodeVisitor):
            def visit_Name(self, node: ast.Name) -> None:
                used_names.add(node.id)
                self.generic_visit(node)

        NameVisitor().visit(tree)
        return used_names


def main() -> int:
    runner = LintRunner(ROOT)
    errors = runner.run()

    if not errors:
        print("No lint errors found.")
        return 0

    for error in errors:
        print(error)

    print(f"\nFound {len(errors)} lint error(s).")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
