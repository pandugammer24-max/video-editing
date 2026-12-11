"""Slice aligned voiceover into fast 3-4 second visual shots, enrich beats via Gemini
(with deterministic offline fallback), and generate watermark-free 16:9 2D cartoon
illustrations via Gemini Image API when available.
"""

from __future__ import annotations

import argparse
import base64
import importlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

_gs = importlib.import_module("01_generate_script")
call_gemini = _gs.call_gemini
parse_json_lenient = _gs.parse_json_lenient

MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models?key={key}"
GEN_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
PREDICT_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:predict?key={key}"

ALL_SHOT_TYPES = (
    "stat_slam",
    "bar_waterfall",
    "split_compare",
    "cash_flow_diagram",
    "line_trend_chart",
    "ledger_receipt",
    "timeline_step",
    "owner_spotlight",
    "ai_wide_pan",
    "ai_punch_crop",
)

STYLE_PREFIX = (
    "Clean polished 2D editorial cartoon illustration, Money Mechanics documentary style, "
    "thick clean black ink outlines, muted moody dark charcoal and slate tones with emerald green and amber accents, "
    "simple minimal cartoon facial features, uncluttered business environment, "
    "NO anime, NO realistic 3D, NO text, NO numbers, NO letters, NO watermark, widescreen 16:9: "
)

AVATAR_TAG = (
    "45-year-old slightly chubby businessman with messy brown hair in dark navy blazer and light shirt, "
)

_NUM_WORD = (
    r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|"
    r"sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
    r"hundred|thousand|million|billion)"
)


_ONES = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}


def _words_to_compact_figure(phrase: str) -> str:
    low = phrase.lower().replace("-", " ")
    tokens = low.split()
    unit = ""
    if tokens and tokens[-1].startswith("dollar"):
        unit = "$"
        tokens = tokens[:-1]
    elif tokens and tokens[-1] == "percent":
        unit = "%"
        tokens = tokens[:-1]
    elif tokens:
        unit = " " + tokens[-1].upper()
        tokens = tokens[:-1]
    total = 0
    cur = 0
    for t in tokens:
        if t in _ONES:
            cur += _ONES[t]
        elif t == "hundred":
            cur = max(1, cur) * 100
        elif t in ("thousand", "million", "billion"):
            mul = 1000 if t == "thousand" else (1_000_000 if t == "million" else 1_000_000_000)
            total += max(1, cur) * mul
            cur = 0
    val = total + cur
    if val <= 0:
        return phrase.upper()[:22]
    num_s = f"{val:,}"
    return f"${num_s}" if unit == "$" else (f"{num_s}%" if unit == "%" else f"{num_s}{unit}")


def extract_numbers(text: str) -> list[str]:
    pats = [
        r"\$\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:million|billion|thousand|k|m|b))?",
        r"\d[\d,]*(?:\.\d+)?\s?%",
        r"\b\d[\d,]*(?:\.\d+)?\s+(?:dollars?|bucks|percent|hours?|hrs|days?|months?|years?|minutes?)\b",
    ]
    found: list[str] = []
    for p in pats:
        for m in re.finditer(p, text, re.IGNORECASE):
            val = re.sub(r"\s+", " ", m.group(0)).strip().upper()
            if val and not any(val in f for f in found):
                found.append(val[:22])
    word_pat = rf"\b{_NUM_WORD}(?:[\s-]+{_NUM_WORD}){{0,4}}\s+(?:dollars?|percent|hours?|months?|years?)\b"
    for m in re.finditer(word_pat, text, re.IGNORECASE):
        compact = _words_to_compact_figure(m.group(0))
        if compact and compact not in found:
            found.append(compact)
    return found


def infer_accent(text: str) -> str:
    low = text.lower()
    if any(k in low for k in ("loss", "deficit", "debt", "drain", "fail", "vanish", "trap", "tax", "cost", "expense", "burn", "bankrupt", "shortfall", "zero", "negative", "risk", "fee", "waste")):
        return "red"
    if any(k in low for k in ("profit", "surplus", "revenue", "sales", "cash", "earn", "growth", "margin", "save", "clean", "income")):
        return "green"
    return "blue"


