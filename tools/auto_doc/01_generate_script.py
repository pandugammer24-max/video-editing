"""Generate a 15-20 minute investigative finance documentary script & storyboard
using Google Gemini API (free-tier compatible) anchored to brand/about_me and design.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from svg_scenes import SCENE_REGISTRY

GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
GEMINI_MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models?key={key}"

_DISCOVERED_MODELS: list[str] = []


def parse_json_lenient(raw: str) -> Any:
    s = raw.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.IGNORECASE)
        s = re.sub(r"\s*```$", "", s)
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        m = re.search(r"(\{.*\}|\[.*\])", s, flags=re.DOTALL)
        if m:
            return json.loads(m.group(1))
        raise


def discover_text_models(api_key: str) -> list[str]:
    global _DISCOVERED_MODELS
    if _DISCOVERED_MODELS:
        return _DISCOVERED_MODELS
    url = GEMINI_MODELS_URL.format(key=urllib.parse.quote(api_key, safe=""))
    found: list[str] = []
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for m in data.get("models", []):
            name = m.get("name", "").replace("models/", "")
            methods = m.get("supportedGenerationMethods", [])
            low = name.lower()
            if (
                "generateContent" in methods
                and "gemini" in low
                and not any(bad in low for bad in ("tts", "image", "imagen", "embedding", "aqa", "robotics", "native-audio", "computer-use"))
            ):
                found.append(name)
    except Exception as e:
        print(f"[gemini] Model list lookup note: {e}")

    def score(n: str) -> tuple:
        low = n.lower()
        tier = 5
        for idx, tag in enumerate(["3.6", "3.5", "3.1", "3.", "2.5", "2.0", "1.5"]):
            if tag in low:
                tier = idx
                break
        is_flash = 0 if "flash" in low and "lite" not in low else (1 if "pro" in low else 2)
        is_exp = 1 if ("exp" in low or "preview" in low) else 0
        return (tier, is_flash, is_exp, low)

    ranked = sorted(dict.fromkeys(found), key=score)
    for fb in ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-pro-preview", "gemini-2.5-flash", "gemini-2.0-flash"]:
        if fb not in ranked:
            ranked.append(fb)
    _DISCOVERED_MODELS = ranked
    print(f"[gemini] Candidate text models: {ranked[:6]}")
    return _DISCOVERED_MODELS

BANNED_CLICHES = [
    "game-changer", "game changer", "dive in", "dive deep", "deep dive",
    "unlock", "let's be real", "double-edged sword", "tapestry", "in today's fast-paced",
    "secret sauce", "revolutionize", "skyrocket", "golden ticket",
]


def load_brand_context(root: Path) -> str:
    parts = []
    for rel in [
        "brand/design.md",
        "brand/about_me/who_i_am.md",
        "brand/about_me/voice.md",
        "brand/about_me/competitors.md",
    ]:
        p = root / rel
        if p.exists():
            parts.append(f"=== {rel} ===\n{p.read_text(encoding='utf-8').strip()}")
    return "\n\n".join(parts)


_LOCKED_MODEL: str | None = None
_DEAD_MODELS: set[str] = set()


def call_gemini(api_key: str, prompt: str, model: str = "", json_mode: bool = True, max_models: int = 5, retries: int = 2) -> str:
    global _LOCKED_MODEL
    models = [m for m in discover_text_models(api_key) if m not in _DEAD_MODELS]
    if not models:
        models = [m for m in discover_text_models(api_key)]
    if model and model in models:
        models = [model] + [m for m in models if m != model]
    elif _LOCKED_MODEL and _LOCKED_MODEL in models:
        models = [_LOCKED_MODEL] + [m for m in models if m != _LOCKED_MODEL]
    models = models[:max_models]

    payload: dict[str, Any] = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.45,
            "maxOutputTokens": 8192,
        },
    }
    if json_mode:
        payload["generationConfig"]["responseMimeType"] = "application/json"

    data = json.dumps(payload).encode("utf-8")
    key_q = urllib.parse.quote(api_key.strip(), safe="")
    last_err: Exception | None = None

    for m in models:
        url = GEMINI_ENDPOINT.format(model=m, key=key_q)
        for attempt in range(retries):
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                candidates = body.get("candidates", [])
                if not candidates:
                    raise RuntimeError(f"Empty Gemini response ({m}): {body}")
                text = "".join(p.get("text", "") for p in candidates[0]["content"]["parts"])
                _LOCKED_MODEL = m
                return text.strip()
            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8", errors="ignore")
                last_err = RuntimeError(f"HTTP {e.code} on {m}: {err_body[:400]}")
                if e.code == 429 and ("limit: 0" in err_body or "RESOURCE_EXHAUSTED" in err_body):
                    print(f"[gemini] {m} quota exhausted (429), skipping to next model...")
                    _DEAD_MODELS.add(m)
                    break
                if e.code in (429, 500, 503):
                    wait = min(15, 4 * (attempt + 1))
                    print(f"[gemini] {m} returned {e.code}, retry {attempt+1}/{retries} after {wait}s...")
                    time.sleep(wait)
                    continue
                if e.code in (400, 403, 404):
                    print(f"[gemini] {m} unavailable ({e.code}), trying next model...")
                    _DEAD_MODELS.add(m)
                    break
                raise last_err
            except Exception as e:
                last_err = e
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Gemini failed across models: {last_err}")


def clean_text(s: str) -> str:
    s = s.replace("—", ", ").replace("–", "-")
    for w in BANNED_CLICHES:
        s = re.sub(re.escape(w), "", s, flags=re.IGNORECASE)
    return re.sub(r"\s{2,}", " ", s).strip()


def build_blueprint(api_key: str, brand_ctx: str, title: str, target_minutes: int, angle_notes: str, model: str) -> dict:
    target_minutes = max(1, min(40, int(target_minutes)))
    n_chaps = max(3, min(12, round(target_minutes / 2.0)))
    target_words = int(target_minutes * 138)
    per_ch_words = max(120, int(target_words / n_chaps))
    prompt = f"""You are a senior documentary scriptwriter & financial unit-economics analyst inspired by MagnatesMedia, How Money Works, and Wendover Productions.
