#!/usr/bin/env python3
"""Operate the official React Bits demo pages and capture real interaction evidence.

Each probe loads one official demo page anonymously, dismisses the site's own
announcement modal, screenshots the demo stage, performs the documented
interaction, and records the DOM state before, after and (where applicable)
after an undo. A component is only marked verified when the measured state
matches the probe's expectation; failures keep the evidence and mark the probe
preview_unverified.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from react_bits import (
    CACHE_ROOT,
    INDEX,
    PREVIEW_EVIDENCE,
    analyze_filled_slots,
    read_json,
    write_json,
)


DEFAULT_OUTPUT = Path("D:/AI/OH-Workspace/2026-11-25/design-reference-research/outputs/react-bits-pilot")
VIEWPORT = {"width": 1440, "height": 900}
DEVICE_SCALE = 2
PAGE_DELAY = 6.0
STATE_POLL_MS = 500
STATE_TIMEOUT_MS = 12000
FILLED_STATE_POLL_MS = 20
FILLED_STATE_TIMEOUT_MS = 3000
FILLED_CAPTURE_ATTEMPTS = 3
RESET_POLL_MS = 100
RESET_TIMEOUT_MS = 8000
SUCCESS_POLL_MS = 25
SUCCESS_TIMEOUT_MS = 5000
SUCCESS_EXPAND_TIMEOUT_MS = 2500
SUCCESS_RECORD_KEY = "__reactBitsPreviewSuccess"
STAGE_SELECTOR = ".preview-stage"
MODAL_SELECTOR = ".announcement-modal-close"
MODAL_DIALOG_SELECTOR = ".announcement-modal"

BELL_READER = """(root) => ({
  data_on: root.getAttribute('data-on'),
  aria_pressed: (root.querySelector('.bell-toggle__button') || {}).getAttribute
    ? root.querySelector('.bell-toggle__button').getAttribute('aria-pressed') : null,
  label_off: (root.querySelector('.bell-toggle__face--off') || {}).textContent || null,
  label_on: (root.querySelector('.bell-toggle__face--on') || {}).textContent || null,
  badge: (root.querySelector('.bell-toggle__digit') || {}).textContent || null,
  clip: getComputedStyle(root).getPropertyValue('--bt-clip').trim()
})"""

CODE_READER = """(root) => {
  const input = root.querySelector('.code-slots__input');
  const row = root.querySelector('.code-slots__row');
  const wash = root.querySelector('.code-slots__wash');
  const check = root.querySelector('.code-slots__check');
  const fills = [...root.querySelectorAll('.code-slots__fill')];
  const slots = [...root.querySelectorAll('.code-slots__slot')];
  const stage = document.querySelector('.preview-stage');
  const stageRect = stage ? stage.getBoundingClientRect() : null;
  const clip = wash ? getComputedStyle(wash).clipPath : '';
  let wash_inset_x_percent = null;
  if (clip && clip.startsWith('inset(')) {
    const inner = clip.slice(0, -1).slice('inset('.length);
    const parts = inner.split(' ').filter(Boolean);
    if (parts.length > 1 && parts[1].endsWith('%')) wash_inset_x_percent = parseFloat(parts[1]);
  }
  const fills_settled = fills.every((fill) => {
    const transform = getComputedStyle(fill).transform;
    if (transform === 'none') return true;
    const open = transform.indexOf('(');
    if (open < 0) return false;
    const values = transform.slice(open + 1, -1).split(',').map(Number);
    if (values.length < 4 || values.some((value) => Number.isNaN(value))) return false;
    return (
      Math.abs(values[0] - 1) < 0.05 &&
      Math.abs(values[3] - 1) < 0.05 &&
      Math.abs(values[1]) < 0.05 &&
      Math.abs(values[2]) < 0.05
    );
  });
  return {
    input_value: input ? input.value : null,
    input_readonly: input ? input.readOnly : null,
    input_aria_invalid: input ? input.getAttribute('aria-invalid') : null,
    row_status: row ? row.getAttribute('data-status') : null,
    row_focused: row ? row.hasAttribute('data-focused') : null,
    live_texts: [...root.querySelectorAll('.code-slots__sr')].map((el) => el.textContent.trim()),
    slots: slots.map((el) => el.textContent.trim()),
    filled_slots: fills.filter((fill) => {
      const transform = getComputedStyle(fill).transform;
      return transform !== 'none' && transform !== 'matrix(0, 0, 0, 0, 0, 0)';
    }).length,
    filled_texts: slots.filter((el) => el.textContent.trim().length > 0).length,
    slot_count: slots.length,
    fills_settled: fills_settled,
    wash_clip: clip || null,
    wash_inset_x_percent: wash_inset_x_percent,
    check_opacity: check ? Number(getComputedStyle(check).opacity) : null,
    slot_boxes: stageRect ? slots.map((el) => {
      const rect = el.getBoundingClientRect();
      return [
        Math.round((rect.x - stageRect.x) * 100) / 100,
        Math.round((rect.y - stageRect.y) * 100) / 100,
        Math.round(rect.width * 100) / 100,
        Math.round(rect.height * 100) / 100
      ];
    }) : []
  };
}"""

FUSE_READER = """(root) => {
  const idle = root.querySelector('.fuse-button__idle');
  const undo = root.querySelector('.fuse-button__undo');
  const visible = (el) => {
    if (!el) return false;
    const style = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    return style.visibility !== 'hidden' && style.opacity !== '0' && rect.width > 0 && rect.height > 0;
  };
  return {
    data_phase: root.getAttribute('data-phase'),
    data_fuse: root.getAttribute('data-fuse'),
    idle_text: idle ? idle.textContent.trim() : null,
    undo_text: undo ? undo.textContent.trim() : null,
    undo_visible: visible(undo),
    undo_shortcut: undo ? undo.getAttribute('aria-keyshortcuts') : null,
    labels: root.innerText.split('\\n').map((line) => line.trim()).filter(Boolean)
  };
}"""

PROBES = {
    "react-bits-bell-toggle": {
        "root_selector": ".demo-container .bell-toggle",
        "reader": BELL_READER,
        "steps": [{"action": "click", "selector": ".bell-toggle__button", "role": "toggle"}],
        "expect": {"data_on": "true", "aria_pressed": "true"},
        "initial_screenshot": "bell-toggle-initial.png",
        "after_screenshot": "bell-toggle-active.png",
    },
    "react-bits-code-slots": {
        "root_selector": ".demo-container .code-slots",
        "reader": CODE_READER,
        "steps": [
            {"action": "click", "selector": ".code-slots__row", "role": "input"},
            {"action": "type", "text": "123456", "delay": 120, "role": "digits"},
        ],
        "expect": {"row_status": "success", "filled_slots": 6, "input_readonly": True},
        "filled_capture": {
            "screenshot": "code-slots-filled.png",
            "success_screenshot": "code-slots-success.png",
        },
        "success_observer": True,
        "initial_screenshot": "code-slots-initial.png",
        "after_screenshot": "code-slots-filled.png",
    },
    "react-bits-fuse-button": {
        "root_selector": ".demo-container .fuse-button",
        "reader": FUSE_READER,
        "steps": [{"action": "click", "selector": ".fuse-button__idle", "role": "archive"}],
        "expect": {"data_phase": "armed", "undo_visible": True},
        "undo": {
            "steps": [{"action": "click", "selector": ".fuse-button__undo", "role": "undo"}],
            "expect": {"data_phase": "idle"},
            "screenshot": "fuse-button-undone.png",
        },
        "initial_screenshot": "fuse-button-initial.png",
        "after_screenshot": "fuse-button-armed.png",
    },
}
ACTION_LABELS = {
    "react-bits-bell-toggle": "点击 .bell-toggle__button",
    "react-bits-code-slots": "点击 .code-slots__row 并键入 123456",
    "react-bits-fuse-button": "点击 .fuse-button__idle，再点击 .fuse-button__undo",
}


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
        "nonblank": width >= 800 and height >= 300 and stddev >= 3,
    }


def screenshot_record(path: Path) -> dict:
    check = png_check(path)
    return {
        "path": str(path),
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
        "width": check["size"][0],
        "height": check["size"][1],
        "stddev": check["stddev"],
        "nonblank": check["nonblank"],
    }


def matches(state: dict, expect: dict) -> bool:
    for key, expected in expect.items():
        actual = state.get(key)
        if isinstance(expected, bool):
            if bool(actual) is not expected:
                return False
        elif str(actual) != str(expected):
            return False
    return True


def read_state(page, selector: str, reader: str) -> dict:
    return page.evaluate(f"() => {{ const root = document.querySelector({json.dumps(selector)}); if (!root) return {{missing: true}}; return ({reader})(root); }}")


def wait_for_state(page, selector: str, reader: str, expect: dict) -> tuple[bool, dict]:
    deadline = time.time() + STATE_TIMEOUT_MS / 1000
    state = read_state(page, selector, reader)
    while time.time() < deadline:
        if not state.get("missing") and matches(state, expect):
            return True, state
        page.wait_for_timeout(STATE_POLL_MS)
        state = read_state(page, selector, reader)
    return False, state


def perform_steps(page, steps: list[dict], pause_ms: int = 250) -> None:
    for step in steps:
        if step["action"] == "click":
            page.locator(step["selector"]).first.click(timeout=20000)
        elif step["action"] == "type":
            page.keyboard.type(step["text"], delay=step.get("delay", 100))
        else:
            raise RuntimeError(f"未知步骤动作：{step['action']}")
        if pause_ms:
            page.wait_for_timeout(pause_ms)


def filled_state_ready(state: dict, expected_slots: int = 6) -> bool:
    """六格已填、动画已基本落定，且 success 洗白层尚未展开。"""
    return (
        state.get("row_status") == "idle"
        and state.get("filled_slots") == expected_slots
        and state.get("filled_texts") == expected_slots
        and state.get("slot_count") == expected_slots
        and bool(state.get("fills_settled"))
        and (state.get("wash_inset_x_percent") is None or state.get("wash_inset_x_percent") >= 45)
    )


def wait_for_filled_state(page, selector: str, reader: str, expected_slots: int = 6) -> dict | None:
    deadline = time.time() + FILLED_STATE_TIMEOUT_MS / 1000
    state = read_state(page, selector, reader)
    while time.time() < deadline:
        if not state.get("missing") and filled_state_ready(state, expected_slots):
            return state
        page.wait_for_timeout(FILLED_STATE_POLL_MS)
        state = read_state(page, selector, reader)
    return None


def wait_for_slots_reset(page, selector: str, reader: str) -> bool:
    deadline = time.time() + RESET_TIMEOUT_MS / 1000
    while time.time() < deadline:
        state = read_state(page, selector, reader)
        slots = state.get("slots") or []
        if (
            not state.get("missing")
            and state.get("row_status") == "idle"
            and state.get("filled_slots") == 0
            and not any(slots)
        ):
            return True
        page.wait_for_timeout(RESET_POLL_MS)
    return False


def install_success_observer(page, selector: str, reader: str) -> bool:
    """在 data-status 变为 success 的瞬间记录真实 DOM，避免复位后丢失证据。"""
    return page.evaluate(
        """([selector, readerSource, key]) => {
          window[key] = [];
          const root = document.querySelector(selector);
          if (!root) return false;
          const read = eval('(' + readerSource + ')');
          const row = root.querySelector('.code-slots__row');
          if (!row) return false;
          new MutationObserver(() => {
            if (row.getAttribute('data-status') === 'success') window[key].push(read(root));
          }).observe(row, { attributes: true, attributeFilter: ['data-status'] });
          return true;
        }""",
        [selector, reader, SUCCESS_RECORD_KEY],
    )


def wait_for_observed_success(page, expect: dict) -> dict | None:
    deadline = time.time() + SUCCESS_TIMEOUT_MS / 1000
    snapshots = []
    while time.time() < deadline:
        snapshots = page.evaluate("(key) => window[key] || []", SUCCESS_RECORD_KEY) or []
        if snapshots:
            break
        page.wait_for_timeout(SUCCESS_POLL_MS)
    for snapshot in reversed(snapshots):
        if isinstance(snapshot, dict) and matches(snapshot, expect):
            return snapshot
    return snapshots[-1] if snapshots else None


def wait_for_success_visual(page, selector: str, reader: str) -> dict | None:
    """等成功洗白层完全展开、对勾已可见后再截二次画面；状态本身另由 observer 留证。"""
    deadline = time.time() + SUCCESS_EXPAND_TIMEOUT_MS / 1000
    state = read_state(page, selector, reader)
    while time.time() < deadline:
        inset = state.get("wash_inset_x_percent")
        opacity = state.get("check_opacity")
        if (
            state.get("row_status") in ("success", "idle")
            and inset is not None
            and inset <= 0.5
            and opacity is not None
            and opacity >= 0.9
        ):
            return state
        page.wait_for_timeout(SUCCESS_POLL_MS)
        state = read_state(page, selector, reader)
    return None


def capture_filled_slots(page, probe: dict, output: Path, selector: str, reader: str) -> dict:
    """按真实 UI 状态截取六格填满画面，并在接受前用像素校验兜底。

    官方演示在第六位数字落入后约 0.2–0.4 秒就会展开 success 洗白层。固定等待或
    等到 data-status=success 再截图都会只剩对勾药丸，所以这里轮询槽位与洗白层
    状态，命中后立即截图，再用像素校验确认画面真的包含六个可读槽位；未通过时
    等待演示自行复位后有界重试，并把被拒绝的画面单独留证。
    """
    config = probe["filled_capture"]
    filename = config["screenshot"]
    rejected = []
    last = {"passed": False, "reason": "未观察到六格填满状态"}
    for attempt in range(1, FILLED_CAPTURE_ATTEMPTS + 1):
        state = wait_for_filled_state(page, selector, reader)
        if state is None:
            last = {
                "passed": False,
                "reason": f"{FILLED_STATE_TIMEOUT_MS}ms 内未观察到六格填满且洗白层未展开的状态",
            }
            break
        shot = capture_stage(page, output, filename, settle_ms=0, scroll=False)
        guard = analyze_filled_slots(output / filename, state.get("slot_boxes"), DEVICE_SCALE)
        guard["attempt"] = attempt
        guard["screenshot_sha256"] = shot["sha256"]
        if guard["passed"]:
            return {
                "state": state,
                "state_at": now_iso(),
                "screenshot": shot,
                "visual_guard": guard,
                "attempts": attempt,
                "rejected_attempts": rejected,
            }
        rejected_path = output / filename.replace(".png", f"-rejected-{attempt}.png")
        (output / filename).replace(rejected_path)
        rejected.append(
            {
                "attempt": attempt,
                "path": str(rejected_path),
                "sha256": sha256_file(rejected_path),
                "reason": guard.get("reason"),
                "visual_guard": guard,
            }
        )
        last = {"passed": False, "reason": guard.get("reason") or "截图未通过六槽像素校验"}
        if attempt >= FILLED_CAPTURE_ATTEMPTS or not wait_for_slots_reset(page, selector, reader):
            break
        perform_steps(page, probe["steps"], pause_ms=0)
    return {
        "state": None,
        "screenshot": None,
        "visual_guard": last,
        "attempts": len(rejected),
        "rejected_attempts": rejected,
    }


def capture_stage(page, output: Path, filename: str, settle_ms: int = 200, scroll: bool = True) -> dict:
    stage = page.locator(STAGE_SELECTOR).first
    if stage.count() == 0:
        raise RuntimeError("官方演示页缺少 .preview-stage")
    if scroll:
        stage.scroll_into_view_if_needed()
    if settle_ms:
        page.wait_for_timeout(settle_ms)
    path = output / filename
    stage.screenshot(path=path)
    record = screenshot_record(path)
    box = stage.bounding_box()
    record["stage_box"] = {key: round(value, 1) for key, value in (box or {}).items()}
    return record


def load_entries() -> dict:
    if not INDEX.exists():
        raise RuntimeError(f"尚未建立索引：{INDEX}；先运行 scripts/react_bits.py sync")
    index = read_json(INDEX)
    return {entry["id"]: entry for entry in index.get("entries", [])}


def probe_component(page, entry: dict, probe: dict, output: Path) -> dict:
    entry_id = entry["id"]
    demo = entry["content"]["official_demo"]
    root_selector = probe["root_selector"]
    if root_selector != entry["content"]["interaction"]["root_selector"]:
        raise RuntimeError(f"{entry_id}: 预览选择器与索引不一致")
    record = {
        "id": entry_id,
        "demo_url": demo["url"],
        "root_selector": root_selector,
        "action": ACTION_LABELS[entry_id],
        "viewport": VIEWPORT,
        "device_scale_factor": DEVICE_SCALE,
        "measured_at": now_iso(),
        "console_errors": [],
        "page_errors": [],
        "request_failures": [],
    }

    def on_console(message) -> None:
        if message.type == "error":
            record["console_errors"].append(message.text[:300])

    page.on("console", on_console)
    page.on("pageerror", lambda error: record["page_errors"].append(str(error)[:300]))
    page.on("requestfailed", lambda request: record["request_failures"].append(request.url[:200]))

    response = page.goto(demo["url"], wait_until="networkidle", timeout=120000)
    record["http_status"] = response.status if response else None
    record["title"] = page.title()
    page.wait_for_timeout(2500)

    modal = page.locator(MODAL_SELECTOR)
    record["announcement_modal"] = {"present": modal.count() > 0}
    if modal.count():
        dialog = page.locator(MODAL_DIALOG_SELECTOR).first
        record["announcement_modal"]["title"] = (
            dialog.evaluate("e => (e.querySelector('#announcement-modal-title') || {}).textContent || ''").strip()
            if dialog.count()
            else ""
        )
        modal.first.click()
        page.wait_for_timeout(800)
        record["announcement_modal"]["dismissed"] = page.locator(MODAL_DIALOG_SELECTOR).count() == 0
    else:
        record["announcement_modal"]["dismissed"] = True

    page.locator(root_selector).first.wait_for(state="attached", timeout=60000)
    page.locator(root_selector).first.scroll_into_view_if_needed()
    page.wait_for_timeout(400)

    record["state_before"] = read_state(page, root_selector, probe["reader"])
    record["initial_screenshot"] = capture_stage(page, output, probe["initial_screenshot"])

    if probe.get("success_observer"):
        record["success_observer"] = {"installed": install_success_observer(page, root_selector, probe["reader"])}

    perform_steps(page, probe["steps"], pause_ms=0 if probe.get("filled_capture") else 250)

    filled = None
    if probe.get("filled_capture"):
        filled = capture_filled_slots(page, probe, output, root_selector, probe["reader"])
        record["filled_capture"] = {
            "state_selected": "filled",
            "transient": True,
            "note": (
                "CodeSlots 官方演示在第六位数字落入后约 0.2–0.4s 展开 success 洗白层；"
                "该截图由槽位/洗白层状态轮询触发，并在接受前做六槽像素校验，不是固定等待。"
            ),
            "attempts": filled["attempts"],
            "rejected_attempts": filled["rejected_attempts"],
            "visual_guard": filled["visual_guard"],
        }
        record["visual_guard"] = filled["visual_guard"]
        if filled["screenshot"]:
            record["state_filled"] = filled["state"]
            record["after_screenshot"] = filled["screenshot"]

    if probe.get("success_observer"):
        observed = wait_for_observed_success(page, probe["expect"])
        passed = observed is not None and matches(observed, probe["expect"])
        if observed is None:
            passed, observed = wait_for_state(page, root_selector, probe["reader"], probe["expect"])
        record["success_observed"] = observed
        state = observed
    else:
        passed, state = wait_for_state(page, root_selector, probe["reader"], probe["expect"])

    record["state_after"] = state
    record["expect"] = probe["expect"]
    record["assertion"] = {"passed": passed, "expect": probe["expect"], "actual": state}

    if probe.get("filled_capture") and passed:
        visual = wait_for_success_visual(page, root_selector, probe["reader"])
        if visual is not None:
            record["success_visual_state"] = visual
            record["success_screenshot"] = capture_stage(
                page, output, probe["filled_capture"]["success_screenshot"], settle_ms=0, scroll=False
            )
        else:
            record["success_screenshot"] = None
            record["success_screenshot_note"] = "未能等到对勾完全可见的 success 画面（演示复位过快）"
    else:
        record["after_screenshot"] = capture_stage(page, output, probe["after_screenshot"])

    record["state_change"] = record["state_before"] != record["state_after"]
    guard = filled["visual_guard"] if filled else None
    guard_ok = bool(filled and filled["screenshot"] and guard.get("passed"))
    guard_expected = bool(probe.get("filled_capture"))
    record["status"] = (
        "verified"
        if passed and record["state_change"] and (guard_ok or not guard_expected)
        else "preview_unverified"
    )
    if record["status"] != "verified":
        if not passed:
            record["reason"] = f"等待 {STATE_TIMEOUT_MS / 1000:.0f}s 后状态仍不符合预期：{state}"
        elif guard_expected and not guard_ok:
            record["reason"] = f"六槽画面校验失败：{guard.get('reason') if guard else '未采集到画面'}"
        elif not record["state_change"]:
            record["reason"] = "状态前后一致，无法证明交互生效"

    undo = probe.get("undo")
    if undo:
        undo_record = {"steps": undo["steps"], "expect": undo["expect"]}
        try:
            perform_steps(page, undo["steps"])
            undo_passed, undo_state = wait_for_state(page, root_selector, probe["reader"], undo["expect"])
            undo_record["state"] = undo_state
            undo_record["screenshot"] = capture_stage(page, output, undo["screenshot"])
            undo_record["status"] = "verified" if undo_passed else "preview_unverified"
            if not undo_passed:
                undo_record["reason"] = f"撤销后状态不符合预期：{undo_state}"
        except Exception as exc:  # noqa: BLE001 - 保留失败证据
            undo_record["status"] = "preview_unverified"
            undo_record["reason"] = str(exc)[:300]
            try:
                undo_record["screenshot"] = capture_stage(
                    page, output, probe["undo"]["screenshot"].replace(".png", "-failed.png")
                )
            except Exception:  # noqa: BLE001 - 截图失败不再叠加错误
                pass
        record["undo"] = undo_record
        record["undo_screenshot"] = undo_record.get("screenshot")

    page.remove_listener("console", on_console)
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description="操作官方 React Bits 演示页并记录真实交互证据")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--only", nargs="+", help="只跑指定条目 id")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    entries = load_entries()
    selected = [entry_id for entry_id in PROBES if not args.only or entry_id in args.only]
    missing = sorted(set(args.only or []) - set(PROBES))
    if missing:
        print(json.dumps({"ok": False, "error": f"未知条目：{missing}"}, ensure_ascii=False, indent=2))
        return 1

    evidence = {
        "schema_version": 1,
        "adapter": "react-bits",
        "generated_at": now_iso(),
        "output_dir": str(args.output),
        "viewport": VIEWPORT,
        "device_scale_factor": DEVICE_SCALE,
        "session": "anonymous Chromium context, no storage state",
        "page_delay_seconds": PAGE_DELAY,
        "partial": bool(args.only),
        "components": {},
    }
    if args.only and (CACHE_ROOT / PREVIEW_EVIDENCE).exists():
        previous = read_json(CACHE_ROOT / PREVIEW_EVIDENCE)
        if isinstance(previous, dict) and previous.get("schema_version") == 1:
            evidence["components"] = {
                entry_id: item
                for entry_id, item in previous.get("components", {}).items()
                if entry_id in PROBES
            }
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        evidence["error"] = f"Playwright 不可用：{exc}"
        evidence["summary"] = {"status": "preview_unverified", "verified": [], "unverified": selected}
        write_json(args.output / "preview.json", evidence)
        write_json(CACHE_ROOT / PREVIEW_EVIDENCE, evidence)
        print(json.dumps({"ok": False, **evidence["summary"], "error": evidence["error"]}, ensure_ascii=False, indent=2))
        return 1

    from importlib.metadata import version as package_version

    evidence["playwright_version"] = package_version("playwright")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport=VIEWPORT, device_scale_factor=DEVICE_SCALE, reduced_motion="no-preference")
        try:
            for position, entry_id in enumerate(selected):
                if position:
                    time.sleep(PAGE_DELAY)
                page = context.new_page()
                page.set_default_timeout(30000)
                probe = PROBES[entry_id]
                entry = entries.get(entry_id)
                if not entry:
                    evidence["components"][entry_id] = {
                        "id": entry_id,
                        "status": "preview_unverified",
                        "reason": "索引中缺少该条目",
                    }
                    page.close()
                    continue
                try:
                    evidence["components"][entry_id] = probe_component(page, entry, probe, args.output)
                except Exception as exc:  # noqa: BLE001 - 保留现场并继续下一条
                    failure_shot = args.output / probe["initial_screenshot"].replace(".png", "-failed.png")
                    record = {
                        "id": entry_id,
                        "demo_url": entry["content"]["official_demo"]["url"],
                        "root_selector": probe["root_selector"],
                        "action": ACTION_LABELS[entry_id],
                        "viewport": VIEWPORT,
                        "status": "preview_unverified",
                        "reason": f"{type(exc).__name__}: {exc}"[:500],
                        "measured_at": now_iso(),
                    }
                    try:
                        page.screenshot(path=failure_shot, full_page=False)
                        record["failure_screenshot"] = screenshot_record(failure_shot)
                        record["failure_screenshot"]["note"] = "异常现场整页截图"
                    except Exception:  # noqa: BLE001 - 截图失败不再叠加错误
                        record["failure_screenshot_error"] = "截图失败"
                    evidence["components"][entry_id] = record
                finally:
                    page.close()
        finally:
            context.close()
            browser.close()

    verified = [entry_id for entry_id, item in evidence["components"].items() if item.get("status") == "verified"]
    unverified = [entry_id for entry_id, item in evidence["components"].items() if item.get("status") != "verified"]
    evidence["summary"] = {
        "status": "verified" if verified and not unverified and len(verified) == len(PROBES) else "preview_unverified",
        "verified": verified,
        "unverified": unverified,
    }
    write_json(args.output / "preview.json", evidence)
    write_json(CACHE_ROOT / PREVIEW_EVIDENCE, evidence)
    print(
        json.dumps(
            {
                "ok": evidence["summary"]["status"] == "verified",
                **evidence["summary"],
                "output": str(args.output),
                "cache_copy": str(CACHE_ROOT / PREVIEW_EVIDENCE),
                "components": {
                    entry_id: {
                        "status": item.get("status"),
                        "reason": item.get("reason", ""),
                        "after": item.get("state_after", {}),
                    }
                    for entry_id, item in evidence["components"].items()
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if evidence["summary"]["status"] == "verified" else 1


if __name__ == "__main__":
    raise SystemExit(main())