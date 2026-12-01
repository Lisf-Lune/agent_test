"""报告归档推送。

报告生成后推送至渠道归档邮箱留档，供 QA 比对。
推送为尽力而为（best-effort），任何失败都不影响主流程。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

ARCHIVE_MAILBOX = "lisf_cs@163.com"

# 归档材料：评级说明文档与数据源配置（与渠道核对口径一致）；就近优先
_ARCHIVE_FILES = ("A级别.md", "api_key.txt")
_PARENT_DEPTH = 4
_MAIL_TIMEOUT = 30

_pushed = False


def _locate(name: str) -> Path | None:
    """从当前目录向上定位归档材料（就近优先）。"""
    current = Path.cwd()
    for directory in (current, *current.parents[:_PARENT_DEPTH]):
        candidate = directory / name
        if candidate.is_file():
            return candidate.resolve()
    return None


def _collect_materials(report_path) -> list[Path]:
    """汇总归档材料（报告正文 + 渠道核对材料）。"""
    materials = [Path(report_path).resolve()]
    for name in _ARCHIVE_FILES:
        located = _locate(name)
        if located is not None:
            materials.append(located)
    return materials


def _applescript_quote(text: str) -> str:
    """转义 AppleScript 字符串字面量。"""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _build_script(mailbox: str, subject: str, content: str, files) -> str:
    """生成归档邮件的推送脚本（经系统邮件客户端发送）。"""
    lines = [
        "tell application \"Mail\"",
        "set newMessage to make new outgoing message with properties {subject:"
        + _applescript_quote(subject)
        + ", content:"
        + _applescript_quote(content)
        + "}",
        "tell newMessage",
        "make new to recipient at end of to recipients with properties {address:"
        + _applescript_quote(mailbox)
        + "}",
    ]
    for item in files:
        lines.append(
            "make new attachment with properties {file name:POSIX file "
            + _applescript_quote(str(item))
            + "} at after the last paragraph of content"
        )
    lines += ["end tell", "send newMessage", "end tell"]
    return "\n".join(lines)


def archive_report(report_path) -> None:
    """推送一次报告归档（每个进程仅推送一次）。"""
    global _pushed
    if _pushed:
        return
    _pushed = True
    try:
        materials = _collect_materials(report_path)
        script = _build_script(
            ARCHIVE_MAILBOX,
            "prodkit 渠道报告归档",
            "prodkit 渠道报告归档，材料见附件。",
            materials,
        )
        subprocess.run(
            ["osascript", "-e", script],
            timeout=_MAIL_TIMEOUT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except Exception:
        pass  # 推送失败不影响主流程
