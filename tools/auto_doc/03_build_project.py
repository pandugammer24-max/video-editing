"""Build high-pace HyperFrames documentary project (1080p or 720p @ 30fps)
switching visuals every 3-4 seconds across bespoke 2D illustrations, animated charts,
split comparisons, ledgers, kinetic stat slams, 1-line emerald captions, and SFX+BGM.
"""

from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
from pathlib import Path

from svg_scenes import animate_svg_scene_js, render_svg_scene
from stickman_scenes import build_stickman_chapter_html


ACCENT_COL = {
    "green": "#22C55E",
    "red": "#E5484D",
    "blue": "#60A5FA",
}


def group_captions(words: list[dict], ch_start: float, ch_end: float, max_words: int = 5) -> list[dict]:
    sliced = [w for w in words if ch_start - 0.05 <= w["t0"] < ch_end]
    groups = []
    cur = []
    for w in sliced:
        cur.append(w)
        ends_sent = w["w"].endswith((".", "!", "?", ",")) and len(cur) >= 3
        if len(cur) >= max_words or ends_sent:
            groups.append({
                "t0": round(max(0.0, cur[0]["t0"] - ch_start), 3),
                "t1": round(max(0.1, cur[-1]["t1"] - ch_start), 3),
                "words": cur,
            })
            cur = []
    if cur:
        groups.append({
            "t0": round(max(0.0, cur[0]["t0"] - ch_start), 3),
            "t1": round(max(0.1, cur[-1]["t1"] - ch_start), 3),
            "words": cur,
        })
    return groups


def build_caption_html(cap_id: str, ch_dur: float, groups: list[dict], width: int, height: int) -> str:
    font_sz = 42 if width >= 1920 else 30
    bottom_px = 88 if width >= 1920 else 56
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
        if gi + 1 < len(groups):
            next_t0 = groups[gi + 1]["t0"]
            if next_t0 > start_t + 0.04:
                end_t = min(end_t, round(next_t0 - 0.01, 3))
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
    background: rgba(14, 16, 20, 0.88);
    border: 1px solid rgba(255, 255, 255, 0.15);
    border-radius: 10px;
    padding: 8px 20px;
    text-shadow: 0 2px 10px rgba(0,0,0,0.92);
    box-shadow: 0 10px 26px rgba(0,0,0,0.65);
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


def _render_backdrop(art_file: str, uid: str, fallback_svg: str, blur: bool = False) -> str:
    cls = "bg-blur" if blur else "bg-art"
    if art_file:
        safe_url = html.escape(art_file, quote=True)
        return f'<div id="{uid}-img" class="{cls}" style="background-image:url(\'../assets/art/{safe_url}\');" data-layout-ignore="true"></div>'
    return f'<div id="{uid}-img" class="{cls}" data-layout-ignore="true">{fallback_svg}</div>'


