#!/usr/bin/env python3
"""索引官方 Ant Design DESIGN.md 的视觉系统，并复用 Google 官方 lint/export CLI。

DESIGN.md 只描述视觉语言：token 在 YAML front-matter，理由在 Markdown 章节。
本脚本不生成 HTML、截图或 token 卡片，只保存官方原始字节、哈希与 lint 结果。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parent.parent
CACHE_ROOT = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "codex" / "design-reference-library" / "design-md"
RAW = CACHE_ROOT / "raw"
INDEX = CACHE_ROOT / "index.json"

DOC_REL = "raw/ant-design-DESIGN.md"
ENVELOPE_REL = "raw/antd-design-md.json"
LINT_REL = "raw/lint.json"
EXPORT_REL = "raw/export-dtcg.json"
SPEC_REL = "raw/designmd-spec.json"
RULES_REL = "raw/designmd-rules.json"
CROSSCHECK_REL = "raw/crosscheck.json"
ANT_LICENSE_REL = "raw/ant-design-LICENSE.txt"
GOOGLE_LICENSE_REL = "raw/google-design-md-LICENSE.txt"
NPM_ANT_REL = "raw/npm-ant-design-cli.json"
NPM_GOOGLE_REL = "raw/npm-google-design-md.json"

PREVIEW_MANIFEST = Path(
    os.environ.get(
        "DESIGN_MD_PREVIEW_MANIFEST",
        str(Path.home() / "oh-workspace" / "2026-11-25" / "design-reference-research" / "outputs" / "ant-design-pilot" / "preview.json"),
    )
)

OFFICIAL_URLS = {
    "document_page": "https://ant.design/design.md",
    "repository_file": "https://raw.githubusercontent.com/ant-design/ant-design/master/DESIGN.md",
    "repository": "https://github.com/ant-design/ant-design",
    "changelog": "https://github.com/ant-design/ant-design/blob/master/CHANGELOG.en-US.md",
    "license": "https://raw.githubusercontent.com/ant-design/ant-design/master/LICENSE",
    "license_page": "https://github.com/ant-design/ant-design/blob/master/LICENSE",
    "tool_repository": "https://github.com/google-labs-code/design.md",
    "tool_spec": "https://github.com/google-labs-code/design.md#readme",
}

CANONICAL_SECTIONS = [
    {"title": "Overview", "also": ["Brand & Style"]},
    {"title": "Colors", "also": []},
    {"title": "Typography", "also": []},
    {"title": "Layout", "also": ["Layout & Spacing"]},
    {"title": "Elevation & Depth", "also": ["Elevation"]},
    {"title": "Shapes", "also": []},
    {"title": "Components", "also": []},
    {"title": "Do's and Don'ts", "also": []},
]

TOPICS = [
    {
        "id": "color",
        "title": "颜色与语义色",
        "kind": "tokens",
        "aliases": ["颜色", "色彩", "主色", "品牌色", "语义色", "对比度", "color", "colors", "palette", "primary", "contrast"],
        "token_groups": ["colors"],
        "sections": ["Colors"],
        "finding_rules": ["contrast-ratio", "orphaned-tokens", "token-summary"],
        "why": "DESIGN.md 用 primary、四个语义 state seed 与中性色描述界面层级；具体色值以 token 为准。",
    },
    {
        "id": "typography",
        "title": "字体与排版层级",
        "kind": "tokens",
        "aliases": ["字体", "字号", "字重", "行高", "排版", "typography", "font", "type scale", "line height"],
        "token_groups": ["typography"],
        "sections": ["Typography"],
        "finding_rules": [],
        "why": "排版 token 按 display/headline/title/body/code 分级，并给出 fontFamily、fontSize、fontWeight 与 lineHeight。",
    },
    {
        "id": "layout",
        "title": "间距与布局节奏",
        "kind": "tokens",
        "aliases": ["间距", "布局", "留白", "栅格", "密度", "spacing", "layout", "grid", "gutter"],
        "token_groups": ["spacing"],
        "sections": ["Layout"],
        "finding_rules": [],
        "why": "spacing token 以 4px 为步进单位，并包含 control-height 之类的组件尺寸常量。",
    },
    {
        "id": "shape",
        "title": "圆角与形状",
        "kind": "tokens",
        "aliases": ["圆角", "形状", "圆", "radius", "rounded", "border radius"],
        "token_groups": ["rounded"],
        "sections": ["Shapes"],
        "finding_rules": [],
        "why": "rounded token 从 none 到 full，DEFAULT 为 6px，组件通过 `{rounded.DEFAULT}` 引用。",
    },
    {
        "id": "component",
        "title": "组件状态与构成",
        "kind": "tokens",
        "aliases": ["按钮", "输入框", "选择器", "下拉", "表格", "组件", "控件", "button", "input", "select", "table", "component", "hover"],
        "token_groups": ["components"],
        "sections": ["Components"],
        "finding_rules": ["contrast-ratio"],
        "why": "组件 token 记录构成、状态色与尺寸；不能替代 antd 组件库的 props 与交互文档。",
    },
    {
        "id": "elevation",
        "title": "层级与阴影",
        "kind": "prose",
        "aliases": ["阴影", "层级", "悬浮", "浮层", "高度", "shadow", "elevation", "depth"],
        "token_groups": [],
        "sections": ["Elevation & Depth"],
        "finding_rules": [],
        "why": "该章节以散文描述 flat-first 策略与阴影层级；本 DESIGN.md 的 front-matter 没有独立的阴影 token 组。",
    },
    {
        "id": "guidelines",
        "title": "原则、禁忌与定制",
        "kind": "prose",
        "aliases": ["原则", "价值观", "禁忌", "规范", "定制", "主题", "principle", "do", "don't", "customization", "theme"],
        "token_groups": [],
        "sections": ["Overview", "Do's and Don'ts", "Customization"],
        "finding_rules": [],
        "why": "这些章节解释为什么这样设计；是否采纳由项目自己的设计体系决定。",
    },
    {
        "id": "motion",
        "title": "动效（覆盖缺口）",
        "kind": "gap",
        "aliases": ["动效", "动画", "缓动", "时长", "过渡", "motion", "animation", "easing", "duration", "transition"],
        "token_groups": [],
        "sections": ["Elevation & Depth"],
        "finding_rules": [],
        "why": "章节散文中提到三档 duration 与 cubic-bezier easing，但 front-matter 没有 motion token 组；本索引不把散文改写成 token。",
    },
    {
        "id": "voice",
        "title": "语气与文案（覆盖缺口）",
        "kind": "gap",
        "aliases": ["语气", "文案", "措辞", "voice", "tone", "copywriting", "microcopy"],
        "token_groups": [],
        "sections": [],
        "finding_rules": [],
        "why": "官方 DESIGN.md 没有 Voice/Tone 章节或 token；本索引不把缺失标成已覆盖。",
    },
]

QUERY_EXPECTATIONS = [
    ("主色和品牌色", "color"),
    ("字号与行高", "typography"),
    ("圆角", "shape"),
    ("间距和栅格", "layout"),
    ("按钮悬停样式", "component"),
    ("动效缓动时长", "motion"),
    ("视频播放器", None),
]

SEVERITIES = {"error", "warning", "info"}
TOKEN_GROUPS = ("colors", "typography", "rounded", "spacing", "components")
TOKEN_REFERENCE = re.compile(r"\{\s*([A-Za-z0-9_.-]+)\s*\}")
SECTION_HEADING = re.compile(r"^##\s+(?P<title>[^#\n]+?)\s*$", re.MULTILINE)
TOKEN_SUMMARY = re.compile(
    r"(?P<colors>\d+)\s+colors,\s*(?P<typography>\d+)\s+typography scales,\s*"
    r"(?P<rounded>\d+)\s+rounding levels,\s*(?P<spacing>\d+)\s+spacing tokens,\s*"
    r"(?P<components>\d+)\s+components"
)
SECRET_PATTERNS = {
    "openai_style_key": re.compile(r"\b(?:sk|pk)_[A-Za-z0-9]{16,}"),
    "github_token": re.compile(r"\b(?:ghp|gho|ghs)_[A-Za-z0-9]{20,}"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "assigned_secret": re.compile(r"(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[\"']?\s*[:=]\s*[\"'][A-Za-z0-9_\-]{16,}[\"']"),
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def today() -> str:
    return date.today().isoformat()


def read_json(path: Path) -> dict | list:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def load_adapter() -> dict:
    payload = read_json(ROOT / "adapters.json")
    try:
        adapter = next(item for item in payload["adapters"] if item["id"] == "design-md")
    except (KeyError, StopIteration) as exc:
        raise RuntimeError("adapters.json 缺少 design-md 适配器") from exc
    if not adapter.get("command") or not adapter.get("tool", {}).get("command"):
        raise RuntimeError("adapters.json 的 design-md 适配器缺少命令行定义")
    return adapter


def resolve_executable(candidates: tuple[str, ...], label: str) -> str:
    for name in candidates:
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError(f"未找到 {label}；需要 Node.js 18+ 与 npm")


def npx_executable() -> str:
    if os.name == "nt":
        return resolve_executable(("npx.cmd", "npx.exe", "npx"), "npx")
    return resolve_executable(("npx",), "npx")


def run_command(command: list[str], environment: dict, timeout: int = 240) -> tuple[bytes, int, str]:
    env = os.environ.copy()
    env.update(environment)
    result = subprocess.run(command, capture_output=True, env=env, timeout=timeout)
    stderr = result.stderr.decode("utf-8", "replace")[-600:]
    return result.stdout, result.returncode, stderr


def node_command(binary: list[str], arguments: list[str]) -> list[str]:
    return [npx_executable(), *binary[1:], *arguments]


def write_bytes_record(relative: str, data: bytes, command: list[str], **extra) -> dict:
    path = CACHE_ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    record = {
        "path": relative.replace("\\", "/"),
        "sha256": sha256_bytes(data),
        "bytes": len(data),
        "fetched_at": now_iso(),
        "command": command,
    }
    record.update(extra)
    write_json(path.parent / (path.name + ".meta.json"), record)
    return record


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


def cached_text(relative: str) -> str:
    return (CACHE_ROOT / relative).read_text(encoding="utf-8")


def fetch_url(url: str, timeout: int = 60) -> tuple[bytes, dict]:
    request = urllib.request.Request(url, headers={"User-Agent": "design-reference-library-pilot"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = response.read()
        status = response.status
    return data, {"status": status, "bytes": len(data), "sha256": sha256_bytes(data), "fetched_at": now_iso()}


def parse_document(text: str) -> tuple[dict, str]:
    match = re.match(r"^---\r?\n(?P<front>.*?)\r?\n---\r?\n?(?P<body>.*)$", text, re.DOTALL)
    if not match:
        raise RuntimeError("DESIGN.md 缺少 YAML front-matter")
    try:
        front = yaml.safe_load(match.group("front"))
    except yaml.YAMLError as exc:
        raise RuntimeError(f"DESIGN.md front-matter 不是有效 YAML：{exc}") from exc
    if not isinstance(front, dict):
        raise RuntimeError("DESIGN.md front-matter 不是映射")
    return front, match.group("body")


def parse_sections(body: str) -> list[dict]:
    matches = list(SECTION_HEADING.finditer(body))
    sections = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        content = body[match.end():end].strip()
        sections.append({"title": match.group("title").strip(), "body": content})
    return sections


def excerpt(text: str, limit: int = 700) -> str:
    compact = re.sub(r"\n{3,}", "\n\n", text.strip())
    if len(compact) <= limit:
        return compact
    cut = compact[:limit]
    boundary = max(cut.rfind("。"), cut.rfind(". "))
    if boundary > limit // 2:
        cut = cut[: boundary + 1]
    return cut.rstrip() + "…"


def resolve_reference(front: dict, path: str):
    node = front
    for key in path.split("."):
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node


def token_references(front: dict) -> dict:
    total = 0
    broken = []
    for group in TOKEN_GROUPS:
        for name, entry in (front.get(group) or {}).items():
            if not isinstance(entry, dict):
                continue
            for prop, value in entry.items():
                if not isinstance(value, str):
                    continue
                for match in TOKEN_REFERENCE.finditer(value):
                    total += 1
                    target = match.group(1)
                    if resolve_reference(front, target) is None:
                        broken.append({"token": f"{group}.{name}.{prop}", "reference": target})
    return {"count": total, "broken": broken}


def counts(front: dict) -> dict:
    return {group: len(front.get(group) or {}) for group in TOKEN_GROUPS}


def lint_summary_counts(lint: dict) -> dict:
    findings = lint.get("findings") or []
    summary = {"errors": 0, "warnings": 0, "infos": 0}
    for finding in findings:
        severity = finding.get("severity")
        if severity == "error":
            summary["errors"] += 1
        elif severity == "warning":
            summary["warnings"] += 1
        elif severity == "info":
            summary["infos"] += 1
    return summary


def lint_status(summary: dict) -> str:
    if summary["errors"]:
        return "failed"
    return "passed_with_warnings" if summary["warnings"] else "passed"


def token_summary_from_lint(lint: dict) -> dict | None:
    for finding in lint.get("findings") or []:
        if finding.get("rule") == "token-summary":
            match = TOKEN_SUMMARY.search(finding.get("message", ""))
            if match:
                return {key: int(value) for key, value in match.groupdict().items()}
    return None


def coverage(front: dict, sections: list[dict], lint: dict) -> dict:
    headings = [section["title"] for section in sections]
    present, missing = [], []
    for canonical in CANONICAL_SECTIONS:
        names = [canonical["title"], *canonical["also"]]
        found = next((name for name in names if name in headings), None)
        if found:
            present.append({"canonical": canonical["title"], "heading": found})
        else:
            missing.append(canonical["title"])
    canonical_headings = {item["canonical"] for item in present}
    extra = [title for title in headings if title not in canonical_headings]

    text = "\n".join(section["body"] for section in sections)
    gaps = []
    motion_prose = bool(re.search(r"(?i)motion|easing|cubic-bezier|duration", text))
    gaps.append(
        {
            "id": "motion",
            "token_group_present": "motion" in front,
            "prose_mentions": motion_prose,
            "sections": ["Elevation & Depth"] if motion_prose else [],
            "note": "散文描述动效时长与缓动，但 front-matter 没有 motion token；不作为已覆盖 token 返回。",
        }
    )
    voice_prose = bool(re.search(r"(?i)voice|tone|语气|文案风格", text))
    voice_section = any(re.search(r"(?i)voice|tone", title) for title in headings)
    gaps.append(
        {
            "id": "voice",
            "token_group_present": False,
            "section_present": voice_section,
            "prose_mentions": voice_prose,
            "note": "DESIGN.md 没有 Voice/Tone 章节，也没有对应 token；查询会明确返回缺口。",
        }
    )
    contrast = [finding for finding in lint.get("findings") or [] if finding.get("rule") == "contrast-ratio"]
    gaps.append(
        {
            "id": "accessibility",
            "token_group_present": False,
            "section_present": any("accessib" in title.lower() for title in headings),
            "prose_mentions": bool(re.search(r"(?i)wcag|contrast|accessibility", text)),
            "lint_findings": len(contrast),
            "note": "没有专门的无障碍章节；官方 lint 以 contrast-ratio 警告指出两处文本对比度不足。",
        }
    )
    return {
        "canonical_sections": len(CANONICAL_SECTIONS),
        "present": present,
        "missing": missing,
        "extra_sections": extra,
        "gaps": gaps,
    }


def typed_tokens(front: dict) -> dict:
    tokens = {}
    for group in TOKEN_GROUPS:
        group_payload = front.get(group) or {}
        if not isinstance(group_payload, dict):
            raise RuntimeError(f"{group} 必须是映射")
        tokens[group] = group_payload
    return tokens


def trim_component(entry: dict) -> dict:
    keep = ("backgroundColor", "textColor", "typography", "rounded", "height", "padding", "outline", "borderColor")
    return {key: value for key, value in entry.items() if key in keep}


def preview_record(lint: dict) -> dict:
    record = {
        "exists_for_design_md": False,
        "kind": "reused_official_component_preview",
        "what_it_shows": "Ant Design Table 官方 live Demo 区块（row-selection-and-operation），用于确认该版本真实渲染出的配色与字号，不是 DESIGN.md 的专属预览。",
        "manager": "@google/design.md@0.4.0 只输出 lint/diff/export/spec 文本，没有 HTML 或图片导出器。",
        "artifact": None,
        "limitations": [
            "官方 Google CLI 不提供 DESIGN.md 专属 HTML/图片预览；本试点不创建非官方预览导出器。",
            "本试点未生成 token 卡片或截图冒充官方预览。",
            "复用的截图是组件 Demo 区块，只能佐证该页面实际渲染，不能证明 DESIGN.md 的每个 token。",
        ],
    }
    if not PREVIEW_MANIFEST.exists():
        record["artifact_status"] = "missing"
        return record
    manifest = read_json(PREVIEW_MANIFEST)
    screenshot = (manifest.get("screenshot") or {}) if isinstance(manifest, dict) else {}
    path = Path(str(screenshot.get("path", "")))
    record["artifact"] = {
        "manifest": str(PREVIEW_MANIFEST),
        "path": str(path),
        "sha256": screenshot.get("sha256"),
        "bytes": screenshot.get("bytes"),
        "width": screenshot.get("width"),
        "height": screenshot.get("height"),
        "page_url": (manifest.get("page") or {}).get("url"),
        "generated_at": manifest.get("generated_at"),
        "verified_at": (manifest.get("page") or {}).get("anchors_verified_at") or manifest.get("generated_at"),
    }
    if path.is_file():
        data = path.read_bytes()
        record["artifact_status"] = "verified" if sha256_bytes(data) == screenshot.get("sha256") else "hash_mismatch"
        record["artifact"]["actual_bytes"] = len(data)
        record["artifact"]["actual_sha256"] = sha256_bytes(data)
    else:
        record["artifact_status"] = "missing"
    return record


def build_topics() -> list[dict]:
    return [dict(topic) for topic in TOPICS]


def build_index(bundle: dict, adapter: dict) -> dict:
    document = bundle["document"]
    front, body = parse_document(document)
    sections = parse_sections(body)
    lint = bundle["lint"]
    summary = lint_summary_counts(lint)
    if summary != {key: lint.get("summary", {}).get(key, 0) for key in ("errors", "warnings", "infos")}:
        raise RuntimeError("官方 lint 的 summary 与 findings 计数不一致")

    identity = {
        "name": front.get("name"),
        "description": front.get("description"),
        "spec_version": front.get("version"),
        "spec_version_kind": "DESIGN.md spec version（不是 antd 版本）",
    }
    section_entries = []
    canonical_by_heading = {}
    for canonical in CANONICAL_SECTIONS:
        for name in [canonical["title"], *canonical["also"]]:
            canonical_by_heading[name] = canonical["title"]
    for section in sections:
        section_entries.append(
            {
                "title": section["title"],
                "canonical": canonical_by_heading.get(section["title"]),
                "chars": len(section["body"]),
                "excerpt": excerpt(section["body"]),
            }
        )

    coverage_payload = coverage(front, sections, lint)
    tokens = typed_tokens(front)
    references = token_references(front)
    token_counts = counts(front)
    tool = adapter["tool"]

    return {
        "schema_version": 1,
        "kind": "design_md_index",
        "adapter": {
            "id": adapter["id"],
            "source_id": adapter["source_id"],
            "type": adapter["type"],
            "status": adapter["status"],
            "document_adapter": {
                "id": "ant-design",
                "package": adapter["package"],
                "cli_version": adapter["cli_version"],
                "command": adapter["command"],
            },
            "tool": {
                "package": tool["package"],
                "version": tool["version"],
                "command": tool["command"],
                "repository": tool["repository"],
                "license": tool["license"],
                "license_source": tool["license_source"],
            },
            "generated_at": now_iso(),
            "cache": adapter.get("cache", ""),
        },
        "document": {
            "identity": identity,
            "source": {
                "retrieved_via": "official_cli",
                "command": ["antd", "design.md", "--format", "json"],
                "package": adapter["package"],
                "cli_version": bundle["cli_version"],
                "antd_version": bundle["antd_version"],
                "repository": OFFICIAL_URLS["repository"],
                "official_urls": OFFICIAL_URLS,
                "license": "MIT",
                "license_url": OFFICIAL_URLS["license_page"],
                "license_source": "ant-design/ant-design LICENSE（MIT）+ npm view @ant-design/cli",
                "fetched_at": bundle["doc_record"]["fetched_at"],
                "files": bundle["doc_files"],
                "doc_sha256": bundle["doc_record"]["sha256"],
                "bytes": bundle["doc_record"]["bytes"],
                "crosscheck": bundle["crosscheck"],
            },
            "tokens": tokens,
            "token_counts": token_counts,
            "token_references": references,
            "sections": section_entries,
            "coverage": coverage_payload,
        },
        "lint": {
            "tool": f"{tool['package']}",
            "command": bundle["lint_record"]["command"],
            "exit_code": bundle["lint_record"].get("exit_code"),
            "status": lint_status(summary),
            "reported_summary": lint.get("summary"),
            "computed_summary": summary,
            "findings": lint.get("findings") or [],
            "rules": bundle["rules"],
            "token_summary": token_summary_from_lint(lint),
            "file": bundle["lint_record"],
            "ran_at": bundle["lint_record"]["fetched_at"],
            "notes": [
                "lint 0.4.0 对 warning 也返回退出码 0；判断是否能通过必须看 findings 的 severity，不能只看退出码。",
                "warning 表示可用但不满足最佳实践；error 才会让 status 变为 failed。",
            ],
        },
        "export_probe": {
            "format": "dtcg",
            "command": bundle["export_record"]["command"],
            "exit_code": bundle["export_record"].get("exit_code"),
            "file": bundle["export_record"],
            "note": "单次 export 只证明官方解析器能读出 token；不作为预览。",
        },
        "preview": preview_record(lint),
        "topics": build_topics(),
        "limitations": [
            "DESIGN.md 的 version: alpha 是规范版本；antd 版本另由官方 changelog/npm 元数据给出。",
            "front-matter 没有 motion/voice token 组；散文与缺失章节不会被改写成 token。",
            "Google CLI 没有 HTML/图片预览导出；复用的官方组件截图不是 DESIGN.md 专属预览。",
            "本索引只覆盖 Ant Design 默认浅色主题的官方 DESIGN.md，不覆盖品牌素材、组件 props 或项目二次主题。",
        ],
    }


def build_bundle_from_cache() -> dict:
    doc_record = record_for(DOC_REL)
    document = cached_text(DOC_REL)
    if sha256_text(document) != doc_record["sha256"]:
        raise RuntimeError("缓存的 DESIGN.md 哈希与元数据不一致")
    return {
        "document": document,
        "doc_record": doc_record,
        "doc_files": [doc_record, record_for(ENVELOPE_REL)],
        "cli_version": cached_cli_version(),
        "antd_version": cached_antd_version(),
        "lint": cached_json(LINT_REL),
        "lint_record": record_for(LINT_REL),
        "rules": cached_json(RULES_REL),
        "export_record": record_for(EXPORT_REL),
        "crosscheck": cached_json(CROSSCHECK_REL),
    }


def cached_cli_version() -> str:
    path = CACHE_ROOT / "raw/cli-version.txt"
    if not path.is_file():
        raise RuntimeError("缓存缺少官方 antd CLI 版本记录")
    return path.read_text(encoding="utf-8").strip()


def cached_antd_version() -> str:
    changelog = cached_json("raw/changelog.json")
    latest = (changelog.get("latest") or [{}])[0] if isinstance(changelog, dict) else {}
    version = str(latest.get("version") or "")
    if not re.match(r"^\d+\.\d+\.\d+$", version):
        raise RuntimeError("缓存缺少 antd 版本")
    return version


def fetch_bundle(adapter: dict, crosscheck: bool = True) -> dict:
    environment = adapter.get("environment", {})
    tool = adapter["tool"]

    envelope_out, envelope_code, envelope_err = run_command(
        node_command(adapter["command"], ["design.md", "--format", "json"]), environment
    )
    if envelope_code:
        raise RuntimeError(f"官方 antd design.md 失败：{envelope_err.strip()[:400]}")
    envelope_record = write_bytes_record(ENVELOPE_REL, envelope_out, ["antd", "design.md", "--format", "json"])
    try:
        envelope = json.loads(envelope_out.decode("utf-8-sig"))
        document = envelope["doc"]
    except (json.JSONDecodeError, KeyError) as exc:
        raise RuntimeError("官方 antd design.md 未返回 {doc}") from exc
    doc_record = write_bytes_record(DOC_REL, document.encode("utf-8"), ["antd", "design.md", "--format", "json"])

    cli_version_out, cli_code, cli_err = run_command(node_command(adapter["command"], ["--cli-version"]), environment)
    if cli_code:
        raise RuntimeError(f"官方 antd CLI 版本查询失败：{cli_err.strip()[:300]}")
    write_bytes_record("raw/cli-version.txt", cli_version_out, ["antd", "--cli-version"])

    changelog_out, changelog_code, changelog_err = run_command(
        node_command(adapter["command"], ["changelog", "--format", "json"]), environment
    )
    if changelog_code:
        raise RuntimeError(f"官方 antd changelog 失败：{changelog_err.strip()[:300]}")
    write_bytes_record("raw/changelog.json", changelog_out, ["antd", "changelog", "--format", "json"])
    changelog = json.loads(changelog_out.decode("utf-8-sig"))
    antd_version = str(((changelog.get("latest") or [{}])[0]).get("version") or "")
    if not re.match(r"^\d+\.\d+\.\d+$", antd_version):
        raise RuntimeError("官方 changelog 缺少 antd 版本号")

    npm_ant = fetch_npm("@ant-design/cli@6.7.2", NPM_ANT_REL)
    npm_google = fetch_npm(tool["package"], NPM_GOOGLE_REL)

    crosscheck_payload = {"status": "skipped", "checked_at": now_iso(), "entries": []}
    if crosscheck:
        crosscheck_payload = run_crosscheck(document, doc_record)

    spec_out, spec_code, spec_err = run_command(
        node_command(tool["command"], ["spec", "--format", "json"]), environment
    )
    if spec_code:
        raise RuntimeError(f"官方 designmd spec 失败：{spec_err.strip()[:300]}")
    write_bytes_record(SPEC_REL, spec_out, ["designmd", "spec", "--format", "json"])
    spec = json.loads(spec_out.decode("utf-8-sig"))

    rules_out, rules_code, rules_err = run_command(
        node_command(tool["command"], ["spec", "--rulesOnly", "--format", "json"]), environment
    )
    if rules_code:
        raise RuntimeError(f"官方 designmd rules 失败：{rules_err.strip()[:300]}")
    write_bytes_record(RULES_REL, rules_out, ["designmd", "spec", "--rulesOnly", "--format", "json"])
    rules = json.loads(rules_out.decode("utf-8-sig"))

    lint_out, lint_code, lint_err = run_command(
        node_command(tool["command"], ["lint", str(CACHE_ROOT / DOC_REL), "--format", "json"]), environment
    )
    lint_record = write_bytes_record(
        LINT_REL,
        lint_out,
        ["designmd", "lint", DOC_REL, "--format", "json"],
        exit_code=lint_code,
        stderr=lint_err.strip(),
    )
    try:
        lint = json.loads(lint_out.decode("utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise RuntimeError("官方 designmd lint 未返回 JSON") from exc
    if lint_code:
        raise RuntimeError(f"官方 designmd lint 执行失败（退出码 {lint_code}）：{lint_err.strip()[:300]}")

    export_out, export_code, export_err = run_command(
        node_command(tool["command"], ["export", str(CACHE_ROOT / DOC_REL), "--format", "dtcg"]), environment
    )
    export_record = write_bytes_record(
        EXPORT_REL,
        export_out,
        ["designmd", "export", DOC_REL, "--format", "dtcg"],
        exit_code=export_code,
        stderr=export_err.strip(),
    )
    if export_code:
        raise RuntimeError(f"官方 designmd export 失败：{export_err.strip()[:300]}")

    return {
        "document": document,
        "doc_record": doc_record,
        "doc_files": [doc_record, envelope_record],
        "cli_version": cli_version_out.decode("utf-8", "replace").strip(),
        "antd_version": antd_version,
        "lint": lint,
        "lint_record": lint_record,
        "rules": rules,
        "export_record": export_record,
        "crosscheck": crosscheck_payload,
        "npm": {"ant": npm_ant, "google": npm_google},
    }


def fetch_npm(package: str, relative: str) -> dict | None:
    try:
        out, code, err = run_command(
            [resolve_executable(("npm.cmd", "npm.exe", "npm"), "npm"), "view", package, "name", "version", "license", "repository.url", "--json"],
            {},
            timeout=90,
        )
    except (RuntimeError, subprocess.TimeoutExpired):
        return None
    if code:
        return None
    record = write_bytes_record(relative, out, ["npm", "view", package, "name", "version", "license", "repository.url", "--json"])
    try:
        payload = json.loads(out.decode("utf-8-sig"))
    except json.JSONDecodeError:
        return None
    return {"payload": payload, "record": record}


def run_crosscheck(document: str, doc_record: dict) -> dict:
    entries = []
    payload = {"status": "checked", "checked_at": now_iso(), "doc_sha256": doc_record["sha256"], "entries": entries}

    def fetch(relative: str, url: str, compare: bool) -> None:
        try:
            data, info = fetch_url(url)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            entries.append({"url": url, "status": "unavailable", "error": str(exc)[:200]})
            return
        record = write_bytes_record(relative, data, ["GET", url], http_status=info["status"])
        entry = {
            "url": url,
            "status": "checked",
            "http_status": info["status"],
            "file": record["path"],
            "sha256": record["sha256"],
            "bytes": record["bytes"],
            "fetched_at": record["fetched_at"],
        }
        if compare:
            entry["identical_to_cached_document"] = record["sha256"] == doc_record["sha256"]
        entries.append(entry)

    fetch("raw/ant-design-page-DESIGN.md", OFFICIAL_URLS["document_page"], True)
    fetch("raw/ant-design-repo-DESIGN.md", OFFICIAL_URLS["repository_file"], True)
    fetch(ANT_LICENSE_REL, OFFICIAL_URLS["license"], False)
    fetch(GOOGLE_LICENSE_REL, "https://raw.githubusercontent.com/google-labs-code/design.md/main/LICENSE", False)

    compared = [entry for entry in entries if "identical_to_cached_document" in entry]
    if not compared:
        payload["status"] = "unavailable"
    elif not all(entry["identical_to_cached_document"] for entry in compared):
        payload["status"] = "different"
    write_bytes_record(CROSSCHECK_REL, (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8"), ["crosscheck", *OFFICIAL_URLS.values()])
    return payload


def load_index() -> dict:
    if not INDEX.exists():
        raise RuntimeError(f"尚未建立索引：{INDEX}；先运行 sync")
    return read_json(INDEX)


def topic_matches(index: dict, text: str) -> list[tuple[int, dict]]:
    needle = text.casefold()
    scored = []
    for topic in index.get("topics") or []:
        hits = [needle.find(alias.casefold()) for alias in topic["aliases"] if alias.casefold() in needle]
        if hits:
            score = sum(len(alias) for alias in topic["aliases"] if alias.casefold() in needle)
            scored.append((score, min(hits), topic))
    scored.sort(key=lambda item: (-item[0], item[1], item[2]["id"]))
    return [(score, topic) for score, _, topic in scored]


def trimmed_tokens(index: dict, topic: dict) -> dict:
    tokens = (index.get("document") or {}).get("tokens") or {}
    payload = {}
    for group in topic.get("token_groups") or []:
        value = tokens.get(group)
        if group == "components" and isinstance(value, dict):
            value = {name: trim_component(entry) for name, entry in value.items() if isinstance(entry, dict)}
        payload[group] = value
    return payload


def topic_rationale(index: dict, topic: dict) -> list[dict]:
    sections = {section["title"]: section for section in (index.get("document") or {}).get("sections") or []}
    rationale = []
    for title in topic.get("sections") or []:
        section = sections.get(title)
        if section:
            rationale.append({"section": title, "excerpt": section.get("excerpt", ""), "canonical": section.get("canonical")})
    return rationale


def topic_findings(index: dict, topic: dict) -> dict:
    rules = set(topic.get("finding_rules") or [])
    findings = [finding for finding in (index.get("lint") or {}).get("findings") or [] if finding.get("rule") in rules]
    severities = {"error": [], "warning": [], "info": []}
    for finding in findings:
        severities.setdefault(finding.get("severity", "unknown"), []).append(finding)
    return {
        "rules": sorted(rules),
        "counts": {key: len(value) for key, value in severities.items()},
        "errors": severities.get("error", []),
        "warnings": severities.get("warning", [])[:5],
        "warning_examples_truncated": max(0, len(severities.get("warning", [])) - 5),
    }


def query_index(text: str, limit: int = 3) -> dict:
    index = load_index()
    matches = topic_matches(index, text)[:limit]
    document = index.get("document") or {}
    source = document.get("source") or {}
    links = [
        {"name": "Ant Design 官方 DESIGN.md", "url": OFFICIAL_URLS["document_page"], "license": "MIT"},
        {"name": "ant-design/ant-design DESIGN.md 原始文件", "url": OFFICIAL_URLS["repository_file"], "license": "MIT"},
        {"name": "DESIGN.md 格式与 lint 规范", "url": OFFICIAL_URLS["tool_repository"], "license": "Apache-2.0"},
    ]
    if not matches:
        return {
            "query": text,
            "match_type": "none",
            "returned": 0,
            "results": [],
            "available_topics": [topic["id"] for topic in index.get("topics") or []],
            "note": "没有命中具体视觉主题；可换用 token 组名或中英文关键词再查，不要编造 token。",
        }
    results = []
    for _, topic in matches:
        results.append(
            {
                "id": f"design-md-ant-design/{topic['id']}",
                "topic": topic["title"],
                "kind": topic["kind"],
                "why": topic["why"],
                "tokens": trimmed_tokens(index, topic),
                "rationale": topic_rationale(index, topic),
                "lint": topic_findings(index, topic),
                "references": links,
                "source": {
                    "document": "Ant Design DESIGN.md",
                    "spec_version": (document.get("identity") or {}).get("spec_version"),
                    "spec_version_kind": (document.get("identity") or {}).get("spec_version_kind"),
                    "antd_version": source.get("antd_version"),
                    "fetched_at": source.get("fetched_at"),
                    "doc_sha256": source.get("doc_sha256"),
                    "license": source.get("license"),
                },
            }
        )
    gap = any(topic["kind"] == "gap" for _, topic in matches)
    return {
        "query": text,
        "match_type": "gap" if gap else "visual_system",
        "returned": len(results),
        "results": results,
        "note": "token 值来自官方 front-matter；rationale 摘录自官方章节；gap 表示该主题在 DESIGN.md 中没有 token 覆盖。",
    }


def scan_credentials(paths: list[Path]) -> list[str]:
    findings = []
    for path in paths:
        if not path.is_file() or path.suffix.lower() not in {".json", ".txt", ".md"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                findings.append(f"{path.relative_to(CACHE_ROOT).as_posix()}:{label}")
    return findings


def verify_index(adapter: dict) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    checks = {"hashes": 0, "files": 0, "queries": 0, "credential_scans": 0}

    if not INDEX.exists():
        return {"ok": False, "errors": [f"索引不存在：{INDEX}"], "warnings": [], "query_checks": []}
    index = load_index()
    if index.get("schema_version") != 1 or index.get("kind") != "design_md_index":
        errors.append("索引 schema_version 必须为 1 且 kind 为 design_md_index")

    meta = index.get("adapter") or {}
    for key in ("id", "source_id", "type", "status", "document_adapter", "tool", "generated_at", "cache"):
        if key not in meta:
            errors.append(f"adapter 缺少 {key}")
    if meta.get("id") != adapter["id"]:
        errors.append("adapter.id 与 adapters.json 不一致")
    if meta.get("type") != adapter["type"]:
        errors.append("adapter.type 与 adapters.json 不一致")
    if (meta.get("tool") or {}).get("version") != adapter["tool"]["version"]:
        errors.append("Google CLI 版本与 adapters.json 不一致")
    if (meta.get("tool") or {}).get("package") != adapter["tool"]["package"]:
        errors.append("Google CLI 包名与 adapters.json 不一致")
    if (meta.get("document_adapter") or {}).get("package") != adapter["package"]:
        errors.append("文档获取适配器与 adapters.json 不一致")
    if adapter.get("license") != "MIT" or (meta.get("tool") or {}).get("license") != "Apache-2.0":
        errors.append("许可证必须为文档 MIT、CLI Apache-2.0")
    if CACHE_ROOT.resolve().is_relative_to(ROOT.resolve()):
        errors.append("缓存目录不得位于 Git 仓库内")

    document = index.get("document") or {}
    identity = document.get("identity") or {}
    if identity.get("name") != "Ant Design":
        errors.append("文档 name 不是 Ant Design")
    if not identity.get("description"):
        errors.append("文档缺少 description")
    if identity.get("spec_version") != "alpha":
        errors.append("spec_version 应为 alpha（规范版本）")
    if "antd" not in str(identity.get("spec_version_kind", "")).lower():
        errors.append("未区分规范版本与 antd 版本")

    tokens = document.get("tokens") or {}
    token_counts = document.get("token_counts") or {}
    for group in TOKEN_GROUPS:
        if not isinstance(tokens.get(group), dict) or not tokens[group]:
            errors.append(f"缺少 token 组 {group}")
        if token_counts.get(group) != len(tokens.get(group) or {}):
            errors.append(f"{group} 的 token 计数不一致")
    if "unit" not in (tokens.get("spacing") or {}):
        errors.append("spacing 缺少 unit")
    if "DEFAULT" not in (tokens.get("rounded") or {}):
        errors.append("rounded 缺少 DEFAULT")

    references = document.get("token_references") or {}
    if references.get("broken"):
        errors.append(f"存在无法解析的 token 引用：{references['broken'][:3]}")
    if int(references.get("count") or 0) < 1:
        errors.append("未记录任何 token 引用")

    sections = document.get("sections") or []
    if not sections:
        errors.append("缺少章节列表")
    coverage = document.get("coverage") or {}
    if coverage.get("missing"):
        errors.append(f"缺少规范章节：{coverage['missing']}")
    if coverage.get("canonical_sections") != len(CANONICAL_SECTIONS):
        errors.append("规范章节数量与索引不一致")
    extra = coverage.get("extra_sections") or []
    if not extra:
        warnings.append("未记录规范之外的章节")
    gaps = {gap.get("id"): gap for gap in coverage.get("gaps") or []}
    if "motion" not in gaps or gaps["motion"].get("token_group_present"):
        errors.append("motion 缺口未如实记录")
    if "motion" in gaps and not gaps["motion"].get("prose_mentions"):
        warnings.append("motion 散文证据未检测到，需复核官方文本")
    if "voice" not in gaps or gaps["voice"].get("token_group_present"):
        errors.append("voice 缺口未如实记录")

    source = document.get("source") or {}
    if source.get("license") != "MIT":
        errors.append("文档许可证必须为 MIT")
    if not str(source.get("license_url", "")).startswith("https://"):
        errors.append("缺少许可证链接")
    if source.get("official_urls", {}).get("document_page") != OFFICIAL_URLS["document_page"]:
        errors.append("未记录官方 DESIGN.md 页面")
    if source.get("official_urls", {}).get("repository_file") != OFFICIAL_URLS["repository_file"]:
        errors.append("未记录仓库原始文件")
    for record in source.get("files") or []:
        checks["files"] += 1
        path = CACHE_ROOT / str(record.get("path", ""))
        if not path.is_file():
            errors.append(f"缓存文件缺失 {record.get('path')}")
            continue
        data = path.read_bytes()
        if len(data) != record.get("bytes") or sha256_bytes(data) != record.get("sha256"):
            errors.append(f"缓存文件哈希不一致 {record.get('path')}")
        else:
            checks["hashes"] += 1
        if not record.get("fetched_at") or not record.get("command"):
            errors.append(f"缓存记录缺少时间或命令 {record.get('path')}")
        meta_file = path.parent / (path.name + ".meta.json")
        if not meta_file.is_file():
            errors.append(f"缓存缺少元数据 {record.get('path')}")
        else:
            cached_meta = read_json(meta_file)
            if cached_meta.get("sha256") != record.get("sha256") or cached_meta.get("bytes") != record.get("bytes"):
                errors.append(f"元数据与索引记录不一致 {record.get('path')}")
            if not cached_meta.get("command"):
                errors.append(f"元数据缺少命令记录 {record.get('path')}")
    doc_path = CACHE_ROOT / DOC_REL
    if not doc_path.is_file():
        errors.append("缺少 DESIGN.md 缓存")
    else:
        text = doc_path.read_text(encoding="utf-8")
        if sha256_text(text) != source.get("doc_sha256"):
            errors.append("DESIGN.md 文本哈希与索引不一致")
        else:
            checks["hashes"] += 1

    crosscheck = source.get("crosscheck") or {}
    if crosscheck.get("status") == "checked":
        compared = [entry for entry in crosscheck.get("entries") or [] if "identical_to_cached_document" in entry]
        if not compared or not all(entry["identical_to_cached_document"] for entry in compared):
            errors.append("官方页面/仓库原始文件与缓存不一致")
        else:
            checks["hashes"] += 1
    elif crosscheck.get("status") == "skipped":
        warnings.append("本次同步跳过了官方页面/仓库比对")
    else:
        warnings.append(f"官方页面/仓库比对不可用：{crosscheck.get('status')}")

    lint = index.get("lint") or {}
    summary = lint_summary_counts(lint)
    if summary != lint.get("computed_summary"):
        errors.append("lint findings 与记录的计算结果不一致")
    reported = lint.get("reported_summary") or {}
    if summary != {key: reported.get(key, -1) for key in ("errors", "warnings", "infos")}:
        errors.append("lint 自报 summary 与 findings 计数不一致")
    if lint.get("exit_code") != 0:
        errors.append(f"lint 退出码非 0：{lint.get('exit_code')}")
    if lint.get("status") != lint_status(summary):
        errors.append("lint status 与 findings 级别不一致")
    if summary["errors"]:
        errors.append(f"官方 lint 存在 {summary['errors']} 个 error")
    for finding in lint.get("findings") or []:
        if finding.get("severity") not in SEVERITIES:
            errors.append(f"lint 出现未知 severity：{finding.get('severity')}")
    if not lint.get("rules"):
        errors.append("缺少 lint 规则表")
    token_summary = lint.get("token_summary")
    if not token_summary:
        warnings.append("lint 未给出 token 计数摘要")
    else:
        expected = {
            "colors": token_counts.get("colors"),
            "typography": token_counts.get("typography"),
            "rounded": token_counts.get("rounded"),
            "spacing": token_counts.get("spacing"),
            "components": token_counts.get("components"),
        }
        if token_summary != expected:
            errors.append(f"官方 lint token 计数与索引不一致：{token_summary} != {expected}")
    lint_record = lint.get("file") or {}
    lint_path = CACHE_ROOT / str(lint_record.get("path", ""))
    if not lint_path.is_file():
        errors.append("lint JSON 缓存缺失")
    elif sha256_bytes(lint_path.read_bytes()) != lint_record.get("sha256"):
        errors.append("lint JSON 哈希不一致")
    else:
        checks["hashes"] += 1
    if "exit_code" not in lint_record:
        errors.append("lint 元数据缺少实际退出码")
    lint_meta_file = lint_path.parent / (lint_path.name + ".meta.json")
    if not lint_meta_file.is_file():
        errors.append("lint 缓存缺少 .meta.json")
    else:
        lint_meta = read_json(lint_meta_file)
        if "exit_code" not in lint_meta:
            errors.append("lint .meta.json 缺少实际退出码")
        if lint_meta.get("sha256") != lint_record.get("sha256"):
            errors.append("lint .meta.json 哈希与索引不一致")

    export_probe = index.get("export_probe") or {}
    export_record = export_probe.get("file") or {}
    export_path = CACHE_ROOT / str(export_record.get("path", ""))
    if export_probe.get("exit_code") != 0:
        errors.append("官方 export 探测未成功")
    if not export_path.is_file():
        errors.append("export 探测文件缺失")
    elif sha256_bytes(export_path.read_bytes()) != export_record.get("sha256"):
        errors.append("export 探测文件哈希不一致")
    else:
        checks["hashes"] += 1
    export_meta_file = export_path.parent / (export_path.name + ".meta.json")
    if not export_meta_file.is_file():
        errors.append("export 探测缓存缺少 .meta.json")

    preview = index.get("preview") or {}
    if preview.get("exists_for_design_md"):
        errors.append("不得声称存在 DESIGN.md 专属官方预览")
    if not preview.get("limitations"):
        errors.append("未记录预览限制")
    artifact = preview.get("artifact")
    if preview.get("artifact_status") == "missing":
        warnings.append("没有可用的官方预览证据；DESIGN.md 本身没有专属预览，复用的组件截图不在位")
    elif preview.get("artifact_status") == "hash_mismatch":
        warnings.append("复用的官方组件截图哈希与记录不一致，需重新核对")
    if artifact:
        artifact_path = Path(str(artifact.get("path", "")))
        if not artifact_path.is_file():
            warnings.append("复用的官方组件截图不在位；预览证据需重跑或有条件缺省")
        elif sha256_bytes(artifact_path.read_bytes()) != artifact.get("sha256"):
            warnings.append("复用的官方组件截图哈希变化，需重新核对")
        else:
            checks["hashes"] += 1

    if not index.get("topics"):
        errors.append("缺少查询主题定义")

    for text, expected in QUERY_EXPECTATIONS:
        result = query_index(text, 2)
        top = result["results"][0]["id"].split("/")[-1] if result["results"] else None
        ok = top == expected
        checks["queries"] += 1
        if not ok:
            errors.append(f"查询行为异常：“{text}”期望 {expected}，实际 {top}")
        else:
            checks.setdefault("query_checks", []).append({"query": text, "expected": expected, "ok": True})

    scan_targets = sorted(RAW.glob("*.json")) + sorted(RAW.glob("*.txt")) + sorted(RAW.glob("*.md")) + [INDEX]
    checks["credential_scans"] = len(scan_targets)
    errors.extend(f"疑似凭据内容：{item}" for item in scan_credentials(scan_targets))

    return {
        "ok": not errors,
        "checked": checks,
        "cache": str(CACHE_ROOT),
        "index": str(INDEX),
        "lint": {
            "status": lint.get("status"),
            "errors": summary["errors"],
            "warnings": summary["warnings"],
            "infos": summary["infos"],
            "exit_code": lint.get("exit_code"),
        },
        "warnings": warnings,
        "errors": errors,
    }


def sync(from_cache: bool, crosscheck: bool) -> dict:
    adapter = load_adapter()
    if from_cache:
        bundle = build_bundle_from_cache()
    else:
        bundle = fetch_bundle(adapter, crosscheck)
    index = build_index(bundle, adapter)
    write_json(INDEX, index)
    summary = index["lint"]["computed_summary"]
    return {
        "ok": summary["errors"] == 0,
        "source": "cache" if from_cache else "official_cli",
        "package": adapter["package"],
        "cli_version": bundle["cli_version"],
        "antd_version": bundle["antd_version"],
        "tool": adapter["tool"]["package"],
        "document": {
            "name": index["document"]["identity"]["name"],
            "spec_version": index["document"]["identity"]["spec_version"],
            "bytes": index["document"]["source"]["bytes"],
            "sha256": index["document"]["source"]["doc_sha256"],
        },
        "token_counts": index["document"]["token_counts"],
        "lint": {
            "status": index["lint"]["status"],
            "summary": summary,
            "exit_code": index["lint"]["exit_code"],
            "warnings": [
                {"rule": finding.get("rule"), "path": finding.get("path"), "message": finding.get("message")}
                for finding in index["lint"]["findings"]
                if finding.get("severity") == "warning"
            ],
        },
        "coverage": {
            "sections": [section["title"] for section in index["document"]["sections"]],
            "missing": index["document"]["coverage"]["missing"],
            "extra": index["document"]["coverage"]["extra_sections"],
            "gaps": [gap["id"] for gap in index["document"]["coverage"]["gaps"]],
        },
        "preview": index["preview"]["artifact_status"] if index["preview"].get("artifact") else "none",
        "cache": str(CACHE_ROOT),
        "index": str(INDEX),
    }


def print_query(result: dict) -> None:
    if not result["results"]:
        print(f"没有命中的视觉主题：{result['query']}；可用主题：{', '.join(result['available_topics'])}")
        return
    for item in result["results"]:
        print(f"[{result['match_type']}] {item['topic']} ({item['id']})")
        print(f"  理由：{item['why']}")
        for group, value in (item["tokens"] or {}).items():
            print(f"  {group}: {json.dumps(value, ensure_ascii=False)}")
        for rationale in item["rationale"]:
            print(f"  官方章节 {rationale['section']}：{rationale['excerpt'][:160]}…")
        counts = item["lint"]["counts"]
        if any(counts.values()):
            print(f"  lint：error {counts.get('error', 0)} / warning {counts.get('warning', 0)} / info {counts.get('info', 0)}")
        for reference in item["references"]:
            print(f"  - {reference['name']}\n    {reference['url']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="复用官方 Ant DESIGN.md 与 Google design.md CLI 的视觉系统索引")
    subparsers = parser.add_subparsers(dest="command", required=True)
    sync_parser = subparsers.add_parser("sync")
    sync_parser.add_argument("--from-cache", action="store_true", help="不联网，使用已缓存原始字节重建索引")
    sync_parser.add_argument("--no-crosscheck", action="store_true", help="跳过官方页面与仓库原始文件的字节比对")
    query_parser = subparsers.add_parser("query")
    query_parser.add_argument("query")
    query_parser.add_argument("--limit", type=int, default=3)
    query_parser.add_argument("--json", action="store_true")
    subparsers.add_parser("verify").add_argument("--json", action="store_true")
    subparsers.add_parser("capabilities")
    args = parser.parse_args()
    try:
        if args.command == "sync":
            result = sync(args.from_cache, not args.no_crosscheck)
        elif args.command == "query":
            if not 1 <= args.limit <= 5:
                parser.error("--limit 必须在 1 到 5 之间")
            result = query_index(args.query, args.limit)
            if not args.json:
                print_query(result)
                return 0
        elif args.command == "verify":
            result = verify_index(load_adapter())
            if not args.json and result["ok"]:
                print(f"PASS：{json.dumps(result['checked'], ensure_ascii=False)}")
                for warning in result["warnings"]:
                    print(f"WARN：{warning}")
                return 0
        else:
            adapter = load_adapter()
            result = {
                "ok": True,
                "adapter": adapter,
                "implemented": ["sync", "sync --from-cache", "query", "verify", "capabilities"],
                "reuse": "文档来自官方 @ant-design/cli 的 design.md；lint/spec/export 来自官方 @google/design.md。",
                "boundaries": [
                    "只索引 Ant Design 默认浅色主题的 DESIGN.md，不覆盖组件 props 或品牌素材",
                    "不生成 HTML、截图或 token 卡片；Google CLI 没有预览导出器",
                    "front-matter 缺失的 motion/voice token 不会被散文补齐",
                ],
            }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("ok", True) else 1
    except (RuntimeError, OSError, ValueError, KeyError, IndexError, subprocess.TimeoutExpired, yaml.YAMLError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