def slice_words_into_shots(words: list[dict], total_dur: float, pace: float = 3.5) -> list[dict]:
    """Guarantee continuous, non-overlapping 2.5-4.2s visual shots across the entire audio."""
    pace = max(2.4, min(4.2, pace))
    if not words:
        n = max(1, int(round(total_dur / pace)))
        return [
            {"id": i, "start": round(i * total_dur / n, 3), "end": round((i + 1) * total_dur / n, 3), "text": ""}
            for i in range(n)
        ]

    shots: list[dict] = []
    idx = 0
    cursor = 0.0
    n_words = len(words)

    while idx < n_words:
        start_idx = idx
        min_end = cursor + max(2.1, pace - 0.9)
        ideal_end = cursor + pace
        max_end = cursor + min(4.3, pace + 0.8)

        best_cut = idx
        best_score = 999.0
        j = idx
        while j < n_words:
            wt1 = float(words[j]["t1"])
            w_txt = words[j]["w"]
            if wt1 > max_end and j > start_idx:
                break
            if wt1 >= min_end or j == n_words - 1:
                dist = abs(wt1 - ideal_end)
                punct_bonus = -0.65 if w_txt.endswith((".", "!", "?")) else (-0.30 if w_txt.endswith((",", ";", ":")) else 0.0)
                score = dist + punct_bonus
                if score < best_score:
                    best_score = score
                    best_cut = j
            j += 1

        end_t = float(words[best_cut]["t1"])
        if best_cut < n_words - 1:
            next_t0 = float(words[best_cut + 1]["t0"])
            end_t = round((end_t + min(next_t0, end_t + 0.25)) / 2.0, 3)
        else:
            end_t = round(max(total_dur, end_t + 0.2), 3)

        end_t = max(round(cursor + 1.8, 3), end_t)
        txt = " ".join(words[k]["w"] for k in range(start_idx, best_cut + 1)).strip()
        shots.append({
            "id": len(shots),
            "start": round(cursor, 3),
            "end": end_t,
            "dur": round(end_t - cursor, 3),
            "text": txt,
        })
        cursor = end_t
        idx = best_cut + 1

    return shots


