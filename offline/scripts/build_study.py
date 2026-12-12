"""为应用构建学习内容、代码库和参考指南 JSON。"""

import argparse
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def write_study(output, archives=None):
    sys.path[:0] = [str(ROOT), str(ROOT / "core")]
    from content.study import build_study
    from ctfkit.registry import manifest

    available = {tool["id"] for tool in manifest()["tools"]}
    if archives is not None:
        # Web release archives and the embedded ZIP use the same QR demonstrations.
        available.update({"stego.qr", "stego.video"})
    data = build_study(available)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    if archives is not None:
        archives.mkdir(parents=True, exist_ok=True)
        for key, name in (("scriptArchive", "CTFKit-snippets.zip"), ("guideArchive", "CTFKit-Kali-samples.zip")):
            (archives / name).write_bytes(base64.b64decode(data[key], validate=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archives", type=Path, help="另存可以独立使用的代码库和手册样本 ZIP")
    args = parser.parse_args()
    write_study(args.output, args.archives)
