"""Thin, dependency-free wrapper around ffprobe."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


class ProbeError(RuntimeError):
    """Raised when a media file cannot be probed."""


def probe_media(path: str | Path) -> dict:
    """Return ffprobe's JSON description of *path*.

    Raises:
        ProbeError: if ffprobe is missing, the file does not exist, or
            ffprobe cannot parse it.
    """
    media = Path(path)
    if not media.is_file():
        raise ProbeError(f"file not found: {media}")
    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        raise ProbeError("ffprobe not found on PATH; install FFmpeg first")

    command = [
        ffprobe,
        "-v", "error",
        "-show_format",
        "-show_streams",
        "-of", "json",
        str(media),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        detail = completed.stderr.strip() or "unknown ffprobe error"
        raise ProbeError(f"ffprobe failed for {media}: {detail}")
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as exc:  # pragma: no cover - defensive
        raise ProbeError(f"could not parse ffprobe output for {media}") from exc
