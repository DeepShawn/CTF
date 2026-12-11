"""极简图片库：纯 Python 读写 PNG、读取 BMP 与 GIF。

隐写工具需要逐个读取像素。Pillow 在 iOS 上没有现成的包，所以这里用标准库（zlib、struct）自己实现，
只覆盖隐写题中常见的情况：PNG（全部颜色类型、1～16 位、含隔行扫描）、BMP（24 / 32 位、8 位调色板）、
GIF（全部帧）。JPEG 解码过于复杂，不在此实现（JPEG 隐写多用 steghide 等工具，见 Docker 环境）。

像素统一表示为 RGBA 四元组的扁平列表：pixels[y * width + x] = (r, g, b, a)。
"""

import struct
import zlib

from .registry import ToolError

PNG_SIG = b"\x89PNG\r\n\x1a\n"
MAX_PIXELS = 25_000_000


class Image:
    def __init__(self, width, height, pixels, fmt="PNG", info=None):
        self.width, self.height, self.pixels, self.format = width, height, pixels, fmt
        self.info = info or {}
        self.frames = [self]

    def channel(self, c):
        return [p[c] for p in self.pixels]


# ================================================================ PNG

def png_chunks(data):
    """逐个列出 PNG 数据块：(偏移, 类型, 数据, 记录的 CRC, 实际 CRC)。"""
    if not data.startswith(PNG_SIG):
        raise ToolError("不是 PNG 文件（文件头应为 89 50 4E 47 0D 0A 1A 0A）")
    i, out = 8, []
    while i + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[i:i + 8])
        body = data[i + 8:i + 8 + length]
        crc_raw = data[i + 8 + length:i + 12 + length]
        crc = struct.unpack(">I", crc_raw)[0] if len(crc_raw) == 4 else None
        out.append((i, ctype.decode("latin-1"), body, crc, zlib.crc32(ctype + body) & 0xFFFFFFFF))
        i += 12 + length
        if ctype == b"IEND":
            break
    return out, i


def _unfilter(raw, height, bpp, row_bytes):
    if len(raw) < height * (row_bytes + 1):
        raise ToolError("图像数据不完整：可能宽高被改过，试试“PNG 结构”工具中的宽高修复")
    out = bytearray()
    prev = bytearray(row_bytes)
    pos = 0
    for _ in range(height):
        ft = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + row_bytes])
        pos += 1 + row_bytes
        if ft == 1:
            for i in range(bpp, row_bytes):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ft == 2:
            for i in range(row_bytes):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ft == 3:
            for i in range(row_bytes):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ft == 4:
            for i in range(row_bytes):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        elif ft != 0:
            raise ToolError("PNG 过滤类型 %d 无效：数据可能损坏" % ft)
        out += line
        prev = line
    return bytes(out), pos


def _samples(row, depth, count):
    if depth == 8:
        return list(row[:count])
    if depth == 16:
        return struct.unpack(">%dH" % count, row[:2 * count])
    per = 8 // depth
    mask = (1 << depth) - 1
    out = []
    for i in range(count):
        b = row[i // per]
        shift = 8 - depth * (i % per + 1)
        out.append((b >> shift) & mask)
    return out


CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
PNG_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
ADAM7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))


