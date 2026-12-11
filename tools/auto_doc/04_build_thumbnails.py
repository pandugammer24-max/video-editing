"""Build 3 YouTube-ready 1280x720 (< 2 MB) thumbnails from storyboard.json
using Money Mechanics SVG art + MagnatesMedia / How Money Works / Wendover layouts.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import subprocess
from pathlib import Path

from svg_scenes import render_svg_scene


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
            "--disable-dev-shm-usage", "--hide-scrollbars", "--window-size=1280,720",
            f"--screenshot={png_path.resolve()}", html_uri,
        ], check=True)
        return
    # Playwright fallback (installed by hyperframes setup)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1280, "height": 720})
        page.goto(html_uri, wait_until="networkidle")
        page.screenshot(path=str(png_path))
        b.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True)
    args = ap.parse_args()

    wdir = Path(args.work_dir).resolve()
    sb = json.loads((wdir / "storyboard.json").read_text(encoding="utf-8"))
    t = sb.get("thumbnail", {})
    eyebrow = html.escape(t.get("headline_eyebrow", "THE REAL MATH"))
    ill_raw = str(t.get("illusion_value", "$100"))
    real_raw = str(t.get("real_value", "$47.64"))
    ill_sz1 = 100 if len(ill_raw) <= 5 else (80 if len(ill_raw) <= 7 else 62)
    real_sz1 = 76 if len(real_raw) <= 6 else (62 if len(real_raw) <= 8 else 50)
    ill_val = html.escape(ill_raw)
    ill_unit = html.escape(t.get("illusion_unit", "PER HOUR"))
    real_val = html.escape(real_raw)
    real_unit = html.escape(t.get("real_unit", "PER HOUR"))
    wend_q = html.escape(t.get("wendover_question", "WHERE IT GOES"))

    fonts_css = (wdir / "project" / "assets" / "fonts" / "fonts.css").as_uri()
    out_dir = wdir / "thumbnails"
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = wdir / "tmp_thumbs"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    head = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<link rel="stylesheet" href="{fonts_css}"/>
<style>*{{box-sizing:border-box;margin:0;padding:0;}} html,body{{width:1280px;height:720px;overflow:hidden;background:#0E1014;color:#FFF;font-family:'Montserrat',sans-serif;}} .mono{{font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;}}</style>
</head><body>"""

    art_left = render_svg_scene("balcony_owner", uid="th1l")
    art_right = render_svg_scene("sober_portrait", uid="th1r")
    art_desk = render_svg_scene("topdown_invoices", uid="th2")
    art_night = render_svg_scene("midnight_office", uid="th3")

    t1 = head + f"""
    <div style="position:relative;width:1280px;height:720px;display:flex;background:#0E1014;">
      <div style="position:relative;width:640px;height:720px;overflow:hidden;">
        <div style="position:absolute;left:-120px;top:0;width:720px;height:720px;">{art_left}</div>
        <div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(14,16,20,0.0) 0%,rgba(14,16,20,0.0) 42%,rgba(14,16,20,0.88) 76%);"></div>
        <div style="position:absolute;left:315px;top:200px;width:290px;">
          <div style="display:inline-block;padding:6px 14px;border:2px solid #22C55E;color:#22C55E;border-radius:6px;font-weight:800;font-size:20px;letter-spacing:2px;margin-bottom:14px;">{ill_unit}</div>
          <div style="font-size:{ill_sz1}px;font-weight:900;line-height:0.95;letter-spacing:-3px;">{ill_val}</div>
        </div>
        <div style="position:absolute;left:0;bottom:0;width:100%;height:8px;background:#22C55E;"></div>
      </div>
      <div style="position:relative;width:640px;height:720px;overflow:hidden;">
        <div style="position:absolute;right:-70px;top:0;width:720px;height:720px;transform:scaleX(-1);">{art_right}</div>
        <div style="position:absolute;inset:0;background:linear-gradient(270deg,rgba(14,16,20,0.0) 0%,rgba(14,16,20,0.0) 44%,rgba(14,16,20,0.92) 78%);"></div>
        <div style="position:absolute;left:48px;top:200px;width:280px;">
          <div style="display:inline-block;padding:6px 14px;border:2px solid #E5484D;color:#FF8A8E;border-radius:6px;font-weight:800;font-size:20px;letter-spacing:2px;margin-bottom:14px;">{real_unit}</div>
          <div style="display:inline-block;background:#E5484D;padding:8px 16px;border-radius:10px;font-size:{real_sz1}px;font-weight:900;line-height:0.95;letter-spacing:-2px;">{real_val}</div>
        </div>
        <div style="position:absolute;left:0;bottom:0;width:100%;height:8px;background:#E5484D;"></div>
      </div>
      <div style="position:absolute;left:640px;top:360px;transform:translate(-50%,-50%);width:70px;height:70px;border-radius:50%;background:#0E1014;border:4px solid #FFF;display:flex;align-items:center;justify-content:center;font-size:32px;font-weight:900;">&rarr;</div>
    </div></body></html>"""

    t2 = head + f"""
    <div style="position:relative;width:1280px;height:720px;background:#0E1014;overflow:hidden;">
      <div style="position:absolute;right:-40px;top:0;width:900px;height:720px;">{art_desk}</div>
      <div style="position:absolute;inset:0;background:linear-gradient(90deg,#0E1014 44%,rgba(14,16,20,0.22) 86%);"></div>
      <div style="position:absolute;left:70px;top:92px;width:620px;">
        <div class="mono" style="display:inline-flex;align-items:center;gap:10px;padding:10px 18px;border:2px solid rgba(255,255,255,0.18);border-radius:8px;font-size:22px;font-weight:700;color:#E2E8F0;margin-bottom:28px;">
          <span style="width:12px;height:12px;border-radius:50%;background:#22C55E;"></span>{eyebrow}
        </div>
        <div style="position:relative;display:inline-block;font-size:122px;font-weight:900;color:#9CA3AF;line-height:0.95;margin-bottom:28px;">
          {ill_val}<div style="position:absolute;left:-14px;right:-14px;top:52%;height:16px;background:#E5484D;border:3px solid #0E1014;border-radius:6px;transform:rotate(-5deg);"></div>
        </div><br/>
        <div style="display:inline-block;background:#E5484D;padding:16px 32px;border-radius:14px;font-size:126px;font-weight:900;line-height:0.92;letter-spacing:-4px;box-shadow:0 20px 46px rgba(0,0,0,0.85);">{real_val}</div>
      </div>
    </div></body></html>"""

    t3 = head + f"""
    <div style="position:relative;width:1280px;height:720px;background:#0E1014;overflow:hidden;">
      <div style="position:absolute;left:-30px;top:0;width:900px;height:720px;">{art_night}</div>
      <div style="position:absolute;inset:0;background:linear-gradient(90deg,rgba(14,16,20,0.12),#0E1014 60%);"></div>
      <div style="position:absolute;left:600px;top:88px;width:610px;">
        <div class="mono" style="display:inline-block;border-left:5px solid #E5484D;background:#161B23;padding:8px 16px;border-radius:6px;font-size:22px;font-weight:700;color:#FF8A8E;margin-bottom:22px;">{eyebrow}</div>
        <div style="font-size:74px;font-weight:900;line-height:1.0;letter-spacing:-2px;margin-bottom:32px;">{wend_q}</div>
        <div style="background:#151921;border:2px solid rgba(255,255,255,0.14);border-radius:14px;padding:24px;">
          <div style="display:flex;justify-content:space-between;margin-bottom:8px;font-size:22px;font-weight:700;"><span class="mono" style="color:#22C55E;">{ill_unit}</span><span>{ill_val}</span></div>
          <div style="height:26px;border-radius:6px;background:#22C55E;margin-bottom:20px;"></div>
          <div style="display:flex;justify-content:space-between;margin-bottom:8px;font-size:22px;font-weight:700;"><span class="mono" style="color:#FF8A8E;">{real_unit}</span><span style="color:#FF6469;font-size:32px;font-weight:900;">{real_val}</span></div>
          <div style="height:28px;border-radius:6px;background:#0B0D11;border:2px dashed rgba(255,255,255,0.2);overflow:hidden;"><div style="width:46%;height:100%;background:#E5484D;"></div></div>
        </div>
      </div>
    </div></body></html>"""

    for idx, (slug, markup) in enumerate([
        ("thumb_01_magnates_split", t1),
        ("thumb_02_hmw_strikethrough", t2),
        ("thumb_03_wendover_bars", t3),
    ], 1):
        hp = tmp_dir / f"{slug}.html"
        pp = out_dir / f"{slug}.png"
        jp = out_dir / f"{slug}.jpg"
        hp.write_text(markup, encoding="utf-8")
        screenshot_html(hp, pp)
        subprocess.run(["ffmpeg", "-y", "-i", str(pp), "-q:v", "2", str(jp)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"[thumb {idx}/3] {jp} ({jp.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
