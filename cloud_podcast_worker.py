#!/usr/bin/env python3
"""
Shastrya Cloud Podcast Studio Worker (Broadcast-Grade v17)
Runs on GitHub Actions (₹0/month, Offline-Safe, NotebookLM-Style Background Engine)
Zero external pip dependencies — pure Python 3 stdlib + ffmpeg.

Pipeline:
  1. Source Impurity Stripper (removes classroom/exam/column/table/lecture clutter)
  2. Story Blueprint (Intro/Conclusion consolidation + Adaptive Depth + A->B->C)
  3. Studio Dialogue (Value-Neutral Broadcast + Zero Fake Fiction + Hunkari + Exact Exam Terms)
  4. Kohinoor Flow & Purity Audit (Cross-unit Memory Ledger + Varied Emotions)
  5. 3x Mega-Batch Multi-Speaker TTS (Auto Key Rotation + Pro TTS Fallback)
  6. Broadcast Mastering via ffmpeg (-16 LUFS loudnorm, 96kbps studio MP3) + Manifest Update
"""

import argparse
import base64
import json
import os
import re
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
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

TTS_EMOTION_DIRECTIVES = {
    "warm_story": "Deliver with intimate unhurried fireside storytelling, a warm smile audible in the voice, natural breathing pauses, and effortless human cadence.",
    "curious": "Deliver with genuine leaning-in curiosity, gentle rising inquisitive intonation, and authentic wonder.",
    "aha_excited": "Deliver with a sudden delighted lightbulb realization, bright smiling energy, and crisp lively rhythm.",
    "soft_secret": "Lower voice slightly with conspiratorial intimacy, pausing naturally just before the key reveal.",
    "playful_tease": "Deliver with lighthearted close-friend banter and relaxed natural Indian chemistry.",
    "deep_awe": "Slow the pace slightly with heartfelt, deeply moved, goosebump-worthy emotional weight.",
    "gentle_reassure": "Deliver with warm empathetic reassurance, comforting close-friend calm, and zero rush.",
    "thoughtful_sigh": "Deliver with a quiet, reflective, slightly poignant or sobering human tone, taking a gentle natural breath.",
    "genuine_surprise": "Deliver with crisp, authentic, unscripted surprise and wide-eyed fascination, zero exaggerated theatrics.",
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
        self.exhausted_tts = set()

    def next_key(self):
        k = self.keys[self.idx % len(self.keys)]
        self.idx += 1
        return k


def http_post_json(url, payload, timeout=120):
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
            body = e.read().decode("utf-8", errors="ignore")[:400]
        except Exception:
            pass
        raise RuntimeError(f"HTTP {e.code}: {body}") from e


def call_gemini_text(pool, user_text, sys_prompt, json_mode=False, temperature=0.65, max_tokens=16384):
    last_err = None
    for model in TEXT_MODELS:
        if model in DEAD_MODELS:
            continue
        for attempt in range(max(2, len(pool.keys))):
            key = pool.next_key()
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
                res = http_post_json(url, payload, timeout=140)
                cands = res.get("candidates") or []
                if cands:
                    parts = (cands[0].get("content") or {}).get("parts") or []
                    txt = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                    if txt:
                        return txt
            except Exception as err:
                last_err = err
                msg = str(err)
                if "404" in msg or "NOT_FOUND" in msg:
                    DEAD_MODELS.add(model)
                    print(f"[Cloud Studio] Skipping unavailable model {model}")
                    break
                if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "503" in msg:
                    time.sleep(min(15, 2 + attempt * 2))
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
    t = re.sub(r"<(?!/?(?:laugh|chuckle|gasp|sigh|short pause|breath)>)[^>]*>", " ", t, flags=re.I)
    t = re.sub(r"\[(?:PERFORM|LIVE_DOUBT|GURU|SONA|M|F|INTERNAL|STAGE|SFX|PAUSE|LAUGH)[^\]]*\]\s*:?", "", t, flags=re.I)
    t = re.sub(r"\([^)]*(?:हँसते|मुस्कुराते|रुककर|धीमे|पॉज़|pause|laugh|smile|chuckle|tone)[^)]*\)", "", t, flags=re.I)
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


def synthesize_tts_pcm(pool, turns):
    """Render up to 3 mega-batched segments (<=12 turns, <=1450 chars) into 24kHz PCM16 bytes."""
    lines = []
    for row in turns:
        spk = "Sona" if row.get("s") == "f" else "Guru"
        emo = TTS_EMOTION_DIRECTIVES.get(row.get("e", ""), "")
        txt = row.get("t", "").strip()
        if not txt:
            continue
        if emo:
            lines.append(f"{spk} ({emo}): {txt}")
        else:
            lines.append(f"{spk}: {txt}")
    script_body = "\n".join(lines)
    tts_prompt = (
        "Perform this natural Hindi conversational podcast between Guru (warm male storyteller, voice Puck/Orus) "
        "and Sona (expressive female co-host, voice Aoede/Kore). Speak purely the dialogue lines with authentic "
        "Indian conversational rhythm, natural breaths, and heartfelt warmth:\n\n" + script_body
    )

    last_err = None
    for model in TTS_MODELS:
        if model in DEAD_MODELS:
            continue
        for _ in range(len(pool.keys)):
            key = pool.next_key()
            tag = f"{key}::{model}"
            if tag in pool.exhausted_tts:
                continue
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
            payload = {
                "contents": [{"role": "user", "parts": [{"text": tts_prompt}]}],
                "generationConfig": {
                    "responseModalities": ["AUDIO"],
                    "speechConfig": {
                        "multiSpeakerVoiceConfig": {
                            "speakerVoiceConfigs": [
                                {"speaker": "Guru", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Orus"}}},
                                {"speaker": "Sona", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Aoede"}}},
                            ]
                        }
                    },
                },
            }
            try:
                res = http_post_json(url, payload, timeout=150)
                cands = res.get("candidates") or []
                for c in cands:
                    for p in (c.get("content") or {}).get("parts") or []:
                        inline = p.get("inlineData") or {}
                        b64 = inline.get("data")
                        if b64:
                            return base64.b64decode(b64)
            except Exception as err:
                last_err = err
                msg = str(err)
                if "404" in msg or "NOT_FOUND" in msg:
                    DEAD_MODELS.add(model)
                    print(f"[Cloud Studio] Skipping unavailable TTS model {model}")
                    break
                if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                    pool.exhausted_tts.add(tag)
                    time.sleep(2)
                    continue
                time.sleep(2)
    raise RuntimeError(f"All TTS keys/models exhausted: {last_err}")


def build_podcast(job_path):
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    unit_key = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(job.get("unitKey") or "episode")).strip("_")[:64] or "episode"
    title = sanitize_spoken_context(job.get("title") or "Shastrya Podcast")
    domain = str(job.get("domain") or "civil")
    raw_items = job.get("items") or []
    if not raw_items:
        raise RuntimeError("Job payload has no items.")

    pool = KeyPool(load_api_keys())
    print(f"[Cloud Studio] Starting '{title}' ({unit_key}) with {len(raw_items)} blocks and {len(pool.keys)} keys.")

    # STAGE 1 & 2: Story Blueprint (Intro/Conclusion Consolidation + A->B->C)
    tmin = max(min(len(raw_items), 3), min(len(raw_items), round(len(raw_items) * 0.45)))
    tmax = max(tmin + 2, min(len(raw_items), round(len(raw_items) * 0.85)))
    digest = "\n".join(
        f"[#{i}] {sanitize_spoken_context(it.get('sectionTitle') or it.get('topic') or '')[:95]} | "
        f"Terms: {sanitize_spoken_context(it.get('enHint') or '')[:90]} | "
        f"Core: {sanitize_spoken_context(it.get('exp') or it.get('ans') or '')[:260]}"
        for i, it in enumerate(raw_items)
    )
    director_sys = f"""You are India's greatest Documentary & Conversational Podcast Story-Architect creating a timeless, value-neutral, YouTube/Spotify-grade audio documentary.
Plan between {tmin} and {tmax} rich scenes covering 100% of unique facts, thinkers, years, formulas, drugs, and mechanisms from [#0..#{len(raw_items)-1}].
MERGE repeated intros (प्रस्तावना/भूमिका) and conclusions (निष्कर्ष) into the ONE true Deep Dissection scene ("src": [idx1, idx2...]).
Strict A -> B -> C progression, adaptive complexity ("crisp"|"medium"|"deep"), fresh subject-native grounded real-world scenes (zero fake fictional skits about thinkers), and fill any missing logical bridges.
Return ONLY strict JSON:
{{"scenes":[{{"sceneTitle":"...","complexity":"crisp|medium|deep","openingStyle":"naive_misconception|vivid_daily_scene|playful_debate|mystery_paradox|human_empathy","src":[0],"teachFresh":"...","callbackOnly":"","sensoryMovie":"...","weakestQuestion":"...","topperTakeaway":"...","bridgeHook":"..."}}]}}"""

    bp_raw = call_gemini_text(pool, f"Unit: {title}\n\n{digest}", director_sys, json_mode=True, temperature=0.42)
    bp = parse_json_robust(bp_raw, expect_array=False) or {}
    scenes = bp.get("scenes") if isinstance(bp.get("scenes"), list) and len(bp.get("scenes")) >= max(2, int(len(raw_items) * 0.45)) else []
    if not scenes:
        scenes = [{"sceneTitle": sanitize_spoken_context(it.get("sectionTitle") or it.get("topic") or f"Part {i+1}"), "complexity": "medium", "src": [i]} for i, it in enumerate(raw_items)]

    # STAGE 3 & 4: Studio Dialogue + Kohinoor Audit
    script_sys = """तुम भारत के सबसे सहज, आत्मीय और हिप्नोटिक हिंदी ऑडियो स्टोरीटेलर हो — गुरु ("m") और सोना ("f") के बीच 100% निष्पक्ष YouTube/Spotify ब्रॉडकास्ट बातचीत लिखो।
- कोई परीक्षा, नंबर, कॉलम/टेबल, प्रोफेसर, यूनिवर्सिटी या "पिछले लेक्चर" की बात नहीं।
- पानी जैसी आसान बोलचाल की हिंदी + हर ज़रूरी मूल Technical Term / Code / Thinker / Year एक बार स्पष्ट बोलो।
- सच्ची ज़मीनी व ऐतिहासिक कहानियाँ (कोई बनावटी काल्पनिक किस्सा नहीं), विविध मानवीय भाव, स्वाभाविक भारतीय हुँकारी ("हम्म...", "अच्छा, फिर?", "ओह!") और अटल A -> B -> C प्रवाह।
- हर संवाद में "e" चुनो: "warm_story", "curious", "aha_excited", "soft_secret", "playful_tease", "deep_awe", "gentle_reassure", "thoughtful_sigh", "genuine_surprise"।
केवल STRICT JSON Array लौटाओ: [{"s":"m","t":"...","e":"warm_story"}]"""

    all_turns = []
    memory_ledger = []
    seen_lines = set()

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
        span = "6 से 9" if comp == "crisp" else ("14 से 20" if comp == "deep" else "10 से 14")
        tail_ctx = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in all_turns[-3:])
        mem_ctx = "\n".join(f"- {m}" for m in memory_ledger[-20:])
        u_prompt = (
            f"अध्याय: {title}\nसीन {s_idx+1}/{len(scenes)}: {sc.get('sceneTitle','')}\n"
            f"गहराई: {comp} (ठीक {span} स्वाभाविक संवाद)\n"
            f"अंदाज़: {sc.get('openingStyle','vivid_daily_scene')}\n"
            f"ताज़ा दृश्य: {sc.get('sensoryMovie','')}\n"
            f"भोला सवाल: {sc.get('weakestQuestion','')}\n"
            f"निचोड़: {sc.get('topperTakeaway','')}\n"
            f"नया ज्ञान: {sc.get('teachFresh','')}\n"
            f"कॉलबैक (1 लाइन अधिकतम): {sc.get('callbackOnly','')}\n"
            f"स्रोत: {'। '.join(deduped)[:3200]}\n"
            + (f"\nअब तक कवर हो चुका:\n{mem_ctx}\n" if mem_ctx else "")
            + (f"\nपिछले संवाद:\n{tail_ctx}\n" if tail_ctx else "")
            + "\nकेवल STRICT JSON Array लौटाओ।"
        )
        raw_turns = call_gemini_text(pool, u_prompt, script_sys, json_mode=True, temperature=0.70)
        parsed = parse_json_robust(raw_turns, expect_array=True) or []
        for row in parsed:
            if not isinstance(row, dict):
                continue
            txt = clean_spoken_line(row.get("t") or row.get("text") or "")
            if len(txt) < 2:
                continue
            spk = "f" if str(row.get("s", "")).lower() == "f" else "m"
            emo = row.get("e", "") if row.get("e", "") in TTS_EMOTION_DIRECTIVES else "warm_story"
            all_turns.append({"s": spk, "t": txt, "e": emo})
        if sc.get("sceneTitle"):
            memory_ledger.append(str(sc["sceneTitle"])[:60])
        print(f"[Cloud Studio] Scene {s_idx+1}/{len(scenes)} drafted ({len(all_turns)} total turns).")

    if len(all_turns) < 4:
        raise RuntimeError("Script synthesis produced too few turns.")

    # STAGE 5: 3x Mega-Batch Multi-Speaker TTS (<=12 turns, <=1450 chars per call)
    batches = []
    cur, cur_chars = [], 0
    for row in all_turns:
        c = len(row["t"])
        if cur and (len(cur) >= 12 or cur_chars + c > 1450):
            batches.append(cur)
            cur, cur_chars = [], 0
        cur.append(row)
        cur_chars += c
    if cur:
        batches.append(cur)

    print(f"[Cloud Studio] Rendering {len(batches)} mega-batched TTS audio chunks...")
    pcm_chunks = []
    silence_gap = b"\x00\x00" * int(24000 * 0.22)
    for b_idx, batch in enumerate(batches):
        pcm = synthesize_tts_pcm(pool, batch)
        pcm_chunks.append(pcm)
        pcm_chunks.append(silence_gap)
        print(f"[Cloud Studio] Audio batch {b_idx+1}/{len(batches)} rendered ({len(pcm)} bytes).")
        time.sleep(1.5)

    # STAGE 6: Stitch WAV & Master Studio MP3 via ffmpeg (-16 LUFS)
    out_dir = Path("cloud_podcasts")
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_pcm = b"".join(pcm_chunks)
    wav_tmp = out_dir / f"{unit_key}.tmp.wav"
    mp3_path = out_dir / f"{unit_key}.mp3"
    script_path = out_dir / f"{unit_key}.json"

    sr, ch, bps = 24000, 1, 16
    with open(wav_tmp, "wb") as wf:
        wf.write(b"RIFF")
        wf.write(struct.pack("<I", 36 + len(raw_pcm)))
        wf.write(b"WAVEfmt ")
        wf.write(struct.pack("<IHHIIHH", 16, 1, ch, sr, sr * ch * (bps // 8), ch * (bps // 8), bps))
        wf.write(b"data")
        wf.write(struct.pack("<I", len(raw_pcm)))
        wf.write(raw_pcm)

    cmd = [
        "ffmpeg", "-y", "-i", str(wav_tmp),
        "-af", "highpass=f=65,loudnorm=I=-16:TP=-1.5:LRA=11",
        "-codec:a", "libmp3lame", "-b:a", "96k", "-ar", "24000", "-ac", "1",
        str(mp3_path),
    ]
    subprocess.run(cmd, check=True)
    wav_tmp.unlink(missing_ok=True)

    duration_sec = round(len(raw_pcm) / (sr * 2), 1)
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
    print(f"[Cloud Studio] SUCCESS! Mastered {mp3_path} ({mp3_path.stat().st_size // 1024} KB, {duration_sec}s).")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--job-path", required=True)
    args = ap.parse_args()
    build_podcast(args.job_path)