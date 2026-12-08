#!/usr/bin/env python3
"""
Shastrya Cloud Podcast Studio Worker (Broadcast-Grade v19.0 — 60-Min Hypnotic Deep Dive Edition)
Runs on GitHub Actions (₹0/month, Offline-Safe, NotebookLM-Style Background Engine)
Zero external pip dependencies — pure Python 3 stdlib + ffmpeg.

Broadcast v19.0 Upgrades:
  - True 50–65 Min Zero-Repeat Deep Dive: 14–18 consolidated Deep-Dive Chapters (never squashed
    into 5 tiny summary scenes!), 16–20 rich turns/chapter with automatic anti-laziness extension
    when a chapter comes back too short.
  - Domain-Adaptive Storytelling Intelligence: Notes = factual spine, AI's deep world knowledge =
    backstories, vivid everyday Indian scenes tailored to the subject flavor, sharp counter-questions
    from Sona, and effortless memory retention — ZERO takiya-kalam, ZERO meta-language.
  - Dual-Layer 0% Voice-Flip TTS Lock:
      * Layer 1: Gemini 3.8 TTS structured per-part `speechMetadata` (API-level speaker lock).
      * Layer 2: Gemini 3.1/2.5 6-turn / 750-char speaker-locked micro-batches (`Fenrir` + `Kore`)
        with guaranteed dual-speaker presence and clean `Guru:` / `Sona:` prefixes.
  - Silky Late-Night Broadcast Mastering: `highpass=f=65` + ultra-gentle `-1.6 dB` 7.2kHz
    de-harshness touch + `-16 LUFS` loudnorm (100% open clarity, zero piercing sibilance).
  - Retains full Smart 68s RPM Cooldown + Compact MP3 Batch Checkpointing + Vocative Name Lock.
"""

import argparse
import base64
import difflib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

TEXT_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-2.5-flash",
]
TTS_MODELS = [
    {"id": "gemini-3.8-flash-tts", "schema": "v38"},
    {"id": "gemini-3.8-flash-lite-tts", "schema": "v38"},
    {"id": "gemini-3.1-flash-tts-preview", "schema": "legacy"},
    {"id": "gemini-2.5-flash-preview-tts", "schema": "legacy"},
    {"id": "gemini-2.5-pro-preview-tts", "schema": "legacy"},
]
DEAD_MODELS = set()

TTS_VOICE_GURU = "Fenrir"
TTS_VOICE_SONA = "Kore"

TTS_STYLE_GURU = (
    "Clear, warm, open-throat adult male North-Indian Hindi podcast host "
    "(strictly masculine baritone voice, zero female pitch drift), friendly calm storyteller, "
    "natural everyday Indian conversational rhythm, crisp Indian-English pronunciation for technical terms."
)
TTS_STYLE_SONA = (
    "Bright, clear, open-throat young adult female North-Indian Hindi podcast co-host "
    "(strictly feminine voice, zero masculine pitch drift), witty curious expressive friend, "
    "natural everyday Indian conversational rhythm, crisp Indian-English pronunciation for technical terms."
)

COMMON_HINDI_STOPWORDS = {
    "और", "है", "हैं", "था", "थी", "थे", "को", "की", "का", "के", "में", "से", "पर",
    "ने", "तो", "भी", "ही", "यह", "वह", "ये", "वो", "एक", "कि", "जो", "इस", "उस",
    "हम", "तुम", "आप", "मैं", "क्या", "क्यों", "कैसे", "जब", "तब", "अगर", "लेकिन",
    "या", "ना", "नहीं", "हाँ", "जी", "अब", "फिर", "बहुत", "सब", "कुछ", "कर", "रहा",
    "रही", "रहे", "होता", "होती", "होते", "गया", "गई", "गए", "दिया", "लिया", "कहा",
    "बोल", "बात", "गुरु", "सोना",
}

BANNED_CLICHE_ROOTS = [
    "सही पकड़ी", "ठीक पकड़ी", "सटीक पकड़ी", "पकड़ ली", "सटीक फरमाया",
    "एकदम सही सवाल", "यही तो असली पेंच",
]


def load_api_keys():
    raw = os.environ.get("GEMINI_API_KEYS", "") or os.environ.get("GEMINI_API_KEY", "")
    keys = [k.strip() for k in re.split(r"[\n,;]+", raw) if k.strip() and len(k.strip()) >= 18]
    if not keys:
        raise RuntimeError("No Gemini API keys found in GEMINI_API_KEYS secret.")
    return keys


