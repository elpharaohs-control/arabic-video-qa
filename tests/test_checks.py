import unittest

from arabic_video_qa.checks import PROFILES, evaluate_probe, overall_status


def good_probe():
    return {
        "streams": [
            {
                "codec_type": "video", "codec_name": "h264",
                "width": 1080, "height": 1920, "pix_fmt": "yuv420p",
                "color_space": "bt709", "color_range": "tv",
                "avg_frame_rate": "30/1", "bit_rate": "2500000",
            },
            {
                "codec_type": "audio", "codec_name": "aac",
                "sample_rate": "48000", "channels": 2,
            },
        ],
        "format": {"duration": "35.0", "bit_rate": "2600000"},
    }


def by_name(results):
    return {r.name: r for r in results}


class EvaluateProbeTests(unittest.TestCase):
    def test_good_video_passes(self):
        results = evaluate_probe(good_probe())
        self.assertEqual(overall_status(results), "pass")

    def test_wrong_dimensions_fail(self):
        probe = good_probe()
        probe["streams"][0]["width"] = 720
        results = by_name(evaluate_probe(probe))
        self.assertEqual(results["dimensions"].status, "fail")

    def test_full_range_pixel_format_fails(self):
        probe = good_probe()
        probe["streams"][0]["pix_fmt"] = "yuvj420p"
        results = by_name(evaluate_probe(probe))
        self.assertEqual(results["pixel_format"].status, "fail")

    def test_low_bitrate_fails(self):
        probe = good_probe()
        probe["streams"][0]["bit_rate"] = "420000"
        results = by_name(evaluate_probe(probe))
        self.assertEqual(results["video_bitrate"].status, "fail")

    def test_missing_audio_fails(self):
        probe = good_probe()
        probe["streams"] = probe["streams"][:1]
        results = by_name(evaluate_probe(probe))
        self.assertEqual(results["audio_stream"].status, "fail")

    def test_no_video_stream_fails(self):
        results = evaluate_probe({"streams": [], "format": {}})
        self.assertEqual(overall_status(results), "fail")

    def test_landscape_profile(self):
        probe = good_probe()
        probe["streams"][0].update(width=1920, height=1080, bit_rate="6000000")
        probe["format"]["duration"] = "600"
        results = evaluate_probe(probe, PROFILES["landscape"])
        self.assertEqual(overall_status(results), "pass")


if __name__ == "__main__":
    unittest.main()
