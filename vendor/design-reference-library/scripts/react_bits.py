#!/usr/bin/env python3
"""Build and query a React Bits micro-interaction reference index from official metadata.

The pilot uses the official llms.txt catalogue for discovery and the official
shadcn-compatible registry index for metadata. It never stores component source
code and never mirrors the library: only metadata, licence text, URLs, timestamps
and content hashes live in the user cache outside Git.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

from search_references import query_terms, search


ROOT = Path(__file__).resolve().parent.parent
CACHE_ROOT = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "codex" / "design-reference-library" / "react-bits"
RAW = CACHE_ROOT / "raw"
INDEX = CACHE_ROOT / "index.json"

SITE = "https://www.reactbits.dev"
LLMS_URL = "https://reactbits.dev/llms.txt"
REGISTRY_URL = "https://reactbits.dev/r/registry.json"
LICENSE_URL = "https://raw.githubusercontent.com/DavidHDev/react-bits/main/LICENSE.md"
REPOSITORY = "https://github.com/DavidHDev/react-bits"
REGISTRY_NAME = "@react-bits"
LICENSE_NAME = "MIT + Commons Clause License Condition v1.0"
LICENSE_KIND = "source_available_not_redistributable"
SCHEMA_SAMPLE_ITEM = "BellToggle-TS-TW"
SCHEMA_SAMPLE_URL = f"https://reactbits.dev/r/{SCHEMA_SAMPLE_ITEM}.json"
SCHEMA_SAMPLE_PATH = f"raw/registry-item/{SCHEMA_SAMPLE_ITEM}.sanitized.json"

PILOT = ("BellToggle", "CodeSlots", "FuseButton")
VARIANT_SUFFIXES = ("JS-CSS", "JS-TW", "TS-CSS", "TS-TW")
USER_AGENT = "Mozilla/5.0 (compatible; design-reference-library/0.2)"
FETCH_DELAY = 2.0
PREVIEW_EVIDENCE = "raw/preview.json"

CATEGORIES = {
    "bell-toggle": ["micro-interaction", "feedback", "toggle"],
    "code-slots": ["micro-interaction", "forms", "verification"],
    "fuse-button": ["micro-interaction", "feedback", "undo"],
}
ALIASES = {
    "bell-toggle": [
        "贝尔开关",
        "铃铛切换",
        "铃铛通知开关",
        "通知订阅按钮",
        "notification bell toggle",
        "subscribe bell",
    ],
    "code-slots": [
        "验证码格子",
        "六位验证码输入",
        "OTP 输入框",
        "一次性验证码",
        "短信验证码自动填充",
        "one time code input",
        "otp slots",
    ],
    "fuse-button": [
        "引线按钮",
        "熔断撤销按钮",
        "燃烧倒计时撤销",
        "删除后撤销",
        "undo fuse button",
        "burning fuse undo",
    ],
}
SUMMARY_ZH = {
    "bell-toggle": "按下后铃铛响一次、标签交叉淡出、药丸按钮横向展开，用于“订阅/通知”这类需要一次明确反馈的开关。",
    "code-slots": "六位一次性验证码输入：每位数字弹入自己的槽位，支持粘贴与短信自动填充，全部填满后切换到完成态。",
    "fuse-button": "动作按钮完成后保留一条燃烧的引线作为撤销窗口，引线烧完即确认，否则点击 Undo 回退。",
}
DECISION_RULES = {
    "bell-toggle": [
        "适合一次性确认的订阅/通知开关：按压要同时给出声音隐喻与形态变化，而不是普通 switch 的开/关位移。",
        "状态必须同时体现在 aria-pressed 与可见标签上；只靠铃声或动画表达开关状态不可接受。",
        "标签采用交叉淡出而不是直接替换，按钮宽度变化需要预留空间，避免布局跳动。",
    ],
    "code-slots": [
        "适合需要强视觉反馈的六位一次性验证码；常规表单校验优先用普通输入框。",
        "必须保留一个真实 input 承接键盘输入与粘贴，槽位只是视觉层，不能做成六个独立输入框。",
        "完成态与错误态要能被读屏读出，输入计数通过 aria-live 播报。",
    ],
    "fuse-button": [
        "适合可撤销的低风险动作（归档、删除草稿）；不可逆或高风险操作不要用燃烧倒计时代替确认。",
        "撤销窗口必须有明确时限与可见的剩余进度，并支持 Escape 键撤销。",
        "引线烧完即提交，提交后仍要给出可读的结果状态，而不是只靠动画。",
    ],
}
EXTRA_TASKS = {
    "bell-toggle": ["通知订阅", "按压反馈", "pill toggle", "unfurl", "crossfade label", "badge 计数", "aria-pressed"],
    "code-slots": ["验证码输入", "OTP", "one-time-code", "paste", "SMS autofill", "spring digits", "aria-live"],
    "fuse-button": ["撤销窗口", "undo", "burning fuse", "Escape 撤销", "确认延时", "done state", "aria-keyshortcuts"],
}
VERIFY_ITEMS = {
    "bell-toggle": [
        "在项目里用真实指针与键盘各触发一次，确认 aria-pressed、可见标签与药丸宽度同时变化",
        "检查减少动态效果偏好下是否仍有非动画的状态提示",
    ],
    "code-slots": [
        "验证粘贴六位数字、逐位输入与短信自动填充都能落到真实 input 并触发完成态",
        "用读屏确认输入计数、完成与错误状态被播报",
    ],
    "fuse-button": [
        "验证引线计时与真实提交时机一致，Escape 能撤销，撤销后焦点回到按钮",
        "确认提交完成后有非动画的结果反馈，且不阻塞其他操作",
    ],
}

# Selectors and control names observed in the official demo DOM with Playwright on
# 2026-11-25. They describe page structure, not behaviour claims.
DOM_OBSERVATIONS = {
    "BellToggle": {
        "root_selector": ".demo-container .bell-toggle",
        "controls": {
            "toggle": ".bell-toggle__button",
            "badge": ".bell-toggle__digit",
            "label_off": ".bell-toggle__face--off",
            "label_on": ".bell-toggle__face--on",
        },
        "state_attributes": ["data-on", "aria-pressed"],
    },
    "CodeSlots": {
        "root_selector": ".demo-container .code-slots",
        "controls": {
            "input": ".code-slots__input",
            "row": ".code-slots__row",
            "slots": ".code-slots__slot",
            "live_region": ".code-slots__sr",
        },
        "state_attributes": ["data-status", "aria-invalid"],
    },
    "FuseButton": {
        "root_selector": ".demo-container .fuse-button",
        "controls": {
            "idle_face": ".fuse-button__idle",
            "undo_face": ".fuse-button__undo",
        },
        "state_attributes": ["data-phase", "data-fuse"],
    },
}
ACTION_TEXT = {
    "BellToggle": "点击药丸按钮一次（.bell-toggle__button）",
    "CodeSlots": "点击槽位行并键入 123456（.code-slots__row）",
    "FuseButton": "点击 Archive 面（.fuse-button__idle），再点击 Undo 面（.fuse-button__undo）",
}

SECRET_PATTERNS = {
    "openai_style_key": re.compile(r"\b(?:sk|pk)_[A-Za-z0-9]{16,}"),
    "github_token": re.compile(r"\b(?:ghp|gho|ghs)_[A-Za-z0-9]{20,}"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "assigned_secret": re.compile(r"(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[\"']?\s*[:=]\s*[\"'][A-Za-z0-9_\-]{16,}[\"']"),
}
SOURCE_CODE_MARKERS = (
    "export default function",
    "use client",
    "import React",
    "from 'motion/react'",
    'from "motion/react"',
)
EMBEDDED_SOURCE = re.compile(r'"content"\s*:\s*"(.{200,})"', re.DOTALL)
ENTRY_KEYS = {
    "id", "name", "title", "kind", "categories", "aliases", "problem", "tasks",
    "decision_rules", "verify", "references", "status", "last_verified", "source", "content",
}
SOURCE_KEYS = {
    "adapter", "type", "repository", "registry", "llms_url", "demo_url", "registry_item_url",
    "license", "license_url", "license_kind", "fetched_at", "files", "content_sha256",
    "preview", "dom_observed",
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


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def slug_of(ident: str) -> str:
    slug = re.sub(r"(?<!^)(?=[A-Z])", "-", ident).casefold()
    return re.sub(r"[^a-z0-9]+", "-", slug).strip("-")


def load_adapter() -> dict:
    payload = read_json(ROOT / "adapters.json")
    adapter = next(item for item in payload["adapters"] if item["id"] == "react-bits")
    for field in ("id", "source_id", "type", "llms_url", "registry_url", "license", "license_url"):
        if not adapter.get(field):
            raise RuntimeError(f"adapters.json 缺少 React Bits 字段：{field}")
    if adapter["llms_url"] != LLMS_URL or adapter["registry_url"] != REGISTRY_URL:
        raise RuntimeError("adapters.json 的发现地址与脚本固定地址不一致")
    if adapter["license"] != LICENSE_NAME:
        raise RuntimeError("adapters.json 的许可证名与脚本固定值不一致")
    return adapter


def fetch_url(url: str, timeout: int = 60) -> tuple[bytes, str]:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json, text/plain, text/html, */*"},
    )
    last_error: Exception | None = None
    for _ in range(2):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                content_type = response.headers.get("Content-Type", "")
                if response.status != 200:
                    raise RuntimeError(f"无法获取 {url}：HTTP {response.status}")
                return response.read(), content_type
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
        time.sleep(FETCH_DELAY)
    raise RuntimeError(f"无法获取 {url}：{last_error}")


def write_cached_bytes(relative: str, data: bytes, meta: dict) -> dict:
    path = CACHE_ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    record = {
        "path": relative.replace("\\", "/"),
        "sha256": sha256_bytes(data),
        "bytes": len(data),
        "fetched_at": now_iso(),
        **meta,
    }
    write_json(path.with_name(path.name + ".meta.json"), record)
    return record


def fetch_and_cache(url: str, relative: str) -> tuple[bytes, dict]:
    data, content_type = fetch_url(url)
    record = write_cached_bytes(
        relative,
        data,
        {
            "url": url,
            "http_status": 200,
            "content_type": content_type,
            "command": f"GET {url}",
            "user_agent": USER_AGENT,
            "source_kind": "official_metadata",
            "retains_source_code": False,
        },
    )
    return data, record


def record_for(relative: str) -> dict:
    meta_path = CACHE_ROOT / (relative + ".meta.json")
    if not meta_path.exists():
        raise RuntimeError(f"缓存缺少元数据：{relative}；先运行 sync")
    record = read_json(meta_path)
    if not isinstance(record, dict):
        raise RuntimeError(f"缓存元数据格式异常：{relative}")
    return record


def read_cached(relative: str, expected_url: str | None = None) -> tuple[bytes, dict]:
    path = CACHE_ROOT / relative
    if not path.is_file():
        raise RuntimeError(f"缓存文件不存在：{relative}；先运行 sync")
    record = record_for(relative)
    data = path.read_bytes()
    if sha256_bytes(data) != record.get("sha256") or len(data) != record.get("bytes"):
        raise RuntimeError(f"缓存文件已变化：{relative}")
    if expected_url and record.get("url") != expected_url:
        raise RuntimeError(f"缓存来源不一致：{relative}")
    return data, record


def text_of(data: bytes, label: str) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RuntimeError(f"{label} 不是 UTF-8 文本") from exc


def parse_llms(text: str) -> dict:
    """Split the official llms.txt into sections and read the Micro catalogue."""
    lines = text.replace("\r\n", "\n").split("\n")
    sections: dict[str, list[str]] = {}
    current = ""
    for line in lines:
        heading = re.match(r"^## (.+?)\s*$", line)
        if heading:
            current = heading.group(1).strip()
            sections.setdefault(current, [])
            continue
        if current:
            sections[current].append(line)
    if "Micro" not in sections:
        raise RuntimeError("官方 llms.txt 缺少 Micro 章节")
    entry_pattern = re.compile(
        r"^- \[(?P<title>.+?)\]\((?P<url>https://[^)\s]+)\):\s*(?P<description>.*?)\s*CLI:\s*`(?P<ident>[A-Za-z0-9]+)`\.?\s*$"
    )
    micro: dict[str, dict] = {}
    for line in sections["Micro"]:
        match = entry_pattern.match(line.strip())
        if not match:
            continue
        url = match.group("url")
        path = url.split("reactbits.dev", 1)[-1].strip("/") if "reactbits.dev" in url else ""
        micro[match.group("ident")] = {
            "ident": match.group("ident"),
            "title": match.group("title").strip(),
            "description": match.group("description").strip(),
            "url": url,
            "site_path": path,
            "slug": path.rsplit("/", 1)[-1] if path else "",
        }
    if not micro:
        raise RuntimeError("官方 llms.txt 的 Micro 章节没有可解析条目")
    return {
        "sections": {name: len(body) for name, body in sections.items()},
        "micro": micro,
        "micro_entries": len(micro),
    }


def parse_registry(payload: dict) -> dict:
    """Read the shadcn-compatible registry index and prove it carries no source."""
    if payload.get("name") != REGISTRY_NAME:
        raise RuntimeError(f"官方 registry.json 名称不是 {REGISTRY_NAME}")
    items = payload.get("items")
    if not isinstance(items, list) or not items:
        raise RuntimeError("官方 registry.json 没有条目")
    for item in items:
        for file_entry in item.get("files", []):
            if "content" in file_entry:
                raise RuntimeError("官方 registry.json 开始内嵌源码，停止缓存以遵守 Commons Clause 边界")
    by_name = {item["name"]: item for item in items}
    return {
        "registry": REGISTRY_NAME,
        "homepage": payload.get("homepage", ""),
        "schema": payload.get("$schema", ""),
        "total_items": len(items),
        "by_name": by_name,
        "source_free": True,
    }


def sanitize_registry_item(payload: dict, url: str) -> dict:
    """Keep the schema and dependency evidence, replace source with a hash."""
    files = []
    for file_entry in payload.get("files", []):
        content = str(file_entry.get("content", ""))
        files.append(
            {
                "type": file_entry.get("type"),
                "path": file_entry.get("path"),
                "target": file_entry.get("target"),
                "content_sha256": sha256_text(content),
                "content_chars": len(content),
            }
        )
    if not files:
        raise RuntimeError("官方 registry 项没有 files")
    return {
        "$schema": payload.get("$schema", ""),
        "name": payload.get("name"),
        "title": payload.get("title"),
        "description": payload.get("description"),
        "type": payload.get("type"),
        "dependencies": payload.get("dependencies", []),
        "registryDependencies": payload.get("registryDependencies", []),
        "files": files,
        "source_url": url,
        "sanitized": True,
        "source_code_retained": False,
    }


def parse_license(text: str) -> dict:
    cleaned = clean_text(text)
    first_line = cleaned.split("\n", 1)[0].strip()
    if first_line != LICENSE_NAME:
        raise RuntimeError(f"官方 LICENSE.md 标题与预期许可证不一致：{first_line}")
    copyright_match = re.search(r"Copyright \(c\) \d{4} [^\n]+", cleaned)
    if not copyright_match:
        raise RuntimeError("官方 LICENSE.md 缺少版权行")
    paragraphs = [block.strip() for block in cleaned.split("\n\n") if block.strip()]
    heading_index = next(
        (position for position, block in enumerate(paragraphs) if block == "## Commons Clause Restriction"),
        None,
    )
    if heading_index is None:
        raise RuntimeError("官方 LICENSE.md 缺少 Commons Clause 限制")
    commons_blocks = []
    for block in paragraphs[heading_index + 1:]:
        if block.startswith("## "):
            break
        commons_blocks.append(block)
    commons = "\n\n".join(commons_blocks)
    if not commons:
        raise RuntimeError("Commons Clause 限制正文为空")
    redistribution_line = next(
        (line.strip() for line in commons.split("\n") if "sublicense" in line and "redistribute" in line),
        "",
    )
    if not redistribution_line:
        raise RuntimeError("官方 LICENSE.md 的再分发限制无法解析")
    grant = next((block for block in paragraphs if block.startswith("Permission is hereby granted")), "")
    if not grant:
        raise RuntimeError("官方 LICENSE.md 缺少 MIT 授权段")
    return {
        "name": LICENSE_NAME,
        "copyright": copyright_match.group(0),
        "mit_grant": grant,
        "commons_clause": commons.removeprefix("## Commons Clause Restriction").strip(),
        "redistribution_restriction": redistribution_line,
        "has_no_warranty": bool(re.search(r"(?i)no warranty", cleaned)),
        "sha256": sha256_text(cleaned),
        "chars": len(cleaned),
    }


def build_license(license_meta: dict, record: dict) -> dict:
    return {
        "name": license_meta["name"],
        "kind": LICENSE_KIND,
        "url": LICENSE_URL,
        "source": f"{REPOSITORY}/blob/main/LICENSE.md",
        "copyright": license_meta["copyright"],
        "sha256": license_meta["sha256"],
        "chars": license_meta["chars"],
        "commons_clause": license_meta["commons_clause"],
        "redistribution_restriction": license_meta["redistribution_restriction"],
        "mit_grant": license_meta["mit_grant"],
        "has_no_warranty": license_meta["has_no_warranty"],
        "code_license": {
            "summary": "组件源码按 MIT + Commons Clause 授权：可放入自己的应用、网站或产品，也可商用。",
            "forbidden": "不得单独、打包或移植后再分发组件本身，不得把组件或类似副本作为托管服务出售。",
        },
        "reference_use": {
            "summary": "本库只缓存官方元数据、许可证、URL、时间与哈希，并截取公开演示页的即时画面作为内部设计参考。",
            "not_authorized": "不镜像或再分发组件源码，不把组件源码放进本仓库、索引或可复用目录。",
        },
        "notice": (
            f"React Bits components: {REPOSITORY}\n"
            f"{license_meta['copyright']}\n"
            "Licensed under the MIT License with the Commons Clause License Condition v1.0. "
            "The Commons Clause prohibits selling, sublicensing or redistributing the components "
            "themselves, alone or in a bundle or ported version. This library stores only metadata "
            "and hashes for reference; it does not redistribute component source."
        ),
        "files": [record],
    }


def pilot_slug(ident: str) -> str:
    return slug_of(ident)


def collect_variants(registry: dict, ident: str) -> list[dict]:
    variants = []
    for suffix in VARIANT_SUFFIXES:
        name = f"{ident}-{suffix}"
        item = registry["by_name"].get(name)
        if not item:
            raise RuntimeError(f"官方 registry.json 缺少变体：{name}")
        variants.append(
            {
                "name": name,
                "lang": suffix.split("-")[0],
                "style": suffix.split("-")[1],
                "title": item.get("title", ""),
                "description": item.get("description", ""),
                "type": item.get("type", ""),
                "dependencies": list(item.get("dependencies", [])),
                "registry_dependencies": list(item.get("registryDependencies", [])),
                "files": [file_entry.get("path") for file_entry in item.get("files", [])],
            }
        )
    canonical = next(item for item in variants if item["name"] == f"{ident}-TS-TW")
    dependencies = sorted({dep for variant in variants for dep in variant["dependencies"]})
    mismatch = [
        variant["name"]
        for variant in variants
        if sorted(variant["dependencies"]) != sorted(canonical["dependencies"])
    ]
    if mismatch:
        raise RuntimeError(f"{ident} 的四个变体依赖不一致：{', '.join(mismatch)}")
    return variants


def install_commands(ident: str) -> dict:
    target = f"https://reactbits.dev/r/{ident}-TS-TW"
    return {
        "shadcn": f"npx shadcn@latest add {target}",
        "jsrepo": f"npx jsrepo@latest add {target}",
        "swappable_variant": "把 -TS-TW 换成 -JS-CSS / -JS-TW / -TS-CSS 可换实现风格",
    }


def normalized_entry(
    ident: str,
    discovery: dict,
    registry: dict,
    license_info: dict,
    adapter: dict,
    schema_sample: dict,
) -> dict:
    slug = pilot_slug(ident)
    entry_id = f"react-bits-{slug}"
    micro = discovery["micro"][ident]
    variants = collect_variants(registry, ident)
    canonical = next(item for item in variants if item["name"] == f"{ident}-TS-TW")
    if canonical["title"] != micro["title"].replace(" ", "") and canonical["title"] != ident:
        raise RuntimeError(f"{ident} 的 registry 标题与 llms.txt 不一致")
    if canonical["description"] != micro["description"]:
        raise RuntimeError(f"{ident} 的 registry 描述与 llms.txt 不一致")
    payload = schema_sample.get("payload", {})
    sample_files = {item.get("path"): item for item in payload.get("files", [])}
    if payload.get("title") == canonical["title"]:
        if not canonical["files"] or canonical["files"][0] not in sample_files:
            raise RuntimeError(f"schema 抽样项没有 {ident} 的文件路径证据")

    demo_url = micro["url"]
    if not demo_url.startswith(f"{SITE}/"):
        raise RuntimeError(f"{ident} 的演示地址不在官方站点：{demo_url}")

    observation = DOM_OBSERVATIONS[ident]
    aliases = list(
        dict.fromkeys(
            [
                micro["title"],
                ident,
                micro["slug"],
                f"react bits {ident}",
                f"reactbits {micro['slug']}",
                *ALIASES[slug],
            ]
        )
    )
    tasks = list(
        dict.fromkeys(
            [
                micro["title"],
                micro["slug"],
                ident,
                "micro interaction",
                "micro-interaction",
                *CATEGORIES[slug],
                *EXTRA_TASKS[slug],
                *[variant["lang"] + "/" + variant["style"] for variant in variants],
                *dependencies_keywords(canonical["dependencies"]),
            ]
        )
    )
    references = [
        {
            "name": f"官方演示：{micro['title']}",
            "url": demo_url,
            "role": "implementation_example",
            "focus": micro["description"],
            "license": LICENSE_NAME,
            "license_url": LICENSE_URL,
            "verified_at": today(),
        },
        {
            "name": f"官方 registry 项（仅元数据）：{canonical['name']}",
            "url": f"https://reactbits.dev/r/{canonical['name']}.json",
            "role": "source_discovery",
            "focus": "shadcn 兼容清单：依赖、文件路径与安装命令；本库不保存源码",
            "license": LICENSE_NAME,
            "license_url": LICENSE_URL,
            "verified_at": today(),
        },
        {
            "name": "React Bits llms.txt（Micro 分类）",
            "url": LLMS_URL,
            "role": "source_discovery",
            "focus": "官方给 Agent 的机器可读目录；三条参考由它发现",
            "license": LICENSE_NAME,
            "license_url": LICENSE_URL,
            "verified_at": today(),
        },
    ]
    content = {
        "summary": micro["description"],
        "summary_zh": SUMMARY_ZH[slug],
        "interaction": {
            "root_selector": observation["root_selector"],
            "controls": observation["controls"],
            "state_attributes": observation["state_attributes"],
            "action": ACTION_TEXT[ident],
            "dom_observed": today(),
            "observation_method": "Playwright 读取官方演示页 DOM，只记录结构与属性名",
        },
        "variants": variants,
        "canonical_variant": canonical["name"],
        "dependencies": canonical["dependencies"],
        "files": canonical["files"],
        "install": install_commands(ident),
        "official_demo": {
            "url": demo_url,
            "title": micro["title"],
            "site_path": micro["site_path"],
            "catalogue": "llms.txt#Micro",
        },
        "license": {
            "name": license_info["name"],
            "kind": license_info["kind"],
            "redistribution_restriction": license_info["redistribution_restriction"],
        },
        "preview": {
            "status": "preview_unverified",
            "tool": "python-playwright",
            "script": "scripts/react_bits_preview.py",
        },
    }
    content["content_sha256"] = content_hash(content)
    return {
        "id": entry_id,
        "name": micro["title"],
        "title": f"React Bits {micro['title']}（{SUMMARY_ZH[slug].split('，')[0]}）",
        "kind": "micro_interaction",
        "categories": CATEGORIES[slug],
        "aliases": aliases,
        "problem": micro["description"],
        "tasks": tasks,
        "decision_rules": DECISION_RULES[slug],
        "verify": VERIFY_ITEMS[slug],
        "references": references,
        "status": "verified",
        "last_verified": today(),
        "source": {
            "adapter": adapter["id"],
            "type": adapter["type"],
            "repository": REPOSITORY,
            "registry": REGISTRY_NAME,
            "llms_url": LLMS_URL,
            "demo_url": demo_url,
            "registry_item_url": f"https://reactbits.dev/r/{canonical['name']}.json",
            "license": license_info["name"],
            "license_url": LICENSE_URL,
            "license_kind": license_info["kind"],
            "fetched_at": discovery["record"]["fetched_at"],
            "files": [discovery["record"], registry["record"], schema_sample["record"]],
            "content_sha256": content["content_sha256"],
            "preview": {"status": "preview_unverified", "evidence": PREVIEW_EVIDENCE},
            "dom_observed": today(),
        },
        "content": content,
    }


def dependencies_keywords(deps: list[str]) -> list[str]:
    keywords = []
    for dep in deps:
        name = dep.split("@", 1)[0]
        keywords.append(name)
        if "motion" in name:
            keywords.extend(["framer motion", "spring animation", "弹簧动画"])
        if "hugeicons" in name:
            keywords.append("icon")
    return keywords


def content_hash(content: dict) -> str:
    payload = {key: value for key, value in content.items() if key != "content_sha256"}
    return sha256_text(json.dumps(payload, ensure_ascii=False, sort_keys=True))


def build_index(discovery: dict, registry: dict, license_info: dict, adapter: dict, schema_sample: dict) -> dict:
    entries = [
        normalized_entry(ident, discovery, registry, license_info, adapter, schema_sample)
        for ident in PILOT
    ]
    entries.sort(key=lambda entry: entry["id"])
    return {
        "schema_version": 1,
        "kind": "micro_interaction_index",
        "adapter": {
            "id": adapter["id"],
            "source_id": adapter["source_id"],
            "type": adapter["type"],
            "repository": REPOSITORY,
            "site": SITE,
            "cache": adapter.get("cache", ""),
            "generated_at": now_iso(),
            "discovery": {
                "source": LLMS_URL,
                "section": "Micro",
                "total_entries": discovery["micro_entries"],
                "selected": list(PILOT),
                "file": discovery["record"]["path"],
                "sha256": discovery["record"]["sha256"],
                "fetched_at": discovery["record"]["fetched_at"],
            },
            "metadata_source": {
                "source": REGISTRY_URL,
                "registry": registry["registry"],
                "homepage": registry["homepage"],
                "schema": registry["schema"],
                "total_items": registry["total_items"],
                "source_free": registry["source_free"],
                "file": registry["record"]["path"],
                "sha256": registry["record"]["sha256"],
                "fetched_at": registry["record"]["fetched_at"],
                "note": "shadcn 兼容 registry 索引只含依赖与文件路径，可安全缓存；源码不进入索引。",
            },
            "schema_sample": {
                "item": SCHEMA_SAMPLE_ITEM,
                "source": SCHEMA_SAMPLE_URL,
                "file": schema_sample["record"]["path"],
                "sha256": schema_sample["record"]["sha256"],
                "fetched_at": schema_sample["record"]["fetched_at"],
                "source_code_retained": False,
                "note": "只取一个 registry 项验证 schema 与依赖，文件内容替换为哈希与长度。",
            },
            "license_metadata": license_info,
            "limits": [
                "只覆盖 llms.txt 的 Micro 分类中三个试点条目",
                "组件源码为 MIT + Commons Clause：本库不镜像、不再分发，只保留元数据、哈希与演示截图",
                "Pro 为付费注册表，不在本索引范围；免费 registry 不含 Pro 条目",
                "预览只证明 2026-11-25 在官方演示页观察到的状态变化，不代表项目内实现",
            ],
        },
        "entries": entries,
    }


def load_index() -> dict:
    if not INDEX.exists():
        raise RuntimeError(f"尚未建立索引：{INDEX}；先运行 sync")
    return read_json(INDEX)


def read_preview_evidence() -> dict | None:
    path = CACHE_ROOT / PREVIEW_EVIDENCE
    if not path.is_file():
        return None
    try:
        payload = read_json(path)
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None


def fetch_bundle(adapter: dict) -> dict:
    llms_bytes, llms_record = fetch_and_cache(LLMS_URL, "raw/llms.txt")
    time.sleep(FETCH_DELAY)
    license_bytes, license_record = fetch_and_cache(LICENSE_URL, "raw/LICENSE.md")
    time.sleep(FETCH_DELAY)
    registry_bytes, registry_record = fetch_and_cache(REGISTRY_URL, "raw/registry.json")
    time.sleep(FETCH_DELAY)
    sample_bytes, sample_record = fetch_and_cache(SCHEMA_SAMPLE_URL, SCHEMA_SAMPLE_PATH)

    discovery = parse_llms(text_of(llms_bytes, "llms.txt"))
    discovery["record"] = llms_record
    registry_payload = json.loads(text_of(registry_bytes, "registry.json"))
    registry = parse_registry(registry_payload)
    registry["record"] = registry_record
    sample = sanitize_registry_item(json.loads(text_of(sample_bytes, "registry item")), SCHEMA_SAMPLE_URL)
    sanitized_bytes = (json.dumps(sample, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    sample_record = write_cached_bytes(
        SCHEMA_SAMPLE_PATH,
        sanitized_bytes,
        {
            "url": SCHEMA_SAMPLE_URL,
            "http_status": 200,
            "content_type": "application/json",
            "command": f"GET {SCHEMA_SAMPLE_URL}",
            "user_agent": USER_AGENT,
            "source_kind": "official_metadata",
            "source_code_retained": False,
            "raw_response_sha256": sha256_bytes(sample_bytes),
            "raw_response_bytes": len(sample_bytes),
            "sanitized_at": now_iso(),
        },
    )
    return {
        "discovery": discovery,
        "registry": registry,
        "schema_sample": {"payload": sample, "record": sample_record},
        "license": parse_license(text_of(license_bytes, "LICENSE.md")),
        "license_record": license_record,
    }


def cached_bundle(adapter: dict) -> dict:
    llms_bytes, llms_record = read_cached("raw/llms.txt", expected_url=LLMS_URL)
    license_bytes, license_record = read_cached("raw/LICENSE.md", expected_url=LICENSE_URL)
    registry_bytes, registry_record = read_cached("raw/registry.json", expected_url=REGISTRY_URL)
    sample_bytes, sample_record = read_cached(SCHEMA_SAMPLE_PATH, expected_url=SCHEMA_SAMPLE_URL)

    discovery = parse_llms(text_of(llms_bytes, "llms.txt"))
    discovery["record"] = llms_record
    registry_payload = json.loads(text_of(registry_bytes, "registry.json"))
    registry = parse_registry(registry_payload)
    registry["record"] = registry_record
    sample = json.loads(text_of(sample_bytes, "registry item"))
    if not sample.get("sanitized") or sample.get("source_code_retained"):
        raise RuntimeError("缓存的 registry 抽样项不是脱敏版本")
    if sample.get("name") != SCHEMA_SAMPLE_ITEM:
        raise RuntimeError("缓存的 registry 抽样项名称不一致")
    return {
        "discovery": discovery,
        "registry": registry,
        "schema_sample": {"payload": sample, "record": sample_record},
        "license": parse_license(text_of(license_bytes, "LICENSE.md")),
        "license_record": license_record,
    }


def sync(from_cache: bool) -> dict:
    adapter = load_adapter()
    bundle = cached_bundle(adapter) if from_cache else fetch_bundle(adapter)
    discovery = bundle["discovery"]
    missing = [ident for ident in PILOT if ident not in discovery["micro"]]
    if missing:
        raise RuntimeError(f"官方 llms.txt 的 Micro 分类没有这些条目：{', '.join(missing)}")
    license_info = build_license(bundle["license"], bundle["license_record"])
    index = build_index(discovery, bundle["registry"], license_info, adapter, bundle["schema_sample"])
    write_json(INDEX, index)
    warnings = []
    if discovery["micro_entries"] < len(PILOT):
        warnings.append(f"Micro 条目数异常偏少：{discovery['micro_entries']}")
    if bundle["registry"]["total_items"] < 1000:
        warnings.append(f"官方 registry 条目数偏少：{bundle['registry']['total_items']}")
    return {
        "ok": True,
        "source": "cache" if from_cache else "official_metadata",
        "catalogue": LLMS_URL,
        "registry": REGISTRY_URL,
        "micro_entries": discovery["micro_entries"],
        "registry_items": bundle["registry"]["total_items"],
        "entries": len(index["entries"]),
        "selected": [entry["id"] for entry in index["entries"]],
        "license": license_info["name"],
        "index": str(INDEX),
        "cache": str(CACHE_ROOT),
        "warnings": warnings,
    }


def excerpt(text: str, limit: int = 700) -> str:
    text = clean_text(text)
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "…"


def trimmed_result(entry: dict, preview: dict | None) -> dict:
    content = entry["content"]
    source = entry["source"]
    evidence = None
    if preview:
        item = preview.get("components", {}).get(entry["id"], {})
        if isinstance(item, dict):
            evidence = {
                "status": item.get("status", "preview_unverified"),
                "action": item.get("action", ""),
                "before": item.get("state_before", {}),
                "after": item.get("state_after", {}),
                "screenshots": [
                    name
                    for name in ("initial_screenshot", "after_screenshot", "undo_screenshot")
                    if item.get(name)
                ],
                "reason": item.get("reason", ""),
            }
    return {
        "id": entry["id"],
        "title": entry["title"],
        "kind": entry["kind"],
        "problem": entry["problem"],
        "guidance": {
            "summary_zh": content["summary_zh"],
            "official_description": content["summary"],
            "decision_rules": entry["decision_rules"],
            "dom_structure": {
                "root_selector": content["interaction"]["root_selector"],
                "controls": content["interaction"]["controls"],
                "observed_on": content["interaction"]["dom_observed"],
            },
        },
        "official_demo": content["official_demo"],
        "integration": {
            "canonical_variant": content["canonical_variant"],
            "dependencies": content["dependencies"],
            "files": content["files"],
            "install": content["install"],
        },
        "license": content["license"],
        "preview": evidence
        or {
            "status": "preview_unverified",
            "reason": "尚未运行 scripts/react_bits_preview.py",
        },
        "references": entry["references"],
        "source": {
            "repository": source["repository"],
            "license": source["license"],
            "license_kind": source["license_kind"],
            "fetched_at": source["fetched_at"],
        },
        "status": entry["status"],
        "note": "官方演示页与 registry 元数据已在 2026-11-25 核对；交互状态只在预览证据中实际观察到的部分才算已验证。",
    }


def query_index(text: str, limit: int = 3) -> dict:
    index = load_index()
    entries = index["entries"]
    matches = search(entries, text)[:limit]
    preview = read_preview_evidence()
    return {
        "query": text,
        "match_type": "micro_interaction" if matches else "none",
        "returned": len(matches),
        "results": [trimmed_result(entry, preview) for entry in matches],
        "note": "返回的是三条具体交互参考，不是 React Bits 库名；源码按 Commons Clause 不可再分发。",
    }


def print_query(result: dict) -> None:
    if not result["results"]:
        print(f"没有匹配的微交互参考：{result['query']}")
        return
    for item in result["results"]:
        print(f"[{result['match_type']}] {item['title']} ({item['id']})")
        print(f"  官方描述：{item['problem']}")
        print(f"  适用：{item['guidance']['summary_zh']}")
        print(f"  官方演示：{item['official_demo']['url']}")
        print(f"  预览：{item['preview']['status']} {item['preview'].get('action', '')}".rstrip())
        print(f"  许可证：{item['license']['name']}（源码不可再分发）")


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


def scan_source_code(paths: list[Path]) -> list[str]:
    findings = []
    for path in paths:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if EMBEDDED_SOURCE.search(text):
            findings.append(f"{path.relative_to(CACHE_ROOT).as_posix()}: 含内嵌 registry file content 字段")
        for marker in SOURCE_CODE_MARKERS:
            if marker in text:
                findings.append(f"{path.relative_to(CACHE_ROOT).as_posix()}: 含源码标记 {marker}")
    return findings


def check_cached_record(record: dict, errors: list[str], label: str) -> int:
    path = CACHE_ROOT / str(record.get("path", ""))
    if not path.is_file():
        errors.append(f"{label}: 缓存文件不存在 {record.get('path')}")
        return 0
    data = path.read_bytes()
    if len(data) != record.get("bytes"):
        errors.append(f"{label}: {record.get('path')} 字节数不一致")
    if sha256_bytes(data) != record.get("sha256"):
        errors.append(f"{label}: {record.get('path')} 哈希不一致")
        return 0
    meta_path = path.with_name(path.name + ".meta.json")
    if not meta_path.exists():
        errors.append(f"{label}: 缺少元数据 {record.get('path')}.meta.json")
        return 0
    cached_meta = read_json(meta_path)
    if not isinstance(cached_meta, dict):
        errors.append(f"{label}: 元数据格式异常 {record.get('path')}")
        return 0
    if cached_meta.get("sha256") != record.get("sha256") or cached_meta.get("bytes") != record.get("bytes"):
        errors.append(f"{label}: 元数据与记录不一致 {record.get('path')}")
    return 1


def png_check(path: Path) -> tuple[bool, str]:
    try:
        from PIL import Image, ImageStat
    except ImportError:
        return True, "Pillow 不可用，跳过非空校验"
    try:
        with Image.open(path) as image:
            width, height = image.size
            gray = image.convert("L")
            stddev = ImageStat.Stat(gray).stddev[0]
    except Exception as exc:  # noqa: BLE001 - 报告具体图片错误
        return False, f"无法读取 PNG：{exc}"
    ok = width >= 800 and height >= 300 and stddev >= 3
    return ok, f"{width}x{height} stddev={stddev:.2f}"


FILLED_SLOT_BRIGHT = 200
FILLED_SLOT_INK = 80
FILLED_SLOT_MIN_BRIGHT_FRACTION = 0.5
FILLED_SLOT_MIN_INK_FRACTION = 0.02
FILLED_SLOT_RUN_WIDTH_RATIO = (0.5, 1.5)
FILLED_SLOT_MIN_RUN_PIXELS = 4


def analyze_filled_slots(
    image_path: Path,
    slot_boxes: list | None,
    device_scale_factor: float = 2.0,
    expected_slots: int = 6,
) -> dict:
    """检查截图是否真的显示预期的已填槽位，而不只是成功态/过渡态。

    Code Slots 官方演示在第六位数字落入后很快展开白色 success 洗白层，DOM 仍然
    断言通过，但画面只剩一个对勾药丸。这里直接测量保存后的像素：每个槽位框内必须
    同时有亮底与深色字形，槽位带必须分解成预期数量的槽宽亮区，而不是一整条成功态
    宽度的亮区。坐标由预览脚本在截图前从真实 DOM 读取，不伪造画面内容。
    """
    result = {
        "passed": False,
        "expected_slot_runs": expected_slots,
        "slot_runs": 0,
        "run_widths": [],
        "slot_checks": [],
        "image_size": None,
        "slot_boxes": slot_boxes,
        "device_scale_factor": device_scale_factor,
        "reason": None,
    }
    if not isinstance(slot_boxes, list) or len(slot_boxes) != expected_slots:
        result["reason"] = "槽位坐标缺失或数量不符"
        return result
    try:
        from PIL import Image
    except ImportError:
        result["reason"] = "Pillow 不可用，无法校验槽位画面"
        return result
    try:
        scale = float(device_scale_factor or 1.0)
    except (TypeError, ValueError):
        result["reason"] = "截图缩放比例无效"
        return result
    try:
        with Image.open(image_path) as image:
            pixels = image.convert("L")
            width, height = pixels.size
            pixels.load()
    except Exception as exc:  # noqa: BLE001 - 报告具体图片错误
        result["reason"] = f"无法读取 PNG：{exc}"
        return result
    result["image_size"] = [width, height]

    boxes = []
    for index, box in enumerate(slot_boxes):
        if not isinstance(box, (list, tuple)) or len(box) != 4:
            result["reason"] = f"第 {index + 1} 个槽位坐标无效"
            return result
        try:
            x, y, slot_width, slot_height = (float(value) for value in box)
        except (TypeError, ValueError):
            result["reason"] = f"第 {index + 1} 个槽位坐标不是数字"
            return result
        if slot_width <= 0 or slot_height <= 0:
            result["reason"] = f"第 {index + 1} 个槽位尺寸无效"
            return result
        pixel_box = (
            round(x * scale),
            round(y * scale),
            round(slot_width * scale),
            round(slot_height * scale),
        )
        if (
            pixel_box[0] < 0
            or pixel_box[1] < 0
            or pixel_box[0] + pixel_box[2] > width
            or pixel_box[1] + pixel_box[3] > height
        ):
            result["reason"] = f"第 {index + 1} 个槽位超出截图范围"
            return result
        boxes.append(pixel_box)

    slot_checks = []
    for x, y, slot_width, slot_height in boxes:
        left = x + round(slot_width * 0.18)
        top = y + round(slot_height * 0.16)
        right = x + slot_width - round(slot_width * 0.18)
        bottom = y + slot_height - round(slot_height * 0.16)
        crop = pixels.crop((left, top, right, bottom))
        histogram = crop.histogram()
        total = crop.width * crop.height
        bright_fraction = sum(histogram[FILLED_SLOT_BRIGHT:]) / total if total else 0.0
        ink_fraction = sum(histogram[: FILLED_SLOT_INK + 1]) / total if total else 0.0
        slot_checks.append(
            {
                "box": [x, y, slot_width, slot_height],
                "bright_fraction": round(bright_fraction, 3),
                "ink_fraction": round(ink_fraction, 3),
                "passed": (
                    bright_fraction >= FILLED_SLOT_MIN_BRIGHT_FRACTION
                    and ink_fraction >= FILLED_SLOT_MIN_INK_FRACTION
                ),
            }
        )
    result["slot_checks"] = slot_checks

    x0 = min(box[0] for box in boxes)
    y0 = min(box[1] for box in boxes)
    x1 = max(box[0] + box[2] for box in boxes)
    y1 = max(box[1] + box[3] for box in boxes)
    band = pixels.crop((x0, y0, x1, y1))
    band_pixels = band.load()
    columns = []
    for x in range(band.width):
        bright = 0
        for y in range(band.height):
            if band_pixels[x, y] >= FILLED_SLOT_BRIGHT:
                bright += 1
        columns.append(bright / band.height >= 0.2)
    runs = []
    start = None
    for index, covered in enumerate(columns):
        if covered and start is None:
            start = index
        elif not covered and start is not None:
            runs.append((start, index))
            start = None
    if start is not None:
        runs.append((start, len(columns)))
    runs = [run for run in runs if run[1] - run[0] >= FILLED_SLOT_MIN_RUN_PIXELS]
    widths = [end - begin for begin, end in runs]
    expected_width = sorted(box[2] for box in boxes)[len(boxes) // 2]
    run_range = (
        round(expected_width * FILLED_SLOT_RUN_WIDTH_RATIO[0], 1),
        round(expected_width * FILLED_SLOT_RUN_WIDTH_RATIO[1], 1),
    )
    result["slot_runs"] = len(runs)
    result["run_widths"] = widths
    result["expected_run_width_range"] = run_range

    slots_ok = all(check["passed"] for check in slot_checks)
    runs_ok = len(runs) == expected_slots and all(
        run_range[0] <= run_width <= run_range[1] for run_width in widths
    )
    if not slots_ok:
        missing = [index + 1 for index, check in enumerate(slot_checks) if not check["passed"]]
        result["reason"] = f"槽位 {missing} 缺少可辨的亮底或字形"
    elif not runs_ok:
        result["reason"] = (
            f"槽位亮区 {len(runs)} 个（宽度 {widths}），预期 {expected_slots} 个"
            f"且每个宽 {run_range[0]}–{run_range[1]} px"
        )
    result["passed"] = slots_ok and runs_ok
    return result


def verify_preview(preview: dict | None, entries: list[dict], errors: list[str]) -> dict:
    issues: list[str] = []
    verified: list[str] = []
    unverified: list[str] = []
    hash_checks = 0
    if preview is None:
        issues.append("缺少预览证据；先运行 scripts/react_bits_preview.py")
        return {"status": "preview_unverified", "issues": issues, "verified": [], "unverified": [], "hashes": 0}
    if preview.get("schema_version") != 1:
        issues.append("预览证据 schema_version 必须为 1")
    components = preview.get("components", {})
    expected_ids = {entry["id"] for entry in entries}
    if set(components) != expected_ids:
        issues.append(f"预览证据条目与索引不一致：{sorted(components)}")
    for entry in entries:
        entry_id = entry["id"]
        item = components.get(entry_id)
        if not isinstance(item, dict):
            issues.append(f"{entry_id}: 预览缺少记录")
            unverified.append(entry_id)
            continue
        if item.get("root_selector") != entry["content"]["interaction"]["root_selector"]:
            issues.append(f"{entry_id}: 预览选择器与索引不一致")
        if item.get("demo_url") != entry["content"]["official_demo"]["url"]:
            issues.append(f"{entry_id}: 预览地址与索引不一致")
        if item.get("status") != "verified":
            unverified.append(entry_id)
            reason = item.get("reason") or item.get("error") or "交互未通过断言"
            issues.append(f"{entry_id}: 预览未验证（{reason}）")
        else:
            verified.append(entry_id)
        for key in ("initial_screenshot", "after_screenshot", "success_screenshot", "undo_screenshot"):
            shot = item.get(key)
            if not shot:
                continue
            path = Path(str(shot.get("path", "")))
            if not path.is_file():
                issues.append(f"{entry_id}: {key} 截图不存在")
                continue
            data = path.read_bytes()
            if sha256_bytes(data) != shot.get("sha256"):
                issues.append(f"{entry_id}: {key} 截图哈希不一致")
                continue
            hash_checks += 1
            nonblank, detail = png_check(path)
            if not nonblank:
                issues.append(f"{entry_id}: {key} 截图为空或过小（{detail}）")
        expect = item.get("expect")
        expected_filled = expect.get("filled_slots") if isinstance(expect, dict) else None
        if item.get("status") == "verified" and isinstance(expected_filled, int) and expected_filled > 0:
            after = item.get("after_screenshot")
            guard = item.get("visual_guard")
            if not after:
                issues.append(f"{entry_id}: 预期 {expected_filled} 个已填槽位但没有 after_screenshot")
            elif not isinstance(guard, dict):
                issues.append(f"{entry_id}: 缺少六槽画面校验（visual_guard）")
            else:
                if guard.get("screenshot_sha256") and guard["screenshot_sha256"] != after.get("sha256"):
                    issues.append(f"{entry_id}: 六槽画面校验引用的截图哈希不一致")
                path = Path(str(after.get("path", "")))
                if path.is_file():
                    analysis = analyze_filled_slots(
                        path,
                        guard.get("slot_boxes"),
                        guard.get("device_scale_factor", 2.0),
                        expected_filled,
                    )
                    if not analysis.get("passed"):
                        issues.append(
                            f"{entry_id}: after_screenshot 不是可读的填满状态（{analysis.get('reason')}）"
                        )
        if item.get("status") == "verified" and not item.get("state_change"):
            issues.append(f"{entry_id}: 声称已验证但没有记录状态变化")
    status = "verified" if verified and not unverified and not issues else "preview_unverified"
    return {
        "status": status,
        "issues": issues,
        "verified": verified,
        "unverified": unverified,
        "hashes": hash_checks,
    }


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
    if index.get("kind") != "micro_interaction_index":
        errors.append("kind 必须为 micro_interaction_index")
    meta = index.get("adapter", {})
    for key in (
        "id", "source_id", "type", "repository", "site", "cache", "generated_at",
        "discovery", "metadata_source", "schema_sample", "license_metadata", "limits",
    ):
        if key not in meta:
            errors.append(f"adapter 缺少 {key}")
    if meta.get("id") != adapter["id"]:
        errors.append("adapter.id 与 adapters.json 不一致")
    if meta.get("repository") != REPOSITORY:
        errors.append("repository 不是 DavidHDev/react-bits")
    if meta.get("site") != SITE:
        errors.append("site 不是 www.reactbits.dev")

    discovery = meta.get("discovery", {})
    if discovery.get("source") != LLMS_URL:
        errors.append("发现来源不是官方 llms.txt")
    if set(discovery.get("selected", [])) != set(PILOT):
        errors.append("discovery.selected 未覆盖三个试点条目")
    llms_path = CACHE_ROOT / str(discovery.get("file", ""))
    if not llms_path.exists():
        errors.append("llms.txt 缓存不存在")
        discovery_meta = {}
    else:
        discovery_meta = parse_llms(llms_path.read_text(encoding="utf-8"))
        if sha256_bytes(llms_path.read_bytes()) != discovery.get("sha256"):
            errors.append("llms.txt 缓存哈希不一致")
        else:
            hash_checks += 1
        if discovery_meta["micro_entries"] != discovery.get("total_entries"):
            errors.append("llms.txt Micro 条目数与索引头不一致")
        missing = [ident for ident in PILOT if ident not in discovery_meta["micro"]]
        if missing:
            errors.append(f"llms.txt 缺少试点条目：{', '.join(missing)}")

    metadata = meta.get("metadata_source", {})
    if metadata.get("source") != REGISTRY_URL:
        errors.append("registry 元数据来源不是官方地址")
    registry_path = CACHE_ROOT / str(metadata.get("file", ""))
    if not registry_path.exists():
        errors.append("registry.json 缓存不存在")
        registry = None
    else:
        if sha256_bytes(registry_path.read_bytes()) != metadata.get("sha256"):
            errors.append("registry.json 缓存哈希不一致")
        else:
            hash_checks += 1
        registry = parse_registry(json.loads(registry_path.read_text(encoding="utf-8")))
        if registry["total_items"] != metadata.get("total_items"):
            errors.append("registry 条目数与索引头不一致")
        if metadata.get("source_free") is not True:
            errors.append("registry 元数据未标记为不含源码")

    sample_meta = meta.get("schema_sample", {})
    sample_path = CACHE_ROOT / str(sample_meta.get("file", ""))
    if not sample_path.exists():
        errors.append("registry schema 抽样缓存不存在")
        sample = None
    else:
        if sha256_bytes(sample_path.read_bytes()) != sample_meta.get("sha256"):
            errors.append("registry schema 抽样缓存哈希不一致")
        else:
            hash_checks += 1
        sample = json.loads(sample_path.read_text(encoding="utf-8"))
        if sample.get("sanitized") is not True or sample.get("source_code_retained"):
            errors.append("registry 抽样项必须脱敏且不保留源码")
        for file_entry in sample.get("files", []):
            if "content" in file_entry:
                errors.append("registry 抽样项仍含源码")
            if not file_entry.get("content_sha256"):
                errors.append("registry 抽样项缺少源码哈希")
        if registry:
            registry_item = registry["by_name"].get(sample.get("name"))
            if not registry_item:
                errors.append("registry 抽样项不在官方 registry 索引中")
            else:
                if sorted(sample.get("dependencies", [])) != sorted(registry_item.get("dependencies", [])):
                    errors.append("registry 抽样项依赖与 registry 索引不一致")
                if [item.get("path") for item in sample.get("files", [])] != [
                    item.get("path") for item in registry_item.get("files", [])
                ]:
                    errors.append("registry 抽样项文件路径与 registry 索引不一致")

    license_meta = meta.get("license_metadata", {})
    if license_meta.get("name") != LICENSE_NAME:
        errors.append("许可证名必须是 MIT + Commons Clause License Condition v1.0")
    if "commons clause" not in str(license_meta.get("name", "")).casefold():
        errors.append("许可证必须明确 Commons Clause 限制，不能只写 MIT")
    if not str(license_meta.get("redistribution_restriction", "")).strip():
        errors.append("缺少再分发限制原文")
    if not license_meta.get("commons_clause"):
        errors.append("缺少 Commons Clause 正文")
    if not license_meta.get("mit_grant"):
        errors.append("缺少 MIT 授权段")
    if not license_meta.get("has_no_warranty"):
        errors.append("许可证缺少 No Warranty 段")
    if not str(license_meta.get("notice", "")).strip():
        errors.append("缺少许可证 notice")
    if license_meta.get("kind") != LICENSE_KIND:
        errors.append("许可证类型必须区分源码许可与本地参考用途")
    code_license = license_meta.get("code_license", {})
    reference_use = license_meta.get("reference_use", {})
    if "不得" not in str(code_license.get("forbidden", "")):
        errors.append("code_license 未写明再分发禁止")
    if "不镜像" not in str(reference_use.get("not_authorized", "")):
        errors.append("reference_use 未写明不镜像源码")
    for record in license_meta.get("files", []):
        file_checks += 1
        hash_checks += check_cached_record(record, errors, "license")
    license_path = CACHE_ROOT / "raw/LICENSE.md"
    if license_path.exists():
        parsed_license = parse_license(license_path.read_text(encoding="utf-8"))
        if parsed_license["sha256"] != license_meta.get("sha256"):
            errors.append("LICENSE.md 内容哈希与索引头不一致")
        if parsed_license["name"] != LICENSE_NAME:
            errors.append("LICENSE.md 标题与许可证名不一致")

    entries = index.get("entries", [])
    if not isinstance(entries, list):
        errors.append("entries 必须是数组")
        entries = []
    expected_ids = {f"react-bits-{pilot_slug(ident)}" for ident in PILOT}
    if {entry.get("id") for entry in entries} != expected_ids:
        errors.append(f"条目应为 {sorted(expected_ids)}，实际 {sorted(entry.get('id') for entry in entries)}")
    if len(entries) != len(PILOT):
        errors.append(f"条目数应为 {len(PILOT)}，实际 {len(entries)}")

    for entry in entries:
        entry_id = entry.get("id", "?")
        missing = sorted(ENTRY_KEYS - entry.keys())
        if missing:
            errors.append(f"{entry_id}: 缺少 {', '.join(missing)}")
            continue
        if entry.get("kind") != "micro_interaction":
            errors.append(f"{entry_id}: kind 必须为 micro_interaction")
        if entry.get("status") not in {"verified", "reported", "caution", "pending_license", "unavailable"}:
            errors.append(f"{entry_id}: status 不合法")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(entry.get("last_verified", ""))):
            errors.append(f"{entry_id}: last_verified 不是日期")
        for field in ("aliases", "categories", "tasks", "verify", "references", "decision_rules"):
            if not isinstance(entry[field], list) or not entry[field]:
                errors.append(f"{entry_id}: {field} 必须是非空数组")
        if not entry.get("problem"):
            errors.append(f"{entry_id}: problem 为空")
        aliases = entry.get("aliases", [])
        if not any(not alias.isascii() for alias in aliases):
            errors.append(f"{entry_id}: 缺少中文别名")

        source = entry.get("source", {})
        missing = sorted(SOURCE_KEYS - source.keys())
        if missing:
            errors.append(f"{entry_id}: source 缺少 {', '.join(missing)}")
            continue
        if source.get("license") != LICENSE_NAME:
            errors.append(f"{entry_id}: source.license 不是 MIT + Commons Clause")
        if source.get("license_kind") != LICENSE_KIND:
            errors.append(f"{entry_id}: source.license_kind 不一致")
        if not str(source.get("demo_url", "")).startswith(f"{SITE}/"):
            errors.append(f"{entry_id}: 演示地址不在官方站点")
        for record in source.get("files", []):
            file_checks += 1
            hash_checks += check_cached_record(record, errors, entry_id)

        content = entry.get("content", {})
        expected = content_hash(content)
        if content.get("content_sha256") != expected:
            errors.append(f"{entry_id}: content_sha256 不一致")
        elif source.get("content_sha256") != expected:
            errors.append(f"{entry_id}: source.content_sha256 不一致")
        else:
            hash_checks += 1

        ident = next(ident for ident in PILOT if pilot_slug(ident) == entry_id.removeprefix("react-bits-"))
        demo = content.get("official_demo", {})
        if discovery_meta:
            micro = discovery_meta["micro"].get(ident)
            if not micro:
                errors.append(f"{entry_id}: llms.txt 未包含该条目")
            elif demo.get("url") != micro["url"]:
                errors.append(f"{entry_id}: 演示地址与 llms.txt 不一致")
            if micro and content.get("summary") != micro["description"]:
                errors.append(f"{entry_id}: problem 与 llms.txt 描述不一致")
        if registry:
            variants = collect_variants(registry, ident)
            names = [variant["name"] for variant in content.get("variants", [])]
            if names != [variant["name"] for variant in variants]:
                errors.append(f"{entry_id}: 四个变体与 registry 不一致")
            canonical = next(item for item in variants if item["name"] == content.get("canonical_variant"))
            if sorted(canonical["dependencies"]) != sorted(content.get("dependencies", [])):
                errors.append(f"{entry_id}: 依赖与 registry 不一致")
            if canonical["files"] != content.get("files", []):
                errors.append(f"{entry_id}: 文件路径与 registry 不一致")
        if not content.get("dependencies"):
            errors.append(f"{entry_id}: 依赖为空")
        interaction = content.get("interaction", {})
        if not str(interaction.get("root_selector", "")).startswith(".demo-container"):
            errors.append(f"{entry_id}: 缺少官方演示页根选择器")
        if not interaction.get("controls"):
            errors.append(f"{entry_id}: 缺少控件选择器记录")
        if interaction.get("dom_observed") != today():
            errors.append(f"{entry_id}: DOM 观察日期不是今天，请重新核对")
        license_info = content.get("license", {})
        if license_info.get("name") != LICENSE_NAME:
            errors.append(f"{entry_id}: content.license 名称不一致")
        if not license_info.get("redistribution_restriction"):
            errors.append(f"{entry_id}: content.license 缺少再分发限制")
        for reference in entry.get("references", []):
            url = str(reference.get("url", ""))
            if not url.startswith(("https://www.reactbits.dev/", "https://reactbits.dev/", REPOSITORY)):
                errors.append(f"{entry_id}: 参考链接不是官方地址 {url}")

    preview = read_preview_evidence()
    preview_report = verify_preview(preview, entries, errors)

    if CACHE_ROOT.resolve().is_relative_to(ROOT.resolve()):
        errors.append("缓存目录不得位于 Git 仓库内")

    scan_targets = (
        sorted(RAW.rglob("*.json"))
        + sorted(RAW.rglob("*.txt"))
        + sorted(RAW.rglob("*.md"))
        + [INDEX]
    )
    findings = scan_credentials(scan_targets)
    if findings:
        errors.extend(f"疑似凭据内容：{item}" for item in findings)
    source_findings = scan_source_code(scan_targets)
    if source_findings:
        errors.extend(f"缓存疑似含组件源码：{item}" for item in source_findings)

    for text, expected in QUERY_EXPECTATIONS:
        result = query_index(text, 3)
        top = result["results"][0]["id"] if result["results"] else None
        passed = top == expected
        query_checks.append({"query": text, "expected": expected, "top": top, "ok": passed})
        if not passed:
            errors.append(f"查询行为异常：“{text}”期望 {expected}，实际 {top}")

    return {
        "ok": not errors,
        "preview": preview_report,
        "checked": {
            "entries": len(entries),
            "files": file_checks,
            "hashes": hash_checks,
            "queries": len(query_checks),
            "cache_files": len(scan_targets),
        },
        "cache": str(CACHE_ROOT),
        "index": str(INDEX),
        "errors": errors,
        "warnings": preview_report["issues"],
        "query_checks": query_checks,
    }


QUERY_EXPECTATIONS = [
    ("铃铛 通知 开关", "react-bits-bell-toggle"),
    ("验证码 输入 自动填充", "react-bits-code-slots"),
    ("撤销 燃烧 引线", "react-bits-fuse-button"),
    ("bell toggle notification", "react-bits-bell-toggle"),
    ("视频 字幕 时间轴", None),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="React Bits 微交互参考试点索引")
    subparsers = parser.add_subparsers(dest="command", required=True)
    sync_parser = subparsers.add_parser("sync")
    sync_parser.add_argument("--from-cache", action="store_true", help="不联网，使用已缓存官方文件重建索引")
    query_parser = subparsers.add_parser("query")
    query_parser.add_argument("query")
    query_parser.add_argument("--limit", type=int, default=3)
    query_parser.add_argument("--json", action="store_true")
    subparsers.add_parser("verify")
    subparsers.add_parser("capabilities")
    args = parser.parse_args()
    try:
        if args.command == "sync":
            result = sync(args.from_cache)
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
                "implemented": [
                    "sync",
                    "sync --from-cache",
                    "query",
                    "verify",
                    "capabilities",
                    "preview（scripts/react_bits_preview.py）",
                ],
                "reuse": (
                    "发现来自官方 llms.txt 的 Micro 分类；元数据来自官方 shadcn 兼容 registry 索引；"
                    "许可证来自官方 LICENSE.md；只额外取一个 registry 项验证 schema，并把源码替换为哈希。"
                ),
                "boundaries": [
                    "只覆盖 BellToggle、CodeSlots、FuseButton 三个微交互",
                    "组件源码为 MIT + Commons Clause，本库不镜像、不再分发",
                    "Pro 注册表为付费内容，不在试点范围",
                    "演示页截图只作内部参考，交互结论以预览证据为准",
                ],
            }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("ok", True) else 1
    except (RuntimeError, OSError, ValueError, KeyError, IndexError, StopIteration) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())