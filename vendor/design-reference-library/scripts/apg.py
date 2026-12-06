#!/usr/bin/env python3
"""Build and query a WAI-ARIA APG behavior-contract index from pinned official sources.

The pilot deliberately reads a small, named set of official files. It does not
traverse the APG site and does not turn patterns into component API listings.
"""

from __future__ import annotations

import argparse
import copy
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
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from bs4.element import Tag
from markdownify import markdownify as markdownify_html

from search_references import query_terms, search


ROOT = Path(__file__).resolve().parent.parent
CACHE_ROOT = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "codex" / "design-reference-library" / "apg"
RAW = CACHE_ROOT / "raw"
INDEX = CACHE_ROOT / "index.json"

REPOSITORY = "https://github.com/w3c/aria-practices"
COMMIT = "f14b2490a6728cda85fd7feafbd148b3c3eaf038"
RAW_BASE = f"https://raw.githubusercontent.com/w3c/aria-practices/{COMMIT}/"
REDIRECTS_URL = "https://w3c.github.io/aria-practices/redirects.js"
INDEX_URL = f"{RAW_BASE}content/index/index.html"
LICENSE_URL = "https://www.w3.org/Consortium/Legal/copyright-software"
SHORT_NOTICE_URL = "https://www.w3.org/Consortium/Legal/2023/copyright-software-short-notice.html"
PUBLISHED_BASE = "https://www.w3.org/WAI/ARIA/apg"
APG_HOME = f"{PUBLISHED_BASE}/"

LICENSE_NAME = "W3C Software and Document License"
ARIA_QUERY_PACKAGE = "aria-query@5.3.2"
USER_AGENT = "Mozilla/5.0"
PILOT = ("dialog-modal", "combobox", "grid")
EXPECTED_DISCOVERY_TOTAL = 40
EXPECTED_EXAMPLES = {"dialog-modal": 2, "combobox": 6, "grid": 3}

REQUIRED_SECTIONS = {
    "dialog-modal": {"about", "examples", "keyboard_interaction", "roles_states_properties"},
    "combobox": {"about", "examples", "keyboard_interaction", "roles_states_properties"},
    "grid": {"about", "examples", "dataGrid", "layoutGrid", "gridNav", "roles_states_properties"},
}
KEYBOARD_GROUPS = {
    "dialog-modal": {"keyboard interaction"},
    "combobox": {
        "combobox keyboard interaction",
        "listbox popup keyboard interaction",
        "grid popup keyboard interaction",
        "tree popup keyboard interaction",
        "dialog popup keyboard interaction",
    },
    "grid": {
        "keyboard interaction for data grids",
        "keyboard interaction for layout grids",
        "keyboard interaction - setting focus and navigating inside cells",
        "whether to focus on a cell or an element inside it",
        "editing and navigating inside a cell",
    },
}

CATEGORIES = {
    "dialog-modal": ["overlay", "accessibility", "keyboard", "focus-management"],
    "combobox": ["forms", "accessibility", "keyboard", "selection"],
    "grid": ["data-display", "accessibility", "keyboard", "navigation"],
}
CHINESE_ALIASES = {
    "dialog-modal": ["对话框", "模态对话框", "弹窗", "模态弹窗"],
    "combobox": ["组合框", "下拉选择", "自动完成", "下拉列表"],
    "grid": ["网格", "数据网格", "键盘导航", "单元格导航"],
}
EXTRA_TASKS = {
    "dialog-modal": ["focus trap", "initial focus", "modal dialog", "焦点管理", "关闭对话框"],
    "combobox": ["autocomplete", "popup selection", "展开收起", "活动选项"],
    "grid": ["cell navigation", "row header", "column header", "行列标题", "编辑模式"],
}
VERIFY_ITEMS = {
    "dialog-modal": [
        "验证模态打开时背景 inert、焦点进入对话框并在内部循环、Escape 关闭",
        "核对初始焦点位置与 aria-describedby 是否适合内容结构",
    ],
    "combobox": [
        "验证展开/收起、输入过滤、活动选项与选中值在真实 DOM 中一致",
        "区分 listbox、grid、tree、dialog 四种 popup 的键盘契约",
    ],
    "grid": [
        "验证单元格导航、编辑模式以及焦点落在单元格还是内部元素的取舍",
        "核对行/列标题、行列计数与 aria-activedescendant 的使用条件",
    ],
}
QUERY_EXPECTATIONS = [
    ("对话框 焦点", "apg-dialog-modal"),
    ("组合框 键盘", "apg-combobox"),
    ("网格 键盘导航", "apg-grid"),
    ("dialog focus trap", "apg-dialog-modal"),
    ("视频播放器", None),
]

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
    "adapter", "type", "repository", "commit", "pattern_url", "raw_pattern_url",
    "license", "license_url", "license_source", "fetched_at", "files",
    "pattern_sha256", "content_sha256", "aria_query", "cross_index", "examples",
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


def clean_markdown(text: str) -> str:
    text = text.replace("\r\n", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"[ \t]+([,.;:!?])", r"\1", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-")


def load_adapter() -> dict:
    payload = read_json(ROOT / "adapters.json")
    adapter = next(item for item in payload["adapters"] if item["id"] == "apg")
    for field in ("id", "source_id", "type", "commit", "repository", "license", "license_url"):
        if not adapter.get(field):
            raise RuntimeError(f"adapters.json 缺少 APG 字段：{field}")
    if adapter["commit"] != COMMIT:
        raise RuntimeError("adapters.json 的 APG commit 与脚本固定版本不一致")
    return adapter


def resolve_executable(candidates: tuple[str, ...], label: str) -> str:
    for name in candidates:
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError(f"未找到 {label}")


def run_process(command: list[str], timeout: int = 180) -> str:
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()[:500]
        raise RuntimeError(f"命令失败（{' '.join(command[:3])}）：{detail}")
    return result.stdout


def fetch_url(url: str, timeout: int = 60) -> tuple[bytes, str]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    last_error: Exception | None = None
    for _ in range(2):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                content_type = response.headers.get("Content-Type", "")
                return response.read(), content_type
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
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


def fetch_and_cache(url: str, relative: str, commit: str | None = None, raw_path: str | None = None) -> tuple[bytes, dict]:
    data, content_type = fetch_url(url)
    meta = {
        "url": url,
        "http_status": 200,
        "content_type": content_type,
        "command": f"GET {url}",
        "user_agent": USER_AGENT,
    }
    if commit:
        meta["commit"] = commit
    if raw_path:
        meta["repository"] = REPOSITORY
        meta["raw_path"] = raw_path
    record = write_cached_bytes(relative, data, meta)
    return data, record


def record_for(relative: str) -> dict:
    meta_path = CACHE_ROOT / (relative + ".meta.json")
    if not meta_path.exists():
        raise RuntimeError(f"缓存缺少元数据：{relative}；先运行 sync")
    record = read_json(meta_path)
    if not isinstance(record, dict):
        raise RuntimeError(f"缓存元数据格式异常：{relative}")
    return record


def read_cached(relative: str, expected_url: str | None = None, expected_commit: str | None = None) -> tuple[bytes, dict]:
    path = CACHE_ROOT / relative
    if not path.is_file():
        raise RuntimeError(f"缓存文件不存在：{relative}；先运行 sync")
    record = record_for(relative)
    data = path.read_bytes()
    if sha256_bytes(data) != record.get("sha256") or len(data) != record.get("bytes"):
        raise RuntimeError(f"缓存文件已变化：{relative}")
    if expected_url and record.get("url") != expected_url:
        raise RuntimeError(f"缓存来源不一致：{relative}")
    if expected_commit and record.get("commit") != expected_commit:
        raise RuntimeError(f"缓存 commit 不一致：{relative}")
    return data, record


def text_of(data: bytes, label: str) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RuntimeError(f"{label} 不是 UTF-8 文本") from exc


def parse_redirects(text: str) -> list[dict]:
    body = re.sub(r"^\s*export\s+default\s*", "", text.strip()).rstrip(";")
    body = re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*):', r'\1"\2":', body)
    body = re.sub(r'(?m)^(\s*)([A-Za-z_][A-Za-z0-9_]*):', r'\1"\2":', body)
    body = re.sub(r",\s*([}\]])", r"\1", body)
    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise RuntimeError("官方 redirects.js 不是可解析的条目数组") from exc
    if not isinstance(payload, list) or not payload:
        raise RuntimeError("官方 redirects.js 没有条目")
    return payload