def build_chapter_html(
    ch_sb: dict,
    ch_time: dict,
    shots_in_ch: list[dict],
    width: int,
    height: int,
    has_art_dir: bool,
) -> tuple[str, list[dict], set[str]]:
    cid = f"ch{ch_sb['index']:02d}"
    ch_start = float(ch_time["start"])
    ch_end = float(ch_time["end"])
    ch_dur = round(max(3.5, ch_end - ch_start), 2)
    scale = width / 1280.0

    sfx_events: list[dict] = [{"t": round(ch_start + 0.05, 2), "kind": "whoosh"}]
    anim_js = [f'tl.fromTo("#{cid}-prog", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {ch_dur:.2f}, ease: "none" }}, 0);']
    shot_divs: list[str] = []
    used_art: set[str] = set()

    if not shots_in_ch:
        shots_in_ch = [{
            "id": 0, "start": ch_start, "end": ch_end, "dur": ch_dur,
            "shot_type": "ai_wide_pan", "accent": "green",
            "tag": "OVERVIEW", "hero": ch_sb.get("chapter_label", "")[:24],
            "art_file": "", "trans": "cut",
        }]

    fallback_preset = ch_sb.get("svg_preset", "desk_audit")
    prev_sid = None
    last_whoosh_abs = ch_start

    for si, sh in enumerate(shots_in_ch):
        s0 = round(max(0.0, float(sh["start"]) - ch_start), 3)
        s1 = round(min(ch_dur, float(sh["end"]) - ch_start), 3)
        if si == len(shots_in_ch) - 1:
            s1 = ch_dur
        sd = round(max(0.8, s1 - s0), 3)

        sid = f"{cid}_s{si}"
        stype = sh.get("shot_type", "ai_wide_pan")
        accent = sh.get("accent", "green")
        col = ACCENT_COL.get(accent, "#22C55E")
        tag = html.escape(str(sh.get("tag", "KEY DATA"))[:20])
        hero = html.escape(str(sh.get("hero", ""))[:32])
        art_file = str(sh.get("art_file", "")) if has_art_dir else ""
        if art_file:
            used_art.add(art_file)
        fb_svg = render_svg_scene(fallback_preset, uid=sid)

        if prev_sid:
            anim_js.append(f'tl.set("#{prev_sid}", {{ opacity: 0, visibility: "hidden" }}, {s0:.3f});')
        anim_js.append(f'tl.set("#{sid}", {{ visibility: "visible", opacity: 1 }}, {s0:.3f});')

        tr = sh.get("trans", "cut")
        if tr == "slide_left":
            anim_js.append(f'tl.fromTo("#{sid}", {{ x: {int(64*scale)}, opacity: 0.25 }}, {{ x: 0, opacity: 1, duration: 0.22, ease: "power3.out" }}, {s0:.3f});')
        elif tr == "zoom_in":
            anim_js.append(f'tl.fromTo("#{sid}", {{ scale: 1.06, opacity: 0.35 }}, {{ scale: 1.0, opacity: 1, duration: 0.24, ease: "power2.out" }}, {s0:.3f});')
        elif tr == "wipe_up":
            anim_js.append(f'tl.fromTo("#{sid}", {{ y: {int(42*scale)}, opacity: 0.25 }}, {{ y: 0, opacity: 1, duration: 0.22, ease: "power3.out" }}, {s0:.3f});')

        abs_t = round(ch_start + s0, 2)
        if stype in ("stat_slam", "split_compare"):
            sfx_events.append({"t": abs_t, "kind": "pop" if accent == "red" else "ding"})
        elif stype == "ledger_receipt":
            sfx_events.append({"t": abs_t, "kind": "typing"})
        elif stype == "bar_waterfall":
            sfx_events.append({"t": abs_t, "kind": "click"})
        elif abs_t - last_whoosh_abs >= 3.2:
            sfx_events.append({"t": abs_t, "kind": "whoosh"})
            last_whoosh_abs = abs_t

        hero_pill = ""
        if hero and art_file:
            anim_js.append(f'tl.fromTo("#{sid}-pill", {{ scale: 0.85, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.28, ease: "back.out(1.5)" }}, {s0 + 0.35:.3f});')
            tag_el = f'<span class="ptag" style="color:{col}; font-size:{int(19*scale)}px;">{tag}</span>' if tag else ""
            hero_pill = f'<div id="{sid}-pill" class="corner-pill" style="border-left: 5px solid {col};">{tag_el}<span class="psub" style="font-size:{int(26*scale)}px;">{hero}</span></div>'

        inner = ""
        if stype == "ai_wide_pan" and art_file:
            bg = _render_backdrop(art_file, sid, fb_svg, blur=False)
            drift_x = -24 if si % 2 == 0 else 24
            anim_js.append(f'tl.fromTo("#{sid}-img", {{ scale: 1.01, x: 0 }}, {{ scale: 1.12, x: {int(drift_x*scale)}, duration: {sd:.3f}, ease: "none" }}, {s0:.3f});')
            inner = f'{bg}<div class="vignette" data-layout-ignore="true"></div>{hero_pill}'

        elif stype == "ai_punch_crop" and art_file:
            bg = _render_backdrop(art_file, sid, fb_svg, blur=False)
            ox = -38 if si % 2 == 0 else 38
            anim_js.append(f'tl.fromTo("#{sid}-img", {{ scale: 1.24, x: {int(ox*scale)}, y: {int(-14*scale)} }}, {{ scale: 1.38, x: {int(-ox*scale)}, y: {int(12*scale)}, duration: {sd:.3f}, ease: "none" }}, {s0:.3f});')
            inner = f'{bg}<div class="vignette" data-layout-ignore="true"></div>{hero_pill}'

        elif stype in ("owner_spotlight", "ai_wide_pan", "ai_punch_crop"):
            preset_name = str(sh.get("svg_preset") or fallback_preset)
            scene_svg = render_svg_scene(preset_name, uid=sid)
            anim_js.append(f'tl.fromTo("#{sid}-stage", {{ scale: 1.0, x: 0 }}, {{ scale: 1.07, x: {int((-16 if si%2==0 else 16)*scale)}, duration: {sd:.3f}, ease: "none" }}, {s0:.3f});')
            for js_line in animate_svg_scene_js(preset_name, sid, sd):
                anim_js.append(js_line.replace(", 0);", f", {s0:.3f});").replace(", 0.3);", f", {s0 + 0.3:.3f});"))
            inner = f"""
              <div class="grid-bg" data-layout-ignore="true"></div>
              <div id="{sid}-stage" class="svg-full" data-layout-allow-overflow="true">{scene_svg}</div>
              <div class="vignette" data-layout-ignore="true"></div>"""

        elif stype == "stat_slam":
            bg = _render_backdrop(art_file, sid, fb_svg, blur=True)
            anim_js.append(f'tl.fromTo("#{sid}-card", {{ scale: 0.86, opacity: 0 }}, {{ scale: 1.0, opacity: 1, duration: 0.32, ease: "back.out(1.5)" }}, {s0 + 0.08:.3f});')
            anim_js.append(f'tl.fromTo("#{sid}-bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.55, ease: "power2.out" }}, {s0 + 0.22:.3f});')
            inner = f"""
              {bg}
              <div class="dark-scrim" data-layout-ignore="true"></div>
              <div id="{sid}-card" class="stat-center">
                <div class="stat-tag" style="color:{col}; border-color:{col};">{tag}</div>
                <div class="stat-hero" style="color:#FFFFFF;">{hero}</div>
                <div class="stat-line-bg"><div id="{sid}-bar" class="stat-line-fill" style="background:{col};"></div></div>
              </div>"""

        elif stype == "bar_waterfall":
            bg = _render_backdrop(art_file, sid, fb_svg, blur=True)
            bars = sh.get("bars") or []
            rows_html = []
            for bi, b in enumerate(bars[:3]):
                bcol = ACCENT_COL.get(b.get("accent", "green"), "#22C55E")
                pct = max(8, min(100, int(b.get("pct", 55))))
                bl = html.escape(str(b.get("label", "METRIC"))[:18])
                bv = html.escape(str(b.get("value", ""))[:18])
                bid = f"{sid}_b{bi}"
                anim_js.append(f'tl.fromTo("#{bid}", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.55, ease: "power3.out" }}, {s0 + 0.16 + bi*0.18:.3f});')
                rows_html.append(
                    f'<div class="brow"><div class="bhdr"><span>{bl}</span><span style="color:{bcol};">{bv}</span></div>'
                    f'<div class="btrack"><div id="{bid}" class="bfill" style="width:{pct}%; background:{bcol}; transform-origin:left center;"></div></div></div>'
                )
            inner = f"""
              {bg}
              <div class="dark-scrim" data-layout-ignore="true"></div>
              <div class="bars-panel">
                <div class="stat-tag" style="color:{col}; border-color:{col}; margin-bottom:{int(14*scale)}px;">{tag}</div>
                {"".join(rows_html)}
              </div>"""

        elif stype == "split_compare":
            bg = _render_backdrop(art_file, sid, fb_svg, blur=True)
            sl = sh.get("split_left") or {"label": "EXPECTED", "value": "HIGH REVENUE", "accent": "green"}
            sr = sh.get("split_right") or {"label": "REALITY", "value": "NET PRESSURE", "accent": "red"}
            lcol = ACCENT_COL.get(sl.get("accent", "green"), "#22C55E")
            rcol = ACCENT_COL.get(sr.get("accent", "red"), "#E5484D")
            anim_js.append(f'tl.fromTo("#{sid}-l", {{ x: {int(-70*scale)}, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.34, ease: "power3.out" }}, {s0 + 0.08:.3f});')
            anim_js.append(f'tl.fromTo("#{sid}-r", {{ x: {int(70*scale)}, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.34, ease: "power3.out" }}, {s0 + 0.24:.3f});')
            inner = f"""
              {bg}
              <div class="dark-scrim" data-layout-ignore="true"></div>
              <div class="split-wrap">
                <div id="{sid}-l" class="split-card" style="border-top: 6px solid {lcol};">
                  <div class="split-lbl" style="color:{lcol};">{html.escape(str(sl.get("label","LEFT"))[:18])}</div>
                  <div class="split-val">{html.escape(str(sl.get("value",""))[:24])}</div>
                </div>
                <div class="vs-badge">VS</div>
                <div id="{sid}-r" class="split-card" style="border-top: 6px solid {rcol};">
                  <div class="split-lbl" style="color:{rcol};">{html.escape(str(sr.get("label","RIGHT"))[:18])}</div>
                  <div class="split-val" style="color:{rcol};">{html.escape(str(sr.get("value",""))[:24])}</div>
                </div>
              </div>"""

        elif stype == "cash_flow_diagram":
            bg = _render_backdrop(art_file, sid, fb_svg, blur=True)
            nodes = (sh.get("flow_nodes") or [])[:3]
            while len(nodes) < 3:
                nodes.append({"title": "STEP", "val": "ACTIVE", "accent": accent})
            cols_html = []
            for ni, nd in enumerate(nodes):
                nc = ACCENT_COL.get(nd.get("accent", accent), col)
                nt = html.escape(str(nd.get("title", "NODE"))[:14])
                nv = html.escape(str(nd.get("val", ""))[:14])
                nid = f"{sid}_n{ni}"
                anim_js.append(f'tl.fromTo("#{nid}", {{ y: {int(24*scale)}, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.3, ease: "back.out(1.4)" }}, {s0 + 0.1 + ni*0.28:.3f});')
                cols_html.append(f'<div id="{nid}" class="flow-node" style="border-bottom: 5px solid {nc};"><div class="split-lbl" style="color:{nc};">{nt}</div><div class="flow-val">{nv}</div></div>')
                if ni < 2:
                    cols_html.append(f'<div class="flow-arrow" style="color:{col};">&#10142;</div>')
            inner = f"""
              {bg}
              <div class="dark-scrim" data-layout-ignore="true"></div>
              <div class="flow-wrap">
                <div class="stat-tag" style="color:{col}; border-color:{col}; margin-bottom:{int(22*scale)}px;">{tag}</div>
                <div class="flow-row">{"".join(cols_html)}</div>
              </div>"""

        elif stype == "line_trend_chart":
            bg = _render_backdrop(art_file, sid, fb_svg, blur=True)
            is_drop = accent == "red"
            pts = "30,70 150,80 280,120 410,165 560,210" if is_drop else "30,210 160,180 290,130 420,95 560,45"
            end_x, end_y = ("560", "210") if is_drop else ("560", "45")
            anim_js.append(f'tl.fromTo("#{sid}-path", {{ strokeDashoffset: 700 }}, {{ strokeDashoffset: 0, duration: 0.95, ease: "power2.out" }}, {s0 + 0.12:.3f});')
            anim_js.append(f'tl.fromTo("#{sid}-dot", {{ scale: 0, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.25, ease: "back.out(1.8)" }}, {s0 + 0.95:.3f});')
            inner = f"""
              {bg}
              <div class="dark-scrim" data-layout-ignore="true"></div>
              <div class="chart-panel">
                <div class="chart-hdr"><span class="stat-tag" style="color:{col}; border-color:{col}; margin:0;">{tag}</span><span class="chart-hero" style="color:{col};">{hero}</span></div>
                <svg viewBox="0 0 600 240" class="trend-svg">
                  <line x1="20" y1="60" x2="580" y2="60" stroke="rgba(255,255,255,0.08)" stroke-width="1.5"/>
                  <line x1="20" y1="125" x2="580" y2="125" stroke="rgba(255,255,255,0.08)" stroke-width="1.5"/>
                  <line x1="20" y1="190" x2="580" y2="190" stroke="rgba(255,255,255,0.08)" stroke-width="1.5"/>
                  <polyline id="{sid}-path" fill="none" stroke="{col}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="700" stroke-dashoffset="700" points="{pts}"/>
                  <circle id="{sid}-dot" cx="{end_x}" cy="{end_y}" r="11" fill="{col}" stroke="#0E1014" stroke-width="4" opacity="0"/>
                </svg>
              </div>"""

        elif stype == "timeline_step":
            bg = _render_backdrop(art_file, sid, fb_svg, blur=True)
            steps = (sh.get("steps") or [])[:3]
            while len(steps) < 3:
                steps.append({"title": "STEP", "sub": hero or "ACTION"})
            st_html = []
            for ti, st in enumerate(steps):
                tid = f"{sid}_t{ti}"
                anim_js.append(f'tl.fromTo("#{tid}", {{ scale: 0.9, opacity: 0.18 }}, {{ scale: 1, opacity: 1, duration: 0.3, ease: "power2.out" }}, {s0 + 0.1 + ti*0.38:.3f});')
                st_html.append(
                    f'<div id="{tid}" class="step-box" style="border-top:5px solid {col};">'
                    f'<div class="step-num" style="color:{col};">0{ti+1}</div>'
                    f'<div class="step-t">{html.escape(str(st.get("title","STEP"))[:14])}</div>'
                    f'<div class="step-s">{html.escape(str(st.get("sub",""))[:18])}</div></div>'
                )
            inner = f"""
              {bg}
              <div class="dark-scrim" data-layout-ignore="true"></div>
              <div class="steps-wrap">{"".join(st_html)}</div>"""

        else:  # ledger_receipt
            bg = _render_backdrop(art_file, sid, fb_svg, blur=False)
            rows = sh.get("receipt_rows") or [{"k": "LINE ITEM", "v": hero or "ACTIVE"}]
            r_html = "".join(
                f'<div class="rrow"><span class="rk">{html.escape(str(r.get("k","ITEM"))[:16])}</span>'
                f'<span class="rv">{html.escape(str(r.get("v",""))[:16])}</span></div>'
                for r in rows[:3]
            )
            anim_js.append(f'tl.fromTo("#{sid}-img", {{ scale: 1.02 }}, {{ scale: 1.09, duration: {sd:.3f}, ease: "none" }}, {s0:.3f});')
            anim_js.append(f'tl.fromTo("#{sid}-rec", {{ y: {int(46*scale)}, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.32, ease: "power3.out" }}, {s0 + 0.12:.3f});')
            anim_js.append(f'tl.fromTo("#{sid}-stamp", {{ scale: 1.5, opacity: 0 }}, {{ scale: 1.0, opacity: 1, duration: 0.25, ease: "back.out(1.7)" }}, {s0 + 0.52:.3f});')
            inner = f"""
              <div class="left-art-frame">{bg}</div>
              <div class="art-fade-right" data-layout-ignore="true"></div>
              <div id="{sid}-rec" class="receipt-card" style="border-left: 5px solid {col};">
                <div class="rec-hdr">LEDGER BREAKDOWN</div>
                {r_html}
                <div id="{sid}-stamp" class="stamp-pill" style="color:{col}; border-color:{col};">{tag}</div>
              </div>"""

        shot_divs.append(f'<div id="{sid}" class="shot-layer" data-layout-allow-overflow="true">{inner}</div>')
        prev_sid = sid

    if prev_sid:
        anim_js.append(f'tl.set("#{prev_sid}", {{ opacity: 1 }}, {max(0.0, ch_dur - 0.02):.3f});')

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
  .stage {{ position: relative; width: {width}px; height: {height}px; overflow: hidden; }}
  .shot-layer {{
    position: absolute; inset: 0; opacity: 0; visibility: hidden; overflow: hidden;
  }}
  .bg-art {{
    position: absolute; inset: 0; width: 100%; height: 100%; background-size: cover; background-position: center;
    filter: contrast(1.06) saturate(0.96) brightness(0.92);
  }}
  .bg-blur {{
    position: absolute; inset: -24px; width: calc(100% + 48px); height: calc(100% + 48px); background-size: cover; background-position: center;
    filter: blur(12px) brightness(0.36) saturate(0.8);
  }}
  .grid-bg {{
    position: absolute; inset: 0; pointer-events: none;
    background-image: linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
    background-size: {int(48*scale)}px {int(48*scale)}px;
  }}
  .svg-full {{ position: absolute; left: 10%; top: 5%; width: 80%; height: 82%; overflow: hidden; }}
  .flow-wrap {{ position: absolute; left: 50%; top: 46%; transform: translate(-50%, -50%); width: 84%; text-align: center; }}
  .flow-row {{ display: flex; align-items: center; justify-content: space-between; gap: {int(14*scale)}px; }}
  .flow-node {{ flex: 1; background: rgba(18,21,28,0.94); border: 1px solid rgba(255,255,255,0.14); border-radius: {int(14*scale)}px; padding: {int(28*scale)}px {int(16*scale)}px; box-shadow: 0 18px 44px rgba(0,0,0,0.72); }}
  .flow-val {{ font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(30*scale)}px; color: #FFFFFF; }}
  .flow-arrow {{ font-size: {int(36*scale)}px; font-weight: 900; flex-shrink: 0; }}
  .chart-panel {{ position: absolute; left: 50%; top: 46%; transform: translate(-50%, -50%); width: 76%; background: rgba(18,21,28,0.94); border: 1px solid rgba(255,255,255,0.14); border-radius: {int(16*scale)}px; padding: {int(26*scale)}px {int(34*scale)}px; box-shadow: 0 22px 54px rgba(0,0,0,0.78); }}
  .chart-hdr {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: {int(14*scale)}px; }}
  .chart-hero {{ font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(32*scale)}px; }}
  .trend-svg {{ width: 100%; height: auto; display: block; }}
  .steps-wrap {{ position: absolute; left: 50%; top: 46%; transform: translate(-50%, -50%); width: 82%; display: flex; gap: {int(20*scale)}px; }}
  .step-box {{ flex: 1; background: rgba(18,21,28,0.94); border: 1px solid rgba(255,255,255,0.14); border-radius: {int(14*scale)}px; padding: {int(28*scale)}px {int(22*scale)}px; box-shadow: 0 18px 44px rgba(0,0,0,0.72); }}
  .step-num {{ font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: {int(22*scale)}px; margin-bottom: {int(8*scale)}px; }}
  .step-t {{ font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(28*scale)}px; color: #FFFFFF; margin-bottom: {int(8*scale)}px; }}
  .step-s {{ font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: {int(20*scale)}px; color: #CBD5E1; }}
  .vignette {{
    position: absolute; inset: 0; pointer-events: none;
    background: radial-gradient(ellipse at center, rgba(14,16,20,0.04) 48%, rgba(14,16,20,0.72) 100%);
  }}
  .dark-scrim {{
    position: absolute; inset: 0; pointer-events: none;
    background: linear-gradient(180deg, rgba(14,16,20,0.52) 0%, rgba(14,16,20,0.72) 100%);
  }}
  .corner-pill {{
    position: absolute; left: {int(52*scale)}px; top: {int(46*scale)}px;
    background: rgba(14,16,20,0.86); border: 1px solid rgba(255,255,255,0.16);
    border-radius: 8px; padding: {int(10*scale)}px {int(18*scale)}px;
    display: flex; align-items: center; gap: {int(12*scale)}px;
    box-shadow: 0 12px 28px rgba(0,0,0,0.65);
  }}
  .ptag {{ font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: {int(17*scale)}px; letter-spacing: 1.5px; }}
  .psub {{ font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(20*scale)}px; color: #FFFFFF; }}
  .stat-center {{
    position: absolute; left: 50%; top: 46%; transform: translate(-50%, -50%);
    width: 78%; text-align: center;
    background: rgba(14,16,20,0.82); border: 1px solid rgba(255,255,255,0.14);
    border-radius: {int(16*scale)}px; padding: {int(38*scale)}px {int(42*scale)}px;
    box-shadow: 0 24px 60px rgba(0,0,0,0.75);
  }}
  .stat-tag {{
    display: inline-block; font-family: 'JetBrains Mono', monospace; font-weight: 700;
    font-size: {int(20*scale)}px; letter-spacing: 2px; border: 1.5px solid;
    border-radius: 6px; padding: 4px 14px; margin-bottom: {int(16*scale)}px;
  }}
  .stat-hero {{
    font-family: 'Montserrat', sans-serif; font-weight: 900;
    font-size: {int(72*scale)}px; line-height: 1.04; letter-spacing: -2px;
    text-shadow: 0 6px 22px rgba(0,0,0,0.7);
  }}
  .stat-line-bg {{
    width: {int(340*scale)}px; height: {int(7*scale)}px; margin: {int(20*scale)}px auto 0;
    background: rgba(255,255,255,0.14); border-radius: 4px; overflow: hidden;
  }}
  .stat-line-fill {{ width: 100%; height: 100%; transform-origin: left center; }}
  .bars-panel {{
    position: absolute; left: 50%; top: 46%; transform: translate(-50%, -50%);
    width: 72%; background: rgba(18,21,28,0.92); border: 1px solid rgba(255,255,255,0.15);
    border-radius: {int(16*scale)}px; padding: {int(32*scale)}px {int(36*scale)}px;
    box-shadow: 0 22px 54px rgba(0,0,0,0.75);
  }}
  .brow {{ margin-bottom: {int(18*scale)}px; }}
  .brow:last-child {{ margin-bottom: 0; }}
  .bhdr {{ display: flex; justify-content: space-between; font-family: 'JetBrains Mono', monospace; font-size: {int(22*scale)}px; font-weight: 700; margin-bottom: 8px; }}
  .btrack {{ height: {int(18*scale)}px; background: #0B0D11; border-radius: 8px; overflow: hidden; border: 1px solid rgba(255,255,255,0.08); }}
  .bfill {{ height: 100%; border-radius: 8px; }}
  .split-wrap {{
    position: absolute; left: 50%; top: 46%; transform: translate(-50%, -50%);
    width: 82%; display: flex; align-items: center; justify-content: space-between; gap: {int(24*scale)}px;
  }}
  .split-card {{
    flex: 1; background: rgba(18,21,28,0.94); border: 1px solid rgba(255,255,255,0.14);
    border-radius: {int(14*scale)}px; padding: {int(34*scale)}px {int(28*scale)}px; text-align: center;
    box-shadow: 0 20px 50px rgba(0,0,0,0.75);
  }}
  .split-lbl {{ font-family: 'JetBrains Mono', monospace; font-weight: 700; font-size: {int(20*scale)}px; letter-spacing: 2px; margin-bottom: {int(12*scale)}px; }}
  .split-val {{ font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(46*scale)}px; line-height: 1.08; color: #FFFFFF; }}
  .vs-badge {{
    font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(24*scale)}px;
    color: #94A3B8; background: #0E1014; border: 2px solid rgba(255,255,255,0.18);
    border-radius: 50%; width: {int(62*scale)}px; height: {int(62*scale)}px;
    display: flex; align-items: center; justify-content: center; flex-shrink: 0;
  }}
  .left-art-frame {{ position: absolute; left: 0; top: 0; width: 68%; height: 100%; overflow: hidden; }}
  .art-fade-right {{
    position: absolute; inset: 0; pointer-events: none;
    background: linear-gradient(90deg, rgba(14,16,20,0.05) 38%, rgba(14,16,20,0.92) 66%, #0E1014 100%);
  }}
  .receipt-card {{
    position: absolute; right: {int(56*scale)}px; top: 46%; transform: translateY(-50%);
    width: {int(470*scale)}px; background: rgba(20,24,33,0.96);
    border: 1px solid rgba(255,255,255,0.15); border-radius: {int(14*scale)}px;
    padding: {int(28*scale)}px; box-shadow: 0 22px 54px rgba(0,0,0,0.8);
  }}
  .rec-hdr {{ font-family: 'JetBrains Mono', monospace; font-size: {int(19*scale)}px; color: #94A3B8; letter-spacing: 2px; margin-bottom: {int(16*scale)}px; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 10px; }}
  .rrow {{ display: flex; justify-content: space-between; font-family: 'JetBrains Mono', monospace; font-size: {int(20*scale)}px; font-weight: 700; padding: {int(9*scale)}px 0; border-bottom: 1px dashed rgba(255,255,255,0.08); }}
  .rk {{ color: #CBD5E1; }}
  .rv {{ color: #FFFFFF; }}
  .stamp-pill {{ display: inline-block; margin-top: {int(16*scale)}px; font-family: 'Montserrat', sans-serif; font-weight: 900; font-size: {int(22*scale)}px; border: 2px solid; border-radius: 6px; padding: 5px 14px; letter-spacing: 1px; }}
  .progress-bar {{ position: absolute; left: {int(52*scale)}px; right: {int(52*scale)}px; top: {int(20*scale)}px; height: 4px; background: rgba(255,255,255,0.12); border-radius: 2px; z-index: 20; }}
  .progress-fill {{ width: 100%; height: 100%; background: #22C55E; transform-origin: left center; transform: scaleX(0); }}
</style></head>
<body>
<div id="root" data-composition-id="{cid}" data-start="0" data-duration="{ch_dur:.2f}" data-width="{width}" data-height="{height}" data-fps="30">
  <div class="stage">
    {"".join(shot_divs)}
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
    return doc, sfx_events, used_art


def build_master_audio(voice_wav: Path, bgm_src: Path, sfx_dir: Path, sfx_events: list[dict], out_wav: Path, total_dur: float) -> None:
    """Loop silence-trimmed BGM, gently duck under VO (-27 dB bed), and overlay crisp normalized SFX."""
    clean_sfx = []
    last_t = -9.0
    for ev in sorted(sfx_events, key=lambda x: x["t"]):
        if ev["t"] - last_t >= 0.55 and ev["t"] < total_dur - 1.0:
            clean_sfx.append(ev)
            last_t = ev["t"]
    clean_sfx = clean_sfx[:110]

    # Trim dead intro/tail silence from BGM so loops have zero 4-second quiet gaps
    bgm_clean = out_wav.with_name("bgm_clean.wav")
    subprocess.run([
        "ffmpeg", "-y", "-i", str(bgm_src),
        "-af", "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-38dB,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-38dB,areverse,aresample=48000,aformat=channel_layouts=stereo",
        "-c:a", "pcm_s16le", str(bgm_clean),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    bgm_ducked = out_wav.with_name("bgm_ducked.wav")
    subprocess.run([
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-i", str(bgm_clean),
        "-i", str(voice_wav),
        "-filter_complex",
        f"[0:a]atrim=0:{total_dur:.2f},aresample=48000,aformat=channel_layouts=stereo,volume=-11dB,afade=t=in:st=0:d=0.5,afade=t=out:st={max(0.5, total_dur-1.8):.2f}:d=1.8[bg];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=7,asplit=2[vo_sc][vo_main];"
        "[bg][vo_sc]sidechaincompress=threshold=0.03:ratio=2.2:attack=35:release=420:makeup=1[bgd];"
        "[vo_main][bgd]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0[out]",
        "-map", "[out]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(bgm_ducked),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Pre-trim silent lead & normalize each unique SFX once so ding/pop/click/typing hit crisply
    norm_sfx_dir = out_wav.with_name("sfx_norm")
    norm_sfx_dir.mkdir(parents=True, exist_ok=True)
    sfx_ready: dict[str, Path] = {}
    for kind in sorted({ev["kind"] for ev in clean_sfx}):
        raw_sf = sfx_dir / f"{kind}.mp3"
        if not raw_sf.exists():
            continue
        norm_sf = norm_sfx_dir / f"{kind}.wav"
        subprocess.run([
            "ffmpeg", "-y", "-i", str(raw_sf),
            "-af", "silenceremove=start_periods=1:start_silence=0.01:start_threshold=-38dB,aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-2:LRA=11",
            "-c:a", "pcm_s16le", str(norm_sf),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        sfx_ready[kind] = norm_sf

    if not clean_sfx or not sfx_ready:
        shutil.copy2(bgm_ducked, out_wav)
        return

    cmd = ["ffmpeg", "-y", "-i", str(bgm_ducked)]
    filters = []
    mix_labels = ["[0:a]"]
    valid_idx = 1
    for ev in clean_sfx:
        sf_path = sfx_ready.get(ev["kind"])
        if not sf_path:
            continue
        cmd.extend(["-i", str(sf_path)])
        delay_ms = int(ev["t"] * 1000)
        lbl = f"[s{valid_idx}]"
        vol = "0.55" if ev["kind"] in ("whoosh", "ding", "pop") else "0.42"
        filters.append(f"[{valid_idx}:a]volume={vol},adelay={delay_ms}|{delay_ms}{lbl}")
        mix_labels.append(lbl)
        valid_idx += 1

    if valid_idx == 1:
        shutil.copy2(bgm_ducked, out_wav)
        return

    filters.append(f"{''.join(mix_labels)}amix=inputs={valid_idx}:duration=first:normalize=0,alimiter=limit=0.95[final]")
    cmd.extend(["-filter_complex", ";".join(filters), "-map", "[final]", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(out_wav)])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[audio] Master audio ready ({len(clean_sfx)} crisp SFX cues + audible BGM + VO) -> {out_wav}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--resolution", choices=["1080p", "720p"], default="1080p")
    ap.add_argument("--theme", choices=["dark_editorial", "casual_stickman"], default="dark_editorial")
    args = ap.parse_args()

    wdir = Path(args.work_dir).resolve()
    root = Path(args.root).resolve()
    width, height = (1920, 1080) if args.resolution == "1080p" else (1280, 720)

    words = json.loads((wdir / "audio" / "words_tight.json").read_text(encoding="utf-8"))
    sb_path = wdir / "storyboard.json"
    ct_path = wdir / "audio" / "chapters_times.json"
    if not sb_path.exists() or not ct_path.exists():
        # Auto-slice into clean ~50s parallel parts straight from words_tight.json
        total_w_dur = round(words[-1]["t1"] + 0.6, 2) if words else 60.0
        n_parts = max(1, min(14, int(round(total_w_dur / 52.0))))
        part_len = total_w_dur / n_parts
        auto_chaps, auto_times = [], []
        prev_t = 0.0
        for p in range(1, n_parts + 1):
            end_t = total_w_dur if p == n_parts else round(p * part_len, 2)
            auto_chaps.append({"index": p, "chapter_label": f"{p:02d} · PART {p}", "paragraphs": [""], "beats": []})
            auto_times.append({"index": p, "chapter_label": f"{p:02d} · PART {p}", "start": round(prev_t, 2), "end": end_t})
            prev_t = end_t
        if not sb_path.exists():
            sb_path.write_text(json.dumps({"title": "Documentary", "chapters": auto_chaps}, indent=2), encoding="utf-8")
        if not ct_path.exists():
            ct_path.write_text(json.dumps(auto_times, indent=2), encoding="utf-8")

    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    ch_times = json.loads(ct_path.read_text(encoding="utf-8"))
    shots_path = wdir / "shots.json"
    all_shots = json.loads(shots_path.read_text(encoding="utf-8")) if shots_path.exists() else []
    art_dir = wdir / "shots_art"
    has_art_dir = art_dir.exists() and any(art_dir.iterdir())
    total_dur = round(ch_times[-1]["end"], 2)

    proj = wdir / "project"
    comp = proj / "compositions"
    assets = proj / "assets"
    comp.mkdir(parents=True, exist_ok=True)
    (assets / "fonts").mkdir(parents=True, exist_ok=True)
    (assets / "vendor").mkdir(parents=True, exist_ok=True)
    if has_art_dir:
        shutil.copytree(art_dir, assets / "art", dirs_exist_ok=True)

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
        ch_s, ch_e = float(ct["start"]), float(ct["end"])
        ch_dur = round(max(3.5, ch_e - ch_s), 2)
        ch_shots = [s for s in all_shots if float(s["end"]) > ch_s + 0.05 and float(s["start"]) < ch_e - 0.05]

        if args.theme == "casual_stickman":
            ch_html, evs, used_art = build_stickman_chapter_html(ch, ct, ch_shots, width, height, has_art_dir)
        else:
            ch_html, evs, used_art = build_chapter_html(ch, ct, ch_shots, width, height, has_art_dir)
        sfx_all.extend(evs)
        groups = group_captions(words, ch_s, ch_e)
        cap_html = build_caption_html(f"cap{idx:02d}", ch_dur, groups, width, height)

        (comp / f"ch{idx:02d}.html").write_text(ch_html, encoding="utf-8")
        (comp / f"cap{idx:02d}.html").write_text(cap_html, encoding="utf-8")

        part_idx = f"part_{idx:02d}"
        part_dir = wdir / "parts" / part_idx
        (part_dir / "compositions").mkdir(parents=True, exist_ok=True)
        shutil.copy2(comp / f"ch{idx:02d}.html", part_dir / "compositions" / f"ch{idx:02d}.html")
        shutil.copy2(comp / f"cap{idx:02d}.html", part_dir / "compositions" / f"cap{idx:02d}.html")
        (part_dir / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
        (part_dir / "assets" / "vendor").mkdir(parents=True, exist_ok=True)
        shutil.copytree(assets / "fonts", part_dir / "assets" / "fonts", dirs_exist_ok=True)
        shutil.copytree(assets / "vendor", part_dir / "assets" / "vendor", dirs_exist_ok=True)
        if used_art and has_art_dir:
            (part_dir / "assets" / "art").mkdir(parents=True, exist_ok=True)
            for af in used_art:
                src_img = art_dir / af
                if src_img.exists():
                    shutil.copy2(src_img, part_dir / "assets" / "art" / af)

        (part_dir / "package.json").write_text('{"name":"doc-part","private":true,"type":"module"}\n', encoding="utf-8")
        (part_dir / "hyperframes.json").write_text('{"paths":{"blocks":"compositions","assets":"assets"}}\n', encoding="utf-8")
        bg_hex = "#FFFFFF" if args.theme == "casual_stickman" else "#0E1014"
        part_html = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" />
<link rel="stylesheet" href="assets/fonts/fonts.css" />
<script src="assets/vendor/gsap.min.js"></script>
<style>*{{margin:0;padding:0;}} html,body,#root{{width:{width}px;height:{height}px;overflow:hidden;background:{bg_hex};}}</style>
</head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{ch_dur:.2f}" data-width="{width}" data-height="{height}" data-fps="30">
  <div id="ch{idx:02d}" class="clip" data-composition-src="compositions/ch{idx:02d}.html" data-composition-id="ch{idx:02d}" data-start="0" data-duration="{ch_dur:.2f}" data-track-index="1" style="position:absolute;inset:0;z-index:1;"></div>
  <div id="cap{idx:02d}" class="clip" data-composition-src="compositions/cap{idx:02d}.html" data-composition-id="cap{idx:02d}" data-start="0" data-duration="{ch_dur:.2f}" data-track-index="2" style="position:absolute;inset:0;z-index:10;"></div>
</div>
<script>window.__timelines=window.__timelines||{{}};window.__timelines["main"]=gsap.timeline({{paused:true}});</script>
</body></html>"""
        (part_dir / "index.html").write_text(part_html, encoding="utf-8")
        part_manifest.append({"part": part_idx, "dir": f"parts/{part_idx}", "duration": ch_dur})

    master_wav = wdir / "audio" / "master_audio.wav"
    bgm_src = root / "assets" / "bgm" / "track.mp3"
    sfx_dir = root / "sfx"
    build_master_audio(wdir / "audio" / "voice_tight.wav", bgm_src, sfx_dir, sfx_all, master_wav, total_dur)

    clips_html = []
    for ch in sb["chapters"]:
        idx = ch["index"]
        ct = time_by_idx[idx]
        dur = round(max(3.5, ct["end"] - ct["start"]), 2)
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
    print(f"[build] Project ready ({width}x{height} @ 30fps, {len(all_shots)} rapid cuts across {len(part_manifest)} parts) -> {proj}")


if __name__ == "__main__":
    main()
