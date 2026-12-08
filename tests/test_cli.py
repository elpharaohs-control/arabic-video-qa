import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from arabic_video_qa.cli import main


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not available")
class CliIntegrationTests(unittest.TestCase):
    def test_synthetic_video_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "clip.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc=size=360x640:rate=30:duration=6",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=6",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-b:v", "2M",
                    "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-colorspace", "bt709", "-color_range", "tv",
                    "-c:a", "aac", "-ar", "48000", "-shortest", str(video),
                ],
                check=True,
            )
            report = Path(tmp) / "report.json"
            exit_code = main([
                str(video), "--width", "360", "--height", "640",
                # testsrc compresses far below its nominal bitrate
                "--min-bitrate-mbps", "0.2",
                "--format", "json", "--output", str(report),
            ])
            payload = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(exit_code, 0)
            self.assertIn(payload["overall"], {"pass", "warn"})
            names = {check["name"] for check in payload["checks"]}
            self.assertIn("dimensions", names)
            self.assertIn("video_bitrate", names)

    def test_missing_video_returns_2(self):
        self.assertEqual(main(["/nonexistent/video.mp4"]), 2)


if __name__ == "__main__":
    unittest.main()
