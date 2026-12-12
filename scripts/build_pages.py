"""Stage the verified offline HTML and installable site for GitHub Pages."""

import argparse
import ast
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
    metadata = (ROOT / "core/ctfkit/__init__.py").read_text(encoding="utf-8")
    mobile = ast.literal_eval(metadata.split("__version__ =", 1)[1].splitlines()[0].strip())
    mobile_url = f"https://github.com/DeepShawn/CTF/releases/tag/v{mobile}"
    apk = f"https://github.com/DeepShawn/CTF/releases/download/v{mobile}/CTFKit-Android.apk"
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
    window.addEventListener('DOMContentLoaded', async () => {
      const hint = document.getElementById('offline-ready');
      try {
        const registration = await navigator.serviceWorker.register('sw.js');
        const loading = registration.installing || registration.waiting;
        if (loading) {
          await new Promise((resolve, reject) => {
            const check = () => {
              if (loading.state === 'activated') resolve();
              if (loading.state === 'redundant') reject();
            };
            loading.addEventListener('statechange', check);
            check();
          });
        }
        await navigator.serviceWorker.ready;
        hint.textContent = '离线缓存已就绪。赛前请断网重开一次，确认能运行示例。';
      } catch {
        hint.textContent = '离线缓存未完成，请联网刷新或下载离线 HTML。';
      }
    });
  }
</script>
</head>""", 1)
    footer = '    <footer class="foot ts-container">\n'
    if source.count(footer) != 1:
        raise ValueError("找不到工具包页脚")
    slot = '<div id="mobile-install" hidden></div>'
    if source.count(slot) != 1:
        raise ValueError("找不到手机安装入口")
    source = source.replace(slot, f'''<div id="mobile-install">
      <a href="{apk}">下载 Android 安装包</a>
      <a href="{mobile_url}">iOS 安装说明与未签名 IPA</a>
      <p>iPhone 可用 Safari 打开本站，点「分享」→「添加到主屏幕」。首次从主屏幕联网打开，等缓存完成后即可断网。</p>
      <p role="status" id="offline-ready">正在准备离线缓存，请保持联网。</p>
    </div>''', 1)
    links = ('      <a class="ts-link" href="CTFKit.html" download="CTFKit.html">下载离线 HTML</a>\n'
             f'      <a class="ts-link" href="{apk}">Android 安装包</a>\n'
             f'      <a class="ts-link" href="{mobile_url}">iOS 安装说明</a>\n'
             f'      <a class="ts-link" href="{release}">Windows 与 Linux v{version}</a>\n')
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
    revision = hashlib.sha256((output / "index.html").read_bytes()).hexdigest()[:12]
    worker = (ROOT / "scripts/pages-worker.js").read_text(encoding="utf-8").replace("__VERSION__", revision)
    (output / "sw.js").write_text(worker, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    prepare_site(args.html, args.output, args.version)