Channel brand context:
{brand_ctx}

TASK: Design a rigorous, engaging {n_chaps}-chapter investigative documentary blueprint for this YouTube video title:
TITLE: "{title}"
TARGET DURATION: ~{target_minutes} minutes (~{target_words} spoken words total, ~{per_ch_words} words per chapter).
EXTRA USER NOTES: {angle_notes or "None"}

RULES:
1. Viewer-as-owner perspective: introduce one realistic named illustrative entrepreneur (explicitly marked as an illustrative financial model, NOT an invented industry average).
2. Reconcile EVERY dollar/rate/margin figure rigorously in math across the chapters so revenue, overhead, hidden fees/leakage, taxes, and true net reality add up 100%.
3. Include 1 real-world documented benchmark or public dataset context clearly labeled as documented evidence (do not fabricate exact citations or fake statistics; qualify general historical ranges transparently).
4. Keep the tone calm, analytical, concrete, zero hype clichés, zero em-dashes.
5. Output ONLY valid JSON matching this schema:
{{
  "title": "{title}",
  "protagonist_name": "single realistic first name",
  "ownership_role": "exact owner/operator role",
  "central_mystery": "one sentence contrast between illusion vs unit economics",
  "thumbnail": {{
    "headline_eyebrow": "2-3 words max uppercase",
    "illusion_value": "short headline metric e.g. $100 or $25K/MO",
    "illusion_unit": "short unit e.g. CHARGED / GROSS",
    "real_value": "short real net metric e.g. $47.64 or $3,180",
    "real_unit": "short unit e.g. REAL PAY / NET",
    "wendover_question": "3-5 words max uppercase, never repeat video title words literally"
  }},
  "unit_model": {{
    "headline_metric": "...",
    "gross_revenue": "...",
    "key_costs_summary": "...",
    "net_reality": "..."
  }},
  "chapters": [
    {{
      "index": 1,
      "title": "Short chapter heading (not read aloud)",
      "target_words": 270,
      "scenario_status": "HYPOTHETICAL | DOCUMENTED CASE | GENERAL INDUSTRY EXPLANATION",
      "mood": "DREAM | BILL | BRUTAL TRUTH",
      "svg_preset": "one of {list(SCENE_REGISTRY.keys())}",
      "beat_focus": "exact financial point & numbers covered in this chapter"
    }}
  ]
}}
Provide all {n_chaps} chapters covering the opening hook through the operational fixes and resolution callback."""
    raw = call_gemini(api_key, prompt, model=model, json_mode=True)
    bp = parse_json_lenient(raw)
    if len(bp.get("chapters", [])) < 3:
        raise RuntimeError("Blueprint returned too few chapters")
    return bp


def expand_chapter_batch(
    api_key: str,
    bp: dict,
    batch_chapters: list[dict],
    prior_tail: str,
    model: str,
) -> list[dict]:
    presets = list(SCENE_REGISTRY.keys())
    prompt = f"""You are writing spoken English voiceover narration AND exact visual scene cards for a financial documentary video titled "{bp['title']}".

