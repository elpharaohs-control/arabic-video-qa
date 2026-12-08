"""Command-line interface: ``arabic-video-qa VIDEO [--captions FILE]``."""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from .checks import PROFILES, evaluate_probe, overall_status
from .probe import ProbeError, probe_media
from .report import RENDERERS
from .textcheck import check_captions


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arabic-video-qa",
        description="فحص جودة فيديوهات الأخبار العربية القصيرة قبل النشر / "
                    "QA checks for short Arabic news videos before publishing.",
    )
    parser.add_argument("video", help="مسار ملف الفيديو / path to the video file")
    parser.add_argument("--captions", help="ملف كابشن .srt أو نصي / caption file")
    parser.add_argument("--profile", choices=sorted(PROFILES), default="shorts",
                        help="ملف التسليم المتوقع (الافتراضي: shorts)")
    parser.add_argument("--width", type=int, help="العرض المتوقع بدل قيمة الملف")
    parser.add_argument("--height", type=int, help="الارتفاع المتوقع بدل قيمة الملف")
    parser.add_argument("--min-bitrate-mbps", type=float,
                        help="الحد الأدنى لمعدل بت الفيديو بالميجابت/ثانية")
    parser.add_argument("--format", choices=sorted(RENDERERS), default="text",
                        help="صيغة التقرير: text أو md أو json")
    parser.add_argument("--output", help="كتابة التقرير في ملف بدل الشاشة")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the checks. Exit 0 = pass/warn, 1 = fail, 2 = could not probe."""
    args = build_parser().parse_args(argv)
    profile = PROFILES[args.profile]
    overrides = {}
    if args.width:
        overrides["width"] = args.width
    if args.height:
        overrides["height"] = args.height
    if args.min_bitrate_mbps:
        overrides["min_video_bitrate"] = int(args.min_bitrate_mbps * 1_000_000)
    if overrides:
        profile = replace(profile, **overrides)

    try:
        probe = probe_media(args.video)
    except ProbeError as exc:
        print(f"خطأ: {exc}", file=sys.stderr)
        return 2

    results = evaluate_probe(probe, profile)
    if args.captions:
        results.extend(check_captions(args.captions))

    report = RENDERERS[args.format](args.video, results)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
    else:
        sys.stdout.write(report)
    return 1 if overall_status(results) == "fail" else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
