#!/usr/bin/env python3
"""Inspect published APG examples with Playwright and capture one real Dialog state."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from apg import CACHE_ROOT, INDEX, PUBLISHED_BASE, USER_AGENT, write_cached_bytes, write_json

DEFAULT_OUTPUT = Path("D:/AI/OH-Workspace/2026-11-25/design-reference-research/outputs/apg-pilot")
VIEWPORT = {"width": 1440, "height": 900}
DIALOG_ACTION = "click Add Delivery Address"
DIALOG_SCREENSHOT = "dialog-example-open.png"
REQUEST_DELAY = 7.0
RETRY_DELAYS = (15, 35, 60)
CHALLENGE_TITLES = ("Just a moment...", "Performing security verification")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def png_check(path: Path) -> dict:
    from PIL import Image, ImageStat

    with Image.open(path) as image:
        width, height = image.size
        gray = image.convert("L")
        stddev = ImageStat.Stat(gray).stddev[0]
    return {
        "size": [width, height],
        "stddev": round(stddev, 2),
        "nonblank": width >= 800 and height >= 500 and stddev >= 3,
    }


def load_targets() -> list[dict]:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    targets = []
    for entry in index.get("entries", []):
        slug = entry["id"].removeprefix("apg-")
        for example in entry.get("content", {}).get("examples", []):
            targets.append(
                {
                    "pattern": slug,
                    "example": example["name"],
                    "title": example["title"],
                    "published_url": example["url"],
                }
            )
    if not targets:
        raise RuntimeError("索引中没有官方示例；先运行 sync")
    return targets


def looks_challenged(title: str) -> bool:
    return any(marker in title for marker in CHALLENGE_TITLES)


def inspect_available(page, target: dict) -> dict:
    status = None
    title = ""
    h1 = ""
    error = ""
    attempts = len(RETRY_DELAYS) + 1
    for attempt in range(attempts):
        if attempt:
            time.sleep(RETRY_DELAYS[attempt - 1])
        try:
            response = page.goto(target["published_url"], wait_until="domcontentloaded", timeout=60000)
            status = response.status if response else None
            page.wait_for_timeout(500)
            title = page.title()
            if status == 200 and not looks_challenged(title):
                heading = page.locator("h1").first
                h1 = heading.inner_text().strip() if heading.count() else ""
                error = ""
                break
            error = f"HTTP {status} / {title}"
        except Exception as exc:  # noqa: BLE001 - availability evidence must survive page errors
            error = f"{type(exc).__name__}: {exc}"
    return {
        **target,
        "status": status,
        "title": title,
        "h1": h1,
        "error": error,
        "checked_at": now_iso(),
    }


def inspect_dialog(page, output: Path) -> dict:
    dialog_url = f"{PUBLISHED_BASE}/patterns/dialog-modal/examples/dialog/"
    last_error = ""
    for attempt in range(len(RETRY_DELAYS) + 1):
        if attempt:
            time.sleep(RETRY_DELAYS[attempt - 1])
        try:
            response = page.goto(dialog_url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(600)
            if response and response.status != 200:
                last_error = f"HTTP {response.status}"
                continue
            if looks_challenged(page.title()):
                last_error = f"安全检查页：{page.title()}"
                continue
            button = page.get_by_role("button", name="Add Delivery Address")
            if button.count() != 1:
                last_error = "Dialog 示例中找不到 Add Delivery Address 按钮"
                continue
            button.click()
            page.wait_for_selector("[role=dialog]:visible", timeout=15000)
            page.wait_for_timeout(600)
            visible = page.locator("[role=dialog]:visible")
            visible_count = visible.count()
            dialog = visible.first
            aria_modal = dialog.get_attribute("aria-modal")
            aria_labelledby = dialog.get_attribute("aria-labelledby")
            active = page.evaluate(
                "() => ({tag: document.activeElement?.tagName || '', id: document.activeElement?.id || '',"
                " text: (document.activeElement?.textContent || '').trim().slice(0, 80)})"
            )

            page.keyboard.press("Escape")
            page.wait_for_timeout(700)
            escape_closed = page.locator("[role=dialog]:visible").count() == 0

            button.click()
            page.wait_for_selector("[role=dialog]:visible", timeout=15000)
            page.wait_for_timeout(600)
            screenshot = output / DIALOG_SCREENSHOT
            page.screenshot(path=str(screenshot), full_page=False, animations="disabled")
            check = png_check(screenshot)
            if not check["nonblank"]:
                last_error = "Dialog 截图为空或信息量不足"
                continue
            return {
                "published_url": dialog_url,
                "http_status": response.status if response else None,
                "page_title": page.title(),
                "action": DIALOG_ACTION,
                "visible_dialogs": visible_count,
                "aria_modal": aria_modal,
                "aria_labelledby": aria_labelledby,
                "active_element": active,
                "escape_closed": escape_closed,
                "screenshot_path": str(screenshot),
                "screenshot_sha256": sha256_file(screenshot),
                "screenshot_bytes": screenshot.stat().st_size,
                "screenshot_size": check["size"],
                "screenshot_stddev": check["stddev"],
                "nonblank": check["nonblank"],
                "keyboard_claims": "只记录实际观察到的 Escape 关闭；未声称其余键盘行为已被截图证明",
                "checked_at": now_iso(),
            }
        except Exception as exc:  # noqa: BLE001 - retry should not hide the last real failure
            last_error = f"{type(exc).__name__}: {exc}"
    raise RuntimeError(f"Dialog 预览失败：{last_error or '未知原因'}")


def write_cache_json(relative: str, payload: dict, meta: dict) -> dict:
    data = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    return write_cached_bytes(relative, data, meta)


def main() -> int:
    parser = argparse.ArgumentParser(description="验证 APG 官方示例可用性并截取 Dialog 真实交互状态")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    targets = load_targets()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("需要 Python Playwright 与 Chromium") from exc

    dialog = None
    dialog_error = ""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(user_agent=USER_AGENT, viewport=VIEWPORT, locale="en-US")
        page = context.new_page()
        availability = []
        for index, target in enumerate(targets):
            if index:
                time.sleep(REQUEST_DELAY)
            availability.append(inspect_available(page, target))
        availability_payload = {
            "schema_version": 1,
            "generated_at": now_iso(),
            "source": "published APG example pages",
            "view": VIEWPORT,
            "examples": availability,
        }
        write_json(args.output / "example-availability.json", availability_payload)
        write_cache_json(
            "raw/examples-availability.json",
            availability_payload,
            {
                "command": "python-playwright published example availability",
                "tool": "playwright",
                "source": "published APG example pages",
            },
        )
        time.sleep(REQUEST_DELAY)
        try:
            dialog = inspect_dialog(page, args.output)
        except Exception as exc:  # noqa: BLE001 - keep availability evidence and report the blocker
            dialog_error = str(exc)
        browser.close()

    if dialog is None:
        preview_payload = {
            "schema_version": 1,
            "generated_at": now_iso(),
            "tool": "python-playwright",
            "viewport": VIEWPORT,
            "dialog": None,
            "error": dialog_error or "Dialog 预览失败",
            "limitations": ["可用性记录已保留；Dialog 截图未生成，verify 会明确失败"],
        }
        write_json(args.output / "preview-report.json", preview_payload)
        write_cache_json(
            "raw/page-preview.json",
            preview_payload,
            {
                "command": "python-playwright dialog interaction failed",
                "tool": "playwright",
                "source": f"{PUBLISHED_BASE}/patterns/dialog-modal/examples/dialog/",
            },
        )
        print(
            json.dumps(
                {
                    "ok": False,
                    "examples": len(availability),
                    "available": sum(1 for item in availability if item["status"] == 200),
                    "output": str(args.output),
                    "error": preview_payload["error"],
                    "cache": str(CACHE_ROOT),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    preview_payload = {
        "schema_version": 1,
        "generated_at": now_iso(),
        "tool": "python-playwright",
        "viewport": VIEWPORT,
        "dialog": dialog,
        "limitations": [
            "只对 Dialog 示例执行了可见按钮操作与 Escape 关闭观察",
            "其余示例只验证页面可用性、标题和 h1，不声称其键盘行为已被截图证明",
        ],
    }
    write_json(args.output / "preview-report.json", preview_payload)
    write_json(args.output / "index-snapshot.json", json.loads(INDEX.read_text(encoding="utf-8")))
    write_cache_json(
        "raw/page-preview.json",
        preview_payload,
        {
            "command": "python-playwright dialog interaction + screenshot",
            "tool": "playwright",
            "source": dialog["published_url"],
        },
    )
    print(
        json.dumps(
            {
                "ok": True,
                "examples": len(availability),
                "available": sum(1 for item in availability if item["status"] == 200),
                "output": str(args.output),
                "dialog": {
                    "visible_dialogs": dialog["visible_dialogs"],
                    "escape_closed": dialog["escape_closed"],
                    "screenshot": dialog["screenshot_path"],
                    "nonblank": dialog["nonblank"],
                },
                "cache": str(CACHE_ROOT),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def run() -> int:
    try:
        return main()
    except (RuntimeError, OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(run())