def fallback_shot_visual(shot: dict, title: str, prev_type: str, has_art: bool) -> dict:
    txt = shot["text"]
    low = txt.lower()
    nums = extract_numbers(txt)
    accent = infer_accent(txt)

    if nums and prev_type != "stat_slam":
        stype = "stat_slam"
    elif any(k in low for k in ("percent", "%", "margin", "ratio", "split")) and prev_type != "bar_waterfall":
        stype = "bar_waterfall"
    elif any(k in low for k in ("flow", "into", "before", "from", "to ", "leaving", "absorb")) and prev_type != "cash_flow_diagram":
        stype = "cash_flow_diagram"
    elif any(k in low for k in ("rise", "drop", "grow", "fall", "trend", "month", "year", "decline")) and prev_type != "line_trend_chart":
        stype = "line_trend_chart"
    elif any(k in low for k in ("invoice", "bill", "payroll", "fee", "rent", "check", "receipt", "ledger")) and prev_type != "ledger_receipt":
        stype = "ledger_receipt"
    elif any(k in low for k in ("step", "first", "next", "then", "finally")) and prev_type != "timeline_step":
        stype = "timeline_step"
    elif len(nums) >= 2 and prev_type != "split_compare":
        stype = "split_compare"
    else:
        cycle = ["owner_spotlight", "cash_flow_diagram", "split_compare", "line_trend_chart", "ledger_receipt", "bar_waterfall"]
        if has_art:
            cycle = ["ai_wide_pan", "stat_slam", "ai_punch_crop", "cash_flow_diagram", "split_compare", "line_trend_chart"]
        stype = cycle[shot["id"] % len(cycle)]
        if stype == prev_type:
            stype = cycle[(shot["id"] + 1) % len(cycle)]

    clean_snip = re.sub(r"[^a-zA-Z0-9\s,'$-]", "", txt)[:140]
    need_avatar = any(k in low for k in ("he ", "his ", "owner", "founder", "marcus", "you ", "your "))
    prompt = f"{STYLE_PREFIX}{AVATAR_TAG if need_avatar else ''}business scene for {title}: {clean_snip}"

    _STOP = {"BEFORE", "AFTER", "EACH", "THEIR", "ABOUT", "WHICH", "THERE", "THESE", "THOSE", "INTO", "FROM", "WITH", "OVER", "UNDER", "ONLY"}
    words_up = [re.sub(r"[^A-Za-z0-9$%.-]", "", w).upper() for w in txt.split() if len(w) > 3]
    words_up = [w for w in words_up if w not in _STOP][:4]
    hero = nums[0] if nums else (" ".join(words_up[:3]) or "UNIT REALITY")
    tag = " ".join(words_up[:2]) if nums and len(words_up) >= 2 and not any(w in hero for w in words_up[:2]) else ("LOSS ALERT" if accent == "red" else ("REVENUE" if accent == "green" else "KEY FIGURE"))
    if tag == hero:
        tag = "KEY FIGURE"

    presets = ["balcony_owner", "desk_audit", "cashflow_storefront", "topdown_invoices", "midnight_office", "sober_portrait", "institutional_firms"]
    return {
        "shot_type": stype,
        "svg_preset": presets[shot["id"] % len(presets)],
        "accent": accent,
        "tag": tag[:18],
        "hero": hero[:26],
        "prompt": prompt,
        "bars": [
            {"label": "GROSS", "value": nums[0][:16] if nums else "100%", "pct": 92, "accent": "green"},
            {"label": "COSTS", "value": nums[1][:16] if len(nums) > 1 else "DIRECT", "pct": 66, "accent": "red"},
            {"label": "NET", "value": "SURPLUS" if accent == "green" else "PRESSURE", "pct": 20 if accent == "red" else 44, "accent": accent},
        ],
        "split_left": {"label": "EXPECTED", "value": nums[0][:18] if nums else "HIGH SALES", "accent": "green"},
        "split_right": {"label": "REALITY", "value": nums[1][:18] if len(nums) > 1 else "THIN NET", "accent": "red"},
        "receipt_rows": [
            {"k": "INFLOW", "v": nums[0][:16] if nums else "GROSS"},
            {"k": "OUTFLOW", "v": nums[1][:16] if len(nums) > 1 else "EXPENSES"},
            {"k": "RESULT", "v": "DEFICIT" if accent == "red" else "MARGIN"},
        ],
        "flow_nodes": [
            {"title": "INFLOW", "val": nums[0][:14] if nums else "REVENUE", "accent": "green"},
            {"title": "COSTS", "val": nums[1][:14] if len(nums) > 1 else "OVERHEAD", "accent": "red"},
            {"title": "NET", "val": "RESULT", "accent": accent},
        ],
        "steps": [
            {"title": "COLLECT", "sub": nums[0][:16] if nums else "REVENUE"},
            {"title": "DEDUCT", "sub": nums[1][:16] if len(nums) > 1 else "COSTS"},
            {"title": "REMAINS", "sub": "NET MARGIN"},
        ],
    }


def enrich_shots_with_gemini(shots: list[dict], title: str, api_key: str, model: str = "") -> list[dict]:
    if not api_key:
        return []
    enriched: dict[int, dict] = {}
    batch_sz = 24
    for s in range(0, len(shots), batch_sz):
        chunk = [{"id": x["id"], "text": x["text"]} for x in shots[s : s + batch_sz]]
        prompt = f"""You are directing high-retention 3.5-second visual cuts for the finance documentary "{title}".
Pick diverse visual layouts so NO two adjacent shots look alike.

Allowed `shot_type`:
- "ai_wide_pan": 2D cartoon illustration of physical setting/action
- "ai_punch_crop": zoom detail onto key character/object
- "owner_spotlight": 2D editorial cartoon office/operations scene with animated lighting
- "stat_slam": giant bold hero number/phrase from `text`
- "bar_waterfall": 2-3 horizontal percentage/cost bars from `text`
- "split_compare": 2-panel side-by-side comparison
- "cash_flow_diagram": 3-node money flow arrow diagram (INFLOW -> COSTS -> NET)
- "line_trend_chart": rising/falling financial curve chart
- "ledger_receipt": 3-row bank dashboard / invoice card
- "timeline_step": 3-step sequential progression

STRICT RULES:
1. NEVER invent numbers not in `text`. Put concise qualitative labels if no figure exists in `text`.
2. `tag` <= 2 words uppercase (must differ from `hero`). `hero` <= 4 words uppercase.
3. `accent`: "green" | "red" | "blue".

BEATS:
{json.dumps(chunk)}

Return JSON array ONLY matching id keys."""
        try:
            raw = call_gemini(api_key, prompt, model=model, json_mode=True)
            arr = parse_json_lenient(raw)
            if isinstance(arr, dict):
                arr = arr.get("shots") or arr.get("beats") or []
            for item in arr:
                if isinstance(item, dict) and "id" in item:
                    enriched[int(item["id"])] = item
            time.sleep(0.8)
        except Exception as e:
            print(f"[shots-ai] Batch {s} note ({e}); using offline planner.")
    return [enriched.get(x["id"], {}) for x in shots]


