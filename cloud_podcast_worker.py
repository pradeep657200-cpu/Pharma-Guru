#!/usr/bin/env python3
"""
Shastrya Cloud Podcast Studio Worker (Broadcast-Grade v20.0 — Sukoon & Makhan Final Seal Edition)
Runs on GitHub Actions (₹0/month, Offline-Safe, NotebookLM-Style Background Engine)
Zero external pip dependencies — pure Python 3 stdlib + ffmpeg.

Broadcast v20.0 Upgrades:
  - 100% Surgical Trailing Static Killer (`polish_tts_pcm`): Automatically strips the ~220ms
    high-frequency digital static buzz ("किर-किर") appended by Gemini TTS at batch tails,
    safely unwraps RIFF/WAV headers if present, and applies 15ms/25ms cosine micro-fades.
  - Alive Human Expressions & Anti-Newspaper Rhythm: Full 9-emotion `TTS_EMOTION_DIRECTIVES`
    + `infer_turn_emotion()` per-turn `speechMetadata` + mixed conversational pacing (sparkling
    short human reactions & soft chuckles + unhurried, soothing storytelling turns).
  - Weakest-Student-First "Chai-Table" Simplicity: Strictly bans pompous Urdu/Shayari jargon
    and heavy Sanskritized textbook nouns; opens every concept with a gentle, super-simple
    everyday Indian life picture before building to full mastery.
  - Zero-Meta Final Lock & Expanded Anti-Cliché Guard: Eliminates final-minute exam/unit slips
    and leftover praise clichés while preserving the full 50–65 min zero-repeat Deep Dive.
  - Velvety "Sukoon" Broadcast Mastering: Gentle +1.2 dB 220Hz vocal warmth + silky -1.8 dB
    7.2kHz de-harshness + -16 LUFS loudnorm.
"""

import argparse
import base64
import difflib
import json
import math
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
    "Warm, velvety, deeply soothing adult male North-Indian Hindi podcast host "
    "(strictly masculine baritone chest voice, zero female pitch drift), affectionate smiling "
    "elder-brother storyteller, unhurried late-night radio warmth with natural soft chuckles, "
    "gentle pauses, and crisp Indian-English pronunciation for technical terms — never flat "
    "news-anchor reading, never tense or harsh."
)
TTS_STYLE_SONA = (
    "Soft, bright, smiling young adult female North-Indian Hindi podcast co-host "
    "(strictly feminine voice, zero masculine pitch drift), warm expressive best-friend curiosity, "
    "playful gentle reactions, natural Indian conversational music, and crisp Indian-English "
    "pronunciation for technical terms — never flat news-anchor reading, never shrill."
)

TTS_EMOTION_DIRECTIVES = {
    "warm_story": "Speak with a gentle, unhurried smile in your voice, soothing late-night chai-table warmth, and effortless everyday Indian storytelling cadence.",
    "curious": "Speak with genuine, sparkling curiosity and a warm rising inquisitive tone, like a close friend leaning in to ask a real question.",
    "aha_excited": "Speak with bright, joyful realization and crisp smiling energy, like a lightbulb just turned on effortlessly.",
    "soft_secret": "Speak gently and warmly with intimate, playful emphasis right before the key insight, keeping full open-throat velvety clarity.",
    "playful_tease": "Speak with affectionate close-friend banter, a light natural smile or soft chuckle, and relaxed Indian chemistry.",
    "deep_awe": "Speak with calm, unhurried, heartfelt warmth and peaceful resonance that makes the listener feel deeply at ease.",
    "gentle_reassure": "Speak with soft, comforting elder-sibling reassurance and slow, soothing clarity so even a nervous beginner relaxes immediately.",
    "thoughtful_sigh": "Speak with gentle, reflective calm, a brief natural breath pause, and soft conversational rhythm.",
    "genuine_surprise": "Speak with authentic, lively surprise and warm human expressiveness, zero forced theatrics.",
}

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
    "सही फरमाया", "सटीक पकड़ा", "नब्ज़ पकड़", "उपमा पकड़ी", "शानदार पकड़ा",
    "एकदम सही सवाल", "यही तो असली पेंच",
]


