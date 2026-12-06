#!/usr/bin/env python3
"""APG 试点的离线回归测试（不联网、不写用户缓存）。"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import apg
import apg_preview


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def section(section_id: str, heading: str, body: str) -> str:
    return f'<section id="{section_id}"><h2>{heading}</h2>{body}</section>'


def examples(names: list[str]) -> str:
    items = "".join(
        f'<li><a href="examples/{name}.html">{name.replace("-", " ").title()} Example</a>: Demo {name}.</li>'
        for name in names
    )
    return f"<ul>{items}</ul>"


def roles(role: str, props: list[str]) -> str:
    prop_text = ", ".join(f"<code>{prop}</code>" for prop in props)
    return (
        f'<ul><li>The container has a role of <a href="#{role}" class="role-reference">{role}</a>.</li>'
        f"<li>It uses {prop_text}.</li></ul>"
    )


def pattern_html(slug: str, h1: str, sections: list[str]) -> str:
    return f"<html><body><main><h1>{h1}</h1>{''.join(sections)}</main></body></html>"


def dialog_html() -> str:
    return pattern_html(
        "dialog-modal",
        "Dialog (Modal) Pattern",
        [
            section(
                "about",
                "About This Pattern",
                '<p>A dialog is a window overlaid on another window. See the <a href="../alertdialog/alertdialog-pattern.html">Alert Dialog Pattern</a>.</p>'
                "<ul><li>Use alertdialog for brief important messages.</li></ul>",
            ),
            section("examples", "Examples", examples(["dialog", "datepicker-dialog"])),
            section(
                "keyboard_interaction",
                "Keyboard Interaction",
                "<ul><li><kbd>Escape</kbd>: Closes the dialog.</li><li><kbd>Tab</kbd>: Moves focus inside.</li></ul>"
                "<h3>Note</h3><p>Initial focus placement is described here.</p>",
            ),
            section("roles_states_properties", "WAI-ARIA Roles, States, and Properties", roles("dialog", ["aria-modal", "aria-labelledby"])),
        ],
    )


def combobox_html() -> str:
    groups = "".join(
        f"<h3>{heading}</h3><ul><li><kbd>Down Arrow</kbd>: moves into the {heading.split()[0].lower()} popup.</li><li>listbox popup behavior.</li></ul>"
        for heading in (
            "Combobox Keyboard Interaction",
            "Listbox Popup Keyboard Interaction",
            "Grid Popup Keyboard Interaction",
            "Tree Popup Keyboard Interaction",
            "Dialog Popup Keyboard Interaction",
        )
    )
    return pattern_html(
        "combobox",
        "Combobox Pattern",
        [
            section("about", "About This Pattern", "<p>A combobox has an associated popup.</p><ul><li>The popup may be a listbox, grid, tree, or dialog.</li></ul>"),
            section(
                "examples",
                "Examples",
                examples(
                    [
                        "combobox-select-only",
                        "combobox-autocomplete-both",
                        "combobox-autocomplete-list",
                        "combobox-autocomplete-none",
                        "grid-combo",
                        "combobox-datepicker",
                    ]
                ),
            ),
            section("keyboard_interaction", "Keyboard Interaction", "<ul><li><kbd>Tab</kbd>: enters the combobox.</li></ul>" + groups),
            section("roles_states_properties", "WAI-ARIA Roles, States, and Properties", roles("combobox", ["aria-expanded", "aria-controls", "aria-activedescendant"])),
        ],
    )


def grid_html() -> str:
    data_grid = (
        "<p>A grid can present tabular information.</p>"
        "<section><h3>Keyboard Interaction For Data Grids</h3><ul><li><kbd>Right Arrow</kbd>: moves right.</li><li><kbd>Home</kbd>: first cell.</li></ul></section>"
    )
    layout_grid = (
        "<p>A layout grid groups widgets.</p>"
        "<section><h3>Keyboard Interaction For Layout Grids</h3><ul><li><kbd>Right Arrow</kbd>: moves right.</li></ul></section>"
    )
    grid_nav = (
        "<p>Two aspects of cell navigation.</p>"
        '<section id="gridNav_focus"><h3>Whether to Focus on a Cell Or an Element Inside It</h3><p>Choose focus target.</p></section>'
        '<section id="gridNav_inside"><h3>Editing and Navigating Inside a Cell</h3><p>Editing behavior.</p></section>'
    )
    return pattern_html(
        "grid",
        "Grid (Interactive Tabular Data and Layout Containers) Pattern",
        [
            section("about", "About This Pattern", "<p>A grid is a composite widget.</p><ul><li>Use data grids for tabular information.</li></ul>"),
            section("examples", "Examples", examples(["layout-grids", "data-grids", "advanced-data-grid"])),
            section("dataGrid", "Data Grids For Presenting Tabular Information", data_grid),
            section("layoutGrid", "Layout Grids for Grouping Widgets", layout_grid),
            section("gridNav", "Keyboard Interaction - Setting Focus and Navigating Inside Cells", grid_nav),
            section("roles_states_properties", "WAI-ARIA Roles, States, and Properties", roles("grid", ["aria-rowcount", "aria-colcount"])),
        ],
    )


def meta(slug: str, name: str, aliases: list[str]) -> dict:
    return {
        "slug": slug,
        "name": name,
        "url": f"https://www.w3.org/WAI/ARIA/apg/patterns/{slug}/",
        "aliases": aliases,
        "raw_pattern_path": f"content/patterns/{slug}/{slug}-pattern.html",
    }


class RedirectDiscoveryTest(unittest.TestCase):
    def test_redirects_and_discovery(self) -> None:
        text = """export default [
            { redirect: ["dialog_modal", "keyboard-interaction-7"], to: "https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/", name: "Dialog Modal Pattern" },
            { redirect: ["combobox", "examples-2"], to: "https://www.w3.org/WAI/ARIA/apg/patterns/combobox/", name: "Combobox Pattern" },
            { redirect: ["grid", "h-note-0"], to: "https://www.w3.org/WAI/ARIA/apg/patterns/grid/", name: "Grid Pattern" },
        ];"""
        redirects = apg.parse_redirects(text)
        self.assertEqual(len(redirects), 3)
        result = apg.discover_patterns(redirects, apg.PILOT)
        self.assertEqual([item["slug"] for item in result["patterns"]], list(apg.PILOT))
        dialog = result["patterns"][0]
        self.assertEqual(dialog["url"], "https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/")
        self.assertIn("dialog_modal", dialog["aliases"])
        self.assertNotIn("h-note-0", result["patterns"][2]["aliases"])

    def test_unknown_pattern_raises(self) -> None:
        redirects = apg.parse_redirects(
            'export default [{ redirect: ["dialog_modal"], to: "https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/", name: "Dialog Modal Pattern" }];'
        )
        with self.assertRaises(RuntimeError):
            apg.discover_patterns(redirects, ["combobox"])


class PatternNormalizationTest(unittest.TestCase):
    def test_dialog_keyboard_and_note_preserved(self) -> None:
        parsed = apg.parse_pattern(dialog_html(), meta("dialog-modal", "Dialog Modal Pattern", ["dialog_modal"]))
        content = parsed["content"]
        self.assertEqual(len(content["examples"]), 2)
        groups = content["keyboard"]["groups"]
        self.assertEqual(len(groups), 1)
        self.assertIn("Escape", groups[0]["markdown"])
        self.assertIn("Initial focus placement", groups[0]["markdown"])

    def test_combobox_h3_groups_preserved(self) -> None:
        parsed = apg.parse_pattern(combobox_html(), meta("combobox", "Combobox Pattern", ["combobox"]))
        headings = {group["heading"] for group in parsed["content"]["keyboard"]["groups"]}
        self.assertIn("Combobox Keyboard Interaction", headings)
        self.assertIn("Listbox Popup Keyboard Interaction", headings)
        self.assertIn("Grid Popup Keyboard Interaction", headings)
        self.assertIn("Tree Popup Keyboard Interaction", headings)
        self.assertIn("Dialog Popup Keyboard Interaction", headings)

    def test_grid_keyboard_sections_not_flat_dropped(self) -> None:
        parsed = apg.parse_pattern(grid_html(), meta("grid", "Grid Pattern", ["grid"]))
        content = parsed["content"]
        section_ids = apg.collect_section_ids(content["sections"])
        self.assertTrue({"dataGrid", "layoutGrid", "gridNav"} <= section_ids)
        headings = {group["heading"] for group in content["keyboard"]["groups"]}
        self.assertIn("Keyboard Interaction For Data Grids", headings)
        self.assertIn("Keyboard Interaction For Layout Grids", headings)
        self.assertIn("Whether to Focus on a Cell Or an Element Inside It", headings)

    def test_links_are_absolutized(self) -> None:
        parsed = apg.parse_pattern(dialog_html(), meta("dialog-modal", "Dialog Modal Pattern", ["dialog_modal"]))
        self.assertIn("https://www.w3.org/WAI/ARIA/apg/patterns/", parsed["content"]["about_markdown"])


class QueryAndLicenseTest(unittest.TestCase):
    def test_query_returns_behavior_and_examples(self) -> None:
        entry = {
            "id": "apg-dialog-modal",
            "name": "Dialog (Modal) Pattern",
            "title": "WAI-ARIA APG Dialog (Modal) Pattern",
            "kind": "behavior_contract",
            "categories": ["overlay", "accessibility"],
            "aliases": ["对话框", "dialog"],
            "problem": "A dialog overlays the page.",
            "tasks": ["focus trap"],
            "decision_rules": [],
            "verify": ["check"],
            "references": [{"name": "pattern", "url": "https://example.test", "role": "accessibility_contract", "focus": "pattern"}],
            "status": "verified",
            "last_verified": "2026-11-25",
            "source": {
                "pattern_url": "https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/",
                "repository": apg.REPOSITORY,
                "commit": apg.COMMIT,
                "license": apg.LICENSE_NAME,
                "license_url": apg.LICENSE_URL,
                "fetched_at": "2026-11-25T00:00:00+00:00",
                "aria_query": {"package": apg.ARIA_QUERY_PACKAGE, "license": "Apache-2.0"},
            },
            "content": {
                "summary": "A dialog overlays the page.",
                "selection_rules": ["Use alertdialog for brief messages."],
                "keyboard": {
                    "groups": [
                        {
                            "id": "keyboard_interaction",
                            "heading": "Keyboard Interaction",
                            "parent_heading": None,
                            "anchor_known": True,
                            "markdown": "Escape closes the dialog. Tab moves focus inside the dialog.",
                        }
                    ]
                },
                "aria": {"roles": ["dialog"], "states_properties": ["aria-modal"], "markdown": "The dialog has aria-modal."},
                "examples": [
                    {
                        "name": "dialog",
                        "title": "Modal Dialog Example",
                        "description": "Multiple layers of modal dialogs.",
                        "url": "https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/examples/dialog/",
                    }
                ],
            },
        }
        root = Path(tempfile.mkdtemp(prefix="apg-query-test-"))
        self.addCleanup(shutil.rmtree, root, True)
        index = root / "index.json"
        index.write_text(json.dumps({"entries": [entry]}), encoding="utf-8")
        with mock.patch.object(apg, "INDEX", index):
            result = apg.query_index("对话框 焦点", 1)
        self.assertEqual(result["results"][0]["id"], "apg-dialog-modal")
        keyboard = result["results"][0]["guidance"]["keyboard"]
        self.assertEqual(keyboard[0]["heading"], "Keyboard Interaction")
        self.assertIn("Escape", keyboard[0]["excerpt"])
        self.assertEqual(
            result["results"][0]["official_examples"][0]["url"],
            "https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/examples/dialog/",
        )

    def test_license_notice_uses_w3c_not_mit(self) -> None:
        bundle = {
            "copyright_year": 2026,
            "copyright_year_source": "apg_home",
            "license_md": "All documents in this Repository are licensed under the W3C Software and Document License.",
            "license_terms": "Permission to copy, modify, and distribute this work. " * 10,
            "license_record": {},
            "terms_record": {},
            "short_notice_record": {},
            "home_record": {},
        }
        license_info = apg.build_license(bundle)
        self.assertEqual(license_info["name"], apg.LICENSE_NAME)
        self.assertNotIn("MIT", license_info["name"])
        self.assertIn("W3C® Software and Document License", license_info["notice"])
        self.assertIn("WITHOUT ANY WARRANTY", license_info["notice"])
        self.assertIn("World Wide Web Consortium", license_info["notice"])


class CacheIntegrityTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="apg-cache-test-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        patcher = mock.patch.object(apg, "CACHE_ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_hash_and_missing_file_are_detected(self) -> None:
        relative = "raw/sample.txt"
        path = self.root / relative
        path.parent.mkdir(parents=True)
        data = b"official bytes"
        path.write_bytes(data)
        record = {"path": relative, "sha256": sha256(data), "bytes": len(data)}
        (path.parent / "sample.txt.meta.json").write_text(
            json.dumps({"sha256": sha256(data), "bytes": len(data), "url": "https://example.test"}, ensure_ascii=False),
            encoding="utf-8",
        )
        self.assertEqual(apg.check_cached_record(record, [], "test"), 1)

        path.write_bytes(b"tampered")
        errors: list[str] = []
        self.assertEqual(apg.check_cached_record(record, errors, "test"), 0)
        self.assertIn("哈希不一致", " ".join(errors))

        path.unlink()
        errors = []
        self.assertEqual(apg.check_cached_record(record, errors, "test"), 0)
        self.assertIn("缓存文件不存在", " ".join(errors))


class PreviewHelperTest(unittest.TestCase):
    def test_png_check_requires_real_content(self) -> None:
        from PIL import Image, ImageDraw

        root = Path(tempfile.mkdtemp(prefix="apg-png-test-"))
        self.addCleanup(shutil.rmtree, root, True)
        blank = root / "blank.png"
        Image.new("RGB", (1000, 700), "white").save(blank)
        self.assertFalse(apg_preview.png_check(blank)["nonblank"])

        nonblank = root / "nonblank.png"
        image = Image.new("RGB", (1000, 700), "white")
        draw = ImageDraw.Draw(image)
        draw.rectangle((200, 200, 800, 500), fill=(20, 40, 80))
        draw.text((240, 240), "Modal Dialog", fill="white")
        image.save(nonblank)
        self.assertTrue(apg_preview.png_check(nonblank)["nonblank"])


class RealCacheSmokeTest(unittest.TestCase):
    @unittest.skipUnless((apg.CACHE_ROOT / "index.json").is_file(), "本机没有 APG 试点缓存")
    def test_real_index_keeps_core_verification(self) -> None:
        result = apg.verify_index(apg.load_adapter())
        self.assertTrue(result["ok"], result["errors"])
        self.assertIn(result["preview"]["status"], {"verified", "preview_unverified"})


if __name__ == "__main__":
    unittest.main()