def _discover_gemini_image_models(api_key: str) -> tuple[list[str], list[str]]:
    flash_img, imagen_models = [], []
    try:
        url = MODELS_URL.format(key=urllib.parse.quote(api_key.strip(), safe=""))
        with urllib.request.urlopen(url, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for m in data.get("models", []):
            name = m.get("name", "").replace("models/", "")
            methods = m.get("supportedGenerationMethods", [])
            low = name.lower()
            if "generateContent" in methods and "image" in low:
                flash_img.append(name)
            elif "predict" in methods and "imagen" in low:
                imagen_models.append(name)
    except Exception:
        pass
    for fb in ("gemini-2.5-flash-image", "gemini-2.0-flash-exp-image-generation"):
        if fb not in flash_img:
            flash_img.append(fb)
    return flash_img[:3], imagen_models[:2]


def generate_gemini_art(shots: list[dict], art_dir: Path, api_key: str, max_art_images: int = 18) -> bool:
    """Try watermark-free Gemini Image API for hero 2D editorial cartoon scenes; stops cleanly on quota."""
    if not api_key:
        return False
    art_dir.mkdir(parents=True, exist_ok=True)
    flash_models, imagen_models = _discover_gemini_image_models(api_key)
    key_q = urllib.parse.quote(api_key.strip(), safe="")

    n = len(shots)
    step = max(1, (n + max_art_images - 1) // max_art_images)
    tasks = []
    for i in range(0, n, step):
        if len(tasks) >= max_art_images:
            break
        tasks.append((len(tasks), shots[i]["prompt"]))

    ok_files: list[Path] = []
    for aid, pr in tasks:
        out = art_dir / f"scene_{aid:03d}.png"
        saved = False
        # Try generateContent image models first
        for gm in flash_models:
            if saved:
                break
            try:
                body = {
                    "contents": [{"parts": [{"text": pr}]}],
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
                        out.write_bytes(raw_img)
                        ok_files.append(out)
                        saved = True
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    print(f"[art-gemini] Key lacks image generation permission ({e.code}); using 2D vector scenes.")
                    return len(ok_files) > 0
                if e.code == 429:
                    print(f"[art-gemini] Free-tier RPM limit reached after {len(ok_files)} images.")
                    break
            except Exception:
                continue

        if not saved and not ok_files and imagen_models:
            for im in imagen_models:
                try:
                    body = {"instances": [{"prompt": pr}], "parameters": {"sampleCount": 1, "aspectRatio": "16:9"}}
                    req = urllib.request.Request(
                        PREDICT_URL.format(model=im, key=key_q),
                        data=json.dumps(body).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=35) as r:
                        res = json.loads(r.read().decode("utf-8"))
                    b64 = res.get("predictions", [{}])[0].get("bytesBase64Encoded")
                    if b64:
                        raw_img = base64.b64decode(b64)
                        out.write_bytes(raw_img)
                        ok_files.append(out)
                        saved = True
                        break
                except Exception:
                    continue
        if not saved and not ok_files:
            break
        time.sleep(1.1)

    print(f"[art-gemini] Generated {len(ok_files)} watermark-free 2D scenes.")
    if not ok_files:
        return False

    for i, sh in enumerate(shots):
        sh["art_file"] = ok_files[i % len(ok_files)].name
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--pace", type=float, default=3.5)
    ap.add_argument("--max-art", type=int, default=18)
    ap.add_argument("--skip-art", action="store_true")
    args = ap.parse_args()

    wdir = Path(args.work_dir)
    audio_dir = wdir / "audio"
    words = json.loads((audio_dir / "words_tight.json").read_text(encoding="utf-8"))
    sb_path = wdir / "storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8")) if sb_path.exists() else {}
    title = sb.get("title") or "Business Economics Documentary"
    total_dur = round(words[-1]["t1"] + 0.5, 2) if words else 60.0

    raw_shots = slice_words_into_shots(words, total_dur, pace=args.pace)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    ai_meta = enrich_shots_with_gemini(raw_shots, title, api_key) if api_key else []

    # First pass to build candidate prompts so Gemini Image can inspect them if enabled
    tmp_shots: list[dict[str, Any]] = []
    prev_t = ""
    for i, sh in enumerate(raw_shots):
        fb = fallback_shot_visual(sh, title, prev_t, False)
        ai = ai_meta[i] if i < len(ai_meta) and isinstance(ai_meta[i], dict) else {}
        scene_desc = str(ai.get("scene_prompt", "")).strip()
        sh_copy = dict(sh)
        sh_copy["prompt"] = f"{STYLE_PREFIX}{scene_desc}" if scene_desc else fb["prompt"]
        tmp_shots.append(sh_copy)
        prev_t = fb["shot_type"]

    has_art = False
    art_dir = wdir / "shots_art"
    if not args.skip_art and api_key:
        has_art = generate_gemini_art(tmp_shots, art_dir, api_key, max_art_images=args.max_art)

    prev_type = ""
    merged: list[dict[str, Any]] = []
    for i, sh in enumerate(raw_shots):
        fb = fallback_shot_visual(sh, title, prev_type, has_art)
        ai = ai_meta[i] if i < len(ai_meta) and isinstance(ai_meta[i], dict) else {}

        stype = ai.get("shot_type", fb["shot_type"])
        if stype in ("ai_wide_pan", "ai_punch_crop") and not has_art:
            stype = fb["shot_type"]
        if stype not in ALL_SHOT_TYPES or stype == prev_type:
            stype = fb["shot_type"]
            if stype == prev_type:
                stype = "cash_flow_diagram" if prev_type != "cash_flow_diagram" else "split_compare"
        prev_type = stype

        tag = str(ai.get("tag") or fb["tag"])[:18].upper()
        hero = str(ai.get("hero") or fb["hero"])[:26].upper()
        if tag == hero:
            tag = fb["tag"]

        merged.append({
            "id": sh["id"],
            "start": sh["start"],
            "end": sh["end"],
            "dur": sh["dur"],
            "text": sh["text"],
            "shot_type": stype,
            "svg_preset": fb["svg_preset"],
            "art_file": tmp_shots[i].get("art_file", "") if has_art else "",
            "accent": ai.get("accent", fb["accent"]) if ai.get("accent") in ("green", "red", "blue") else fb["accent"],
            "tag": tag,
            "hero": hero,
            "prompt": tmp_shots[i]["prompt"],
            "bars": ai.get("bars") if isinstance(ai.get("bars"), list) and ai.get("bars") else fb["bars"],
            "split_left": ai.get("split_left") or fb["split_left"],
            "split_right": ai.get("split_right") or fb["split_right"],
            "receipt_rows": ai.get("receipt_rows") if isinstance(ai.get("receipt_rows"), list) and ai.get("receipt_rows") else fb["receipt_rows"],
            "flow_nodes": ai.get("flow_nodes") if isinstance(ai.get("flow_nodes"), list) and ai.get("flow_nodes") else fb["flow_nodes"],
            "steps": ai.get("steps") if isinstance(ai.get("steps"), list) and ai.get("steps") else fb["steps"],
            "trans": ("slide_left", "zoom_in", "wipe_up", "cut")[i % 4],
        })

    (wdir / "shots.json").write_text(json.dumps(merged, indent=2), encoding="utf-8")
    print(f"[shots] Planned {len(merged)} dynamic shots (~{total_dur/max(1,len(merged)):.2f}s avg per cut) -> {wdir / 'shots.json'}")


if __name__ == "__main__":
    main()
