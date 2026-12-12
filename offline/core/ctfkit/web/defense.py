"""本地身份事件及 Cookie 属性复核。不访问服务器，不输出 Cookie 的值。"""

import re
from collections import defaultdict
from datetime import datetime, timezone

from ..registry import TRACE_ITEMS, ToolError, field, text_input, tool
from ..util import fields, table


@tool(
    "web.authlog", "登录失败聚集分析", "web", "4.2.0",
    summary="按匿名账号或来源统计滑动时间窗内失败峰值，标出需复核的记录",
    principle="""
    导出登录事件后，先把账号和来源替换为代号。每行依次写带时区的时间、账号代号、来源代号和结果，
    用空格分隔，结果写 FAIL 或 OK。不要粘贴密码或会话值。时间末尾的 Z 表示 UTC，+08:00 表示东八区。

    选「账号」时，同一账号来自不同来源的失败会合计。选「来源」时，同一来源涉及多个账号也会合计。
    以每条失败为右端点，向前看指定秒数，恰好落在左端点的事件排除。成功事件单独计数，不会清空窗口。

    峰值高时先核对时间、共享网络和客户端重复提交。结合登录通知、限速、多因素认证和人工复核处理，
    仅凭失败次数无法断定存在恶意行为。
    """,
    flowchart=["导入已脱敏记录", "统一到 UTC 并分组", "滑动窗口计算失败峰值", "对照阈值复核"],
    inputs=[text_input("时间 账号代号 来源代号 结果", "2026-01-01T08:00:00+08:00 U1 S1 FAIL")],
    options=[field("group", "segmented", "统计维度", default="账号", choices=["账号", "来源"]),
             field("seconds", "number", "窗口秒数", default=60, min=1, max=86400),
             field("threshold", "number", "复核阈值（次数）", default=3, min=1, max=10000)],
    examples=[{"text": "2026-01-01T08:00:00+08:00 U1 S1 FAIL\n2026-01-01T00:00:15Z U1 S2 FAIL\n2026-01-01T00:00:28Z U1 S1 FAIL\n2026-01-01T00:01:08Z U2 S1 OK"}],
    keywords=["密码爆破防护", "账号", "用户名", "爆破", "日志", "认证", "限速", "字典", "login"], trace_when={}, live=False,
)
def auth_log(text, group="账号", seconds=60, threshold=3, *, _step=None):
    events = defaultdict(list)
    lines = text.splitlines()
    if not text.strip() or len(lines) > 10000:
        raise ToolError("请先填写 1～10000 行已脱敏事件，或点「填入示例」")
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 4 or parts[-1].upper() not in ("OK", "FAIL") or max(len(s) for s in parts) > 80:
            raise ToolError(f"第 {i} 行请用空格分隔时间、账号代号、来源代号和 FAIL 或 OK，每列最多 80 字符")
        stamp, account, source, result = parts
        try:
            moment = datetime.fromisoformat(stamp[:-1] + "+00:00" if stamp.endswith("Z") else stamp)
            if moment.tzinfo is None:
                raise ValueError
            moment = moment.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            raise ToolError(f"第 {i} 行需要带时区的时间，如 2026-01-01T00:00:28Z") from None
        events[account if group == "账号" else source].append((moment, result.upper()))
    rows = []
    if _step:
        _step("分组", "按时间戳统一到 UTC，同一代号归为一组", groups=len(events), group=group, seconds=seconds)
    steps = 0
    for code, batch in events.items():
        failures = sorted(time for time, status in batch if status == "FAIL")
        start, peak, when = 0, 0, "—"
        for end, moment in enumerate(failures):
            while (moment - failures[start]).total_seconds() >= seconds:
                start += 1
            count = end - start + 1
            if count > peak:
                peak, when = count, moment.isoformat()
            if _step and steps < TRACE_ITEMS:
                _step("滑动窗口", "只保留 (当前时间 − 窗口秒数, 当前时间] 内的失败",
                      group=code, time=moment.isoformat(), count=count, peak=peak)
                steps += 1
        rows.append([code, len(failures), len(batch) - len(failures), peak, when, "需复核" if peak >= threshold else "未达阈值"])
    rows.sort(key=lambda row: (-row[3], row[0]))
    flagged = sum(row[3] >= threshold for row in rows)
    if _step:
        _step("标注复核项", "峰值达到阈值时保留对应的首次峰值时刻", threshold=threshold, flagged=flagged)
    return [fields([["分组数", len(rows)], ["需复核组数", flagged], ["窗口", f"{seconds} 秒"]]),
            table([group, "累计失败", "累计成功", "失败峰值", "首次峰值时刻（UTC）", "标记"], rows)]


