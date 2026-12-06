#!/usr/bin/env python3
"""React Bits 试点的离线回归测试（不联网、不写用户缓存）。"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import react_bits
import react_bits_preview


MICRO_FIXTURE = """# React Bits

- [Homepage](https://www.reactbits.dev): landing page.

## Docs

- [Introduction](https://www.reactbits.dev/get-started/introduction): categories and the license.

## Micro

- [Bell Toggle](https://www.reactbits.dev/micro/bell-toggle): Pill toggle where a press rings the bell, crossfades the label and unfurls the pill. CLI: `BellToggle`.
- [Code Slots](https://www.reactbits.dev/micro/code-slots): One-time code input whose digits spring into their slots, with paste and SMS autofill. CLI: `CodeSlots`.
- [Fuse Button](https://www.reactbits.dev/micro/fuse-button): Action button whose done state carries an undo on a burning fuse. CLI: `FuseButton`.
- [Hold Button](https://www.reactbits.dev/micro/hold-button): Hold-to-confirm button. CLI: `HoldButton`.

## Pro Components (255)

- [Pro Thing](https://www.reactbits.dev/pro/components/pro-thing): Paid. CLI: `ProThing`.
"""

LICENSE_FIXTURE = """MIT + Commons Clause License Condition v1.0

Copyright (c) 2026 David Haz

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction.

## Commons Clause Restriction

You may use this Software, including for any commercial purpose, **so long as you do not sell, sublicense, or redistribute the components themselves-whether alone, in a bundle, or as a ported version.**

## No Warranty

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND.
"""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def registry_item(name: str, content: str | None = "export default function Demo() {}") -> dict:
    file_entry = {"type": "registry:component", "path": f"{name.split('-')[0]}/{name.split('-')[0]}.tsx"}
    if content is not None:
        file_entry["content"] = content
    return {
        "name": name,
        "title": name.split("-")[0],
        "description": "Demo description.",
        "type": "registry:component",
        "dependencies": ["motion@^12.23.12"],
        "registryDependencies": [],
        "files": [file_entry],
    }


def registry_payload(items: list[dict]) -> dict:
    return {"$schema": "https://ui.shadcn.com/schema/registry.json", "name": "@react-bits", "homepage": "https://reactbits.dev", "items": items}


def entry(entry_id: str = "react-bits-bell-toggle") -> dict:
    slug = entry_id.removeprefix("react-bits-")
    return {
        "id": entry_id,
        "content": {
            "interaction": {"root_selector": f".demo-container .{slug}"},
            "official_demo": {"url": f"https://www.reactbits.dev/micro/{slug}"},
        },
    }


def write_png(path: Path, width: int = 1512, height: int = 800) -> None:
    from PIL import Image

    image = Image.frombytes("RGB", (width, height), os.urandom(width * height * 3))
    image.save(path)


SLOT_BOXES = [[226 + 52 * index, 170.2, 44, 52] for index in range(6)]


def write_slots_png(path: Path, success: bool = False, width: int = 1512, height: int = 802) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (width, height), (24, 24, 27))
    draw = ImageDraw.Draw(image)
    if success:
        draw.rounded_rectangle((452, 340, 1060, 444), radius=24, fill=(255, 255, 255))
    else:
        for index, (x, y, slot_width, slot_height) in enumerate(SLOT_BOXES):
            box = (round(x * 2), round(y * 2), round((x + slot_width) * 2), round((y + slot_height) * 2))
            draw.rounded_rectangle(box, radius=24, fill=(245, 245, 245))
            glyph_x = box[0] + 30 + index * 2
            draw.line((glyph_x, box[1] + 34, glyph_x, box[3] - 34), fill=(24, 24, 27), width=9)
    image.save(path)


class DiscoveryTests(unittest.TestCase):
    def test_parses_micro_section_only(self) -> None:
        discovery = react_bits.parse_llms(MICRO_FIXTURE)
        self.assertEqual(discovery["micro_entries"], 4)
        self.assertIn("BellToggle", discovery["micro"])
        self.assertNotIn("ProThing", discovery["micro"])
        self.assertEqual(discovery["micro"]["FuseButton"]["slug"], "fuse-button")
        self.assertEqual(discovery["sections"]["Micro"], 6)
        self.assertEqual(
            discovery["micro"]["CodeSlots"]["description"],
            "One-time code input whose digits spring into their slots, with paste and SMS autofill.",
        )

    def test_rejects_catalogue_without_micro(self) -> None:
        with self.assertRaises(RuntimeError):
            react_bits.parse_llms("# React Bits\n\n## Components\n\n- [Card](https://www.reactbits.dev/components/card): x. CLI: `Card`.\n")

    def test_pilot_slugs_are_stable(self) -> None:
        self.assertEqual(react_bits.pilot_slug("BellToggle"), "bell-toggle")
        self.assertEqual(react_bits.pilot_slug("CodeSlots"), "code-slots")
        self.assertEqual(react_bits.pilot_slug("FuseButton"), "fuse-button")


class LicenseTests(unittest.TestCase):
    def test_reads_mit_plus_commons_clause(self) -> None:
        parsed = react_bits.parse_license(LICENSE_FIXTURE)
        self.assertEqual(parsed["name"], react_bits.LICENSE_NAME)
        self.assertIn("sublicense", parsed["redistribution_restriction"])
        self.assertIn("redistribute the components", parsed["commons_clause"])
        self.assertTrue(parsed["has_no_warranty"])
        self.assertEqual(len(parsed["sha256"]), 64)

    def test_rejects_plain_mit_license(self) -> None:
        plain = LICENSE_FIXTURE.replace("MIT + Commons Clause License Condition v1.0", "MIT License")
        with self.assertRaises(RuntimeError):
            react_bits.parse_license(plain)

    def test_rejects_missing_restriction(self) -> None:
        without = LICENSE_FIXTURE.replace(
            "You may use this Software, including for any commercial purpose, **so long as you do not sell, sublicense, or redistribute the components themselves-whether alone, in a bundle, or as a ported version.**",
            "You may use this Software freely.",
        )
        with self.assertRaises(RuntimeError):
            react_bits.parse_license(without)


class RegistryTests(unittest.TestCase):
    def test_registry_index_must_be_source_free(self) -> None:
        items = [registry_item("BellToggle-TS-TW", content=None)]
        parsed = react_bits.parse_registry(registry_payload(items))
        self.assertTrue(parsed["source_free"])
        self.assertIn("BellToggle-TS-TW", parsed["by_name"])

    def test_registry_with_embedded_source_stops_sync(self) -> None:
        items = [registry_item("BellToggle-TS-TW")]
        items[0]["files"][0]["content"] = "x" * 500
        with self.assertRaises(RuntimeError):
            react_bits.parse_registry(registry_payload(items))

    def test_sanitized_item_drops_source_but_keeps_hash(self) -> None:
        payload = registry_item("BellToggle-TS-TW")
        sanitized = react_bits.sanitize_registry_item(payload, "https://reactbits.dev/r/BellToggle-TS-TW.json")
        serialized = json.dumps(sanitized, ensure_ascii=False)
        self.assertNotIn("export default", serialized)
        self.assertTrue(sanitized["sanitized"])
        self.assertFalse(sanitized["source_code_retained"])
        self.assertEqual(sanitized["files"][0]["content_sha256"], sha256(payload["files"][0]["content"].encode()))
        self.assertEqual(sanitized["dependencies"], payload["dependencies"])

    def test_content_hash_changes_with_content(self) -> None:
        first = {"summary": "a", "interaction": {"root_selector": ".x"}}
        second = {"summary": "b", "interaction": {"root_selector": ".x"}}
        self.assertEqual(react_bits.content_hash(first), react_bits.content_hash(dict(first)))
        self.assertNotEqual(react_bits.content_hash(first), react_bits.content_hash(second))
        first["content_sha256"] = "ignored"
        self.assertEqual(react_bits.content_hash(first), react_bits.content_hash(dict(first)))


class PreviewTests(unittest.TestCase):
    def test_match_semantics(self) -> None:
        self.assertTrue(react_bits_preview.matches({"a": "true", "b": 6}, {"a": "true", "b": 6}))
        self.assertFalse(react_bits_preview.matches({"a": False}, {"a": True}))
        self.assertFalse(react_bits_preview.matches({"a": "armed"}, {"a": "idle"}))
        self.assertTrue(react_bits_preview.matches({"undo_visible": 1}, {"undo_visible": True}))

    def test_probe_roots_match_index_entries(self) -> None:
        for entry_id, probe in react_bits_preview.PROBES.items():
            self.assertEqual(probe["root_selector"], entry(entry_id)["content"]["interaction"]["root_selector"])
            self.assertTrue(probe["steps"])
            self.assertTrue(probe["expect"])

    def _verified_item(self, screenshots: Path) -> dict:
        shots = {}
        for key, name in (("initial_screenshot", "a.png"), ("after_screenshot", "b.png")):
            path = screenshots / name
            write_png(path)
            shots[key] = {"path": str(path), "sha256": sha256(path.read_bytes())}
        return {
            "demo_url": "https://www.reactbits.dev/micro/bell-toggle",
            "root_selector": ".demo-container .bell-toggle",
            "status": "verified",
            "state_change": True,
            **shots,
        }

    def test_missing_evidence_is_reported(self) -> None:
        errors: list[str] = []
        report = react_bits.verify_preview(None, [entry()], errors)
        self.assertEqual(report["status"], "preview_unverified")
        self.assertIn("缺少预览证据", report["issues"][0])

    def test_broken_screenshot_and_status(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            item = self._verified_item(root)
            Path(item["after_screenshot"]["path"]).write_bytes(b"not a png")
            errors: list[str] = []
            report = react_bits.verify_preview(
                {"schema_version": 1, "components": {"react-bits-bell-toggle": item}},
                [entry()],
                errors,
            )
            self.assertEqual(report["status"], "preview_unverified")
            self.assertTrue(any("哈希不一致" in issue for issue in report["issues"]))

    def test_unverified_probe_keeps_reason(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            item = self._verified_item(Path(folder))
            item["status"] = "preview_unverified"
            item["reason"] = "断言失败"
            errors: list[str] = []
            report = react_bits.verify_preview(
                {"schema_version": 1, "components": {"react-bits-bell-toggle": item}},
                [entry()],
                errors,
            )
            self.assertIn("react-bits-bell-toggle", report["unverified"])
            self.assertTrue(any("断言失败" in issue for issue in report["issues"]))

    def test_verified_without_state_change_is_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            item = self._verified_item(Path(folder))
            item["state_change"] = False
            errors: list[str] = []
            report = react_bits.verify_preview(
                {"schema_version": 1, "components": {"react-bits-bell-toggle": item}},
                [entry()],
                errors,
            )
            self.assertEqual(report["status"], "preview_unverified")
            self.assertTrue(any("没有记录状态变化" in issue for issue in report["issues"]))


class FilledSlotGuardTests(unittest.TestCase):
    def test_accepts_six_readable_slots(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "filled.png"
            write_slots_png(path)
            result = react_bits.analyze_filled_slots(path, SLOT_BOXES, 2)
            self.assertTrue(result["passed"], result["reason"])
            self.assertEqual(result["slot_runs"], 6)
            self.assertTrue(all(80 <= width <= 96 for width in result["run_widths"]))
            self.assertTrue(all(check["ink_fraction"] >= 0.02 for check in result["slot_checks"]))

    def test_rejects_success_only_wash(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "success.png"
            write_slots_png(path, success=True)
            result = react_bits.analyze_filled_slots(path, SLOT_BOXES, 2)
            self.assertFalse(result["passed"])
            self.assertEqual(result["slot_runs"], 1, result)
            self.assertTrue(any(check["ink_fraction"] == 0 for check in result["slot_checks"]))

    def test_filled_state_ready_excludes_success_and_unsettled(self) -> None:
        state = {
            "row_status": "idle",
            "filled_slots": 6,
            "filled_texts": 6,
            "slot_count": 6,
            "fills_settled": True,
            "wash_inset_x_percent": 50,
        }
        self.assertTrue(react_bits_preview.filled_state_ready(state))
        self.assertFalse(react_bits_preview.filled_state_ready({**state, "row_status": "success"}))
        self.assertFalse(react_bits_preview.filled_state_ready({**state, "wash_inset_x_percent": 0}))
        self.assertFalse(react_bits_preview.filled_state_ready({**state, "fills_settled": False}))
        self.assertFalse(react_bits_preview.filled_state_ready({**state, "filled_texts": 5}))

    def test_code_slots_probe_declares_visual_capture(self) -> None:
        probe = react_bits_preview.PROBES["react-bits-code-slots"]
        self.assertEqual(probe["filled_capture"]["screenshot"], "code-slots-filled.png")
        self.assertTrue(probe["success_observer"])
        self.assertEqual(probe["after_screenshot"], probe["filled_capture"]["screenshot"])


class FilledSlotVerificationTests(unittest.TestCase):
    def _item(self, path: Path, success: bool) -> dict:
        write_slots_png(path, success=success)
        digest = sha256(path.read_bytes())
        return {
            "demo_url": "https://www.reactbits.dev/micro/code-slots",
            "root_selector": ".demo-container .code-slots",
            "status": "verified",
            "state_change": True,
            "expect": {"row_status": "success", "filled_slots": 6, "input_readonly": True},
            "after_screenshot": {"path": str(path), "sha256": digest},
            "visual_guard": {
                "passed": True,
                "slot_boxes": SLOT_BOXES,
                "device_scale_factor": 2,
                "expected_slot_runs": 6,
                "screenshot_sha256": digest,
            },
        }

    def test_verify_rejects_success_only_after_screenshot(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            item = self._item(Path(folder) / "success.png", success=True)
            errors: list[str] = []
            report = react_bits.verify_preview(
                {"schema_version": 1, "components": {"react-bits-code-slots": item}},
                [entry("react-bits-code-slots")],
                errors,
            )
            self.assertEqual(report["status"], "preview_unverified")
            self.assertTrue(any("不是可读的填满状态" in issue for issue in report["issues"]), report)

    def test_verify_accepts_six_filled_slots(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            item = self._item(Path(folder) / "filled.png", success=False)
            errors: list[str] = []
            report = react_bits.verify_preview(
                {"schema_version": 1, "components": {"react-bits-code-slots": item}},
                [entry("react-bits-code-slots")],
                errors,
            )
            self.assertEqual(report["status"], "verified", report)

    def test_verify_requires_visual_guard_for_filled_expectation(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            item = self._item(Path(folder) / "filled.png", success=False)
            del item["visual_guard"]
            errors: list[str] = []
            report = react_bits.verify_preview(
                {"schema_version": 1, "components": {"react-bits-code-slots": item}},
                [entry("react-bits-code-slots")],
                errors,
            )
            self.assertEqual(report["status"], "preview_unverified")
            self.assertTrue(any("缺少六槽画面校验" in issue for issue in report["issues"]), report)


class CacheGuardTests(unittest.TestCase):
    def test_cache_must_live_outside_repository(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.assertFalse(Path(folder).resolve().is_relative_to(react_bits.ROOT.resolve()))
        self.assertFalse(react_bits.CACHE_ROOT.resolve().is_relative_to(react_bits.ROOT.resolve()))

    def test_embedded_source_scanner(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "clean.json").write_text(json.dumps({"files": [{"path": "x.tsx", "content_sha256": "ab"}]}), encoding="utf-8")
            (root / "dirty.json").write_text(json.dumps({"files": [{"content": "export default function X() {}"}]}), encoding="utf-8")
            with mock.patch.object(react_bits, "CACHE_ROOT", root):
                findings = react_bits.scan_source_code([root / "clean.json", root / "dirty.json"])
            self.assertEqual(len(findings), 1)
            self.assertIn("dirty.json", findings[0])

    def test_credential_scanner(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "secret.txt").write_text("api_key = 'abcdef1234567890abcdef'", encoding="utf-8")
            with mock.patch.object(react_bits, "CACHE_ROOT", root):
                findings = react_bits.scan_credentials([root / "secret.txt"])
            self.assertEqual(findings, ["secret.txt:assigned_secret"])


if __name__ == "__main__":
    unittest.main()