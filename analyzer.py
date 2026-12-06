import ast
from pathlib import Path

EXCLUDED = {".git", ".venv", "build", "dist", "__pycache__"}


def analyze_python_repository(root: Path, limit: int = 100) -> list[dict]:
    """Extract public classes/functions and signatures as compact AST evidence."""
    records: list[dict] = []
    source_root = root / "src"
    for path in sorted(source_root.rglob("*.py")):
        if any(part in EXCLUDED for part in path.parts):
            continue
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source)
        except (OSError, UnicodeDecodeError, SyntaxError):
            continue
        rel = path.relative_to(root).as_posix()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.name.startswith("_"):
                    continue
                if isinstance(node, ast.ClassDef):
                    signature = f"class {node.name}"
                    kind = "class"
                else:
                    args = [a.arg for a in node.args.args]
                    signature = f"def {node.name}({', '.join(args)})"
                    kind = "function"
                doc = ast.get_docstring(node) or ""
                records.append({
                    "file": rel,
                    "name": node.name,
                    "kind": kind,
                    "signature": signature,
                    "line": node.lineno,
                    "docstring": doc[:400],
                })
                if len(records) >= limit:
                    return records
    return records
