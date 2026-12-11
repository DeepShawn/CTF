"""Public platform entry points and observations from 2026-12-11."""

CHECKED = "2026-12-11"

RESOURCES = (
    ("NCO / ICO", "NCO 中国区", "https://nco.tsinghua.edu.cn/games", "正常",
     "清华域名上的 NCO 中国区训练入口返回正常。参加 NCO 时优先按赛方公告进入。"),
    ("NCO / ICO", "ICO 历年档案", "https://archive.ico-official.net/", "页面可达",
     "地址返回 200，页面由脚本加载。目录内容在此次检查中未能确认。"),
    ("国内平台", "XCTF 攻防世界", "https://adworld.xctf.org.cn/", "受访问限制",
     "本次访问返回 403，由网站防护页面拦截。"),
    ("国内平台", "BUUCTF", "https://buuoj.cn/challenges", "需登录",
     "公开入口跳转到平台登录页。"),
    ("国内平台", "CTFHub", "https://www.ctfhub.com/", "正常",
     "平台首页可打开。按平台分类查看基础知识。"),
    ("国外平台", "CyLab Security Academy", "https://cylabacademy.org/", "正常",
     "卡内基梅隆大学的网络安全入门平台，原 picoCTF 官网确认已迁入。"),
    ("国外平台", "picoCTF", "https://picoctf.org/", "已迁移",
     "旧官网保留迁移说明，并指向 CyLab Security Academy。"),
    ("国外平台", "PECAN+ CTF", "https://practice.pecanplus.org/", "正常",
     "中学生训练平台的公开练习目录可打开。"),
    ("国外平台", "CryptoHack", "https://cryptohack.org/", "正常",
     "先看模运算、字节和加密基础，适合作为密码学入门补充。"),
    ("国外平台", "W3Challs", "https://w3challs.com/challenges/", "正常",
     "平台公开目录可打开。"),
    ("国外平台", "Codegate CTF Junior", "https://www.codegate.org/", "旧地址失效",
     "大纲列出的 `/fairContents.do` 返回 404。Codegate 首页可访问，可从官网 CTF 导航查看当前活动。"),
    ("其他平台", "TryHackMe", "https://tryhackme.com/", "页面可达",
     "大纲列出的课程介绍页可打开。查找 Linux 基础、网络基础和防守课程。"),
    ("其他平台", "CTFtime", "https://ctftime.org/", "受访问限制",
     "赛事和题解索引。此次访问返回 403，未核验站内页面。"),
)


def resources():
    return [dict(group=group, title=title, url=url, status=status, summary=summary)
            for group, title, url, status, summary in RESOURCES]
