"""Slice aligned voiceover into 5-second dialogue-synced beats, design unique
visual scene prompts via Gemini, and generate 1 bespoke 16:9 illustration per
shot using the creator's Paid Gemini Image API (zero template repetition).
"""

from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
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

DARK_STYLE_PREFIX = (
    "Clean polished 2D editorial cartoon illustration, Money Mechanics documentary style, "
    "thick clean black ink outlines, muted moody dark charcoal and slate tones with emerald green and warm amber accents, "
    "simple minimal cartoon facial features, distinct varied camera composition and environment, "
    "strictly NO anime, NO text, NO words, NO numbers, NO letters, NO watermark, widescreen 16:9: "
)

STICKMAN_STYLE_PREFIX = (
    "Casual Finance (@CasuallyFinance) minimalist 2D hand-drawn stickman cartoon on pure solid bright white #FFFFFF background, "
    "bold clean black ink outlines, round warm peach head stickman character with spiky black hair and expressive dot eyes, "
    "flat solid emerald green money and bold red/yellow props, varied camera angles and distinct scene action, "
    "strictly NO gradients, NO dark background, NO text clutter, NO letters, NO watermark, widescreen 16:9: "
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
        unit, tokens = "$", tokens[:-1]
    elif tokens and tokens[-1] == "percent":
        unit, tokens = "%", tokens[:-1]
    elif tokens:
        unit, tokens = " " + tokens[-1].upper(), tokens[:-1]
    total, cur = 0, 0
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
    return f"${val:,}" if unit == "$" else (f"{val:,}%" if unit == "%" else f"{val:,}{unit}")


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
    if any(k in low for k in ("loss", "deficit", "debt", "drain", "fail", "vanish", "trap", "tax", "cost", "expense", "burn", "bankrupt", "shortfall", "zero", "negative", "risk", "fee", "waste", "unsold", "pressure")):
        return "red"
    if any(k in low for k in ("profit", "surplus", "revenue", "sales", "cash", "earn", "growth", "margin", "save", "clean", "income")):
        return "green"
    return "blue"


def slice_words_into_shots(words: list[dict], total_dur: float, pace: float = 5.0) -> list[dict]:
    """Slice continuous dialogue into clean ~5s beats snapped to sentence/clause endings."""
    pace = max(2.5, min(6.5, pace))
    if not words:
        n = max(1, int(round(total_dur / pace)))
        return [
            {"id": i, "start": round(i * total_dur / n, 3), "end": round((i + 1) * total_dur / n, 3), "dur": round(total_dur / n, 3), "text": ""}
            for i in range(n)
        ]

    # Merge any leftover split numeric fragments inside loaded words_tight.json
    clean_words: list[dict] = []
    for item in words:
        if clean_words and re.match(r"^(?:[,.]\d+|[,.?!%]+|-[a-zA-Z0-9]+|'[a-zA-Z]+)$", item["w"]):
            clean_words[-1] = {
                "w": clean_words[-1]["w"] + item["w"],
                "t0": clean_words[-1]["t0"],
                "t1": max(clean_words[-1]["t1"], item["t1"]),
            }
        else:
            clean_words.append(dict(item))

    shots: list[dict] = []
    idx = 0
    cursor = 0.0
    n_words = len(clean_words)

    while idx < n_words:
        start_idx = idx
        min_end = cursor + max(3.2, pace - 1.2)
        ideal_end = cursor + pace
        max_end = cursor + min(6.2, pace + 1.0)

        best_cut = idx
        best_score = 999.0
        j = idx
        while j < n_words:
            wt1 = float(clean_words[j]["t1"])
            w_txt = clean_words[j]["w"]
            if wt1 > max_end and j > start_idx:
                break
            if wt1 >= min_end or j == n_words - 1:
                dist = abs(wt1 - ideal_end)
                punct_bonus = -0.85 if w_txt.endswith((".", "!", "?")) else (-0.35 if w_txt.endswith((",", ";", ":")) else 0.0)
                score = dist + punct_bonus
                if score < best_score:
                    best_score = score
                    best_cut = j
            j += 1

        end_t = float(clean_words[best_cut]["t1"])
        if best_cut < n_words - 1:
            next_t0 = float(clean_words[best_cut + 1]["t0"])
            end_t = round((end_t + min(next_t0, end_t + 0.25)) / 2.0, 3)
        else:
            end_t = round(max(total_dur, end_t + 0.2), 3)

        end_t = max(round(cursor + 2.0, 3), end_t)
        txt = " ".join(clean_words[k]["w"] for k in range(start_idx, best_cut + 1)).strip()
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


def enrich_shots_with_gemini(shots: list[dict], title: str, theme: str, api_key: str) -> list[dict]:
    """Generate a UNIQUE visual scene prompt per ~5s dialogue line so zero scenes repeat."""
    if not api_key or not shots:
        return []
    enriched: dict[int, dict] = {}
    batch_sz = 40
    style_hint = (
        "Casual Finance 2D hand-drawn stickman scene on pure white #FFFFFF background (peach round-head spiky-hair stickman interacting with literal props, objects, charts, or people from the dialogue)"
        if theme == "casual_stickman"
        else "Money Mechanics 2D editorial cartoon scene (45yo dark-navy-blazer owner, realistic business settings, machinery, contracts, close-up POV hands, varied wide/medium/close camera angles)"
    )

    def _run_batch(s: int) -> list[dict]:
        chunk = [{"id": x["id"], "text": x["text"]} for x in shots[s : s + batch_sz]]
        prompt = f"""You are storyboarding a high-retention documentary titled "{title}" where the visual changes EVERY 5 seconds directly matching the spoken dialogue.
Visual style: {style_hint}.

For EACH 5-second dialogue beat below, write a SPECIFIC, LITERAL, DIFFERENT visual scene (`scene_prompt`) showing what the narrator is describing in that exact moment.
STRICT ANTI-REPETITION RULES:
1. EVERY `scene_prompt` MUST show a distinct camera shot, location, action, or prop matching `text` (e.g., clock reading 4:47, three signed contracts on counter, celebrating sales manager, stacks of 30 parked showroom bikes, hand holding calculator over ledger, lender bank vault/floorplan line, $500 discount handshake). NEVER output generic "businessman sitting at desk" twice!
2. Strictly NO text/words/letters inside `scene_prompt` (keep generated artwork visual-only).
3. Put `overlay_figure` ONLY if `text` explicitly speaks an exact dollar figure, percentage, or quantity (e.g. "$45,000", "13%", "$5,850", "30 BIKES"); otherwise leave `overlay_figure` as `""` so clean scenes stay uncluttered.
4. `overlay_tag`: 1-2 short uppercase words ONLY when `overlay_figure` is non-empty.
5. `accent`: "green" | "red" | "blue".

DIALOGUE BEATS:
{json.dumps(chunk)}

Return JSON array ONLY:
[
  {{
    "id": 0,
    "scene_prompt": "Literal distinct visual scene matching exact dialogue",
    "overlay_figure": "$45,000",
    "overlay_tag": "GROSS SALES",
    "accent": "green"
  }}
]"""
        raw = call_gemini(api_key, prompt, json_mode=True)
        arr = parse_json_lenient(raw)
        if isinstance(arr, dict):
            arr = arr.get("shots") or arr.get("beats") or []
        return [item for item in arr if isinstance(item, dict) and "id" in item]

    # Probe Batch 0 first to lock the fastest working Gemini model (or fail fast if quota is 0)
    try:
        for item in _run_batch(0):
            enriched[int(item["id"])] = item
    except Exception as e:
        print(f"[shots-ai] Gemini text unavailable ({e}); using fast literal dialogue prompts.")
        return []

    starts = list(range(batch_sz, len(shots), batch_sz))
    if starts:
        print(f"[shots-ai] Planning {len(starts)} remaining prompt batch(es) in parallel...")
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = {ex.submit(_run_batch, s): s for s in starts}
            for fut in as_completed(futs):
                s = futs[fut]
                try:
                    for item in fut.result():
                        enriched[int(item["id"])] = item
                except Exception as e:
                    print(f"[shots-ai] Batch {s} note ({e}); using literal dialogue fallback.")
    return [enriched.get(x["id"], {}) for x in shots]


def _discover_gemini_image_endpoints(api_key: str) -> list[tuple[str, str, bool]]:
    """Return ordered list of (kind='predict'|'generate', model_name, supports_aspect) candidates."""
    predict_models, gen_models = [], []
    try:
        url = MODELS_URL.format(key=urllib.parse.quote(api_key.strip(), safe=""))
        with urllib.request.urlopen(url, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for m in data.get("models", []):
            name = m.get("name", "").replace("models/", "")
            methods = m.get("supportedGenerationMethods", [])
            low = name.lower()
            if "predict" in methods and "imagen" in low:
                predict_models.append(name)
            elif "generateContent" in methods and "image" in low:
                gen_models.append(name)
    except Exception as e:
        print(f"[art-gemini] Model discovery note: {e}")

    ordered: list[tuple[str, str, bool]] = []
    # Prefer fast Imagen 16:9 native models, then Gemini Flash Image models
    for im in sorted(set(predict_models), key=lambda x: (0 if "fast" in x else 1, x)):
        ordered.append(("predict", im, True))
    for gm in sorted(set(gen_models), key=lambda x: (0 if "2.5" in x else 1, x)):
        ordered.append(("generate", gm, "2.0-flash-exp" not in gm.lower()))

    for kind, fb, asp in [
        ("predict", "imagen-4.0-fast-generate-001", True),
        ("predict", "imagen-3.0-generate-002", True),
        ("generate", "gemini-2.5-flash-image", True),
        ("generate", "gemini-2.0-flash-exp-image-generation", False),
    ]:
        if not any(x[1] == fb for x in ordered):
            ordered.append((kind, fb, asp))
    return ordered


def _call_single_image(ep: tuple[str, str, bool], prompt: str, key_q: str) -> tuple[bytes | None, str]:
    kind, model, use_aspect = ep
    if kind == "predict":
        url = PREDICT_URL.format(model=model, key=key_q)
        body = {
            "instances": [{"prompt": prompt}],
            "parameters": {"sampleCount": 1, "aspectRatio": "16:9"},
        }
    else:
        url = GEN_URL.format(model=model, key=key_q)
        gen_cfg: dict[str, Any] = {"responseModalities": ["IMAGE", "TEXT"]}
        if use_aspect:
            gen_cfg["imageConfig"] = {"aspectRatio": "16:9"}
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": gen_cfg,
        }

    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            res = json.loads(r.read().decode("utf-8"))
        if kind == "predict":
            b64 = res.get("predictions", [{}])[0].get("bytesBase64Encoded")
            if b64:
                raw = base64.b64decode(b64)
                return (raw if len(raw) > 5000 else None), ""
            return None, "Empty predict response"
        parts = res.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        inline = next((p["inlineData"] for p in parts if "inlineData" in p), None)
        if inline and inline.get("data"):
            raw = base64.b64decode(inline["data"])
            return (raw if len(raw) > 5000 else None), ""
        return None, "No inlineData image in response"
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", errors="ignore")[:220]
        return None, f"HTTP {e.code}: {msg}"
    except Exception as e:
        return None, str(e)


def generate_all_gemini_art(shots: list[dict], art_dir: Path, api_key: str, max_art_images: int = 300) -> int:
    """Generate 1 bespoke 16:9 AI illustration per 5s shot in parallel using Paid Gemini API."""
    if not api_key or not shots:
        return 0
    art_dir.mkdir(parents=True, exist_ok=True)
    endpoints = _discover_gemini_image_endpoints(api_key)
    key_q = urllib.parse.quote(api_key.strip(), safe="")
    print(f"[art-gemini] Candidate image endpoints: {[(k, m) for k, m, _ in endpoints[:6]]}")

    # Probe on shot 0 cleanly to lock the fastest working endpoint
    chosen_ep: tuple[str, str, bool] | None = None
    first_out = art_dir / "scene_000.png"
    for ep in endpoints:
        raw, err = _call_single_image(ep, shots[0]["prompt"], key_q)
        if raw:
            first_out.write_bytes(raw)
            shots[0]["art_file"] = first_out.name
            chosen_ep = ep
            print(f"[art-gemini] Locked active model: {ep[1]} ({ep[0]})")
            break
        print(f"[art-gemini] Endpoint {ep[1]} skipped -> {err}")

    if not chosen_ep:
        print("[art-gemini] No working Gemini image endpoint available for this key.")
        return 0

    target_shots = shots[1:max_art_images]
    alt_eps = [chosen_ep] + [e for e in endpoints if e != chosen_ep][:2]

    def worker(sh: dict) -> tuple[int, str]:
        sid = sh["id"]
        out = art_dir / f"scene_{sid:03d}.png"
        if out.exists() and out.stat().st_size > 5000:
            return sid, out.name
        for attempt in range(3):
            for ep in alt_eps:
                raw, err = _call_single_image(ep, sh["prompt"], key_q)
                if raw:
                    out.write_bytes(raw)
                    return sid, out.name
                if "HTTP 400" in err or "HTTP 404" in err:
                    continue
                if "HTTP 429" in err or "HTTP 503" in err:
                    time.sleep(2.5 * (attempt + 1))
        return sid, ""

    ok_count = 1
    print(f"[art-gemini] Generating {len(target_shots)} unique 16:9 scenes in parallel (6 workers)...")
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(worker, sh) for sh in target_shots]
        for fut in as_completed(futs):
            sid, fname = fut.result()
            if fname:
                shots[sid]["art_file"] = fname
                ok_count += 1
                if ok_count % 15 == 0:
                    print(f"[art-gemini] Progress: {ok_count}/{len(shots)} unique images generated...")

    # If total shots exceeded max_art_images or a rare individual call failed, assign distinct fallback
    done_files = [sh["art_file"] for sh in shots if sh.get("art_file")]
    if done_files:
        for sh in shots:
            if not sh.get("art_file"):
                sh["art_file"] = done_files[sh["id"] % len(done_files)]
    print(f"[art-gemini] Complete: {ok_count}/{len(shots)} unique AI scenes ready.")
    return ok_count