BLUEPRINT CONTEXT:
Protagonist: {bp.get('protagonist_name')} ({bp.get('ownership_role')})
Unit Economics Anchor: {json.dumps(bp.get('unit_model', {}))}
Previous chapter ending lines (maintain smooth continuity, do not repeat):
\"\"\"{prior_tail}\"\"\"

Write FULL spoken narration AND visual beats for these chapters ONLY:
{json.dumps(batch_chapters, indent=2)}

CRITICAL NARRATION RULES:
- Spoken English ONLY: spell out numbers smoothly for TTS (e.g. "one hundred dollars", "forty-seven dollars and sixty-four cents", "sixty-two point five percent") OR clean clear numerals that TTS pronounces naturally; never include stage directions, brackets, SFX cues, or chapter headings in `paragraphs`!
- Meet each chapter's `target_words` faithfully (~240-320 spoken words per chapter, 4-7 tight spoken paragraphs each).
- Zero hype clichés (`game-changer`, `dive in`, `unlock`, `let's be real`), zero em-dashes (`—`).
- STRICT MINIMAL ON-SCREEN TEXT RULE: Provide ONLY 2 to 4 essential `beats` per chapter where an exact dollar figure, percentage, or key 2-4 word contrast NEEDS visual emphasis. Leave normal storytelling moments clean with ZERO text cards! Keep `tag` <= 2 words and `headline` <= 4 words or exact figure only (never sentence walls).
- Pick `svg_preset` from: {presets}.
- Choose `scenario_status` accurately (`HYPOTHETICAL`, `DOCUMENTED CASE`, or `GENERAL INDUSTRY EXPLANATION`).

