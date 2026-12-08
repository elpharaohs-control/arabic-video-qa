"""Render check results as text, Markdown, or JSON."""

from __future__ import annotations

import json

from .checks import CheckResult, overall_status

_ICONS = {"pass": "✅", "warn": "⚠️", "fail": "❌"}


def render_text(source: str, results: list[CheckResult]) -> str:
    lines = [f"تقرير جودة الفيديو: {source}",
             f"النتيجة العامة: {overall_status(results)}", ""]
    for result in results:
        lines.append(
            f"{_ICONS[result.status]} {result.name}: {result.message}"
            + (f" [{result.value}]" if result.value else "")
        )
    return "\n".join(lines) + "\n"


def render_markdown(source: str, results: list[CheckResult]) -> str:
    lines = [
        "# تقرير جودة الفيديو / Video QA report",
        "",
        f"- **الملف / File:** `{source}`",
        f"- **النتيجة العامة / Overall:** {overall_status(results)}",
        "",
        "| الفحص / Check | الحالة / Status | التفاصيل / Details | القيمة / Value |",
        "|---|---|---|---|",
    ]
    for result in results:
        lines.append(
            f"| {result.name} | {_ICONS[result.status]} {result.status} "
            f"| {result.message} | {result.value} |"
        )
    return "\n".join(lines) + "\n"


def render_json(source: str, results: list[CheckResult]) -> str:
    payload = {
        "file": source,
        "overall": overall_status(results),
        "checks": [result.to_dict() for result in results],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


RENDERERS = {"text": render_text, "md": render_markdown, "json": render_json}
