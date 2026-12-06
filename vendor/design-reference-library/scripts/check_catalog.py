#!/usr/bin/env python3
"""Validate the AI-facing source and pattern indexes without network access."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from search_references import ROOT, load_json, validate


def main() -> int:
    parser = argparse.ArgumentParser(description="校验设计参考索引")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    errors: list[str] = []
    counts = {}
    for filename, collection in (("catalog.json", "entries"), ("patterns.json", "patterns")):
        path = ROOT / filename
        try:
            payload = load_json(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        errors.extend(validate(payload, collection, path))
        counts[collection] = len(payload.get(collection, []))
    adapters_path = ROOT / "adapters.json"
    if adapters_path.exists():
        try:
            payload = load_json(adapters_path)
            if payload.get("schema_version") != 1 or not isinstance(payload.get("adapters"), list):
                errors.append("adapters.json: schema_version 必须为 1，adapters 必须为数组")
            seen = set()
            for adapter in payload.get("adapters", []):
                if not isinstance(adapter, dict):
                    errors.append("adapters.json: 每个适配器必须是对象")
                    continue
                for field in ("id", "source_id", "type", "command", "license", "capabilities", "usage"):
                    if field not in adapter:
                        errors.append(f"{adapter.get('id', 'unknown')}: 缺少 {field}")
                if adapter.get("id") in seen:
                    errors.append(f"adapters.json: 重复 id {adapter.get('id')}")
                seen.add(adapter.get("id"))
                if not isinstance(adapter.get("command"), list) or not adapter["command"]:
                    errors.append(f"{adapter.get('id', 'unknown')}: command 必须是非空数组")
            counts["adapters"] = len(payload.get("adapters", []))
        except ValueError as exc:
            errors.append(str(exc))
    result = {"ok": not errors, "counts": counts, "errors": errors}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif errors:
        print("\n".join(errors))
    else:
        print(f"PASS：{counts}；字段、状态与引用结构有效")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
