from pathlib import Path
import subprocess


def run(command: list[str], cwd: Path | None = None) -> str:
    proc = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    if proc.returncode:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(command)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc.stdout.strip()


def clone_at_baseline(url: str, commit: str, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not (destination / ".git").exists():
        run(["git", "clone", "--filter=blob:none", url, str(destination)])
    run(["git", "fetch", "origin", commit], cwd=destination)
    run(["git", "checkout", "--detach", commit], cwd=destination)
    actual = run(["git", "rev-parse", "HEAD"], cwd=destination)
    if actual != commit:
        raise RuntimeError(f"Baseline mismatch: expected {commit}, got {actual}")
    return destination
