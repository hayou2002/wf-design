#!/usr/bin/env python3
"""DESIGN.md 视觉系统索引的离线回归测试（不联网、不写用户缓存）。"""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import design_md


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def document_text(broken: bool = False) -> str:
    surface = "{colors.missing}" if broken else "{colors.surface}"
    return f"""---
version: alpha
name: Ant Design
description: Fixture visual system for offline tests.
colors:
  primary: '#1677FF'
  success: '#52C41A'
  surface: '#FFFFFF'
typography:
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 22px
rounded:
  none: 0px
  DEFAULT: 6px
  full: 9999px
spacing:
  unit: 4px
  sm: 8px
  md: 16px
  lg: 24px
components:
  button-primary:
    backgroundColor: '{{colors.primary}}'
    textColor: '#FFFFFF'
    rounded: '{{rounded.DEFAULT}}'
    height: 32px
  button-default:
    backgroundColor: '{surface}'
---

## Overview

Fixture overview explains the visual language.

## Colors

Primary is the single brand seed; semantic colors stay separate.

## Typography

Body text uses 14px at 400 weight.

## Layout

Spacing steps in 4px units.

## Elevation & Depth

Motion uses easing and duration prose only; no motion tokens exist in this fixture.

## Shapes

Default radius is 6px.

## Components

Buttons are 32px tall.

## Do's and Don'ts

Do keep one primary action per screen.

## Customization

Theme seeds can be replaced.
"""


def lint_payload() -> dict:
    return {
        "findings": [
            {
                "severity": "warning",
                "path": "components.button-primary",
                "message": "textColor (#ffffff) on backgroundColor (#1677ff) has contrast ratio 4.10:1, below WCAG AA minimum of 4.5:1.",
                "rule": "contrast-ratio",
            },
            {
                "severity": "info",
                "message": "Design system defines 3 colors, 1 typography scales, 3 rounding levels, 4 spacing tokens, 2 components.",
                "rule": "token-summary",
            },
        ],
        "summary": {"errors": 0, "warnings": 1, "infos": 1},
    }


class DesignMdFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = Path(tempfile.mkdtemp(prefix="design-md-test-"))
        self.cache = self.temp / "design-md"
        self.preview = self.temp / "ant-design-pilot"
        self.preview.mkdir(parents=True)
        self.patcher = mock.patch.multiple(
            design_md,
            CACHE_ROOT=self.cache,
            RAW=self.cache / "raw",
            INDEX=self.cache / "index.json",
            PREVIEW_MANIFEST=self.preview / "preview.json",
        )
        self.patcher.start()

    def tearDown(self) -> None:
        self.patcher.stop()
        import shutil

        shutil.rmtree(self.temp, ignore_errors=True)

    def record(self, relative: str, data: bytes, command: list[str], exit_code: int | None = None) -> dict:
        path = self.cache / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        meta = {
            "path": relative.replace("\\", "/"),
            "sha256": sha256_bytes(data),
            "bytes": len(data),
            "fetched_at": "2026-11-25T00:00:00+00:00",
            "command": command,
        }
        if exit_code is not None:
            meta["exit_code"] = exit_code
        (path.parent / (path.name + ".meta.json")).write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return meta

    def write_preview(self) -> None:
        png = b"\x89PNG\r\n\x1a\nfixture"
        (self.preview / "shot.png").write_bytes(png)
        manifest = {
            "generated_at": "2026-11-25T00:00:00+00:00",
            "page": {"url": "https://ant.design/components/table-cn#table-demo-row-selection-and-operation"},
            "screenshot": {
                "path": str(self.preview / "shot.png"),
                "sha256": sha256_bytes(png),
                "bytes": len(png),
                "width": 10,
                "height": 10,
            },
        }
        (self.preview / "preview.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")

    def build(self, broken: bool = False) -> None:
        self.write_preview()
        text = document_text(broken)
        doc = self.record(design_md.DOC_REL, text.encode("utf-8"), ["antd", "design.md", "--format", "json"])
        self.record(
            design_md.ENVELOPE_REL,
            json.dumps({"doc": text}, ensure_ascii=False).encode("utf-8"),
            ["antd", "design.md", "--format", "json"],
        )
        self.record("raw/cli-version.txt", b"6.7.2\n", ["antd", "--cli-version"])
        self.record("raw/changelog.json", json.dumps({"latest": [{"version": "6.7.2"}]}).encode("utf-8"), ["antd", "changelog"])
        self.record(design_md.LINT_REL, json.dumps(lint_payload()).encode("utf-8"), ["designmd", "lint"], exit_code=0)
        self.record(design_md.RULES_REL, json.dumps({"rules": [{"id": "contrast-ratio", "severity": "warning"}]}).encode("utf-8"), ["designmd", "spec"])
        self.record(design_md.EXPORT_REL, b"{}", ["designmd", "export", "--format", "dtcg"], exit_code=0)
        self.record(
            design_md.CROSSCHECK_REL,
            json.dumps(
                {
                    "status": "checked",
                    "checked_at": "2026-11-25T00:00:00+00:00",
                    "doc_sha256": doc["sha256"],
                    "entries": [
                        {
                            "url": design_md.OFFICIAL_URLS["document_page"],
                            "status": "checked",
                            "identical_to_cached_document": True,
                        }
                    ],
                }
            ).encode("utf-8"),
            ["crosscheck"],
        )

    def sync_and_index(self, broken: bool = False) -> dict:
        self.build(broken)
        result = design_md.sync(True, False)
        self.assertTrue(result["ok"])
        payload = json.loads(design_md.INDEX.read_text(encoding="utf-8"))
        return payload

    def test_structure_and_normalized_metadata(self) -> None:
        index = self.sync_and_index()
        self.assertEqual(index["kind"], "design_md_index")
        self.assertEqual(index["document"]["identity"]["name"], "Ant Design")
        self.assertEqual(index["document"]["identity"]["spec_version"], "alpha")
        self.assertEqual(
            index["document"]["token_counts"],
            {"colors": 3, "typography": 1, "rounded": 3, "spacing": 4, "components": 2},
        )
        self.assertEqual(index["document"]["coverage"]["missing"], [])
        self.assertEqual(index["document"]["coverage"]["extra_sections"], ["Customization"])
        gaps = {gap["id"] for gap in index["document"]["coverage"]["gaps"]}
        self.assertIn("motion", gaps)
        self.assertIn("voice", gaps)
        self.assertFalse(index["preview"]["exists_for_design_md"])

    def test_license_and_source_links(self) -> None:
        index = self.sync_and_index()
        source = index["document"]["source"]
        self.assertEqual(source["license"], "MIT")
        self.assertEqual(source["official_urls"]["document_page"], "https://ant.design/design.md")
        self.assertIn("github.com/ant-design/ant-design", source["repository"])
        self.assertEqual(index["adapter"]["tool"]["license"], "Apache-2.0")

    def test_verify_passes_and_keeps_warnings_distinct(self) -> None:
        self.sync_and_index()
        result = design_md.verify_index(design_md.load_adapter())
        self.assertTrue(result["ok"], result["errors"])
        self.assertEqual(result["lint"]["errors"], 0)
        self.assertEqual(result["lint"]["warnings"], 1)
        self.assertEqual(result["lint"]["status"], "passed_with_warnings")

    def test_query_returns_tokens_rationale_and_links(self) -> None:
        self.sync_and_index()
        result = design_md.query_index("主色 primary", 1)
        self.assertEqual(result["match_type"], "visual_system")
        item = result["results"][0]
        self.assertEqual(item["tokens"]["colors"]["primary"], "#1677FF")
        self.assertEqual(item["rationale"][0]["section"], "Colors")
        self.assertTrue(item["rationale"][0]["excerpt"])
        self.assertTrue(any("ant.design/design.md" in ref["url"] for ref in item["references"]))

    def test_query_gap_is_not_invented(self) -> None:
        self.sync_and_index()
        result = design_md.query_index("动效缓动时长", 1)
        self.assertEqual(result["match_type"], "gap")
        self.assertEqual(result["results"][0]["tokens"], {})

    def test_query_without_match_is_empty(self) -> None:
        self.sync_and_index()
        result = design_md.query_index("视频播放器", 1)
        self.assertEqual(result["match_type"], "none")
        self.assertEqual(result["results"], [])

    def test_error_severity_fails_while_warning_does_not(self) -> None:
        index = self.sync_and_index()
        index["lint"]["findings"].append({"severity": "error", "message": "fixture error", "rule": "schema"})
        index["lint"]["computed_summary"]["errors"] = 1
        index["lint"]["reported_summary"]["errors"] = 1
        index["lint"]["status"] = "failed"
        design_md.INDEX.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
        result = design_md.verify_index(design_md.load_adapter())
        self.assertFalse(result["ok"])
        self.assertTrue(any("error" in error for error in result["errors"]))

    def test_missing_lint_metadata_fails(self) -> None:
        self.sync_and_index()
        (self.cache / (design_md.LINT_REL + ".meta.json")).unlink()
        result = design_md.verify_index(design_md.load_adapter())
        self.assertFalse(result["ok"])
        self.assertTrue(any("meta.json" in error for error in result["errors"]))

    def test_tampered_document_fails(self) -> None:
        self.sync_and_index()
        path = self.cache / design_md.DOC_REL
        path.write_bytes(path.read_bytes() + b"\n")
        result = design_md.verify_index(design_md.load_adapter())
        self.assertFalse(result["ok"])
        self.assertTrue(any("哈希" in error for error in result["errors"]))

    def test_broken_token_reference_fails(self) -> None:
        self.sync_and_index(broken=True)
        result = design_md.verify_index(design_md.load_adapter())
        self.assertFalse(result["ok"])
        self.assertTrue(any("token 引用" in error for error in result["errors"]))

    def test_missing_preview_is_warning_not_error(self) -> None:
        self.build()
        (self.preview / "preview.json").unlink()
        design_md.sync(True, False)
        result = design_md.verify_index(design_md.load_adapter())
        self.assertTrue(result["ok"], result["errors"])
        self.assertTrue(any("预览" in warning for warning in result["warnings"]))

    def test_wrong_license_fails(self) -> None:
        index = self.sync_and_index()
        index["document"]["source"]["license"] = "Apache-2.0"
        design_md.INDEX.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
        result = design_md.verify_index(design_md.load_adapter())
        self.assertFalse(result["ok"])
        self.assertTrue(any("MIT" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()