"""Export the same Web source profile used to build the portable HTML."""

import argparse
import shutil
from pathlib import Path

from portable_sources import ROOT, make_package


def export_source(output):
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError("源码输出目录必须为空")
    for name in ("apps/web", "content", "examples", "env/setup", "vendor/TesseraUI/platforms/web/dist"):
        shutil.copytree(ROOT / name, output / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in ("LICENSE", ".gitignore", "docs/portable.md", "env/runner.py", "core/pyproject.toml",
                 "vendor/TesseraUI/LICENSE", "scripts/build_portable.py", "scripts/build_web.py",
                 "scripts/build_release_source.py", "scripts/portable_sources.py", "scripts/portable_profile.py"):
        destination = output / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)
    shutil.copyfile(ROOT / "docs/portable.md", output / "README.md")
    (output / "core/README.md").write_text(
        "# CTFKit Python 工具\n\n"
        "运行 `python3 -m pip install ./core` 安装本工具库。\n"
        "用 `ctfkit list` 浏览，或运行 `ctfkit run encoding.base64 SGVsbG8=`。\n",
        encoding="utf-8",
    )
    make_package(output / "core")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    export_source(parser.parse_args().output.resolve())
