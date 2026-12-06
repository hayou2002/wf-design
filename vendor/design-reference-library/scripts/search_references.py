#!/usr/bin/env python3
"""Search concrete design patterns, then source catalogs as fallback."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
VALID_STATUSES = {"verified", "reported", "caution", "pending_license", "unavailable"}


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取 {path.name}：{exc}") from exc


def validate(payload: dict, collection: str, source: Path) -> list[str]:
    errors: list[str] = []
    if payload.get("schema_version") != 1:
        errors.append(f"{source.name}: schema_version 必须为 1")
    entries = payload.get(collection)
    if not isinstance(entries, list):
        return [*errors, f"{source.name}: {collection} 必须是数组"]
    required = {"id", "kind", "categories", "status", "last_verified"}
    required.update({"name", "access", "ingest", "license", "tasks"} if collection == "entries" else {"title", "aliases", "problem", "references"})
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"{source.name}[{index}]: 必须是对象")
            continue
        missing = sorted(required - entry.keys())
        entry_id = str(entry.get("id") or f"index:{index}")
        if missing:
            errors.append(f"{entry_id}: 缺少 {', '.join(missing)}")
        if entry_id in seen:
            errors.append(f"重复 id：{entry_id}")
        seen.add(entry_id)
        if entry.get("status") not in VALID_STATUSES:
            errors.append(f"{entry_id}: status 不合法")
        for field in ("categories", "tasks", "aliases", "references", "verify", "decision_rules"):
            if field in entry and not isinstance(entry[field], list):
                errors.append(f"{entry_id}: {field} 必须是数组")
        for reference in entry.get("references", []):
            if not isinstance(reference, dict) or not {"name", "url", "role", "focus"} <= reference.keys():
                errors.append(f"{entry_id}: reference 缺少 name/url/role/focus")
    return errors


def query_terms(query: str) -> list[tuple[str, int, bool]]:
    terms: list[tuple[str, int, bool]] = []
    for token in query.casefold().split():
        terms.append((token, 5, True))
        if len(token) >= 2 and all("\u4e00" <= char <= "\u9fff" for char in token):
            terms.extend((token[index:index + 2], 1, False) for index in range(len(token) - 1))
    return terms


def score(entry: dict, query: str) -> tuple[int, int, int]:
    fields = [
        (entry.get("id", ""), 5), (entry.get("name", entry.get("title", "")), 5),
        (entry.get("kind", ""), 2), (entry.get("problem", ""), 3),
        (" ".join(entry.get("aliases", [])), 5),
        (" ".join(entry.get("categories", [])), 3),
        (" ".join(entry.get("tasks", [])), 4),
        (entry.get("notes", ""), 1),
        (" ".join(entry.get("decision_rules", [])), 2),
        (" ".join(entry.get("verify", [])), 2),
    ]
    total = exact_hits = partial_hits = 0
    for token, weight, exact in query_terms(query):
        hits = sum(field_weight for text, field_weight in fields if token in str(text).casefold())
        if hits:
            total += weight * hits
            if exact:
                exact_hits += 1
            else:
                partial_hits += 1
    return total, exact_hits, partial_hits


def search(entries: list[dict], query: str) -> list[dict]:
    ranked = []
    for entry in entries:
        total, exact_hits, partial_hits = score(entry, query)
        if exact_hits or partial_hits >= 2:
            ranked.append((total, entry.get("name", entry.get("title", "")), entry))
    ranked.sort(key=lambda row: (-row[0], row[1]))
    return [entry for _, _, entry in ranked]


def filter_entries(entries: list[dict], args: argparse.Namespace) -> list[dict]:
    result = entries
    if args.kind:
        result = [entry for entry in result if entry.get("kind") == args.kind]
    if args.category:
        result = [entry for entry in result if args.category in entry.get("categories", [])]
    if args.status:
        result = [entry for entry in result if entry.get("status") == args.status]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="检索具体设计模式；未命中时退到来源索引")
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--scope", choices=("auto", "patterns", "sources"), default="auto")
    parser.add_argument("--kind")
    parser.add_argument("--category")
    parser.add_argument("--status")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.limit < 1 or args.limit > 20:
        parser.error("--limit 必须在 1 到 20 之间")
    try:
        patterns = load_json(ROOT / "patterns.json")
        sources = load_json(ROOT / "catalog.json")
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    errors = validate(patterns, "patterns", ROOT / "patterns.json") + validate(sources, "entries", ROOT / "catalog.json")
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False, indent=2) if args.json else "\n".join(errors), file=sys.stderr)
        return 2

    result: dict = {"query": args.query, "scope": args.scope, "match_type": "none", "results": []}
    candidates: list[dict] = []
    if args.scope in {"auto", "patterns"}:
        candidates = filter_entries(patterns["patterns"], args)
        result["match_type"] = "pattern"
    if args.query:
        candidates = search(candidates, args.query)
        if not candidates and args.scope == "auto" and result["match_type"] == "pattern":
            candidates = search(filter_entries(sources["entries"], args), args.query)
            result["match_type"] = "source"
    else:
        if args.scope == "sources":
            candidates = filter_entries(sources["entries"], args)
            result["match_type"] = "source"
        candidates = sorted(candidates, key=lambda entry: entry.get("name", entry.get("title", "")))
    if not candidates:
        result["match_type"] = "none"
    result["results"] = candidates[:args.limit]
    result["returned"] = len(result["results"])
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if not candidates:
            print("没有匹配的具体参考；请换用组件名、用户任务或交互状态。")
        for entry in result["results"]:
            print(f"[{result['match_type']}] {entry.get('title', entry.get('name'))} ({entry['id']})")
            if "problem" in entry:
                print(f"  问题：{entry['problem']}")
                for reference in entry.get("references", [])[:3]:
                    print(f"  - {reference['name']}：{reference['focus']}\n    {reference['url']}")
            else:
                print(f"  来源：{entry.get('homepage', entry.get('source', ''))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

