#!/bin/sh
set -eu

script_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "$script_dir/../.." && pwd)
venv="${1:-$repo/.venv}"
if command -v uv >/dev/null 2>&1; then
    [ -x "$venv/bin/python" ] || uv venv --python 3.13 "$venv"
    uv pip install --python "$venv/bin/python" "$repo/core"
else
    [ -x "$venv/bin/python" ] || python3 -m venv "$venv"
    "$venv/bin/python" -m pip install "$repo/core"
fi
"$venv/bin/ctfkit" --help >/dev/null
printf '已安装 %s/bin/ctfkit\n' "$venv"
