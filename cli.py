import argparse
from pathlib import Path
from .config import Settings
from .repository import clone_at_baseline
from .analyzer import analyze_python_repository
from .pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(prog="autobench", description="Generate Harbor coding tasks from Click")
    parser.add_argument("command", choices=["analyze", "generate"])
    parser.add_argument("--validate", action="store_true", help="run Docker RED/GREEN/REGRESSION gates")
    args = parser.parse_args()
    if args.command == "analyze":
        s = Settings.from_env()
        repo = clone_at_baseline(s.repo_url, s.baseline, Path(s.work_dir) / "click")
        items = analyze_python_repository(repo)
        print(f"Analyzed {len(items)} public symbols")
        for item in items[:30]:
            print(f"{item['file']}:{item['line']}  {item['signature']}")
        return
    task, result = run_pipeline(validate=args.validate)
    print(f"Harbor task created: {task}")
    if result:
        print(result)

if __name__ == "__main__":
    main()