def decode_png(data):
    chunks, _ = png_chunks(data)
    ihdr = next((c for c in chunks if c[1] == "IHDR"), None)
    if not ihdr or len(ihdr[2]) != 13:
        raise ToolError("PNG 缺少有效的 13 字节 IHDR 块")
    w, h, depth, ctype, compression, filter_method, interlace = struct.unpack(">IIBBBBB", ihdr[2])
    if depth not in PNG_DEPTHS.get(ctype, ()):
        raise ToolError("PNG 颜色类型 %d 与位深 %d 不能组合" % (ctype, depth))
    if compression or filter_method or interlace not in (0, 1):
        raise ToolError("PNG 的压缩、过滤或隔行扫描方法无效")
    if not 0 < w * h <= MAX_PIXELS:
        raise ToolError("PNG 图片尺寸无效或太大（%d × %d）" % (w, h))
    palette = next((c[2] for c in chunks if c[1] == "PLTE"), b"")
    trns = next((c[2] for c in chunks if c[1] == "tRNS"), b"")
    if ctype == 3 and (not 0 < len(palette) <= 3 * (1 << depth) or len(palette) % 3 or len(trns) > len(palette) // 3):
        raise ToolError("PNG 调色板或透明度表长度无效")
    transparent = None
    if trns and ctype in (0, 2):
        count = CHANNELS[ctype]
        if len(trns) != 2 * count:
            raise ToolError("PNG tRNS 透明色长度无效")
        transparent = struct.unpack(">%dH" % count, trns)
    try:
        raw = zlib.decompress(b"".join(c[2] for c in chunks if c[1] == "IDAT"))
    except zlib.error as e:
        raise ToolError("IDAT 数据解压失败：%s" % e)
    nch = CHANNELS[ctype]
    bpp = max(1, nch * depth // 8)
    scale = 255 // ((1 << depth) - 1) if depth < 8 else 1

    def to_rgba(vals):
        alpha = 0 if transparent is not None and tuple(vals) == transparent else 255
        if depth == 16:
            vals = [v >> 8 for v in vals]
        if ctype == 0:
            v = vals[0] * scale
            return (v, v, v, alpha)
        if ctype == 2:
            return (vals[0], vals[1], vals[2], alpha)
        if ctype == 3:
            i = vals[0]
            if 3 * i + 3 > len(palette):
                raise ToolError("PNG 像素的调色板索引超出范围")
            r, g, b = palette[3 * i:3 * i + 3]
            a = trns[i] if i < len(trns) else 255
            return (r, g, b, a)
        if ctype == 4:
            return (vals[0], vals[0], vals[0], vals[1])
        return tuple(vals[:4])

    def decode_pass(raw, pw, ph):
        row_bytes = (pw * nch * depth + 7) // 8
        flat, used = _unfilter(raw, ph, bpp, row_bytes)
        rows = []
        for y in range(ph):
            s = _samples(flat[y * row_bytes:(y + 1) * row_bytes], depth, pw * nch)
            rows.append([to_rgba(s[x * nch:(x + 1) * nch]) for x in range(pw)])
        return rows, used

    info = {"位深": depth, "颜色类型": ctype, "隔行扫描": "Adam7" if interlace else "无"}
    if not interlace:
        rows, used = decode_pass(raw, w, h)
        pixels = [p for row in rows for p in row]
    else:
        pixels = [(0, 0, 0, 0)] * (w * h)
        pos = 0
        for x0, y0, dx, dy in ADAM7:
            pw, ph = (w - x0 + dx - 1) // dx, (h - y0 + dy - 1) // dy
            if pw == 0 or ph == 0:
                continue
            rows, used = decode_pass(raw[pos:], pw, ph)
            pos += used
            for j, row in enumerate(rows):
                for i, p in enumerate(row):
                    pixels[(y0 + j * dy) * w + x0 + i * dx] = p
        used = pos
    if len(raw) > used:
        info["IDAT 解压后多余的字节"] = len(raw) - used
    return Image(w, h, pixels, "PNG", info)


def encode_png(width, height, pixels, mode="RGBA"):
    """编码 PNG。mode 为 RGBA、RGB 或 L（灰度，像素取 r）。"""
    if width < 1 or height < 1 or width * height != len(pixels):
        raise ToolError("PNG 宽度和高度必须为正数，且乘积应等于像素数")
    nch = {"RGBA": 4, "RGB": 3, "L": 1}[mode]
    ctype = {"RGBA": 6, "RGB": 2, "L": 0}[mode]
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        row = pixels[y * width:(y + 1) * width]
        if nch == 1:
            raw += bytes(p[0] if isinstance(p, tuple) else p for p in row)
        else:
            for p in row:
                raw += bytes(p[:nch]) if len(p) >= nch else bytes(p) + b"\xff"
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (PNG_SIG + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, ctype, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


# ================================================================ BMP

def decode_bmp(data):
    if data[:2] != b"BM":
        raise ToolError("不是 BMP 文件")
    if len(data) < 54:
        raise ToolError("BMP 文件头不完整")
    off = struct.unpack("<I", data[10:14])[0]
    hsize = struct.unpack("<I", data[14:18])[0]
    if not 40 <= hsize <= off - 14:
        raise ToolError("BMP 不支持该 DIB 文件头或头部不完整")
    w, h = struct.unpack("<ii", data[18:26])
    bpp = struct.unpack("<H", data[28:30])[0]
    comp = struct.unpack("<I", data[30:34])[0]
    if bpp not in (1, 4, 8, 24, 32) or (comp != 0 and (comp, bpp) != (3, 32)):
        raise ToolError("不支持该 BMP 位深（%d）或压缩类型（%d）" % (bpp, comp))
    top_down = h < 0
    h = abs(h)
    if w <= 0 or not 0 < w * h <= MAX_PIXELS:
        raise ToolError("BMP 图片尺寸无效或太大（%d × %d）" % (w, h))
    masks = None
    if comp == 3:
        if off < 66 or len(data) < 66 or (hsize >= 56 and len(data) < 70):
            raise ToolError("BMP 缺少位字段颜色掩码")
        rgb = struct.unpack_from("<III", data, 54)
        alpha = struct.unpack_from("<I", data, 66)[0] if hsize >= 56 else 0
        masks = _bmp_masks(rgb, alpha)
    palette = []
    if bpp <= 8:
        pal = data[14 + hsize:off]
        palette = [(pal[i + 2], pal[i + 1], pal[i], 255) for i in range(0, len(pal) - 3, 4)]
    row_bytes = (w * bpp + 31) // 32 * 4
    if off + row_bytes * h > len(data):
        raise ToolError("BMP 像素数据不完整")
    pixels = [None] * (w * h)
    for y in range(h):
        row = data[off + y * row_bytes:off + (y + 1) * row_bytes]
        yy = y if top_down else h - 1 - y
        for x in range(w):
            if bpp == 24:
                b, g, r = row[3 * x:3 * x + 3]
                p = (r, g, b, 255)
            elif bpp == 32 and masks is not None:
                value = struct.unpack_from("<I", row, 4 * x)[0]
                p = tuple((((value & mask) >> shift) * 255 + high // 2) // high if mask else 255
                          for mask, shift, high in masks)
            elif bpp == 32:
                b, g, r, _ = row[4 * x:4 * x + 4]
                p = (r, g, b, 255)
            else:
                per = 8 // bpp
                v = (row[x // per] >> (8 - bpp * (x % per + 1))) & ((1 << bpp) - 1)
                if v >= len(palette):
                    raise ToolError("BMP 像素的调色板索引超出范围")
                p = palette[v]
            pixels[yy * w + x] = p
    return Image(w, h, pixels, "BMP", {"位深": bpp, "像素数据偏移": off})


def _bmp_masks(rgb, alpha):
    masks, used = [], 0
    if not all(rgb):
        raise ToolError("BMP 的 RGB 掩码不能为空")
    for mask in (*rgb, alpha):
        shift = (mask & -mask).bit_length() - 1 if mask else 0
        high = mask >> shift
        if mask & used or high & (high + 1):
            raise ToolError("BMP 颜色掩码必须连续且互不重叠")
        used |= mask
        masks.append((mask, shift, high))
    return masks


# ================================================================ GIF

def _lzw_decode(data, min_size, expected):
    if not 2 <= min_size <= 8:
        raise ToolError("GIF LZW 初始码宽必须是 2～8 位")
    clear, end = 1 << min_size, (1 << min_size) + 1
    size = min_size + 1
    table = [bytes([i]) for i in range(clear)] + [b"", b""]
    out = bytearray()
    prev = None
    bit_pos, n = 0, len(data) * 8
    while bit_pos + size <= n:
        code = 0
        for i in range(size):                                    # 按位读取（低位在前）
            byte = data[(bit_pos + i) >> 3]
            code |= ((byte >> ((bit_pos + i) & 7)) & 1) << i
        bit_pos += size
        if code == clear:
            size = min_size + 1
            table = table[:clear + 2]
            prev = None
            continue
        if code == end:
            if len(out) != expected:
                raise ToolError("GIF LZW 解出的像素数与帧尺寸不符")
            return bytes(out)
        if code < len(table):
            entry = table[code]
        elif code == len(table) and prev is not None and len(table) < 4096:
            entry = prev + prev[:1]
        else:
            raise ToolError("GIF LZW 字典索引无效")
        if prev is not None and len(table) < 4096:
            table.append(prev + entry[:1])
        out += entry
        if len(out) > expected:
            raise ToolError("GIF LZW 解出的像素数超过帧尺寸")
        prev = entry
        if len(table) == (1 << size) and size < 12:
            size += 1
    raise ToolError("GIF LZW 缺少结束码")


def _gif_subblocks(data, pos):
    blocks = bytearray()
    while pos < len(data):
        count = data[pos]
        pos += 1
        if count == 0:
            return blocks, pos
        if pos + count > len(data):
            break
        blocks += data[pos:pos + count]
        pos += count
    raise ToolError("GIF 数据子块不完整")


def _gif_palette(data, pos, flags):
    end = pos + 3 * (2 << (flags & 7))
    if end > len(data):
        raise ToolError("GIF 颜色表不完整")
    return [tuple(data[i:i + 3]) for i in range(pos, end, 3)], end


def decode_gif(data):
    if len(data) < 13 or data[:6] not in (b"GIF87a", b"GIF89a"):
        raise ToolError("不是完整的 GIF 文件头")
    w, h, flags, bg = struct.unpack("<HHBB", data[6:12])
    if not 0 < w * h <= MAX_PIXELS:
        raise ToolError("GIF 图片尺寸无效或太大（%d × %d）" % (w, h))
    i = 13
    gct = []
    if flags & 0x80:
        gct, i = _gif_palette(data, i, flags)
    background = gct[bg] + (255,) if bg < len(gct) else (0, 0, 0, 0)
    canvas = None
    frames, delay, transp, disposal = [], 0, None, 0
    first_transparency = None
    while i < len(data):
        b = data[i]
        if b == 0x21:                                            # 扩展块
            if i + 1 >= len(data):
                raise ToolError("GIF 扩展块不完整")
            label = data[i + 1]
            blocks, i = _gif_subblocks(data, i + 2)
            if label == 0xF9:
                if len(blocks) != 4:
                    raise ToolError("GIF 图形控制扩展长度无效")
                delay = struct.unpack_from("<H", blocks, 1)[0]
                transp = blocks[3] if blocks[0] & 1 else None
                disposal = (blocks[0] >> 2) & 7
            elif label == 0x01:                                  # 图形控制扩展也可以应用于纯文本块
                delay, transp, disposal = 0, None, 0
        elif b == 0x2C:                                          # 图像
            if i + 10 > len(data):
                raise ToolError("GIF 图像描述块不完整")
            fx, fy, fw, fh, fl = struct.unpack("<HHHHB", data[i + 1:i + 10])
            i += 10
            if not fw or not fh or fx + fw > w or fy + fh > h:
                raise ToolError("GIF 帧尺寸超出逻辑画布")
            pal = gct
            if fl & 0x80:
                pal, i = _gif_palette(data, i, fl)
            if i >= len(data) or not pal or (transp is not None and transp >= len(pal)):
                raise ToolError("GIF 帧缺少图像数据或有效颜色表")
            min_size = data[i]
            blocks, i = _gif_subblocks(data, i + 1)
            idx = _lzw_decode(blocks, min_size, fw * fh)
            if canvas is None:
                first_transparency = transp
                fill = background if transp is None else pal[transp] + (0,)
                canvas = [fill] * (w * h)
            rows = list(range(fh))
            if fl & 0x40:                                        # 隔行
                rows = list(range(0, fh, 8)) + list(range(4, fh, 8)) + list(range(2, fh, 4)) + list(range(1, fh, 2))
            rendered = list(canvas)
            for k, ci in enumerate(idx):
                if ci >= len(pal):
                    raise ToolError("GIF 像素的颜色表索引超出范围")
                if ci == transp:
                    continue
                y = fy + rows[k // fw]
                x = fx + k % fw
                rendered[y * w + x] = pal[ci] + (255,)
            frame = Image(w, h, rendered, "GIF", {"停留时间（1/100 秒）": delay})
            frame.delay = delay
            frames.append(frame)
            if disposal == 2:
                transparent = first_transparency if first_transparency is not None else transp
                fill = pal[transparent] + (0,) if transparent is not None and transparent < len(pal) else background
                canvas = list(rendered)
                for y in range(fy, fy + fh):
                    start = y * w + fx
                    canvas[start:start + fw] = [fill] * fw
            elif disposal != 3:
                canvas = rendered
            delay, transp, disposal = 0, None, 0
        elif b == 0x3B:
            break
        else:
            break
    if not frames:
        raise ToolError("GIF 中没有图像帧")
    img = frames[0]
    img.frames = frames
    img.info = {"帧数": len(frames), "尺寸": "%d × %d" % (w, h)}
    return img


def open_image(data):
    if not data:
        raise ToolError("请先上传图片")
    if data.startswith(PNG_SIG):
        return decode_png(data)
    if data[:2] == b"BM":
        return decode_bmp(data)
    if data[:3] == b"GIF":
        return decode_gif(data)
    if data[:3] == b"\xff\xd8\xff":
        raise ToolError("JPG 是有损压缩，浏览器与手机端不解码 JPG 像素。请用“JPG 结构”工具检查文件，或在 Docker 环境中用 steghide、stegseek 处理")
    raise ToolError("不支持的图片格式：目前支持 PNG、BMP、GIF")


def to_png(img, mode="RGBA"):
    return encode_png(img.width, img.height, img.pixels, mode)
