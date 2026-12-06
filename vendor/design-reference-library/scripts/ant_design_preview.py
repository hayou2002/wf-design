#!/usr/bin/env python3
"""Verify Ant Design demo pages and capture one real Playwright screenshot."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
from datetime import datetime, timezone
from pathlib import Path

from ant_design import CACHE_ROOT, PILOT

DEFAULT_OUTPUT = Path("D:/AI/OH-Workspace/2026-11-25/design-reference-research/outputs/ant-design-pilot")
PREVIEW_COMPONENT = "Table"
VIEWPORT = {"width": 1440, "height": 900}
DEVICE_SCALE = 2
ANCHORS_FILE = "raw/page-anchors.json"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"不是有效 PNG：{path}")
    return struct.unpack(">II", data[16:24])


def site_version(text: str) -> str | None:
    match = re.search(r"\n(\d+\.\d+\.\d+)\n中\n", text)
    if match:
        return match.group(1)
    match = re.search(r"\bv?(\d+\.\d+\.\d+)\b", text[:300])
    return match.group(1) if match else None


def find_anchor(page, candidates: list[str], attempts: int = 16) -> str | None:
    for _ in range(attempts):
        for anchor in candidates:
            if page.locator(f"#{anchor}").count() == 1:
                return anchor
        page.mouse.wheel(0, 900)
        page.wait_for_timeout(500)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="验证官方 Ant Design Demo 并截取真实预览")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(json.dumps({"ok": False, "error": "未安装 Python Playwright，无法生成真实截图"}, ensure_ascii=False))
        return 2

    checks: list[dict] = []
    screenshot_info = None
    page_info = None
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport=VIEWPORT, device_scale_factor=DEVICE_SCALE)
            for component, demo_name in PILOT.items():
                slug = component.casefold()
                docs_url = f"https://ant.design/components/{slug}-cn"
                response = page.goto(docs_url, wait_until="networkidle", timeout=60000)
                page.wait_for_timeout(2000)
                anchor = find_anchor(page, [f"{slug}-demo-{demo_name}", f"components-{slug}-demo-{demo_name}"])
                check = {
                    "component": component,
                    "docs_url": docs_url,
                    "demo_name": demo_name,
                    "status": response.status if response else None,
                    "title": page.title(),
                    "anchor": anchor,
                    "anchor_found": anchor is not None,
                    "verified_at": now_iso(),
                }
                checks.append(check)
                if component == PREVIEW_COMPONENT and anchor:
                    page_info = {
                        "component": component,
                        "url": f"{docs_url}#{anchor}",
                        "final_url": page.url,
                        "title": page.title(),
                        "antd_version": site_version(page.inner_text("body")[:300]),
                        "selector": f"#{anchor}",
                    }
                    demo = page.locator(f"#{anchor}")
                    demo.scroll_into_view_if_needed(timeout=15000)
                    page.wait_for_timeout(1500)
                    image = args.output / "ant-design-table-row-selection-and-operation.png"
                    demo.screenshot(path=str(image), type="png", timeout=20000)
                    width, height = png_size(image)
                    screenshot_info = {
                        "path": str(image),
                        "sha256": sha256_file(image),
                        "bytes": image.stat().st_size,
                        "width": width,
                        "height": height,
                        "device_scale_factor": DEVICE_SCALE,
                        "viewport": VIEWPORT,
                    }
            browser.close()

        anchors = {
            "schema_version": 1,
            "generated_at": now_iso(),
            "tool": "python-playwright",
            "entries": {
                item["component"]: {
                    "demo_name": item["demo_name"],
                    "docs_url": item["docs_url"],
                    "demo_anchor": item["anchor"],
                    "demo_url": f"{item['docs_url']}#{item['anchor']}" if item["anchor"] else None,
                    "status": item["status"],
                    "title": item["title"],
                    "verified_at": item["verified_at"],
                }
                for item in checks
                if item["anchor_found"]
            },
        }
        anchors_path = CACHE_ROOT / ANCHORS_FILE
        anchors_path.parent.mkdir(parents=True, exist_ok=True)
        anchors_text = json.dumps(anchors, ensure_ascii=False, indent=2) + "\n"
        anchors_path.write_text(anchors_text, encoding="utf-8")
        (anchors_path.parent / (anchors_path.name + ".meta.json")).write_text(
            json.dumps({
                "path": ANCHORS_FILE,
                "sha256": hashlib.sha256(anchors_text.encode("utf-8")).hexdigest(),
                "bytes": len(anchors_text.encode("utf-8")),
                "fetched_at": now_iso(),
                "command": ["playwright", "verify-doc-anchors"],
            }, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        failed = [item for item in checks if not item["anchor_found"] or item["status"] != 200]
        result = {
            "ok": not failed and screenshot_info is not None,
            "generated_at": now_iso(),
            "tool": "python-playwright",
            "page": page_info,
            "screenshot": screenshot_info,
            "url_checks": checks,
            "anchors_cache": str(anchors_path),
            "limitations": [
                "截图为官方文档页 live Demo 区块的元素截图，不是组件库独立打包产物",
                "截图固定在 1440x900 视口与 2x 缩放，其他断点需另行截图",
                "Demo 锚点在 Table/Form 与 Drawer 页面命名不一致，以本次实际页面为准",
            ],
        }
        if failed:
            result["error"] = "有页面或 Demo 锚点未验证通过，未把失败页面当作已验证预览"
        (args.output / "preview.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1
    except Exception as exc:  # Playwright 网络、浏览器或页面错误需原样报告
        result = {
            "ok": False,
            "generated_at": now_iso(),
            "tool": "python-playwright",
            "error": f"{type(exc).__name__}: {exc}",
            "url_checks": checks,
            "screenshot": screenshot_info,
        }
        (args.output / "preview.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())