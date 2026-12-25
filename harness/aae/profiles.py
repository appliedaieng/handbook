"""Per-run caps (gateway_profiles.json) turned into a GatewayConfig."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT = Path(__file__).with_name("gateway_profiles.json")


def load_profiles(path: str | Path | None = None) -> dict:
    return json.loads(Path(path or DEFAULT).read_text())


def resolve(profile: str = "byok", provider: str | None = None, prices: dict | None = None,
            brief_caps: dict | None = None, path: str | Path | None = None) -> dict:
    """Return the caps for one run: budget_usd, max_calls, max_output_tokens,
    allowed_models (list or None) and upstream_base_url (or None).

    A brief's own caps (from its config.json "caps") can only make a run
    stricter, never looser."""
    data = load_profiles(path)
    if profile not in data["profiles"]:
        raise ValueError(f"unknown profile {profile!r}")
    p = data["profiles"][profile]
    if p.get("enabled") is False:
        raise ValueError(f"profile {profile!r} is switched off")
    caps = {"budget_usd": float(p["budget_usd"]), "max_calls": p.get("max_calls"),
            "max_output_tokens": int(p["max_output_tokens"])}
    for k, v in (brief_caps or {}).items():
        if k in caps and v is not None:
            caps[k] = v if caps[k] is None else min(caps[k], v)

    models = p.get("models", "all")
    allowed = None if models == "all" else list(models)
    if provider:
        if provider not in data["providers"]:
            raise ValueError(f"unknown provider {provider!r}")
        of_provider = [m for m, pr in (prices or {}).items() if pr.get("provider") == provider]
        allowed = of_provider if allowed is None else [m for m in allowed if m in of_provider]
    caps["allowed_models"] = allowed
    caps["upstream_base_url"] = data["providers"][provider]["base_url"] if provider else None
    return caps
