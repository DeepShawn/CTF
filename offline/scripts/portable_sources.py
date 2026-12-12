"""为可分发的离线版选择算法源码。"""

import ast
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "core" / "ctfkit"

MODULES = (
    "encoding.base", "encoding.legacy", "encoding.morse", "encoding.esolang", "encoding.jsfuck",
    "encoding.text", "encoding.magic",
    "crypto.caesar", "crypto.railfence", "crypto.substitution", "crypto.vigenere", "crypto.matrix",
    "crypto.hashes", "crypto.symmetric",
    "forensics.files", "forensics.pcap", "forensics.logs", "forensics.documents",
    "stego.image", "stego.text", "stego.audio",
    "web.inspection", "reverse.tools", "ics.tools", "misc.py2check", "misc.flagsearch", "misc.localdata",
    "crypto.enumeration", "crypto.workshop", "forensics.records", "web.defense",
    "crypto.known_plain",
    "lessons.basics", "lessons.crypto", "lessons.web", "lessons.systems", "lessons.heap", "lessons.industry",
    "portable_profile",
)

PROJECTIONS = {
    "encoding.legacy": ("BASES", "_parse_numbers", "ascii_tool", "ascii_table", "qp_tool",
                        "UU_TABLE", "XX_TABLE", "_UU_PRINCIPLE", "uu_like_encode", "uu_like_decode", "uu_tool", "xx_tool", "url_tool"),
    "crypto.hashes": ("ALGORITHMS", "digest", "digest_tool", "hmac_tool", "HEX_BY_LEN", "PREFIXES", "identify_tool"),
    "crypto.symmetric": ("xor_with", "_format_result", "text_score", "single_byte_candidates", "xor_single_tool",
                         "rc4_tool", "ALGOS", "MODES", "_padding_step", "block_tool", "padding_tool"),
    "crypto.nt": ("egcd", "invert", "_power_steps", "crt", "iroot", "SMALL_PRIMES", "is_prime", "short"),
    "crypto.ecc": ("Curve", "parse_point"),
    "crypto.rsa": ("der_read", "der_seq", "parse_key"),
    "pwn.tools": ("pack_tool", "read_elf_header", "checksec"),
}
IMPORTS = {
    "crypto.ecc": "from ..registry import TRACE_ITEMS, ToolError\nfrom ..util import parse_int\nfrom .nt import invert",
    "crypto.rsa": "import base64\nimport re\nfrom ..registry import ToolError",
}


def names(node):
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        return {node.name}
    if isinstance(node, ast.Assign):
        return {target.id for target in node.targets if isinstance(target, ast.Name)}
    return set()


def project(source, module):
    """只复制指定定义，同时保留原函数章法和源码查看。"""
    wanted = set(PROJECTIONS[module])
    found, parts = set(), []
    override = IMPORTS.get(module)
    if override:
        parts.append(override)
    lines = source.splitlines()
    for node in ast.parse(source).body:
        selected = names(node) & wanted
        is_import = isinstance(node, (ast.Import, ast.ImportFrom))
        if selected or (is_import and not override):
            start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
            parts.append("\n".join(lines[start - 1:node.end_lineno]))
            found.update(selected)
    if found != wanted:
        raise ValueError(f"{module} 的离线源码缺少 {', '.join(sorted(wanted - found))}")
    return "\n\n".join(parts) + "\n"


def make_package(root):
    target = root / "ctfkit"
    target.mkdir(parents=True, exist_ok=True)
    for filename in ("__init__.py", "__main__.py", "cli.py", "registry.py", "util.py", "imagelib.py"):
        shutil.copyfile(CORE / filename, target / filename)
    for module in dict.fromkeys((*MODULES, *PROJECTIONS, "crypto.ciphers", "pwn.tools")):
        relative = Path(*module.split(".")).with_suffix(".py")
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.parent != target:
            (destination.parent / "__init__.py").touch()
        if module == "portable_profile":
            shutil.copyfile(Path(__file__).with_name("portable_profile.py"), destination)
            continue
        source = (CORE / relative).read_text(encoding="utf-8")
        destination.write_text(project(source, module) if module in PROJECTIONS else source, encoding="utf-8")
    imports = []
    for module in (*MODULES, "pwn.tools"):
        head, sep, leaf = module.rpartition(".")
        imports.append(f"from .{head} import {leaf} as {module.replace('.', '_')}" if sep else f"from . import {leaf}")
    (target / "tools.py").write_text("\n".join(imports) + "\n", encoding="utf-8")
    return target
