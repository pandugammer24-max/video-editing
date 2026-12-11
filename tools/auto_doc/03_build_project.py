"""Build full HyperFrames project (1080p or 720p @ 30fps) with 2D SVG editorial scenes,
data-viz beats, 1-line emerald captions, carved BGM + spaced SFX, and split parallel parts.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from svg_scenes import animate_svg_scene_js, render_svg_scene


def find_phrase_time(words: list[dict], phrase: str, ch_start: float, ch_end: float, fallback: float) -> float:
    tokens = [re.sub(r"[^a-z0-9]", "", t.lower()) for t in phrase.split() if t.strip()]
    if not tokens:
        return fallback
    sliced = [w for w in words if ch_start <= w["t0"] <= ch_end]
    norm_words = [re.sub(r"[^a-z0-9]", "", w["w"].lower()) for w in sliced]
    for i in range(len(norm_words) - len(tokens) + 1):
        if norm_words[i : i + len(tokens)] == tokens:
            return sliced[i]["t0"]
    # Try single anchor token
    for t in tokens:
        if len(t) >= 4:
            for i, nw in enumerate(norm_words):
                if t == nw:
                    return sliced[i]["t0"]
    return fallback


def group_captions(words: list[dict], ch_start: float, ch_end: float, max_words: int = 5) -> list[dict]:
    sliced = [w for w in words if ch_start - 0.05 <= w["t0"] < ch_end]
    groups = []
    cur = []
    for w in sliced:
        cur.append(w)
        ends_sent = w["w"].endswith((".", "!", "?", ",")) and len(cur) >= 3
        if len(cur) >= max_words or ends_sent:
            groups.append({"t0": round(max(0.0, cur[0]["t0"] - ch_start), 3), "t1": round(max(0.1, cur[-1]["t1"] - ch_start), 3), "words": cur})
            cur = []
    if cur:
        groups.append({"t0": round(max(0.0, cur[0]["t0"] - ch_start), 3), "t1": round(max(0.1, cur[-1]["t1"] - ch_start), 3), "words": cur})
    return groups


def build_caption_html(cap_id: str, ch_dur: float, groups: list[dict], width: int, height: int) -> str:
    font_sz = 42 if width >= 1920 else 31
    bottom_px = 88 if width >= 1920 else 58
    spans_html = []
    js_events = []
    for gi, g in enumerate(groups):
        row = []
        for wi, w in enumerate(g["words"]):
            wid = f"{cap_id}_w_{gi}_{wi}"
            wt = html.escape(w["w"])
            row.append(f'<span id="{wid}" class="cw">{wt}</span>')
        line_id = f"{cap_id}_l_{gi}"
        spans_html.append(f'<div id="{line_id}" class="cap-line">{" ".join(row)}</div>')
        start_t = g["t0"]
        end_t = max(start_t + 0.18, g["t1"])
        js_events.append(f'tl.set("#{line_id}", {{ opacity: 1 }}, {start_t:.3f});')
        prev_wid = None
        for wi, w in enumerate(g["words"]):
            wid = f"{cap_id}_w_{gi}_{wi}"
            w_t = round(max(0.0, w["t0"] - g["words"][0]["t0"] + start_t), 3)
            if prev_wid:
                js_events.append(f'tl.set("#{prev_wid}", {{ color: "#FFFFFF" }}, {w_t:.3f});')
            js_events.append(f'tl.set("#{wid}", {{ color: "#22C55E" }}, {w_t:.3f});')
            prev_wid = wid
        js_events.append(f'tl.set("#{line_id}", {{ opacity: 0 }}, {end_t:.3f});')

    return f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" />
<link rel="stylesheet" href="../assets/fonts/fonts.css" />
<script src="../assets/vendor/gsap.min.js"></script>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{ width: {width}px; height: {height}px; overflow: hidden; background: transparent; }}
  .cap-wrap {{
    position: absolute; left: 0; right: 0; bottom: {bottom_px}px;
    display: flex; justify-content: center; pointer-events: none;
  }}
  .cap-line {{
    position: absolute; bottom: 0;
    opacity: 0; white-space: nowrap;
    font-family: 'Inter', sans-serif; font-weight: 700; font-size: {font_sz}px;
    color: #FFFFFF;
    background: rgba(14, 16, 20, 0.86);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 10px;
    padding: 8px 20px;
    text-shadow: 0 2px 10px rgba(0,0,0,0.9);
    box-shadow: 0 10px 26px rgba(0,0,0,0.6);
  }}
  .cw {{ color: #FFFFFF; }}
</style></head>
<body>
<div id="root" data-composition-id="{cap_id}" data-start="0" data-duration="{ch_dur:.2f}" data-width="{width}" data-height="{height}" data-fps="30">
  <div class="cap-wrap">
    {"".join(spans_html)}
  </div>
</div>
<script>
(function() {{
  const tl = gsap.timeline({{ paused: true }});
  tl.to({{}}, {{ duration: {ch_dur:.2f} }}, 0);
  {" ".join(js_events)}
  window.__timelines = window.__timelines || {{}};
  window.__timelines["{cap_id}"] = tl;
}})();
</script>
</body></html>"""