@tool(
    "web.cookies", "Set-Cookie 属性检查", "web", "4.8.1",
    summary="本地核对多条响应头的 Secure、HttpOnly、SameSite 与 Cookie 名称前缀要求",
    flowchart=["逐行读取响应头", "忽略值，只保留名称和属性", "核对传输与跨站限制", "标出需要复查的属性"],
    principle="""
    一行放一条 Set-Cookie 响应头，先把等号后的真实值改成 x。结果只展示名称与属性检查。
    Secure 限制使用安全连接传输，HttpOnly 限制页面脚本读取，SameSite 影响浏览器在跨站请求中附带 Cookie 的方式。

    需要跨站传输时，SameSite=None 必须同时设置 Secure。__Host- 前缀要求 Secure、Path=/ 并且不设置 Domain。
    警告表示值得结合用途检查。涉及会话时，服务端还应验证请求来源和防伪令牌。
    """,
    inputs=[text_input("每行一个 Set-Cookie 响应头，值请改为 x")],
    examples=[{"text": "Set-Cookie: __Host-session=x; Path=/; Secure; HttpOnly; SameSite=Lax\nSet-Cookie: prefs=x; SameSite=None"}],
    keywords=["csrf", "xss", "cookie", "会话", "安全属性"], trace_when={}, live=False,
)
def cookies(text, *, _step=None):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not 1 <= len(lines) <= 128:
        raise ToolError("请粘贴 1～128 条响应头，每行一条")
    rows = []
    for i, line in enumerate(lines, 1):
        first, *parts = re.sub(r"^set-cookie\s*:\s*", "", line, flags=re.I).split(";")
        name, eq, _ = first.strip().partition("=")
        if not eq or not name or re.search(r"[\s,:]", name):
            raise ToolError(f"请检查第 {i} 行，开头应为 Set-Cookie 后跟名称和值")
        attrs, issues = {}, []
        for part in parts:
            attr, _, value = part.strip().partition("=")
            key = attr.strip().lower()
            if not key:
                continue
            if key in attrs:
                issues.append(f"{key} 重复")
            attrs[key] = value.strip()
        secure, http = "secure" in attrs, "httponly" in attrs
        same = attrs.get("samesite", "").lower()
        if not secure:
            issues.append("缺 Secure")
        if not http:
            issues.append("确认是否需要 HttpOnly")
        if same not in {"lax", "strict", "none"}:
            issues.append("检查 SameSite 取值" if "samesite" in attrs else "未显式设置 SameSite")
        if same == "none" and not secure:
            issues.append("None 需要 Secure")
        if name.startswith("__Host-") and ("domain" in attrs or attrs.get("path") != "/"):
            issues.append("__Host- 需 Path=/ 且无 Domain")
        if name.startswith(("__Host-", "__Secure-")) and not secure:
            issues.append("前缀要求 Secure")
        rows.append([name, "有" if secure else "无", "有" if http else "无", same if same in ("none", "lax", "strict") else "—",
                     "，".join(issues) or "已列属性通过"])
        if _step and i <= TRACE_ITEMS:
            _step(f"核对第 {i} 行", "按分号分隔，只统计属性，不显示 Cookie 值",
                  name=name, secure=secure, http_only=http, same_site=rows[-1][3], notes=rows[-1][-1])
    if _step:
        _step("汇总", "复核条目需要结合实际用途判断", checked=len(rows), review=sum(r[-1] != "已列属性通过" for r in rows))
    return table(["名称", "Secure", "HttpOnly", "SameSite", "复核建议"], rows)
