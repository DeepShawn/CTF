"""Stage the verified offline HTML and installable site for GitHub Pages."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from portable_sources import ROOT


def prepare_site(html, output, version):
    output.mkdir(parents=True, exist_ok=True)
    html_bytes = html.read_bytes()
    source = html_bytes.decode("utf-8")
    release = f"https://github.com/DeepShawn/CTF/releases/tag/v{version}"
    source = source.replace("default-src 'none';", "default-src 'none'; manifest-src 'self';", 1)
    source = source.replace("worker-src blob:;", "worker-src blob: 'self';", 1)
    source = source.replace("img-src data: blob:;", "img-src data: blob: 'self';", 1)
    source = source.replace("</head>", """<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icons/ctfkit-180.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="CTFKit">
<meta name="theme-color" content="#f0f5ed">
<script>
  if (navigator.standalone) document.documentElement.dataset.appleHome = '';
  if ('serviceWorker' in navigator && location.protocol === 'https:') {
    navigator.serviceWorker.register('sw.js').catch(() => {});
  }
</script>
</head>""", 1)
    footer = '    <footer class="foot ts-container">\n'
    if source.count(footer) != 1:
        raise ValueError("找不到工具包页脚")
    links = ('      <a class="ts-link" href="CTFKit.html" download="CTFKit.html">下载离线 HTML</a>\n'
             f'      <a class="ts-link" href="{release}">多端工具包 v{version}</a>\n')
    (output / "index.html").write_text(source.replace(footer, footer + links, 1), encoding="utf-8")
    (output / "CTFKit.html").write_bytes(html_bytes)
    (output / ".nojekyll").touch()
    shutil.copytree(ROOT / "apps/web/icons", output / "icons", dirs_exist_ok=True)
    manifest = {"id": "./", "name": "CTFKit 离线工具包", "short_name": "CTFKit", "lang": "zh-CN",
                "start_url": "./", "scope": "./", "display": "standalone", "theme_color": "#f0f5ed",
                "background_color": "#f0f5ed", "icons": [
                    {"src": f"icons/ctfkit-{size}.png", "sizes": f"{size}x{size}", "type": "image/png"}
                    for size in (192, 512)]}
    (output / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    revision = hashlib.sha256(html_bytes).hexdigest()[:12]
    worker = (ROOT / "scripts/pages-worker.js").read_text(encoding="utf-8").replace("__VERSION__", revision)
    (output / "sw.js").write_text(worker, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    prepare_site(args.html, args.output, args.version)