def build_chapter_html(
    ch_sb: dict,
    ch_time: dict,
    words: list[dict],
    total_dur: float,
    width: int,
    height: int,
) -> tuple[str, list[dict]]:
    cid = f"ch{ch_sb['index']:02d}"
    ch_start = ch_time["start"]
    ch_end = ch_time["end"]
    ch_dur = round(max(4.0, ch_end - ch_start), 2)

    scale = width / 1280.0
    preset = ch_sb.get("svg_preset", "desk_audit")
    svg_art = render_svg_scene(preset, uid=cid)
    beats = ch_sb.get("beats") or []

    # Fullscreen 2D animated scene first; only pop concise number/comparison beats when needed
    sfx_events = [{"t": round(ch_start + 0.05, 2), "kind": "whoosh"}]
    cards_html = []
    anim_js = [f'tl.fromTo("#{cid}-prog", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {ch_dur:.2f}, ease: "none" }}, 0);']
    anim_js.append(f'tl.fromTo("#{cid}-art", {{ scale: 1.0, x: 0 }}, {{ scale: 1.05, x: -12, duration: {ch_dur:.2f}, ease: "none" }}, 0);')
    anim_js.extend(animate_svg_scene_js(preset, cid, ch_dur))

    slot_count = max(1, len(beats))
    prev_loc = -6.0
    prev_card_id = None
    prev_hold_end = None
    for bi, beat in enumerate(beats):
        headline_txt = str(beat.get("headline", "")).strip()
        if not headline_txt and not beat.get("bar_compare"):
            continue
        fallback = ch_start + (ch_dur * bi / slot_count) + 0.6
        t_abs = find_phrase_time(words, beat.get("cue_phrase", ""), ch_start, ch_end, fallback)
        t_loc = round(max(0.4, min(ch_dur - 2.2, t_abs - ch_start)), 2)
        if bi > 0 and t_loc - prev_loc < 3.0:
            t_loc = round(min(ch_dur - 1.6, prev_loc + 3.2), 2)
        if t_loc >= ch_dur - 1.0:
            continue
        prev_loc = t_loc

        accent = beat.get("accent", "green")
        col_map = {"green": "#22C55E", "red": "#E5484D", "blue": "#60A5FA"}
        col = col_map.get(accent, "#22C55E")
        card_id = f"{cid}_card_{bi}"

        strike_html = ""
        if beat.get("strike_old"):
            strike_html = f'<div class="strike-old">{html.escape(str(beat["strike_old"]))}<span class="slash"></span></div>'

        bars_html = ""
        if beat.get("bar_compare"):
            rows = []
            for b in beat["bar_compare"]:
                bc = col_map.get(b.get("accent", "green"), "#22C55E")
                pct = max(5, min(100, int(b.get("pct", 50))))
                rows.append(
                    f'<div class="brow"><div class="bhdr"><span class="bl">{html.escape(b["label"])}</span>'
                    f'<span class="bv" style="color:{bc};">{html.escape(b["value_text"])}</span></div>'
                    f'<div class="btrack"><div class="bfill" style="width:{pct}%; background:{bc};"></div></div></div>'
                )
            bars_html = f'<div class="bars-wrap">{"".join(rows)}</div>'

        tag_txt = html.escape(str(beat.get("tag", "")).strip()[:28])
        tag_html = f'<div class="pill" style="color:{col}; border-color:{col};">{tag_txt}</div>' if tag_txt else ""

        cards_html.append(f"""
        <div id="{card_id}" class="kpi-card" style="border-left: 5px solid {col};">
          {tag_html}
          {strike_html}
          <div class="headline">{html.escape(headline_txt)}</div>
          {bars_html}
        </div>""")

        # Guarantee previous card hides cleanly BEFORE next card occupies the same grid slot
        if prev_card_id and prev_hold_end is not None:
            cutoff = round(min(prev_hold_end, t_loc - 0.28), 2)
            anim_js.append(f'tl.to("#{prev_card_id}", {{ opacity: 0, y: -10, duration: 0.22, ease: "power2.in" }}, {cutoff:.2f});')
            anim_js.append(f'tl.set("#{prev_card_id}", {{ visibility: "hidden" }}, {t_loc:.2f});')

        anim_js.append(f'tl.set("#{card_id}", {{ visibility: "visible" }}, {t_loc:.2f});')
        anim_js.append(f'tl.fromTo("#{card_id}", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.3, ease: "power2.out" }}, {t_loc:.2f});')
        prev_card_id = card_id
        prev_hold_end = round(min(ch_dur - 0.35, t_loc + 4.4), 2)
        sfx_events.append({"t": round(ch_start + t_loc, 2), "kind": "pop" if accent == "red" else "ding"})

    if prev_card_id and prev_hold_end is not None:
        anim_js.append(f'tl.to("#{prev_card_id}", {{ opacity: 0, y: -10, duration: 0.25, ease: "power2.in" }}, {prev_hold_end:.2f});')
        anim_js.append(f'tl.set("#{prev_card_id}", {{ visibility: "hidden" }}, {min(ch_dur - 0.05, prev_hold_end + 0.26):.2f});')

    status = html.escape(ch_sb.get("scenario_status", "HYPOTHETICAL"))
    # Show tiny non-intrusive badge briefly only on DOCUMENTED CASE segments (zero permanent clutter)
    status_html = ""
    if "DOCUMENTED" in status.upper():
        status_html = f'<div id="{cid}-badge" class="doc-badge" data-layout-ignore="true">{status}</div>'
        anim_js.append(f'tl.fromTo("#{cid}-badge", {{ opacity: 0 }}, {{ opacity: 0.9, duration: 0.3 }}, 0.3);')
        anim_js.append(f'tl.to("#{cid}-badge", {{ opacity: 0, duration: 0.3 }}, {min(3.5, ch_dur - 0.5):.2f});')

    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" />
