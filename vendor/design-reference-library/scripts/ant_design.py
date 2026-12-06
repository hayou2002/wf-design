#!/usr/bin/env python3
"""Build and query a local Ant Design reference index from the official CLI."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
from datetime import date, datetime, timezone
from pathlib import Path

from search_references import search


ROOT = Path(__file__).resolve().parent.parent
CACHE_ROOT = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "codex" / "design-reference-library" / "ant-design"
RAW = CACHE_ROOT / "raw"
INDEX = CACHE_ROOT / "index.json"
ANCHORS_REL = "raw/page-anchors.json"
PILOT = {
    "Table": "row-selection-and-operation",
    "Drawer": "basic-right",
    "Form": "basic",
}
DEMO_TAG = re.compile(r'<code\s+src="\./demo/(?P<name>[^"]+?)\.(?:tsx|ts|jsx|js)"[^>]*>(?P<title>[^<]+)</code>')
HEADING = re.compile(r"^##\s+(?P<title>[^{#\n]+?)\s*(?:\{#[^}]+\})?\s*$", re.MULTILINE)
VERSION = re.compile(r"^\d+\.\d+\.\d+$")
SECRET_PATTERNS = {
    "openai_style_key": re.compile(r"\b(?:sk|pk)_[A-Za-z0-9]{16,}"),
    "github_token": re.compile(r"\b(?:ghp|gho|ghs)_[A-Za-z0-9]{20,}"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "assigned_secret": re.compile(r"(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[\"']?\s*[:=]\s*[\"'][A-Za-z0-9_\-]{16,}[\"']"),
}
ENTRY_KEYS = {
    "id", "name", "title", "kind", "categories", "aliases", "problem", "tasks",
    "decision_rules", "verify", "references", "status", "last_verified", "source", "content",
}
SOURCE_KEYS = {
    "adapter", "type", "package", "cli_version", "antd_version", "repository", "license",
    "license_url", "license_source", "docs_lang", "docs_url", "demo_url", "demo_anchor",
    "demo_anchor_source", "demo_anchor_verified_at", "fetched_at", "files",
    "doc_text_sha256", "demo_code_sha256",
}
REFERENCE_KEYS = {"name", "url", "role", "focus", "license"}
QUERY_EXPECTATIONS = [
    ("表格 批量操作", "antd-table"),
    ("抽屉 表单", "antd-drawer"),
    ("表单 校验", "antd-form"),
    ("row selection", "antd-table"),
    ("视频播放器", None),
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today() -> str:
    return date.today().isoformat()


def load_adapter() -> dict:
    payload = json.loads((ROOT / "adapters.json").read_text(encoding="utf-8"))
    adapter = next(item for item in payload["adapters"] if item["id"] == "ant-design")
    if not adapter.get("command"):
        raise RuntimeError("adapters.json 缺少 ant-design 命令行定义")
    return adapter


def read_json(path: Path) -> dict | list:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def resolve_executable(candidates: tuple[str, ...], label: str) -> str:
    for name in candidates:
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError(f"未找到 {label}；需要 Node.js 20+ 与 npm")


def npx_executable() -> str:
    if os.name == "nt":
        return resolve_executable(("npx.cmd", "npx.exe", "npx"), "npx")
    return resolve_executable(("npx",), "npx")


def run_cli(arguments: list[str], adapter: dict | None = None, timeout: int = 180) -> str:
    adapter = adapter or load_adapter()
    command = [npx_executable(), *adapter["command"][1:], *arguments]
    environment = os.environ.copy()
    environment.update(adapter.get("environment", {}))
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=environment,
        timeout=timeout,
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()[:400]
        raise RuntimeError(f"官方 Ant Design CLI 失败（{' '.join(arguments)}）：{detail}")
    return result.stdout


def run_npm(arguments: list[str], timeout: int = 90) -> str:
    candidates = ("npm.cmd", "npm.exe", "npm") if os.name == "nt" else ("npm",)
    result = subprocess.run(
        [resolve_executable(candidates, "npm"), *arguments],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip()[:300])
    return result.stdout


def parse_cli_json(stdout: str, arguments: list[str]) -> dict | list:
    try:
        return json.loads(stdout.lstrip("\ufeff"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"官方 CLI 未返回有效 JSON（{' '.join(arguments)}）") from exc


def cache_raw(relative: str, text: str, command: list[str]) -> dict:
    path = CACHE_ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    path.write_bytes(data)
    record = {
        "path": relative.replace("\\", "/"),
        "sha256": sha256_bytes(data),
        "bytes": len(data),
        "fetched_at": now_iso(),
        "command": command,
    }
    write_json(path.with_name(path.name + ".meta.json"), record)
    return record


def fetch_json(relative: str, arguments: list[str], adapter: dict) -> tuple[dict | list, dict]:
    stdout = run_cli(arguments, adapter)
    record = cache_raw(relative, stdout, ["antd", *arguments])
    return parse_cli_json(stdout, arguments), record


def record_for(relative: str) -> dict:
    meta_path = CACHE_ROOT / (relative + ".meta.json")
    if not meta_path.exists():
        raise RuntimeError(f"缓存缺少元数据：{relative}")
    record = read_json(meta_path)
    if not isinstance(record, dict):
        raise RuntimeError(f"缓存元数据格式异常：{relative}")
    return record


def cached_json(relative: str) -> dict | list:
    return read_json(CACHE_ROOT / relative)


def fetch_bundle(components: list[str], adapter: dict) -> dict:
    cli_version = run_cli(["--cli-version"], adapter).strip()
    cli_record = cache_raw("raw/cli-version.txt", cli_version + "\n", ["antd", "--cli-version"])

    try:
        npm_meta = json.loads(run_npm(["view", adapter["package"], "license", "version", "repository.url", "homepage", "--json"]))
        npm_record: dict | None = cache_raw(
            "raw/npm-meta.json",
            json.dumps(npm_meta, ensure_ascii=False, indent=2) + "\n",
            ["npm", "view", adapter["package"], "license", "version", "repository.url", "homepage", "--json"],
        )
    except (RuntimeError, ValueError, subprocess.TimeoutExpired):
        npm_meta = None
        npm_record = None

    listing, list_record = fetch_json("raw/list.json", ["list", "--format", "json"], adapter)
    if not isinstance(listing, list):
        raise RuntimeError("官方 list 返回的不是组件数组")
    changelog, _ = fetch_json("raw/changelog.json", ["changelog", "--format", "json"], adapter)
    design_md, design_record = fetch_json("raw/design-md.json", ["design.md", "--format", "json"], adapter)

    fetched = {}
    for name in components:
        component = next(
            (item for item in listing if item["name"].casefold() == name.casefold() or item.get("nameZh") == name),
            None,
        )
        if not component:
            raise RuntimeError(f"官方组件目录中没有：{name}")
        canonical = component["name"]
        slug = canonical.casefold()
        doc, doc_record = fetch_json(f"raw/doc/{slug}-zh.json", ["doc", canonical, "--lang", "zh", "--format", "json"], adapter)
        demos, demos_record = fetch_json(f"raw/demos/{slug}.json", ["demo", canonical, "--format", "json"], adapter)
        if not isinstance(demos, dict) or not demos.get("demos"):
            raise RuntimeError(f"{canonical} 没有官方 Demo 列表")
        demo_name = PILOT.get(canonical)
        if not demo_name:
            raise RuntimeError(f"未为该组件选择 Demo：{canonical}")
        if demo_name not in {item["name"] for item in demos["demos"]}:
            raise RuntimeError(f"{canonical} 的官方 Demo 中没有 {demo_name}")
        demo, demo_record = fetch_json(
            f"raw/demo/{slug}-{demo_name}.json",
            ["demo", canonical, demo_name, "--format", "json"],
            adapter,
        )
        fetched[canonical] = {
            "doc": doc,
            "doc_record": doc_record,
            "demos": demos,
            "demos_record": demos_record,
            "demo": demo,
            "demo_record": demo_record,
            "demo_name": demo_name,
        }

    return {
        "cli_version": cli_version,
        "cli_record": cli_record,
        "npm_meta": npm_meta,
        "npm_record": npm_record,
        "listing": listing,
        "list_record": list_record,
        "changelog": changelog,
        "design_md": design_md,
        "design_record": design_record,
        "components": fetched,
        "page_anchors": load_page_anchors(),
    }


def cached_bundle(components: list[str]) -> dict:
    cli_version = (CACHE_ROOT / "raw/cli-version.txt").read_text(encoding="utf-8").strip()
    npm_relative = "raw/npm-meta.json"
    npm_meta = cached_json(npm_relative) if (CACHE_ROOT / npm_relative).exists() else None
    fetched = {}
    for name in components:
        canonical = name
        slug = canonical.casefold()
        demo_name = PILOT[canonical]
        doc_relative = f"raw/doc/{slug}-zh.json"
        demos_relative = f"raw/demos/{slug}.json"
        demo_relative = f"raw/demo/{slug}-{demo_name}.json"
        fetched[canonical] = {
            "doc": cached_json(doc_relative),
            "doc_record": record_for(doc_relative),
            "demos": cached_json(demos_relative),
            "demos_record": record_for(demos_relative),
            "demo": cached_json(demo_relative),
            "demo_record": record_for(demo_relative),
            "demo_name": demo_name,
        }
    return {
        "cli_version": cli_version,
        "cli_record": record_for("raw/cli-version.txt"),
        "npm_meta": npm_meta,
        "npm_record": record_for(npm_relative) if npm_meta else None,
        "listing": cached_json("raw/list.json"),
        "list_record": record_for("raw/list.json"),
        "changelog": cached_json("raw/changelog.json"),
        "design_md": cached_json("raw/design-md.json"),
        "design_record": record_for("raw/design-md.json"),
        "components": fetched,
        "page_anchors": load_page_anchors(),
    }


def demo_titles(doc_text: str) -> dict[str, str]:
    return {match.group("name"): match.group("title").strip() for match in DEMO_TAG.finditer(doc_text)}


def doc_headings(doc_text: str) -> list[str]:
    return [match.group("title").strip() for match in HEADING.finditer(doc_text)]


def component_docs_url(component: str) -> str:
    return f"https://ant.design/components/{component.casefold()}-cn"


def load_page_anchors() -> dict | None:
    path = CACHE_ROOT / ANCHORS_REL
    if not path.exists():
        return None
    payload = read_json(path)
    return payload if isinstance(payload, dict) and payload.get("schema_version") == 1 else None


def optional_record(relative: str) -> dict | None:
    path = CACHE_ROOT / relative
    if not path.exists():
        return None
    record = record_for(relative)
    record["sha256"] = sha256_bytes(path.read_bytes())
    record["bytes"] = path.stat().st_size
    return record


def demo_anchor(bundle: dict, component: str, demo_name: str) -> tuple[str, str, str | None]:
    info = ((bundle.get("page_anchors") or {}).get("entries") or {}).get(component)
    if info and info.get("demo_name") == demo_name and info.get("demo_anchor"):
        return info["demo_anchor"], "playwright", info.get("verified_at")
    return f"{component.casefold()}-demo-{demo_name}", "pattern_unverified", None


def latest_antd_version(changelog: dict | list, fallback: str) -> str:
    if isinstance(changelog, dict):
        latest = changelog.get("latest")
        if isinstance(latest, list) and latest and isinstance(latest[0], dict):
            version = str(latest[0].get("version") or "")
            if VERSION.match(version):
                return version
    return fallback


def design_doc_version(design_md: dict) -> str | None:
    doc = design_md.get("doc", "") if isinstance(design_md, dict) else ""
    match = re.search(r"^version:\s*(.+)$", doc, re.MULTILINE)
    return match.group(1).strip() if match else None


def normalized_entry(component: dict, data: dict, adapter: dict, bundle: dict) -> dict:
    name = component["name"]
    slug = name.casefold()
    docs_url = component_docs_url(name)
    anchor, anchor_source, anchor_verified_at = demo_anchor(bundle, name, data["demo_name"])
    demo_url = f"{docs_url}#{anchor}"
    anchor_prefix = "components-" if anchor.startswith("components-") else ""
    doc_text = data["doc"]["doc"]
    titles = demo_titles(doc_text)
    headings = doc_headings(doc_text)
    demo = data["demo"]
    selected_title = titles.get(data["demo_name"]) or demo.get("title", "")
    available = [
        {
            "name": item["name"],
            "title_zh": titles.get(item["name"], ""),
            "url": f"{docs_url}#{anchor_prefix}{slug}-demo-{item['name']}",
        }
        for item in data["demos"]["demos"]
    ]
    tasks = [item["title_zh"] for item in available if item["title_zh"]]
    tasks += [item["name"] for item in available]
    tasks += [heading for heading in headings if heading not in {"API", "代码演示", "设计指引"}]
    aliases = [name, component.get("nameZh", ""), slug, f"antd {name}", f"antd {component.get('nameZh', '')}"]
    license_source = "npm view + adapters.json" if bundle.get("npm_meta") else "adapters.json"
    fetched_at = data["doc_record"]["fetched_at"]
    npm_meta = bundle.get("npm_meta") or {}

    return {
        "id": f"antd-{slug}",
        "name": name,
        "title": f"Ant Design {name}（{component.get('nameZh', '')}）",
        "kind": "component",
        "categories": [component.get("category", "Other")],
        "aliases": list(dict.fromkeys(item for item in aliases if item)),
        "problem": component.get("descriptionZh") or component.get("description", ""),
        "tasks": list(dict.fromkeys(item for item in tasks if item)),
        "decision_rules": [],
        "verify": [
            "以项目实际 antd 版本复核 props、受控状态与事件签名",
            "打开官方 Demo 核对当前版本的真实交互与空态/边界状态",
            "参考组件行为，不复制 Ant Design 品牌视觉作为项目默认风格",
        ],
        "references": [
            {
                "name": f"Ant Design {name} 官方中文文档（{component.get('nameZh', '')}）",
                "url": docs_url,
                "role": "implementation_example",
                "focus": "官方适用场景、API、代码演示与设计指引",
                "license": "MIT",
            },
            {
                "name": f"Ant Design {name} 官方示例：{selected_title}",
                "url": demo_url,
                "role": "implementation_example",
                "focus": demo.get("description") or selected_title,
                "license": "MIT",
                **({"verified_at": anchor_verified_at[:10]} if anchor_verified_at else {}),
            },
        ],
        "status": "verified",
        "last_verified": today(),
        "source": {
            "adapter": adapter["id"],
            "type": adapter["type"],
            "package": adapter["package"],
            "cli_version": bundle["cli_version"],
            "antd_version": latest_antd_version(bundle["changelog"], bundle["cli_version"]),
            "repository": adapter["repository"],
            "license": adapter["license"],
            "license_url": adapter.get("license_url", ""),
            "license_source": license_source,
            "npm_version": npm_meta.get("version"),
            "docs_lang": "zh",
            "docs_url": docs_url,
            "demo_url": demo_url,
            "demo_anchor": anchor,
            "demo_anchor_source": anchor_source,
            "demo_anchor_verified_at": anchor_verified_at,
            "fetched_at": fetched_at,
            "files": [data["doc_record"], data["demos_record"], data["demo_record"]],
            "doc_text_sha256": sha256_text(doc_text),
            "demo_code_sha256": sha256_text(demo.get("code", "")),
            "headings": headings,
        },
        "content": {
            "summary": doc_text.split("## 代码演示", 1)[0].strip(),
            "selected_demo": {
                "name": data["demo_name"],
                "title_zh": selected_title,
                "title_en": demo.get("title"),
                "description": demo.get("description"),
                "url": demo_url,
                "code_lines": len(demo.get("code", "").splitlines()),
                "code_sha256": sha256_text(demo.get("code", "")),
            },
            "available_demos": available,
        },
    }


def build_index(bundle: dict, adapter: dict, component_names: list[str]) -> dict:
    listing_by_name = {item["name"]: item for item in bundle["listing"]}
    entries = []
    for name in component_names:
        component = listing_by_name.get(name)
        if not component:
            raise RuntimeError(f"组件目录中缺少 {name}；请重新同步")
        entries.append(normalized_entry(component, bundle["components"][name], adapter, bundle))
    entries.sort(key=lambda entry: entry["id"])
    anchor_record = optional_record(ANCHORS_REL)
    return {
        "schema_version": 1,
        "kind": "component_index",
        "adapter": {
            "id": adapter["id"],
            "type": adapter["type"],
            "package": adapter["package"],
            "cli_version": bundle["cli_version"],
            "antd_version": latest_antd_version(bundle["changelog"], bundle["cli_version"]),
            "repository": adapter["repository"],
            "license": adapter["license"],
            "license_url": adapter.get("license_url", ""),
            "docs_lang": "zh",
            "cache": adapter.get("cache", ""),
            "generated_at": now_iso(),
            "design_doc": {
                "path": bundle["design_record"]["path"],
                "sha256": bundle["design_record"]["sha256"],
                "bytes": bundle["design_record"]["bytes"],
                "spec_version": design_doc_version(bundle["design_md"]),
            },
            "npm_metadata": bundle["npm_record"]["path"] if bundle.get("npm_record") else None,
            "page_anchors": {
                "path": anchor_record["path"],
                "sha256": anchor_record["sha256"],
                "bytes": anchor_record["bytes"],
                "generated_at": (bundle.get("page_anchors") or {}).get("generated_at"),
            } if anchor_record and bundle.get("page_anchors") else None,
        },
        "discovery": {
            "total": len(bundle["listing"]),
            "selected": component_names,
            "file": bundle["list_record"]["path"],
            "sha256": bundle["list_record"]["sha256"],
            "fetched_at": bundle["list_record"]["fetched_at"],
        },
        "entries": entries,
    }


def load_index() -> dict:
    if not INDEX.exists():
        raise RuntimeError(f"尚未建立索引：{INDEX}；先运行 sync")
    return read_json(INDEX)


def entry_problems(entry: dict, meta: dict) -> list[str]:
    if not isinstance(entry, dict):
        return ["条目不是对象"]
    source = entry.get("source") or {}
    if ENTRY_KEYS - entry.keys() or SOURCE_KEYS - source.keys():
        return ["条目结构不完整"]
    if (
        source.get("package") != meta.get("package")
        or source.get("cli_version") != meta.get("cli_version")
        or source.get("antd_version") != meta.get("antd_version")
    ):
        return ["版本与本次同步的索引头不一致"]
    problems = []
    for record in source.get("files", []):
        path = CACHE_ROOT / str(record.get("path", ""))
        if not path.is_file():
            problems.append(f"缓存文件缺失 {record.get('path')}")
            continue
        data = path.read_bytes()
        if len(data) != record.get("bytes") or sha256_bytes(data) != record.get("sha256"):
            problems.append(f"缓存文件已变化 {record.get('path')}")
    return problems


def merge_scoped_index(index: dict, previous: dict, requested: list[str]) -> dict:
    """组件级 sync 只替换本次同步的组件，其余可核验的试点条目原样保留。"""
    meta = index["adapter"]
    retained: list[dict] = []
    dropped: list[dict] = []
    for entry in previous.get("entries") or []:
        name = str(entry.get("name", "")) if isinstance(entry, dict) else ""
        if name in requested:
            continue
        if name not in PILOT:
            dropped.append({"name": name, "reason": "不在试点范围"})
            continue
        problems = entry_problems(entry, meta)
        if problems:
            dropped.append({"name": name, "reason": "；".join(problems)})
            continue
        retained.append(entry)
    entries = sorted(index["entries"] + retained, key=lambda item: item["id"])
    index["entries"] = entries
    index["discovery"]["selected"] = sorted(entry["name"] for entry in entries)
    return {"retained": [entry["name"] for entry in retained], "dropped": dropped}


def trimmed_result(entry: dict) -> dict:
    return {
        "id": entry["id"],
        "title": entry["title"],
        "problem": entry["problem"],
        "categories": entry["categories"],
        "references": entry["references"],
        "selected_demo": entry["content"]["selected_demo"],
        "source": {
            "package": entry["source"]["package"],
            "license": entry["source"]["license"],
            "antd_version": entry["source"]["antd_version"],
            "fetched_at": entry["source"]["fetched_at"],
        },
    }


def query_index(text: str, limit: int = 3) -> dict:
    entries = load_index()["entries"]
    matches = search(entries, text)[:limit]
    return {
        "query": text,
        "match_type": "component" if matches else "none",
        "returned": len(matches),
        "results": [trimmed_result(entry) for entry in matches],
        "note": "结果来自官方 CLI 数据；链接与源码已缓存校验，页面交互需按项目版本另行核实。",
    }


def scan_credentials(paths: list[Path]) -> list[str]:
    findings = []
    for path in paths:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                findings.append(f"{path.relative_to(CACHE_ROOT).as_posix()}:{label}")
    return findings


def verify_index(adapter: dict) -> dict:
    errors: list[str] = []
    query_checks = []
    hash_checks = 0
    file_checks = 0

    if not INDEX.exists():
        return {"ok": False, "errors": [f"索引不存在：{INDEX}"], "query_checks": []}
    index = load_index()
    if index.get("schema_version") != 1:
        errors.append("schema_version 必须为 1")
    meta = index.get("adapter", {})
    for key in ("id", "type", "package", "cli_version", "antd_version", "repository", "license", "license_url", "docs_lang", "generated_at", "design_doc", "page_anchors"):
        if key not in meta:
            errors.append(f"adapter 缺少 {key}")
    if meta.get("id") != adapter["id"]:
        errors.append("adapter.id 与 adapters.json 不一致")
    if meta.get("package") != adapter["package"]:
        errors.append("adapter.package 与 adapters.json 不一致")
    if meta.get("license") != "MIT" or adapter.get("license") != "MIT":
        errors.append("许可证必须为 MIT")
    if not VERSION.match(str(meta.get("cli_version", ""))):
        errors.append("cli_version 不是有效版本号")
    if not VERSION.match(str(meta.get("antd_version", ""))):
        errors.append("antd_version 不是有效版本号")
    if "github.com/ant-design/ant-design-cli" not in str(meta.get("repository", "")):
        errors.append("repository 不是官方 ant-design-cli 仓库")
    if str(meta.get("design_doc", {}).get("path", "")) and not (CACHE_ROOT / meta["design_doc"]["path"]).exists():
        errors.append("design.md 缓存文件不存在")

    npm_path = meta.get("npm_metadata")
    if npm_path:
        npm_file = CACHE_ROOT / npm_path
        if npm_file.exists():
            npm_meta = read_json(npm_file)
            if npm_meta.get("license") != "MIT":
                errors.append("npm 元数据许可证不是 MIT")
            normalized = str(npm_meta.get("repository.url", "")).replace("git+", "").removesuffix(".git")
            if normalized and normalized != str(adapter["repository"]).removesuffix(".git"):
                errors.append("npm 元数据仓库地址与 adapters.json 不一致")

    anchors_meta = meta.get("page_anchors")
    anchors_payload = None
    if not anchors_meta:
        errors.append("adapter 缺少页面锚点验证；先运行 scripts/ant_design_preview.py")
    else:
        anchors_file = CACHE_ROOT / anchors_meta.get("path", "")
        if not anchors_file.exists():
            errors.append("页面锚点缓存不存在")
        else:
            data = anchors_file.read_bytes()
            if sha256_bytes(data) != anchors_meta.get("sha256") or len(data) != anchors_meta.get("bytes"):
                errors.append("页面锚点缓存哈希不一致")
            else:
                hash_checks += 1
                anchors_payload = read_json(anchors_file)
                if set((anchors_payload.get("entries") or {}).keys()) != set(PILOT):
                    errors.append("页面锚点未覆盖全部试点组件")

    entries = index.get("entries", [])
    if not isinstance(entries, list) or not entries:
        errors.append("entries 必须是非空数组")
        entries = []
    if len(entries) != len(PILOT):
        errors.append(f"条目数应为 {len(PILOT)}，实际 {len(entries)}")
    discovery = index.get("discovery", {})
    if not discovery.get("total"):
        errors.append("discovery.total 缺失")
    list_file = CACHE_ROOT / discovery.get("file", "")
    if not list_file.exists():
        errors.append("组件发现缓存不存在")
    elif sha256_bytes(list_file.read_bytes()) != discovery.get("sha256"):
        errors.append("组件发现缓存哈希不一致")
    else:
        hash_checks += 1

    names = {entry.get("name") for entry in entries}
    if names != set(PILOT):
        errors.append(f"条目组件应为 {sorted(PILOT)}，实际 {sorted(names)}")

    for entry in entries:
        entry_id = entry.get("id", "?")
        missing = sorted(ENTRY_KEYS - entry.keys())
        if missing:
            errors.append(f"{entry_id}: 缺少 {', '.join(missing)}")
            continue
        if entry["id"] != f"antd-{str(entry['name']).casefold()}":
            errors.append(f"{entry_id}: id 与组件名不一致")
        if entry["status"] not in {"verified", "reported", "caution", "pending_license", "unavailable"}:
            errors.append(f"{entry_id}: status 不合法")
        if not VERSION.match(str(entry["last_verified"]).replace("-", ".")):
            errors.append(f"{entry_id}: last_verified 不是日期")
        for field in ("aliases", "categories", "tasks", "verify", "references"):
            if not isinstance(entry[field], list) or not entry[field]:
                errors.append(f"{entry_id}: {field} 必须是非空数组")
        if not entry["problem"]:
            errors.append(f"{entry_id}: problem 为空")

        source = entry["source"]
        missing = sorted(SOURCE_KEYS - source.keys())
        if missing:
            errors.append(f"{entry_id}: source 缺少 {', '.join(missing)}")
            continue
        if source["license"] != "MIT" or not source["license_url"].startswith("https://"):
            errors.append(f"{entry_id}: 许可证元数据不完整")
        if source["package"] != adapter["package"]:
            errors.append(f"{entry_id}: package 与 adapters.json 不一致")
        if source["cli_version"] != meta.get("cli_version") or source["antd_version"] != meta.get("antd_version"):
            errors.append(f"{entry_id}: 版本与索引头不一致")
        docs_url = source["docs_url"]
        expected_prefix = f"https://ant.design/components/{entry['name'].casefold()}-cn"
        if docs_url != expected_prefix:
            errors.append(f"{entry_id}: 文档 URL 不是官方中文页")
        if source["demo_url"] != f"{docs_url}#{source['demo_anchor']}":
            errors.append(f"{entry_id}: Demo URL 与锚点不一致")
        verified_anchor = ((anchors_payload or {}).get("entries") or {}).get(entry["name"], {}).get("demo_anchor")
        if verified_anchor and source["demo_anchor"] != verified_anchor:
            errors.append(f"{entry_id}: Demo 锚点与 Playwright 验证结果不一致")
        if verified_anchor and source["demo_anchor_source"] != "playwright":
            errors.append(f"{entry_id}: Demo 锚点未标记为页面验证来源")
        if verified_anchor and not source["demo_anchor_verified_at"]:
            errors.append(f"{entry_id}: 缺少 Demo 锚点验证时间")

        references = entry["references"]
        if len(references) < 2:
            errors.append(f"{entry_id}: 至少需要文档和 Demo 两个参考")
        for reference in references:
            if not isinstance(reference, dict) or not REFERENCE_KEYS <= reference.keys():
                errors.append(f"{entry_id}: reference 缺少 name/url/role/focus/license")
                continue
            if not reference["url"].startswith("https://ant.design/"):
                errors.append(f"{entry_id}: reference 不是 ant.design 官方链接")
            if reference["license"] != "MIT":
                errors.append(f"{entry_id}: reference 许可证不是 MIT")
        urls = {reference.get("url") for reference in references}
        if docs_url not in urls or source["demo_url"] not in urls:
            errors.append(f"{entry_id}: references 未覆盖文档页和 Demo 深链")

        for record in source["files"]:
            file_checks += 1
            path = CACHE_ROOT / record["path"]
            if not path.exists():
                errors.append(f"{entry_id}: 缓存文件不存在 {record['path']}")
                continue
            data = path.read_bytes()
            if len(data) != record["bytes"]:
                errors.append(f"{entry_id}: {record['path']} 字节数不一致")
            if sha256_bytes(data) != record["sha256"]:
                errors.append(f"{entry_id}: {record['path']} 哈希不一致")
                continue
            hash_checks += 1
            meta_file = path.with_name(path.name + ".meta.json")
            if not meta_file.exists():
                errors.append(f"{entry_id}: 缺少元数据 {record['path']}.meta.json")
            else:
                cached_meta = read_json(meta_file)
                if cached_meta.get("sha256") != record["sha256"] or cached_meta.get("bytes") != record["bytes"]:
                    errors.append(f"{entry_id}: 元数据与文件记录不一致 {record['path']}")
                if not cached_meta.get("command"):
                    errors.append(f"{entry_id}: 元数据缺少命令记录 {record['path']}")

        doc_record = next((item for item in source["files"] if "/doc/" in item["path"]), None)
        demo_record = next((item for item in source["files"] if "/demo/" in item["path"]), None)
        if doc_record:
            doc_payload = cached_json(doc_record["path"])
            if sha256_text(doc_payload.get("doc", "")) != source["doc_text_sha256"]:
                errors.append(f"{entry_id}: 中文文档内容哈希不一致")
            else:
                hash_checks += 1
        if demo_record:
            demo_payload = cached_json(demo_record["path"])
            if sha256_text(demo_payload.get("code", "")) != source["demo_code_sha256"]:
                errors.append(f"{entry_id}: Demo 源码哈希不一致")
            else:
                hash_checks += 1
            if entry["content"]["selected_demo"]["name"] != demo_payload.get("demo"):
                errors.append(f"{entry_id}: selected_demo 与缓存源码不一致")
            if not demo_payload.get("code"):
                errors.append(f"{entry_id}: 缺少官方 Demo 源码")
        if not entry["content"].get("available_demos"):
            errors.append(f"{entry_id}: 缺少可用 Demo 列表")
        if entry["content"]["selected_demo"]["name"] not in {item["name"] for item in entry["content"]["available_demos"]}:
            errors.append(f"{entry_id}: selected_demo 不在 available_demos 中")

    if CACHE_ROOT.resolve().is_relative_to(ROOT.resolve()):
        errors.append("缓存目录不得位于 Git 仓库内")

    scan_targets = sorted(RAW.rglob("*.json")) + sorted(RAW.rglob("*.txt")) + [INDEX]
    findings = scan_credentials(scan_targets)
    if findings:
        errors.extend(f"疑似凭据内容：{item}" for item in findings)

    for text, expected in QUERY_EXPECTATIONS:
        result = query_index(text, 3)
        top = result["results"][0]["id"] if result["results"] else None
        passed = top == expected
        query_checks.append({"query": text, "expected": expected, "top": top, "ok": passed})
        if not passed:
            errors.append(f"查询行为异常：“{text}”期望 {expected}，实际 {top}")

    return {
        "ok": not errors,
        "checked": {
            "entries": len(entries),
            "files": file_checks,
            "hashes": hash_checks,
            "queries": len(query_checks),
            "credential_scans": len(scan_targets),
            "anchors": len(((anchors_payload or {}).get("entries") or {})),
        },
        "cache": str(CACHE_ROOT),
        "index": str(INDEX),
        "errors": errors,
        "query_checks": query_checks,
    }


def sync(components: list[str], from_cache: bool) -> dict:
    adapter = load_adapter()
    canonical_names = []
    for name in components:
        canonical = next((item for item in PILOT if item.casefold() == name.casefold()), None)
        canonical = canonical or name
        if canonical not in PILOT:
            raise RuntimeError(f"试点范围仅支持 {', '.join(PILOT)}；收到 {name}")
        canonical_names.append(canonical)
    ordered = sorted(dict.fromkeys(canonical_names))
    bundle = cached_bundle(ordered) if from_cache else fetch_bundle(ordered, adapter)
    index = build_index(bundle, adapter, ordered)
    report = {"retained": [], "dropped": []}
    if len(ordered) < len(PILOT) and INDEX.exists():
        try:
            previous = load_index()
        except (OSError, ValueError):
            previous = {}
        if isinstance(previous.get("entries"), list):
            report = merge_scoped_index(index, previous, ordered)
    write_json(INDEX, index)
    covered = [entry["name"] for entry in index["entries"]]
    missing = [name for name in PILOT if name not in covered]
    result = {
        "ok": True,
        "source": "cache" if from_cache else "official_cli",
        "package": index["adapter"]["package"],
        "cli_version": index["adapter"]["cli_version"],
        "antd_version": index["adapter"]["antd_version"],
        "components": ordered,
        "entries": len(index["entries"]),
        "coverage": {"covered": covered, "missing": missing},
        "retained": report["retained"],
        "dropped": report["dropped"],
        "index": str(INDEX),
        "cache": str(CACHE_ROOT),
    }
    if missing:
        result["warnings"] = [f"索引未覆盖 {', '.join(missing)}；试点 verify 会报错，请运行 sync 补全"]
    return result


def print_query(result: dict) -> None:
    if not result["results"]:
        print(f"没有匹配的组件参考：{result['query']}")
        return
    for item in result["results"]:
        print(f"[{result['match_type']}] {item['title']} ({item['id']})")
        print(f"  适用：{item['problem']}")
        for reference in item["references"][:3]:
            print(f"  - {reference['name']}\n    {reference['url']}")
        print(f"  推荐示例：{item['selected_demo']['title_zh'] or item['selected_demo']['title_en']}（{item['selected_demo']['code_lines']} 行源码）")


def main() -> int:
    parser = argparse.ArgumentParser(description="复用官方 Ant Design CLI 的本地组件参考索引")
    subparsers = parser.add_subparsers(dest="command", required=True)
    sync_parser = subparsers.add_parser("sync")
    sync_parser.add_argument("--components", nargs="+", default=list(PILOT), help="只刷新指定组件；其余试点组件在缓存仍可核验时原样保留")
    sync_parser.add_argument("--from-cache", action="store_true", help="不联网，使用已缓存 JSON 重建索引")
    query_parser = subparsers.add_parser("query")
    query_parser.add_argument("query")
    query_parser.add_argument("--limit", type=int, default=3)
    query_parser.add_argument("--json", action="store_true")
    subparsers.add_parser("verify")
    subparsers.add_parser("capabilities")
    args = parser.parse_args()
    try:
        if args.command == "sync":
            result = sync(args.components, args.from_cache)
        elif args.command == "query":
            if not 1 <= args.limit <= 10:
                parser.error("--limit 必须在 1 到 10 之间")
            result = query_index(args.query, args.limit)
            if not args.json:
                print_query(result)
                return 0
        elif args.command == "verify":
            result = verify_index(load_adapter())
        else:
            adapter = load_adapter()
            result = {
                "ok": True,
                "adapter": adapter,
                "implemented": ["sync", "sync --from-cache", "sync --components（仅刷新指定组件，保留其余可核验条目）", "query", "verify", "capabilities", "preview（scripts/ant_design_preview.py）"],
                "reuse": "发现、中文文档、Demo 列表与源码、DESIGN.md 全部来自官方 @ant-design/cli；本脚本不抓取 HTML。",
                "boundaries": [
                    "仅覆盖官方 CLI 支持查询的组件与 Demo",
                    "Demo 中文标题解析自官方 Markdown 文档的 <code> 列表，其余 Demo 元数据为英文",
                    "页面交互与视觉需按项目版本另行核实，索引只证明链接与源码",
                ],
            }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("ok", True) else 1
    except (RuntimeError, OSError, ValueError, KeyError, IndexError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())