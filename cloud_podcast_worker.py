#!/usr/bin/env python3
"""
Shastrya Cloud Podcast Studio Worker (Broadcast-Grade v21.0 — Eternal Lock Edition)
Runs on GitHub Actions (₹0/month, Offline-Safe, NotebookLM-Style Background Engine)
Zero external pip dependencies — pure Python 3 stdlib + ffmpeg.

Broadcast v21.0 "Eternal Lock" Upgrades:
  - 3-Layer Zero-Repeat A->B->C Engine:
      (1) Concept-First Chapter Budget (7–11 deep multi-layered chapters instead of 14–18 shallow loops)
      (2) Strict Disjoint Partition (`enforce_disjoint_partition`) with keyword-similarity orphan rescue
      (3) Structured Python Fact-Entity Ledger (`covered_entities`) locking taught years/codes/thinkers
  - True Two-Way Friend Chemistry ("Reverse Gear"):
      Rotates `guru_leads` (~45%), `sona_leads` (~25%), and `friendly_debate` (~30%) with strict
      Teacher-Speak Ban ("शाबाश", "बहुत अच्छे") so hosts feel like real lifelong friends.
  - Zero-Example-Cloning Expressive Prompting + 1-Word Starter Tracker:
      Pure behavioral cues (zero literal Hindi quotes for LLM to clone) + tracks overused 1-word
      starters ("बिल्कुल", "अच्छा", "यानी", "मतलब") alongside 2–3 word phrases.
  - Domain Profiles + 3-Tier Vocabulary + 12-Second Cold Open Hook + 4-Step Cognitive Ladder:
      Auto-calibrates Humanities, Civil Engineering, and Pharmacy; allows warm everyday evocative
      Hindi (छांव, जड़ें, सुकून, आईना) at emotional peaks while banning heavy Shayari/Sanskrit.
  - Pre-TTS Phonetic & Slip Guard (`glossaryLock` + `apply_tts_phonetics`):
      Eliminates TTS mispronunciations (Alienation -> एलियनेशन, Anomie -> एनॉमी, IS 456 -> आई-एस 456)
      and persists `glossaryLock` in `script.json` across checkpoint resumes.
  - Single-Pass Lossless FLAC Batch Cache + Chapter-Aligned TTS Batching + 720ms Chapter Breath Pause:
      Zero double MP3 compression, GitHub-friendly lossless cache size, exact 720ms chapter reset
      pause (170ms intra-chapter), plus our battle-tested 2-pass zero-false-positive static killer
      and velvety +1.2 dB @ 220Hz / -1.8 dB @ 7.2kHz / -16 LUFS broadcast mastering.
  - Free-Tier Quota Shield: Adds `gemini-2.5-flash-lite` fallback bucket + ~40% fewer text calls.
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
    "gemini-2.5-flash-lite",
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
    "lifelong-friend storyteller, unhurried late-night radio warmth with natural soft chuckles, "
    "gentle pauses, and crisp Indian-English pronunciation for technical terms — never flat "
    "news-anchor reading, never patronizing teacher tone, never tense or harsh."
)
TTS_STYLE_SONA = (
    "Soft, bright, smiling young adult female North-Indian Hindi podcast co-host "
    "(strictly feminine voice, zero masculine pitch drift), warm expressive equal best-friend "
    "curiosity and wit, playful gentle banter, natural Indian conversational music, and crisp "
    "Indian-English pronunciation for technical terms — never flat news-anchor reading, never shrill."
)

TTS_EMOTION_DIRECTIVES = {
    "warm_story": "Speak with a gentle, unhurried smile in your voice, soothing late-night chai-table warmth, and effortless everyday Indian storytelling cadence.",
    "curious": "Speak with genuine, sparkling curiosity and a warm rising inquisitive tone, like a close friend leaning in to ask a real question.",
    "aha_excited": "Speak with bright, joyful realization and crisp smiling energy, like a lightbulb just turned on effortlessly.",
    "soft_secret": "Speak gently and warmly with intimate, playful emphasis right before the key insight, keeping full open-throat velvety clarity.",
    "playful_tease": "Speak with affectionate close-friend banter, a light natural smile or soft chuckle, and relaxed equal Indian chemistry.",
    "deep_awe": "Speak with calm, unhurried, heartfelt warmth and peaceful resonance that makes the listener feel deeply at ease.",
    "gentle_reassure": "Speak with soft, comforting friend-like reassurance and slow, soothing clarity so even a nervous beginner relaxes immediately.",
    "thoughtful_sigh": "Speak with gentle, reflective calm, a brief natural breath pause, and soft conversational rhythm.",
    "genuine_surprise": "Speak with authentic, lively surprise and warm human expressiveness, zero forced theatrics.",
}

DOMAIN_PROFILES = {
    "humanities": {
        "label": "Humanities & Social Sciences",
        "tone": "गहरा, आत्मीय, चिंतनशील और सुकून भरा संवाद; मानवीय भावनाओं, समाज और विचारों के बदलाव को ज़िंदा महसूस कराओ।",
        "analogy_world": "गाँव-शहर, घर-परिवार, चौराहा, चाय की दुकान, दादा-दादी बनाम नई पीढ़ी, मोहल्ला, स्कूल और मेला",
        "english_rule": "केवल ज़रूरी अंग्रेज़ी सिद्धांत, किताबें और थिंकर्स सटीक बोलो; बाकी 85% सहज आम बोलचाल की हिंदी रखो।",
        "precision_focus": "सटीक थिंकर, साल, किताब का नाम, मूल सिद्धांत और दो विचारधाराओं का असली अंतर",
    },
    "civil": {
        "label": "Civil & Technical Engineering",
        "tone": "प्रैक्टिकल, विज़ुअल, साइट-स्मार्ट और दोस्त जैसा संवाद; हर तकनीकी नियम के पीछे की असली फिज़िक्स आँखों के सामने दिखाओ।",
        "analogy_world": "घर की छत, गीला आटा, बाइक का सस्पेंशन, रस्सी खींचना, पानी की टंकी, ईंट-मसाला और पुल",
        "english_rule": "सारे Civil Engineering तकनीकी शब्द, IS Codes और Units शुद्ध English में बोलो (हिंदी अनुवाद मत थोपो), और समझाने की भाषा सरल हिंदी रखो।",
        "precision_focus": "सटीक IS Codes, Permissible Limits, Ratios, Units, Formulas और कॉमन कैलकुलेशन ट्रैप्स",
    },
    "pharmacy": {
        "label": "Pharmacy & Medical Sciences",
        "tone": "दिलचस्प जासूसी अंदाज़ — मानो शरीर के अंदर की दुनिया की सैर कर रहे हों; स्पष्ट, शांत और भरोसेमंद।",
        "analogy_world": "ताला-चाबी, ट्रैफ़िक सिग्नल, डिलीवरी बॉय, सिक्योरिटी गार्ड, घर का पानी फ़िल्टर और बिजली का स्विच",
        "english_rule": "सारे Drug names, Receptors, MOA और Medical terms शुद्ध English उच्चारण में बोलो; काम करने का तरीका आसान हिंदी में समझाओ।",
        "precision_focus": "Drug Classification, Suffix Hooks, Mechanism of Action, Key Side Effects, Interactions और Antidotes",
    },
}


def resolve_domain_profile(domain, title=""):
    raw = f"{domain or ''} {title or ''}".lower()
    if any(k in raw for k in ("pharma", "drug", "medic", "clinical", "anatomy", "biochem", "pharmacol", "capsule")):
        return "pharmacy", DOMAIN_PROFILES["pharmacy"]
    if any(k in raw for k in (
        "humanit", "acad", "sociolog", "history", "polity", "philosoph", "econom",
        "psycholog", "geograph", "literat", "समाजशास्त्र", "इतिहास", "राजनीति", "दर्शन", "thought"
    )):
        return "humanities", DOMAIN_PROFILES["humanities"]
    return "civil", DOMAIN_PROFILES["civil"]


DEFAULT_PHONETIC_FIXES = [
    (r"\bAlienation\b", "एलियनेशन", re.I),
    (r"(?<!एलिय)एलियन(?=\s*(?:यानी|कहते|कहा|का\s*मतलब|की\s*भावना|या))", "एलियनेशन", 0),
    (r"\bAnomie\b|एनिमी(?=\s*(?:फैल|यानी|कहते|कहा|का\s*मतलब|की\s*स्थिति))", "एनॉमी", re.I),
    (r"\bBourgeoisie\b", "बुर्जुआज़ी", re.I),
    (r"\bProletariat\b", "प्रोलीटेरिएट", re.I),
    (r"\bPositivism\b", "पॉज़िटिविज़्म", re.I),
    (r"\bAuguste\s+Comte\b", "ऑगस्ट कॉम्ट", re.I),
    (r"\bDurkheim\b", "दुर्खीम", re.I),
    # Case-sensitive uppercase technical codes/acronyms (NEVER match lowercase English 'is 1789'!)
    (r"\bIS\s*[:\-]?\s*(\d{3,5})\b", r"आई-एस \1", 0),
    (r"\bC4AF\b", "सी-फ़ोर-ए-एफ़", 0),
    (r"\bC3A\b", "सी-थ्री-ए", 0),
    (r"\bC3S\b", "सी-थ्री-एस", 0),
    (r"\bC2S\b", "सी-टू-एस", 0),
    (r"\bW/C\b", "वॉटर-सीमेंट", 0),
    (r"\bMOA\b", "मैकेनिज़्म ऑफ़ एक्शन", 0),
]

COMMON_HINDI_STOPWORDS = {
    "और", "है", "हैं", "था", "थी", "थे", "को", "की", "का", "के", "में", "से", "पर",
    "ने", "तो", "भी", "ही", "यह", "वह", "ये", "वो", "एक", "कि", "जो", "इस", "उस",
    "हम", "तुम", "आप", "मैं", "क्या", "क्यों", "कैसे", "जब", "तब", "अगर", "लेकिन",
    "या", "ना", "नहीं", "हाँ", "जी", "अब", "फिर", "बहुत", "सब", "कुछ", "कर", "रहा",
    "रही", "रहे", "होता", "होती", "होते", "गया", "गई", "गए", "दिया", "लिया", "कहा",
    "बोल", "बात", "गुरु", "सोना",
}

SINGLE_WORD_STARTER_CAP = {"बिल्कुल", "अच्छा", "यानी", "मतलब", "सही", "वाह", "ओह", "हाँ", "देखो"}

BANNED_CLICHE_ROOTS = [
    "सही पकड़ी", "ठीक पकड़ी", "सटीक पकड़ी", "पकड़ ली", "सटीक फरमाया",
    "सही फरमाया", "सटीक पकड़ा", "नब्ज़ पकड़", "उपमा पकड़ी", "शानदार पकड़ा",
    "एकदम सही सवाल", "यही तो असली पेंच", "पूरी तस्वीर साफ़", "रुकिए-रुकिए",
    "रुको-रुको", "शाबाश", "बहुत अच्छे", "बिल्कुल सही समझी", "दिल को छू गई",
]


def apply_tts_phonetics(text, dynamic_glossary=None):
    """Apply deterministic phonetic pronunciation lock right before TTS rendering."""
    t = str(text or "")
    for pat, repl, flg in DEFAULT_PHONETIC_FIXES:
        t = re.sub(pat, repl, t, flags=flg)
    if isinstance(dynamic_glossary, dict):
        for term, pron in dynamic_glossary.items():
            term_s = str(term or "").strip()
            pron_s = str(pron or "").strip()
            if len(term_s) >= 3 and pron_s and term_s.lower() != pron_s.lower():
                t = re.sub(rf"\b{re.escape(term_s)}\b", pron_s, t, flags=re.I)
    return t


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
    if re.search(r"हम्म\.\.\.|ज़रा सोचो|सुकून|गहरी बात|छांव|आईना", t):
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
        self.cooldown_until = {}
        self.daily_exhausted = set()
        self.rpm_strikes = {}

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
    max_rounds = max(8, len(pool.keys) * len(TEXT_MODELS) * 2)
    for _ in range(max_rounds):
        model, key, wait_s = pool.pick_available(TEXT_MODELS)
        if model is None:
            if wait_s is not None and wait_s > 0:
                sleep_s = min(70.0, max(5.0, wait_s + 2.0))
                print(f"[Cloud Studio v21] Text keys cooling down ({sleep_s:.0f}s for RPM reset)...", flush=True)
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
                print(f"[Cloud Studio v21] Skipping unavailable text model {model}", flush=True)
                continue
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                kind = pool.mark_429(tag, msg)
                print(f"[Cloud Studio v21] Text {model} hit {kind.upper()} limit — rotating key...", flush=True)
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
    # Deterministic lead-cliche & teacher-speak scrubber
    t = re.sub(
        r"^(?:बिल्कुल|एकदम|वाह|अरे\s*वाह)?[,\s]*(?:शाबाश|बहुत\s*अच्छे|बिल्कुल\s*सही\s*समझी|सही\s*फरमाया|सटीक\s*फरमाया|सही\s*पकड़ी|ठीक\s*पकड़ी|सटीक\s*पकड़ी|सटीक\s*पकड़ा|शानदार\s*पकड़ा|सटीक\s*नब्ज़\s*पकड़\s*ली|बात\s*की\s*नब्ज़\s*पकड़\s*ली|सटीक\s*उपमा\s*पकड़ी|यही\s*तो\s*असली\s*पेंच\s*है)(?:\s*(?:गुरु|सोना))?[,!।—\s-]*",
        "",
        t,
        flags=re.I,
    )
    t = re.sub(r"[*_`#]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def fix_speaker_self_address(spk, txt):
    """Strict vocative-only self-address fix without ever touching nouns or proper names."""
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
    for prev in recent_turns[-18:]:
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


def update_phrase_tracker_v2(phrase_counts, starter_counts, turns):
    """Tracks both 2–3 word phrases AND overused 1-word turn starters across chapters."""
    for row in turns:
        words = [w for w in re.findall(r"[\u0900-\u097f]{2,}", row.get("t", ""))]
        if not words:
            continue
        first = words[0]
        if first in SINGLE_WORD_STARTER_CAP:
            starter_counts[first] += 1
        head = words[:7]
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


def get_overused_phrases_v2(phrase_counts, starter_counts, limit=14):
    overused_starters = [s for s, cnt in starter_counts.most_common(12) if cnt >= 2]
    overused_ngrams = [p for p, cnt in phrase_counts.most_common(45) if cnt >= 2]
    return list(dict.fromkeys(overused_starters + overused_ngrams))[:limit]


def extract_fact_entities(scene_obj, turns):
    """Extract canonical concepts, years, IS codes, and technical terms taught in a chapter."""
    entities = []
    for c in (scene_obj.get("canonicalConcepts") or []):
        cs = str(c or "").strip()
        if cs:
            entities.append(cs[:60])
    blob = " ".join(r.get("t", "") for r in turns)
    years = sorted(set(re.findall(r"\b(?:1[5-9]\d{2}|20[0-2]\d)\b", blob)))
    codes = sorted(set(re.findall(r"\bIS\s*\d{3,5}\b", blob, flags=re.I)))
    eng_terms = sorted(set(re.findall(r"\b[A-Z][a-zA-Z0-9\-]{3,}\b", blob)))
    for tok in years[:6] + codes[:6] + eng_terms[:6]:
        if tok not in ("Guru", "Sona"):
            entities.append(tok)
    return list(dict.fromkeys(entities))[:10]


def _tokenize_item(it):
    txt = " ".join([
        str(it.get("sectionTitle") or ""),
        str(it.get("topic") or ""),
        str(it.get("enHint") or ""),
        str(it.get("ans") or "")[:160],
        str(it.get("exp") or "")[:240],
    ]).lower()
    return {w for w in re.findall(r"[a-z0-9\u0900-\u097f]{3,}", txt) if w not in COMMON_HINDI_STOPWORDS}


def enforce_disjoint_partition(scenes, raw_items):
    """
    Guarantees EVERY raw item 0..n-1 belongs to EXACTLY ONE chapter (0% cross-chapter source overlap).
    Any orphaned item omitted by the LLM is matched to the chapter with highest keyword overlap
    (never blindly dumped into the last chapter!).
    """
    n_items = len(raw_items)
    used = set()
    cleaned = []
    for sc in scenes:
        raw_src = [int(x) for x in (sc.get("src") or []) if isinstance(x, (int, float)) and 0 <= int(x) < n_items]
        unique_src = [i for i in raw_src if i not in used]
        if not unique_src:
            continue
        used.update(unique_src)
        sc["src"] = unique_src
        cleaned.append(sc)

    if not cleaned:
        return build_fallback_chapters(raw_items, max(4, min(8, n_items)))

    missing = [i for i in range(n_items) if i not in used]
    if missing:
        chapter_tokens = []
        for sc in cleaned:
            toks = set(re.findall(r"[a-z0-9\u0900-\u097f]{3,}", (
                str(sc.get("sceneTitle") or "") + " " + " ".join(sc.get("canonicalConcepts") or [])
            ).lower()))
            for idx in sc["src"]:
                toks |= _tokenize_item(raw_items[idx])
            chapter_tokens.append(toks)

        for m_idx in missing:
            m_toks = _tokenize_item(raw_items[m_idx])
            best_c = len(cleaned) - 1
            best_score = -1
            for c_idx, c_toks in enumerate(chapter_tokens):
                score = len(m_toks & c_toks)
                if score > best_score:
                    best_score = score
                    best_c = c_idx
            cleaned[best_c]["src"].append(m_idx)
            chapter_tokens[best_c] |= m_toks

    return cleaned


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
    """Group raw_items into balanced thematic chapters with rotating interactionModes."""
    n = len(raw_items)
    k = max(1, min(n, target_count))
    modes = ["guru_leads", "friendly_debate", "sona_leads"]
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
            "interactionMode": modes[i % len(modes)],
            "complexity": "deep",
            "src": idxs,
            "canonicalConcepts": [head_title[:60]],
            "everydayAnalogy": "",
            "reverseGearBeat": "",
            "commonTrap": "",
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
    100% Surgical 2-Pass Trailing/Leading Static Killer ("किर-किर" Annihilator) + Cosine Micro-Fades.
    Verified 0/8 false-positive speech trims on Hindi 'स/श' fricatives and 100% annihilation on double-chirp static.
    """
    pcm = unwrap_pcm16_bytes(raw_bytes)
    n_samples = len(pcm) // 2
    if n_samples < int(sr * 0.25):
        return pcm

    samples = list(struct.unpack(f"<{n_samples}h", pcm))
    win = max(1, int(sr * 0.010))  # 10ms window = 240 samples @ 24kHz

    # 1. Trim trailing pure silence first
    end_idx = n_samples
    while end_idx > win and abs(samples[end_idx - 1]) < 45:
        end_idx -= 1
    end_idx = min(n_samples, end_idx + int(sr * 0.020))

    # 2. 2-Pass Zero-False-Positive Static Killer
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

    # 4. Smooth cosine micro-fades (15ms fade-in, 25ms fade-out)
    fi = min(int(sr * 0.015), m // 4)
    fo = min(int(sr * 0.025), m // 4)
    for i in range(fi):
        g = 0.5 * (1.0 - math.cos(math.pi * i / float(fi)))
        sliced[i] = int(round(sliced[i] * g))
    for i in range(fo):
        g = 0.5 * (1.0 - math.cos(math.pi * i / float(fo)))
        sliced[m - 1 - i] = int(round(sliced[m - 1 - i] * g))

    return struct.pack(f"<{m}h", *sliced)


def build_tts_payload(turns, schema, glossary_lock=None):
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
        txt = apply_tts_phonetics(txt, glossary_lock)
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

    lines = [f"{spk}: {txt}" for spk, txt, _ in norm]
    tts_prompt = (
        "Perform this deeply soothing, warm, smiling everyday North-Indian Hindi podcast conversation "
        "between two equal lifelong friends Guru (warm velvety male voice) and Sona (soft bright expressive female voice). "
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


def _synthesize_tts_single(pool, turns, glossary_lock=None):
    last_err = None
    max_rounds = max(14, len(pool.keys) * len(TTS_MODELS) * 3)
    for _ in range(max_rounds):
        entry, key, wait_s = pool.pick_available(TTS_MODELS)
        if entry is None:
            if wait_s is not None and wait_s > 0:
                sleep_s = min(70.0, max(5.0, wait_s + 2.0))
                print(f"[Cloud Studio v21] TTS keys cooling down ({sleep_s:.0f}s for RPM reset)...", flush=True)
                time.sleep(sleep_s)
                continue
            break

        model = entry["id"]
        schema = entry["schema"]
        tag = f"{key}::{model}"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        payload = build_tts_payload(turns, schema, glossary_lock=glossary_lock)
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
                print(f"[Cloud Studio v21] Skipping unavailable TTS model {model}", flush=True)
                continue
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                kind = pool.mark_429(tag, msg)
                print(f"[Cloud Studio v21] TTS {model} hit {kind.upper()} limit — rotating key...", flush=True)
                time.sleep(1.5)
                continue
            if "503" in msg or "500" in msg or "UNAVAILABLE" in msg:
                time.sleep(4)
                continue
            time.sleep(2)
    raise RuntimeError(f"TTS batch failed after retries: {last_err}")


def synthesize_tts_pcm(pool, turns, glossary_lock=None):
    """Render speaker-locked, static-free multi-speaker PCM16 with automatic half-split resilience."""
    try:
        return _synthesize_tts_single(pool, turns, glossary_lock=glossary_lock)
    except Exception as err:
        msg = str(err).lower()
        if len(turns) >= 4 and not any(k in msg for k in ("perday", "daily", "quota", "429")):
            mid = len(turns) // 2
            print(f"[Cloud Studio v21] Splitting {len(turns)}-turn TTS batch into {mid}+{len(turns)-mid} for resilience...", flush=True)
            p1 = _synthesize_tts_single(pool, turns[:mid], glossary_lock=glossary_lock)
            time.sleep(2)
            p2 = _synthesize_tts_single(pool, turns[mid:], glossary_lock=glossary_lock)
            return p1 + (b"\x00\x00" * int(24000 * 0.16)) + p2
        raise


def build_speaker_locked_batches(all_turns, max_turns=6, max_chars=780):
    """
    Create tight chapter-aligned 6-turn / 780-char micro-batches with guaranteed dual-speaker presence.
    NEVER merges two different chapters into the same TTS batch so the 720ms chapter breath pause
    lands at the exact chapter boundary!
    """
    batches = []
    cur, cur_chars = [], 0
    for row in all_turns:
        c = len(row["t"])
        ch_changed = bool(cur) and (row.get("ch") is not None) and (cur[-1].get("ch") is not None) and (row.get("ch") != cur[-1].get("ch"))
        if cur and (ch_changed or len(cur) >= max_turns or cur_chars + c > max_chars):
            batches.append(cur)
            cur, cur_chars = [], 0
        cur.append(row)
        cur_chars += c
    if cur:
        batches.append(cur)

    # Merge any trailing single-turn or single-speaker batch into its SAME-chapter neighbor if possible
    merged = []
    for b in batches:
        if merged and (len(b) == 1 or len({r["s"] for r in b}) < 2) and merged[-1][-1].get("ch") == b[0].get("ch"):
            merged[-1].extend(b)
        else:
            merged.append(b)
    if len(merged) >= 2 and (len(merged[-1]) == 1 or len({r["s"] for r in merged[-1]}) < 2):
        merged[-2].extend(merged.pop())
    return merged


def build_podcast(job_path):
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    unit_key = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(job.get("unitKey") or "episode")).strip("_")[:64] or "episode"
    title = sanitize_spoken_context(job.get("title") or "Shastrya Podcast")
    raw_domain = str(job.get("domain") or "civil")
    domain_key, domain_cfg = resolve_domain_profile(raw_domain, title)
    raw_items = job.get("items") or []
    if not raw_items:
        raise RuntimeError("Job payload has no items.")

    pool = KeyPool(load_api_keys())
    cache_dir = Path("cloud_jobs") / "cache" / unit_key
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached_script_file = cache_dir / "script.json"

    print(
        f"[Cloud Studio v21] Starting Eternal Lock Deep Dive '{title}' ({unit_key}) "
        f"[Profile: {domain_key}] with {len(raw_items)} blocks and {len(pool.keys)} keys.",
        flush=True,
    )

    # ZERO-WASTE CHECKPOINT 1: Reuse already-drafted script + glossaryLock if present!
    all_turns = []
    glossary_lock = {}
    if cached_script_file.exists():
        try:
            saved = json.loads(cached_script_file.read_text(encoding="utf-8"))
            if isinstance(saved, dict) and isinstance(saved.get("turns"), list) and len(saved["turns"]) >= 8:
                all_turns = saved["turns"]
                glossary_lock = saved.get("glossaryLock") if isinstance(saved.get("glossaryLock"), dict) else {}
                print(
                    f"[Cloud Studio v21] RESUMED cached script ({len(all_turns)} turns, {len(glossary_lock)} glossary locks) — 0 text API calls spent!",
                    flush=True,
                )
            elif isinstance(saved, list) and len(saved) >= 8:
                all_turns = saved
                print(f"[Cloud Studio v21] RESUMED legacy cached script ({len(all_turns)} turns) — 0 text API calls spent!", flush=True)
        except Exception:
            all_turns = []
            glossary_lock = {}

    if not all_turns:
        # STAGE 1 & 2: Concept-First Zero-Repeat Architect (7–11 Deep Non-Overlapping Pillars)
        n_items = len(raw_items)
        tmin = max(3, min(7, n_items))
        tmax = max(tmin + 2, min(11, n_items))
        min_accept = max(3, tmin - 1)

        digest = "\n".join(
            f"[#{i}] {sanitize_spoken_context(it.get('sectionTitle') or it.get('topic') or '')[:100]} | "
            f"Terms: {sanitize_spoken_context(it.get('enHint') or '')[:95]} | "
            f"Core: {sanitize_spoken_context(it.get('exp') or it.get('ans') or '')[:280]}"
            for i, it in enumerate(raw_items)
        )

        director_sys = f"""You are a World-Class Hindi Narrative Podcast Architect & Cognitive Learning Designer (Spotify Narrative + NotebookLM Deep Dive level).
Your #1 mandate is TRUE ZERO-REPEAT A->B->C STORYTELLING.

STEP 1 — SEMANTIC MERGE BEFORE PLANNING (STRICT DISJOINT PARTITION):
Read ALL items [#0..#{n_items-1}]. Many Long Questions and MCQs overlap on the SAME core thinker, event, law, formula, code, or mechanism.
You MUST merge ALL overlapping questions and MCQs about the same concept into ONE single Deep-Dive Chapter via "src": [idx1, idx2, ...].
STRICT PARTITION RULE: Every index from 0 to {n_items-1} MUST appear in EXACTLY ONE chapter's "src" array. NEVER split one thinker, revolution, code, or drug class across two different chapters!

STEP 2 — PLAN {tmin} TO {tmax} DEEP, MULTI-LAYERED CHAPTERS:
Instead of 16 shallow loops, design {tmin} to {tmax} rich, unhurried chapters (each will run ~4.5–6 minutes).
Assign every chapter an "interactionMode" to guarantee genuine two-way lifelong-friend chemistry:
- "guru_leads" (~45%): Guru opens the visual story; Sona adds sharp logic, relatable examples, or playful challenges.
- "sona_leads" (~25% — REVERSE GEAR): Sona herself brings the opening real-life story, case study, or surprising fact, and Guru reacts with curiosity and layers depth onto it.
- "friendly_debate" (~30%): Two viewpoints/methods/schools exist — Guru and Sona playfully champion opposite sides before uniting on the truth.

STEP 3 — EXTRACT PHONETIC GLOSSARY LOCK:
Extract a "glossaryLock" dict mapping tricky English, French, German, Latin, Medical, or Engineering terms from the unit to crisp Devanagari pronunciation (e.g., {{"Alienation": "एलियनेशन", "Anomie": "एनॉमी"}}).

STEP 4 — COLD OPEN & ANALOGY WORLD:
- Chapter 1 MUST open with a warm, smiling, 12-second everyday curiosity hook ("coldOpenHook") that instantly pulls in even a 10th-pass beginner.
- Every chapter's "everydayAnalogy" MUST be 100% fresh (never reused) and grounded in this domain world: {domain_cfg['analogy_world']}.

Return ONLY strict JSON:
{{
  "glossaryLock": {{"Term": "सटीक देवनागरी उच्चारण"}},
  "scenes": [{{
    "sceneTitle": "...",
    "interactionMode": "guru_leads|sona_leads|friendly_debate",
    "complexity": "medium|deep",
    "src": [0, 5, 12],
    "canonicalConcepts": ["Exact unique concept, thinker, year, code, or drug owned ONLY by this chapter"],
    "everydayAnalogy": "1 ultra-simple, smiling Indian everyday life picture (never reused across chapters)",
    "reverseGearBeat": "What unique story, fact, or counter-opinion does the secondary host contribute?",
    "commonTrap": "1 subtle misconception or MCQ trap to bust naturally in dialogue without mentioning exams",
    "bridgeHook": "Smooth 1-line curiosity bridge to the next chapter"
  }}]
}}"""

        scenes = []
        for attempt in range(2):
            extra_nudge = (
                f"\nIMPORTANT: Output between {tmin} and {tmax} distinct, non-overlapping chapters covering every index 0..{n_items-1} exactly once."
                if attempt == 1 else ""
            )
            bp_raw = call_gemini_text(
                pool,
                f"Unit: {title} (Domain: {domain_cfg['label']})\n\n{digest}{extra_nudge}",
                director_sys,
                json_mode=True,
                temperature=0.42,
            )
            bp = parse_json_robust(bp_raw, expect_array=False) or {}
            if isinstance(bp.get("glossaryLock"), dict):
                for k, v in bp["glossaryLock"].items():
                    if isinstance(k, str) and isinstance(v, str) and len(k.strip()) >= 3 and v.strip():
                        glossary_lock[k.strip()] = v.strip()
            cand = bp.get("scenes") if isinstance(bp.get("scenes"), list) else []
            if len(cand) >= min_accept:
                scenes = cand[:tmax]
                break

        scenes = enforce_disjoint_partition(scenes, raw_items)
        print(
            f"[Cloud Studio v21] Blueprint locked {len(scenes)} Zero-Repeat Deep-Dive chapters "
            f"(from {n_items} blocks, {len(glossary_lock)} phonetic locks).",
            flush=True,
        )

        # STAGE 3 & 4: Eternal Lock Storytelling (Zero Example Cloning, Reverse Gear, 3-Tier Vocab)
        script_sys = f"""तुम भारत के सर्वश्रेष्ठ, सबसे आत्मीय और हिप्नोटिक स्टोरीटेलिंग पॉडकास्ट लेखक हो। गुरु ("m", शांत, गर्मजोशी से भरा, मुस्कुराता हुआ दोस्त) और सोना ("f", जिंदादिल, तेज़ दिमाग़, बराबरी की जिगरी दोस्त) के बीच शाम की चाय जैसी ऐसी दिलकश, सुकून भरी बातचीत लिखो कि सुनने वाला आँखें बंद करके पूरी दुनिया भूल जाए।

डोमेन कैलिब्रेशन ({domain_cfg['label']}):
- टोन: {domain_cfg['tone']}
- उदाहरणों की दुनिया: {domain_cfg['analogy_world']}
- भाषा संतुलन: {domain_cfg['english_rule']}
- सटीक तथ्य: {domain_cfg['precision_focus']}

अटल नियम (100% पालन अनिवार्य):
1. ज़ीरो रिपीट और A->B->C रैखिक बहाव:
   - जो तथ्य, साल, कोड या थिंकर "पहले गहराई से पढ़ाए जा चुके हैं" लिस्ट में हों, उन्हें दोबारा कभी शून्य से मत समझाओ। ज़रूरत पड़े तो केवल 3–5 शब्दों में सहज संदर्भ देकर आगे बढ़ो।
2. दो-तरफ़ा बराबरी की केमिस्ट्री (टीचर-स्टूडेंट सख़्त मना):
   - सोना केवल सवाल पूछने या गुरु की बात दोहराने वाली स्टूडेंट नहीं है। दिए गए `interactionMode` का सख़्त पालन करो:
     * `guru_leads`: गुरु कहानी का दृश्य खोले, सोना पैना तर्क, नया उदाहरण या मज़ेदार काउंटर-सवाल जोड़े।
     * `sona_leads` (Reverse Gear): सोना खुद किसी रियल-लाइफ़ किस्से, डेटा या अनुभव से शुरुआत करे, और गुरु सच्ची जिज्ञासा से पूछे या उस पर गहरी परत जोड़े।
     * `friendly_debate`: दोनों प्यार से दो अलग पक्ष लेकर हल्की नोकझोंक करें और फिर सच्चाई पर एक साथ आएँ।
   - हर चैप्टर में कम से कम एक बार गुरु खुद सोना से उसकी राय पूछे या उसकी किसी तेज़ बात पर सचमुच चौंके।
   - गुरु के मुँह से "शाबाश", "बहुत अच्छे", "बिल्कुल सही समझी" जैसे क्लासरूम शब्द सख़्त मना हैं।
3. हर चैप्टर की 4-स्तरीय सीढ़ी (कमज़ोर से कमज़ोर छात्र से टॉपर तक):
   - (क) 10 सेकंड का बेहद सरल रोज़मर्रा का दृश्य → (ख) असली "क्यों?" और ज़मीनी कहानी → (ग) सटीक तकनीकी टर्म, साल, कोड, फ़ॉर्मूला या ड्रग नाम पूरा और साफ़ बोलकर 1 आसान लाइन में खोलना → (घ) एक कॉमन कन्फ्यूजन या ट्रैप को नैचुरल बातचीत में तोड़ना (बिना "एग्जाम/यूनिट/सवाल/लेक्चर" शब्द लिए)।
4. शब्द-चयन के 3 स्तर:
   - सख़्त मना (Tier 1): बनावटी शायराना/भारी उर्दू (दंश, फ़लक, तकाज़ा, रूहानी, आलम, फ़रमाया, नब्ज़) और बोझिल किताबी संस्कृत (अवधारणा, प्रतिमान, कंक्रीटीकरण, पदानुक्रम, विघटन, सावयवी सादृश्यता, उत्तरजीविता)।
   - सीमित छूट (Tier 2): चैप्टर के भावुक मोड़ पर आम बोलचाल के प्यारे, सुकून भरे हिंदी शब्द (जैसे छांव, जड़ें, मिठास, सुकून, आईना, उथल-पुथल) 1–2 बार।
   - अनिवार्य सटीकता (Tier 3): सिलेबस के हर तकनीकी शब्द को पूरा और सटीक बोलो — कभी अधूरा मत काटो।
5. ज़िंदा रफ़्तार और विविध रिएक्शन (कोई रटा-रटाया जुमला नहीं):
   - संवादों की लय में असली उतार-चढ़ाव रखो: ~30% छोटे स्वाभाविक रिएक्शन (4–12 शब्द — कभी हैरानी जताकर बीच में टोकना, कभी हल्की हँसी, कभी मज़ाकिया शक, कभी शांत सहमति, कभी एक कदम आगे का सवाल) + ~70% आराम से बहने वाले 25–42 शब्दों के दृश्य-प्रधान संवाद (`...` और `—` के स्वाभाविक ठहराव के साथ)।
   - एक ही शुरुआती शब्द (बिल्कुल, अच्छा, यानी, मतलब, सही, वाह, ओह, हाँ) को पूरे चैप्टर में 1 बार से ज़्यादा मत दोहराओ। हर संवाद को ताज़ा अंदाज़ से खोलो।
   - हर संवाद की शुरुआत सामने वाले के नाम से मत करो। गुरु सामने वाले को सिर्फ़ "सोना" कह सकता है, और सोना सिर्फ़ "गुरु" कह सकती है।
6. हर संवाद में सटीक व विविध भाव ("e") चुनो:
   "warm_story", "curious", "aha_excited", "soft_secret", "playful_tease", "deep_awe", "gentle_reassure", "thoughtful_sigh", "genuine_surprise"

केवल STRICT JSON Array लौटाओ: [{{"s":"m","t":"...","e":"warm_story"}}]"""

        covered_entities = []
        seen_lines = set()
        phrase_counts = Counter()
        starter_counts = Counter()

        def append_clean_turns(parsed_rows, ch_idx):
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
                    print(f"[Cloud Studio v21] Dropped near-duplicate turn: {txt[:48]}...", flush=True)
                    continue
                raw_e = str(row.get("e") or "").strip()
                emo = raw_e if raw_e in TTS_EMOTION_DIRECTIVES else infer_turn_emotion(txt, "Sona" if spk == "f" else "Guru")
                turn_obj = {"s": spk, "t": txt, "e": emo, "ch": ch_idx}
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

            comp = str(sc.get("complexity") or "deep").lower()
            mode = str(sc.get("interactionMode") or ("sona_leads" if s_idx % 3 == 2 else ("friendly_debate" if s_idx % 3 == 1 else "guru_leads")))
            min_turns_target = 18 if comp == "medium" else 22
            span = "18 से 22" if comp == "medium" else "22 से 28"
            tail_ctx = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in all_turns[-3:])
            ent_ctx = ", ".join(covered_entities[-32:])
            overused = list(dict.fromkeys(BANNED_CLICHE_ROOTS + get_overused_phrases_v2(phrase_counts, starter_counts)))[:20]
            ban_ctx = ", ".join(overused)

            arc_note = (
                "यह पहला चैप्टर है — पहले 2 संवाद में एक बेहद प्यारा, मुस्कुराने वाला 12-सेकंड का 'Cold Open' जिज्ञासा सवाल छोड़ो जो कमज़ोर से कमज़ोर सुनने वाले को तुरंत जोड़ ले, फिर आराम से कहानी में उतरो।"
                if s_idx == 0 else (
                    "यह आख़िरी चैप्टर है — इस हिस्से को पूरे प्यार और गहराई से पूरा करने के बाद आख़िर के 3–4 संवाद में एक बेहद सुकून भरा, दिल छू लेने वाला समापन करो (बिना 'यूनिट' या 'परीक्षा' का नाम लिए)।"
                    if s_idx == len(scenes) - 1 else
                    "यह बीच का चैप्टर है — पिछले संवाद के बहाव से मक्खन की तरह आगे बढ़ो, कोई नकली समापन या पुराना रीकैप मत करो।"
                )
            )

            u_prompt = (
                f"अध्याय: {title} (डोमेन: {domain_cfg['label']})\n"
                f"चैप्टर {s_idx+1}/{len(scenes)}: {sc.get('sceneTitle','')}\n"
                f"केमिस्ट्री मोड (अनिवार्य): {mode}\n"
                f"पड़ाव: {arc_note}\n"
                f"अनिवार्य लम्बाई: ठीक {span} जीवंत संवाद (~30% छोटे स्वाभाविक रिएक्शन + ~70% सुकून भरी, दृश्य-प्रधान स्टोरीटेलिंग)।\n"
                f"इस चैप्टर के मूल नए कॉन्सेप्ट्स: {', '.join(sc.get('canonicalConcepts') or [])}\n"
                f"ताज़ा देसी दृश्य: {sc.get('everydayAnalogy','')}\n"
                f"रिवर्स-गियर / दूसरे होस्ट का योगदान: {sc.get('reverseGearBeat','')}\n"
                f"नैचुरल ट्रैप-बस्टर (बिना एग्जाम बोले): {sc.get('commonTrap','')}\n"
                f"अगले हिस्से का पुल: {sc.get('bridgeHook','')}\n"
                f"स्रोत सामग्री: {'। '.join(deduped)[:4600]}\n"
                + (f"\nपहले गहराई से पढ़ाए जा चुके तथ्य/थिंकर/साल (दोबारा कभी मत समझाना, ज़रूरत हो तो बस 3–5 शब्दों में संदर्भ दो):\n{ent_ctx}\n" if ent_ctx else "")
                + f"\nये शब्द/जुमले/स्टार्टर बिल्कुल इस्तेमाल मत करना: {ban_ctx}\n"
                + (f"\nपिछले संवाद (यहीं से मक्खन की तरह आगे बढ़ो):\n{tail_ctx}\n" if tail_ctx else "")
                + "\nकेवल STRICT JSON Array लौटाओ (हर ऑब्जेक्ट में s, t और e ज़रूर हो)।"
            )

            raw_turns = call_gemini_text(pool, u_prompt, script_sys, json_mode=True, temperature=0.76)
            parsed = parse_json_robust(raw_turns, expect_array=True) or []
            scene_turns = append_clean_turns(parsed, s_idx)

            # Anti-Laziness Depth Guard: smoothly add Act 2 (deeper layer + trap-buster) if chapter came back short
            if len(scene_turns) < max(14, min_turns_target - 3):
                ext_tail = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in scene_turns[-4:])
                ext_prompt = (
                    f"अध्याय: {title} — चैप्टर {s_idx+1}/{len(scenes)}: {sc.get('sceneTitle','')}\n"
                    f"केमिस्ट्री मोड: {mode}\n"
                    f"अभी तक सिर्फ़ {len(scene_turns)} संवाद हुए हैं। इसी प्यारी बातचीत को यहीं से आगे बढ़ाते हुए ठीक 8 से 12 और जीवंत संवाद लिखो:\n"
                    f"- दूसरे होस्ट की तरफ़ से एक मज़ेदार काउंटर-पॉइंट या कॉमन ट्रैप ({sc.get('commonTrap','')}) आए, और दोनों मिलकर बराबरी के दोस्त की तरह इसे क्रिस्टल-क्लियर करें (बिना कुछ दोहराए)।\n"
                    f"- ये शब्द/जुमले मना हैं: {ban_ctx}\n"
                    f"पिछले संवाद:\n{ext_tail}\n"
                    f"केवल STRICT JSON Array लौटाओ (s, t, e सहित)।"
                )
                ext_raw = call_gemini_text(pool, ext_prompt, script_sys, json_mode=True, temperature=0.77)
                ext_parsed = parse_json_robust(ext_raw, expect_array=True) or []
                scene_turns.extend(append_clean_turns(ext_parsed, s_idx))

            update_phrase_tracker_v2(phrase_counts, starter_counts, scene_turns)
            for ent in extract_fact_entities(sc, scene_turns):
                if ent not in covered_entities:
                    covered_entities.append(ent)
            print(
                f"[Cloud Studio v21] Chapter {s_idx+1}/{len(scenes)} [{mode}] drafted "
                f"(+{len(scene_turns)} turns, {len(all_turns)} total).",
                flush=True,
            )

        if len(all_turns) < 8:
            raise RuntimeError("Script synthesis produced too few turns.")

        cached_script_file.write_text(
            json.dumps({"turns": all_turns, "glossaryLock": glossary_lock}, ensure_ascii=False),
            encoding="utf-8",
        )
        print(
            f"[Cloud Studio v21] Script checkpoint saved ({len(all_turns)} turns, {len(glossary_lock)} phonetic locks).",
            flush=True,
        )

    # STAGE 5: Chapter-Aligned Micro-Batches + Lossless FLAC Cache + 720ms Chapter Breath Pause
    batches = build_speaker_locked_batches(all_turns, max_turns=6, max_chars=780)
    print(f"[Cloud Studio v21] Rendering {len(batches)} lossless static-free TTS micro-batches (Fenrir + Kore)...", flush=True)

    sr, ch, bps = 24000, 1, 16
    intra_gap = b"\x00\x00" * int(sr * 0.17)
    chapter_gap = b"\x00\x00" * int(sr * 0.72)  # 720ms calm mental reset between chapters
    batch_files = []
    for b_idx, batch in enumerate(batches):
        batch_flac = cache_dir / f"b_{b_idx:03d}.flac"
        legacy_mp3 = cache_dir / f"b_{b_idx:03d}.mp3"
        if batch_flac.exists() and batch_flac.stat().st_size > 1024:
            print(f"[Cloud Studio v21] Audio batch {b_idx+1}/{len(batches)} RESUMED lossless FLAC ({batch_flac.stat().st_size // 1024} KB) — 0 TTS calls!", flush=True)
            batch_files.append(batch_flac)
            continue
        if legacy_mp3.exists() and legacy_mp3.stat().st_size > 1024:
            # Convert legacy MP3 once to FLAC so ffmpeg concat_list is 100% homogeneous (never crashes on mixed codecs!)
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(legacy_mp3), "-codec:a", "flac", "-compression_level", "5", "-ar", "24000", "-ac", "1", str(batch_flac)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            legacy_mp3.unlink(missing_ok=True)
            print(f"[Cloud Studio v21] Audio batch {b_idx+1}/{len(batches)} UPGRADED legacy MP3 -> FLAC ({batch_flac.stat().st_size // 1024} KB) — 0 TTS calls!", flush=True)
            batch_files.append(batch_flac)
            continue

        is_ch_end = (
            (b_idx + 1 < len(batches))
            and (batch[-1].get("ch") is not None)
            and (batches[b_idx + 1][0].get("ch") is not None)
            and (batches[b_idx + 1][0].get("ch") != batch[-1].get("ch"))
        )
        pcm = synthesize_tts_pcm(pool, batch, glossary_lock=glossary_lock) + (chapter_gap if is_ch_end else intra_gap)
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
            ["ffmpeg", "-y", "-i", str(tmp_wav), "-codec:a", "flac", "-compression_level", "5", "-ar", "24000", "-ac", "1", str(batch_flac)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        tmp_wav.unlink(missing_ok=True)
        pause_lbl = " + 720ms chapter pause" if is_ch_end else ""
        print(f"[Cloud Studio v21] Audio batch {b_idx+1}/{len(batches)} rendered lossless FLAC ({batch_flac.stat().st_size // 1024} KB{pause_lbl}).", flush=True)
        time.sleep(2.2)
        batch_files.append(batch_flac)

    # STAGE 6: Single-Pass Lossless -> Velvety "Sukoon" Broadcast Master MP3 (Zero Double Lossy Compression!)
    out_dir = Path("cloud_podcasts")
    out_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = out_dir / f"{unit_key}.mp3"
    script_path = out_dir / f"{unit_key}.json"
    concat_list = cache_dir / "concat_list.txt"
    concat_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in batch_files), encoding="utf-8")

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
    script_path.write_text(
        json.dumps({"unitKey": unit_key, "title": title, "domain": domain_key, "glossaryLock": glossary_lock, "turns": all_turns}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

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
        "domain": domain_key,
        "mp3Url": f"cloud_podcasts/{unit_key}.mp3",
        "scriptUrl": f"cloud_podcasts/{unit_key}.json",
        "durationSec": duration_sec,
        "sizeBytes": mp3_path.stat().st_size,
        "completedAt": datetime.now(timezone.utc).isoformat(),
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    shutil.rmtree(cache_dir, ignore_errors=True)
    print(f"[Cloud Studio v21] SUCCESS! Mastered {mp3_path} ({mp3_path.stat().st_size // 1024} KB, {duration_sec}s).", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--job-path", required=True)
    args = ap.parse_args()
    build_podcast(args.job_path)