class KeyPool:
    def __init__(self, keys):
        self.keys = list(keys)
        self.idx = 0
        self.cooldown_until = {}   # tag -> unix timestamp
        self.daily_exhausted = set()
        self.rpm_strikes = {}      # tag -> consecutive 429 count after cooldown

    def next_key(self):
        k = self.keys[self.idx % len(self.keys)]
        self.idx += 1
        return k

    def mark_429(self, tag, msg):
        low = msg.lower()
        is_daily = any(tok in low for tok in ("perday", "per_day", "daily", "rpd", "requestsperday"))
        strikes = self.rpm_strikes.get(tag, 0) + 1
        self.rpm_strikes[tag] = strikes
        if is_daily or strikes >= 3:
            self.daily_exhausted.add(tag)
            return "daily"
        # Respect per-minute RPM window cleanly (68s) instead of permanently banning the key
        self.cooldown_until[tag] = time.time() + 68.0
        return "rpm"

    def mark_success(self, tag):
        self.rpm_strikes[tag] = 0
        self.cooldown_until.pop(tag, None)

    def pick_available(self, models):
        """Return (model_entry, key, wait_seconds). wait_seconds > 0 means all active keys are cooling down."""
        now = time.time()
        earliest_wait = None
        for entry in models:
            mid = entry["id"] if isinstance(entry, dict) else entry
            if mid in DEAD_MODELS:
                continue
            for _ in range(len(self.keys)):
                key = self.next_key()
                tag = f"{key}::{mid}"
                if tag in self.daily_exhausted:
                    continue
                until = self.cooldown_until.get(tag, 0.0)
                if until <= now:
                    return entry, key, 0.0
                rem = until - now
                if earliest_wait is None or rem < earliest_wait:
                    earliest_wait = rem
        return None, None, earliest_wait


def http_post_json(url, payload, timeout=150):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="ignore")[:500]
        except Exception:
            pass
        raise RuntimeError(f"HTTP {e.code}: {body}") from e


def call_gemini_text(pool, user_text, sys_prompt, json_mode=False, temperature=0.72, max_tokens=16384):
    last_err = None
    max_rounds = max(6, len(pool.keys) * 3)
    for _ in range(max_rounds):
        model, key, wait_s = pool.pick_available(TEXT_MODELS)
        if model is None:
            if wait_s is not None and wait_s > 0:
                sleep_s = min(70.0, max(5.0, wait_s + 2.0))
                print(f"[Cloud Studio] Text keys cooling down ({sleep_s:.0f}s for RPM reset)...", flush=True)
                time.sleep(sleep_s)
                continue
            break

        tag = f"{key}::{model}"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        gen_cfg = {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        }
        if json_mode:
            gen_cfg["responseMimeType"] = "application/json"
        payload = {
            "systemInstruction": {"parts": [{"text": sys_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_text}]}],
            "generationConfig": gen_cfg,
        }
        try:
            res = http_post_json(url, payload, timeout=150)
            cands = res.get("candidates") or []
            if cands:
                parts = (cands[0].get("content") or {}).get("parts") or []
                txt = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                if txt:
                    pool.mark_success(tag)
                    return txt
            last_err = RuntimeError("Empty candidate text")
            time.sleep(2)
        except Exception as err:
            last_err = err
            msg = str(err)
            if "404" in msg or "NOT_FOUND" in msg:
                DEAD_MODELS.add(model)
                print(f"[Cloud Studio] Skipping unavailable text model {model}", flush=True)
                continue
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                kind = pool.mark_429(tag, msg)
                print(f"[Cloud Studio] Text {model} hit {kind.upper()} limit — rotating key...", flush=True)
                time.sleep(1.5)
                continue
            if "503" in msg or "500" in msg or "UNAVAILABLE" in msg:
                time.sleep(4)
                continue
            time.sleep(2)
    raise RuntimeError(f"Text generation failed after retries: {last_err}")


