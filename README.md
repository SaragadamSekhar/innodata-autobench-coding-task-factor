# AutoBench — Innodata Coding Task Factory

A Python hybrid pipeline for generating Harbor coding-agent evaluation tasks from the official Click repository.

## Architecture

1. **Repository pinning:** clones `pallets/click` and checks out a fixed, full commit SHA.
2. **AST analysis:** extracts public classes/functions, signatures, file paths, and docstrings.
3. **Task proposal:** an LLM receives compact AST evidence and writes only the natural-language feature request.
4. **Independent oracle generation:** separate LLM calls generate behavioral pytest tests first and the reference patch second. Neither generation call is combined with task proposal.
5. **Harbor packaging:** writes `instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/solve.sh`, and `tests/test.sh`.
6. **Validation:** Docker runs RED (tests fail on baseline), GREEN (solution applied and tests pass), and REGRESSION (upstream test suite).

## Requirements

- Python 3.11+
- Git
- Docker Desktop / Docker Engine
- Harbor 0.25.x for Harbor-native execution
- An OpenAI-compatible chat-completions API key or local Ollama OpenAI-compatible endpoint for full generation

## Setup (Windows PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
```

Set the environment variables in the current PowerShell session (example using a local Ollama server):

```powershell
$env:OPENAI_API_KEY = "ollama"
$env:OPENAI_MODEL = "qwen2.5-coder:7b"
$env:OPENAI_BASE_URL = "http://localhost:11434/v1"

# Or use a compatible hosted API by supplying its key, model, and base URL.
```

## Run

First inspect the repository and AST output:

```powershell
autobench analyze
```

Generate a task:

```powershell
autobench generate
```

Generate and run Docker validation:

```powershell
autobench generate --validate
```

Generated Harbor tasks are written to `tasks/`.

## Important limitations of this prototype

- Without `OPENAI_API_KEY`, the analyzer works but the pipeline deliberately stops before creating a fake benchmark task. A deterministic demo task proposal is not treated as a valid generated task.
- LLM-generated patches and tests are untrusted. Review them and run only inside the resource-limited Docker sandbox. The prototype disables network access during validation.
- A generated task is accepted only if RED, GREEN, and REGRESSION all pass. A failed gate means the task must be revised, not reported as validated.
- Confirm the required Harbor v0.25.x schema and run `harbor tasks check <task-path>` before final submission.

## Baseline

Repository: https://github.com/pallets/click

Pinned commit: `08b803cf32ceb2ae6a772c62d5da42757a897d44` (verified from the Click GitHub commit page; Python 3.11 cleanups, 2026-11-16).
