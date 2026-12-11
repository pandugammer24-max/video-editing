"""Build 3 MagnatesMedia-style 1280x720 high-CTR YouTube thumbnails:
- Full-bleed HDR dramatic portraits holding topic props, overflowing piles of dollar bills,
  fiery/crimson/cyan rim lighting, torn-paper splits, and ZERO to 1-word bold impact badges.
"""

from __future__ import annotations

import argparse
import base64
import html
import importlib
import json
import os
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

from svg_scenes import render_svg_scene

_gs = importlib.import_module("01_generate_script")
call_gemini = _gs.call_gemini
parse_json_lenient = _gs.parse_json_lenient
_ps = importlib.import_module("02b_plan_shots")
_discover_gemini_image_models = _ps._discover_gemini_image_models

GEN_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"


def find_browser() -> str | None:
    candidates = [
        os.environ.get("CHROME_BIN", ""),
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chromium-browser") or "",
        shutil.which("msedge") or "",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    return None


def screenshot_html(html_path: Path, png_path: Path) -> None:
    html_uri = html_path.resolve().as_uri()
    browser = find_browser()
    if browser:
        subprocess.run([
            browser, "--headless=new", "--disable-gpu", "--no-sandbox",
            "--disable-dev-shm-usage", "--hide-scrollbars",
            "--run-all-compositor-stages-before-draw", "--virtual-time-budget=1500",
            "--window-size=1280,720",
            f"--screenshot={png_path.resolve()}", html_uri,
        ], check=True)
        return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1280, "height": 720})
        page.goto(html_uri, wait_until="networkidle")
        page.screenshot(path=str(png_path))
        b.close()


def safe_filename(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', "", name or "").strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned[:95] or "Documentary"


def build_magnates_prompts(title: str, script_text: str, api_key: str) -> dict:
    """Design authentic MagnatesMedia-style thumbnail scenes (0 to 1-word text max)."""
    data = {
        "stamp_word": "TRAP",
        "prompt_1": (
            f"Hyper-detailed HDR cinematic YouTube thumbnail in the exact visual style of MagnatesMedia for '{title}'. "
            "Centered chest-up dramatic portrait of a sharp-suited business owner with piercing glowing ice-cyan eyes and an unsettling intense stare, "
            "holding out a blood-stained bank notice toward the camera. Towering overflowing piles of bright green US dollar bills across the lower foreground, "
            "flaming orange fire glow and dark moody blueprint grid in background, crimson red and electric cyan rim lighting, "
            "sharp HDR micro-contrast skin texture, NO text, NO words, NO letters, NO watermarks, widescreen 16:9."
        ),
        "prompt_2": (
            f"Hyper-detailed HDR cinematic YouTube thumbnail in the exact visual style of MagnatesMedia for '{title}'. "
            "Expressive stressed entrepreneur looking straight at viewer in front of a dark conspiracy corkboard covered with pinned financial photos and red string lines, "
            "holding stacks of green cash stained with red ink in foreground, dark vignetted studio, intense crimson warning glow behind shoulders, "
            "NO text, NO words, NO letters, widescreen 16:9."
        ),
        "prompt_3": (
            f"Hyper-detailed HDR cinematic YouTube thumbnail in the exact visual style of MagnatesMedia for '{title}'. "
            "Dramatic vertical jagged split-screen contrast: left side electric cyan glow with gleaming wealth and bright green cash piles; "
            "right side intense fiery red explosion with crumbling burnt business assets and glowing red eyes portrait shadow, "
            "ultra-saturated high-contrast documentary thriller lighting, NO text, NO words, NO letters, widescreen 16:9."
        ),
    }
    if not api_key:
        return data

    prompt = f"""You are the Thumbnail Art Director for @MagnatesMedia on YouTube.
VIDEO TITLE: "{title}"
SCRIPT CONTEXT:
\"\"\"{script_text[:2800]}\"\"\"

Follow the EXACT @MagnatesMedia thumbnail formula:
- Almost ZERO text (0 words on Thumb 1 and Thumb 3; only ONE punchy single uppercase word like "TRAP", "SCAM", "BROKE", "LIED", or "GREED" on Thumb 2).
- Hyper-detailed HDR cinematic portrait of a central person (intense wide grin OR piercing stare with subtle glowing cyan/red eyes) holding an iconic prop tied to this exact business toward the camera.
- Overflowing piles of bright green dollar bills across the bottom foreground + dark moody rim-lit backgrounds (fiery explosions, red warning triangle, conspiracy corkboard with red strings, or jagged split comparison).

Return valid JSON ONLY:
{{
  "stamp_word": "ONE single uppercase punch word e.g. BROKE or TRAP or SCAM",
  "prompt_1": "MagnatesMedia HDR 16:9 widescreen thumbnail prompt with centered intense person + iconic prop from this script + dollar piles + fiery/cyan rim light, strictly NO text",
  "prompt_2": "MagnatesMedia HDR 16:9 widescreen conspiracy corkboard + red string + intense owner portrait + cash foreground, leave bottom-center clean for 1 red stamp word, strictly NO text",
  "prompt_3": "MagnatesMedia HDR 16:9 widescreen vertical jagged torn-paper split or flaming centerpiece object contrasting boom vs bust with cash piles, strictly NO text"
}}"""
    try:
        ai = parse_json_lenient(call_gemini(api_key, prompt, json_mode=True))
        if isinstance(ai, dict):
            for k in ("stamp_word", "prompt_1", "prompt_2", "prompt_3"):
                if ai.get(k):
                    data[k] = str(ai[k])
    except Exception as e:
        print(f"[thumb] Gemini prompt fallback ({e})")
    return data


def generate_hdr_image(prompt: str, out_png: Path, api_key: str) -> Path | None:
    if not api_key or not prompt:
        return None
    flash_img, _ = _discover_gemini_image_models(api_key)
    key_q = urllib.parse.quote(api_key.strip(), safe="")
    for gm in flash_img:
        try:
            body = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseModalities": ["IMAGE"]},
            }
            req = urllib.request.Request(
                GEN_URL.format(model=gm, key=key_q),
                data=json.dumps(body).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=40) as r:
                res = json.loads(r.read().decode("utf-8"))
            parts = res.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            inline = next((p["inlineData"] for p in parts if "inlineData" in p), None)
            if inline and inline.get("data"):
                raw_img = base64.b64decode(inline["data"])
                if len(raw_img) > 8000:
                    out_png.write_bytes(raw_img)
                    return out_png
        except Exception:
            continue
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True)
    args = ap.parse_args()

    wdir = Path(args.work_dir).resolve()
    sb = json.loads((wdir / "storyboard.json").read_text(encoding="utf-8"))
    script_path = wdir / "script.txt"
    script_text = script_path.read_text(encoding="utf-8", errors="ignore") if script_path.exists() else ""
    title = sb.get("title") or "Documentary"
    prefix = safe_filename(title)

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    cfg = build_magnates_prompts(title, script_text, api_key)
    stamp = html.escape(re.sub(r"[^A-Z0-9$!?]", "", str(cfg.get("stamp_word", "TRAP")).upper())[:10] or "TRAP")

    fonts_css = (wdir / "project" / "assets" / "fonts" / "fonts.css").as_uri()
    out_dir = wdir / "thumbnails"
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = wdir / "tmp_thumbs"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    img1 = generate_hdr_image(cfg["prompt_1"], tmp_dir / "mag_1.png", api_key)
    img2 = generate_hdr_image(cfg["prompt_2"], tmp_dir / "mag_2.png", api_key)
    img3 = generate_hdr_image(cfg["prompt_3"], tmp_dir / "mag_3.png", api_key)

    head = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<link rel="stylesheet" href="{fonts_css}"/>
