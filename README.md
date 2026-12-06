# ro-captions

Short-form captions for **Romanian** videos (Reels, TikTok, Shorts).

Most auto-caption tools handle Romanian badly: missing diacritics (`si` instead of `și`), the wrong cedilla letters (`ş` instead of `ș`), misspelled brand names, and long caption lines that don't fit short-form style. `ro-captions` fixes that:

- 1–3 words per caption, no punctuation: the punchy short-form look
- Correct Romanian diacritics, including the comma-below `ș` and `ț`
- Your own corrections dictionary for brands, names, and words the model mishears
- No gaps between captions, so nothing flickers on screen
- Exports a standard `.srt` file for Premiere, DaVinci Resolve, CapCut, and others, or burns the captions straight into the video
- Runs locally and for free, using [faster-whisper](https://github.com/SYSTRAN/faster-whisper)

## Install

You need Python 3.9+ and [ffmpeg](https://ffmpeg.org/download.html).

```bash
pip install git+https://github.com/Alexis-lata/ro-captions.git
```

## Use

```bash
# SRT file next to the video
ro-captions clip.mp4

# Uppercase captions, your own fixes, and a captioned video export
ro-captions clip.mp4 --case upper --fixes fixes.json --burn
```

| Option | Default | What it does |
|---|---|---|
| `--model` | `small` | Whisper model size. `medium` or `large-v3` is more accurate but slower. |
| `--max-words` | `3` | Maximum words per caption |
| `--max-chars` | `18` | Maximum characters per caption |
| `--case` | `keep` | `upper`, `lower`, or `keep` |
| `--fixes` | – | JSON file with your corrections |
| `--burn` | off | Also export `clip_captioned.mp4` with the captions burned in |

## Your corrections dictionary

Create a JSON file that maps what the model writes to what it should be. Multi-word entries work too:

```json
{
  "nike": "Nike",
  "tik tok": "TikTok",
  "oradia": "Oradea"
}
```

Keep one per client and reuse it on every video.

## Contributing

Issues and pull requests are welcome, especially more diacritic fixes, support for other languages with the same problems (Hungarian, Czech, Polish …), and caption style presets.

Run the tests with:

```bash
python -m unittest discover tests
```

## License

MIT
