"""从仓库根目录构建当前网页，输出仍放在 dist/site。"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "offline" / "scripts"))
    from build_web import build_site

    build_site(ROOT / "dist" / "site")