<style>*{{box-sizing:border-box;margin:0;padding:0;}} html,body{{width:1280px;height:720px;overflow:hidden;background:#090B0E;color:#FFF;font-family:'Montserrat',sans-serif;}}</style>
</head><body>"""

    # Fallback stylized SVG center portrait when offline/no image quota
    fb_p = render_svg_scene("sober_portrait", uid="mfb")

    def full_card(img: Path | None, badge_html: str = "", glow: str = "rgba(229,72,77,0.32)") -> str:
        if img:
            bg = f'<div style="position:absolute;inset:0;background-image:url(\'{img.as_uri()}\');background-size:cover;background-position:center;filter:contrast(1.12) saturate(1.14);"></div>'
        else:
            bg = (
                f'<div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 42%,{glow},#090B0E 72%);"></div>'
                f'<div style="position:absolute;left:240px;top:0;width:800px;height:720px;filter:brightness(1.28) contrast(1.1);">{fb_p}</div>'
            )
        return head + f"""
        <div style="position:relative;width:1280px;height:720px;overflow:hidden;">
          {bg}
          <div style="position:absolute;inset:0;background:radial-gradient(ellipse at center,rgba(0,0,0,0) 52%,rgba(0,0,0,0.68) 100%);"></div>
          {badge_html}
        </div></body></html>"""

    # Thumb 1: Pure Zero-Text MagnatesMedia Iconic Visual
    t1 = full_card(img1, "", "rgba(250,204,21,0.30)")
    # Thumb 2: 1 Bold Red Stamp Word at bottom-center (exact Wanted Woman style)
    stamp_badge = f"""
      <div style="position:absolute;left:50%;bottom:44px;transform:translateX(-50%) rotate(-1.5deg);z-index:5;background:#DC2626;border:4px solid #FFFFFF;padding:12px 44px;border-radius:8px;box-shadow:0 18px 44px rgba(0,0,0,0.92);">
        <span style="font-size:84px;font-weight:900;letter-spacing:3px;color:#FFFFFF;line-height:0.95;text-shadow:0 4px 10px rgba(0,0,0,0.5);">{stamp}</span>
      </div>"""
    t2 = full_card(img2, stamp_badge, "rgba(220,38,38,0.35)")
    # Thumb 3: Jagged Red/Cyan Split Contrast + Subtle Red Warning Triangle
    warn_badge = """
      <div style="position:absolute;left:50%;top:28px;transform:translateX(-50%);z-index:5;width:84px;height:74px;display:flex;align-items:center;justify-content:center;">
        <svg viewBox="0 0 100 88" width="84" height="74"><polygon points="50,4 96,84 4,84" fill="#DC2626" stroke="#FFFFFF" stroke-width="5" stroke-linejoin="round"/><text x="50" y="70" text-anchor="middle" fill="#FFFFFF" font-family="Montserrat,sans-serif" font-weight="900" font-size="48">!</text></svg>
      </div>"""
    t3 = full_card(img3, warn_badge, "rgba(34,197,94,0.28)")

    for idx, (label, markup) in enumerate([
        ("Thumb 1", t1),
        ("Thumb 2", t2),
        ("Thumb 3", t3),
    ], 1):
        hp = tmp_dir / f"thumb_{idx}.html"
        pp = tmp_dir / f"thumb_{idx}.png"
        jp = out_dir / f"{prefix} - {label}.jpg"
        hp.write_text(markup, encoding="utf-8")
        screenshot_html(hp, pp)
        subprocess.run(["ffmpeg", "-y", "-i", str(pp), "-q:v", "2", str(jp)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"[thumb {idx}/3] {jp} ({jp.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
