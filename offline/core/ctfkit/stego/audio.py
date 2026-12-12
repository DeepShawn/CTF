"""读取本地音频头并分析 PCM 样本。"""

import cmath
import io
import math
import wave

from ..imagelib import encode_png
from ..registry import ToolError, field, tool
from ..util import fields, image, show_both, table

MAX_SAMPLES = 480_000
DTMF_LOW = (697, 770, 852, 941)
DTMF_HIGH = (1209, 1336, 1477, 1633)
DTMF_KEYS = ("123A", "456B", "789C", "*0#D")


def read_wav(data, channel=1, *, samples=True):
    try:
        with wave.open(io.BytesIO(data), "rb") as stream:
            channels, width, rate, frames = stream.getnchannels(), stream.getsampwidth(), stream.getframerate(), stream.getnframes()
            if not 1 <= channel <= channels:
                raise ToolError("文件有 %d 个声道，请选择有效声道" % channels)
            raw = stream.readframes(min(frames, MAX_SAMPLES)) if samples else b""
    except (EOFError, wave.Error) as error:
        raise ToolError("请输入可读取的 PCM WAV 文件") from error
    stride = channels * width
    if width == 1:
        values = [val - 128 for val in raw[channel - 1::stride]]
    else:
        values = [int.from_bytes(raw[i:i + width], "little", signed=True)
                  for i in range((channel - 1) * width, len(raw) - width + 1, stride)]
    return (channels, width, rate, frames), values


def mp3_frames(data):
    offset = 0
    if data.startswith(b"ID3") and len(data) >= 10:
        tag = data[6:10]
        if any(byte >= 128 for byte in tag):
            raise ToolError("ID3 长度字段格式有误")
        offset = 10 + sum(byte << (7 * (3 - i)) for i, byte in enumerate(tag))
        if data[3] == 4 and data[5] & 0x10:
            offset += 10
    v1_rates = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0)
    low_rates = (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0)
    versions = {3: ("MPEG-1", 1), 2: ("MPEG-2", 2), 0: ("MPEG-2.5", 4)}
    rows = []
    while offset + 4 <= len(data) and len(rows) < 256:
        a, b, c, d = data[offset:offset + 4]
        version = (b >> 3) & 3
        hz_index = (c >> 2) & 3
        if a != 255 or b & 0xE0 != 0xE0 or (b >> 1) & 3 != 1 or version not in versions or hz_index == 3:
            if rows:
                break
            offset += 1
            continue
        name, divisor = versions[version]
        sample_rate = (44100, 48000, 32000)[hz_index] // divisor
        bitrate = (v1_rates if version == 3 else low_rates)[c >> 4]
        if not bitrate:
            offset += 1
            continue
        size = (144 if version == 3 else 72) * bitrate * 1000 // sample_rate + ((c >> 1) & 1)
        if offset + size > len(data):
            break
        rows.append([offset, name, sample_rate, 1 if d >> 6 == 3 else 2, bitrate, c & 1])
        offset += size
    if not rows:
        raise ToolError("未找到完整 MPEG Audio Layer III 帧")
    return table(["偏移", "版本", "采样率 Hz", "声道", "码率 kb/s", "私有位"], rows)


