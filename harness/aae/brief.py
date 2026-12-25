"""Load a brief folder: its config, data, schema and scorer."""
from __future__ import annotations

import importlib.util
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Brief:
    root: Path
    config: dict
    schema: dict
    _score_mod: object

    @classmethod
    def load(cls, root) -> "Brief":
        root = Path(root).resolve()
        config = json.loads((root / "brief.json").read_text())
        schema = json.loads((root / "schema.json").read_text())
        spec = importlib.util.spec_from_file_location(f"aae_score_{root.name.replace('-', '_')}", root / "score.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return cls(root, config, schema, mod)

    def load_rows(self, path=None) -> list[dict]:
        p = Path(path) if path else self.root / "data" / "dev.jsonl"
        if not p.is_absolute() and not p.exists():
            p = self.root / p
        return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]

    def score(self, preds, golds) -> dict:
        return self._score_mod.score(preds, golds)


def validate(obj, schema) -> str | None:
    """A small JSON Schema subset: type (incl. lists), required, enum,
    properties. Returns an error message, or None if valid."""
    types = schema.get("type")
    if types is not None:
        types = types if isinstance(types, list) else [types]
        ok = {
            "object": isinstance(obj, dict), "array": isinstance(obj, list),
            "string": isinstance(obj, str), "boolean": isinstance(obj, bool),
            "number": isinstance(obj, (int, float)) and not isinstance(obj, bool),
            "integer": isinstance(obj, int) and not isinstance(obj, bool), "null": obj is None,
        }
        if not any(ok.get(t, False) for t in types):
            return f"expected {'/'.join(types)}, got {type(obj).__name__}"
    if "enum" in schema and obj not in schema["enum"]:
        return f"{obj!r} not in {schema['enum']}"
    if isinstance(obj, dict):
        for k in schema.get("required", []):
            if k not in obj:
                return f"missing field {k!r}"
        for k, sub in schema.get("properties", {}).items():
            if k in obj:
                err = validate(obj[k], sub)
                if err:
                    return f"{k}: {err}"
    return None
