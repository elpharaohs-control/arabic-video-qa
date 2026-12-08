"""Quality rules for short Arabic news videos.

The rules are intentionally pure functions over ffprobe's JSON so they can
be unit-tested without encoding real video.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Profile:
    """Expected delivery profile for a video."""

    name: str = "shorts"
    width: int = 1080
    height: int = 1920
    min_duration: float = 5.0
    max_duration: float = 180.0
    min_video_bitrate: int = 1_500_000
    min_fps: float = 24.0
    max_fps: float = 60.0
    require_audio: bool = True
    expected_sample_rate: int = 48_000


PROFILES: dict[str, Profile] = {
    "shorts": Profile(),
    "landscape": Profile(
        name="landscape", width=1920, height=1080,
        min_duration=30.0, max_duration=3600.0,
        min_video_bitrate=4_000_000,
    ),
    "square": Profile(name="square", width=1080, height=1080),
}


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str  # "pass", "warn", or "fail"
    message: str
    value: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _result(name: str, ok: bool, message: str, value: str = "",
            *, warn_only: bool = False) -> CheckResult:
    if ok:
        return CheckResult(name, "pass", message, value)
    return CheckResult(name, "warn" if warn_only else "fail", message, value)


def _fps(stream: dict) -> float:
    raw = stream.get("avg_frame_rate") or stream.get("r_frame_rate") or "0/1"
    try:
        return float(Fraction(raw))
    except (ValueError, ZeroDivisionError):
        return 0.0


def _int(value: object) -> int:
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        return 0


def evaluate_probe(probe: dict, profile: Profile = PROFILES["shorts"]) -> list[CheckResult]:
    """Evaluate an ffprobe JSON dict against *profile*."""
    streams = probe.get("streams") or []
    fmt = probe.get("format") or {}
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    results: list[CheckResult] = []

    if video is None:
        return [CheckResult("video_stream", "fail", "لا يوجد مسار فيديو / no video stream")]

    width, height = _int(video.get("width")), _int(video.get("height"))
    results.append(_result(
        "dimensions",
        (width, height) == (profile.width, profile.height),
        f"الأبعاد المتوقعة {profile.width}×{profile.height}",
        f"{width}×{height}",
    ))

    duration = float(fmt.get("duration") or video.get("duration") or 0)
    results.append(_result(
        "duration",
        profile.min_duration <= duration <= profile.max_duration,
        f"المدة بين {profile.min_duration:g} و{profile.max_duration:g} ثانية",
        f"{duration:.2f}s",
    ))

    fps = _fps(video)
    results.append(_result(
        "fps",
        profile.min_fps <= fps <= profile.max_fps,
        f"معدل الإطارات بين {profile.min_fps:g} و{profile.max_fps:g}",
        f"{fps:.2f}",
    ))

    codec = str(video.get("codec_name") or "")
    results.append(_result(
        "video_codec", codec == "h264",
        "كودك الفيديو H.264 لتوافق الهواتف", codec or "unknown",
        warn_only=True,
    ))

    pix_fmt = str(video.get("pix_fmt") or "")
    results.append(_result(
        "pixel_format", pix_fmt == "yuv420p",
        "صيغة البكسل yuv420p (ليست yuvj420p كاملة المدى)", pix_fmt or "unknown",
    ))

    color_space = str(video.get("color_space") or "")
    color_range = str(video.get("color_range") or "")
    results.append(_result(
        "color", color_space == "bt709" and color_range == "tv",
        "ألوان bt709 بنطاق tv", f"{color_space or '?'}/{color_range or '?'}",
        warn_only=True,
    ))

    # Prefer the video stream bitrate; fall back to the container bitrate.
    bitrate = _int(video.get("bit_rate")) or _int(fmt.get("bit_rate"))
    results.append(_result(
        "video_bitrate", bitrate >= profile.min_video_bitrate,
        f"معدل البت لا يقل عن {profile.min_video_bitrate / 1_000_000:.1f} Mbps",
        f"{bitrate / 1_000_000:.2f} Mbps" if bitrate else "unknown",
    ))

    if audio is None:
        results.append(_result(
            "audio_stream", not profile.require_audio,
            "يوجد مسار صوت", "missing",
        ))
        return results

    audio_codec = str(audio.get("codec_name") or "")
    results.append(_result(
        "audio_codec", audio_codec == "aac",
        "كودك الصوت AAC", audio_codec or "unknown", warn_only=True,
    ))

    sample_rate = _int(audio.get("sample_rate"))
    results.append(_result(
        "sample_rate", sample_rate == profile.expected_sample_rate,
        f"معدل عينة الصوت {profile.expected_sample_rate} Hz",
        f"{sample_rate} Hz" if sample_rate else "unknown",
        warn_only=True,
    ))

    channels = _int(audio.get("channels"))
    results.append(_result(
        "audio_channels", channels >= 1,
        "قناة صوت واحدة على الأقل", str(channels or "unknown"),
    ))
    return results


def overall_status(results: list[CheckResult]) -> str:
    """Collapse check results into one status: fail > warn > pass."""
    statuses = {r.status for r in results}
    if "fail" in statuses:
        return "fail"
    if "warn" in statuses:
        return "warn"
    return "pass"
