#!/usr/bin/env python3
"""image-gen bridge — implements the oil-ui image_gen.py contract on top of magpie.

Contract (what oil-ui calls):
    python3 image_gen.py <generate|edit> --prompt-file <path> --out <file>
        --size <WxH|1K|2K|4K|auto> --json
        [--background auto|opaque|transparent] [--model <provider/model>]
        [--force] [--image <ref> ...]

Prints exactly one JSON object on stdout. oil-ui only accepts a result file that
is exactly the requested --out path, so this script always delivers to --out.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
MAGPIE_CANDIDATES = [
    r"~/AppData\Local\Programs\magpie\magpie.com",
    r"~/AppData\Local\Programs\magpie\magpie.exe",
    "/Applications/Magpie.app/Contents/MacOS/magpie",
    "/usr/local/bin/magpie",
]
DEFAULT_TIMEOUT = 600


def find_magpie():
    for key in ("OIL_MAGPIE_BIN", "MAGPIE_BIN"):
        value = os.environ.get(key)
        if value and Path(value).exists():
            return value
    found = shutil.which("magpie")
    if found:
        return found
    for candidate in MAGPIE_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return None


def normalize_size(value):
    """magpie wants WxH; oil-ui may hand us 1K/2K/4K/auto."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() == "auto":
        return None
    match = re.fullmatch(r"(\d+)\s*[xX*]\s*(\d+)", text)
    if match:
        return f"{match.group(1)}x{match.group(2)}"
    match = re.fullmatch(r"(\d+)\s*[kK]", text)
    if match:
        side = int(match.group(1)) * 1024
        return f"{side}x{side}"
    return text


def emit(payload, code=0):
    sys.stdout.write(json.dumps(payload, ensure_ascii=False))
    sys.stdout.write("\n")
    sys.stdout.flush()
    return code


def snapshot(folder):
    try:
        entries = list(folder.iterdir())
    except OSError:
        return {}
    return {
        entry: entry.stat().st_mtime
        for entry in entries
        if entry.is_file() and entry.suffix.lower() in IMAGE_EXT
    }


def main(argv):
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("mode", nargs="?", default="generate")
    parser.add_argument("--prompt-file")
    parser.add_argument("--prompt")
    parser.add_argument("--out")
    parser.add_argument("--size")
    parser.add_argument("--background")
    parser.add_argument("--model")
    parser.add_argument("--quality")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--image", action="append", default=[])
    parser.add_argument("--reference", action="append", default=[])
    args, _unknown = parser.parse_known_args(argv)

    mode = "edit" if str(args.mode).strip().lower() == "edit" else "generate"

    prompt = args.prompt or ""
    if args.prompt_file:
        try:
            prompt = Path(args.prompt_file).read_text(encoding="utf-8")
        except OSError as error:
            return emit({"ok": False, "error": f"cannot read prompt file: {error}"}, 1)
    prompt = prompt.strip()
    if not prompt:
        return emit({"ok": False, "error": "empty prompt"}, 1)

    if not args.out:
        return emit({"ok": False, "error": "--out is required"}, 1)
    out = Path(args.out).expanduser()
    if not out.is_absolute():
        out = Path.cwd() / out
    folder = out.parent
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        return emit({"ok": False, "error": f"cannot create output folder: {error}"}, 1)

    references = [Path(item).expanduser() for item in (args.image + args.reference)]
    references = [item if item.is_absolute() else Path.cwd() / item for item in references]
    missing = [str(item) for item in references if not item.is_file()]
    if missing:
        return emit({"ok": False, "error": "reference images not found: " + ", ".join(missing)}, 1)
    if mode == "edit" and not references:
        return emit({"ok": False, "error": "edit mode needs at least one --image reference"}, 1)

    magpie = find_magpie()
    if not magpie:
        return emit({"ok": False, "error": "magpie executable not found (set OIL_MAGPIE_BIN)"}, 1)

    size = normalize_size(args.size)
    command = [magpie, "tool", "generate_image", "--prompt", prompt]
    if size:
        command += ["--size", size]
    if args.model:
        command += ["--model", args.model.strip()]
    if args.background:
        command += ["--background", args.background]
    if args.quality:
        command += ["--quality", args.quality]
    for reference in references:
        command += ["--reference_images", str(reference)]
    # magpie never overwrites an existing file, so aim at the folder and move the new file.
    command += ["-o", str(folder)]

    before = snapshot(folder)
    started = time.time()
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=int(os.environ.get("OIL_IMAGE_GEN_TIMEOUT", DEFAULT_TIMEOUT)),
        )
    except subprocess.TimeoutExpired:
        return emit({"ok": False, "error": "magpie image generation timed out"}, 1)
    except OSError as error:
        return emit({"ok": False, "error": f"cannot run magpie: {error}"}, 1)

    stdout = completed.stdout or ""
    stderr = completed.stderr or ""
    after = snapshot(folder)
    produced = [path for path in after if path not in before]
    if not produced:
        produced = [path for path in after if before.get(path) != after[path]]
    if completed.returncode != 0 and not produced:
        return emit(
            {
                "ok": False,
                "error": f"magpie exited with {completed.returncode}",
                "stderr": stderr[-2000:],
                "stdout": stdout[-2000:],
            },
            1,
        )
    if not produced:
        return emit(
            {
                "ok": False,
                "error": "magpie produced no image file",
                "stderr": stderr[-2000:],
                "stdout": stdout[-2000:],
            },
            1,
        )

    newest = max(produced, key=lambda path: after[path])
    if newest.resolve() != out.resolve():
        if out.exists():
            out.unlink()
        shutil.move(str(newest), str(out))
    if not out.is_file():
        return emit({"ok": False, "error": "output file missing after generation"}, 1)

    return emit(
        {
            "ok": True,
            "files": [str(out)],
            "saved": str(out),
            "source": "magpie",
            "mode": mode,
            "model": args.model or None,
            "size": size,
            "background": args.background or None,
            "references": [str(item) for item in references],
            "bytes": out.stat().st_size,
            "took_ms": int((time.time() - started) * 1000),
            "log": stdout[-1000:] or None,
        },
        0,
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