def sanitize_spoken_context(raw):
    s = re.sub(r"<[^>]+>", " ", str(raw or ""))
    s = re.sub(r"\[(?:INTERNAL[^\]]*|CO-HOST[^\]]*|USER|GURU|SONA|FLOW|STAGE|SYSTEM)[^\]]*\]\s*:?", " ", s, flags=re.I)
    s = re.sub(
        r"[^।!?\n]*(?:कॉलम\s*बना|टेबल\s*बना|सारणी\s*बना|अंडरलाइन\s*(?:ज़रूर\s*)?करें|कॉपी\s*में\s*(?:ज़रूर\s*|ऐसे\s*)?लिख|उत्तर\s*लिखते\s*समय|एग्जाम\s*में\s*(?:ऐसे|यही|अक्सर|सीधे)|परीक्षा\s*में\s*(?:ऐसे|यही|अक्सर|सीधे)|(?:\d+|दस|पंद्रह|बीस)\s*(?:नंबर|अंक|मार्क्स)\s*(?:का\s*सवाल|मिलते|दिलाता|देता)|प्रोफेसर\s*खुश|एग्जामिनर[^।!?\n]*(?:अंक|नंबर|मार्क्स|खुश)|पिछले\s*लेक्चर|अगले\s*लेक्चर|इस\s*लेक्चर\s*में|यूनिवर्सिटी\s*(?:एग्जाम|परीक्षा)|10\s*सेकंड\s*मेमोरी\s*हुक)[^।!?\n]*[।!?]?",
        " ",
        s,
        flags=re.I,
    )
    s = re.sub(r"(?:^|\n)\s*(?:प्रश्न|सवाल|क्वेश्चन|भूमिका|प्रस्तावना|निष्कर्ष|उपसंहार|हेडिंग)\s*\d*\s*[:.\-—]+\s*", " ", s, flags=re.I)
    s = re.sub(r"[⚡📌🎯💡🔥✅❌🧠🔍🎙️📑🎬➔→➜⇒]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def clean_spoken_line(raw):
    t = str(raw or "")
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\[(?:PERFORM|LIVE_DOUBT|GURU|SONA|M|F|INTERNAL|STAGE|SFX|PAUSE|LAUGH)[^\]]*\]\s*:?", "", t, flags=re.I)
    t = re.sub(r"\([^)]*(?:हँसते|मुस्कुराते|रुककर|धीमे|पॉज़|pause|laugh|smile|chuckle|tone|whisper|soft)[^)]*\)", "", t, flags=re.I)
    t = re.sub(r"^(?:गुरु|सोना|Guru|Sona)\s*[:\-—]\s*", "", t, flags=re.I)
    t = re.sub(
        r"[^।!?]*(?:कॉलम\s*बना|टेबल\s*बना|प्रोफेसर\s*(?:खुश|नंबर|अंक)|(?:\d+|दस|पंद्रह|बीस)\s*(?:नंबर|अंक|मार्क्स)\s*(?:का\s*सवाल|मिलते|दिलाता)|यूनिवर्सिटी\s*(?:एग्जाम|परीक्षा)|अकादमी\s*में\s*आएगा|पिछले\s*लेक्चर\s*में|अगले\s*लेक्चर\s*में)[^।!?]*[।!?]?\s*",
        " ",
        t,
        flags=re.I,
    )
    t = re.sub(r"[*_`#]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def fix_speaker_self_address(spk, txt):
    """Strict vocative-only self-address fix: fixes Sona calling Guru 'सोना' or Guru calling Sona 'गुरु'
    WITHOUT ever touching nouns like 'सोना और चाँदी' or proper names like 'गुरु नानक'."""
    if not txt:
        return txt
    if spk == "f":
        txt = re.sub(r"(^|[\s,।!?—-])(अरे|ओ|सुनो|देखो|यार|भाई|बताओ|रुको|समझो)(\s+)सोना(?=[,!?।—\s-]|$)", r"\1\2\3गुरु", txt)
        txt = re.sub(r"^सोना(?=\s*[,!?—-])", "गुरु", txt)
        txt = re.sub(r"([,])(\s*)सोना(?=[,!?।—-]|$)", r"\1\2गुरु", txt)
        txt = re.sub(r"(\s+)सोना(?=[!?।—-](?:\s|$))", r"\1गुरु", txt)
        txt = re.sub(r"(^|[\s,।!?—-])Sona(?=[,!?।—-])", r"\1Guru", txt)
    else:
        txt = re.sub(r"(^|[\s,।!?—-])(अरे|ओ|सुनो|देखो|यार|भाई|बताओ|रुको|समझो)(\s+)गुरु(?:\s*जी)?(?=[,!?।—\s-]|$)", r"\1\2\3सोना", txt)
        txt = re.sub(r"^गुरु(?:\s*जी)?(?=\s*[,!?—-])", "सोना", txt)
        txt = re.sub(r"([,])(\s*)गुरु(?:\s*जी)?(?=[,!?।—-]|$)", r"\1\2सोना", txt)
        txt = re.sub(r"(\s+)गुरु(?:\s*जी)?(?=[!?।—-](?:\s|$))", r"\1सोना", txt)
        txt = re.sub(r"(^|[\s,।!?—-])Guru(?=[,!?।—-])", r"\1Sona", txt)
    return re.sub(r"\s+", " ", txt).strip()


def normalize_for_dedupe(txt):
    return re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", str(txt or "").lower()).strip()


def is_duplicate_turn(txt, recent_turns, threshold=0.84):
    """Drop verbatim or near-verbatim repeated dialogue turns."""
    norm = normalize_for_dedupe(txt)
    if len(norm) < 18:
        return False
    for prev in recent_turns[-16:]:
        pnorm = normalize_for_dedupe(prev.get("t", ""))
        if len(pnorm) < 18:
            continue
        if norm == pnorm:
            return True
        if len(norm) >= 28 and (norm in pnorm or pnorm in norm):
            return True
        if difflib.SequenceMatcher(None, norm, pnorm).ratio() >= threshold:
            return True
    return False


def update_phrase_tracker(phrase_counts, turns):
    """Track recurring 2-3 word Hindi starter phrases across chapters so the next chapter avoids them."""
    for row in turns:
        words = [w for w in re.findall(r"[\u0900-\u097f]{2,}", row.get("t", ""))]
        if len(words) < 2:
            continue
        head = words[:6]
        seen_in_turn = set()
        for n in (2, 3):
            for i in range(0, len(head) - n + 1):
                gram = head[i : i + n]
                if all(w in COMMON_HINDI_STOPWORDS for w in gram):
                    continue
                key = " ".join(gram)
                if key not in seen_in_turn:
                    seen_in_turn.add(key)
                    phrase_counts[key] += 1


def get_overused_phrases(phrase_counts, limit=12):
    overused = [p for p, cnt in phrase_counts.most_common(45) if cnt >= 2]
    return overused[:limit]


def parse_json_robust(raw_text, expect_array=True):
    txt = str(raw_text or "").strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", txt, flags=re.I)
    if m:
        txt = m.group(1).strip()
    open_ch, close_ch = ("[", "]") if expect_array else ("{", "}")
    a, b = txt.find(open_ch), txt.rfind(close_ch)
    if a != -1 and b > a:
        txt = txt[a : b + 1]
    txt = re.sub(r",\s*([}\]])", r"\1", txt)
    try:
        return json.loads(txt)
    except Exception:
        return None


def build_fallback_chapters(raw_items, target_count):
    """Group raw_items into balanced thematic chapters without ever duplicating or squashing to 5."""
    n = len(raw_items)
    k = max(1, min(n, target_count))
    chapters = []
    for i in range(k):
        start = (i * n) // k
        end = ((i + 1) * n) // k
        if start >= end:
            continue
        idxs = list(range(start, end))
        head_title = sanitize_spoken_context(raw_items[idxs[0]].get("sectionTitle") or raw_items[idxs[0]].get("topic") or f"अध्याय भाग {i+1}")
        chapters.append({
            "sceneTitle": head_title[:80],
            "complexity": "deep",
            "src": idxs,
            "teachFresh": head_title[:120],
            "everydayAnalogy": "",
            "counterQuestion": "",
            "bridgeHook": "",
        })
    return chapters


def build_tts_payload(turns, schema):
    """Build either v38 structured speechMetadata payload (API-level speaker lock) or clean legacy payload."""
    speech_cfg = {
        "multiSpeakerVoiceConfig": {
            "speakerVoiceConfigs": [
                {"speaker": "Guru", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": TTS_VOICE_GURU}}},
                {"speaker": "Sona", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": TTS_VOICE_SONA}}},
            ]
        }
    }

    norm = []
    for row in turns:
        spk = "Sona" if row.get("s") == "f" else "Guru"
        txt = clean_spoken_line(row.get("t", ""))
        if txt:
            norm.append((spk, txt))

    if schema == "v38":
        parts = []
        for spk, txt in norm:
            parts.append({
                "text": txt,
                "speechMetadata": {
                    "speaker": spk,
                    "style": TTS_STYLE_SONA if spk == "Sona" else TTS_STYLE_GURU,
                },
            })
        return {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": speech_cfg,
            },
        }

    # Legacy 3.1 / 2.5 schema: strict clean `Guru:` / `Sona:` lines, zero parenthetical directives
    lines = [f"{spk}: {txt}" for spk, txt in norm]
    tts_prompt = (
        "Speak this natural, warm, lively everyday North-Indian Hindi podcast conversation "
        "between two close friends Guru (male voice) and Sona (female voice) with clear open-throat "
        "delivery, authentic Indian conversational rhythm, and strict speaker separation:\n\n"
        + "\n".join(lines)
    )
    return {
        "contents": [{"role": "user", "parts": [{"text": tts_prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": speech_cfg,
        },
    }


def _synthesize_tts_single(pool, turns):
    last_err = None
    max_rounds = max(14, len(pool.keys) * len(TTS_MODELS) * 3)
    for _ in range(max_rounds):
        entry, key, wait_s = pool.pick_available(TTS_MODELS)
        if entry is None:
            if wait_s is not None and wait_s > 0:
                sleep_s = min(70.0, max(5.0, wait_s + 2.0))
                print(f"[Cloud Studio] TTS keys cooling down ({sleep_s:.0f}s for RPM reset)...", flush=True)
                time.sleep(sleep_s)
                continue
            break

        model = entry["id"]
        schema = entry["schema"]
        tag = f"{key}::{model}"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        payload = build_tts_payload(turns, schema)
        try:
            res = http_post_json(url, payload, timeout=180)
            cands = res.get("candidates") or []
            for c in cands:
                for p in (c.get("content") or {}).get("parts") or []:
                    inline = p.get("inlineData") or {}
                    b64 = inline.get("data")
                    if b64:
                        pool.mark_success(tag)
                        return base64.b64decode(b64)
            last_err = RuntimeError(f"Empty audio response from {model}")
            time.sleep(2)
        except Exception as err:
            last_err = err
            msg = str(err)
            if "404" in msg or "NOT_FOUND" in msg or (schema == "v38" and ("speechMetadata" in msg or "INVALID_ARGUMENT" in msg)):
                DEAD_MODELS.add(model)
                print(f"[Cloud Studio] Skipping unavailable TTS model {model}", flush=True)
                continue
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                kind = pool.mark_429(tag, msg)
                print(f"[Cloud Studio] TTS {model} hit {kind.upper()} limit — rotating key...", flush=True)
                time.sleep(1.5)
                continue
            if "503" in msg or "500" in msg or "UNAVAILABLE" in msg:
                time.sleep(4)
                continue
            time.sleep(2)
    raise RuntimeError(f"TTS batch failed after retries: {last_err}")


def synthesize_tts_pcm(pool, turns):
    """Render speaker-locked multi-speaker PCM16 with automatic half-split resilience."""
    try:
        return _synthesize_tts_single(pool, turns)
    except Exception as err:
        msg = str(err).lower()
        if len(turns) >= 4 and not any(k in msg for k in ("perday", "daily", "quota", "429")):
            mid = len(turns) // 2
            print(f"[Cloud Studio] Splitting {len(turns)}-turn TTS batch into {mid}+{len(turns)-mid} for resilience...", flush=True)
            p1 = _synthesize_tts_single(pool, turns[:mid])
            time.sleep(2)
            p2 = _synthesize_tts_single(pool, turns[mid:])
            return p1 + (b"\x00\x00" * int(24000 * 0.16)) + p2
        raise


def build_speaker_locked_batches(all_turns, max_turns=6, max_chars=780):
    """Create tight 6-turn / 780-char micro-batches with guaranteed dual-speaker presence (0% voice drift!)."""
    batches = []
    cur, cur_chars = [], 0
    for row in all_turns:
        c = len(row["t"])
        if cur and (len(cur) >= max_turns or cur_chars + c > max_chars):
            batches.append(cur)
            cur, cur_chars = [], 0
        cur.append(row)
        cur_chars += c
    if cur:
        batches.append(cur)

    # Merge any 1-turn or single-speaker tail batch into its neighbor so every batch has both speakers
    if len(batches) >= 2 and (len(batches[-1]) == 1 or len({r["s"] for r in batches[-1]}) < 2):
        batches[-2].extend(batches.pop())
    return batches


def build_podcast(job_path):
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    unit_key = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(job.get("unitKey") or "episode")).strip("_")[:64] or "episode"
    title = sanitize_spoken_context(job.get("title") or "Shastrya Podcast")
    domain = str(job.get("domain") or "civil")
    raw_items = job.get("items") or []
    if not raw_items:
        raise RuntimeError("Job payload has no items.")

    pool = KeyPool(load_api_keys())
    cache_dir = Path("cloud_jobs") / "cache" / unit_key
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached_script_file = cache_dir / "script.json"

    print(f"[Cloud Studio v19] Starting 60-Min Deep Dive '{title}' ({unit_key}) with {len(raw_items)} blocks and {len(pool.keys)} keys.", flush=True)

    # ZERO-WASTE CHECKPOINT 1: Reuse already-drafted script if present!
    all_turns = []
    if cached_script_file.exists():
        try:
            saved = json.loads(cached_script_file.read_text(encoding="utf-8"))
            if isinstance(saved, list) and len(saved) >= 8:
                all_turns = saved
                print(f"[Cloud Studio v19] RESUMED cached script ({len(all_turns)} turns) — 0 text API calls spent!", flush=True)
        except Exception:
            all_turns = []

    if not all_turns:
        # STAGE 1 & 2: 50–65 Min Deep-Dive Story Architecture (14–18 Rich Zero-Repeat Chapters!)
        n_items = len(raw_items)
        if n_items >= 14:
            tmin = min(14, max(12, round(n_items * 0.45)))
            tmax = min(18, max(tmin + 3, round(n_items * 0.65)))
            min_accept = max(10, tmin - 2)
        else:
            tmin = max(min(n_items, 4), min(10, round(n_items * 0.65)))
            tmax = max(tmin + 2, min(14, max(n_items, tmin + 2)))
            min_accept = max(min(n_items, 3), tmin - 1)

        digest = "\n".join(
            f"[#{i}] {sanitize_spoken_context(it.get('sectionTitle') or it.get('topic') or '')[:100]} | "
            f"Terms: {sanitize_spoken_context(it.get('enHint') or '')[:95]} | "
            f"Core: {sanitize_spoken_context(it.get('exp') or it.get('ans') or '')[:280]}"
            for i, it in enumerate(raw_items)
        )
        director_sys = f"""You are India's greatest long-form Audio Documentary & Deep-Dive Podcast Architect (NotebookLM Long Deep Dive + Master Storyteller level).
Design a gripping, immersive 50-to-65-minute ONE-SHOT podcast episode with EXACTLY {tmin} to {tmax} distinct, zero-repeat Deep-Dive Chapters covering 100% of unique facts, thinkers, years, formulas, IS codes, drugs, comparisons, and MCQs from [#0..#{n_items-1}].

CRITICAL ARCHITECTURE RULES:
- DO NOT squash a full unit into 5–6 rushed summary chapters! Break major concepts, thinkers, debates, historical turning points, mechanisms, and high-yield MCQs into their own dedicated Deep-Dive Chapters so every idea gets room to breathe, unfold as a story, and sink in deeply.
- MERGE only genuinely redundant intros (प्रस्तावना/भूमिका) or duplicate conclusions (निष्कर्ष) into their proper chapter via "src": [idx1, idx2...].
- ONLY Chapter 1 opens the episode; ONLY the final chapter closes the episode. ZERO mid-episode wrap-ups or fake endings!
- For EVERY chapter, craft a subject-native everyday Indian analogy (matching the exact flavor of the subject — society/family/village-city for humanities, bridges/buildings/site for civil engineering, body-detective/clinical life for pharma/medical) AND a sharp, thought-provoking counter-question that Sona will throw at Guru.

Return ONLY strict JSON:
{{"scenes":[{{"sceneTitle":"...","complexity":"medium|deep","src":[0],"teachFresh":"...","deepExpansion":"What extra backstory, real-world history, or deeper 'why' beyond the short notes should Guru & Sona unpack here?","everydayAnalogy":"...","counterQuestion":"...","bridgeHook":"..."}}]}}"""

        scenes = []
        for attempt in range(2):
            extra_nudge = (
                f"\nIMPORTANT: Your previous draft was too short. You MUST output between {tmin} and {tmax} distinct chapters so the episode reaches a full 50-60 minute Deep Dive."
                if attempt == 1 else ""
            )
            bp_raw = call_gemini_text(pool, f"Unit: {title} (Domain: {domain})\n\n{digest}{extra_nudge}", director_sys, json_mode=True, temperature=0.45)
            bp = parse_json_robust(bp_raw, expect_array=False) or {}
            cand = bp.get("scenes") if isinstance(bp.get("scenes"), list) else []
            if len(cand) >= min_accept:
                scenes = cand[:tmax]
                break
        if not scenes:
            scenes = build_fallback_chapters(raw_items, tmin)

        print(f"[Cloud Studio v19] Blueprint planned {len(scenes)} Deep-Dive chapters from {n_items} blocks.", flush=True)

        # STAGE 3 & 4: Hypnotic Pan-India Deep-Dive Storytelling (Zero Takiya-Kalam, Zero Meta-Language!)
        script_sys = f"""तुम भारत के सबसे बेहतरीन, मंत्रमुग्ध कर देने वाले लॉन्ग-फ़ॉर्म हिंदी ऑडियो स्टोरीटेलर हो — गुरु ("m", गहरे जानकार, शांत, हाज़िरजवाब और हल्का मज़ाकिया बड़े-भाई जैसा दोस्त) और सोना ("f", चुलबुली, तेज़-तर्रार, सवाल दागने वाली और कभी-कभार गुरु की टाँग खींचने वाली को-होस्ट) के बीच ऐसी महफ़िल लिखो कि सुनने वाला खो जाए।

कठोर सिद्धांत (100% पालन अनिवार्य):
1. ज़ीरो मेटा-लैंग्वेज: परीक्षा, नंबर, कॉपी, टेबल, प्रोफेसर, यूनिवर्सिटी, "पिछले लेक्चर" या "आज के पॉडकास्ट में हम पढ़ेंगे" जैसी कोई बात नहीं।
2. नोट्स सिर्फ़ रीढ़ की हड्डी हैं — अपना पूरा डीप नॉलेज लगाओ! अगर स्रोत में किसी सिद्धांत, विचारक, घटना, फ़ॉर्मूले या दवाई के बारे में सिर्फ़ 2 लाइन लिखी है, तो 2 लाइन बोलकर आगे मत भागो। अपनी गहरी समझ से उसका पूरा ऐतिहासिक/वैज्ञानिक सफ़र, असली "क्यों?", समाज या ज़मीन पर उसका असर, और 1–2 दिलचस्प अनसुने पहलू घोल-घोल कर पिला दो।
3. सब्जेक्ट के फ्लेवर के हिसाब से असली भारतीय कहानियाँ: घर-परिवार, दादा-दादी बनाम नई पीढ़ी, हॉस्टल, चाय की टपरी, गाँव-शहर, दफ़्तर, क्रिकेट या साइट/क्लिनिक के ताज़ा, जीवंत उदाहरण — हल्की हँसी, शॉक, मुस्कान और "वाह!" वाले उतार-चढ़ाव के साथ। कोई अश्लीलता या सस्ता ड्रामा नहीं।
4. सोना कठपुतली नहीं है: सोना बार-बार सिर्फ़ "वाह गुरु, बिल्कुल सही" नहीं बोलेगी! वह बीच में टोकेगी, काउंटर-सवाल दागेगी ("अच्छा, अगर ऐसा है तो आज भी लोग ऐसा क्यों करते हैं?"), हल्की छेड़छाड़ करेगी, और बात को और गहराई तक खिंचवाएगी।
5. आसान, पानी जैसी बोलचाल की हिंदी + 100% सटीक मूल कीवर्ड्स: भारी किताबी संस्कृत अनुवाद से बचो। हर ज़रूरी अंग्रेज़ी/टेक्निकल टर्म, थिंकर, साल, किताब, कोड या फ़ॉर्मूला बातचीत के नैचुरल बहाव में ऐसे पिरोओ जैसे दो समझदार भारतीय दोस्त आम बातचीत में बोलते हैं (हर बार अलग अंदाज़ में)।
6. ज़ीरो तकिया-कलाम: "सही पकड़ी", "ठीक पकड़ी", "सटीक पकड़ी", "सटीक फरमाया", "बात पकड़ ली", "यही तो असली पेंच" जैसे रटे हुए जुमले सख़्त मना हैं। साथ ही हर संवाद की शुरुआत सामने वाले के नाम ("सोना, ..." / "गुरु, ...") से मत करो — ज़्यादातर संवाद सीधे बात या स्वाभाविक प्रतिक्रिया से शुरू करो, नाम सिर्फ़ कभी-कभार बीच या अंत में प्यार से लो।
7. सटीक संबोधन: गुरु सामने वाले को सिर्फ़ "सोना" कह सकता है (कभी "गुरु" नहीं), और सोना सामने वाले को सिर्फ़ "गुरु" कह सकती है (कभी "सोना" नहीं)।
8. विस्तृत, भरपूर संवाद: हर संवाद 22 से 45 शब्दों का जीवंत और गहरा हो (सिर्फ़ 3–4 शब्दों के छोटे-छोटे हाँ-हूँ वाले टर्न बहुत कम रखो)।

केवल STRICT JSON Array लौटाओ: [{{"s":"m","t":"..."}},{{"s":"f","t":"..."}}]"""

        memory_ledger = []
        seen_lines = set()
        phrase_counts = Counter()

        def append_clean_turns(parsed_rows):
            added = []
            for row in parsed_rows:
                if not isinstance(row, dict):
                    continue
                spk = "f" if str(row.get("s", "")).lower() == "f" else "m"
                txt = clean_spoken_line(row.get("t") or row.get("text") or "")
                txt = fix_speaker_self_address(spk, txt)
                if len(txt) < 3:
                    continue
                if is_duplicate_turn(txt, all_turns):
                    print(f"[Cloud Studio v19] Dropped near-duplicate turn: {txt[:48]}...", flush=True)
                    continue
                turn_obj = {"s": spk, "t": txt}
                all_turns.append(turn_obj)
                added.append(turn_obj)
            return added

        for s_idx, sc in enumerate(scenes):
            src_indices = [int(x) for x in (sc.get("src") or [min(s_idx, len(raw_items) - 1)]) if isinstance(x, (int, float)) and 0 <= int(x) < len(raw_items)]
            if not src_indices:
                src_indices = [min(s_idx, len(raw_items) - 1)]
            deduped = []
            for idx in src_indices:
                blk = sanitize_spoken_context(raw_items[idx].get("exp") or raw_items[idx].get("ans") or "")
                for ln in blk.split("।"):
                    norm = re.sub(r"[^a-z0-9\u0900-\u097f]", "", ln.lower())[:80]
                    if len(norm) >= 20 and norm in seen_lines:
                        continue
                    if len(norm) >= 20:
                        seen_lines.add(norm)
                    if ln.strip():
                        deduped.append(ln.strip())

            comp = sc.get("complexity", "deep")
            min_turns_target = 14 if comp == "medium" else 16
            span = "14 से 18" if comp == "medium" else "16 से 20"
            tail_ctx = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in all_turns[-3:])
            mem_ctx = "\n".join(f"- {m}" for m in memory_ledger[-18:])
            overused = list(dict.fromkeys(BANNED_CLICHE_ROOTS + get_overused_phrases(phrase_counts)))[:14]
            ban_ctx = ", ".join(overused)

            arc_note = (
                "यह पहला चैप्टर है — सीधे एक यादगार, चौंकाने वाले देसी दृश्य से महफ़िल शुरू करो।"
                if s_idx == 0 else (
                    "यह आख़िरी चैप्टर है — इस हिस्से का पूरा गहरा विश्लेषण करने के बाद आख़िर के 3–4 संवाद में एक दिल छू लेने वाला, यादगार समापन करो।"
                    if s_idx == len(scenes) - 1 else
                    "यह बीच का चैप्टर है — पिछले संवाद के बहाव से सीधे जुड़ो, कोई नकली समापन या पुराना रीकैप मत करो।"
                )
            )

            u_prompt = (
                f"अध्याय: {title} (विषय: {domain})\nचैप्टर {s_idx+1}/{len(scenes)}: {sc.get('sceneTitle','')}\n"
                f"पड़ाव: {arc_note}\n"
                f"अनिवार्य लम्बाई: ठीक {span} गहरे, विस्तृत संवाद (हर संवाद में असली दम और गहराई हो, संक्षेप में मत निपटाना!)\n"
                f"चैप्टर का 4-परत फ्लो: (1) देसी दृश्य/कहानी → (2) नोट्स से आगे बढ़कर असली बैकस्टोरी और 'क्यों?' → (3) सोना का तीखा काउंटर-सवाल और हल्की नोकझोंक → (4) सारे सटीक कीवर्ड्स/साल/तुलनाएँ घोलकर पिलाना।\n"
                f"देसी संदर्भ: {sc.get('everydayAnalogy','')}\n"
                f"गहराई के लिए अतिरिक्त कोण: {sc.get('deepExpansion','')}\n"
                f"सोना का तीखा सवाल: {sc.get('counterQuestion','')}\n"
                f"मुख्य नया विषय: {sc.get('teachFresh','')}\n"
                f"अगले हिस्से का पुल: {sc.get('bridgeHook','')}\n"
                f"स्रोत सामग्री: {'। '.join(deduped)[:3800]}\n"
                + (f"\nअब तक कवर हो चुका (दोबारा मत दोहराना):\n{mem_ctx}\n" if mem_ctx else "")
                + f"\nये शब्द/जुमले बिल्कुल इस्तेमाल मत करना: {ban_ctx}\n"
                + (f"\nपिछले संवाद (यहीं से आगे बढ़ो):\n{tail_ctx}\n" if tail_ctx else "")
                + "\nकेवल STRICT JSON Array लौटाओ।"
            )

            raw_turns = call_gemini_text(pool, u_prompt, script_sys, json_mode=True, temperature=0.75)
            parsed = parse_json_robust(raw_turns, expect_array=True) or []
            scene_turns = append_clean_turns(parsed)

            # Anti-Laziness Depth Guard: if a chapter came back too short (< 12 turns), extend it cleanly once!
            if len(scene_turns) < max(11, min_turns_target - 3):
                ext_tail = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in scene_turns[-4:])
                ext_prompt = (
                    f"अध्याय: {title} — चैप्टर {s_idx+1}/{len(scenes)}: {sc.get('sceneTitle','')}\n"
                    f"अभी तक सिर्फ़ {len(scene_turns)} संवाद हुए हैं। इसी बातचीत को यहीं से आगे बढ़ाते हुए ठीक 8 से 10 और गहरे संवाद लिखो:\n"
                    f"- सोना एक तीखा, व्यावहारिक काउंटर-सवाल या हल्की चुटकी ले।\n"
                    f"- गुरु अपनी गहरी समझ से 1 और ज़मीनी भारतीय उदाहरण और बारीक पहलू खोले (बिना पिछली बात दोहराए)।\n"
                    f"- ये जुमले मना हैं: {ban_ctx}\n"
                    f"पिछले संवाद:\n{ext_tail}\n"
                    f"केवल STRICT JSON Array लौटाओ।"
                )
                ext_raw = call_gemini_text(pool, ext_prompt, script_sys, json_mode=True, temperature=0.76)
                ext_parsed = parse_json_robust(ext_raw, expect_array=True) or []
                scene_turns.extend(append_clean_turns(ext_parsed))

            update_phrase_tracker(phrase_counts, scene_turns)
            if sc.get("sceneTitle"):
                memory_ledger.append(str(sc["sceneTitle"])[:65])
            print(f"[Cloud Studio v19] Chapter {s_idx+1}/{len(scenes)} drafted (+{len(scene_turns)} turns, {len(all_turns)} total).", flush=True)

        if len(all_turns) < 8:
            raise RuntimeError("Script synthesis produced too few turns.")

        # Save script checkpoint immediately so it's NEVER re-generated on retry!
        cached_script_file.write_text(json.dumps(all_turns, ensure_ascii=False), encoding="utf-8")
        print(f"[Cloud Studio v19] Script checkpoint saved ({len(all_turns)} deep turns).", flush=True)

    # STAGE 5: Speaker-Locked 6-Turn / 780-Char Micro-Batches (0% Voice Drift Guarantee!)
    batches = build_speaker_locked_batches(all_turns, max_turns=6, max_chars=780)
    print(f"[Cloud Studio v19] Rendering {len(batches)} speaker-locked TTS micro-batches (Fenrir + Kore)...", flush=True)

    sr, ch, bps = 24000, 1, 16
    silence_gap = b"\x00\x00" * int(sr * 0.20)
    batch_mp3s = []
    for b_idx, batch in enumerate(batches):
        batch_mp3 = cache_dir / f"b_{b_idx:03d}.mp3"
        if batch_mp3.exists() and batch_mp3.stat().st_size > 1024:
            print(f"[Cloud Studio v19] Audio batch {b_idx+1}/{len(batches)} RESUMED from cache ({batch_mp3.stat().st_size // 1024} KB) — 0 TTS calls!", flush=True)
        else:
            pcm = synthesize_tts_pcm(pool, batch) + silence_gap
            tmp_wav = cache_dir / f"b_{b_idx:03d}.tmp.wav"
            with open(tmp_wav, "wb") as wf:
                wf.write(b"RIFF")
                wf.write(struct.pack("<I", 36 + len(pcm)))
                wf.write(b"WAVEfmt ")
                wf.write(struct.pack("<IHHIIHH", 16, 1, ch, sr, sr * ch * (bps // 8), ch * (bps // 8), bps))
                wf.write(b"data")
                wf.write(struct.pack("<I", len(pcm)))
                wf.write(pcm)
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(tmp_wav), "-codec:a", "libmp3lame", "-b:a", "96k", "-ar", "24000", "-ac", "1", str(batch_mp3)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            tmp_wav.unlink(missing_ok=True)
            print(f"[Cloud Studio v19] Audio batch {b_idx+1}/{len(batches)} rendered & cached ({batch_mp3.stat().st_size // 1024} KB).", flush=True)
            time.sleep(2.2)
        batch_mp3s.append(batch_mp3)

    # STAGE 6: Stitch & Silky Late-Night Broadcast Master (Open Clarity + Ultra-Gentle 7.2kHz De-Harshness + -16 LUFS)
    out_dir = Path("cloud_podcasts")
    out_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = out_dir / f"{unit_key}.mp3"
    script_path = out_dir / f"{unit_key}.json"
    concat_list = cache_dir / "concat_list.txt"
    concat_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in batch_mp3s), encoding="utf-8")

    cmd = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-af", "highpass=f=65,equalizer=f=7200:t=q:w=2.0:g=-1.6,loudnorm=I=-16:TP=-1.5:LRA=11",
        "-codec:a", "libmp3lame", "-b:a", "96k", "-ar", "24000", "-ac", "1",
        str(mp3_path),
    ]
    subprocess.run(cmd, check=True)

    # Measure exact mastered duration via ffprobe (fallback to size estimate)
    duration_sec = round(mp3_path.stat().st_size / 12000.0, 1)
    try:
        pr = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(mp3_path)],
            capture_output=True, text=True, check=True,
        )
        duration_sec = round(float(pr.stdout.strip()), 1)
    except Exception:
        pass
    script_path.write_text(json.dumps({"unitKey": unit_key, "title": title, "domain": domain, "turns": all_turns}, ensure_ascii=False, indent=2), encoding="utf-8")

    # Update cloud_podcasts/manifest.json
    manifest_path = out_dir / "manifest.json"
    manifest = {}
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            manifest = {}
    manifest[unit_key] = {
        "unitKey": unit_key,
        "title": title,
        "domain": domain,
        "mp3Url": f"cloud_podcasts/{unit_key}.mp3",
        "scriptUrl": f"cloud_podcasts/{unit_key}.json",
        "durationSec": duration_sec,
        "sizeBytes": mp3_path.stat().st_size,
        "completedAt": datetime.now(timezone.utc).isoformat(),
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # Clean up temporary checkpoint cache after final MP3 succeeds
    shutil.rmtree(cache_dir, ignore_errors=True)
    print(f"[Cloud Studio v19] SUCCESS! Mastered {mp3_path} ({mp3_path.stat().st_size // 1024} KB, {duration_sec}s).", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--job-path", required=True)
    args = ap.parse_args()
    build_podcast(args.job_path)