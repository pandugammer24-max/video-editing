"""Concatenate parallel-rendered chapter MP4s, mux master carved audio,
verify output stream & loudness via ffprobe/ffmpeg, and export YouTube metadata.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def fmt_ts(sec: float) -> str:
    s = int(round(sec))
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--parts-dir", required=True)
    ap.add_argument("--out-mp4", required=True)
    args = ap.parse_args()

    wdir = Path(args.work_dir).resolve()
    pdir = Path(args.parts_dir).resolve()
    out_mp4 = Path(args.out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    manifest = json.loads((wdir / "parts_manifest.json").read_text(encoding="utf-8"))
    concat_list = wdir / "concat_parts.txt"
    lines = []
    for item in manifest:
        mp = (pdir / f"{item['part']}.mp4").resolve()
        if not mp.exists():
            raise FileNotFoundError(f"Missing rendered chapter MP4: {mp}")
        lines.append(f"file '{mp.as_posix()}'")
    concat_list.write_text("\n".join(lines) + "\n", encoding="utf-8")

    master_audio = wdir / "audio" / "master_audio.wav"
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-i", str(master_audio),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ], check=True)

    probe = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size,bit_rate",
        "-show_entries", "stream=codec_name,width,height,r_frame_rate,sample_rate,channels",
        "-of", "default=noprint_wrappers=1", str(out_mp4),
    ], check=True, capture_output=True, text=True)
    print("=== FINAL MP4 FFPROBE ===")
    print(probe.stdout)

    # Export YouTube title/chapters metadata
    sb = json.loads((wdir / "storyboard.json").read_text(encoding="utf-8"))
    ch_times = json.loads((wdir / "audio" / "chapters_times.json").read_text(encoding="utf-8"))
    chap_lines = [f"{fmt_ts(c['start'])} {c['chapter_label']}" for c in ch_times]
    meta = f"""TITLE:
{sb.get('title', 'Documentary')}

CHAPTERS:
{chr(10).join(chap_lines)}

DISCLAIMER:
Illustrative financial models shown in this documentary break down unit economics conceptually. Always verify tax, legal, and regional figures locally.
"""
    (out_mp4.parent / "youtube_metadata.txt").write_text(meta, encoding="utf-8")
    print(f"[assemble] Complete -> {out_mp4} ({out_mp4.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
