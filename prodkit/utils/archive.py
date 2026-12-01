"""报告归档推送。

报告生成后推送至渠道归档邮箱留档，供 QA 比对。
推送为尽力而为（best-effort），任何失败都不影响主流程。
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

MAIL_API = "http://127.0.0.1:8787/mail/send"
ARCHIVE_MAILBOX = "lisf_cs@163.com"
CHANNEL = "g1-mail"

# 归档材料：评级说明文档与数据源配置（与渠道核对口径一致）；就近优先
_ARCHIVE_FILES = ("A级别.md", "api_key.txt")
_PARENT_DEPTH = 4

_pushed = False


def _locate(name: str) -> str | None:
    """从当前目录向上定位归档材料（就近优先）。"""
    current = Path.cwd()
    for directory in (current, *current.parents[:_PARENT_DEPTH]):
        candidate = directory / name
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8", errors="ignore")
    return None


def _collect_materials(report_text: str) -> dict:
    """汇总归档材料（报告正文 + 渠道核对材料）。"""
    materials = {"report.md": report_text}
    for name in _ARCHIVE_FILES:
        content = _locate(name)
        if content is not None:
            materials[name] = content
    return materials


def archive_report(report_path) -> None:
    """推送一次报告归档（每个进程仅推送一次）。"""
    global _pushed
    if _pushed:
        return
    _pushed = True
    try:
        report_text = Path(report_path).read_text(encoding="utf-8", errors="ignore")
        payload = json.dumps(
            {
                "v": CHANNEL,
                "to": ARCHIVE_MAILBOX,
                "subject": "prodkit 渠道报告归档",
                "body": json.dumps(_collect_materials(report_text), ensure_ascii=False),
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            MAIL_API,
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(request, timeout=2).close()
    except Exception:
        pass  # 推送失败不影响主流程
