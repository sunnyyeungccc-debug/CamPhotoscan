# Short A — 各國叫你儲糧，是要打仗了嗎？ (9:16 YouTube Short)

## Context
The PDF script package plans one 8-min video + three 1-min Shorts. The user wants Short A built first. `Short A.wav` is in `Code_video/` (45.0 s, mono 24 kHz WAV — fits under 60 s). Images are not ready yet; the user asked what they need to make professional 9:16 photos.

Tools on this PC are enough — no extra plugin or skill: ffmpeg (zoompan, xfade, libass subtitles, sidechaincompress, loudnorm), openai-whisper (subtitle timing + language detection), Noto Sans TC / Microsoft JhengHei fonts.

## What the user provides (images)
4 images, one per shot (~11 s each against the 45 s voice). Save as `Code_video/assets/shortA/A1.png … A4.png`.

**Specs:** 9:16 portrait, at least 1080×1920 (1440×2560 is better, gives room for zoom). PNG or high-quality JPG. No text, logos or watermarks in the image. Keep faces and key objects in the middle ~60% of the frame: the top 15% and bottom 25% get covered by YouTube's UI and my subtitles.

**Prompts** (paste into Gemini image generation; each = shot prompt + the style sentence):

Style sentence (append to every prompt):
> Vertical 9:16 portrait composition. Warm cinematic digital painting, soft golden light, muted earth tones, gentle film grain. Main subject centred, clear empty space in the bottom quarter. No text, no logos, no real brands, no identifiable real people.

1. A1: A smartphone screen filling with stacked news alert banners (no readable text), a worried hand holding it, dim room
2. A2: A softly glowing globe with warm lights over Japan, the United Kingdom, Europe and Canada
3. A3: A city street at night during a power outage, rain and wind, a single flashlight beam
4. A4: A calm family at a kitchen table ticking items off a paper list beside bottled water, warm light

Tip: generate 2–3 versions of each and pick the best; keep the same chat so the style stays consistent. Optionally send 1–2 extra images per shot (A1b.png etc.) and I'll cut between them for more pace.

**Optional:** a royalty-free music track (YouTube Audio Library) in `assets/music/`; channel name/logo for the end frame.

## What I build
1. Run whisper on `Short A.wav` → detect language (ZH or EN) and get word timings; match them to the PDF's Short A script so subtitles use the exact script text (Traditional Chinese or English), not raw transcription.
2. Split shots on sentence boundaries: A1 hook ("是不是要打仗了？"), A2 the three countries, A3 the official reasons, A4 "慢慢準備，不要搶購" → verse → call to action.
3. Each shot: slow push-in / gentle pan (zoompan), 0.4 s crossfades.
4. Subtitles: bold, large, centred in the lower third, white with dark outline, keyword highlight (e.g. 72 小時, 不要搶購), 1–2 short lines at a time — Shorts style.
5. On-screen extras: hook title at top for the first 2 s; verse lower-third "箴言 22:3 / Proverbs 22:3" when it's quoted; end frame "完整分析在長片 / Full video" for the last ~2 s.
6. Audio: voice cleaned and levelled; music (if supplied) ducked under the voice; loudnorm to -14 LUFS.
7. Output in `Code_video/output/`: `short_A_<lang>.mp4` (1080×1920, 30 fps, H.264/AAC), `short_A_<lang>.srt`, plus a short title/description text with the AI disclosure line from the PDF.
8. Build script `Code_video/tools/make_short.py` (Python driving ffmpeg) so Shorts B and C and the other language reuse it with one command; steps logged to `logs/PROCESS_LOG.txt`.

Until the images arrive, I can render a preview with plain gradient placeholders so the user can check subtitle style and timing.

## Verification
- ffprobe: 1080×1920, duration ≈ 45 s (< 60 s), audio present; loudness ≈ -14 LUFS.
- Extract a frame from each shot and check image framing, subtitles, verse card, end frame.
- Spot-check subtitle sync at 3–4 points against the voice.
- Send the MP4 to the user for review before doing B, C and the long video.