def clean_redirect_aliases(values: list[str]) -> list[str]:
    aliases = []
    for value in values:
        value = str(value).strip()
        if not value:
            continue
        if re.fullmatch(r"(?:example|examples-\d+|issue-container-generatedID-\d+|h-note-\d+)", value):
            continue
        aliases.append(value)
    return list(dict.fromkeys(aliases))


def discover_patterns(redirects: list[dict], slugs: tuple[str, ...] | list[str]) -> dict:
    by_slug: dict[str, dict] = {}
    for entry in redirects:
        target = str(entry.get("to", ""))
        path = urlparse(target).path.rstrip("/")
        if "/patterns/" not in path:
            continue
        slug = path.rsplit("/", 1)[-1]
        by_slug[slug] = entry
    selected = []
    for slug in slugs:
        entry = by_slug.get(slug)
        if not entry:
            raise RuntimeError(f"官方 redirects.js 中没有模式：{slug}")
        target = str(entry["to"])
        selected.append(
            {
                "slug": slug,
                "name": str(entry.get("name", slug)),
                "url": target,
                "aliases": clean_redirect_aliases(list(entry.get("redirect", []))),
                "raw_pattern_path": f"content/patterns/{slug}/{slug}-pattern.html",
            }
        )
    return {"source": REDIRECTS_URL, "total_entries": len(redirects), "patterns": selected}


