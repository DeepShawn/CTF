"""构建 Web 版：把页面、TesseraUI、ctfkit 源码与工具描述文件放进 dist/site，可直接部署到 GitHub Pages。

用法（在仓库根目录）：
    python3 scripts/build_web.py
    python3 -m http.server -d dist/site 8000
"""

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from build_portable import package_archive

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dist", "site")
TESSERA = os.path.join(ROOT, "vendor", "TesseraUI", "platforms", "web", "dist")


def build_site(output=OUT):
    sys.path.insert(0, ROOT)
    from content.study import build_study

    if not os.path.isfile(os.path.join(TESSERA, "tessera.css")):
        sys.exit("找不到已打包的 TesseraUI，请检查 vendor 目录是否完整")
    shutil.rmtree(output, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "apps", "web"), output)
    shutil.copytree(TESSERA, os.path.join(output, "tessera"))
    shutil.copy(os.path.join(ROOT, "LICENSE"), os.path.join(output, "LICENSE.txt"))
    shutil.copy(os.path.join(ROOT, "vendor", "TesseraUI", "LICENSE"), os.path.join(output, "tessera", "LICENSE.txt"))

    # ctfkit 源码打成 zip，由 worker.js 解压到 Pyodide 的文件系统中
    os.makedirs(os.path.join(output, "py"))
    with tempfile.TemporaryDirectory(prefix="ctfkit-web-") as temp:
        metadata, archive = package_archive(Path(temp))
    Path(output, "py", "ctfkit.zip").write_bytes(archive)
    version = metadata["version"]
    with open(os.path.join(output, "manifest.json"), "w", encoding="utf-8") as fp:
        json.dump(metadata, fp, ensure_ascii=False)
    with open(os.path.join(output, "study.json"), "w", encoding="utf-8") as fp:
        json.dump(build_study({tool["id"] for tool in metadata["tools"]} | {"stego.qr", "stego.video"}), fp, ensure_ascii=False)

    sw = os.path.join(output, "sw.js")
    with open(sw, encoding="utf-8") as fp:
        text = fp.read().replace("__VERSION__", version + "-" + os.environ.get("GITHUB_SHA", "local")[:7])
    with open(sw, "w", encoding="utf-8") as fp:
        fp.write(text)
    open(os.path.join(output, ".nojekyll"), "w").close()
    n = len(metadata["tools"]) + 2
    print("已生成 %s（ctfkit %s，%d 个工具）" % (os.path.relpath(output, ROOT), version, n))


if __name__ == "__main__":
    build_site()
