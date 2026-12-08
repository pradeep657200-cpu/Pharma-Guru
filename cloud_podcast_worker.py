#!/usr/bin/env python3
"""
Shastrya Cloud Podcast Studio Worker (Broadcast-Grade v18.0 — Open-Throat Mehfil Edition)
Runs on GitHub Actions (₹0/month, Offline-Safe, NotebookLM-Style Background Engine)
Zero external pip dependencies — pure Python 3 stdlib + ffmpeg.

Broadcast v18.0 Upgrades:
  - Open-Throat Voices (Fenrir + Kore): Exact natural voice pair from Shastrya Live Studio,
    strict clean `Guru:` / `Sona:` prefixes (ZERO per-line parenthetical acting tags that
    caused clenched-teeth delivery or speaker-voice flips!).
  - 12-Turn / 1500-Char Speaker-Locked TTS Batches with automatic half-split resilience.
  - True Single-Arc Consolidation: Fixed the 0.45 scene-rejection bug so overlapping blocks
    merge cleanly without 6x fake endings or fact loss.
  - Zero-Risk Code Guardrails: Near-duplicate turn killer (difflib >= 0.84), self-address
    name fixer (Sona↔Guru), and dynamic anti-takiya-kalam phrase memory across scenes.
  - Retains full v17.2 Smart 68s RPM Cooldown + Compact MP3 Batch Checkpointing + -16 LUFS.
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
    "gemini-3.1-flash-tts-preview",
    "gemini-2.5-flash-preview-tts",
    "gemini-2.5-pro-preview-tts",
]
DEAD_MODELS = set()

TTS_VOICE_GURU = "Fenrir"
TTS_VOICE_SONA = "Kore"

COMMON_HINDI_STOPWORDS = {
    "और", "है", "हैं", "था", "थी", "थे", "को", "की", "का", "के", "में", "से", "पर",
    "ने", "तो", "भी", "ही", "यह", "वह", "ये", "वो", "एक", "कि", "जो", "इस", "उस",
    "हम", "तुम", "आप", "मैं", "क्या", "क्यों", "कैसे", "जब", "तब", "अगर", "लेकिन",
    "या", "ना", "नहीं", "हाँ", "जी", "अब", "फिर", "बहुत", "सब", "कुछ", "कर", "रहा",
    "रही", "रहे", "होता", "होती", "होते", "गया", "गई", "गए", "दिया", "लिया", "कहा",
    "बोल", "बात", "गुरु", "सोना",
}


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
        """Return (model, key, wait_seconds). wait_seconds > 0 means all active keys are cooling down."""
        now = time.time()
        earliest_wait = None
        for model in models:
            if model in DEAD_MODELS:
                continue
            for _ in range(len(self.keys)):
                key = self.next_key()
                tag = f"{key}::{model}"
                if tag in self.daily_exhausted:
                    continue
                until = self.cooldown_until.get(tag, 0.0)
                if until <= now:
                    return model, key, 0.0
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


def call_gemini_text(pool, user_text, sys_prompt, json_mode=False, temperature=0.65, max_tokens=16384):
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
    # Strip ALL XML/vocal tags so legacy 3.1/2.5 TTS never glitches or reads tags aloud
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
        # 1) Preceded by explicit Hindi vocative callout
        txt = re.sub(r"(^|[\s,।!?—-])(अरे|ओ|सुनो|देखो|यार|भाई|बताओ|रुको|समझो)(\s+)सोना(?=[,!?।—\s-]|$)", r"\1\2\3गुरु", txt)
        # 2) At sentence start immediately followed by punctuation
        txt = re.sub(r"^सोना(?=\s*[,!?—-])", "गुरु", txt)
        # 3) Preceded by comma or space and immediately followed by sentence/clause punctuation
        txt = re.sub(r"([,])(\s*)सोना(?=[,!?।—-]|$)", r"\1\2गुरु", txt)
        txt = re.sub(r"(\s+)सोना(?=[!?।—-](?:\s|$))", r"\1गुरु", txt)
        txt = re.sub(r"(^|[\s,।!?—-])Sona(?=[,!?।—-])", r"\1Guru", txt)
    else:
        # 1) Preceded by explicit Hindi vocative callout
        txt = re.sub(r"(^|[\s,।!?—-])(अरे|ओ|सुनो|देखो|यार|भाई|बताओ|रुको|समझो)(\s+)गुरु(?:\s*जी)?(?=[,!?।—\s-]|$)", r"\1\2\3सोना", txt)
        # 2) At sentence start immediately followed by punctuation
        txt = re.sub(r"^गुरु(?:\s*जी)?(?=\s*[,!?—-])", "सोना", txt)
        # 3) Preceded by comma or space and immediately followed by sentence/clause punctuation
        txt = re.sub(r"([,])(\s*)गुरु(?:\s*जी)?(?=[,!?।—-]|$)", r"\1\2सोना", txt)
        txt = re.sub(r"(\s+)गुरु(?:\s*जी)?(?=[!?।—-](?:\s|$))", r"\1सोना", txt)
        txt = re.sub(r"(^|[\s,।!?—-])Guru(?=[,!?।—-])", r"\1Sona", txt)
    return re.sub(r"\s+", " ", txt).strip()


def normalize_for_dedupe(txt):
    return re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", str(txt or "").lower()).strip()


def is_duplicate_turn(txt, recent_turns, threshold=0.84):
    """Drop verbatim or near-verbatim repeated dialogue turns (fixes back-to-back repeat glitches)."""
    norm = normalize_for_dedupe(txt)
    if len(norm) < 18:
        return False
    for prev in recent_turns[-14:]:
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
    """Track recurring 2-3 word Hindi starter/filler n-grams across scenes so the next scene naturally avoids them."""
    for row in turns:
        words = [w for w in re.findall(r"[\u0900-\u097f]{2,}", row.get("t", ""))]
        if len(words) < 2:
            continue
        # Focus primarily on the opening 6 words of each turn (where takiya-kalam habits occur)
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


def get_overused_phrases(phrase_counts, limit=10):
    overused = [p for p, cnt in phrase_counts.most_common(40) if cnt >= 2]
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


def _synthesize_tts_single(pool, turns):
    # STRICT CLEAN `Guru:` / `Sona:` PREFIXES ONLY — zero parenthetical acting directives!
    lines = []
    for row in turns:
        spk = "Sona" if row.get("s") == "f" else "Guru"
        txt = clean_spoken_line(row.get("t", ""))
        if not txt:
            continue
        lines.append(f"{spk}: {txt}")
    script_body = "\n".join(lines)
    # Exact proven open-throat studio lead from Shastrya Live Studio
    tts_prompt = (
        "Speak this natural, warm, lively everyday North-Indian Hindi podcast conversation "
        "between two close friends Guru (male) and Sona (female) with authentic Indian "
        "conversational rhythm and zero robotic pauses:\n\n" + script_body
    )

    last_err = None
    max_rounds = max(12, len(pool.keys) * len(TTS_MODELS) * 3)
    for _ in range(max_rounds):
        model, key, wait_s = pool.pick_available(TTS_MODELS)
        if model is None:
            if wait_s is not None and wait_s > 0:
                sleep_s = min(70.0, max(5.0, wait_s + 2.0))
                print(f"[Cloud Studio] TTS keys cooling down ({sleep_s:.0f}s for RPM reset)...", flush=True)
                time.sleep(sleep_s)
                continue
            break

        tag = f"{key}::{model}"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        payload = {
            "contents": [{"role": "user", "parts": [{"text": tts_prompt}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "multiSpeakerVoiceConfig": {
                        "speakerVoiceConfigs": [
                            {"speaker": "Guru", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": TTS_VOICE_GURU}}},
                            {"speaker": "Sona", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": TTS_VOICE_SONA}}},
                        ]
                    }
                },
            },
        }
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
            if "404" in msg or "NOT_FOUND" in msg:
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
        if len(turns) >= 6 and not any(k in msg for k in ("perday", "daily", "quota", "429")):
            mid = len(turns) // 2
            print(f"[Cloud Studio] Splitting {len(turns)}-turn TTS batch into {mid}+{len(turns)-mid} for resilience...", flush=True)
            p1 = _synthesize_tts_single(pool, turns[:mid])
            time.sleep(2)
            p2 = _synthesize_tts_single(pool, turns[mid:])
            return p1 + (b"\x00\x00" * int(24000 * 0.18)) + p2
        raise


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

    print(f"[Cloud Studio v18] Starting '{title}' ({unit_key}) with {len(raw_items)} blocks and {len(pool.keys)} keys.", flush=True)

    # ZERO-WASTE CHECKPOINT 1: Reuse already-drafted script if present!
    all_turns = []
    if cached_script_file.exists():
        try:
            saved = json.loads(cached_script_file.read_text(encoding="utf-8"))
            if isinstance(saved, list) and len(saved) >= 4:
                all_turns = saved
                print(f"[Cloud Studio] RESUMED cached script ({len(all_turns)} turns) — 0 text API calls spent!", flush=True)
        except Exception:
            all_turns = []

    if not all_turns:
        # STAGE 1 & 2: Natural Single-Arc Story Blueprint (Zero-Repeat Merging without Fact Loss)
        tmin = max(min(len(raw_items), 3), min(10, round(len(raw_items) * 0.32)))
        tmax = max(tmin + 2, min(len(raw_items), max(12, round(len(raw_items) * 0.65))))
        digest = "\n".join(
            f"[#{i}] {sanitize_spoken_context(it.get('sectionTitle') or it.get('topic') or '')[:95]} | "
            f"Terms: {sanitize_spoken_context(it.get('enHint') or '')[:90]} | "
            f"Core: {sanitize_spoken_context(it.get('exp') or it.get('ans') or '')[:260]}"
            for i, it in enumerate(raw_items)
        )
        director_sys = f"""You are India's finest conversational audio documentary architect crafting a single seamless podcast episode.