_GENERIC_WORDS = {
    "a", "an", "and", "are", "as", "at", "background", "black", "bold", "bright", "by", "cartoon",
    "clean", "dark", "dot", "editorial", "emerald", "eyes", "flat", "for", "from", "green", "hand",
    "head", "in", "ink", "is", "it", "minimal", "minimalist", "no", "of", "on", "or", "outlines",
    "peach", "pure", "red", "round", "scene", "simple", "solid", "spiky", "stickman", "strictly",
    "the", "to", "view", "white", "widescreen", "with", "yellow",
}


def _download_scenes_zip(url: str, dest_zip: Path) -> bool:
    u = url.strip()
    if not u:
        return False
    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    if "drive.google.com" in u:
        try:
            import gdown  # type: ignore

            out = gdown.download(u, str(dest_zip), quiet=False, fuzzy=True)
            if out and Path(out).exists() and Path(out).stat().st_size > 1000:
                return True
        except Exception as e:
            print(f"[art-custom] gdown note: {e}")
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=120) as resp, open(dest_zip, "wb") as f:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                f.write(chunk)
        return dest_zip.exists() and dest_zip.stat().st_size > 1000
    except Exception as e:
        print(f"[art-custom] scenes_url download failed: {e}")
        return False


def _extract_leading_index(stem: str) -> int | None:
    # Ignore trailing Flow hex IDs like Claw_grabbing_cash_ae99584c
    cleaned = re.sub(r"_[0-9a-f]{6,12}$", "", stem.strip(), flags=re.IGNORECASE)
    m = re.match(r"^(?:scene[_\-\s]*)?(\d{1,4})(?:[_\-\s\.]|$)", cleaned, re.IGNORECASE)
    if m:
        return int(m.group(1))
    m2 = re.search(r"(?:^|[_\-\s])scene[_\-\s]*(\d{1,4})(?:[_\-\s]|$)", cleaned, re.IGNORECASE)
    if m2:
        return int(m2.group(1))
    return None