<link rel="stylesheet" href="../assets/fonts/fonts.css" />
<script src="../assets/vendor/gsap.min.js"></script>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{
    width: {width}px; height: {height}px; overflow: hidden;
    background: #0E1014; color: #FFFFFF; font-family: 'Inter', sans-serif;
  }}
  .stage {{ position: relative; width: {width}px; height: {height}px; overflow: hidden; transform-origin: top left; }}
  .grid {{
    position: absolute; inset: 0;
    background-image: linear-gradient(rgba(255,255,255,0.025) 1px, transparent 1px),
                      linear-gradient(90deg, rgba(255,255,255,0.025) 1px, transparent 1px);
    background-size: {int(48*scale)}px {int(48*scale)}px;
  }}
  .art-side {{ position: absolute; left: 0; top: 0; width: 78%; height: 100%; overflow: hidden; }}
  .art-fade {{
    position: absolute; inset: 0;
    background: linear-gradient(90deg, rgba(14,16,20,0) 48%, rgba(14,16,20,0.86) 82%, #0E1014 100%);
  }}
  .hud-right {{
    position: absolute; right: {int(64*scale)}px; top: 50%; transform: translateY(-54%);
    width: {int(460*scale)}px; display: grid; z-index: 5; pointer-events: none;
  }}
  .kpi-card {{
    grid-area: 1 / 1; opacity: 0; visibility: hidden; overflow: hidden;
    background: rgba(21, 25, 34, 0.94); border: 1px solid rgba(255,255,255,0.14);
    border-radius: {int(12*scale)}px; padding: {int(24*scale)}px;
    box-shadow: 0 18px 42px rgba(0,0,0,0.68);
  }}
  .doc-badge {{
    position: absolute; left: {int(58*scale)}px; top: {int(44*scale)}px; opacity: 0; z-index: 8;
    font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: {int(15*scale)}px;
    padding: 5px 12px; border-radius: 6px; background: rgba(14,16,20,0.85);
    border: 1px solid rgba(96,165,250,0.5); color: #93C5FD; letter-spacing: 1.5px;
  }}
  .pill {{
    display: inline-block; font-family: 'JetBrains Mono', monospace; font-weight: 700;
    font-size: {int(19*scale)}px; letter-spacing: 2px;
    border: 1.5px solid; border-radius: 5px; padding: 3px 10px; margin-bottom: {int(10*scale)}px;
  }}
  .strike-old {{
    position: relative; display: inline-block; margin-bottom: 6px; margin-right: 12px;
    font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(30*scale)}px; color: #94A3B8;
  }}
  .strike-old .slash {{
    position: absolute; left: -4px; right: -4px; top: 50%; height: {max(3, int(4*scale))}px;
    background: #E5484D; transform: rotate(-4deg);
  }}
  .headline {{
    font-family: 'Montserrat', sans-serif; font-weight: 900;
    font-size: {int(48*scale)}px; line-height: 1.04; color: #FFFFFF; letter-spacing: -1.5px;
  }}
  .bars-wrap {{ margin-top: {int(14*scale)}px; display: flex; flex-direction: column; gap: {int(10*scale)}px; }}
  .bhdr {{ display: flex; justify-content: space-between; font-family: 'JetBrains Mono', monospace; font-size: {int(19*scale)}px; font-weight: 700; margin-bottom: 4px; }}
  .btrack {{ height: {int(12*scale)}px; background: #0B0D11; border-radius: 6px; overflow: hidden; }}
  .bfill {{ height: 100%; border-radius: 6px; }}
  .progress-bar {{ position: absolute; left: {int(58*scale)}px; right: {int(58*scale)}px; top: {int(22*scale)}px; height: 4px; background: rgba(255,255,255,0.12); border-radius: 2px; z-index: 10; }}
  .progress-fill {{ width: 100%; height: 100%; background: #22C55E; transform-origin: left center; transform: scaleX(0); }}
</style></head>
<body>
<div id="root" data-composition-id="{cid}" data-start="0" data-duration="{ch_dur:.2f}" data-width="{width}" data-height="{height}" data-fps="30">
  <div class="stage">
    <div class="grid" data-layout-ignore="true"></div>
    <div id="{cid}-art" class="art-side" data-layout-allow-overflow="true">{svg_art}</div>
    <div class="art-fade" data-layout-ignore="true"></div>
    {status_html}
    <div class="hud-right">
      {"".join(cards_html)}
    </div>
    <div class="progress-bar" data-layout-ignore="true"><div id="{cid}-prog" class="progress-fill"></div></div>
  </div>
</div>
<script>
(function() {{
  const tl = gsap.timeline({{ paused: true }});
  {" ".join(anim_js)}
  window.__timelines = window.__timelines || {{}};
  window.__timelines["{cid}"] = tl;
}})();
</script>
</body></html>"""
    return doc, sfx_events


def build_master_audio(voice_wav: Path, bgm_src: Path, sfx_dir: Path, sfx_events: list[dict], out_wav: Path, total_dur: float) -> None:
    """Loop BGM, sidechain duck under VO cleanly via FFmpeg, and overlay spaced SFX."""
    clean_sfx = []
    last_t = -9.0
    for ev in sorted(sfx_events, key=lambda x: x["t"]):
        if ev["t"] - last_t >= 0.45 and ev["t"] < total_dur - 1.0:
            clean_sfx.append(ev)
            last_t = ev["t"]
    clean_sfx = clean_sfx[:48]

    bgm_ducked = out_wav.with_name("bgm_ducked.wav")
    subprocess.run([
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-i", str(bgm_src),
        "-i", str(voice_wav),
        "-filter_complex",
        f"[0:a]atrim=0:{total_dur:.2f},aresample=48000,aformat=channel_layouts=stereo,volume=-17dB,afade=t=in:st=0:d=0.6,afade=t=out:st={max(0.5, total_dur-1.8):.2f}:d=1.8[bg];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[vo_sc][vo_main];"
        "[bg][vo_sc]sidechaincompress=threshold=0.018:ratio=8:attack=25:release=380:makeup=1[bgd];"
        "[vo_main][bgd]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0[out]",
        "-map", "[out]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(bgm_ducked),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if not clean_sfx:
        shutil.copy2(bgm_ducked, out_wav)
        return

    cmd = ["ffmpeg", "-y", "-i", str(bgm_ducked)]
    filters = []
    mix_labels = ["[0:a]"]
    valid_idx = 1
    for ev in clean_sfx:
        sf_path = sfx_dir / f"{ev['kind']}.mp3"
        if not sf_path.exists():
            continue
        cmd.extend(["-i", str(sf_path)])
        delay_ms = int(ev["t"] * 1000)
        lbl = f"[s{valid_idx}]"
        filters.append(f"[{valid_idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.12,adelay={delay_ms}|{delay_ms}{lbl}")
        mix_labels.append(lbl)
        valid_idx += 1

    if valid_idx == 1:
        shutil.copy2(bgm_ducked, out_wav)
        return

    filters.append(f"{''.join(mix_labels)}amix=inputs={valid_idx}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.2:LRA=7[final]")
    cmd.extend(["-filter_complex", ";".join(filters), "-map", "[final]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(out_wav)])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[audio] Master audio ready ({len(clean_sfx)} SFX cues, carved BGM + VO) -> {out_wav}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--resolution", choices=["1080p", "720p"], default="1080p")
    args = ap.parse_args()

    wdir = Path(args.work_dir).resolve()
    root = Path(args.root).resolve()
    width, height = (1920, 1080) if args.resolution == "1080p" else (1280, 720)

    sb = json.loads((wdir / "storyboard.json").read_text(encoding="utf-8"))
    words = json.loads((wdir / "audio" / "words_tight.json").read_text(encoding="utf-8"))
    ch_times = json.loads((wdir / "audio" / "chapters_times.json").read_text(encoding="utf-8"))
    total_dur = round(ch_times[-1]["end"], 2)

    proj = wdir / "project"
    comp = proj / "compositions"
    assets = proj / "assets"
    comp.mkdir(parents=True, exist_ok=True)
    (assets / "fonts").mkdir(parents=True, exist_ok=True)
    (assets / "vendor").mkdir(parents=True, exist_ok=True)

    # Copy bundled local fonts & gsap so cloud renders stay 100% deterministic offline
    src_fonts = root / "assets" / "fonts"
    if src_fonts.exists():
        shutil.copytree(src_fonts, assets / "fonts", dirs_exist_ok=True)
    src_gsap = root / "assets" / "vendor" / "gsap.min.js"
    if src_gsap.exists():
        shutil.copy2(src_gsap, assets / "vendor" / "gsap.min.js")

    (proj / "package.json").write_text('{"name":"doc-project","private":true,"type":"module"}\n', encoding="utf-8")
    (proj / "hyperframes.json").write_text('{"paths":{"blocks":"compositions","assets":"assets"}}\n', encoding="utf-8")

    sfx_all = []
    part_manifest = []
    time_by_idx = {c["index"]: c for c in ch_times}

    for ch in sb["chapters"]:
        idx = ch["index"]
        ct = time_by_idx[idx]
        ch_dur = round(max(4.0, ct["end"] - ct["start"]), 2)
        ch_html, evs = build_chapter_html(ch, ct, words, total_dur, width, height)
        sfx_all.extend(evs)
        groups = group_captions(words, ct["start"], ct["end"])
        cap_html = build_caption_html(f"cap{idx:02d}", ch_dur, groups, width, height)

        (comp / f"ch{idx:02d}.html").write_text(ch_html, encoding="utf-8")
        (comp / f"cap{idx:02d}.html").write_text(cap_html, encoding="utf-8")

        # Standalone per-chapter HyperFrames directory for parallel GitHub matrix rendering
        part_idx = f"part_{idx:02d}"
        part_dir = wdir / "parts" / part_idx
        (part_dir / "compositions").mkdir(parents=True, exist_ok=True)
        shutil.copy2(comp / f"ch{idx:02d}.html", part_dir / "compositions" / f"ch{idx:02d}.html")
        shutil.copy2(comp / f"cap{idx:02d}.html", part_dir / "compositions" / f"cap{idx:02d}.html")
        shutil.copytree(assets, part_dir / "assets", dirs_exist_ok=True)
        (part_dir / "package.json").write_text('{"name":"doc-part","private":true,"type":"module"}\n', encoding="utf-8")
        (part_dir / "hyperframes.json").write_text('{"paths":{"blocks":"compositions","assets":"assets"}}\n', encoding="utf-8")
        part_html = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" />
<link rel="stylesheet" href="assets/fonts/fonts.css" />
<script src="assets/vendor/gsap.min.js"></script>
<style>*{{margin:0;padding:0;}} html,body,#root{{width:{width}px;height:{height}px;overflow:hidden;background:#0E1014;}}</style>
</head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{ch_dur:.2f}" data-width="{width}" data-height="{height}" data-fps="30">
  <div id="ch{idx:02d}" class="clip" data-composition-src="compositions/ch{idx:02d}.html" data-composition-id="ch{idx:02d}" data-start="0" data-duration="{ch_dur:.2f}" data-track-index="1" style="position:absolute;inset:0;z-index:1;"></div>
  <div id="cap{idx:02d}" class="clip" data-composition-src="compositions/cap{idx:02d}.html" data-composition-id="cap{idx:02d}" data-start="0" data-duration="{ch_dur:.2f}" data-track-index="2" style="position:absolute;inset:0;z-index:10;"></div>
</div>
<script>window.__timelines=window.__timelines||{{}};window.__timelines["main"]=gsap.timeline({{paused:true}});</script>
</body></html>"""
        (part_dir / "index.html").write_text(part_html, encoding="utf-8")
        part_manifest.append({"part": part_idx, "dir": f"parts/{part_idx}", "duration": ch_dur})

    # Master audio wav (VO + carved BGM + spaced SFX)
    master_wav = wdir / "audio" / "master_audio.wav"
    bgm_src = root / "assets" / "bgm" / "track.mp3"
    sfx_dir = root / "sfx"
    build_master_audio(wdir / "audio" / "voice_tight.wav", bgm_src, sfx_dir, sfx_all, master_wav, total_dur)

    # Main full index.html (compatible with single-machine render too)
    clips_html = []
    for ch in sb["chapters"]:
        idx = ch["index"]
        ct = time_by_idx[idx]
        dur = round(max(4.0, ct["end"] - ct["start"]), 2)
        clips_html.append(f'<div id="ch{idx:02d}" class="clip" data-composition-src="compositions/ch{idx:02d}.html" data-composition-id="ch{idx:02d}" data-start="{ct["start"]:.2f}" data-duration="{dur:.2f}" data-track-index="1" style="position:absolute;inset:0;z-index:1;"></div>')
        clips_html.append(f'<div id="cap{idx:02d}" class="clip" data-composition-src="compositions/cap{idx:02d}.html" data-composition-id="cap{idx:02d}" data-start="{ct["start"]:.2f}" data-duration="{dur:.2f}" data-track-index="2" style="position:absolute;inset:0;z-index:10;"></div>')

    index_html = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" />
<link rel="stylesheet" href="assets/fonts/fonts.css" />
<script src="assets/vendor/gsap.min.js"></script>
<style>*{{margin:0;padding:0;}} html,body,#root{{width:{width}px;height:{height}px;overflow:hidden;background:#0E1014;}}</style>
</head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total_dur:.2f}" data-width="{width}" data-height="{height}" data-fps="30">
  {"".join(clips_html)}
</div>
<script>window.__timelines=window.__timelines||{{}};window.__timelines["main"]=gsap.timeline({{paused:true}});</script>
</body></html>"""
    (proj / "index.html").write_text(index_html, encoding="utf-8")
    (wdir / "parts_manifest.json").write_text(json.dumps(part_manifest, indent=2), encoding="utf-8")
    print(f"[build] Project ready ({width}x{height} @ 30fps, {len(part_manifest)} parallel parts) -> {proj}")


if __name__ == "__main__":
    main()
