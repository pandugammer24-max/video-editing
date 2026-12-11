"""Generate realistic voiceover via Kokoro ONNX, tighten dead air,
master loudness to ~-14 LUFS, and align word timestamps with faster-whisper.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"
GEMINI_TTS_MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models?key={key}"
GEMINI_TTS_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"


def discover_tts_models(api_key: str) -> list[str]:
    url = GEMINI_TTS_MODELS_URL.format(key=urllib.parse.quote(api_key.strip(), safe=""))
    found: list[str] = []
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for m in data.get("models", []):
            name = m.get("name", "").replace("models/", "")
            methods = m.get("supportedGenerationMethods", [])
            if "generateContent" in methods and "tts" in name.lower():
                found.append(name)
    except Exception as e:
        print(f"[gemini-tts] Model lookup note: {e}")

    for fb in ["gemini-3.1-flash-tts", "gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts"]:
        if fb not in found:
            found.append(fb)
    # Prefer newest flash tts
    found.sort(key=lambda n: (0 if "flash" in n.lower() else 1, -len(n)))
    print(f"[gemini-tts] Candidate TTS models: {found[:5]}")
    return found


def _decode_gemini_audio(raw_bytes: bytes, mime: str, tmp_dir: Path, tag: str) -> np.ndarray:
    """Decode Gemini audio payload (L16 PCM or WAV/MP3) cleanly into 24kHz mono float32."""
    low = mime.lower()
    if ("l16" in low or "pcm" in low or not raw_bytes.startswith((b"RIFF", b"ID3", b"\xff\xfb", b"OggS"))):
        sr_in = 24000
        m = re.search(r"rate=(\d+)", low)
        if m:
            sr_in = int(m.group(1))
        samples = np.frombuffer(raw_bytes[: len(raw_bytes) - (len(raw_bytes) % 2)], dtype=np.int16).astype(np.float32) / 32768.0
        if sr_in == 24000:
            return samples
        src_p = tmp_dir / f"{tag}_in.wav"
        dst_p = tmp_dir / f"{tag}_24k.wav"
        sf.write(str(src_p), samples, sr_in)
        subprocess.run(["ffmpeg", "-y", "-i", str(src_p), "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(dst_p)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        out, _ = sf.read(str(dst_p), dtype="float32")
        return out
    src_p = tmp_dir / f"{tag}_enc.bin"
    dst_p = tmp_dir / f"{tag}_24k.wav"
    src_p.write_bytes(raw_bytes)
    subprocess.run(["ffmpeg", "-y", "-i", str(src_p), "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(dst_p)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out, _ = sf.read(str(dst_p), dtype="float32")
    return out


def synthesize_gemini_tts(chapters: list[dict], voice_name: str, api_key: str, audio_dir: Path) -> tuple[Path, list[dict]]:
    """Generate realistic voiceover chapter-by-chapter via Gemini TTS API (conserves RPM/RPD)."""
    models = discover_tts_models(api_key)
    key_q = urllib.parse.quote(api_key.strip(), safe="")
    sr = 24000
    chap_gap = np.zeros(int(sr * 0.55), dtype=np.float32)
    tmp_dir = audio_dir / "gemini_chunks"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    chunks = []
    chap_meta = []
    cursor_raw = 0.0

    for c_idx, ch in enumerate(chapters):
        ch_start_raw = cursor_raw
        full_ch_text = "\n\n".join(ch["paragraphs"])
        payload = {
            "contents": [{"role": "user", "parts": [{"text": f"Narrate cleanly in a calm, measured, authoritative documentary voice:\n\n{full_ch_text}"}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}},
            },
        }
        data = json.dumps(payload).encode("utf-8")
        pcm_samples = None
        last_err: Exception | None = None

        for m in models:
            url = GEMINI_TTS_ENDPOINT.format(model=m, key=key_q)
            for attempt in range(4):
                req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
                try:
                    with urllib.request.urlopen(req, timeout=180) as resp:
                        body = json.loads(resp.read().decode("utf-8"))
                    parts = body["candidates"][0]["content"]["parts"]
                    inline = next((p["inlineData"] for p in parts if "inlineData" in p), None)
                    if not inline or not inline.get("data"):
                        raise RuntimeError(f"No inline audio returned from {m}")
                    raw_bytes = base64.b64decode(inline["data"])
                    pcm_samples = _decode_gemini_audio(raw_bytes, inline.get("mimeType", ""), tmp_dir, f"ch{c_idx+1}")
                    break
                except urllib.error.HTTPError as e:
                    err_body = e.read().decode("utf-8", errors="ignore")
                    last_err = RuntimeError(f"TTS HTTP {e.code} on {m}: {err_body[:300]}")
                    if e.code in (429, 500, 503):
                        wait = min(45, 7 * (attempt + 1))
                        print(f"[gemini-tts] {m} {e.code}, retry {attempt+1}/4 after {wait}s...")
                        time.sleep(wait)
                        continue
                    if e.code in (400, 404):
                        break
                    raise last_err
                except Exception as e:
                    last_err = e
                    time.sleep(3 * (attempt + 1))
            if pcm_samples is not None:
                break

        if pcm_samples is None:
            raise RuntimeError(f"Gemini TTS failed on chapter {c_idx+1}: {last_err}")

        chunks.append(pcm_samples)
        dur = len(pcm_samples) / sr
        cursor_raw += dur
        if c_idx < len(chapters) - 1:
            chunks.append(chap_gap)
            cursor_raw += len(chap_gap) / sr
        chap_meta.append({
            "index": ch["index"],
            "chapter_label": ch.get("chapter_label", f"Chapter {ch['index']}"),
            "raw_start": round(ch_start_raw, 3),
            "raw_end": round(cursor_raw, 3),
            "paragraphs": [{"text": full_ch_text, "raw_t0": round(ch_start_raw, 3), "raw_t1": round(cursor_raw, 3)}],
        })
        time.sleep(2.0)

    raw_wav = audio_dir / "voice_raw.wav"
    full = np.concatenate(chunks)
    sf.write(str(raw_wav), full, sr)
    print(f"[gemini-tts] Raw WAV written ({voice_name}): {raw_wav} ({len(full)/sr:.2f}s)")
    return raw_wav, chap_meta


def ensure_kokoro_models(cache_dir: Path) -> tuple[Path, Path]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    m_path = cache_dir / "kokoro-v1.0.onnx"
    v_path = cache_dir / "voices-v1.0.bin"
    if not m_path.exists():
        print(f"[tts] Downloading kokoro-v1.0.onnx -> {m_path}")
        urllib.request.urlretrieve(MODEL_URL, m_path)
    if not v_path.exists():
        print(f"[tts] Downloading voices-v1.0.bin -> {v_path}")
        urllib.request.urlretrieve(VOICES_URL, v_path)
    return m_path, v_path


def voice_lang(voice: str) -> str:
    return "en-gb" if voice.startswith(("b", "bm_", "bf_")) else "en-us"


def synthesize_paragraphs(chapters: list[dict], voice: str, speed: float, audio_dir: Path, cache_dir: Path) -> tuple[Path, list[dict]]:
    from kokoro_onnx import Kokoro

    m_path, v_path = ensure_kokoro_models(cache_dir)
    kokoro = Kokoro(str(m_path), str(v_path))
    lang = voice_lang(voice)

    sr = 24000
    para_gap = np.zeros(int(sr * 0.28), dtype=np.float32)
    chap_gap = np.zeros(int(sr * 0.55), dtype=np.float32)

    chunks = []
    chap_meta = []
    cursor_raw = 0.0

    for c_idx, ch in enumerate(chapters):
        ch_start_raw = cursor_raw
        para_indices = []
        for p_text in ch["paragraphs"]:
            samples, out_sr = kokoro.create(p_text, voice=voice, speed=speed, lang=lang)
            if out_sr != sr:
                raise RuntimeError(f"Unexpected sample rate {out_sr}")
            chunks.append(samples.astype(np.float32))
            chunks.append(para_gap)
            dur = len(samples) / sr + len(para_gap) / sr
            para_indices.append({"text": p_text, "raw_t0": round(cursor_raw, 3), "raw_t1": round(cursor_raw + dur, 3)})
            cursor_raw += dur
        if c_idx < len(chapters) - 1:
            chunks.append(chap_gap)
            cursor_raw += len(chap_gap) / sr
        chap_meta.append({
            "index": ch["index"],
            "chapter_label": ch.get("chapter_label", f"Chapter {ch['index']}"),
            "raw_start": round(ch_start_raw, 3),
            "raw_end": round(cursor_raw, 3),
            "paragraphs": para_indices,
        })

    raw_wav = audio_dir / "voice_raw.wav"
    full = np.concatenate(chunks)
    sf.write(str(raw_wav), full, sr)
    print(f"[tts] Raw WAV written: {raw_wav} ({len(full)/sr:.2f}s)")
    return raw_wav, chap_meta


def tighten_and_master(raw_wav: Path, out_wav: Path, tempo: float = 1.04, max_sil_s: float = 0.42, keep_sil_s: float = 0.20, is_human: bool = False) -> float:
    """Detect long silences, shrink cleanly, optional subtle rumble highpass, loudnorm -14 LUFS."""
    sr = 24000
    if is_human:
        norm_in = raw_wav.with_name("voice_human_24k.wav")
        subprocess.run([
            "ffmpeg", "-y", "-i", str(raw_wav),
            "-af", "highpass=f=75", "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", str(norm_in),
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        src_wav = norm_in
    else:
        src_wav = raw_wav

    y, read_sr = sf.read(str(src_wav), dtype="float32")
    if y.ndim > 1:
        y = np.mean(y, axis=1)
    assert read_sr == sr
    abs_y = np.abs(y)
    win = int(sr * 0.02)
    keep = []
    i = 0
    thresh = 0.006 if not is_human else 0.008
    n = len(y)
    max_silence = int(sr * max_sil_s)
    keep_silence = int(sr * keep_sil_s)
    if max_sil_s > 0:
        while i < n:
            if np.max(abs_y[i : min(n, i + win)]) < thresh:
                j = i
                while j < n and np.max(abs_y[j : min(n, j + win)]) < thresh:
                    j += win
                sil_len = j - i
                keep.append(y[i : i + min(sil_len, keep_silence if sil_len > max_silence else sil_len)])
                i = j
            else:
                j = i
                while j < n and np.max(abs_y[j : min(n, j + win)]) >= thresh:
                    j += win
                keep.append(y[i:j])
                i = j
        trimmed = np.concatenate(keep) if keep else y
    else:
        trimmed = y

    tight_raw = raw_wav.with_name("voice_tight_24k.wav")
    sf.write(str(tight_raw), trimmed, sr)

    af = f"atempo={tempo:.2f},loudnorm=I=-14:TP=-1.5:LRA=7" if abs(tempo - 1.0) > 0.001 else "loudnorm=I=-14:TP=-1.5:LRA=7"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(tight_raw),
        "-af", af,
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(out_wav),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    probe = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(out_wav),
    ], check=True, capture_output=True, text=True)
    dur = float(probe.stdout.strip())
    print(f"[audio] Mastered tight VO -> {out_wav} ({dur:.2f}s)")
    return dur


def norm_tok(w: str) -> str:
    return re.sub(r"[^a-z0-9$%.'-]", "", w.lower())


def run_whisper(voice_wav: Path) -> list[dict]:
    """Decode to 16kHz mono float32 array via ffmpeg/soundfile (bypasses PyAV compatibility issues)."""
    from faster_whisper import WhisperModel

    wav_16k = voice_wav.with_name("whisper_16k.wav")
    subprocess.run([
        "ffmpeg", "-y", "-i", str(voice_wav),
        "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(wav_16k),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    audio_np, _ = sf.read(str(wav_16k), dtype="float32")

    print("[whisper] Transcribing tight voiceover...")
    model = WhisperModel("small.en", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_np, word_timestamps=True, condition_on_previous_text=False)
    raw_words = []
    for seg in segments:
        if seg.words:
            for w in seg.words:
                txt = w.word.strip()
                if txt:
                    raw_words.append({"w": txt, "t0": round(w.start, 3), "t1": round(w.end, 3)})
    # Merge punctuation/number continuations (e.g. "$45" + ",000", "take" + "-home")
    merged: list[dict] = []
    for item in raw_words:
        if merged and re.match(r"^(?:[,.]\d+|[,.?!%]+|-[a-zA-Z0-9]+|'[a-zA-Z]+)$", item["w"]):
            merged[-1]["w"] += item["w"]
            merged[-1]["t1"] = max(merged[-1]["t1"], item["t1"])
        else:
            merged.append(item)
    return merged


def transcribe_and_align(voice_wav: Path, chap_meta: list[dict], raw_total: float, tight_total: float) -> tuple[list[dict], list[dict]]:
    words = run_whisper(voice_wav)

    # Proportional anchor + Whisper snap for clean chapter boundaries
    scale = tight_total / max(0.01, raw_total)
    chapters_out = []
    cursor = 0.0
    for idx, ch in enumerate(chap_meta):
        est_start = round(ch["raw_start"] * scale, 2) if idx > 0 else 0.0
        # Snap to nearest clean sentence-start gap around est_start
        best_t = est_start
        if idx > 0 and words:
            candidates = [
                words[k]["t0"]
                for k in range(1, len(words))
                if abs(words[k]["t0"] - est_start) <= 8.0 and (words[k]["t0"] - words[k - 1]["t1"]) >= 0.16
            ]
            if candidates:
                best_t = min(candidates, key=lambda x: abs(x - est_start))
        if idx > 0:
            best_t = max(cursor + 8.0, best_t)
            chapters_out[-1]["end"] = round(best_t, 2)
        chapters_out.append({
            "index": ch["index"],
            "chapter_label": ch["chapter_label"],
            "start": round(best_t, 2),
            "end": round(tight_total + 1.0, 2),
        })
        cursor = best_t

    return words, chapters_out


def write_srt(words: list[dict], out_srt: Path) -> None:
    def fmt(sec: float) -> str:
        ms = int(round(sec * 1000))
        h, rem = divmod(ms, 3600000)
        m, rem = divmod(rem, 60000)
        s, ms = divmod(rem, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    lines, buf = [], []
    idx = 1
    for w in words:
        buf.append(w)
        if len(buf) >= 6 or w["w"].endswith((".", "!", "?")):
            lines.append(f"{idx}\n{fmt(buf[0]['t0'])} --> {fmt(buf[-1]['t1'])}\n{' '.join(x['w'] for x in buf)}\n")
            idx += 1
            buf = []
    if buf:
        lines.append(f"{idx}\n{fmt(buf[0]['t0'])} --> {fmt(buf[-1]['t1'])}\n{' '.join(x['w'] for x in buf)}\n")
    out_srt.write_text("\n".join(lines), encoding="utf-8")


def align_chapters_by_text(words: list[dict], chapters_sb: list[dict], tight_total: float) -> list[dict]:
    """Match each storyboard chapter's opening phrase onto the creator's spoken Whisper words."""
    norm_w = [norm_tok(x["w"]) for x in words]
    chapters_out = []
    search_from = 0
    for idx, ch in enumerate(chapters_sb):
        start_t = 0.0
        if idx > 0 and words:
            anchor_tokens = [norm_tok(t) for t in " ".join(ch.get("paragraphs", [])[:1]).split() if norm_tok(t)][:8]
            best_idx = None
            best_score = 0
            # Sliding n-gram match forward from previous chapter
            est_idx = min(len(words) - 1, int(len(words) * idx / max(1, len(chapters_sb))))
            lo = max(search_from + 8, int(est_idx * 0.5))
            hi = min(len(norm_w) - 1, max(lo + 10, int(len(norm_w) * min(0.98, (idx + 0.6) / len(chapters_sb)))))
            for k in range(lo, hi):
                window = norm_w[k : k + len(anchor_tokens)]
                score = sum(1 for a in anchor_tokens[:6] if a in window)
                if score > best_score:
                    best_score = score
                    best_idx = k
            if best_idx is not None and best_score >= 2:
                start_t = round(words[best_idx]["t0"], 2)
                search_from = best_idx
            else:
                start_t = round(words[min(len(words) - 1, est_idx)]["t0"], 2)
                search_from = min(len(words) - 1, est_idx)
            start_t = max(chapters_out[-1]["start"] + 8.0, start_t)
            chapters_out[-1]["end"] = start_t
        chapters_out.append({
            "index": ch["index"],
            "chapter_label": ch.get("chapter_label", f"Chapter {ch['index']}"),
            "start": round(start_t, 2),
            "end": round(tight_total + 1.0, 2),
        })
    return chapters_out


def _normalize_url(url: str) -> str:
    from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
    p = urlparse(url.strip())
    host = p.netloc.lower()
    if "dropbox.com" in host:
        qs = dict(parse_qsl(p.query, keep_blank_values=True))
        qs["dl"] = "1"
        return urlunparse(p._replace(query=urlencode(qs)))
    if "pixeldrain.com" in host and p.path.startswith("/u/"):
        fid = p.path.split("/u/", 1)[1].strip("/")
        return f"https://pixeldrain.com/api/file/{fid}"
    if "github.com" in host and "/blob/" in p.path:
        qs = dict(parse_qsl(p.query, keep_blank_values=True))
        qs["raw"] = "1"
        return urlunparse(p._replace(query=urlencode(qs)))
    return url.strip()


def download_url_file(url: str, dest: Path, label: str = "file") -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = url.strip()
    if any(h in url for h in ("drive.google.com", "docs.google.com", "drive.usercontent.google.com")):
        import inspect
        import gdown
        m = re.search(r"(?:/d/|[?&]id=)([a-zA-Z0-9_-]{15,})", url)
        dl_url = f"https://drive.google.com/uc?id={m.group(1)}" if m else url
        kwargs = {"quiet": False}
        if "fuzzy" in inspect.signature(gdown.download).parameters:
            kwargs["fuzzy"] = True
        out = gdown.download(dl_url, str(dest), **kwargs)
        if not out or not Path(out).exists():
            raise RuntimeError(f"Google Drive {label} download failed (check 'Anyone with the link').")
        return Path(out)
    dl_url = _normalize_url(url)
    subprocess.run(["curl", "-fL", "--retry", "3", "-A", "Mozilla/5.0", "-o", str(dest), dl_url], check=True)
    return dest


def storyboard_from_plain_script(title: str, script_text: str) -> dict:
    """Wrap creator's exact uploaded .txt script into chapters without changing a single word."""
    raw_paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", script_text) if p.strip()]
    if len(raw_paras) <= 1 and script_text.strip():
        # Split single-block text cleanly at sentence boundaries every ~45 words
        sents = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", script_text.strip()))
        raw_paras, cur = [], []
        for s in sents:
            cur.append(s)
            if sum(len(x.split()) for x in cur) >= 45:
                raw_paras.append(" ".join(cur))
                cur = []
        if cur:
            raw_paras.append(" ".join(cur))

    chapters = []
    cur_group, cur_words = [], 0
    for p in raw_paras:
        w = len(p.split())
        cur_group.append(p)
        cur_words += w
        if cur_words >= 180:
            idx = len(chapters) + 1
            chapters.append({
                "index": idx,
                "chapter_label": f"{idx:02d} · PART {idx}",
                "scenario_status": "HYPOTHETICAL",
                "mood": "BILL",
                "paragraphs": cur_group,
                "beats": [],
            })
            cur_group, cur_words = [], 0
    if cur_group:
        idx = len(chapters) + 1
        chapters.append({
            "index": idx,
            "chapter_label": f"{idx:02d} · PART {idx}",
            "scenario_status": "HYPOTHETICAL",
            "mood": "BILL",
            "paragraphs": cur_group,
            "beats": [],
        })
    return {"title": title or "Documentary", "chapters": chapters}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--title", default="Documentary")
    ap.add_argument("--custom-script", default="", help="Path to creator-uploaded .txt script")
    ap.add_argument("--script-url", default="", help="Direct or Google Drive link to .txt script")
    ap.add_argument("--custom-voice", default="", help="Path to creator-recorded audio (.mp3/.wav/.m4a)")
    ap.add_argument("--voice-url", default="", help="Direct or Google Drive link to creator-recorded audio")
    ap.add_argument("--trim-pauses", action="store_true", default=True)
    ap.add_argument("--no-trim-pauses", action="store_true")
    ap.add_argument("--tts-provider", choices=["gemini", "kokoro"], default="gemini")
    ap.add_argument("--gemini-voice", default="Charon")
    ap.add_argument("--voice", default="bm_george")
    ap.add_argument("--speed", type=float, default=0.98)
    ap.add_argument("--cache-dir", default=str(Path.home() / ".cache" / "hyperframes" / "tts"))
    args = ap.parse_args()

    wdir = Path(args.work_dir)
    audio_dir = wdir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    sb_path = wdir / "storyboard.json"
    script_out = wdir / "script.txt"

    script_file: Path | None = None
    if args.custom_script and Path(args.custom_script).exists():
        script_file = Path(args.custom_script)
    elif args.script_url.strip():
        script_file = download_url_file(args.script_url, wdir / "uploaded_script.txt", "script")

    if script_file is not None and not sb_path.exists():
        raw_script = script_file.read_text(encoding="utf-8", errors="ignore").strip()
        if raw_script:
            script_out.write_text(raw_script + "\n", encoding="utf-8")
            sb_built = storyboard_from_plain_script(args.title, raw_script)
            sb_path.write_text(json.dumps(sb_built, indent=2), encoding="utf-8")
            print(f"[script] Loaded creator script ({len(raw_script.split())} words -> {len(sb_built['chapters'])} parts)")

    sb = json.loads(sb_path.read_text(encoding="utf-8")) if sb_path.exists() else None
    tight_wav = audio_dir / "voice_tight.wav"
    do_trim = not args.no_trim_pauses

    voice_file: Path | None = None
    if args.custom_voice:
        voice_file = Path(args.custom_voice)
    elif args.voice_url:
        voice_file = download_url_file(args.voice_url, audio_dir / "downloaded_voice_input", "voice")

    if voice_file is not None:
        if not voice_file.exists():
            raise SystemExit(f"ERROR: Custom voice file not found: {voice_file}")
        print(f"[voice] Processing creator's recorded voiceover: {voice_file}")
        tight_total = tighten_and_master(
            voice_file, tight_wav,
            tempo=1.0,
            max_sil_s=0.55 if do_trim else 0.0,
            keep_sil_s=0.25,
            is_human=True,
        )
        words = run_whisper(tight_wav)
        (audio_dir / "words_tight.json").write_text(json.dumps(words, indent=2), encoding="utf-8")
        write_srt(words, audio_dir / "captions.srt")
        if sb and sb.get("chapters"):
            chapters_out = align_chapters_by_text(words, sb["chapters"], tight_total)
            (audio_dir / "chapters_times.json").write_text(json.dumps(chapters_out, indent=2), encoding="utf-8")
            print(f"[done] Aligned {len(words)} spoken words to {len(chapters_out)} storyboard chapters.")
        else:
            print(f"[done] Transcribed {len(words)} spoken words ({tight_total:.1f}s); ready for storyboard generation.")
        return

    if not sb:
        raise SystemExit("ERROR: Either --custom-voice/--voice-url or storyboard.json is required.")

    raw_wav, chap_meta = None, None
    if args.tts_provider == "gemini":
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if api_key:
            try:
                raw_wav, chap_meta = synthesize_gemini_tts(sb["chapters"], args.gemini_voice, api_key, audio_dir)
            except Exception as e:
                print(f"[warn] Gemini TTS failed ({e}); falling back cleanly to Kokoro ONNX ({args.voice}).")
        else:
            print("[warn] GEMINI_API_KEY missing for Gemini TTS; falling back cleanly to Kokoro ONNX.")

    if raw_wav is None:
        raw_wav, chap_meta = synthesize_paragraphs(sb["chapters"], args.voice, args.speed, audio_dir, Path(args.cache_dir))

    raw_total = chap_meta[-1]["raw_end"]
    tight_total = tighten_and_master(raw_wav, tight_wav, tempo=1.02 if args.tts_provider == "gemini" else 1.04, max_sil_s=0.42 if do_trim else 0.0, keep_sil_s=0.20, is_human=False)

    words, chapters_out = transcribe_and_align(tight_wav, chap_meta, raw_total, tight_total)
    (audio_dir / "words_tight.json").write_text(json.dumps(words, indent=2), encoding="utf-8")
    (audio_dir / "chapters_times.json").write_text(json.dumps(chapters_out, indent=2), encoding="utf-8")
    write_srt(words, audio_dir / "captions.srt")
    print(f"[done] Aligned {len(words)} words across {len(chapters_out)} chapters -> {audio_dir}")


if __name__ == "__main__":
    main()