def waveform(values, scale):
    width, height = 640, 192
    colors = [(249, 247, 243)] * (width * height)
    for x in range(width):
        colors[(height // 2) * width + x] = (184, 193, 186)
        start = x * len(values) // width
        end = max(start + 1, (x + 1) * len(values) // width)
        window = values[start:end]
        if window:
            top = round((1 - max(window) / scale) * (height - 1) / 2)
            bottom = round((1 - min(window) / scale) * (height - 1) / 2)
            for y in range(top, bottom + 1):
                colors[y * width + x] = (15, 107, 99)
    return image(encode_png(width, height, colors, "RGB"), caption="时间从左到右，竖轴表示采样振幅")


def spectrum(values):
    size = len(values)
    result = list(map(complex, values))
    j = 0
    for i in range(1, size):
        bit = size >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            result[i], result[j] = result[j], result[i]
    span = 2
    while span <= size:
        half = span // 2
        phase = cmath.exp(-2j * math.pi / span)
        for start in range(0, size, span):
            weight = 1
            for k in range(half):
                left, right = result[start + k], result[start + k + half] * weight
                result[start + k], result[start + k + half] = left + right, left - right
                weight *= phase
        span *= 2
    return [abs(value) for value in result[:size // 2 + 1]]


def spectrogram(values, rate):
    size, height = 256, 129
    width = min(320, max(1, (len(values) + size - 1) // size))
    window = [0.5 - 0.5 * math.cos(2 * math.pi * i / (size - 1)) for i in range(size)]
    columns = []
    for x in range(width):
        start = x * max(0, len(values) - size) // max(1, width - 1)
        frame = values[start:start + size]
        frame.extend([0] * (size - len(frame)))
        columns.append(spectrum([value * weight for value, weight in zip(frame, window)]))
    peak = max(1.0, max(max(col) for col in columns))
    pixels = []
    for y in range(height - 1, -1, -1):
        for col in columns:
            level = max(0.0, (20 * math.log10(max(col[y] / peak, 0.0001)) + 65) / 65)
            pixels.append((round(18 + 219 * level), round(26 + 166 * level), round(35 + 56 * level)))
    return image(encode_png(width, height, pixels, "RGB"), caption="时间从左到右，频率从底部 0 Hz 到顶部 %g Hz" % (rate / 2))


def goertzel(window, rate, hz):
    coeff = 2 * math.cos(2 * math.pi * hz / rate)
    prev, older = 0.0, 0.0
    for value in window:
        prev, older = value + coeff * prev - older, prev
    return prev * prev + older * older - coeff * prev * older


def dtmf(values, rate):
    step = max(1, rate // 25)
    keys, last, previous = [], "", ""
    for index in range(0, len(values) - step + 1, step):
        frame = values[index:index + step]
        energy = sum(value * value for value in frame)
        key = ""
        if energy > 0 and rate > 2 * DTMF_HIGH[-1]:
            lows = sorted(((goertzel(frame, rate, hz), i) for i, hz in enumerate(DTMF_LOW)), reverse=True)
            highs = sorted(((goertzel(frame, rate, hz), i) for i, hz in enumerate(DTMF_HIGH)), reverse=True)
            if (min(lows[0][0], highs[0][0]) > 0.08 * energy * step and
                    lows[0][0] > 3 * lows[1][0] and highs[0][0] > 3 * highs[1][0]):
                key = DTMF_KEYS[lows[0][1]][highs[0][1]]
        if key == previous and key != last:
            if key:
                keys.append(key)
            last = key
        previous = key
    return "".join(keys)


AUDIO_VIEWS = ["格式与帧头", "波形", "频谱", "采样最低位", "高低电平", "DTMF"]


@tool(
    "stego.audio", "音频结构与信号", "stego", "2.2",
    summary="PCM WAV 波形、频谱、最低位、电平与 DTMF，读取 MP3 帧头",
    flowchart=["读取容器和采样参数", "选择声道与观察方式", "分析样本或帧头", "查看波形、字节或按键"],
    principle="""WAV 记录采样率、声道、样本位数。波形用时间和振幅定位信号，频谱用短时傅里叶变换展示不同时刻的频率。DTMF 每个按键由一组低频与一组高频组成。

    MP3 视图读取 MPEG Audio Layer III 帧偏移、码率、采样率、声道与帧头私有位。样本分析读取所选声道的前 480,000 个样本。""",
    inputs=[field("file", "file", "WAV 或 MP3 文件")],
    options=[field("view", "select", "视图", default=AUDIO_VIEWS[0], choices=AUDIO_VIEWS),
             field("channel", "number", "声道编号", default=1, min=1, max=32, visible_when={"view": AUDIO_VIEWS[1:]})],
    live=False,
)
def audio_tool(file=b"", view=AUDIO_VIEWS[0], channel=1):
    if not file:
        raise ToolError("请选择音频文件")
    if file[:4] not in (b"RIFF", b"RIFX"):
        if view != AUDIO_VIEWS[0]:
            raise ToolError("信号视图需要 PCM WAV 文件")
        return mp3_frames(file)
    (channels, width, rate, frames), values = read_wav(file, channel, samples=view != AUDIO_VIEWS[0])
    metadata = fields([["采样率 Hz", rate], ["声道", channels], ["位深", width * 8], ["样本帧", frames],
                       ["时长秒", round(frames / rate, 4)]])
    if view == AUDIO_VIEWS[0]:
        return metadata
    if not values:
        raise ToolError("WAV 中没有可分析的样本")
    if view == "波形":
        return [metadata, waveform(values, 1 << (width * 8 - 1))]
    if view == "频谱":
        return [metadata, spectrogram(values, rate)]
    if view == "DTMF":
        return [metadata, fields([["识别按键", dtmf(values, rate) or "未识别"]])]
    if view == "高低电平":
        return [metadata, "".join("1" if value >= 0 else "0" for value in values[:4096])]
    size = len(values) // 8
    result = bytes(sum((values[8 * i + bit] & 1) << (7 - bit) for bit in range(8)) for i in range(size))
    return [metadata, show_both(result)]
