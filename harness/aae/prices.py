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


def cost_usd(price: dict, prompt_tokens: int, completion_tokens: int, cached_tokens: int = 0) -> float:
    """Cached prompt tokens are part of prompt_tokens. They're billed at "cached_input"
    when the price list has it, otherwise at the full input price."""
    cached = min(max(cached_tokens, 0), prompt_tokens) if "cached_input" in price else 0
    return ((prompt_tokens - cached) * price["input"] + cached * price.get("cached_input", 0.0)
            + completion_tokens * price["output"]) / 1_000_000
