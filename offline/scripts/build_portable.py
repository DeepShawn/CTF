"""把 Web 工具、学习资料和 Python 运行时打包为一个离线 HTML。"""

import argparse
import base64
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from urllib.request import urlopen

from portable_sources import ROOT, make_package

PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/"
RUNTIME = {
    "pyodide.js": "d4e1e0f06c29162eadf0c3f323c746884242b257d1faa94760442a4ac929e9a1",
    "pyodide.asm.mjs": "22514b8be6980e28a02c8b1d6387ce8dfe666fc4edf8d547cff5dce29ff4d972",
    "pyodide.asm.wasm": "e14d49ceca9b4a0e274ea918f3a898de2d3880b6e5573a6cfe1a2267ecc70329",
    "python_stdlib.zip": "2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28",
    "pyodide-lock.json": "5dc2fc119108bc148c7457dc86e7675b5c87e1cafd420b9c34c1eaef7b36c010",
}
LICENSES = {
    "Pyodide": ("https://raw.githubusercontent.com/pyodide/pyodide/314.0.8/LICENSE",
               "1f256ecad192880510e84ad60474eab7589218784b9a50bc7ceee34c2b91f1d5"),
    "CPython": ("https://raw.githubusercontent.com/python/cpython/v3.14.0/LICENSE",
               "b0e25a78cffb43f4d92de8b61ccfa1f1f98ecbc22330b54b5251e7b6ba010231"),
}
CSP = (
    "default-src 'none'; script-src 'unsafe-inline' 'wasm-unsafe-eval' blob:; "
    "worker-src blob:; style-src 'unsafe-inline'; img-src data: blob:; media-src data: blob:; "
    "connect-src 'self'; form-action 'none'; object-src 'none'; base-uri 'none'"
)


def fetch_asset(directory, name, url, checksum):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    if path.is_file():
        data = path.read_bytes()
    else:
        with urlopen(url, timeout=90) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError(f"{name} 的 SHA-256 与构建清单不一致")
    if not path.is_file():
        path.write_bytes(data)
    return data


def script_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def js_bundle(directory, entry, esbuild):
    cmd = [esbuild] if esbuild else [shutil.which("npx") or "npx", "--yes", "esbuild@0.25.12"]
    return subprocess.check_output([*cmd, entry, "--bundle", "--format=iife", "--charset=utf8",
                                    "--legal-comments=inline"], cwd=directory, text=True, encoding="utf-8")


def package_archive(stage):
    package = make_package(stage)
    metadata = subprocess.check_output(
        [sys.executable, "-c", "import json; from ctfkit.registry import manifest; print(json.dumps(manifest(), ensure_ascii=False))"],
        cwd=stage, text=True, encoding="utf-8",
    )
    archive = stage / "ctfkit.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(package.rglob("*.py")):
            record = zipfile.ZipInfo(path.relative_to(stage).as_posix())
            bundle.writestr(record, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    return json.loads(metadata), archive.read_bytes()


def build(output, directory, esbuild=None):
    runtime = {name: fetch_asset(directory, name, PYODIDE + name, sha) for name, sha in RUNTIME.items()}
    licenses = {name: fetch_asset(directory, name + ".txt", url, sha).decode()
                for name, (url, sha) in LICENSES.items()}
    licenses["CTFKit"] = (ROOT / "LICENSE").read_text(encoding="utf-8")
    vendor = ROOT / "vendor" / "TesseraUI"
    licenses["TesseraUI"] = (vendor / "LICENSE").read_text(encoding="utf-8")
    licenses["二维码组件"] = (ROOT / "apps" / "web" / "vendor" / "QR-LICENSES.txt").read_text(encoding="utf-8")
    licenses["CodeMirror"] = (ROOT / "apps/web/vendor/CodeMirror-LICENSES.txt").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="ctfkit-portable-") as temp:
        stage = Path(temp)
        manifest, archive = package_archive(stage)
        web = stage / "web"
        shutil.copytree(ROOT / "apps" / "web", web)
        shutil.copytree(vendor / "platforms" / "web" / "dist", web / "tessera")
        bootstrap = runtime.pop("pyodide.js").decode()
        worker = bootstrap.split("//# sourceMappingURL=", 1)[0] + "\n" + js_bundle(web, "portable-worker.js", esbuild)
        runtime["ctfkit.zip"] = archive
        data = {"manifest": manifest, "worker": worker, "licenses": licenses,
                "session": (web / "python-session.py").read_text(encoding="utf-8"),
                "runner": (ROOT / "env" / "runner.py").read_text(encoding="utf-8"),
                "assets": {name: base64.b64encode(blob).decode("ascii") for name, blob in runtime.items()}}
        sys.path.insert(0, str(ROOT))
        from content.study import build_study
        data["study"] = build_study({item["id"] for item in manifest["tools"]} | {"stego.qr", "stego.video"})
        styles = ("tessera/tessera.css", "app.css", "python.css", "courses.css", "mobile.css")
        css = "\n".join((web / name).read_text(encoding="utf-8") for name in styles)
        html = (web / "index.html").read_text(encoding="utf-8")
        html = re.sub(r"^<link [^\n]+>\n", "", html, flags=re.M)
        html = html.replace("</head>", f'<meta http-equiv="Content-Security-Policy" content="{CSP}"><style>{css}</style></head>')
        script = re.sub(r"</script", r"<\\/script", js_bundle(web, "app.js", esbuild), flags=re.I)
        scripts = f'<script>globalThis.CTFKIT_INLINE={script_text(data)}</script>\n<script>{script}</script>'
        html = html.replace('<script type="module" src="app.js"></script>', scripts)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(html, encoding="utf-8")
        return len(manifest["tools"]) + 3, len(data["study"]["scripts"]), len(data["study"]["guides"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "CTFKit.html")
    parser.add_argument("--runtime-dir", type=Path, default=ROOT / "dist" / ".portable-runtime")
    parser.add_argument("--esbuild", help="可选的 esbuild 可执行文件路径")
    args = parser.parse_args()
    tools, scripts, guides = build(args.output.resolve(), args.runtime_dir.resolve(), args.esbuild)
    print(f"已生成 {args.output}（{tools} 个工具，{scripts} 段代码，{guides} 项 Kali 指南）")
