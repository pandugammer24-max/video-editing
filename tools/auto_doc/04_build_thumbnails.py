"""Build 3 high-CTR 1280x720 YouTube thumbnails with expressive person portraits
(via Gemini Image API when available + dramatic spotlight fallback), clean clickbait
typography/contrast, and automatic number/hook extraction from script.txt.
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
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from svg_scenes import render_svg_scene

_gs = importlib.import_module("01_generate_script")
call_gemini = _gs.call_gemini
parse_json_lenient = _gs.parse_json_lenient
_ps = importlib.import_module("02b_plan_shots")
extract_numbers = _ps.extract_numbers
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


def derive_thumb_hook(title: str, script_text: str, existing: dict, api_key: str) -> dict:
    """Use storyboard thumbnail data if present; otherwise extract sharp CTR hook from script."""
    if existing and existing.get("illusion_value") and existing.get("real_value"):
        data = dict(existing)
    else:
        nums = extract_numbers(script_text[:3500])
        ill = nums[0] if nums else "$100K+"
        real = nums[1] if len(nums) > 1 else "$0 LEFT"
        data = {
            "headline_eyebrow": "THE HIDDEN TRAP",
            "illusion_value": ill,
            "illusion_unit": "LOOKS RICH",
            "real_value": real,
            "real_unit": "THE REALITY",
            "wendover_question": "WHY IT LOSES CASH",
            "person_prompt": (
                f"Dramatic YouTube documentary thumbnail portrait for '{title}': shocked stressed business owner "
                "sitting in dimly lit business environment staring at stacks of red overdue bills, dark moody cinematic lighting "
                "with glowing emerald green light on one side and intense crimson red rim light on the other, crisp shallow depth of field, NO text"
            ),
        }

    if api_key and (not existing or not existing.get("person_prompt")):
        prompt = f"""Design high-CTR MagnatesMedia-style thumbnail copy & visual portrait brief for this YouTube video.
TITLE: "{title}"
SCRIPT OPENING:
\"\"\"{script_text[:2800]}\"\"\"

