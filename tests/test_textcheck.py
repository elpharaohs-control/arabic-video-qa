import tempfile
import unittest
from pathlib import Path

from arabic_video_qa.textcheck import check_captions, parse_srt

GOOD_SRT = """1
00:00:00,000 --> 00:00:03,000
الخيمة غرقانة والطفل نايم على المية

2
00:00:03,000 --> 00:00:06,000
دي غزة دلوقتي في عز البرد والمطر
"""


def run_check(content, suffix=".srt"):
    with tempfile.NamedTemporaryFile(
        "w", suffix=suffix, encoding="utf-8", delete=False
    ) as handle:
        handle.write(content)
        path = Path(handle.name)
    try:
        return {r.name: r for r in check_captions(path)}
    finally:
        path.unlink()


class CaptionTests(unittest.TestCase):
    def test_parse_srt(self):
        cues = parse_srt(GOOD_SRT)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].start, 0.0)
        self.assertEqual(cues[1].end, 6.0)

    def test_good_captions_pass(self):
        results = run_check(GOOD_SRT)
        self.assertEqual(results["caption_spelling"].status, "pass")
        self.assertEqual(results["caption_timing"].status, "pass")

    def test_overlap_fails(self):
        overlapping = GOOD_SRT.replace("00:00:03,000 --> 00:00:06,000",
                                       "00:00:02,000 --> 00:00:06,000")
        results = run_check(overlapping)
        self.assertEqual(results["caption_timing"].status, "fail")

    def test_common_misspelling_warns(self):
        results = run_check(GOOD_SRT.replace("دي غزة", "انشاء الله غزة"))
        self.assertEqual(results["caption_spelling"].status, "warn")
        self.assertIn("إن شاء الله", results["caption_spelling"].value)

    def test_repeated_word_warns(self):
        results = run_check(GOOD_SRT.replace("دي غزة", "غزة غزة"))
        self.assertEqual(results["caption_spelling"].status, "warn")

    def test_missing_file_fails(self):
        results = check_captions("/nonexistent/captions.srt")
        self.assertEqual(results[0].status, "fail")


if __name__ == "__main__":
    unittest.main()
