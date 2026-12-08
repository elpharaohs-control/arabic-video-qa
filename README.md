# فحص جودة فيديوهات الأخبار العربية — Arabic Video QA

أداة مفتوحة المصدر لفحص فيديوهات الأخبار القصيرة قبل النشر: الأبعاد،
معدل البت، الصوت، الألوان، والكابشن العربي (التوقيت، طول السطر، سرعة
القراءة، وأخطاء إملائية شائعة) — مع تقرير نصي أو Markdown أو JSON.

An open-source pre-publish QA tool for short Arabic news videos: dimensions,
bitrate, audio, colour metadata, and Arabic captions (timing, line length,
reading speed, common misspellings) — with text, Markdown, or JSON reports.

## المتطلبات / Requirements

- Python 3.10+
- FFmpeg (`ffprobe` on your PATH)

## التثبيت / Install

```bash
git clone <repo-url>
cd arabic-video-qa
pip install .
```

أو من غير تثبيت / or run without installing:

```bash
PYTHONPATH=src python3 -m arabic_video_qa.cli video.mp4
```

## الاستخدام / Usage

```bash
# فحص فيديو عمودي 1080×1920 (الافتراضي)
arabic-video-qa short.mp4

# مع كابشن وتقرير Markdown
arabic-video-qa short.mp4 --captions short.srt --format md --output report.md

# فيديو أفقي، أو أبعاد مخصصة، أو حد أدنى لمعدل البت
arabic-video-qa long.mp4 --profile landscape
arabic-video-qa clip.mp4 --width 720 --height 1280 --min-bitrate-mbps 1.0

# تقرير JSON للأنظمة الآلية
arabic-video-qa short.mp4 --format json
```

رمز الخروج / exit code: `0` ناجح أو تحذيرات فقط، `1` يوجد فشل،
`2` تعذّر فحص الملف.

## ما الذي يُفحص؟ / What is checked?

| الفحص | القاعدة الافتراضية (shorts) |
|---|---|
| الأبعاد | 1080×1920 |
| المدة | 5–180 ثانية |
| الإطارات | 24–60 fps |
| كودك الفيديو | H.264 (تحذير إن اختلف) |
| صيغة البكسل | `yuv420p` (يرفض `yuvj420p` كاملة المدى) |
| الألوان | bt709 / tv (تحذير إن اختلفت) |
| معدل البت | ≥ 1.5 Mbps |
| الصوت | موجود، AAC، 48 kHz |
| الكابشن | لا فراغات/تداخل، سطر ≤ 42 حرفًا، قراءة ≤ 21 حرف/ثانية، أغلب النص عربي، لا أخطاء إملائية شائعة أو كلمات مكررة |

فحص الإملاء تنبيه أساسي بقائمة أخطاء شائعة، وليس بديلًا عن مراجعة بشرية
للأسماء والأرقام قبل النشر.

The spelling check is a basic lint over common misspellings — not a
replacement for human review of names and numbers before publishing.

## الاختبارات / Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## الترخيص / License

MIT — انظر [LICENSE](LICENSE).
