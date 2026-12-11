"""为应用构建学习内容、代码库和参考指南 JSON。"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def write_study(output):
    sys.path[:0] = [str(ROOT), str(ROOT / "core")]
    from content.study import build_study
    from ctfkit.registry import manifest

    data = build_study({tool["id"] for tool in manifest()["tools"]})
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    write_study(parser.parse_args().output)
