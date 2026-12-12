import io
import plistlib
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from scripts.package_ios_compat import APP, NAME, PLIST, package


class Stream(io.BytesIO):
    """Force data descriptors as in ditto's streaming ZIP output."""

    def seek(self, *args):
        raise io.UnsupportedOperation()


class ImportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)
        self.source = self.out / "device.ipa"
        stream = Stream()
        with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
            archive.writestr("Payload/", b"")
            archive.writestr(APP, b"")
            main = ZipInfo(APP + "CTFKit")
            main.external_attr = 0o100755 << 16
            archive.writestr(main, b"program")
            archive.writestr(APP + "CTFKit.html", b"offline data")
            archive.writestr(PLIST, plistlib.dumps({
                "CFBundlePackageType": "APPL", "DTPlatformName": "iphoneos",
                "CFBundleExecutable": "CTFKit",
            }, fmt=plistlib.FMT_BINARY))
        self.source.write_bytes(stream.getvalue())

    def test_local_headers_are_sufficient(self):
        original = self.source.read_bytes()
        package(self.source, self.out)
        self.assertEqual(original, self.source.read_bytes())
        ipa = self.out / (NAME + ".ipa")
        with ZipFile(ipa.with_suffix(".zip")) as wrapper:
            self.assertEqual(wrapper.namelist(), [ipa.name])
            data = wrapper.read(ipa.name)
            self.assertEqual(data, ipa.read_bytes())
        with ZipFile(self.source) as src, ZipFile(ipa) as dst:
            self.assertTrue(src.getinfo(PLIST).flag_bits & 8)
            self.assertEqual(dst.getinfo(APP + "CTFKit").external_attr >> 16, 0o100755)
            # A local-header-only importer cannot consult the central directory.
            offset = 0
            names = []
            while data[offset:offset + 4] == b"PK\x03\x04":
                flags, method, crc, size, raw, length, extra = struct.unpack_from(
                    "<HH4xIIIHH", data, offset + 6)
                self.assertEqual((flags, method, size, extra), (0, 0, raw, 0))
                offset += 30
                name = data[offset:offset + length].decode()
                names.append(name)
                offset += length
                content = data[offset:offset + size]
                self.assertEqual(content, src.read(name))
                self.assertEqual(zlib.crc32(content), crc)
                offset += size
            self.assertEqual(data[offset:offset + 4], b"PK\x01\x02")
            self.assertCountEqual(names, src.namelist())
            self.assertEqual(names[2], PLIST)

    def test_reject_signatures_and_extra_apps(self):
        for name in (APP + "_CodeSignature/CodeResources", "Payload/Second.app/Info.plist"):
            with self.subTest(name=name):
                src = self.out / "other.ipa"
                src.write_bytes(self.source.read_bytes())
                with ZipFile(src, "a") as archive:
                    archive.writestr(name, b"x")
                with self.assertRaises(ValueError):
                    package(src, self.out)
