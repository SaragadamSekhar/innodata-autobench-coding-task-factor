from dataclasses import dataclass
import os

CLICK_URL = "https://github.com/pallets/click.git"
# Verified full commit SHA (Click main, 2026-11-16).
CLICK_BASELINE = "08b803cf32ceb2ae6a772c62d5da42757a897d44"

@dataclass(frozen=True)
class Settings:
    repo_url: str = CLICK_URL
    baseline: str = CLICK_BASELINE
    work_dir: str = ".work"
    output_dir: str = "tasks"
    model: str = "gpt-4o-mini"
    api_key: str | None = None
    base_url: str = "https://api.openai.com/v1"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            api_key=os.getenv("OPENAI_API_KEY") or None,
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        )
