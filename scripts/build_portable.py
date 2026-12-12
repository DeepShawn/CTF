"""在仓库根目录构建单文件，其他参数由离线构建脚本解析。"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    script = ROOT / "offline" / "scripts" / "build_portable.py"
    args = ["--output", str(ROOT / "dist" / "CTFKit.html"), *sys.argv[1:]]
    subprocess.run([sys.executable, str(script), *args], check=True)
