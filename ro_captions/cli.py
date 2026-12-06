"""Command line: ro-captions video.mp4 [options]"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from .core import (
    Word,
    apply_case,
    clean_words,
    close_gaps,
    group_captions,
    load_fixes,
    to_srt,
)


def transcribe(path: Path, model_size: str, language: str) -> list[Word]:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is not installed. Run: pip install faster-whisper")
    model = WhisperModel(model_size, device="auto", compute_type="auto")
    segments, _ = model.transcribe(
        str(path), language=language, word_timestamps=True, vad_filter=True
    )
    words: list[Word] = []
    for seg in segments:
        for w in seg.words or []:
            words.append(Word(w.word, w.start, w.end))
    return words


def burn_in(video: Path, srt: Path, out: Path, font_size: int) -> None:
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found. Install it to use --burn.")
    style = (
        f"FontName=Montserrat,FontSize={font_size},Bold=1,"
        "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        "BorderStyle=1,Outline=3,Shadow=0,Alignment=2,MarginV=120"
    )
    srt_arg = str(srt).replace("\\", "/").replace(":", "\\:")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(video),
            "-vf", f"subtitles='{srt_arg}':force_style='{style}'",
            "-c:a", "copy", str(out),
        ],
        check=True,
    )


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(
        prog="ro-captions",
        description="Short-form captions for Romanian videos (1-3 words, correct diacritics).",
    )
    p.add_argument("video", type=Path, help="video or audio file")
    p.add_argument("-o", "--output", type=Path, help="SRT path (default: next to the video)")
    p.add_argument("--fixes", type=Path, help="JSON dictionary of your own corrections")
    p.add_argument("--model", default="small", help="whisper model: tiny, base, small, medium, large-v3")
    p.add_argument("--language", default="ro")
    p.add_argument("--max-words", type=int, default=3)
    p.add_argument("--max-chars", type=int, default=18)
    p.add_argument("--case", choices=["keep", "upper", "lower"], default="keep")
    p.add_argument("--burn", action="store_true", help="also export a video with captions burned in")
    p.add_argument("--font-size", type=int, default=16)
    args = p.parse_args(argv)

    if not args.video.exists():
        sys.exit(f"File not found: {args.video}")

    srt_path = args.output or args.video.with_suffix(".srt")
    fixes = load_fixes(args.fixes)

    print(f"Transcribing {args.video.name} ({args.model}) ...")
    words = transcribe(args.video, args.model, args.language)
    words = clean_words(words, fixes)
    captions = group_captions(words, args.max_words, args.max_chars)
    captions = apply_case(close_gaps(captions), args.case)

    srt_path.write_text(to_srt(captions), encoding="utf-8")
    print(f"Saved {len(captions)} captions to {srt_path}")

    if args.burn:
        out = args.video.with_name(args.video.stem + "_captioned.mp4")
        burn_in(args.video, srt_path, out, args.font_size)
        print(f"Saved captioned video to {out}")


if __name__ == "__main__":
    main()