Return JSON array ONLY:
[
  {{
    "index": 1,
    "chapter_label": "01 · CHAPTER LABEL",
    "svg_preset": "balcony_owner",
    "scenario_status": "HYPOTHETICAL",
    "mood": "DREAM",
    "paragraphs": ["paragraph 1...", "paragraph 2..."],
    "beats": [
      {{
        "cue_phrase": "exact 2-4 lowercase spoken words from this chapter",
        "tag": "REAL PAY",
        "headline": "$47.64 / HR",
        "accent": "green | red | blue",
        "strike_old": "optional crossed out old metric",
        "bar_compare": [{{"label": "A", "value_text": "$100", "pct": 100, "accent": "green"}}, {{"label": "B", "value_text": "$47.64", "pct": 48, "accent": "red"}}]
      }}
    ]
  }}
]"""
    raw = call_gemini(api_key, prompt, model=model, json_mode=True)
    return parse_json_lenient(raw)


def generate_mock_package(title: str, target_minutes: int) -> dict:
    """Offline structural self-test package (only used when --mock is passed)."""
    chapters = []
    for i in range(1, 9):
        paras = [
            f"In chapter {i} of {title}, imagine committing twenty-five billable hours inside a forty-hour business week while fifteen invisible hours go toward client proposals, scheduling, and administration.",
            f"That puts utilization at sixty-two point five percent. On a one hundred dollar rate, weekly revenue equals two thousand five hundred dollars, or sixty-two dollars and fifty cents across every working hour.",
            f"Once ten thousand dollars in annual overhead, three thousand four hundred eighty-three dollars in payment fees, and estimated self-employment taxes leave the account, take-home reality sits far below the sticker price.",
        ]
        chapters.append({
            "index": i,
            "chapter_label": f"{i:02d} · UNIT ECONOMICS STEP {i}",
            "svg_preset": list(SCENE_REGISTRY.keys())[(i - 1) % len(SCENE_REGISTRY)],
            "scenario_status": "DOCUMENTED CASE" if i == 6 else "HYPOTHETICAL",
            "mood": "BRUTAL TRUTH" if i in (3, 4, 6) else ("DREAM" if i == 1 else "BILL"),
            "paragraphs": paras,
            "beats": [
                {
                    "cue_phrase": f"in chapter {i}",
                    "tag": f"CHAPTER {i:02d}",
                    "headline": "$100 -> $47.64",
                    "subline": "Sticker rate vs net operating rate",
                    "accent": "red" if i in (3, 4, 6) else "green",
                },
                {
                    "cue_phrase": "sixty-two point five",
                    "tag": "UTILIZATION",
                    "headline": "62.5%",
                    "subline": "25 paid vs 15 unpaid hours",
                    "accent": "blue",
                    "bar_compare": [
                        {"label": "BILLED RATE", "value_text": "$100.00", "pct": 100, "accent": "green"},
                        {"label": "REAL RATE", "value_text": "$47.64", "pct": 48, "accent": "red"},
                    ],
                },
            ],
        })
    return {
        "title": title,
        "target_minutes": target_minutes,
        "thumbnail": {
            "headline_eyebrow": "THE REAL MATH",
            "illusion_value": "$100",
            "illusion_unit": "PER HOUR",
            "real_value": "$47.64",
            "real_unit": "PER HOUR",
            "wendover_question": "WHERE YOUR $100 GOES",
        },
        "chapters": chapters,
    }


def build_storyboard_from_transcript(api_key: str, title: str, words: list[dict], brand_ctx: str, model: str) -> tuple[dict, list[dict]]:
    """When creator uploads custom recorded audio directly, segment the real transcript
    into 8-9 chapters with exact timestamps + 2D SVG presets & quoted visual beats."""
    total_dur = round(words[-1]["t1"] + 0.8, 2) if words else 60.0
    n_chaps = 8 if total_dur > 480 else max(3, min(8, int(total_dur // 60) + 1))
    # Split cleanly at sentence endings proportionally
    chunk_dur = total_dur / n_chaps
    segments_text = []
    chap_windows = []
    prev_t = 0.0
    for c in range(1, n_chaps + 1):
        target_end = c * chunk_dur
        if c == n_chaps:
            end_t = total_dur
        else:
            cand = [w["t1"] for w in words if w["w"].endswith((".", "!", "?")) and abs(w["t1"] - target_end) <= 18.0 and w["t1"] > prev_t + 12.0]
            end_t = min(cand, key=lambda x: abs(x - target_end)) if cand else target_end
        slice_words = [w["w"] for w in words if prev_t - 0.02 <= w["t0"] < end_t]
        chap_windows.append({"index": c, "start": round(prev_t, 2), "end": round(end_t, 2), "text": " ".join(slice_words)})
        segments_text.append({"index": c, "spoken_text": " ".join(slice_words)})
        prev_t = end_t

    presets = list(SCENE_REGISTRY.keys())
    prompt = f"""You are a visual documentary storyboard director for Money Mechanics / MagnatesMedia / How Money Works.
{brand_ctx}

The creator has already recorded their own voiceover for "{title}".
Translate these exact spoken chapter transcripts into a structured visual storyboard (DO NOT alter spoken words).
SPOKEN CHAPTERS:
{json.dumps(segments_text, indent=2)}

