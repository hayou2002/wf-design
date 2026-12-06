#!/usr/bin/env python3
"""Ant Design 试点同步语义的离线回归测试（不联网、不写用户缓存）。"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import ant_design

FIXTURE = {
    "Table": {
        "demo": "row-selection-and-operation",
        "anchor": "table-demo-row-selection-and-operation",
        "name_zh": "表格",
        "problem": "展示行列数据与批量操作。",
        "category": "Data Display",
        "demo_title": "带操作的选择",
    },
    "Drawer": {
        "demo": "basic-right",
        "anchor": "components-drawer-demo-basic-right",
        "name_zh": "抽屉",
        "problem": "屏幕边缘滑出的浮层面板。",
        "category": "Feedback",
        "demo_title": "基础右侧",
    },
    "Form": {
        "demo": "basic",
        "anchor": "form-demo-basic",
        "name_zh": "表单",
        "problem": "高性能表单控件，自带校验。",
        "category": "Data Entry",
        "demo_title": "基础表单",
    },
}
FIXTURE_QUERIES = [("表格", "antd-table"), ("抽屉", "antd-drawer"), ("表单", "antd-form")]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def doc_markdown(name: str) -> str:
    spec = FIXTURE[name]
    return (
        f"## 何时使用 {{#when-to-use}}\n\n- {spec['problem']}\n\n"
        f"## 代码演示\n\n<code src=\"./demo/{spec['demo']}.tsx\">{spec['demo_title']}</code>\n\n"
        f"## API\n\n| 属性 | 说明 |\n| --- | --- |\n| title | {name} |\n"
    )


def demos_payload(name: str) -> dict:
    spec = FIXTURE[name]
    return {
        "component": name,
        "demos": [
            {"name": spec["demo"], "title": spec["demo_title"], "description": "fixture demo"},
            {"name": "other-demo", "title": "其他示例", "description": "fixture extra demo"},
        ],
    }


def demo_payload(name: str) -> dict:
    spec = FIXTURE[name]
    return {
        "component": name,
        "demo": spec["demo"],
        "title": spec["demo_title"],
        "description": "fixture demo",
        "code": f"export default () => <div>{name}</div>;\n",
    }


class ScopedSyncTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="antd-pilot-test-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self._write_fixture_cache()
        patches = {
            "CACHE_ROOT": self.root,
            "INDEX": self.root / "index.json",
            "RAW": self.root / "raw",
            "QUERY_EXPECTATIONS": FIXTURE_QUERIES,
        }
        for attribute, value in patches.items():
            patcher = mock.patch.object(ant_design, attribute, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.adapter = ant_design.load_adapter()

    def write_raw(self, relative: str, text: str, command: list[str]) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        data = text.encode("utf-8")
        path.write_bytes(data)
        record = {
            "path": relative.replace("\\", "/"),
            "sha256": sha256_bytes(data),
            "bytes": len(data),
            "fetched_at": "2026-11-24T18:00:00+00:00",
            "command": command,
        }
        (path.parent / (path.name + ".meta.json")).write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _write_fixture_cache(self) -> None:
        self.write_raw("raw/cli-version.txt", "6.7.2\n", ["antd", "--cli-version"])
        self.write_raw(
            "raw/npm-meta.json",
            json.dumps(
                {
                    "license": "MIT",
                    "version": "6.7.2",
                    "repository.url": "https://github.com/ant-design/ant-design-cli",
                },
                indent=2,
            ),
            ["npm", "view"],
        )
        listing = [
            {
                "name": name,
                "nameZh": FIXTURE[name]["name_zh"],
                "description": f"{name} component",
                "descriptionZh": FIXTURE[name]["problem"],
                "since": "",
                "category": FIXTURE[name]["category"],
            }
            for name in FIXTURE
        ]
        self.write_raw("raw/list.json", json.dumps(listing, ensure_ascii=False), ["antd", "list"])
        self.write_raw(
            "raw/changelog.json",
            json.dumps({"latest": [{"version": "6.7.2"}]}),
            ["antd", "changelog"],
        )
        self.write_raw(
            "raw/design-md.json",
            json.dumps({"doc": "# Design\n\nversion: 0.3.0\n"}),
            ["antd", "design.md"],
        )
        anchors = {"schema_version": 1, "generated_at": "2026-11-24T18:00:00+00:00", "entries": {}}
        for name, spec in FIXTURE.items():
            slug = name.casefold()
            self.write_raw(f"raw/doc/{slug}-zh.json", json.dumps({"name": name, "doc": doc_markdown(name)}, ensure_ascii=False), ["antd", "doc", name])
            self.write_raw(f"raw/demos/{slug}.json", json.dumps(demos_payload(name), ensure_ascii=False), ["antd", "demo", name])
            self.write_raw(
                f"raw/demo/{slug}-{spec['demo']}.json",
                json.dumps(demo_payload(name), ensure_ascii=False),
                ["antd", "demo", name, spec["demo"]],
            )
            anchors["entries"][name] = {
                "demo_name": spec["demo"],
                "demo_anchor": spec["anchor"],
                "verified_at": "2026-11-24T18:00:00+00:00",
                "status": 200,
            }
        self.write_raw("raw/page-anchors.json", json.dumps(anchors, ensure_ascii=False), ["playwright"])

    def entries(self) -> list[dict]:
        return json.loads((self.root / "index.json").read_text(encoding="utf-8"))["entries"]

    def names(self) -> list[str]:
        return [entry["name"] for entry in self.entries()]

    def test_full_sync_then_verify(self) -> None:
        result = ant_design.sync(list(ant_design.PILOT), from_cache=True)
        self.assertEqual(result["entries"], 3)
        self.assertEqual(result["coverage"]["missing"], [])
        self.assertEqual(self.names(), ["Drawer", "Form", "Table"])
        self.assertEqual(ant_design.verify_index(self.adapter)["errors"], [])

    def test_scoped_sync_keeps_other_pilot_entries(self) -> None:
        ant_design.sync(list(ant_design.PILOT), from_cache=True)
        before = {entry["name"]: entry for entry in self.entries()}

        result = ant_design.sync(["Table"], from_cache=True)

        self.assertEqual(self.names(), ["Drawer", "Form", "Table"])
        self.assertEqual(sorted(result["retained"]), ["Drawer", "Form"])
        self.assertEqual(result["dropped"], [])
        self.assertEqual(self.entries()[0], before["Drawer"])
        self.assertEqual(self.entries()[1], before["Form"])
        self.assertEqual(ant_design.verify_index(self.adapter)["errors"], [])
        self.assertEqual(ant_design.query_index("抽屉", 3)["results"][0]["id"], "antd-drawer")

    def test_scoped_sync_reports_component_with_broken_cache(self) -> None:
        ant_design.sync(list(ant_design.PILOT), from_cache=True)
        broken = self.root / "raw/demos/drawer.json"
        broken.write_bytes(broken.read_bytes() + b"\n")

        result = ant_design.sync(["Table"], from_cache=True)

        self.assertEqual(self.names(), ["Form", "Table"])
        self.assertEqual([item["name"] for item in result["dropped"]], ["Drawer"])
        self.assertIn("缓存文件已变化", result["dropped"][0]["reason"])
        self.assertEqual(result["coverage"]["missing"], ["Drawer"])
        self.assertEqual(result["retained"], ["Form"])
        self.assertIn("warnings", result)
        verify = ant_design.verify_index(self.adapter)
        self.assertFalse(verify["ok"])
        self.assertIn("条目数应为 3，实际 2", verify["errors"])

    def test_offline_rebuild_restores_full_pilot(self) -> None:
        ant_design.sync(list(ant_design.PILOT), from_cache=True)
        ant_design.sync(["Table"], from_cache=True)

        result = ant_design.sync(list(ant_design.PILOT), from_cache=True)

        self.assertEqual(result["source"], "cache")
        self.assertEqual(self.names(), ["Drawer", "Form", "Table"])
        self.assertEqual(result["coverage"]["missing"], [])
        self.assertEqual(ant_design.verify_index(self.adapter)["errors"], [])

    def test_scoped_sync_rejects_component_outside_pilot(self) -> None:
        with self.assertRaises(RuntimeError):
            ant_design.sync(["Button"], from_cache=True)
        self.assertFalse((self.root / "index.json").exists())


if __name__ == "__main__":
    unittest.main()