def extract_index_vocabulary(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    tables = soup.find_all("table")
    if len(tables) < 2:
        raise RuntimeError("官方 index.html 缺少角色/属性交叉索引表")
    roles = {
        code.get_text(strip=True)
        for code in tables[0].select("tbody tr td:first-child code")
        if code.get_text(strip=True)
    }
    properties = {
        code.get_text(strip=True)
        for code in tables[1].select("tbody tr td:first-child code")
        if code.get_text(strip=True)
    }
    if not roles or not properties:
        raise RuntimeError("官方 index.html 的角色或属性表为空")
    return {"roles": sorted(roles), "properties": sorted(properties)}


def install_aria_query() -> dict:
    tool_dir = CACHE_ROOT / "tooling" / "aria-query"
    package_dir = tool_dir / "node_modules" / "aria-query"
    npm_path = resolve_executable(("npm.cmd", "npm.exe", "npm") if os.name == "nt" else ("npm",), "npm")
    node_path = resolve_executable(("node.exe", "node") if os.name == "nt" else ("node",), "node")
    if not (package_dir / "package.json").exists():
        run_process(
            [
                npm_path,
                "install",
                "--prefix",
                str(tool_dir),
                "--no-package-lock",
                "--no-save",
                "--silent",
                ARIA_QUERY_PACKAGE,
            ],
            timeout=240,
        )
    script = (
        "const q=require(process.argv[1]);"
        "process.stdout.write(JSON.stringify({"
        "roles:[...q.roles.keys()].sort(),"
        "properties:[...q.aria.keys()].sort()"
        "}));"
    )
    stdout = run_process([node_path, "-e", script, str(package_dir)])
    payload = json.loads(stdout)
    package = read_json(package_dir / "package.json")
    if not isinstance(package, dict) or package.get("version") != "5.3.2":
        raise RuntimeError("aria-query 版本不是 5.3.2")
    if package.get("license") != "Apache-2.0":
        raise RuntimeError("aria-query 许可证不是 Apache-2.0")
    payload.update(
        {
            "package": f"{package['name']}@{package['version']}",
            "license": package["license"],
            "tool_path": str(package_dir),
        }
    )
    return payload


def parse_section(section: Tag, level: int, slug: str, pattern_url: str) -> dict:
    heading_el = section.find(["h2", "h3"], recursive=False)
    heading = heading_el.get_text(" ", strip=True) if heading_el else ""
    section_id = section.get("id") or slugify(heading)
    nodes = [child for child in section.children if child is not heading_el]
    nested = [child for child in nodes if isinstance(child, Tag) and child.name == "section"]
    flat = [child for child in nodes if not (isinstance(child, Tag) and child.name == "section")]
    h3_children = []
    body_markdown = ""
    if any(isinstance(child, Tag) and child.name == "h3" for child in flat):
        body_markdown, h3_children = split_h3_groups(flat, section_id, level, slug, pattern_url)
    else:
        body_markdown = fragment_markdown(flat, slug, pattern_url)
    children = [parse_section(child, level + 1, slug, pattern_url) for child in nested]
    children.extend(h3_children)
    return {
        "id": section_id,
        "heading": heading,
        "level": level,
        "markdown": body_markdown,
        "children": children,
    }


def split_h3_groups(nodes: list, parent_id: str, level: int, slug: str, pattern_url: str) -> tuple[str, list[dict]]:
    intro: list = []
    groups: list[dict] = []
    current: dict | None = None
    for node in nodes:
        if isinstance(node, Tag) and node.name == "h3":
            if current:
                groups.append(current)
            current = {"heading": node.get_text(" ", strip=True), "nodes": []}
            continue
        if current:
            current["nodes"].append(node)
        else:
            intro.append(node)
    if current:
        groups.append(current)
    children = []
    used = {parent_id}
    for group in groups:
        base_id = slugify(group["heading"])
        group_id = base_id if base_id not in used else f"{parent_id}--{base_id}"
        used.add(group_id)
        children.append(
            {
                "id": group_id,
                "heading": group["heading"],
                "level": level + 1,
                "markdown": fragment_markdown(group["nodes"], slug, pattern_url),
                "children": [],
            }
        )
    return fragment_markdown(intro, slug, pattern_url), children


def fragment_markdown(nodes: list, slug: str, pattern_url: str) -> str:
    container = BeautifulSoup("<div></div>", "html.parser").div
    for node in nodes:
        container.append(copy.copy(node))
    for tag in container.select("script, style, iframe, img, svg, nav"):
        tag.decompose()
    rendered = markdownify_html(str(container), heading_style="ATX", bullets="-")
    return absolutize_links(clean_markdown(rendered), slug, pattern_url)


def absolutize_links(markdown: str, slug: str, pattern_url: str) -> str:
    def replace(match: re.Match) -> str:
        href = match.group(1)
        if href.startswith(("http://", "https://", "mailto:")):
            return match.group(0)
        if href.startswith("#"):
            return f"]({pattern_url}{href})"
        cleaned = href
        while cleaned.startswith("../"):
            cleaned = cleaned[3:]
        if cleaned.startswith("./"):
            cleaned = cleaned[2:]
        example = re.fullmatch(r"(?:.*/)?examples/([a-z0-9-]+)\.html(?:#(.+))?", cleaned)
        if example:
            url = f"{PUBLISHED_BASE}/patterns/{slug}/examples/{example.group(1)}/"
            fragment = f"#{example.group(2)}" if example.group(2) else ""
            return f"]({url}{fragment})"
        pattern = re.fullmatch(r"(?:.*/)?([a-z0-9-]+)/\1-pattern\.html(?:#(.+))?", cleaned)
        if pattern:
            url = f"{PUBLISHED_BASE}/patterns/{pattern.group(1)}/"
            fragment = f"#{pattern.group(2)}" if pattern.group(2) else ""
            return f"]({url}{fragment})"
        practice = re.fullmatch(r"practices/([a-z0-9-]+)/[a-z0-9-]+-practice\.html(?:#(.+))?", cleaned)
        if practice:
            url = f"{PUBLISHED_BASE}/practices/{practice.group(1)}/"
            fragment = f"#{practice.group(2)}" if practice.group(2) else ""
            return f"]({url}{fragment})"
        return match.group(0)

    return re.sub(r"\]\(([^)\s]+)\)", replace, markdown)


def parse_examples(section: Tag, slug: str) -> list[dict]:
    examples = []
    seen = set()
    for anchor in section.select("a[href]"):
        href = anchor.get("href", "")
        if not href or href.startswith(("http://", "https://", "#")):
            continue
        match = re.fullmatch(r"examples/([a-z0-9-]+)\.html", href)
        if not match:
            raise RuntimeError(f"{slug} 的官方示例链接无法解析：{href}")
        name = match.group(1)
        if name in seen:
            continue
        seen.add(name)
        title = anchor.get_text(" ", strip=True)
        li = anchor.find_parent("li")
        text = li.get_text(" ", strip=True) if li else title
        description = text
        if description.startswith(title):
            description = description[len(title):]
        description = description.lstrip(": ").strip()
        examples.append(
            {
                "name": name,
                "title": title,
                "description": description,
                "raw_path": f"content/patterns/{slug}/examples/{name}.html",
                "published_url": f"{PUBLISHED_BASE}/patterns/{slug}/examples/{name}/",
            }
        )
    if not examples:
        raise RuntimeError(f"{slug} 没有解析到官方示例")
    return examples


def parse_pattern(html: str, pattern_meta: dict) -> dict:
    slug = pattern_meta["slug"]
    pattern_url = pattern_meta["url"]
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main")
    if not main:
        raise RuntimeError(f"{slug} 的官方模式页缺少 main")
    h1 = main.find("h1")
    name = h1.get_text(" ", strip=True) if h1 else pattern_meta["name"]
    sections = [parse_section(section, 2, slug, pattern_url) for section in main.find_all("section", recursive=False)]
    if not sections:
        raise RuntimeError(f"{slug} 的官方模式页没有 section")
    section_by_id = {section["id"]: section for section in sections}
    missing = sorted(REQUIRED_SECTIONS[slug] - section_by_id.keys())
    if missing:
        raise RuntimeError(f"{slug} 缺少必需章节：{', '.join(missing)}")
    about = section_by_id["about"]
    examples = parse_examples_from_html(html, slug)
    roles_section_tag = soup.find("section", id="roles_states_properties")
    if not roles_section_tag:
        raise RuntimeError(f"{slug} 的官方模式页缺少 roles_states_properties 章节")
    roles_section = section_by_id["roles_states_properties"]
    roles = sorted({a.get_text(" ", strip=True) for a in roles_section_tag.select("a.role-reference") if a.get_text(strip=True)})
    roles_text = roles_section_tag.get_text(" ", strip=True)
    aria_terms = sorted(set(re.findall(r"aria-[a-z]+", roles_text)))
    if not roles:
        raise RuntimeError(f"{slug} 没有解析到 ARIA 角色")
    if not aria_terms:
        raise RuntimeError(f"{slug} 没有解析到 ARIA 状态/属性")
    summary = ""
    about_soup = BeautifulSoup(html, "html.parser")
    about_section = about_soup.find("section", id="about")
    if about_section:
        paragraph = about_section.find("p")
        if paragraph:
            summary = re.sub(r"\s+", " ", paragraph.get_text(" ", strip=True)).strip()
            summary = re.sub(r"\s+([,.;:!?])", r"\1", summary)
    if not summary:
        summary = clean_markdown(about["markdown"]).split("\n\n", 1)[0]
    selection_rules = []
    if about_section:
        for item in about_section.find_all("li"):
            if item.find_parent("li"):
                continue
            text = re.sub(r"\s+", " ", item.get_text(" ", strip=True)).strip()
            if text:
                selection_rules.append(text)
    headings = []

    def walk(node: dict) -> None:
        headings.append(node["heading"])
        for child in node["children"]:
            walk(child)

    for section in sections:
        walk(section)
    keyboard_groups = collect_keyboard_groups(sections)
    alias_set = set(pattern_meta.get("aliases", []))
    for group in keyboard_groups:
        group["anchor_known"] = group["id"] in alias_set
    content = {
        "summary": summary,
        "about_markdown": full_markdown(about, False),
        "selection_rules": selection_rules,
        "sections": sections,
        "keyboard": {
            "groups": keyboard_groups,
            "headings": [group["heading"] for group in keyboard_groups],
        },
        "aria": {
            "roles": roles,
            "states_properties": aria_terms,
            "markdown": full_markdown(roles_section, False),
        },
        "examples": examples,
        "headings": headings,
    }
    return {"name": name, "content": content}


def full_markdown(node: dict, include_heading: bool = True) -> str:
    parts = []
    if include_heading and node.get("heading"):
        parts.append("#" * int(node.get("level", 2)) + " " + node["heading"])
    if node.get("markdown"):
        parts.append(node["markdown"])
    for child in node.get("children", []):
        parts.append(full_markdown(child, True))
    return clean_markdown("\n\n".join(parts))


def is_keyboard_node(node: dict) -> bool:
    heading = str(node.get("heading", "")).casefold()
    return node.get("id") in {"keyboard_interaction", "gridNav"} or "keyboard interaction" in heading


def collect_keyboard_groups(sections: list[dict]) -> list[dict]:
    groups: list[dict] = []

    def add_group(node: dict, parent_heading: str | None, full_children: bool) -> None:
        parts = [node.get("markdown", "")]
        if full_children:
            for child in node.get("children", []):
                parts.append(full_markdown(child, True))
        else:
            for child in node.get("children", []):
                if str(child.get("heading", "")).casefold() == "note":
                    parts.append(full_markdown(child, True))
        groups.append(
            {
                "id": node["id"],
                "heading": node["heading"],
                "level": node["level"],
                "parent_heading": parent_heading,
                "markdown": clean_markdown("\n\n".join(part for part in parts if part)),
            }
        )

    def walk(node: dict, parent_heading: str | None = None) -> None:
        if is_keyboard_node(node):
            add_group(node, parent_heading, False)
            for child in node.get("children", []):
                if str(child.get("heading", "")).casefold() == "note":
                    continue
                add_group(child, node["heading"], True)
            return
        for child in node.get("children", []):
            walk(child, node["heading"])

    for section in sections:
        walk(section)
    return groups


def extract_license_terms(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main") or soup
    for tag in main.select("nav, script, style, header, footer"):
        tag.decompose()
    text = main.get_text("\n", strip=True)
    start = text.find("This work is being provided")
    if start < 0:
        raise RuntimeError("W3C 许可证页面缺少授权条款正文")
    end = text.find("\nVersions", start)
    terms = text[start:end if end > 0 else None]
    return clean_markdown(terms)


def copyright_year_from_home(html: str) -> tuple[int, str]:
    match = re.search(r"Copyright\s*(?:&copy;|©)\s*(\d{4})", html)
    if match:
        return int(match.group(1)), "apg_home"
    return date.today().year, "access_date"


def build_license(bundle: dict) -> dict:
    year = bundle["copyright_year"]
    copyright_text = f"Copyright © {year} World Wide Web Consortium. All Rights Reserved."
    notice = (
        f"WAI-ARIA Authoring Practices Guide (APG): {REPOSITORY}/tree/{COMMIT}\n"
        f"{copyright_text}\n"
        "This work is distributed under the W3C® Software and Document License [1] in the hope that it will "
        "be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS "
        "FOR A PARTICULAR PURPOSE.\n"
        f"[1] {LICENSE_URL}"
    )
    files = [
        bundle["license_record"],
        bundle["terms_record"],
        bundle["short_notice_record"],
        bundle["home_record"],
    ]
    return {
        "name": LICENSE_NAME,
        "url": LICENSE_URL,
        "short_notice_url": SHORT_NOTICE_URL,
        "source": f"{REPOSITORY}/blob/{COMMIT}/LICENSE.md",
        "source_text": bundle["license_md"].strip(),
        "copyright": copyright_text,
        "copyright_year": year,
        "copyright_year_source": bundle["copyright_year_source"],
        "notice": notice,
        "terms": bundle["license_terms"],
        "files": files,
        "mit_field_note": "package.json 的 MIT 字段不适用于 APG 内容；内容许可以 LICENSE.md 与 W3C Software and Document License 为准。",
    }


def parse_examples_from_html(html: str, slug: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    section = soup.find("section", id="examples")
    if not section:
        raise RuntimeError(f"{slug} 的官方模式页缺少 examples 章节")
    return parse_examples(section, slug)


def fetch_bundle(slugs: tuple[str, ...] | list[str], adapter: dict) -> dict:
    redirects_bytes, redirects_record = fetch_and_cache(REDIRECTS_URL, "raw/redirects.js")
    redirects_text = text_of(redirects_bytes, "redirects.js")
    redirects = parse_redirects(redirects_text)
    discovery = discover_patterns(redirects, slugs)

    index_bytes, index_record = fetch_and_cache(
        INDEX_URL, "raw/index.html", commit=COMMIT, raw_path="content/index/index.html"
    )
    license_bytes, license_record = fetch_and_cache(
        f"{RAW_BASE}LICENSE.md", "raw/LICENSE.md", commit=COMMIT, raw_path="LICENSE.md"
    )
    terms_bytes, terms_record = fetch_and_cache(LICENSE_URL, "raw/license/copyright-software.html")
    short_bytes, short_record = fetch_and_cache(
        SHORT_NOTICE_URL, "raw/license/software-license-short-notice.html"
    )
    home_bytes, home_record = fetch_and_cache(APG_HOME, "raw/apg-home.html")

    vocabulary = install_aria_query()
    vocabulary_record = write_cached_bytes(
        "raw/aria-vocabulary.json",
        (json.dumps(vocabulary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        {
            "url": f"https://www.npmjs.com/package/{ARIA_QUERY_PACKAGE}",
            "command": f"npm install aria-query@5.3.2 + node vocabulary dump",
            "package": vocabulary["package"],
            "license": vocabulary["license"],
            "tool_path": vocabulary["tool_path"],
        },
    )

    patterns = {}
    for pattern in discovery["patterns"]:
        slug = pattern["slug"]
        pattern_bytes, pattern_record = fetch_and_cache(
            RAW_BASE + pattern["raw_pattern_path"],
            f"raw/patterns/{slug}/pattern.html",
            commit=COMMIT,
            raw_path=pattern["raw_pattern_path"],
        )
        pattern_text = text_of(pattern_bytes, f"{slug} pattern")
        links = parse_examples_from_html(pattern_text, slug)
        examples = {}
        for link in links:
            example_bytes, example_record = fetch_and_cache(
                RAW_BASE + link["raw_path"],
                f"raw/patterns/{slug}/examples/{link['name']}.html",
                commit=COMMIT,
                raw_path=link["raw_path"],
            )
            examples[link["name"]] = {"record": example_record, "bytes": len(example_bytes)}
        patterns[slug] = {
            "html": pattern_text,
            "record": pattern_record,
            "links": links,
            "examples": examples,
        }

    year, year_source = copyright_year_from_home(text_of(home_bytes, "APG home"))
    return {
        "redirects_text": redirects_text,
        "redirects_record": redirects_record,
        "index_text": text_of(index_bytes, "index.html"),
        "index_record": index_record,
        "license_md": text_of(license_bytes, "LICENSE.md"),
        "license_record": license_record,
        "license_terms": extract_license_terms(text_of(terms_bytes, "W3C license")),
        "terms_record": terms_record,
        "short_notice_text": text_of(short_bytes, "W3C short notice"),
        "short_notice_record": short_record,
        "home_text": text_of(home_bytes, "APG home"),
        "home_record": home_record,
        "copyright_year": year,
        "copyright_year_source": year_source,
        "vocabulary": vocabulary,
        "vocabulary_record": vocabulary_record,
        "patterns": patterns,
    }


def cached_bundle(slugs: tuple[str, ...] | list[str]) -> dict:
    redirects_bytes, redirects_record = read_cached("raw/redirects.js", expected_url=REDIRECTS_URL)
    redirects_text = text_of(redirects_bytes, "redirects.js")
    redirects = parse_redirects(redirects_text)
    discovery = discover_patterns(redirects, slugs)

    index_bytes, index_record = read_cached(
        "raw/index.html", expected_url=INDEX_URL, expected_commit=COMMIT
    )
    license_bytes, license_record = read_cached(
        "raw/LICENSE.md", expected_url=f"{RAW_BASE}LICENSE.md", expected_commit=COMMIT
    )
    terms_bytes, terms_record = read_cached(
        "raw/license/copyright-software.html", expected_url=LICENSE_URL
    )
    short_bytes, short_record = read_cached(
        "raw/license/software-license-short-notice.html", expected_url=SHORT_NOTICE_URL
    )
    home_bytes, home_record = read_cached("raw/apg-home.html", expected_url=APG_HOME)
    vocabulary_bytes, vocabulary_record = read_cached("raw/aria-vocabulary.json")
    vocabulary = json.loads(text_of(vocabulary_bytes, "aria vocabulary"))
    if vocabulary.get("package") != ARIA_QUERY_PACKAGE:
        raise RuntimeError("缓存的 aria-query 版本与适配器固定版本不一致")

    patterns = {}
    for pattern in discovery["patterns"]:
        slug = pattern["slug"]
        pattern_bytes, pattern_record = read_cached(
            f"raw/patterns/{slug}/pattern.html",
            expected_url=RAW_BASE + pattern["raw_pattern_path"],
            expected_commit=COMMIT,
        )
        pattern_text = text_of(pattern_bytes, f"{slug} pattern")
        links = parse_examples_from_html(pattern_text, slug)
        examples = {}
        for link in links:
            example_bytes, example_record = read_cached(
                f"raw/patterns/{slug}/examples/{link['name']}.html",
                expected_url=RAW_BASE + link["raw_path"],
                expected_commit=COMMIT,
            )
            examples[link["name"]] = {"record": example_record, "bytes": len(example_bytes)}
        patterns[slug] = {
            "html": pattern_text,
            "record": pattern_record,
            "links": links,
            "examples": examples,
        }

    year, year_source = copyright_year_from_home(text_of(home_bytes, "APG home"))
    return {
        "redirects_text": redirects_text,
        "redirects_record": redirects_record,
        "index_text": text_of(index_bytes, "index.html"),
        "index_record": index_record,
        "license_md": text_of(license_bytes, "LICENSE.md"),
        "license_record": license_record,
        "license_terms": extract_license_terms(text_of(terms_bytes, "W3C license")),
        "terms_record": terms_record,
        "short_notice_text": text_of(short_bytes, "W3C short notice"),
        "short_notice_record": short_record,
        "home_text": text_of(home_bytes, "APG home"),
        "home_record": home_record,
        "copyright_year": year,
        "copyright_year_source": year_source,
        "vocabulary": vocabulary,
        "vocabulary_record": vocabulary_record,
        "patterns": patterns,
    }


KEY_WORDS = (
    "Tab",
    "Shift",
    "Escape",
    "Enter",
    "Space",
    "Down Arrow",
    "Up Arrow",
    "Left Arrow",
    "Right Arrow",
    "Home",
    "End",
    "Page Up",
    "Page Down",
)


def normalized_entry(
    meta: dict,
    data: dict,
    adapter: dict,
    vocabulary: dict,
    official_vocabulary: dict,
) -> dict:
    parsed = parse_pattern(data["html"], meta)
    content = parsed["content"]
    slug = meta["slug"]
    alias_set = set(meta["aliases"])
    aliases = [
        parsed["name"],
        parsed["name"].removesuffix(" Pattern"),
        slug,
        f"apg {slug}",
        f"wai-aria {slug}",
        *meta["aliases"],
        *CHINESE_ALIASES[slug],
    ]
    aliases = list(dict.fromkeys(alias for alias in aliases if alias))

    keyboard_text = "\n".join(group["markdown"] for group in content["keyboard"]["groups"])
    keys = [key for key in KEY_WORDS if key.casefold() in keyboard_text.casefold()]
    tasks = [
        *content["headings"],
        *(example["title"] for example in content["examples"]),
        *content["aria"]["roles"],
        *content["aria"]["states_properties"],
        *keys,
        *EXTRA_TASKS[slug],
    ]
    tasks = list(dict.fromkeys(task for task in tasks if task))

    example_items = []
    example_records = []
    for link in data["links"]:
        example_record = data["examples"][link["name"]]["record"]
        example_records.append(example_record)
        example_items.append(
            {
                **link,
                "url": link["published_url"],
                "raw_path": example_record["path"],
                "sha256": example_record["sha256"],
                "bytes": example_record["bytes"],
            }
        )
    content["examples"] = example_items
    missing_roles = [role for role in content["aria"]["roles"] if role not in official_vocabulary["roles"]]
    missing_properties = [
        prop
        for prop in content["aria"]["states_properties"]
        if prop not in official_vocabulary["properties"]
    ]
    content["aria"]["cross_index"] = {
        "source": INDEX_URL,
        "roles_missing": missing_roles,
        "properties_missing": missing_properties,
    }
    content["aria"]["vocabulary"] = {
        "package": vocabulary["package"],
        "license": vocabulary["license"],
    }

    references = [
        {
            "name": f"WAI-ARIA APG {parsed['name']}",
            "url": meta["url"],
            "role": "accessibility_contract",
            "focus": "About、Keyboard Interaction、ARIA Roles/States/Properties 与官方示例入口",
            "license": LICENSE_NAME,
            "license_url": LICENSE_URL,
        }
    ]
    for example in example_items:
        references.append(
            {
                "name": f"官方示例：{example['title']}",
                "url": example["url"],
                "role": "implementation_example",
                "focus": example["description"] or example["title"],
                "license": LICENSE_NAME,
                "license_url": LICENSE_URL,
            }
        )
    references.append(
        {
            "name": "APG Examples by Role and Property",
            "url": f"{PUBLISHED_BASE}/index/",
            "role": "source_discovery",
            "focus": "按 ARIA 角色与属性交叉查找官方示例",
            "license": LICENSE_NAME,
            "license_url": LICENSE_URL,
        }
    )

    verify_items = [
        "逐项验证官方 Keyboard Interaction 列出的按键、焦点移动与关闭行为",
        "用读屏软件确认角色、状态与属性在真实 DOM 上被正确表达",
        "核对官方示例与项目实现差异；APG 只定义行为契约，不提供品牌视觉",
        *VERIFY_ITEMS[slug],
    ]
    content["content_sha256"] = sha256_text(
        json.dumps(content, ensure_ascii=False, sort_keys=True)
    )
    return {
        "id": f"apg-{slug}",
        "name": parsed["name"],
        "title": f"WAI-ARIA APG {parsed['name']}",
        "kind": "behavior_contract",
        "categories": CATEGORIES[slug],
        "aliases": aliases,
        "problem": content["summary"],
        "tasks": tasks,
        "decision_rules": content["selection_rules"],
        "verify": verify_items,
        "references": references,
        "status": "verified",
        "last_verified": today(),
        "source": {
            "adapter": adapter["id"],
            "type": adapter["type"],
            "repository": REPOSITORY,
            "commit": COMMIT,
            "pattern_url": meta["url"],
            "raw_pattern_url": RAW_BASE + meta["raw_pattern_path"],
            "license": LICENSE_NAME,
            "license_url": LICENSE_URL,
            "license_source": "LICENSE.md",
            "fetched_at": data["record"]["fetched_at"],
            "files": [data["record"], *example_records],
            "pattern_sha256": data["record"]["sha256"],
            "content_sha256": content["content_sha256"],
            "aria_query": {
                "package": vocabulary["package"],
                "license": vocabulary["license"],
            },
            "cross_index": content["aria"]["cross_index"],
            "examples": [
                {
                    "name": example["name"],
                    "raw_path": example["raw_path"],
                    "url": example["url"],
                    "sha256": example["sha256"],
                }
                for example in example_items
            ],
        },
        "content": content,
    }


def build_index(bundle: dict, adapter: dict, slugs: tuple[str, ...] | list[str]) -> dict:
    redirects = parse_redirects(bundle["redirects_text"])
    discovery = discover_patterns(redirects, slugs)
    official_vocabulary = extract_index_vocabulary(bundle["index_text"])
    vocabulary = bundle["vocabulary"]
    license_info = build_license(bundle)
    entries = []
    for meta in discovery["patterns"]:
        data = bundle["patterns"][meta["slug"]]
        entries.append(
            normalized_entry(meta, data, adapter, vocabulary, official_vocabulary)
        )
    entries.sort(key=lambda entry: entry["id"])
    redirects_record = bundle["redirects_record"]
    index_record = bundle["index_record"]
    vocabulary_record = bundle["vocabulary_record"]
    header = {
        "id": adapter["id"],
        "source_id": adapter["source_id"],
        "type": adapter["type"],
        "repository": REPOSITORY,
        "commit": COMMIT,
        "redirects_url": REDIRECTS_URL,
        "index_url": INDEX_URL,
        "license": {
            "name": license_info["name"],
            "url": license_info["url"],
            "source": license_info["source"],
        },
        "cache": adapter.get("cache", ""),
        "generated_at": now_iso(),
        "discovery": {
            "source": REDIRECTS_URL,
            "total_entries": discovery["total_entries"],
            "expected_total": EXPECTED_DISCOVERY_TOTAL,
            "selected": list(slugs),
            "file": redirects_record["path"],
            "sha256": redirects_record["sha256"],
            "fetched_at": redirects_record["fetched_at"],
        },
        "license_metadata": license_info,
        "vocabulary": {
            "official_index": {
                "file": index_record["path"],
                "sha256": index_record["sha256"],
                **official_vocabulary,
            },
            "aria_query": {
                "file": vocabulary_record["path"],
                "sha256": vocabulary_record["sha256"],
                "package": vocabulary["package"],
                "license": vocabulary["license"],
                "roles": vocabulary["roles"],
                "properties": vocabulary["properties"],
            },
        },
    }
    return {
        "schema_version": 1,
        "kind": "behavior_contract_index",
        "adapter": header,
        "entries": entries,
    }


def load_index() -> dict:
    if not INDEX.exists():
        raise RuntimeError(f"尚未建立索引：{INDEX}；先运行 sync")
    return read_json(INDEX)


def excerpt(text: str, limit: int = 1400) -> str:
    text = clean_markdown(text)
    if len(text) <= limit:
        return text
    cut = text[:limit]
    split = cut.rfind("\n\n")
    if split > limit * 0.55:
        cut = cut[:split]
    return cut.rstrip() + "…"


KEYBOARD_HINTS = (
    "keyboard",
    "键盘",
    "focus",
    "焦点",
    "tab",
    "escape",
    "arrow",
    "方向",
    "enter",
    "home",
    "end",
    "close",
    "关闭",
    "operate",
    "操作",
)
ARIA_HINTS = ("aria", "role", "角色", "state", "状态", "property", "属性", "screen reader", "读屏", "无障碍")


def select_keyboard_groups(groups: list[dict], text: str) -> list[dict]:
    if not groups:
        return []
    lower = text.casefold()
    terms = [term for term, _, _ in query_terms(text)]
    scored = []
    for index, group in enumerate(groups):
        heading = group["heading"].casefold()
        body = group["markdown"].casefold()
        score = sum((5 if term in heading else 0) + (1 if term in body else 0) for term in terms)
        scored.append((score, index, group))
    has_hint = any(hint in lower for hint in KEYBOARD_HINTS)
    if has_hint:
        positive = [row for row in scored if row[0] > 0]
        selected = positive or scored[:2]
    else:
        selected = scored[:1]
    selected = sorted(selected, key=lambda row: (-row[0], row[1]))[:2]
    return [row[2] for row in selected]


def group_url(entry: dict, group: dict) -> str:
    pattern_url = entry["source"]["pattern_url"]
    anchor = group.get("id")
    if group.get("anchor_known") and anchor:
        return f"{pattern_url}#{anchor}"
    return pattern_url


def trimmed_result(entry: dict, text: str) -> dict:
    content = entry["content"]
    source = entry["source"]
    groups = select_keyboard_groups(content["keyboard"]["groups"], text)
    lower = text.casefold()
    include_aria = any(hint in lower for hint in ARIA_HINTS) or not groups
    return {
        "id": entry["id"],
        "title": entry["title"],
        "kind": entry["kind"],
        "problem": entry["problem"],
        "guidance": {
            "summary": content["summary"],
            "selection_rules": content["selection_rules"][:6],
            "keyboard": [
                {
                    "heading": group["heading"],
                    "parent_heading": group.get("parent_heading"),
                    "excerpt": excerpt(group["markdown"]),
                    "url": group_url(entry, group),
                }
                for group in groups
            ],
            "keyboard_outline": [
                {
                    "heading": group["heading"],
                    "parent_heading": group.get("parent_heading"),
                    "url": group_url(entry, group),
                }
                for group in content["keyboard"]["groups"]
            ],
            "aria": {
                "roles": content["aria"]["roles"],
                "states_properties": content["aria"]["states_properties"],
                "excerpt": excerpt(content["aria"]["markdown"], 1000) if include_aria else "",
            },
        },
        "official_examples": [
            {
                "name": example["name"],
                "title": example["title"],
                "description": example["description"],
                "url": example["url"],
            }
            for example in content["examples"]
        ],
        "references": entry["references"],
        "source": {
            "repository": source["repository"],
            "commit": source["commit"],
            "license": source["license"],
            "license_url": source["license_url"],
            "fetched_at": source["fetched_at"],
            "aria_query": source["aria_query"],
        },
        "status": entry["status"],
        "note": "行为约定来自固定 commit 的官方 APG 文案；示例交互需在项目里按实际实现另行验证。",
    }


def query_index(text: str, limit: int = 3) -> dict:
    entries = load_index()["entries"]
    matches = search(entries, text)[:limit]
    return {
        "query": text,
        "match_type": "behavior_contract" if matches else "none",
        "returned": len(matches),
        "results": [trimmed_result(entry, text) for entry in matches],
        "note": "结果包含键盘行为、ARIA 契约与官方示例链接，不是组件 API 清单。",
    }


def print_query(result: dict) -> None:
    if not result["results"]:
        print(f"没有匹配的 APG 行为契约：{result['query']}")
        return
    for item in result["results"]:
        print(f"[{result['match_type']}] {item['title']} ({item['id']})")
        print(f"  适用：{item['problem']}")
        for group in item["guidance"]["keyboard"]:
            print(f"  键盘：{group['heading']}")
            print(f"    {group['excerpt'][:280].replace(chr(10), ' ')}")
        print("  官方示例：")
        for example in item["official_examples"][:3]:
            print(f"  - {example['title']}\n    {example['url']}")


def sync(slugs: list[str], from_cache: bool) -> dict:
    adapter = load_adapter()
    canonical = []
    for name in slugs:
        slug = name.casefold()
        if slug not in PILOT:
            raise RuntimeError(f"试点范围仅支持 {', '.join(PILOT)}；收到 {name}")
        canonical.append(slug)
    ordered = tuple(sorted(dict.fromkeys(canonical)))
    bundle = cached_bundle(ordered) if from_cache else fetch_bundle(ordered, adapter)
    index = build_index(bundle, adapter, ordered)
    write_json(INDEX, index)
    warnings = []
    for entry in index["entries"]:
        slug = entry["id"].removeprefix("apg-")
        actual = len(entry["content"]["examples"])
        expected = EXPECTED_EXAMPLES[slug]
        if actual != expected:
            warnings.append(f"{slug} 官方示例数变化：期望 {expected}，实际 {actual}")
    missing = [slug for slug in PILOT if slug not in ordered]
    if missing:
        warnings.append(f"索引未覆盖 {', '.join(missing)}；试点 verify 会报错，请运行 sync 补全")
    return {
        "ok": True,
        "source": "cache" if from_cache else "official_raw",
        "repository": REPOSITORY,
        "commit": COMMIT,
        "patterns": list(ordered),
        "entries": len(index["entries"]),
        "examples": sum(len(entry["content"]["examples"]) for entry in index["entries"]),
        "coverage": {"covered": [entry["id"] for entry in index["entries"]], "missing": missing},
        "index": str(INDEX),
        "cache": str(CACHE_ROOT),
        "warnings": warnings,
    }


def collect_section_ids(sections: list[dict]) -> set[str]:
    ids: set[str] = set()

    def walk(nodes: list[dict]) -> None:
        for node in nodes:
            ids.add(node["id"])
            walk(node.get("children", []))

    walk(sections)
    return ids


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
    if not cached_meta.get("url") and record.get("path") != "raw/aria-vocabulary.json":
        errors.append(f"{label}: 元数据缺少来源 URL {record.get('path')}")
    return 1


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
    preview_issues: list[str] = []
    query_checks = []
    hash_checks = 0
    file_checks = 0
    if not INDEX.exists():
        return {"ok": False, "errors": [f"索引不存在：{INDEX}"], "query_checks": []}
    index = load_index()
    if index.get("schema_version") != 1:
        errors.append("schema_version 必须为 1")
    if index.get("kind") != "behavior_contract_index":
        errors.append("kind 必须为 behavior_contract_index")
    meta = index.get("adapter", {})
    for key in (
        "id",
        "source_id",
        "type",
        "repository",
        "commit",
        "redirects_url",
        "index_url",
        "license",
        "license_metadata",
        "cache",
        "generated_at",
        "discovery",
        "vocabulary",
    ):
        if key not in meta:
            errors.append(f"adapter 缺少 {key}")
    if meta.get("id") != adapter["id"]:
        errors.append("adapter.id 与 adapters.json 不一致")
    if meta.get("commit") != COMMIT or adapter.get("commit") != COMMIT:
        errors.append("commit 必须等于固定的官方 commit")
    if meta.get("repository") != REPOSITORY:
        errors.append("repository 不是 w3c/aria-practices")

    license_meta = meta.get("license_metadata", {})
    if license_meta.get("name") != LICENSE_NAME:
        errors.append("内容许可证必须是 W3C Software and Document License")
    if "mit" in str(license_meta.get("name", "")).casefold():
        errors.append("不能把 package.json 的 MIT 字段当作 APG 内容许可证")
    if license_meta.get("url") != LICENSE_URL:
        errors.append("许可证 URL 不是 W3C 官方地址")
    notice = str(license_meta.get("notice", ""))
    for phrase in ("W3C® Software and Document License", "WITHOUT ANY WARRANTY", "World Wide Web Consortium"):
        if phrase not in notice:
            errors.append(f"许可证 notice 缺少必需语句：{phrase}")
    if len(str(license_meta.get("terms", ""))) < 400:
        errors.append("许可证正文缺失或不完整")
    if "W3C Software and Document License" not in str(license_meta.get("source_text", "")):
        errors.append("LICENSE.md 缓存内容与 W3C 许可证声明不一致")
    for record in license_meta.get("files", []):
        file_checks += 1
        hash_checks += check_cached_record(record, errors, "license")
    license_md_file = CACHE_ROOT / "raw/LICENSE.md"
    if license_md_file.exists() and "W3C Software and Document License" not in license_md_file.read_text(encoding="utf-8"):
        errors.append("LICENSE.md 缓存缺少 W3C Software and Document License 声明")

    discovery = meta.get("discovery", {})
    if discovery.get("total_entries") != EXPECTED_DISCOVERY_TOTAL:
        errors.append(f"redirects.js 条目数应为 {EXPECTED_DISCOVERY_TOTAL}，实际 {discovery.get('total_entries')}")
    if set(discovery.get("selected", [])) != set(PILOT):
        errors.append("discovery.selected 未覆盖三个试点模式")
    discovery_file = CACHE_ROOT / str(discovery.get("file", ""))
    if not discovery_file.exists():
        errors.append("redirects.js 缓存不存在")
    elif sha256_bytes(discovery_file.read_bytes()) != discovery.get("sha256"):
        errors.append("redirects.js 缓存哈希不一致")
    else:
        hash_checks += 1

    redirects = parse_redirects(text_of(discovery_file.read_bytes(), "redirects.js"))
    discovered = discover_patterns(redirects, PILOT)
    pattern_urls = {pattern["slug"]: pattern["url"] for pattern in discovered["patterns"]}

    vocabulary_meta = meta.get("vocabulary", {})
    official = vocabulary_meta.get("official_index", {})
    official_file = CACHE_ROOT / str(official.get("file", ""))
    if not official_file.exists():
        errors.append("官方 index.html 缓存不存在")
    else:
        official_text = official_file.read_text(encoding="utf-8")
        if sha256_text(official_text) != official.get("sha256"):
            errors.append("官方 index.html 缓存哈希不一致")
        else:
            hash_checks += 1
        parsed_official = extract_index_vocabulary(official_text)
        if parsed_official["roles"] != official.get("roles"):
            errors.append("index.html 角色表与索引头不一致")
        if parsed_official["properties"] != official.get("properties"):
            errors.append("index.html 属性表与索引头不一致")

    aria_meta = vocabulary_meta.get("aria_query", {})
    if aria_meta.get("package") != ARIA_QUERY_PACKAGE:
        errors.append(f"aria-query 包版本必须为 {ARIA_QUERY_PACKAGE}")
    if aria_meta.get("license") != "Apache-2.0":
        errors.append("aria-query 工具许可证应为 Apache-2.0")
    aria_file = CACHE_ROOT / str(aria_meta.get("file", ""))
    if not aria_file.exists():
        errors.append("aria-query 词汇缓存不存在")
    else:
        if sha256_bytes(aria_file.read_bytes()) != aria_meta.get("sha256"):
            errors.append("aria-query 词汇缓存哈希不一致")
        else:
            hash_checks += 1
        cached_vocab = read_json(aria_file)
        if cached_vocab.get("roles") != aria_meta.get("roles"):
            errors.append("aria-query 角色集合与索引头不一致")
        if cached_vocab.get("properties") != aria_meta.get("properties"):
            errors.append("aria-query 属性集合与索引头不一致")
    aria_roles = set(aria_meta.get("roles", []))
    aria_properties = set(aria_meta.get("properties", []))
    official_roles = set(official.get("roles", []))
    official_properties = set(official.get("properties", []))

    entries = index.get("entries", [])
    if not isinstance(entries, list):
        errors.append("entries 必须是数组")
        entries = []
    expected_ids = {f"apg-{slug}" for slug in PILOT}
    if {entry.get("id") for entry in entries} != expected_ids:
        errors.append(f"条目应为 {sorted(expected_ids)}，实际 {sorted(entry.get('id') for entry in entries)}")
    if len(entries) != len(PILOT):
        errors.append(f"条目数应为 {len(PILOT)}，实际 {len(entries)}")

    availability_path = CACHE_ROOT / "raw/examples-availability.json"
    availability = read_json(availability_path) if availability_path.exists() else None
    expected_example_urls = set()

    for entry in entries:
        entry_id = entry.get("id", "?")
        missing = sorted(ENTRY_KEYS - entry.keys())
        if missing:
            errors.append(f"{entry_id}: 缺少 {', '.join(missing)}")
            continue
        if not entry["id"].startswith("apg-") or entry["id"].removeprefix("apg-") not in PILOT:
            errors.append(f"{entry_id}: id 不在试点范围")
            continue
        slug = entry["id"].removeprefix("apg-")
        if entry.get("kind") != "behavior_contract":
            errors.append(f"{entry_id}: kind 必须为 behavior_contract")
        if entry.get("status") not in {"verified", "reported", "caution", "pending_license", "unavailable"}:
            errors.append(f"{entry_id}: status 不合法")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(entry.get("last_verified", ""))):
            errors.append(f"{entry_id}: last_verified 不是日期")
        for field in ("aliases", "categories", "tasks", "verify", "references"):
            if not isinstance(entry[field], list) or not entry[field]:
                errors.append(f"{entry_id}: {field} 必须是非空数组")
        if not entry.get("problem"):
            errors.append(f"{entry_id}: problem 为空")

        source = entry.get("source", {})
        missing = sorted(SOURCE_KEYS - source.keys())
        if missing:
            errors.append(f"{entry_id}: source 缺少 {', '.join(missing)}")
            continue
        if source.get("commit") != COMMIT:
            errors.append(f"{entry_id}: source.commit 不一致")
        if source.get("license") != LICENSE_NAME:
            errors.append(f"{entry_id}: source.license 不是 W3C Software and Document License")
        if source.get("pattern_url") != pattern_urls.get(slug):
            errors.append(f"{entry_id}: pattern_url 与 redirects.js 不一致")
        for record in source.get("files", []):
            file_checks += 1
            hash_checks += check_cached_record(record, errors, entry_id)
        pattern_record = next(
            (record for record in source.get("files", []) if record.get("path", "").endswith("/pattern.html")),
            None,
        )
        if not pattern_record:
            errors.append(f"{entry_id}: source.files 缺少模式 raw 文件")
        elif pattern_record.get("sha256") != source.get("pattern_sha256"):
            errors.append(f"{entry_id}: pattern_sha256 与缓存记录不一致")

        content = entry.get("content", {})
        content_for_hash = {key: value for key, value in content.items() if key != "content_sha256"}
        expected_content_hash = sha256_text(json.dumps(content_for_hash, ensure_ascii=False, sort_keys=True))
        if content.get("content_sha256") != expected_content_hash:
            errors.append(f"{entry_id}: content_sha256 不一致")
        elif source.get("content_sha256") != expected_content_hash:
            errors.append(f"{entry_id}: source.content_sha256 不一致")
        else:
            hash_checks += 1

        section_ids = collect_section_ids(content.get("sections", []))
        required_sections = REQUIRED_SECTIONS[slug]
        if not required_sections <= section_ids:
            errors.append(f"{entry_id}: 缺少必需章节 {sorted(required_sections - section_ids)}")
        markdowns = [content.get("about_markdown", ""), content.get("aria", {}).get("markdown", "")]
        for markdown in markdowns:
            if len(markdown) < 100:
                errors.append(f"{entry_id}: About 或 ARIA 章节内容过短")
            if re.search(r"<(?:section|h2|ul|li|div)\b", markdown):
                errors.append(f"{entry_id}: 归一化 Markdown 仍含原始 HTML 标签")
            if re.search(r"\]\((?:\.\.?/|examples/)", markdown):
                errors.append(f"{entry_id}: 归一化 Markdown 仍含相对链接")

        groups = content.get("keyboard", {}).get("groups", [])
        if not groups:
            errors.append(f"{entry_id}: 缺少键盘行为组")
        headings = {str(group.get("heading", "")).casefold() for group in groups}
        for expected_heading in KEYBOARD_GROUPS[slug]:
            if expected_heading not in headings:
                errors.append(f"{entry_id}: 缺少键盘行为组“{expected_heading}”")
        keyboard_text = "\n".join(str(group.get("markdown", "")) for group in groups)
        if slug == "dialog-modal" and not ("Escape" in keyboard_text and "Tab" in keyboard_text):
            errors.append(f"{entry_id}: Dialog 键盘内容缺少 Escape/Tab")
        if slug == "combobox" and not ("Down Arrow" in keyboard_text and "listbox" in keyboard_text.casefold()):
            errors.append(f"{entry_id}: Combobox 键盘内容缺少 Down Arrow/listbox")
        if slug == "grid" and not ("Home" in keyboard_text and ("Arrow" in keyboard_text or "arrow" in keyboard_text)):
            errors.append(f"{entry_id}: Grid 键盘内容缺少方向键/Home/End 行为")

        aria = content.get("aria", {})
        roles = set(aria.get("roles", []))
        properties = set(aria.get("states_properties", []))
        if not roles or not properties:
            errors.append(f"{entry_id}: ARIA 角色或状态/属性为空")
        unknown_roles = sorted(roles - aria_roles)
        unknown_properties = sorted(properties - aria_properties)
        if unknown_roles:
            errors.append(f"{entry_id}: aria-query 不认识的 ARIA 角色 {unknown_roles}")
        if unknown_properties:
            errors.append(f"{entry_id}: aria-query 不认识的 ARIA 属性 {unknown_properties}")
        cross = aria.get("cross_index", {})
        expected_missing_roles = sorted(role for role in roles if role not in official_roles)
        expected_missing_properties = sorted(prop for prop in properties if prop not in official_properties)
        if cross.get("roles_missing") != expected_missing_roles:
            errors.append(f"{entry_id}: 角色交叉索引缺失项不一致")
        if cross.get("properties_missing") != expected_missing_properties:
            errors.append(f"{entry_id}: 属性交叉索引缺失项不一致")

        examples = content.get("examples", [])
        expected_count = EXPECTED_EXAMPLES[slug]
        if len(examples) != expected_count:
            errors.append(f"{entry_id}: 官方示例数应为 {expected_count}，实际 {len(examples)}")
        for example in examples:
            expected_url = f"{PUBLISHED_BASE}/patterns/{slug}/examples/{example.get('name')}/"
            if example.get("url") != expected_url:
                errors.append(f"{entry_id}: 示例 URL 不在官方发布路径 {example.get('url')}")
            expected_example_urls.add(example.get("url"))
            raw_file = CACHE_ROOT / str(example.get("raw_path", ""))
            if not raw_file.is_file():
                errors.append(f"{entry_id}: 示例 raw 缓存不存在 {example.get('raw_path')}")
            elif sha256_bytes(raw_file.read_bytes()) != example.get("sha256"):
                errors.append(f"{entry_id}: 示例 raw 哈希不一致 {example.get('raw_path')}")
            else:
                hash_checks += 1

    if availability is None:
        preview_issues.append("缺少示例可用性记录；先运行 scripts/apg_preview.py")
    else:
        if availability.get("schema_version") != 1:
            preview_issues.append("示例可用性记录 schema_version 必须为 1")
        listed = availability.get("examples", [])
        listed_urls = {item.get("published_url") for item in listed}
        if listed_urls != expected_example_urls:
            preview_issues.append("示例可用性记录未覆盖全部官方示例链接")
        for item in listed:
            if item.get("status") != 200:
                preview_issues.append(f"示例不可用：{item.get('published_url')} status={item.get('status')}")
            if not item.get("title"):
                preview_issues.append(f"示例缺少页面标题：{item.get('published_url')}")

    preview_path = CACHE_ROOT / "raw/page-preview.json"
    if not preview_path.exists():
        preview_issues.append("缺少 Dialog 真实预览记录；先运行 scripts/apg_preview.py")
    else:
        preview = read_json(preview_path)
        dialog = preview.get("dialog")
        if not isinstance(dialog, dict):
            preview_issues.append(f"Dialog 预览失败：{preview.get('error', '没有 dialog 记录')}")
        else:
            screenshot = Path(str(dialog.get("screenshot_path", "")))
            if not screenshot.is_file():
                preview_issues.append("Dialog 截图文件不存在")
            else:
                data = screenshot.read_bytes()
                if sha256_bytes(data) != dialog.get("screenshot_sha256"):
                    preview_issues.append("Dialog 截图哈希不一致")
                else:
                    hash_checks += 1
            if not dialog.get("nonblank"):
                preview_issues.append("Dialog 截图未通过非空校验")
            if not dialog.get("escape_closed"):
                preview_issues.append("Dialog 预览未观察到 Escape 关闭")
            if dialog.get("visible_dialogs", 0) < 1:
                preview_issues.append("Dialog 预览未观察到可见对话框")

    if CACHE_ROOT.resolve().is_relative_to(ROOT.resolve()):
        errors.append("缓存目录不得位于 Git 仓库内")

    scan_targets = sorted(RAW.rglob("*.json")) + sorted(RAW.rglob("*.html")) + sorted(RAW.rglob("*.js")) + [INDEX]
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
        "preview": {
            "status": "preview_unverified" if preview_issues else "verified",
            "issues": preview_issues,
        },
        "checked": {
            "entries": len(entries),
            "examples": len(expected_example_urls),
            "files": file_checks,
            "hashes": hash_checks,
            "queries": len(query_checks),
            "credential_scans": len(scan_targets),
        },
        "cache": str(CACHE_ROOT),
        "index": str(INDEX),
        "errors": errors,
        "warnings": preview_issues,
        "query_checks": query_checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="WAI-ARIA APG 行为契约试点索引")
    subparsers = parser.add_subparsers(dest="command", required=True)
    sync_parser = subparsers.add_parser("sync")
    sync_parser.add_argument("--patterns", nargs="+", default=list(PILOT), help="只同步指定模式")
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
            result = sync(args.patterns, args.from_cache)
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
                    "sync --patterns",
                    "query",
                    "verify",
                    "capabilities",
                    "preview（scripts/apg_preview.py）",
                ],
                "reuse": (
                    "发现来自官方 redirects.js；模式与示例来自固定 commit 的 raw 文件；"
                    "HTML 归一化使用 markdownify + BeautifulSoup；ARIA 词汇校验使用 aria-query 5.3.2。"
                ),
                "boundaries": [
                    "仅覆盖 Dialog (Modal)、Combobox、Grid 三个模式",
                    "不遍历站点，只抓取模式页明确列出的官方示例",
                    "APG 提供行为契约，不提供品牌视觉或组件 API",
                    "示例键盘行为只有在预览中实际观察到的部分才可称为已验证",
                ],
            }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("ok", True) else 1
    except (RuntimeError, OSError, ValueError, KeyError, IndexError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())