def _slug_tokens(text: str) -> set[str]:
    cleaned = re.sub(r"_[0-9a-f]{6,12}$", "", text.lower())
    return {w for w in re.findall(r"[a-z]{3,}", cleaned) if w not in _GENERIC_WORDS}


def ingest_custom_scenes(shots: list[dict], art_dir: Path, custom_dir: Path | None, scenes_url: str = "") -> int:
    """Import user-supplied images (inputs/*.zip, inputs/scenes/*, or scenes_url) and map cleanly to 5s shots."""
    import shutil
    import zipfile

    if not shots:
        return 0
    art_dir.mkdir(parents=True, exist_ok=True)
    incoming = art_dir / "_incoming"
    if incoming.exists():
        shutil.rmtree(incoming, ignore_errors=True)
    incoming.mkdir(parents=True, exist_ok=True)

    valid_ext = {".png", ".jpg", ".jpeg", ".webp"}
    candidates: list[Path] = []

    def _collect_from_zip(zp: Path) -> None:
        if not zp.exists() or not zipfile.is_zipfile(zp):
            return
        sub = incoming / zp.stem
        sub.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zp, "r") as zf:
            zf.extractall(sub)
        for p in sorted(sub.rglob("*")):
            if p.is_file() and p.suffix.lower() in valid_ext and "__MACOSX" not in p.parts and p.stat().st_size > 2000:
                candidates.append(p)

    if scenes_url.strip():
        dl_zip = incoming / "remote_scenes.zip"
        if _download_scenes_zip(scenes_url, dl_zip):
            _collect_from_zip(dl_zip)

    if custom_dir and custom_dir.exists():
        for zp in sorted(custom_dir.glob("*.zip")):
            _collect_from_zip(zp)
        for folder in (custom_dir, custom_dir / "scenes"):
            if folder.exists():
                for p in sorted(folder.iterdir()):
                    if p.is_file() and p.suffix.lower() in valid_ext and p.stat().st_size > 2000:
                        candidates.append(p)

    if not candidates:
        return 0

    assigned: dict[int, Path] = {}
    used_files: set[int] = set()

    # Pass 1: Explicit numeric scene index (supports 0-based 000.. or 1-based 001..N)
    parsed_idx = [(fi, p, _extract_leading_index(p.stem)) for fi, p in enumerate(candidates)]
    nums_found = [n for _, _, n in parsed_idx if n is not None]
    one_based = bool(nums_found and 0 not in nums_found and min(nums_found) >= 1 and max(nums_found) <= len(shots))
    for fi, p, num in parsed_idx:
        if num is None:
            continue
        sid = (num - 1) if one_based else num
        if 0 <= sid < len(shots) and sid not in assigned:
            assigned[sid] = p
            used_files.add(fi)

    # Pass 2: Semantic keyword overlap (ideal for Google Flow descriptive filenames)
    rem_files = [(fi, p, _slug_tokens(p.stem)) for fi, p in enumerate(candidates) if fi not in used_files]
    rem_shots = [sh["id"] for sh in shots if sh["id"] not in assigned]
    if rem_files and rem_shots:
        shot_tok = {
            sid: _slug_tokens(shots[sid].get("prompt", "") + " " + shots[sid].get("text", ""))
            for sid in rem_shots
        }
        scored: list[tuple[int, int, int, Path]] = []
        for fi, p, ftok in rem_files:
            if not ftok:
                continue
            for sid in rem_shots:
                st = shot_tok[sid]
                exact = len(ftok & st)
                pref = sum(1 for t in (ftok - st) if len(t) >= 4 and any(s.startswith(t) or t.startswith(s) for s in st if len(s) >= 4))
                score = exact * 2 + pref
                if score > 0:
                    scored.append((score, -sid, fi, p))
        scored.sort(key=lambda x: (-x[0], x[2]))
        for hits, neg_sid, fi, p in scored:
            sid = -neg_sid
            if fi in used_files or sid in assigned:
                continue
            assigned[sid] = p
            used_files.add(fi)

    # Pass 3: Deterministic sorted order for any leftover images/shots
    leftover_files = [p for fi, p in enumerate(candidates) if fi not in used_files]
    leftover_shots = [sh["id"] for sh in shots if sh["id"] not in assigned]
    for sid, p in zip(leftover_shots, leftover_files):
        assigned[sid] = p

    copied = 0
    for sid, src in sorted(assigned.items()):
        ext = src.suffix.lower() or ".jpg"
        dst = art_dir / f"scene_{sid:03d}{ext}"
        shutil.copy2(src, dst)
        shots[sid]["art_file"] = dst.name
        copied += 1

    print(f"[art-custom] Mapped {copied}/{len(shots)} custom scenes from {len(candidates)} uploaded image(s).")
    return copied