Plan between {tmin} and {tmax} distinct, zero-repeat Story Chapters covering 100% of unique facts, thinkers, years, formulas, codes, drugs, and mechanisms from [#0..#{len(raw_items)-1}].
CRITICAL RULES:
- MERGE overlapping blocks, repeated intros (प्रस्तावना/भूमिका), and repeated conclusions (निष्कर्ष) into ONE unified chapter using "src": [idx1, idx2...].
- NEVER create mid-episode wrap-ups or fake endings: ONLY Scene 1 opens the episode, and ONLY the final scene closes the episode.
- Strict logical progression (A -> B -> C), zero repeated facts across chapters, and fresh everyday Indian analogies tailored to each concept.
Return ONLY strict JSON:
{{"scenes":[{{"sceneTitle":"...","complexity":"crisp|medium|deep","src":[0],"teachFresh":"...","everydayAnalogy":"...","curiousQuestion":"...","bridgeHook":"..."}}]}}"""

        bp_raw = call_gemini_text(pool, f"Unit: {title}\n\n{digest}", director_sys, json_mode=True, temperature=0.42)
        bp = parse_json_robust(bp_raw, expect_array=False) or {}
        # Accept any valid consolidated blueprint with >= min(len(raw_items), 3) scenes (fixes the old 0.45 rejection bug!)
        cand_scenes = bp.get("scenes") if isinstance(bp.get("scenes"), list) else []
        scenes = cand_scenes if len(cand_scenes) >= min(len(raw_items), 3) else []
        if not scenes:
            scenes = [{"sceneTitle": sanitize_spoken_context(it.get("sectionTitle") or it.get("topic") or f"Part {i+1}"), "complexity": "medium", "src": [i]} for i, it in enumerate(raw_items)]

        print(f"[Cloud Studio v18] Blueprint consolidated {len(raw_items)} blocks into {len(scenes)} zero-repeat chapters.", flush=True)

        # STAGE 3 & 4: Natural Pan-India Conversational Storytelling (Zero Catchphrase Templates!)
        script_sys = """तुम भारत के सबसे सहज, जीवंत और दिलचस्प हिंदी पॉडकास्ट लेखक हो — गुरु ("m", शांत और हाज़िरजवाब दोस्त-गाइड) और सोना ("f", जिज्ञासु, तेज़-तर्रार और हँसमुख को-होस्ट) के बीच बिल्कुल असली बातचीत लिखो।

कठोर सिद्धांत:
1. कोई परीक्षा, नंबर, कॉपी, टेबल, प्रोफेसर, यूनिवर्सिटी या "पिछले लेक्चर" की बात नहीं।
2. आसान, पानी जैसी आम बोलचाल की हिंदी — भारी किताबी संस्कृत अनुवाद से बचो। हर ज़रूरी अंग्रेज़ी/टेक्निकल टर्म, थिंकर, साल, कोड या फ़ॉर्मूला बातचीत के नैचुरल बहाव में ऐसे पिरोओ जैसे दो पढ़े-लिखे भारतीय दोस्त आम बातचीत में बोलते हैं (हर बार अलग अंदाज़ में, कभी एक ही साँचे में नहीं)।
3. असली भारतीय रोज़मर्रा के उदाहरण (घर-परिवार, हॉस्टल, मोहल्ला, चाय की टपरी, दफ़्तर, क्रिकेट) और स्वस्थ, हल्का-फुल्का ह्यूमर — ताकि रात में थका हुआ श्रोता भी मुस्कुराते हुए, बिना बोर हुए सब कुछ दिमाग़ में बैठा ले। कोई अश्लीलता या बनावटी ड्रामा नहीं।
4. ज़ीरो तकिया-कलाम: गुरु या सोना कभी एक ही तारीफ़ या प्रतिक्रिया बार-बार न दोहराएं।
5. सटीक संबोधन: गुरु सामने वाले को सिर्फ़ "सोना" कह सकता है (कभी "गुरु" नहीं), और सोना सामने वाले को सिर्फ़ "गुरु" कह सकती है (कभी "सोना" नहीं)।
6. बीच के सीन में कभी एपिसोड ख़त्म करने या "आख़िर में निचोड़" वाली बात मत लिखो — सीधा अगले हिस्से के लिए स्वाभाविक उत्सुकता छोड़ो।

केवल STRICT JSON Array लौटाओ: [{"s":"m","t":"..."},{"s":"f","t":"..."}]"""

        memory_ledger = []
        seen_lines = set()
        phrase_counts = Counter()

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
            comp = sc.get("complexity", "medium")
            span = "6 से 9" if comp == "crisp" else ("12 से 16" if comp == "deep" else "9 से 12")
            tail_ctx = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in all_turns[-3:])
            mem_ctx = "\n".join(f"- {m}" for m in memory_ledger[-18:])
            overused = get_overused_phrases(phrase_counts)
            ban_ctx = (", ".join(overused)) if overused else ""

            arc_note = (
                "यह पहला चैप्टर है — सीधे एक दिलचस्प हुक से बातचीत शुरू करो।"
                if s_idx == 0 else (
                    "यह आख़िरी चैप्टर है — नया कंटेंट पूरा करके 2-3 संवाद में एक यादगार, हल्का-फुल्का समापन करो।"
                    if s_idx == len(scenes) - 1 else
                    "यह बीच का चैप्टर है — पिछले संवाद से सीधा जुड़ो, कोई नकली समापन या पुराना रीकैप मत करो।"
                )
            )

            u_prompt = (
                f"अध्याय: {title}\nचैप्टर {s_idx+1}/{len(scenes)}: {sc.get('sceneTitle','')}\n"
                f"पड़ाव: {arc_note}\n"
                f"लम्बाई: ठीक {span} स्वाभाविक संवाद\n"
                f"देसी संदर्भ: {sc.get('everydayAnalogy','')}\n"
                f"जिज्ञासा: {sc.get('curiousQuestion','')}\n"
                f"मुख्य नया विषय: {sc.get('teachFresh','')}\n"
                f"अगला जुड़ाव: {sc.get('bridgeHook','')}\n"
                f"स्रोत सामग्री: {'। '.join(deduped)[:3400]}\n"
                + (f"\nअब तक कवर हो चुका (दोबारा मत दोहराना):\n{mem_ctx}\n" if mem_ctx else "")
                + (f"\nये शब्द/वाक्यांश पहले आ चुके हैं, अब इनका इस्तेमाल मत करना: {ban_ctx}\n" if ban_ctx else "")
                + (f"\nपिछले संवाद (यहीं से आगे बढ़ो):\n{tail_ctx}\n" if tail_ctx else "")
                + "\nकेवल STRICT JSON Array लौटाओ।"
            )
            raw_turns = call_gemini_text(pool, u_prompt, script_sys, json_mode=True, temperature=0.72)
            parsed = parse_json_robust(raw_turns, expect_array=True) or []
            scene_turns = []
            for row in parsed:
                if not isinstance(row, dict):
                    continue
                spk = "f" if str(row.get("s", "")).lower() == "f" else "m"
                txt = clean_spoken_line(row.get("t") or row.get("text") or "")
                txt = fix_speaker_self_address(spk, txt)
                if len(txt) < 2:
                    continue
                if is_duplicate_turn(txt, all_turns):
                    print(f"[Cloud Studio v18] Dropped near-duplicate turn: {txt[:48]}...", flush=True)
                    continue
                turn_obj = {"s": spk, "t": txt}
                all_turns.append(turn_obj)
                scene_turns.append(turn_obj)
            update_phrase_tracker(phrase_counts, scene_turns)
            if sc.get("sceneTitle"):
                memory_ledger.append(str(sc["sceneTitle"])[:65])
            print(f"[Cloud Studio v18] Chapter {s_idx+1}/{len(scenes)} drafted ({len(all_turns)} total turns).", flush=True)

        if len(all_turns) < 4:
            raise RuntimeError("Script synthesis produced too few turns.")

        # Save script checkpoint immediately so it's NEVER re-generated on retry!
        cached_script_file.write_text(json.dumps(all_turns, ensure_ascii=False), encoding="utf-8")
        print(f"[Cloud Studio] Script checkpoint saved ({len(all_turns)} turns).", flush=True)

    # STAGE 5: Speaker-Locked 12-turn / 1500-char Multi-Speaker TTS Batching (zero voice drift!)
    batches = []
    cur, cur_chars = [], 0
    for row in all_turns:
        c = len(row["t"])
        if cur and (len(cur) >= 12 or cur_chars + c > 1500):
            batches.append(cur)
            cur, cur_chars = [], 0
        cur.append(row)
        cur_chars += c
    if cur:
        batches.append(cur)
    # Prevent a 1-turn single-speaker tail batch from tripping multiSpeakerVoiceConfig
    if len(batches) >= 2 and len(batches[-1]) == 1:
        batches[-2].extend(batches.pop())

    print(f"[Cloud Studio v18] Rendering {len(batches)} speaker-locked TTS audio batches (Fenrir + Kore)...", flush=True)
    sr, ch, bps = 24000, 1, 16
    silence_gap = b"\x00\x00" * int(sr * 0.22)
    batch_mp3s = []
    for b_idx, batch in enumerate(batches):
        batch_mp3 = cache_dir / f"b_{b_idx:03d}.mp3"
        if batch_mp3.exists() and batch_mp3.stat().st_size > 1024:
            print(f"[Cloud Studio] Audio batch {b_idx+1}/{len(batches)} RESUMED from compact MP3 cache ({batch_mp3.stat().st_size // 1024} KB) — 0 TTS calls!", flush=True)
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
            print(f"[Cloud Studio] Audio batch {b_idx+1}/{len(batches)} rendered & cached ({batch_mp3.stat().st_size // 1024} KB).", flush=True)
            time.sleep(2.5)
        batch_mp3s.append(batch_mp3)

    # STAGE 6: Stitch Compact MP3 Batches & Master Clean Broadcast MP3 via ffmpeg (-16 LUFS, zero muffled EQ)
    out_dir = Path("cloud_podcasts")
    out_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = out_dir / f"{unit_key}.mp3"
    script_path = out_dir / f"{unit_key}.json"
    concat_list = cache_dir / "concat_list.txt"
    concat_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in batch_mp3s), encoding="utf-8")

    cmd = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-af", "highpass=f=65,loudnorm=I=-16:TP=-1.5:LRA=11",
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
    print(f"[Cloud Studio v18] SUCCESS! Mastered {mp3_path} ({mp3_path.stat().st_size // 1024} KB, {duration_sec}s).", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--job-path", required=True)
    args = ap.parse_args()
    build_podcast(args.job_path)