Return valid JSON ONLY:
{{
  "headline_eyebrow": "2-3 words max uppercase hook e.g. THE DEALERSHIP TRAP",
  "illusion_value": "short headline figure from script e.g. $45,000 or $100K",
  "illusion_unit": "2 words max uppercase e.g. GROSS SALES",
  "real_value": "short contrasting reality metric or shock word e.g. 13% PROFIT or -$980/MO or BROKE?",
  "real_unit": "2 words max uppercase e.g. REAL PROFIT",
  "wendover_question": "3-4 words max high-curiosity uppercase hook e.g. WHERE CASH VANISHES",
  "person_prompt": "Detailed photorealistic high-contrast YouTube thumbnail photography prompt of a shocked stressed business owner in the exact setting of '{title}', expressive face, dramatic emerald vs crimson rim lighting, clear negative space on left side for text, strictly NO text NO letters"
}}"""
        try:
            ai = parse_json_lenient(call_gemini(api_key, prompt, json_mode=True))
            if isinstance(ai, dict) and ai.get("illusion_value"):
                data.update({k: v for k, v in ai.items() if v})
        except Exception as e:
            print(f"[thumb] AI hook fallback ({e})")
    return data


def try_generate_person_bg(prompt: str, out_png: Path, api_key: str) -> Path | None:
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
            with urllib.request.urlopen(req, timeout=35) as r:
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
    t = derive_thumb_hook(title, script_text, sb.get("thumbnail", {}), api_key)

    eyebrow = html.escape(str(t.get("headline_eyebrow", "THE HIDDEN TRAP"))[:28])
    ill_raw = str(t.get("illusion_value", "$45,000"))[:14]
    real_raw = str(t.get("real_value", "BROKE?"))[:14]
    ill_sz = 96 if len(ill_raw) <= 6 else (76 if len(ill_raw) <= 9 else 58)
    real_sz = 92 if len(real_raw) <= 6 else (72 if len(real_raw) <= 9 else 54)
    ill_val = html.escape(ill_raw)
    ill_unit = html.escape(str(t.get("illusion_unit", "GROSS SALES"))[:20])
    real_val = html.escape(real_raw)
    real_unit = html.escape(str(t.get("real_unit", "REAL PROFIT"))[:20])
    wend_q = html.escape(str(t.get("wendover_question", "WHERE CASH GOES"))[:32])

    fonts_css = (wdir / "project" / "assets" / "fonts" / "fonts.css").as_uri()
    out_dir = wdir / "thumbnails"
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = wdir / "tmp_thumbs"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    # Generate high-CTR expressive person portrait backdrops when Gemini Image is available
    p_bg1 = try_generate_person_bg(str(t.get("person_prompt", "")), tmp_dir / "person_bg1.png", api_key)
    p_bg2 = try_generate_person_bg(
        f"Dramatic shocked entrepreneur holding head looking at declining red financial chart on screen in dark studio, intense red warning glow, high contrast YouTube thumbnail, NO text, subject on right side",
        tmp_dir / "person_bg2.png",
        api_key,
    )

    bg1_css = f"background-image:url('{p_bg1.as_uri()}');background-size:cover;background-position:center;" if p_bg1 else ""
    bg2_css = f"background-image:url('{p_bg2.as_uri()}');background-size:cover;background-position:center right;" if p_bg2 else ""

    head = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<link rel="stylesheet" href="{fonts_css}"/>
<style>*{{box-sizing:border-box;margin:0;padding:0;}} html,body{{width:1280px;height:720px;overflow:hidden;background:#0B0D11;color:#FFF;font-family:'Montserrat',sans-serif;}} .mono{{font-family:'JetBrains Mono',monospace;}}</style>
</head><body>"""

    art_r = render_svg_scene("sober_portrait", uid="th1r")
    art_d = render_svg_scene("topdown_invoices", uid="th2")
    art_n = render_svg_scene("midnight_office", uid="th3")

    # Thumb 1: Expressive Portrait + Big Yellow/Emerald -> Crimson Shock Hook (zero face overlap!)
    right_panel1 = (
        f'<div style="position:absolute;right:0;top:0;width:62%;height:100%;{bg1_css}filter:contrast(1.14) saturate(1.18);"></div>'
        if p_bg1 else
        f'<div style="position:absolute;right:-30px;top:10px;width:720px;height:720px;filter:brightness(1.35) contrast(1.08);">{art_r}</div>'
    )
    t1 = head + f"""
    <div style="position:relative;width:1280px;height:720px;background:#0B0D11;overflow:hidden;">
      {right_panel1}
      <div style="position:absolute;inset:0;background:linear-gradient(90deg,#0B0D11 34%,rgba(11,13,17,0.88) 54%,rgba(11,13,17,0.08) 100%);"></div>
      <div style="position:absolute;right:0;top:0;width:18px;height:100%;background:linear-gradient(180deg,#E5484D,#FACC15);"></div>
      <div style="position:absolute;left:56px;top:72px;width:590px;">
        <div class="mono" style="display:inline-block;background:#FACC15;color:#0B0D11;padding:8px 18px;border-radius:6px;font-weight:900;font-size:24px;letter-spacing:1.5px;margin-bottom:26px;">{eyebrow}</div>
        <div style="font-size:26px;font-weight:800;color:#22C55E;letter-spacing:2px;margin-bottom:6px;">{ill_unit}</div>
        <div style="font-size:{ill_sz}px;font-weight:900;line-height:0.94;letter-spacing:-3px;color:#FFFFFF;text-shadow:0 8px 28px rgba(0,0,0,0.9);margin-bottom:22px;">{ill_val}</div>
        <div style="display:flex;align-items:center;gap:16px;margin-bottom:14px;">
          <span style="font-size:48px;font-weight:900;color:#FACC15;">&darr;</span>
          <span style="font-size:26px;font-weight:800;color:#FF7B7F;letter-spacing:2px;">{real_unit}</span>
        </div>
        <div style="display:inline-block;background:#E5484D;padding:14px 30px;border-radius:12px;font-size:{real_sz}px;font-weight:900;line-height:0.94;letter-spacing:-3px;box-shadow:0 18px 46px rgba(229,72,77,0.45),0 14px 30px rgba(0,0,0,0.9);">{real_val}</div>
      </div>
    </div></body></html>"""

    # Thumb 2: Giant Brutal Red Strikethrough + Shocked Owner/Showroom
    right_panel2 = (
        f'<div style="position:absolute;right:0;top:0;width:64%;height:100%;{bg2_css}filter:contrast(1.15) saturate(1.15);"></div>'
        if p_bg2 else
        f'<div style="position:absolute;right:-30px;top:0;width:820px;height:720px;">{art_d}</div>'
    )
    t2 = head + f"""
    <div style="position:relative;width:1280px;height:720px;background:#0B0D11;overflow:hidden;">
      {right_panel2}
      <div style="position:absolute;inset:0;background:linear-gradient(90deg,#0B0D11 38%,rgba(11,13,17,0.84) 58%,rgba(11,13,17,0.05) 100%);"></div>
      <div style="position:absolute;left:56px;top:82px;width:620px;">
        <div class="mono" style="display:inline-block;border:2px solid #FACC15;color:#FACC15;background:rgba(11,13,17,0.9);padding:8px 18px;border-radius:8px;font-size:22px;font-weight:800;letter-spacing:1.5px;margin-bottom:26px;">{eyebrow}</div>
        <div style="position:relative;display:inline-block;font-size:110px;font-weight:900;color:#94A3B8;line-height:0.94;margin-bottom:26px;">
          {ill_val}<div style="position:absolute;left:-14px;right:-14px;top:50%;height:16px;background:#E5484D;border:3px solid #0B0D11;border-radius:6px;transform:rotate(-5deg);"></div>
        </div><br/>
        <div style="display:inline-block;background:#E5484D;padding:16px 32px;border-radius:14px;font-size:108px;font-weight:900;line-height:0.94;letter-spacing:-3px;box-shadow:0 20px 46px rgba(0,0,0,0.9);">{real_val}</div>
      </div>
    </div></body></html>"""

    # Thumb 3: Urgent Question + Big Drop Graphic + Person Portrait
    left_panel3 = (
        f'<div style="position:absolute;left:0;top:0;width:58%;height:100%;{bg1_css}filter:contrast(1.16) saturate(1.12);"></div>'
        if p_bg1 else
        f'<div style="position:absolute;left:-40px;top:0;width:780px;height:720px;">{art_n}</div>'
    )
    t3 = head + f"""
    <div style="position:relative;width:1280px;height:720px;background:#0B0D11;overflow:hidden;">
      {left_panel3}
      <div style="position:absolute;inset:0;background:linear-gradient(270deg,#0B0D11 38%,rgba(11,13,17,0.88) 58%,rgba(11,13,17,0.10) 100%);"></div>
      <div style="position:absolute;right:56px;top:76px;width:590px;z-index:5;">
        <div style="display:inline-block;background:#E5484D;color:#FFF;padding:8px 18px;border-radius:6px;font-size:22px;font-weight:900;letter-spacing:1.5px;margin-bottom:20px;">{eyebrow}</div>
        <div style="font-size:74px;font-weight:900;line-height:1.0;letter-spacing:-2px;color:#FACC15;text-shadow:0 6px 24px rgba(0,0,0,0.95);margin-bottom:28px;">{wend_q}</div>
        <div style="background:rgba(20,24,33,0.95);border:2px solid rgba(255,255,255,0.16);border-radius:14px;padding:24px;box-shadow:0 18px 46px rgba(0,0,0,0.9);">
          <div style="display:flex;justify-content:space-between;margin-bottom:8px;font-size:22px;font-weight:800;"><span class="mono" style="color:#22C55E;">{ill_unit}</span><span>{ill_val}</span></div>
          <div style="height:26px;border-radius:6px;background:#22C55E;margin-bottom:20px;"></div>
          <div style="display:flex;justify-content:space-between;margin-bottom:8px;font-size:22px;font-weight:800;"><span class="mono" style="color:#FF8A8E;">{real_unit}</span><span style="color:#FF6469;font-size:30px;font-weight:900;">{real_val}</span></div>
          <div style="height:28px;border-radius:6px;background:#0B0D11;border:2px solid rgba(229,72,77,0.5);overflow:hidden;"><div style="width:28%;height:100%;background:#E5484D;"></div></div>
        </div>
      </div>
    </div></body></html>"""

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