Return valid JSON:
{{
  "thumbnail": {{
    "headline_eyebrow": "2-3 words uppercase",
    "illusion_value": "short headline number/metric spoken",
    "illusion_unit": "short label",
    "real_value": "short true net number/metric spoken",
    "real_unit": "short label",
    "wendover_question": "3-5 words max uppercase, not literally repeating title"
  }},
  "chapters": [
    {{
      "index": 1,
      "chapter_label": "01 · SHORT LABEL",
      "svg_preset": "one of {presets}",
      "scenario_status": "HYPOTHETICAL | DOCUMENTED CASE | GENERAL INDUSTRY EXPLANATION",
      "mood": "DREAM | BILL | BRUTAL TRUTH",
      "beats": [
        {{
          "cue_phrase": "exact 2-4 lowercase spoken words from this chapter's spoken_text",
          "tag": "SHORT UPPERCASE TAG",
          "headline": "EXACT NUMBER OR SHORT PHRASE",
          "subline": "Short context under 60 chars",
          "accent": "green | red | blue"
        }}
      ]
    }}
  ]
}}"""
    sb_ai = parse_json_lenient(call_gemini(api_key, prompt, model=model, json_mode=True))
    ai_by_idx = {c["index"]: c for c in sb_ai.get("chapters", [])}
    merged_chapters = []
    chap_times = []
    for win in chap_windows:
        c = ai_by_idx.get(win["index"], {})
        merged_chapters.append({
            "index": win["index"],
            "chapter_label": c.get("chapter_label", f"{win['index']:02d} · CHAPTER {win['index']}"),
            "svg_preset": c.get("svg_preset", presets[(win["index"] - 1) % len(presets)]),
            "scenario_status": c.get("scenario_status", "HYPOTHETICAL"),
            "mood": c.get("mood", "BILL"),
            "paragraphs": [win["text"]],
            "beats": c.get("beats") or [{"cue_phrase": " ".join(win["text"].split()[:4]).lower(), "tag": "KEY POINT", "headline": title[:28], "subline": "", "accent": "green"}],
        })
        chap_times.append({"index": win["index"], "chapter_label": merged_chapters[-1]["chapter_label"], "start": win["start"], "end": win["end"]})
    pkg = {"title": title, "thumbnail": sb_ai.get("thumbnail", {}), "chapters": merged_chapters}
    return pkg, chap_times


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--target-minutes", type=float, default=15.0)
    ap.add_argument("--angle-notes", default="")
    ap.add_argument("--model", default="")
    ap.add_argument("--root", default=".")
    ap.add_argument("--from-transcript", default="", help="Build storyboard directly from words_tight.json")
    ap.add_argument("--mock", action="store_true")
    args = ap.parse_args()
    target_mins = max(1, min(40, int(round(args.target_minutes))))

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.from_transcript:
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        words = json.loads(Path(args.from_transcript).read_text(encoding="utf-8"))
        if not api_key:
            raise SystemExit("ERROR: GEMINI_API_KEY environment variable is missing.")
        brand_ctx = load_brand_context(Path(args.root))
        print(f"[transcript->storyboard] Mapping creator voice transcript ({len(words)} words) to 2D scenes...")
        pkg, chap_times = build_storyboard_from_transcript(api_key, args.title, words, brand_ctx, args.model)
        (out_dir / "storyboard.json").write_text(json.dumps(pkg, indent=2), encoding="utf-8")
        (out_dir / "script.txt").write_text("\n\n".join(c["paragraphs"][0] for c in pkg["chapters"]) + "\n", encoding="utf-8")
        (out_dir / "audio").mkdir(parents=True, exist_ok=True)
        (out_dir / "audio" / "chapters_times.json").write_text(json.dumps(chap_times, indent=2), encoding="utf-8")
        print(f"[done] Built {len(pkg['chapters'])} storyboard chapters from creator audio -> {out_dir}")
        return

    if args.mock:
        pkg = generate_mock_package(args.title, target_mins)
    else:
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise SystemExit("ERROR: GEMINI_API_KEY environment variable is missing.")
        brand_ctx = load_brand_context(Path(args.root))
        print(f"[1/3] Generating {target_mins}-min documentary blueprint for: {args.title}")
        bp = build_blueprint(api_key, brand_ctx, args.title, target_mins, args.angle_notes, args.model)
        (out_dir / "blueprint.json").write_text(json.dumps(bp, indent=2), encoding="utf-8")

        all_chapters: list[dict] = []
        prior_tail = ""
        ch_list = bp["chapters"]
        for start in range(0, len(ch_list), 3):
            batch = ch_list[start:start + 3]
            print(f"[2/3] Expanding chapters {start+1}..{start+len(batch)}...")
            expanded = expand_chapter_batch(api_key, bp, batch, prior_tail, args.model)
            for item in expanded:
                item["paragraphs"] = [clean_text(p) for p in item.get("paragraphs", []) if p.strip()]
                all_chapters.append(item)
            if all_chapters and all_chapters[-1].get("paragraphs"):
                prior_tail = " ".join(all_chapters[-1]["paragraphs"][-2:])
            time.sleep(2.5)

        pkg = {
            "title": args.title,
            "target_minutes": target_mins,
            "thumbnail": bp.get("thumbnail", {}),
            "unit_model": bp.get("unit_model", {}),
            "chapters": all_chapters,
        }

    all_paras = []
    for ch in pkg["chapters"]:
        for p in ch["paragraphs"]:
            all_paras.append(clean_text(p))
    script_text = "\n\n".join(all_paras)
    words_total = len(script_text.split())

    (out_dir / "script.txt").write_text(script_text + "\n", encoding="utf-8")
    (out_dir / "storyboard.json").write_text(json.dumps(pkg, indent=2), encoding="utf-8")
    print(f"[3/3] Script saved: {len(all_paras)} paragraphs, {words_total} words (~{words_total/135:.1f} min) -> {out_dir}")


if __name__ == "__main__":
    main()
