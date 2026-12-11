"""读取 OpenXML 文档属性和 PDF 头部。"""

import io
import re
import xml.etree.ElementTree as ET
import zipfile

from ..registry import ToolError, field, tool
from ..util import fields, table

WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAX_XML = 5 * 1024 * 1024


def _xml(archive, name):
    try:
        record = archive.getinfo(name)
    except KeyError:
        return None
    if record.file_size > MAX_XML:
        raise ToolError("XML 部件大于 5 MB")
    try:
        return ET.fromstring(archive.read(record))
    except ET.ParseError:
        raise ToolError("无法读取 XML 部件 " + name) from None


def openxml(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        props = _xml(archive, "docProps/core.xml")
        overview = [["容器", "OpenXML / ZIP"], ["条目数", len(archive.infolist())]]
        if props is not None:
            overview.extend([item.tag.rsplit("}", 1)[-1], item.text or ""] for item in props)
        doc = _xml(archive, "word/document.xml")
        hidden = []
        if doc is not None:
            for paragraph, node in enumerate(doc.iter(WORD + "p"), 1):
                properties = node.find(WORD + "pPr/" + WORD + "rPr/" + WORD + "vanish")
                for run in node.iter(WORD + "r"):
                    marking = run.find(WORD + "rPr/" + WORD + "vanish")
                    if marking is None:
                        marking = properties
                    if marking is not None and marking.attrib.get(WORD + "val", "1").lower() not in ("0", "false", "off"):
                        text = "".join(value.text or "" for value in run.iter(WORD + "t"))
                        if text:
                            hidden.append([paragraph, text])
        embedded = [[info.filename, info.file_size] for info in archive.infolist() if "/embeddings/" in info.filename]
        return [fields(overview), table(["段落", "带隐藏标记的文本"], hidden),
                table(["嵌入对象路径", "字节数"], embedded)]


def pdf_info(data):
    header = re.search(rb"%PDF-(\d\.\d)", data[:1024])
    if header is None:
        raise ToolError("前 1024 字节内没有 PDF 版本头")
    info = [["PDF 版本", header[1].decode()], ["文件字节数", len(data)],
            ["可见附加文件标记", len(re.findall(rb"/Type\s*/EmbeddedFile\b", data))],
            ["可见可选内容组标记", len(re.findall(rb"/Type\s*/OCG\b", data))]]
    for key in (b"Title", b"Author", b"Subject", b"Creator", b"Producer"):
        pattern = rb"/" + key + rb"\s*\(((?:\\.|[^()\\]){0,1024})\)"
        value = re.search(pattern, data)
        if value:
            info.append([key.decode(), value[1].decode("latin-1")])
    return fields(info)


@tool(
    "forensics.documents", "文档属性检查", "forensics", "1.4.4",
    summary="读取 Office OpenXML 属性、Word 隐藏标志、嵌入对象与 PDF 头部",
    flowchart=["读取容器签名", "定位属性与结构数据", "检查隐藏或嵌入标记", "按结构列出结果"],
    principle="""DOCX、XLSX 和 PPTX 使用 ZIP 容器。公共属性通常位于 docProps/core.xml。Word 中的直接隐藏标志位于段落或文本运行的属性。

    PDF 报告版本与文件内直接可读的属性和对象标记。压缩对象流中的属性需要完整 PDF 解析器。""",
    inputs=[field("file", "file", "Office 或 PDF 文档")],
    live=False,
)
def document_tool(file=b""):
    if file.startswith(b"PK"):
        try:
            return openxml(file)
        except zipfile.BadZipFile:
            raise ToolError("无法读取 Office 的 ZIP 容器") from None
    return pdf_info(file)
