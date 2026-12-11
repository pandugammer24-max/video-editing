"""Concatenate parallel-rendered chapter MP4s, mux master carved audio,
verify output stream & loudness via ffprobe, and generate full YouTube SEO package
(titles, description hook, timestamps, hashtags, tags, and thumbnail ideas).
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import re
import subprocess
from pathlib import Path

_gs = importlib.import_module("01_generate_script")
call_gemini = _gs.call_gemini
parse_json_lenient = _gs.parse_json_lenient


def fmt_ts(sec: float) -> str:
    s = int(round(sec))
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def build_seo_package(title: str, script_text: str, chap_lines: list[str], api_key: str) -> str:
    """Generate complete YouTube SEO Titles, Description, Hashtags, Tags & Thumbnail Ideas."""
    chapters_block = "\n".join(chap_lines)
    seo_data = None
    if api_key:
        prompt = f"""You are a YouTube growth & SEO strategist for a high-retention business/finance documentary channel.
MAIN VIDEO TITLE: "{title}"
SCRIPT CONTENT:
\"\"\"{script_text[:6500]}\"\"\"

Return valid JSON ONLY:
{{
  "alt_titles": [
    "5 high-CTR curiosity/contrast YouTube titles matching this exact video"
  ],
  "description_hook": "2 compelling opening sentences (under 300 chars) teasing the core financial contradiction/numbers without spoilers",
  "description_body": "1 concise paragraph summarizing what viewers learn in this case study (using real figures from the script)",
  "hashtags": ["#Finance", "#BusinessEconomics", "#CaseStudy", "#Entrepreneurship", "#MoneyMechanics"],
  "tags": ["15 to 20 high-search comma-ready YouTube tags specific to this business topic"],
  "thumbnail_ideas": [
    {{"idea": "MagnatesMedia Concept 1 (0 Words)", "visual": "Full @MagnatesMedia HDR portrait + glowing eyes + iconic topic prop + overflowing stacks of green dollar bills + fiery flames", "text_overlay": "NONE (0 words — pure visual shock)"}},
    {{"idea": "MagnatesMedia Concept 2 (1 Word Red Stamp)", "visual": "Conspiracy corkboard + red string + stressed owner holding cash/invoices", "text_overlay": "1 bold white-on-red stamp word e.g. BROKE / TRAP"}},
    {{"idea": "MagnatesMedia Concept 3 (Jagged Split)", "visual": "50/50 electric cyan vs crimson split with red ! warning icon and cash foreground", "text_overlay": "Red ! icon + brand/prop only"}}
  ]
}}"""
        try:
            seo_data = parse_json_lenient(call_gemini(api_key, prompt, json_mode=True))
        except Exception as e:
            print(f"[seo] Gemini SEO fallback ({e})")

    if not isinstance(seo_data, dict):
        words_clean = [re.sub(r"[^a-zA-Z0-9$]", "", w) for w in title.split() if len(w) > 3][:4]
        kw = ", ".join(words_clean) if words_clean else "business economics"
        seo_data = {
            "alt_titles": [
                title,
                f"The Brutal Truth About {title}",
                f"Why Most Owners Lose Money: {title}",
                f"Inside the Real Math Behind {title}",
                f"The Hidden Cash Flow Trap in {title}",
            ],
            "description_hook": f"On the surface, {title} looks hugely profitable. But once you inspect the hidden margins, financing, and fixed overhead, the real cash math tells a completely different story.",
            "description_body": "In this documentary breakdown, we trace every dollar from top-line sales through direct costs, invisible carrying expenses, and debt obligations to reveal what actually stays in the owner's pocket.",
            "hashtags": ["#BusinessEconomics", "#Finance", "#MoneyMechanics", "#Entrepreneurship", "#UnitEconomics"],
            "tags": [title, kw, "business economics", "unit economics", "why businesses fail", "cash flow breakdown", "finance documentary", "profit margin explained", "small business math", "owner income reality"],
            "thumbnail_ideas": [
                {"idea": "Split Shock Contrast", "visual": "Shocked owner in moody business setting with green sales vs red unpaid invoices", "text_overlay": "LOOKS RICH -> BROKE?"},
                {"idea": "Strikethrough Lie vs Truth", "visual": "Stressed owner holding ledger with giant red slash through top-line revenue", "text_overlay": "REAL PROFIT?"},
                {"idea": "The Hidden Drain", "visual": "Empty showroom/store at night with red glowing debt numbers", "text_overlay": "WHERE CASH GOES"},
            ],
        }

    alt_t = "\n".join(f"  {i+1}. {x}" for i, x in enumerate(seo_data.get("alt_titles", [])))
    hashtags = " ".join(seo_data.get("hashtags", []))
    tags_csv = ", ".join(seo_data.get("tags", []))
    ideas = "\n".join(
        f"  - {it.get('idea')}: {it.get('visual')} | Text: [{it.get('text_overlay')}]"
        for it in seo_data.get("thumbnail_ideas", [])
    )

    return f"""============================================================
PRIMARY YOUTUBE TITLE
============================================================
{title}

ALTERNATIVE HIGH-CTR TITLES:
{alt_t}

============================================================
COPY-PASTE YOUTUBE DESCRIPTION
============================================================
{seo_data.get('description_hook', '')}

{seo_data.get('description_body', '')}

TIMESTAMPS:
{chapters_block}

{hashtags}

DISCLAIMER:
Illustrative financial models shown in this documentary break down unit economics conceptually. Always verify tax, legal, and regional figures locally.

============================================================
YOUTUBE TAGS (COPY-PASTE)
============================================================
{tags_csv}

============================================================
HIGH-CTR THUMBNAIL IDEAS FOR THIS VIDEO
============================================================
{ideas}
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--parts-dir", required=True)
    ap.add_argument("--out-mp4", required=True)
    ap.add_argument("--seo-out", default="")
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
        "-c:v", "libx264", "-crf", "23", "-preset", "faster", "-pix_fmt", "yuv420p", "-tune", "animation",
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

    sb = json.loads((wdir / "storyboard.json").read_text(encoding="utf-8"))
    ch_times = json.loads((wdir / "audio" / "chapters_times.json").read_text(encoding="utf-8"))
    chap_lines = [f"{fmt_ts(c['start'])} {c['chapter_label']}" for c in ch_times]
    script_path = wdir / "script.txt"
    script_text = script_path.read_text(encoding="utf-8", errors="ignore") if script_path.exists() else ""

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    seo_text = build_seo_package(sb.get("title", "Documentary"), script_text, chap_lines, api_key)
    seo_path = Path(args.seo_out) if args.seo_out else (out_mp4.parent / "youtube_seo_description.txt")
    seo_path.write_text(seo_text, encoding="utf-8")
    print(f"[assemble] Complete -> {out_mp4} + {seo_path} ({out_mp4.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
