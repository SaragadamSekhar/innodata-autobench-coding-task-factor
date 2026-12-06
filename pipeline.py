from pathlib import Path
from .config import Settings
from .repository import clone_at_baseline
from .analyzer import analyze_python_repository
from .llm import ChatClient
from .generator import make_task_spec, make_tests_and_solution
from .packager import build_harbor_task
from .validator import validate_with_docker


def run_pipeline(validate: bool = False) -> tuple[Path, dict | None]:
    settings = Settings.from_env()
    root = Path.cwd()
    repo_path = root / settings.work_dir / "click"
    print("[1/5] Cloning Click and checking out pinned baseline...")
    clone_at_baseline(settings.repo_url, settings.baseline, repo_path)
    print("[2/5] Analyzing Python source with AST...")
    symbols = analyze_python_repository(repo_path)
    print(f"      Found {len(symbols)} public classes/functions in the analysis sample.")
    client = ChatClient(settings.api_key, settings.base_url, settings.model)
    print("[3/5] Generating task proposal...")
    spec = make_task_spec(symbols, client)
    if spec.get("demo_mode"):
        raise RuntimeError(
            "AST analysis and demo task proposal succeeded, but task artifacts require an LLM API key. "
            "Set OPENAI_API_KEY to generate separate tests and a reference patch."
        )
    print("[4/5] Generating tests and reference patch in a separate model call...")
    artifacts = make_tests_and_solution(spec, symbols, client)
    print("[5/5] Packaging Harbor task...")
    task_path = build_harbor_task(spec, artifacts, settings.baseline, root / settings.output_dir)
    result = None
    if validate:
        print("Validating with Docker (RED / GREEN / REGRESSION)...")
        result = validate_with_docker(task_path, f"autobench-{task_path.name}", "pytest -q")
    return task_path, result
