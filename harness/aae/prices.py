from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULT = Path(__file__).with_name("prices.json")


def load_prices(path: str | os.PathLike | None = None) -> dict[str, dict]:
    """Model name -> {"input": $/1M, "output": $/1M, optional "upstream": name}."""
    p = Path(path or os.environ.get("AAE_PRICES") or DEFAULT)
    data = json.loads(p.read_text())
    return data["models"]


def cost_usd(price: dict, prompt_tokens: int, completion_tokens: int) -> float:
    return (prompt_tokens * price["input"] + completion_tokens * price["output"]) / 1_000_000
