"""Repack CTFKit's unsigned device IPA for importers that scan local ZIP headers."""

import argparse
import hashlib
import plistlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo


APP = "Payload/CTFKit.app/"
PLIST = APP + "Info.plist"
NAME = "CTFKit-iOS-unsigned-compat"


def package(source, output):
    """Keep bundle contents and permissions intact. Never sign or replace the input."""
    ipa = output / (NAME + ".ipa")
    wrapper = output / (NAME + ".zip")
    if source.resolve() in (ipa.resolve(), wrapper.resolve()):
        raise ValueError("输出文件与输入文件重名")
    with ZipFile(source) as original:
        names = original.namelist()
        order = ["Payload/", APP, PLIST, APP + "CTFKit"]
        if not set(order).issubset(names) or len(names) != len(set(names)) or any(
            (n != "Payload/" and not n.startswith(APP)) or ".." in n.split("/") or "\\" in n
            for n in names
        ):
            raise ValueError("需要只有一个 CTFKit.app 的原始真机包")
        info = plistlib.loads(original.read(PLIST))
        mode = original.getinfo(APP + "CTFKit").external_attr >> 16
        if (info.get("CFBundlePackageType") != "APPL" or info.get("DTPlatformName") != "iphoneos"
                or info.get("CFBundleExecutable") != "CTFKit" or not (mode & 0o111)
                or any(n.startswith(APP + "_CodeSignature/") or n == APP + "embedded.mobileprovision"
                       for n in names)):
            raise ValueError("需要未签名的 iOS 真机包和可执行的 CTFKit 主程序")
        output.mkdir(parents=True, exist_ok=True)
        # Seekable output and STORE put sizes and CRC in each local header.
        # Put the app manifest first, before the much larger offline workspace.
        with ZipFile(ipa, "w", allowZip64=False) as target:
            for name in order + sorted(set(names) - set(order)):
                entry = original.getinfo(name)
                item = ZipInfo(name, entry.date_time)
                item.create_system = 3
                item.external_attr = entry.external_attr
                target.writestr(item, original.read(entry), compress_type=ZIP_STORED)

        with ZipFile(ipa) as check:
            for name in names:
                if check.getinfo(name).flag_bits & 8 or check.read(name) != original.read(name):
                    raise ValueError(f"文件头或内容校验失败 {name}")

        # iOS Files can unpack this single item without renaming a .zip to .ipa.
        with ZipFile(wrapper, "w", allowZip64=False) as archive:
            item = ZipInfo(ipa.name, original.getinfo(PLIST).date_time)
            item.external_attr = 0o100644 << 16
            archive.writestr(item, ipa.read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(wrapper) as archive:
        if archive.read(ipa.name) != ipa.read_bytes():
            raise ValueError("外层 ZIP 校验失败")
    checksums = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
                        for p in (ipa, wrapper))
    (output / "SHA256SUMS-iOS-compat.txt").write_text(checksums, encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    package(args.source, args.output)