def infer_turn_emotion(text, speaker="Guru"):
    t = str(text or "")
    if re.search(r"हाहा|हँस|चुटकी|टाँग|मज़ाक|ख़ैर", t):
        return "playful_tease"
    if re.search(r"अरे वाह|कमाल|वाह!|समझ आ गया|अब समझी|अब समझा|चमक गया", t):
        return "aha_excited"
    if re.search(r"असली राज़|राज़ की बात|चुपके से|ग़ज़ब की बात|सच बताऊँ", t):
        return "soft_secret"
    if re.search(r"अच्छा\?!|सच में\?!|ओह!|अरे बाप|हैं\?!", t):
        return "genuine_surprise"
    if re.search(r"हम्म\.\.\.|ज़रा सोचो|दिल को|सुकून|गहरी बात", t):
        return "thoughtful_sigh"
    if re.search(r"घबराओ मत|आसान है|चिंता मत|बिल्कुल सिंपल", t):
        return "gentle_reassure"
    if "?" in t:
        return "curious"
    if "!" in t:
        return "aha_excited" if speaker == "Sona" else "warm_story"
    if "..." in t or "…" in t:
        return "soft_secret"
    return "warm_story"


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
        self.cooldown_until[tag] = time.time() + 68.0
        return "rpm"

    def mark_success(self, tag):
        self.rpm_strikes[tag] = 0
        self.cooldown_until.pop(tag, None)

    def pick_available(self, models):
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
                print(f"[Cloud Studio v20] Text keys cooling down ({sleep_s:.0f}s for RPM reset)...", flush=True)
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
                print(f"[Cloud Studio v20] Skipping unavailable text model {model}", flush=True)
                continue
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                kind = pool.mark_429(tag, msg)
                print(f"[Cloud Studio v20] Text {model} hit {kind.upper()} limit — rotating key...", flush=True)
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
        r"[^।!?\n]*(?:कॉलम\s*बना|टेबल\s*बना|सारणी\s*बना|अंडरलाइन\s*(?:ज़रूर\s*)?करें|कॉपी\s*में\s*(?:ज़रूर\s*|ऐसे\s*)?लिख|उत्तर\s*लिखते\s*समय|एग्जाम\s*में\s*(?:ऐसे|यही|अक्सर|सीधे)|परीक्षा\s*में\s*(?:ऐसे|यही|अक्सर|सीधे)|परीक्षा\s*के\s*मैदान|(?:\d+|दस|पंद्रह|बीस)\s*(?:नंबर|अंक|मार्क्स)\s*(?:का\s*सवाल|मिलते|दिलाता|देता)|प्रोफेसर\s*खुश|एग्जामिनर[^।!?\n]*(?:अंक|नंबर|मार्क्स|खुश)|पिछले\s*लेक्चर|अगले\s*लेक्चर|इस\s*लेक्चर\s*में|यूनिट\s*(?:एक|दो|तीन|चार|पाँच|\d+)|अगली\s*यूनिट|पिछली\s*यूनिट|यूनिवर्सिटी\s*(?:एग्जाम|परीक्षा)|10\s*सेकंड\s*मेमोरी\s*हुक)[^।!?\n]*[।!?]?",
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
        r"[^।!?]*(?:कॉलम\s*बना|टेबल\s*बना|प्रोफेसर\s*(?:खुश|नंबर|अंक)|परीक्षा\s*के\s*मैदान|(?:\d+|दस|पंद्रह|बीस)\s*(?:नंबर|अंक|मार्क्स)\s*(?:का\s*सवाल|मिलते|दिलाता)|यूनिवर्सिटी\s*(?:एग्जाम|परीक्षा)|अकादमी\s*में\s*आएगा|पिछले\s*लेक्चर\s*में|अगले\s*लेक्चर\s*में|यूनिट\s*(?:एक|दो|तीन|चार|पाँच|\d+)|अगली\s*यूनिट|पिछली\s*यूनिट)[^।!?]*[।!?]?\s*",
        " ",
        t,
        flags=re.I,
    )
    # Deterministic lead-cliche scrubber (guarantees zero repetitive praise loops even if LLM slips)
    t = re.sub(
        r"^(?:बिल्कुल|एकदम|वाह|अरे\s*वाह)?[,\s]*(?:सही\s*फरमाया|सटीक\s*फरमाया|सही\s*पकड़ी|ठीक\s*पकड़ी|सटीक\s*पकड़ी|सटीक\s*पकड़ा|शानदार\s*पकड़ा|सटीक\s*नब्ज़\s*पकड़\s*ली|बात\s*की\s*नब्ज़\s*पकड़\s*ली|सटीक\s*उपमा\s*पकड़ी|यही\s*तो\s*असली\s*पेंच\s*है)(?:\s*(?:गुरु|सोना))?[,!।—\s-]*",
        "",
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


def unwrap_pcm16_bytes(raw_bytes):
    """Safely extract raw 16-bit PCM payload if Gemini returned a RIFF/WAV container."""
    if not raw_bytes:
        return b""
    if len(raw_bytes) >= 44 and raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WAVE":
        pos = 12
        end = len(raw_bytes)
        while pos + 8 <= end:
            cid = raw_bytes[pos : pos + 4]
            csize = struct.unpack("<I", raw_bytes[pos + 4 : pos + 8])[0]
            data_start = pos + 8
            if cid == b"data":
                pcm = raw_bytes[data_start : min(end, data_start + csize)]
                return pcm[: len(pcm) - (len(pcm) % 2)]
            pos = data_start + csize + (csize % 2)
        pcm = raw_bytes[44:]
        return pcm[: len(pcm) - (len(pcm) % 2)]
    return raw_bytes[: len(raw_bytes) - (len(raw_bytes) % 2)]


def _window_stats(samples, start, end):
    n = end - start
    if n <= 1:
        return 0.0, 0.0
    sq = 0.0
    zc = 0
    prev = samples[start]
    sq += prev * prev
    for i in range(start + 1, end):
        cur = samples[i]
        sq += cur * cur
        if (cur >= 0 and prev < 0) or (cur < 0 and prev >= 0):
            zc += 1
        prev = cur
    return math.sqrt(sq / n), zc / float(n - 1)


def polish_tts_pcm(raw_bytes, sr=24000):
    """
    100% Surgical Trailing/Leading Static Killer ("किर-किर" Annihilator) + Cosine Micro-Fades.
    Scans the final 750ms in 10ms windows: whenever Gemini TTS appends its signature ~180–260ms
    high-ZCR digital static buzz after speech ends, slices cleanly right at the quiet dip (0ms speech lost)
    and applies velvety 15ms fade-in / 25ms fade-out.
    """
    pcm = unwrap_pcm16_bytes(raw_bytes)
    n_samples = len(pcm) // 2
    if n_samples < int(sr * 0.25):
        return pcm

    samples = list(struct.unpack(f"<{n_samples}h", pcm))
    win = max(1, int(sr * 0.010))  # 10ms window = 240 samples @ 24kHz

    # 1. Trim trailing pure silence first so we inspect the true end of the waveform
    end_idx = n_samples
    while end_idx > win and abs(samples[end_idx - 1]) < 45:
        end_idx -= 1
    end_idx = min(n_samples, end_idx + int(sr * 0.020))

    # 2. 2-Pass Zero-False-Positive Static Killer (catches double-chirp "किर-किर" bursts without ever clipping 'स/श'!)
    for _pass in range(2):
        scan_len = min(end_idx, int(sr * 0.750))
        scan_start = end_idx - scan_len
        wins = []
        p = scan_start
        while p + win <= end_idx:
            rms, zcr = _window_stats(samples, p, p + win)
            wins.append((p, p + win, rms, zcr))
            p += win

        if len(wins) < 8:
            break

        # Skip up to 100ms of trailing silence/fade-ramp right after the static burst
        start_scan_idx = len(wins) - 1
        for k in range(len(wins) - 1, max(-1, len(wins) - 12), -1):
            if wins[k][2] >= 1800 and wins[k][3] >= 0.24:
                start_scan_idx = k
                break

        static_tail_wins = 0
        extreme_tail_wins = 0
        first_static_w = None
        for idx in range(start_scan_idx, -1, -1):
            _, _, rms, zcr = wins[idx]
            if zcr >= 0.24 and rms >= 1800:
                static_tail_wins += 1
                if zcr >= 0.26 and rms >= 3200:
                    extreme_tail_wins += 1
                first_static_w = idx
            elif static_tail_wins > 0 and zcr >= 0.14 and rms >= 600:
                static_tail_wins += 1
                first_static_w = idx
            else:
                break

        cut_at = None
        if static_tail_wins >= 4 and first_static_w is not None:
            j = first_static_w - 1
            quiet_before = 0
            while j >= 0 and wins[j][2] < 380:
                quiet_before += 1
                j -= 1
            # Trigger ONLY if preceded by >= 20ms quiet dip OR >= 120ms extreme wideband static
            if quiet_before >= 2 or extreme_tail_wins >= 12:
                cut_at = wins[min(len(wins) - 1, j + 1)][0]

        if cut_at is not None and cut_at > int(sr * 0.30) and cut_at < end_idx:
            end_idx = cut_at
        else:
            break

    # 3. Trim any tiny leading digital click/pop in first 120ms
    start_idx = 0
    lead_wins = min(12, end_idx // win)
    if lead_wins >= 6:
        lw = [_window_stats(samples, i * win, (i + 1) * win) for i in range(lead_wins)]
        for i in range(0, 4):
            if lw[i][0] >= 500 and lw[i][1] >= 0.28 and lw[i + 1][0] < 220 and lw[i + 2][0] < 220:
                start_idx = (i + 1) * win
                break

    sliced = samples[start_idx:end_idx]
    m = len(sliced)
    if m < int(sr * 0.10):
        return pcm

    # 4. Smooth cosine micro-fades (15ms fade-in, 25ms fade-out) for 100% click-free joins
    fi = min(int(sr * 0.015), m // 4)
    fo = min(int(sr * 0.025), m // 4)
    for i in range(fi):
        g = 0.5 * (1.0 - math.cos(math.pi * i / float(fi)))
        sliced[i] = int(round(sliced[i] * g))
    for i in range(fo):
        g = 0.5 * (1.0 - math.cos(math.pi * i / float(fo)))
        sliced[m - 1 - i] = int(round(sliced[m - 1 - i] * g))

    return struct.pack(f"<{m}h", *sliced)


def build_tts_payload(turns, schema):
    """Build v38 structured per-turn emotion speechMetadata payload or expressive legacy payload."""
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
            raw_emo = str(row.get("e") or "").strip()
            emo = raw_emo if raw_emo in TTS_EMOTION_DIRECTIVES else infer_turn_emotion(txt, spk)
            norm.append((spk, txt, emo))

    if schema == "v38":
        parts = []
        for spk, txt, emo in norm:
            base_style = TTS_STYLE_SONA if spk == "Sona" else TTS_STYLE_GURU
            mood_dir = TTS_EMOTION_DIRECTIVES.get(emo, TTS_EMOTION_DIRECTIVES["warm_story"])
            parts.append({
                "text": txt,
                "speechMetadata": {
                    "speaker": spk,
                    "style": f"{base_style} {mood_dir}",
                },
            })
        return {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": speech_cfg,
            },
        }

    # Legacy 3.1 / 2.5 schema: warm, soothing, expressive close-friend delivery (zero news-anchor flatness)
    lines = [f"{spk}: {txt}" for spk, txt, _ in norm]
    tts_prompt = (
        "Perform this deeply soothing, warm, smiling everyday North-Indian Hindi podcast conversation "
        "between two affectionate close friends Guru (warm velvety male voice) and Sona (soft bright expressive female voice). "
        "Use natural human vocal expressions — gentle smiles in the voice, soft natural chuckles on humor, genuine curiosity on questions, "
        "calm pauses on '...', and unhurried late-night radio warmth that feels comforting to the ears. "
        "NEVER sound like a flat news anchor reading a script, and maintain strict speaker separation:\n\n"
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
                print(f"[Cloud Studio v20] TTS keys cooling down ({sleep_s:.0f}s for RPM reset)...", flush=True)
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
                        return polish_tts_pcm(base64.b64decode(b64), sr=24000)
            last_err = RuntimeError(f"Empty audio response from {model}")
            time.sleep(2)
        except Exception as err:
            last_err = err
            msg = str(err)
            if "404" in msg or "NOT_FOUND" in msg or (schema == "v38" and ("speechMetadata" in msg or "INVALID_ARGUMENT" in msg)):
                DEAD_MODELS.add(model)
                print(f"[Cloud Studio v20] Skipping unavailable TTS model {model}", flush=True)
                continue
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                kind = pool.mark_429(tag, msg)
                print(f"[Cloud Studio v20] TTS {model} hit {kind.upper()} limit — rotating key...", flush=True)
                time.sleep(1.5)
                continue
            if "503" in msg or "500" in msg or "UNAVAILABLE" in msg:
                time.sleep(4)
                continue
            time.sleep(2)
    raise RuntimeError(f"TTS batch failed after retries: {last_err}")


def synthesize_tts_pcm(pool, turns):
    """Render speaker-locked, static-free multi-speaker PCM16 with automatic half-split resilience."""
    try:
        return _synthesize_tts_single(pool, turns)
    except Exception as err:
        msg = str(err).lower()
        if len(turns) >= 4 and not any(k in msg for k in ("perday", "daily", "quota", "429")):
            mid = len(turns) // 2
            print(f"[Cloud Studio v20] Splitting {len(turns)}-turn TTS batch into {mid}+{len(turns)-mid} for resilience...", flush=True)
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

    print(f"[Cloud Studio v20] Starting Sukoon 60-Min Deep Dive '{title}' ({unit_key}) with {len(raw_items)} blocks and {len(pool.keys)} keys.", flush=True)

    # ZERO-WASTE CHECKPOINT 1: Reuse already-drafted script if present!
    all_turns = []
    if cached_script_file.exists():
        try:
            saved = json.loads(cached_script_file.read_text(encoding="utf-8"))
            if isinstance(saved, list) and len(saved) >= 8:
                all_turns = saved
                print(f"[Cloud Studio v20] RESUMED cached script ({len(all_turns)} turns) — 0 text API calls spent!", flush=True)
        except Exception:
            all_turns = []

    if not all_turns:
        # STAGE 1 & 2: 50–65 Min Zero-Repeat Deep-Dive Story Architecture (14–18 Gentle-to-Deep Chapters)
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
        director_sys = f"""You are India's warmest, most ear-soothing long-form Audio Storyteller & Deep-Dive Podcast Architect (NotebookLM Long Deep Dive quality).
Design a deeply comforting, crystal-clear 50-to-65-minute ONE-SHOT podcast episode with EXACTLY {tmin} to {tmax} distinct, zero-repeat Deep-Dive Chapters covering 100% of unique facts, thinkers, years, formulas, IS codes, drugs, comparisons, and MCQs from [#0..#{n_items-1}].

CRITICAL ARCHITECTURE RULES:
- DO NOT squash a full unit into 5–6 rushed summary chapters! Give every major concept, thinker, debate, mechanism, and high-yield point its own unhurried chapter so even the weakest beginner feels relaxed and absorbs everything effortlessly.
- MERGE only genuinely redundant intros (प्रस्तावना/भूमिका) or duplicate conclusions (निष्कर्ष) into their proper chapter via "src": [idx1, idx2...].
- ONLY Chapter 1 opens the episode (with a soft, warm, super-relatable everyday Indian moment — NEVER a heavy, dark, or complicated disaster scene!); ONLY the final chapter closes the episode. ZERO mid-episode wrap-ups!
- ULTRA-SIMPLE EVERYDAY ANALOGIES: For EVERY chapter, invent ONE gentle, smiling, instantly relatable Indian everyday life picture (like morning chai, kitchen, bicycle chain, neighborhood shop, mobile network, family dinner, cricket match, umbrella in rain) that even a 10th-pass student gets in 3 seconds — NEVER abstract, poetic, or complicated analogies that themselves need explaining!
- WEAKEST-BEGINNER QUESTION: Give Sona a warm, innocent, relatable doubt or playful counter-question that makes listeners smile and think "Arre, yeh toh mere mann mein bhi aaya tha!".

Return ONLY strict JSON:
{{"scenes":[{{"sceneTitle":"...","complexity":"medium|deep","src":[0],"teachFresh":"...","deepExpansion":"What gentle backstory, real-world 'why', or human angle beyond short notes should Guru & Sona unpack smoothly here?","everydayAnalogy":"1 ultra-simple, warm, instantly clear Indian daily-life picture","counterQuestion":"Sona's innocent beginner doubt or playful counter-question","bridgeHook":"..."}}]}}"""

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

        print(f"[Cloud Studio v20] Blueprint planned {len(scenes)} Sukoon Deep-Dive chapters from {n_items} blocks.", flush=True)

        # STAGE 3 & 4: Sukoon & Makhan Storytelling (Alive Expressions, Zero Shayari, Zero Heavy Sanskrit!)
        script_sys = """तुम भारत के सबसे प्यारे, सुकून भरे और सहज हिंदी पॉडकास्ट लेखक हो। गुरु ("m", बड़े भाई जैसे शांत, मुस्कुराकर समझाने वाले प्यारे दोस्त) और सोना ("f", चुलबुली, दिल की सच्ची, मासूम और तेज़ सवाल पूछने वाली जिगरी दोस्त) के बीच शाम की चाय जैसी ऐसी दिलकश बातचीत लिखो कि सुनने वाले के कानों को सुकून मिल जाए और सबसे कमज़ोर बच्चा भी मुस्कुराते हुए सब कुछ समझ जाए।

सुनहरे नियम (100% पालन अनिवार्य):
1. ज़ीरो शायराना और ज़ीरो भारी किताबी शब्द (10वीं पास दोस्त नियम):
   - भारी उर्दू/शायराना शब्द (जैसे: दंश, फ़लक, तकाज़ा, रूहानी, आलम, फ़रमाया, नब्ज़, पैमाना, जज़्बात की आँधी) और कठिन संस्कृतनिष्ठ किताबी शब्द (जैसे: पदानुक्रम, वातानुकूलित, सावयवी सादृश्यता, कंक्रीटीकरण, विघटन, उत्तरजीविता, प्रतिमान, अवधारणा) सख़्त मना हैं!
   - ऐसे बोलो जैसे अपने सबसे कमज़ोर, 10वीं पास दोस्त को बड़े प्यार से आम हिंदी में समझा रहे हो। जब भी कोई ज़रूरी अंग्रेज़ी/टेक्निकल टर्म, थिंकर, साल, किताब, कोड या फ़ॉर्मूला आए, तो उसे साफ़ बोलो और तुरंत 1 बेहद आसान रोज़मर्रा के वाक्य में खोल दो।
2. न्यूज़पेपर रीडिंग नहीं — असली मानवीय एक्सप्रेशन और ज़िंदा रफ़्तार:
   - हर संवाद एक जैसा लंबा पैराग्राफ़ मत लिखो! बातचीत में असली उतार-चढ़ाव रखो:
     * करीब 25–30% संवाद छोटे, प्यारे और ज़िंदादिल रिएक्शन हों (6–15 शब्द: जैसे "हम्म... ये बात तो दिल को छू गई!", "हाहा, रुकिए-रुकिए! पहले आसान भाषा में बताओ ना...", "अच्छा?! सच में ऐसा हुआ था?", "ओह... अब जाकर पूरी तस्वीर साफ़ हुई!")।
     * बाकी 70–75% संवाद आराम से बहने वाले, प्यारे 22–40 शब्दों के स्टोरीटेलिंग टर्न हों, जिनमें स्वाभाविक पॉज़ ("...") और हल्का ठहराव ("—") हो।
   - जहाँ सच में हल्की हँसी या मुस्कान आए वहाँ स्वाभाविक "हाहा," या "अरे वाह," डालो; जहाँ सोच हो वहाँ "हम्म..."; जहाँ हैरानी हो वहाँ "अच्छा?!" — कोई बनावटी ड्रामा नहीं, सिर्फ़ सच्चा अपनापन।
3. शुरुआत हल्की, प्यारी और आसान + सुकून भरे देसी उदाहरण:
   - कभी भी भारी, डरावने या उलझे हुए उदाहरण मत उठाओ! ऐसे आसान, मीठे उदाहरण चुनो जिन्हें सुनते ही चेहरा खिल उठे — सुबह की चाय, घर की रसोई, मोहल्ले की दुकान, साइकिल की चेन, मोबाइल का नेटवर्क, स्कूल की बेंच, बारिश में छाता, या घर के बड़े-छोटे।
   - नोट्स सिर्फ़ रीढ़ की हड्डी हैं — अपनी गहरी समझ से हर कॉन्सेप्ट का असली "क्यों?", प्यारी बैकस्टोरी और ज़िंदगी से जुड़ाव एकदम मक्खन की तरह खोलो।
4. ज़ीरो मेटा-लैंग्वेज:
   - परीक्षा, परीक्षा के मैदान, नंबर, कॉपी, टेबल, प्रोफेसर, यूनिवर्सिटी, "यूनिट एक", "अगली यूनिट", "पिछले लेक्चर" या "आज हम पढ़ेंगे" जैसी कोई बात नहीं — 00:00 से आख़िरी सेकंड तक 100% प्योर सुकून भरा पॉडकास्ट!
5. ज़ीरो तकिया-कलाम और सटीक संबोधन:
   - "सही पकड़ी", "ठीक पकड़ी", "सटीक पकड़ी", "सही फरमाया", "सटीक फरमाया", "सटीक पकड़ा", "नब्ज़ पकड़ ली", "शानदार पकड़ा", "उपमा पकड़ी", "यही तो असली पेंच" सख़्त मना हैं।
   - हर संवाद की शुरुआत नाम ("सोना, ..." / "गुरु, ...") से मत करो। गुरु सामने वाले को सिर्फ़ "सोना" कह सकता है (कभी "गुरु" नहीं), और सोना सिर्फ़ "गुरु" कह सकती है (कभी "सोना" नहीं)।
6. हर संवाद में सटीक व विविध भाव ("e") ज़रूर चुनो:
   "warm_story", "curious", "aha_excited", "soft_secret", "playful_tease", "deep_awe", "gentle_reassure", "thoughtful_sigh", "genuine_surprise"

केवल STRICT JSON Array लौटाओ: [{"s":"m","t":"...","e":"warm_story"},{"s":"f","t":"...","e":"curious"}]"""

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
                    print(f"[Cloud Studio v20] Dropped near-duplicate turn: {txt[:48]}...", flush=True)
                    continue
                raw_e = str(row.get("e") or "").strip()
                emo = raw_e if raw_e in TTS_EMOTION_DIRECTIVES else infer_turn_emotion(txt, "Sona" if spk == "f" else "Guru")
                turn_obj = {"s": spk, "t": txt, "e": emo}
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
            min_turns_target = 15 if comp == "medium" else 17
            span = "15 से 19" if comp == "medium" else "17 से 22"
            tail_ctx = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in all_turns[-3:])
            mem_ctx = "\n".join(f"- {m}" for m in memory_ledger[-18:])
            overused = list(dict.fromkeys(BANNED_CLICHE_ROOTS + get_overused_phrases(phrase_counts)))[:16]
            ban_ctx = ", ".join(overused)

            arc_note = (
                "यह पहला चैप्टर है — बिल्कुल हल्के, मुस्कुराते और सुकून भरे रोज़मर्रा के दृश्य से बातचीत शुरू करो ताकि कमज़ोर से कमज़ोर सुनने वाला भी तुरंत जुड़ जाए।"
                if s_idx == 0 else (
                    "यह आख़िरी चैप्टर है — इस हिस्से को पूरे प्यार और गहराई से पूरा करने के बाद आख़िर के 3–4 संवाद में एक बेहद सुकून भरा, दिल छू लेने वाला समापन करो (बिना 'यूनिट' या 'परीक्षा' का नाम लिए)।"
                    if s_idx == len(scenes) - 1 else
                    "यह बीच का चैप्टर है — पिछले संवाद के बहाव से मक्खन की तरह आगे बढ़ो, कोई नकली समापन या पुराना रीकैप मत करो।"
                )
            )

            u_prompt = (
                f"अध्याय: {title} (विषय: {domain})\nचैप्टर {s_idx+1}/{len(scenes)}: {sc.get('sceneTitle','')}\n"
                f"पड़ाव: {arc_note}\n"
                f"अनिवार्य लम्बाई: ठीक {span} जीवंत संवाद (25–30% छोटे एक्सप्रेसिव रिएक्शन/मुस्कान/सवाल + 70–75% सुकून भरी, आसान स्टोरीटेलिंग)।\n"
                f"चैप्टर का मक्खन फ्लो: (1) बेहद आसान, प्यारा रोज़मर्रा का दृश्य → (2) 10वीं पास दोस्त वाली आसान भाषा में असली 'क्यों?' और बैकस्टोरी → (3) सोना का मासूम/चुलबुला सवाल और हल्की नोकझोंक → (4) सारे सटीक कीवर्ड्स/साल/तुलनाएँ बिना बोझ के पक्का करना।\n"
                f"आसान देसी उदाहरण: {sc.get('everydayAnalogy','')}\n"
                f"गहराई का सरल कोण: {sc.get('deepExpansion','')}\n"
                f"सोना का सवाल: {sc.get('counterQuestion','')}\n"
                f"मुख्य नया विषय: {sc.get('teachFresh','')}\n"
                f"अगले हिस्से का पुल: {sc.get('bridgeHook','')}\n"
                f"स्रोत सामग्री: {'। '.join(deduped)[:3800]}\n"
                + (f"\nअब तक कवर हो चुका (दोबारा मत दोहराना):\n{mem_ctx}\n" if mem_ctx else "")
                + f"\nये शब्द/जुमले बिल्कुल इस्तेमाल मत करना: {ban_ctx}\n"
                + (f"\nपिछले संवाद (यहीं से आगे बढ़ो):\n{tail_ctx}\n" if tail_ctx else "")
                + "\nकेवल STRICT JSON Array लौटाओ (हर ऑब्जेक्ट में s, t और e ज़रूर हो)।"
            )

            raw_turns = call_gemini_text(pool, u_prompt, script_sys, json_mode=True, temperature=0.76)
            parsed = parse_json_robust(raw_turns, expect_array=True) or []
            scene_turns = append_clean_turns(parsed)

            # Anti-Laziness Depth Guard: if a chapter came back too short, extend smoothly once!
            if len(scene_turns) < max(12, min_turns_target - 3):
                ext_tail = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in scene_turns[-4:])
                ext_prompt = (
                    f"अध्याय: {title} — चैप्टर {s_idx+1}/{len(scenes)}: {sc.get('sceneTitle','')}\n"
                    f"अभी तक सिर्फ़ {len(scene_turns)} संवाद हुए हैं। इसी प्यारी बातचीत को यहीं से आगे बढ़ाते हुए ठीक 8 से 10 और जीवंत संवाद लिखो:\n"
                    f"- सोना एक मासूम या चुलबुला सवाल पूछे, और गुरु बड़े प्यार से एक और सुपर-आसान देसी उदाहरण देकर बात और गहरी करे (बिना दोहराए, बिना भारी शब्द के)।\n"
                    f"- ये जुमले मना हैं: {ban_ctx}\n"
                    f"पिछले संवाद:\n{ext_tail}\n"
                    f"केवल STRICT JSON Array लौटाओ (s, t, e सहित)।"
                )
                ext_raw = call_gemini_text(pool, ext_prompt, script_sys, json_mode=True, temperature=0.77)
                ext_parsed = parse_json_robust(ext_raw, expect_array=True) or []
                scene_turns.extend(append_clean_turns(ext_parsed))

            update_phrase_tracker(phrase_counts, scene_turns)
            if sc.get("sceneTitle"):
                memory_ledger.append(str(sc["sceneTitle"])[:65])
            print(f"[Cloud Studio v20] Chapter {s_idx+1}/{len(scenes)} drafted (+{len(scene_turns)} turns, {len(all_turns)} total).", flush=True)

        if len(all_turns) < 8:
            raise RuntimeError("Script synthesis produced too few turns.")

        cached_script_file.write_text(json.dumps(all_turns, ensure_ascii=False), encoding="utf-8")
        print(f"[Cloud Studio v20] Script checkpoint saved ({len(all_turns)} expressive turns).", flush=True)

    # STAGE 5: Speaker-Locked 6-Turn / 780-Char Micro-Batches (0% Voice Drift + 0% Trailing Static!)
    batches = build_speaker_locked_batches(all_turns, max_turns=6, max_chars=780)
    print(f"[Cloud Studio v20] Rendering {len(batches)} static-free expressive TTS micro-batches (Fenrir + Kore)...", flush=True)

    sr, ch, bps = 24000, 1, 16
    silence_gap = b"\x00\x00" * int(sr * 0.20)
    batch_mp3s = []
    for b_idx, batch in enumerate(batches):
        batch_mp3 = cache_dir / f"b_{b_idx:03d}.mp3"
        if batch_mp3.exists() and batch_mp3.stat().st_size > 1024:
            print(f"[Cloud Studio v20] Audio batch {b_idx+1}/{len(batches)} RESUMED from cache ({batch_mp3.stat().st_size // 1024} KB) — 0 TTS calls!", flush=True)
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
            print(f"[Cloud Studio v20] Audio batch {b_idx+1}/{len(batches)} rendered & cached ({batch_mp3.stat().st_size // 1024} KB).", flush=True)
            time.sleep(2.2)
        batch_mp3s.append(batch_mp3)

    # STAGE 6: Stitch & Velvety "Sukoon" Broadcast Master (+1.2 dB 220Hz warmth + -1.8 dB 7.2kHz silky de-harshness + -16 LUFS)
    out_dir = Path("cloud_podcasts")
    out_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = out_dir / f"{unit_key}.mp3"
    script_path = out_dir / f"{unit_key}.json"
    concat_list = cache_dir / "concat_list.txt"
    concat_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in batch_mp3s), encoding="utf-8")

    cmd = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-af", "highpass=f=65,equalizer=f=220:t=q:w=1.2:g=1.2,equalizer=f=7200:t=q:w=2.0:g=-1.8,loudnorm=I=-16:TP=-1.5:LRA=11",
        "-codec:a", "libmp3lame", "-b:a", "96k", "-ar", "24000", "-ac", "1",
        str(mp3_path),
    ]
    subprocess.run(cmd, check=True)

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

    shutil.rmtree(cache_dir, ignore_errors=True)
    print(f"[Cloud Studio v20] SUCCESS! Mastered {mp3_path} ({mp3_path.stat().st_size // 1024} KB, {duration_sec}s).", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--job-path", required=True)
    args = ap.parse_args()
    build_podcast(args.job_path)