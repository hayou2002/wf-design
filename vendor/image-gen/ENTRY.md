---
name: image-gen
description: 本机生图/改图脚本，把 oil-ui 的 image_gen.py 契约接到 magpie 生图通道（magpie-image，默认模型 a6api/gpt-image-2.5）。当需要文生图、参考图改图、生成图标/插画/素材，或让 oil-ui 等工具通过外部脚本生图时使用。
---

# image-gen（magpie 生图桥接）

本 Skill 只提供一个脚本：`scripts/image_gen.py`。它是 **oil-ui 外部生图脚本契约** 的实现，
底层调用本机 magpie 生图通道（`magpie tool generate_image`）。oil-ui 检测到本脚本后，
`oil_ui_image` 的 `imageSource` 会变成 `image-gen`，生图走 magpie 而不是 oiloil 余额。

## 何时用

- 需要生成图片（文生图）或基于参考图改图。
- oil-ui / `oil_ui_image` 需要外部生图脚本时（自动被发现，无需配置）。

## 调用方式

```bash
python3 scripts/image_gen.py generate --prompt-file <prompt.txt> --out <out.png> --size 1024x1024 --json
python3 scripts/image_gen.py edit --prompt-file <prompt.txt> --out <out.png> --image <ref.png> --json
```

参数：`--prompt`（或 `--prompt-file`）、`--out`（必填）、`--size`（`WxH` / `1K` / `2K` / `4K` / `auto`）、
`--background auto|opaque|transparent`、`--model provider/model`、`--quality`、`--force`、`--image <ref>`（可多次）。

stdout **只输出一个 JSON**：成功 `{"ok":true,"files":["<绝对路径>"],"saved":"…"}`，失败 `{"ok":false,"error":"…"}` 且退出码非 0。

## 硬性要求

- 结果必须写到 `--out` 指定的那个路径（oil-ui 只认这个路径）。
- magpie 默认模型由 Magpie 应用 Settings → Models → Images 决定；用 `magpie tools generate_image` 查看可用模型。
- 环境变量：`OIL_MAGPIE_BIN` 指定 magpie 可执行文件；`OIL_IMAGE_GEN_TIMEOUT` 覆盖超时（默认 600 秒）。
- 只用 magpie，不要回落到 oiloil 生图。
