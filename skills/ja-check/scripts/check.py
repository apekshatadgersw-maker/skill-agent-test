import json, sys
from pathlib import Path

def flatten(d, prefix=""):
    out = {}
    for k, v in d.items():
        key = f"{prefix}.{k}" if prefix else k
        out.update(flatten(v, key) if isinstance(v, dict) else {key: v})
    return out

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
en = flatten(json.loads((root / "messages/en.json").read_text(encoding="utf-8")))
ja = flatten(json.loads((root / "messages/ja.json").read_text(encoding="utf-8")))
missing = [{"key": k, "english": v} for k, v in en.items() if k not in ja]
print(json.dumps({"missing_count": len(missing), "missing": missing}, ensure_ascii=False, indent=2))