def write_prompts_txt(shots: list[dict], title: str, out_txt: Path) -> None:
    """Export numbered Google Flow ready-to-copy 16:9 image prompts covering every 5s beat."""
    out_txt.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"TITLE: {title}",
        f"TOTAL SCENES: {len(shots)} (~{shots[-1]['end']:.1f}s)" if shots else "TOTAL SCENES: 0",
        "",
        "HOW TO USE WITH GOOGLE FLOW (flow.google.com):",
        "1. Open Google Flow -> New Project -> switch to Image mode -> 16:9 Landscape.",
        "2. Copy-paste each prompt below (Scene 000, Scene 001, ...).",
        "3. Download images (keep filenames or name 000.jpg, 001.jpg...), zip them into scenes.zip,",
        "   upload into inputs/ (via upload_my_video_files.bat or GitHub) and run Step 2!",
        "=" * 72,
        "",
    ]
    for sh in shots:
        sid = sh["id"]
        lines.append(f"### Scene {sid:03d} [{sh['start']:.2f}s - {sh['end']:.2f}s] (filename: scene_{sid:03d})")
        if sh.get("text"):
            lines.append(f"Voiceover: \"{sh['text']}\"")
        if sh.get("hero"):
            lines.append(f"Auto Overlay Badge: {sh.get('tag', 'KEY STAT')} | {sh['hero']}")
        lines.append(sh["prompt"])
        lines.append("")
    out_txt.write_text("\n".join(lines), encoding="utf-8")
    print(f"[prompts] Exported {len(shots)} ready-to-copy Google Flow prompts -> {out_txt}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--pace", type=float, default=5.0)
    ap.add_argument("--theme", choices=["casual_stickman", "dark_editorial"], default="casual_stickman")
    ap.add_argument("--max-art", type=int, default=300)
    ap.add_argument("--custom-scenes-dir", default="")
    ap.add_argument("--scenes-url", default="")
    ap.add_argument("--prompts-txt", default="")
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
    ai_meta = enrich_shots_with_gemini(raw_shots, title, args.theme, api_key) if api_key else []

    prefix = STICKMAN_STYLE_PREFIX if args.theme == "casual_stickman" else DARK_STYLE_PREFIX
    presets = ["balcony_owner", "desk_audit", "cashflow_storefront", "topdown_invoices", "midnight_office", "sober_portrait", "institutional_firms"]

    shots: list[dict[str, Any]] = []
    for i, sh in enumerate(raw_shots):
        ai = ai_meta[i] if i < len(ai_meta) and isinstance(ai_meta[i], dict) else {}
        nums = extract_numbers(sh["text"])
        accent = ai.get("accent") if ai.get("accent") in ("green", "red", "blue") else infer_accent(sh["text"])
        scene_desc = str(ai.get("scene_prompt", "")).strip()
        if not scene_desc:
            clean_snip = re.sub(r"[^a-zA-Z0-9\s,'$-]", "", sh["text"])[:160]
            cam = ("wide establishing view", "medium action view", "close-up detail view", "over-the-shoulder view")[i % 4]
            scene_desc = f"{cam} visually depicting: {clean_snip}"

        hero = str(ai.get("overlay_figure") or (nums[0] if nums else "")).strip()[:24].upper()
        tag = str(ai.get("overlay_tag") or ("KEY STAT" if hero else "")).strip()[:20].upper()

        shots.append({
            "id": sh["id"],
            "start": sh["start"],
            "end": sh["end"],
            "dur": sh["dur"],
            "text": sh["text"],
            "shot_type": "ai_wide_pan" if i % 2 == 0 else "ai_punch_crop",
            "svg_preset": presets[i % len(presets)],
            "art_file": "",
            "accent": accent,
            "tag": tag,
            "hero": hero,
            "prompt": f"{prefix}{scene_desc}",
            "trans": ("slide_left", "zoom_in", "wipe_up", "cut")[i % 4],
        })

    if args.prompts_txt:
        write_prompts_txt(shots, title, Path(args.prompts_txt))

    art_dir = wdir / "shots_art"
    custom_dir = Path(args.custom_scenes_dir) if args.custom_scenes_dir else None
    custom_ok = ingest_custom_scenes(shots, art_dir, custom_dir, args.scenes_url)

    missing_custom = sum(1 for sh in shots if not sh.get("art_file"))
    if missing_custom > 0 and not args.skip_art and api_key and custom_ok < len(shots):
        generate_all_gemini_art(shots, art_dir, api_key, max_art_images=args.max_art)

    # Ensure every shot gets an image without empty frames if partial custom pack was uploaded
    done_files = [sh["art_file"] for sh in shots if sh.get("art_file")]
    if done_files and any(not sh.get("art_file") for sh in shots):
        for sh in shots:
            if not sh.get("art_file"):
                sh["art_file"] = done_files[sh["id"] % len(done_files)]

    (wdir / "shots.json").write_text(json.dumps(shots, indent=2), encoding="utf-8")
    print(f"[shots] Planned {len(shots)} 5s unique dialogue shots (~{total_dur/max(1,len(shots)):.2f}s avg) -> {wdir / 'shots.json'}")


if __name__ == "__main__":
    main()
