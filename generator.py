import json
import re
from pathlib import Path
from .llm import ChatClient


def _json_from_text(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
    return json.loads(text)


def make_task_spec(symbols: list[dict], client: ChatClient) -> dict:
    """Generate task proposal from AST evidence; deterministic fallback is for smoke/demo only."""
    if not client.enabled:
        return {
            "slug": "click-feature-task-demo",
            "title": "Add a focused, backward-compatible Click utility feature",
            "instruction": (
                "Inspect the existing Click utility APIs and implement a small, "
                "backward-compatible improvement to one public utility. Preserve "
                "existing behavior and add appropriate type annotations and documentation. "
                "The change must be suitable for inclusion in the Click library."
            ),
            "target_area": "src/click/utils.py",
            "difficulty": "medium",
            "tags": ["python", "click", "utility", "backward-compatibility"],
            "demo_mode": True,
        }
    prompt = {
        "repository": "pallets/click",
        "ast_evidence": symbols[:80],
        "requirements": [
            "Propose ONE concrete feature not already present in the listed public APIs.",
            "Keep scope small enough for a coding agent to implement in under 30 minutes.",
            "Return JSON with slug, title, instruction, target_area, difficulty, tags.",
            "Do not provide code, implementation steps, test names, or solution details.",
            "Do not propose a task that merely renames symbols or changes documentation only.",
        ],
    }
    raw = client.complete(
        "You design realistic, verifiable software engineering benchmark tasks. Return only valid JSON.",
        json.dumps(prompt),
    )
    spec = _json_from_text(raw)
    required = {"slug", "title", "instruction", "target_area", "difficulty", "tags"}
    if not required.issubset(spec):
        raise ValueError(f"Task proposal missing keys: {required - set(spec)}")
    return spec


def make_tests(spec: dict, symbols: list[dict], client: ChatClient) -> str:
    """First oracle call: tests only. The reference solution is not in this prompt."""
    context = {
        "task": spec,
        "ast_evidence": [s for s in symbols if s["file"] == spec["target_area"]][:50],
        "requirements": [
            "Write a complete pytest module as Python source code.",
            "Test externally observable behavior, edge cases, and backwards compatibility.",
            "Do not assume or inspect a reference implementation; none is provided.",
            "Tests must fail on the untouched baseline because the requested behavior is missing.",
            "Do not weaken assertions or test only for symbol/file existence.",
            "Return only JSON: {\"tests_py\": \"...\"}.",
        ],
    }
    raw = client.complete(
        "You are an independent benchmark test author. Create strong behavioral tests. Return only valid JSON.",
        json.dumps(context), temperature=0.1,
    )
    result = _json_from_text(raw)
    if not isinstance(result.get("tests_py"), str) or not result["tests_py"].strip():
        raise ValueError("Test generation returned empty tests_py")
    return result["tests_py"]


def make_solution(spec: dict, symbols: list[dict], client: ChatClient) -> str:
    """Second oracle call: patch only, after tests have already been authored."""
    context = {
        "task": spec,
        "ast_evidence": [s for s in symbols if s["file"] == spec["target_area"]][:50],
        "requirements": [
            "Implement the requested feature as a unified git diff against the pinned baseline.",
            "Use a/ and b/ paths in the diff; do not include markdown fences.",
            "Preserve existing public behavior and follow the repository's style.",
            "Do not change tests or weaken validation.",
            "Do not use network access or add unnecessary dependencies.",
            "Return only JSON: {\"solution_patch\": \"...\"}.",
        ],
    }
    raw = client.complete(
        "You are a senior Click maintainer implementing a focused feature. Return only valid JSON.",
        json.dumps(context), temperature=0.1,
    )
    result = _json_from_text(raw)
    patch = result.get("solution_patch")
    if not isinstance(patch, str) or not patch.lstrip().startswith("diff --git "):
        raise ValueError("Solution generation must return a unified git diff beginning with 'diff --git'")
    return patch


def make_tests_and_solution(spec: dict, symbols: list[dict], client: ChatClient) -> dict:
    """Orchestrate two independent model calls: tests first, solution second."""
    tests_py = make_tests(spec, symbols, client)
    solution_patch = make_solution(spec, symbols, client)
    return {
        "tests_py": tests_py,
        "solution_patch": solution_patch,
        # Never execute a model-provided shell command. The regression command is fixed.
        "regression_command": "pytest -q",
    }
