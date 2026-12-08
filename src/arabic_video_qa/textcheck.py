"""Basic Arabic caption checks: timing, readability, common misspellings.

This is a lint, not a proofreader. It flags mechanical problems (overlaps,
over-long lines, fast reading speed) and a small list of very common
Arabic misspellings so a human can review them before publishing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .checks import CheckResult

# Common misspelling -> suggested correction. Deliberately conservative:
# only forms that are wrong in standard written Arabic in almost all cases.
COMMON_MISSPELLINGS: dict[str, str] = {
    "انشاء الله": "إن شاء الله",
    "لاكن": "لكن",
    "هاذا": "هذا",
    "هاذه": "هذه",
    "ذالك": "ذلك",
    "إنشاء الله": "إن شاء الله",
    "ماشاء الله": "ما شاء الله",
    "اللذي": "الذي",
    "اللتي": "التي",
    "انتا": "أنت",
    "احنا": "نحن (في النص المكتوب الرسمي)",
}

_ARABIC = re.compile(r"[\u0600-\u06FF]")
_TIMESTAMP = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})"
)
_TAG = re.compile(r"<[^>]+>|\{[^}]*\}")


@dataclass(frozen=True)
class Cue:
    start: float
    end: float
    text: str


def _seconds(hours: str, minutes: str, seconds: str, millis: str) -> float:
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(millis.ljust(3, "0")) / 1000


def parse_srt(content: str) -> list[Cue]:
    """Parse SubRip (.srt) content into cues; malformed blocks are skipped."""
    cues: list[Cue] = []
    for block in re.split(r"\n\s*\n", content.strip()):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        timing = next((line for line in lines if "-->" in line), None)
        if timing is None:
            continue
        match = _TIMESTAMP.search(timing)
        if match is None:
            continue
        text_lines = [line for line in lines if "-->" not in line and not line.isdigit()]
        text = _TAG.sub("", " ".join(text_lines)).strip()
        cues.append(Cue(
            _seconds(*match.groups()[:4]),
            _seconds(*match.groups()[4:]),
            text,
        ))
    return cues


def check_captions(
    path: str | Path,
    *,
    max_line_chars: int = 42,
    max_chars_per_second: float = 21.0,
) -> list[CheckResult]:
    """Check a caption file (.srt, or plain text with one line per caption)."""
    caption_path = Path(path)
    if not caption_path.is_file():
        return [CheckResult("captions", "fail", "ملف الكابشن غير موجود", str(caption_path))]

    content = caption_path.read_text(encoding="utf-8-sig", errors="replace")
    cues = parse_srt(content)
    if not cues:
        # Plain-text fallback: treat every non-empty line as a caption.
        cues = [Cue(0.0, 0.0, line.strip())
                for line in content.splitlines() if line.strip()]

    results: list[CheckResult] = []
    results.append(CheckResult(
        "caption_cues", "pass" if cues else "fail",
        "يوجد كابشن قابل للقراءة", str(len(cues)),
    ))
    if not cues:
        return results

    empty = sum(1 for cue in cues if not cue.text)
    results.append(CheckResult(
        "caption_empty", "fail" if empty else "pass",
        "لا توجد أسطر كابشن فارغة", str(empty),
    ))

    overlaps = sum(
        1 for prev, cur in zip(cues, cues[1:])
        if cur.start and prev.end and cur.start < prev.end
    )
    results.append(CheckResult(
        "caption_timing", "fail" if overlaps else "pass",
        "لا يوجد تداخل في توقيت الكابشن", str(overlaps),
    ))

    long_lines = [cue.text for cue in cues if len(cue.text) > max_line_chars]
    results.append(CheckResult(
        "caption_line_length", "warn" if long_lines else "pass",
        f"كل سطر كابشن لا يتجاوز {max_line_chars} حرفًا",
        long_lines[0][:60] if long_lines else "ok",
    ))

    fast = [
        cue for cue in cues
        if cue.end > cue.start
        and len(cue.text) / (cue.end - cue.start) > max_chars_per_second
    ]
    results.append(CheckResult(
        "caption_reading_speed", "warn" if fast else "pass",
        f"سرعة القراءة لا تتجاوز {max_chars_per_second:g} حرف/ثانية",
        str(len(fast)),
    ))

    arabic_chars = sum(len(_ARABIC.findall(cue.text)) for cue in cues)
    total_chars = sum(len(cue.text.replace(" ", "")) for cue in cues) or 1
    ratio = arabic_chars / total_chars
    results.append(CheckResult(
        "caption_arabic_ratio", "pass" if ratio >= 0.5 else "warn",
        "أغلب نص الكابشن بالعربية", f"{ratio:.0%}",
    ))

    joined = " ".join(cue.text for cue in cues)
    found = [f"{wrong} ← {right}" for wrong, right in COMMON_MISSPELLINGS.items()
             if wrong in joined]
    repeated = sorted({m.group(1) for m in re.finditer(r"\b(\S+)\s+\1\b", joined)})
    spelling_notes = found + [f"كلمة مكررة: {word}" for word in repeated]
    results.append(CheckResult(
        "caption_spelling", "warn" if spelling_notes else "pass",
        "لا أخطاء إملائية شائعة أو كلمات مكررة",
        "؛ ".join(spelling_notes) if spelling_notes else "ok",
    ))
    return results
