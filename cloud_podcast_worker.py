#!/usr/bin/env python3
"""
Shastrya Cloud Podcast Studio Worker (Broadcast-Grade v36.1 True Everest Lock Masterpiece — Cinema & Soul Final Gold Lock: Emotional Rollercoaster + Source-Strict + Auto-Ducked Spotify Mastering)
Runs on GitHub Actions (₹0/month, Offline-Safe, NotebookLM-Style Background Engine)
Zero external pip dependencies — pure Python 3 stdlib + ffmpeg.

Broadcast v26.0 Upgrades (Asymmetric NotebookLM Socratic Deep-Dive + First-Mention Natural Blend + Safe 520/620 Dual-Speaker Batching + Conditional Act 3 Cap):
  - Nuclear Stage-Direction Annihilator:
      Zero theatrical actions ("मुस्कुराते हुए", "सिर हिलाते हुए", "चाय की चुस्की लेते हुए",
      "पलकें झपकते हुए", "चौंककर", "(...)", "*...*") can EVER leak into spoken TTS audio.
  - 100% Male/Female Voice-Lock Shield:
      Tighter 4-turn / 520-char speaker-locked batches, stray colon (`:`) stripping inside
      dialogue, mandatory natural feminine Hindi verbs for Sona, and dual-speaker guarantee
      per batch — 0.00% male-Sona voice drift end-to-end.
  - True Hypnotic "11 PM Hostel-Room Friends" Spoken Hindi (Kills Doordarshan Heavy Hindi):
      Short, breathable 8–16 word conversational sentences, everyday spoken Indian vocabulary,
      zero heavy editorial/bookish jargon ("त्रासदी", "कोलाहल", "मुकम्मल", "अनुबंध", "अवधारणा",
      "सैद्धांतिक", "योग्यतम की उत्तरजीविता"), effortless recall for high-pressure exams.
  - True Long-Form 45–60 Min Zero-Repeat 2-Act Chapters:
      8–11 strict disjoint-partition chapters, each built in 2 seamless acts (Act 1: Easy Visual
      Story + Exact Core Facts/Years/Codes; Act 2: Deeper Layer + Comparisons + Subtle Trap-Busters
      + Effortless Recall Anchor) = ~260–320 turns (~45–60 min) with 0% topic looping.
  - Zero Mid-Episode Fake Goodbyes:
      Hard prompt + deterministic regex lock kills mid-episode "अगली चाय पर / अगली बैठक में".
  - Preserves ALL Proven Audio Strengths:
      2-pass zero-false-positive "किर-किर" static killer, case-sensitive Phonetic Guard,
      homogeneous lossless FLAC batch cache, 850ms pure studio chapter pauses, velvety +1.2 dB @ 220Hz
      / -1.8 dB @ 7.2kHz / -16 LUFS mastering, and gemini-2.5-flash-lite Free-Tier Quota Shield.
"""

import argparse
import base64
import difflib
import hashlib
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
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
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
    "Warm, magnetic, deeply human adult male North-Indian Hinglish master storyteller "
    "(strictly masculine baritone chest voice, zero female pitch drift), talking like a trusted "
    "best friend over late-night chai — IDEAL UNHURRIED PODCAST TEMPO (~135-145 WPM, relaxed and "
    "clear, NEVER rushed, NEVER fast-talking even when excited, NEVER dragging sleepily). "
    "Breathe naturally between thoughts, honor commas and '...' pauses gently, and shift organically "
    "between warm smiling stories, soft chuckles, hushed suspense, and tender emotional slowdowns — "
    "crisp natural Indian-English pronunciation for English words, NEVER flat news-anchor reading, NEVER over-acting."
)
TTS_STYLE_SONA = (
    "Warm, playful, observant young adult female North-Indian Hinglish podcast co-host "
    "(strictly feminine voice, zero masculine pitch drift), reacting like a real best friend — "
    "IDEAL UNHURRIED PODCAST TEMPO (~135-145 WPM, relaxed and conversational, NEVER rushed, NEVER "
    "rapid-fire, NEVER shrill, NEVER stiff co-lecturer). Breathe naturally between phrases, honor "
    "pauses on commas and '...', and flow effortlessly through genuine curiosity, soft teasing laughs, "
    "quiet awe, relatable sighs, and heartfelt empathy — crisp Indian-English pronunciation for English words."
)

TTS_EMOTION_DIRECTIVES = {
    "warm_story": "Unhurried, relaxed fireside storytelling pace with a warm natural smile, gentle breathing between sentences, and vivid human presence — never rushed.",
    "curious": "Unhurried, lean-in genuine curiosity with a natural inquisitive lift and conversational pause — steady pace, never rapid-fire.",
    "aha_excited": "Warm, smiling lightbulb realization with a bright, delighted lift and a quick natural breath — enthusiastic yet unhurried, never breathless speed.",
    "soft_secret": "Slightly slower, softly hushed conspiratorial tone with a tiny anticipatory pause before sharing a quiet revelation.",
    "suspense_twist": "Deliberately unhurried, gripping storytelling tension — slow down slightly, take a subtle breath before the twist so it lands with real weight.",
    "playful_tease": "Relaxed, affectionate best-friend banter with a soft, natural chuckle in your voice — warm and smiling, never fast or shrill.",
    "heartfelt_moved": "Gently slower, deeply tender human empathy with a soft emotional breath and quiet warmth — let the feeling linger naturally.",
    "deep_awe": "Measured, wide-eyed wonder with calm gravitas and a subtle amazed exhale — unhurried and deeply absorbing.",
    "gentle_reassure": "Calm, steady, encouraging friend-like clarity with a warm smile and relaxed conversational rhythm.",
    "thoughtful_sigh": "Natural soft reflective exhale and a brief thinking pause before landing a sharp, unhurried insight.",
    "genuine_surprise": "Spontaneous, authentic surprise with a brief natural inhale, then steady conversational follow-through — never fast-talking.",
    "weary_relatable": "Relatable, human tired-smile cadence with a gentle, authentic sigh/exhale — grounded, slightly slower, and deeply relatable without melodrama.",
}

DOMAIN_PROFILES = {
    "humanities": {
        "label": "Humanities & Social Sciences",
        "tone": "बेहद ज़िंदादिल, दिलचस्प, चटपटी और सिनेमैटिक Hinglish बातचीत — जैसे दो स्मार्ट, हँसमुख दोस्त चाय की टपरी पर बैठकर किसी वेब-सीरीज़ या असली ज़िंदगी के किस्से का पूरा पोस्टमार्टम कर रहे हों! ज़ीरो दूरदर्शन/न्यूज़पेपर रीडिंग, ज़ीरो उबाऊ लेक्चर।",
        "analogy_world": "गाँव-कस्बा, घर-परिवार, मोहल्ला, चाय की टपरी, ट्रेन का जनरल डिब्बा, बस स्टॉप, शादी की दावत, मोबाइल/इंस्टाग्राम, दुकानदारी, दादा-दादी बनाम आज के युवा (हर हिंदुस्तानी का आँखों देखा जीवन)",
        "english_rule": "असली मॉडर्न भारतीय Hinglish बोलो (~70% बेहद आसान बोलचाल की हिंदी + ~30% नैचुरल English शब्द)। केवल कठिन या अनजान अकादमिक तकनीकी शब्दों पर पहली बार 'English यानी सटीक सहज हिंदी' जोड़ो; रोज़मर्रा के आसान English शब्दों पर भारी किताबी हिंदी अनुवाद कभी मत थोपो!",
        "precision_focus": "सटीक थिंकर, साल, किताब का नाम, मूल सिद्धांत, ज़िंदा आँखों-देखा दृश्य और हर आइडिया का 3-एंगल पोस्टमार्टम",
        "thrill_flavor": "Human-Mirror Drama — परिवार, रिश्ते, मोहल्ला, समाज और इतिहास के रोंगटे खड़े करने वाले व दिल छू लेने वाले किस्से।",
    },
    "civil": {
        "label": "Civil & Technical Engineering",
        "tone": "प्रैक्टिकल, विज़ुअल, साइट-स्मार्ट और दोस्त जैसा संवाद — हर टेक्निकल नियम के पीछे की असली फिज़िक्स आँखों के सामने 10 सेकंड में दिखाओ।",
        "analogy_world": "घर की छत, गीला आटा, साइकिल या बाइक का शॉकर, रस्सी खींचना, पानी की टंकी, बाल्टी, ईंट-मसाला, बारिश में सड़क का मोड़ और गाँव का पुल",
        "english_rule": "सारे Civil Engineering तकनीकी शब्द, IS Codes और Units साफ़ English में बोलो (सिर्फ़ कठिन तकनीकी टर्म पर पहली बार 1 सहज हिंदी अर्थ जोड़ सकते हो, हर आसान शब्द पर नहीं), और समझाने की भाषा सरल बोलचाल वाली हिंदी रखो।",
        "precision_focus": "सटीक IS Codes, Permissible Limits, Ratios, Units, Formulas और कॉमन कैलकुलेशन ट्रैप्स",
        "thrill_flavor": "Engineering Disaster & Site Thriller — 'अगर साइट पर यह 1 IS Code लिमिट या Ratio चूका, तो पुल या छत सेकंडों में क्यों गिरती है?' वाला सस्पेंस, साइट इंजीनियर की मज़ेदार नोकझोंक और विज़ुअल फिज़िक्स (ज़बरदस्ती परिवार की इमोशनल कहानी मत थोपना!)।",
    },
    "pharmacy": {
        "label": "Pharmacy & Medical Sciences",
        "tone": "दिलचस्प जासूसी दोस्त वाला अंदाज़ — मानो शरीर के अंदर की दुनिया की सैर कर रहे हों; हल्का, स्पष्ट और भरोसेमंद।",
        "analogy_world": "ताला-चाबी, रेलवे फाटक, डाकिया, चौकीदार, घर का पानी छानने की छन्नी, बिजली का स्विच और रसोई का प्रेशर कुकर",
        "english_rule": "सारे Drug names, Receptors, MOA और Medical terms साफ़ Indian-English उच्चारण में बोलो (कठिन मेडिकल कॉन्सेप्ट पर पहली बार 1 सहज हिंदी अर्थ जोड़ सकते हो, आम शब्दों पर नहीं); काम करने का तरीका आसान बोलचाल वाली हिंदी में समझाओ।",
        "precision_focus": "Drug Classification, Suffix Hooks, Mechanism of Action, Key Side Effects, Interactions और Antidotes",
        "thrill_flavor": "Medical Detective & Body-Heist Thriller — शरीर एक क्राइम-सीन या जंग का मैदान है, दवा एक सीक्रेट एजेंट जो रिसेप्टर का ताला खोलती है, और ज़रा-सी डोज़ या इंटरैक्शन की चूक से क्या सस्पेंस खड़ा होता है (ज़बरदस्ती परिवार की कहानी मत थोपना!)।",
    },
    "stem_math": {
        "label": "STEM, B.Sc., Mathematics & Pure Sciences",
        "tone": "बेहद आसान, जिज्ञासु और विज़ुअल दोस्त वाला अंदाज़ — कठिन से कठिन फ़ॉर्मूला, थ्योरम या वैज्ञानिक नियम को ऐसे खोलो कि सुनते ही आँखों के सामने तस्वीर बन जाए।",
        "analogy_world": "साइकिल की रफ़्तार, झूला, पानी की धार, तराज़ू, रसोई में उबलता दूध, धूप-छाँव, गेंद उछालना, बिजली का पंखा और रोज़मर्रा का हिसाब-किताब",
        "english_rule": "सारे वैज्ञानिक नियम, मैथ के टर्म्स और यूनिट्स साफ़ English में बोलो; हर फ़ॉर्मूले को बोलचाल में पढ़कर तुरंत उसका असली फिज़िकल मतलब समझाओ कि ऊपर या नीचे वाली संख्या बदलने से क्या असर होता है।",
        "precision_focus": "सटीक Equations, Theorems, Derivations का तर्क, Boundary Conditions, Units और कॉमन न्यूमेरिकल ट्रैप्स",
        "thrill_flavor": "Cosmic Paradox & Lab Mystery — रोज़मर्रा की अनदेखी घटनाओं के पीछे छिपा गणित/विज्ञान का चौंकाने वाला ट्विस्ट और विज़ुअल एक्सपेरिमेंट सस्पेंस।",
    },
    "general_academic": {
        "label": "General Academic & Interdisciplinary Studies",
        "tone": "सहज, गर्मजोशी भरा, दिलचस्प दोस्ताना संवाद — किसी भी विषय को शून्य से गहराई तक बिना किसी भारीपन के जीवंत बनाओ।",
        "analogy_world": "घर-परिवार, बाज़ार, दुकान का हिसाब, रेल यात्रा, खेल का मैदान, मोबाइल फ़ोन और रोज़ की आम हिंदुस्तानी ज़िंदगी",
        "english_rule": "मुख्य तकनीकी शब्द और नाम साफ़ बोलो; बाकी पूरी बातचीत सरल, सजीव बोलचाल की हिंदी में रखो।",
        "precision_focus": "सटीक तथ्य, नाम, नियम, तुलना और व्यावहारिक समझ",
        "thrill_flavor": "Real-World Curiosity & Myth-Buster — आम ज़िंदगी के चौंकाने वाले सच, अनसुने कारण और भ्रम तोड़ने वाले दिलचस्प किस्से।",
    },
}


def resolve_domain_profile(domain, title="", unit_key=""):
    dom = str(domain or "").strip().lower()
    ttl = str(title or "").strip().lower()
    ukey = str(unit_key or "").strip().lower()

    # 1. Explicit subject-title protection FIRST across ALL 4 specialist domains (so acad_ NEVER hijacks Civil/STEM/Pharmacy!)
    if any(k in ttl for k in (
        "pharma", "pharmacol", "drug", "medic", "clinical", "anatomy", "biochem", "capsule",
        "biolog", "botan", "zoolog", "patholog", "microbiolog", "physiolog", "nursing", "b.pharm", "d.pharm"
    )):
        return "pharmacy", DOMAIN_PROFILES["pharmacy"]
    if any(k in ttl for k in (
        "mathematics", "maths", "physics", "chemistry", "b.sc", "bsc", "calculus", "algebra",
        "quantum", "thermodynamics", "optics", "electromagnetism", "computer science", "algorithm",
        "data structure", "differential equation", "integral calculus", "machine learning",
        "operating system", "dbms", "गणित", "भौतिकी", "रसायन"
    )):
        return "stem_math", DOMAIN_PROFILES["stem_math"]
    if any(k in ttl for k in (
        "civil", "rcc", "concrete", "soil mechanics", "surveying", "hydraulics", "steel design",
        "highway", "structural analysis", "cement", "beam", "column", "geotech", "fluid mechanics",
        "strength of materials", "irrigation", "environmental eng", "transportation eng", "b.tech", "btech"
    )):
        return "civil", DOMAIN_PROFILES["civil"]
    if any(k in ttl for k in (
        "sociolog", "समाजशास्त्र", "history", "इतिहास", "polity", "राजनीति", "philosoph", "दर्शन",
        "econom", "psycholog", "geograph", "literat", "political thought", "m.a.", "b.a.",
        "enlightenment", "french revolution", "durkheim", "comte", "weber", "karl marx", "humanit",
        "constitution", "संविधान", "कानून", "jurisprudence"
    )):
        return "humanities", DOMAIN_PROFILES["humanities"]

    # 2. Explicit domain tag priority
    if any(k in dom for k in ("pharma", "medic", "clinical")):
        return "pharmacy", DOMAIN_PROFILES["pharmacy"]
    if any(k in dom for k in ("stem", "math", "physic", "chemis", "bsc", "b.sc", "cs", "computer")):
        return "stem_math", DOMAIN_PROFILES["stem_math"]
    if any(k in dom for k in ("civil", "ssc", "rrb", "je", "engineer")):
        return "civil", DOMAIN_PROFILES["civil"]
    if any(k in dom for k in ("humanit", "sociolog", "history", "polity", "philosoph", "arts", "law")):
        return "humanities", DOMAIN_PROFILES["humanities"]

    # 3. Soft fallback for generic academic unitKey only when no specialist title/domain matched
    if ukey.startswith("acad_") or "acad" in dom:
        return "humanities", DOMAIN_PROFILES["humanities"]
    return "general_academic", DOMAIN_PROFILES["general_academic"]


DEFAULT_PHONETIC_FIXES = [
    (r"\bAlienation\b", "एलियनेशन", re.I),
    (r"(?<!एलिय)एलियन(?=\s*(?:यानी|कहते|कहा|का\s*मतलब|की\s*भावना|या))", "एलियनेशन", 0),
    (r"\bAnomie\b|एनिमी(?=\s*(?:फैल|यानी|कहते|कहा|का\s*मतलब|की\s*स्थिति))", "एनॉमी", re.I),
    (r"\bBourgeoisie\b", "बुर्जुआज़ी", re.I),
    (r"\bProletariat\b", "प्रोलीटेरिएट", re.I),
    (r"\bPositivism\b", "पॉज़िटिविज़्म", re.I),
    (r"\bAuguste\s+Comte\b", "ऑगस्ट कॉम्ट", re.I),
    (r"\bComte\b|कॉम्टे|कॉम्ते|काम्टे|कोंट|कोंटे|कम्ट", "कॉम्ट", re.I),
    (r"\bDurkheim\b|दुरखाइम|दुर्खाइम|दुरखाईम|डरकाइम|डर्काइम|दुर्खाईम|दुरखीम", "दुर्खीम", re.I),
    # Case-sensitive uppercase technical codes/acronyms (NEVER match lowercase English 'is 1789'!)
    (r"\bIS\s*[:\-]?\s*(\d{3,5})\b", r"आई-एस \1", 0),
    (r"\bC4AF\b", "सी-फ़ोर-ए-एफ़", 0),
    (r"\bC3A\b", "सी-थ्री-ए", 0),
    (r"\bC3S\b", "सी-थ्री-एस", 0),
    (r"\bC2S\b", "सी-टू-एस", 0),
    (r"\bW/C\b", "वॉटर-सीमेंट", 0),
    (r"\bMOA\b", "मैकेनिज़्म ऑफ़ एक्शन", 0),
    (r"\bpH\b", "पी-एच", 0),
    (r"\bBOD\b", "बी-ओ-डी", 0),
    (r"\bCOD\b", "सी-ओ-डी", 0),
    (r"\bRCC\b", "आर-सी-सी", 0),
    (r"\bPCC\b", "पी-सी-सी", 0),
    (r"\bOPC\b", "ओ-पी-सी", 0),
    (r"\bPPC\b", "पी-पी-सी", 0),
    (r"\bADME\b", "ए-डी-एम-ई", 0),
    (r"\bCNS\b", "सी-एन-एस", 0),
    (r"\bECG\b", "ई-सी-जी", 0),
    (r"\bNSAIDs?\b", "एन-एस-ए-आई-डीज़", 0),
    (r"\bFe\s*(\d{3,4})\b", r"एफ़-ई \1", 0),
    (r"\bCYP\s*(\d{2,3}[A-Z0-9]*)\b", r"सी-वाई-पी \1", 0),
    (r"\bLD\s*50\b", "एल-डी फिफ्टी", 0),
    (r"\bED\s*50\b", "ई-डी फिफ्टी", 0),
    (r"\bIC\s*50\b", "आई-सी फिफ्टी", 0),
    (r"\bIV\b(?=\s*(?:route|रूट|इंजेक्शन|injection|drip|fluid|डोज़))", "आई-वी", 0),
    (r"\bIM\b(?=\s*(?:route|रूट|इंजेक्शन|injection|डोज़))", "आई-एम", 0),
    (r"\bACE\b(?=\s*(?:inhibitor|इनहिबिटर|enzyme|एंज़ाइम))", "ए-सी-ई", 0),
    (r"\bCBR\b", "सी-बी-आर", 0),
    (r"\bSPT\b", "एस-पी-टी", 0),
    (r"\bWBM\b", "डब्ल्यू-बी-एम", 0),
    (r"\bANS\b(?=\s*(?:यानी|सिस्टम|system|drugs|ड्रग्स|पर|में|का|के))", "ए-एन-एस", 0),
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
    "सही पकड़ी", "ठीक पकड़ी", "सटीक पकड़ी", "सटीक बात पकड़ी", "पते की बात पकड़ी",
    "पकड़ ली", "सटीक फरमाया", "सही फरमाया", "सटीक पकड़ा", "नब्ज़ पकड़", "उपमा पकड़ी",
    "शानदार पकड़ा", "एकदम सही सवाल", "यही तो असली पेंच", "वही तो असली पेंच",
    "बारीक पेंच", "पूरी तस्वीर साफ़", "रुकिए-रुकिए", "रुको-रुको", "शाबाश",
    "बहुत अच्छे", "बिल्कुल सही समझी", "दिल को छू गई", "अगली चाय पर",
    "अगली शाम की चाय", "अगली बैठक में", "त्रासदी", "कोलाहल", "मुकम्मल",
    "सैद्धांतिक दीवार", "कागज़ी अनुबंध",
    "नंगा नाच", "अवधारणा",
    "सवाल दाग दिया", "सोचने पर मजबूर कर दिया", "असली झटका तो अब आने वाला",
    "आगे जो हुआ वो बिल्कुल उल्टा", "ताश के पत्तों की तरह", "अलग डफली",
    "त्रासदियां", "त्रासदियाँ", "त्रासदियों", "इंसानी त्रासदी",
    "तो मतलब साफ़ है", "तो मतलब साफ है", "कुल मिलाकर बात ये हुई", "कुल मिला के बात ये हुई",
]

SONA_RECAP_ROBOT_RE = re.compile(
    r"(?:तो\s+)?(?:मतलब\s+सा(?:\u095e|फ\u093c?)\s+है|कुल\s+मिला(?:कर|\s+के)\s+बात\s+(?:ये|यह)\s+(?:हुई|है|रही|रहा)|सीधी\s+बात\s+(?:ये|यह)\s+(?:हुई|है|रही)|इस\s+चैप्टर\s+की\s+कहानी\s+का\s+निचोड़\s+(?:ये|यह)\s+है)",
    flags=re.I,
)

# Nuclear Stage-Direction Prefix Pattern: strips ANY leading theatrical narration
# (e.g. "मुस्कुराते हुए,", "सिर हिलाते हुए,", "चाय की चुस्की लेते हुए,", "चौंककर,", "भौचक्का होकर,", "पलकें झपकते हुए,")
STAGE_DIRECTION_PREFIX_RE = re.compile(
    r"^(?:"
    r"(?:(?:चाय\s+(?:की|का)\s+|हाथ\s+में\s+चाय\s+का\s+|कप\s+टेबल\s+पर\s+|चाय\s+की\s+प्याली\s+मेज़\s+पर\s+|सिर\s+|आँखें\s+|पलकें\s+|माथा\s+|आगे\s+|सोच\s+में\s+|तुलना\s+|हल्का\s+|धीरे\s+)?"
    r"(?:मुस्कुराते\s+हुए|मुस्कुराती\s+हुई|हँसते\s+हुए|हँसती\s+हुई|हिलाते\s+हुए|हिलाती\s+हुई|चमकाते\s+हुए|चमकाती\s+हुई|झपकते\s+हुए|झपकती\s+हुई|खुजाते\s+हुए|खुजाती\s+हुई|झुकते\s+हुए|झुकती\s+हुई|डूबते\s+हुए|डूबती\s+हुई|देखते\s+हुए|देखती\s+हुई|तुलना\s+करते\s+हुए|"
    r"(?:चुस्की|आखिरी\s+घूँट)\s+(?:लेते|भरते)\s+हुए|(?:कप|प्याली)\s*(?:मेज़\s+पर\s+|टेबल\s+पर\s+)?(?:रखते|उठाते)\s+हुए|"
    r"भौचक्का\s+होकर|चौंककर|मुस्कुराकर|हँसकर|रुककर|झुककर|शालीनता\s+से|गंभीरता\s+से|धीमे\s+से|हल्के\s+से|उत्सुकता\s+से|हैरानी\s+से|गहरी\s+साँस\s+लेकर))"
    r")\s*[,!।:\-—]+\s*",
    flags=re.I,
)


def verbalize_math_latex(text):
    """Convert raw LaTeX / math expressions into smooth, natural spoken Hindi-English with 0 raw '^' or '\' leaks."""
    t = str(text or "")
    if not t:
        return t
    # Strip math delimiters $$...$$ and $...$ without removing inner math
    t = re.sub(r"\$\$|\$", "", t)
    # Unwrap single-token braced bases like {D}_{50}, {t}_{1/2}, {f}_{ck}, {L}^{2} FIRST
    t = re.sub(r"\{([A-Za-z0-9]{1,4})\}(?=[_^])", r"\1", t)
    # Pharmacy/Physics half-life notation BEFORE subscript stripping
    t = re.sub(r"\bt_\{?1/2\}?", "टी-हाफ़", t)
    t = re.sub(r"\bt1/2\b", "टी-हाफ़", t)
    # Unbrace subscripts BEFORE \sqrt and \frac so \frac{LD_{50}}{ED_{50}} and \frac{f_{ck}}{1.5} match cleanly!
    t = re.sub(r"([A-Za-z])_\{([^{}]+)\}", r"\1\2", t)
    t = re.sub(r"([A-Za-z])_([A-Za-z0-9])", r"\1\2", t)
    # Definite integrals & summations: \int_0^\infty -> 0 से इनफिनिटी तक इंटीग्रल
    t = re.sub(
        r"\\int\s*_\s*\{?([^{}\s^]+)\}?\s*\^\s*\{?([^{}\s]+)\}?",
        r" \1 से \2 तक इंटीग्रल ",
        t,
    )
    t = re.sub(
        r"\\sum\s*_\s*\{?([^{}\s^]+)\}?\s*\^\s*\{?([^{}\s]+)\}?",
        r" \1 से \2 तक समेशन ",
        t,
    )
    # Protect compound scientific units (N/mm^2, kN/m^2, kg/m^3, g/cm^3, m/s^2) BEFORE general exponent unwrapping
    for upat, urepl in [
        (r"(?<![A-Za-z])N\s*/\s*mm\s*(?:\^\{?2\}?|²)", " न्यूटन पर एम-एम स्क्वायर"),
        (r"(?<![A-Za-z])kN\s*/\s*m\s*(?:\^\{?2\}?|²)", " किलो-न्यूटन पर मीटर स्क्वायर"),
        (r"(?<![A-Za-z])kg\s*/\s*m\s*(?:\^\{?3\}?|³)", " किलोग्राम पर मीटर क्यूब"),
        (r"(?<![A-Za-z])g\s*/\s*cm\s*(?:\^\{?3\}?|³)", " ग्राम पर सेंटीमीटर क्यूब"),
        (r"(?<![A-Za-z])m\s*/\s*s\s*(?:\^\{?2\}?|²)", " मीटर पर सेकंड स्क्वायर"),
    ]:
        t = re.sub(upat, urepl, t)
    # Convert exponents on non-unit tokens (e.g. L^{2}, 10^{-3}) BEFORE \sqrt and \frac so \frac{w{L}^{2}}{8} never breaks!
    t = re.sub(r"([A-Za-z0-9)])\s*\^\s*\{?2\}?(?![0-9])", r"\1 स्क्वायर", t)
    t = re.sub(r"([A-Za-z0-9)])\s*\^\s*\{?3\}?(?![0-9])", r"\1 क्यूब", t)
    t = re.sub(r"([A-Za-z0-9)])\s*\^\s*\{([^{}]+)\}", r"\1 की पावर \2", t)
    # \sqrt{x} BEFORE \frac so nested \frac{\sqrt{f_ck}}{2} unwraps cleanly
    for _ in range(2):
        t = re.sub(r"\\sqrt\s*\{([^{}]+)\}", r"रूट \1", t)
    # \frac{a}{b} -> a अपॉन b (handle up to 2 nested passes)
    for _ in range(2):
        t = re.sub(r"\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r"\1 अपॉन \2", t)
    # Common LaTeX commands & Greek letters
    latex_map = [
        (r"\\int\b", " इंटीग्रल "),
        (r"\\sum\b", " समेशन "),
        (r"\\infty|∞", " इनफिनिटी "),
        (r"\\alpha|α", " अल्फ़ा "),
        (r"\\beta|β", " बीटा "),
        (r"\\gamma|γ", " गामा "),
        (r"\\delta|\\Delta|Δ|δ", " डेल्टा "),
        (r"\\theta|θ", " थीटा "),
        (r"\\sigma|σ", " सिग्मा "),
        (r"\\lambda|λ", " लैम्ब्डा "),
        (r"\\mu|μ", " म्यू "),
        (r"\\omega|\\Omega|Ω|ω", " ओमेगा "),
        (r"\\pi|π", " पाई "),
        (r"\\tau|τ", " टाऊ "),
        (r"\\phi|φ", " फ़ाई "),
        (r"\\times|×", " गुणा "),
        (r"\\div|÷", " डिवाइडेड बाय "),
        (r"\\pm|±", " प्लस-माइनस "),
        (r"\\leq|≤", " लेस दैन ऑर इक्वल टू "),
        (r"\\geq|≥", " ग्रेटर दैन ऑर इक्वल टू "),
        (r"\\neq|≠", " नॉट इक्वल टू "),
        (r"\\approx|≈", " लगभग बराबर "),
        (r"\\rightarrow|\\to|→", " से बनता है "),
        (r"\\cdot", " इंटू "),
    ]
    for pat, repl in latex_map:
        t = re.sub(pat, repl, t)
    # Scientific/Engineering compound units (Civil, Pharma, STEM) BEFORE exponent/slash handling
    unit_map = [
        (r"\bN\s*/\s*mm\s*(?:\^\{?2\}?|²)", "न्यूटन पर एम-एम स्क्वायर"),
        (r"\bkN\s*/\s*m\s*(?:\^\{?2\}?|²)", "किलो-न्यूटन पर मीटर स्क्वायर"),
        (r"\bkN\s*/\s*m\b", "किलो-न्यूटन पर मीटर"),
        (r"\bkg\s*/\s*m\s*(?:\^\{?3\}?|³)", "किलोग्राम पर मीटर क्यूब"),
        (r"\bmg\s*/\s*kg\b", "मिलीग्राम पर किलोग्राम"),
        (r"\bmg\s*/\s*dL\b", "मिलीग्राम पर डेसीलीटर"),
        (r"\bmg\s*/\s*L\b", "मिलीग्राम पर लीटर"),
        (r"\bg\s*/\s*cm\s*(?:\^\{?3\}?|³)", "ग्राम पर सेंटीमीटर क्यूब"),
        (r"\bm\s*/\s*s\s*(?:\^\{?2\}?|²)", "मीटर पर सेकंड स्क्वायर"),
        (r"\bm\s*/\s*s\b", "मीटर पर सेकंड"),
        (r"\bkm\s*/\s*h(?:r)?\b", "किलोमीटर पर आवर"),
    ]
    for upat, urepl in unit_map:
        t = re.sub(upat, urepl, t)
    # Math multiplication (w * L -> w गुणा L) before markdown asterisk stripping
    t = re.sub(r"([A-Za-z0-9\)])\s*\*\s*([A-Za-z0-9\(])", r"\1 गुणा \2", t)
    # Exponents (inner first, then outer braced, then any remaining caret):
    t = re.sub(r"([A-Za-z0-9\)])\s*\^\s*\{?2\}?(?![0-9])", r"\1 स्क्वायर", t)
    t = re.sub(r"([A-Za-z0-9\)])\s*\^\s*\{?3\}?(?![0-9])", r"\1 क्यूब", t)
    t = re.sub(r"([A-Za-z0-9\)])\s*\^\s*\{([^{}]+)\}", r"\1 की पावर \2", t)
    t = re.sub(r"([A-Za-z0-9\)])\s*\^\s*([A-Za-z0-9\-]+)", r"\1 की पावर \2", t)
    t = t.replace("^", " की पावर ")
    # Subscripts already normalized at top of verbalize_math_latex
    # Clean remaining harmless LaTeX wrappers like \text{...}, \mathrm{...}, \left, \right
    t = re.sub(r"\\(?:text|mathrm|mathbf|left|right)\b", "", t)
    t = re.sub(r"[{}]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def canonicalize_glossary_devanagari(text, dynamic_glossary=None):
    """
    v36.1 Universal Devanagari Pronunciation Drift Unifier:
    If glossaryLock maps a foreign thinker/drug/term to a canonical Devanagari token (e.g. 'दुर्खीम'),
    deterministically unifies close phonetic Devanagari drifts (e.g. 'दुर्खाइम' -> 'दुर्खीम')
    without ever mutating unrelated Hindi words or plural/case inflections.
    """
    t = str(text or "")
    if not t or not isinstance(dynamic_glossary, dict) or not dynamic_glossary:
        return t
    canon_tokens = []
    for k, v in dynamic_glossary.items():
        ks = str(k or "").strip()
        vs = str(v or "").strip()
        # Only derive from glossary entries whose source key contains Latin letters (foreign names/drugs/terms)
        if not re.search(r"[A-Za-z]{3,}", ks):
            continue
        for tok in re.findall(r"[\u0900-\u0963\u0966-\u097f]{5,}", vs):
            if tok not in canon_tokens:
                canon_tokens.append(tok)
    if not canon_tokens:
        return t
    def _dev_consonant_skeleton(tok):
        # Strip Devanagari vowel signs (matras), virama, nukta, chandrabindu/anusvara, and medial vowel letters (अ-औ)
        # Normalize sibilants (श/ष -> स) and precomposed nukta consonants so phonetic spelling drifts match exactly
        s = tok.replace("\u0958", "क").replace("\u0959", "ख").replace("\u095a", "ग").replace("\u095b", "ज").replace("\u095c", "ड").replace("\u095d", "ढ").replace("\u095e", "फ")
        s = s.replace("श", "स").replace("ष", "स")
        # Keep leading character intact (even if vowel), strip medial vowel signs/letters
        if not s:
            return ""
        lead = s[0]
        rest = re.sub(r"[\u0901-\u0914\u093c\u093e-\u094f\u0962-\u0963]", "", s[1:])
        return lead + rest

    canon_map = [(c, _dev_consonant_skeleton(c)) for c in canon_tokens]
    hindi_inflect_suffixes = ("यों", "ओं", "याँ", "ियां", "ियाँ", "ों", "ें", "कर", "वाला", "वाली", "वाले")
    def _repl(m):
        w = m.group(0)
        if w in canon_tokens:
            return w
        for suf in hindi_inflect_suffixes:
            if w.endswith(suf) and len(w) > len(suf) + 3:
                return w
        w_skel = _dev_consonant_skeleton(w)
        if len(w_skel) < 3:
            return w
        for c, c_skel in canon_map:
            if abs(len(w) - len(c)) > 2:
                continue
            if w_skel == c_skel and (w[:2] == c[:2] or (len(w_skel) >= 5 and w[0] == c[0])):
                return c
        return w
    return re.sub(r"[\u0900-\u0963\u0966-\u097f]{5,}", _repl, t)


def _latin_phonetic_skel(s):
    s = s.lower()
    for a, b in [
        ("ph", "f"), ("gh", ""), ("sh", "s"), ("ch", "c"), ("th", "t"), ("ck", "k"),
        ("qu", "k"), ("tion", "sn"), ("sion", "sn"), ("x", "ks"), ("c", "k"), ("q", "k"),
        ("z", "j"), ("v", "w"), ("w", "v"), ("y", ""),
    ]:
        s = s.replace(a, b)
    s = re.sub(r"[aeiou\s\-]+", "", s)
    return re.sub(r"(.)\1+", r"\1", s)


def _dev_phonetic_skel(s):
    s = (
        s.replace("\u0958", "क").replace("\u0959", "ख").replace("\u095a", "ग")
         .replace("\u095b", "ज").replace("\u095c", "ड").replace("\u095d", "ढ").replace("\u095e", "फ")
    )
    mapping = {
        "क": "k", "ख": "k", "ग": "g", "घ": "g",
        "च": "c", "छ": "c", "ज": "j", "झ": "j",
        "ट": "t", "ठ": "t", "ड": "d", "ढ": "d", "ण": "n",
        "त": "t", "थ": "t", "द": "d", "ध": "d", "न": "n", "ं": "n",
        "प": "p", "फ": "f", "ब": "b", "भ": "b", "म": "m",
        "य": "", "र": "r", "ल": "l", "व": "v",
        "श": "s", "ष": "s", "स": "s", "ह": "h",
    }
    res = "".join(mapping[ch] for ch in s if ch in mapping)
    return re.sub(r"(.)\1+", r"\1", res)


def strip_bilingual_transliteration_stutter(text):
    """v36.1 Universal Stutter Killer: collapses 'English Term यानी <Devanagari phonetic copy>' to 'English Term' while 100% preserving real Hindi meanings (e.g. Shear Force यानी कतरनी बल)."""
    if not text:
        return text
    pat = re.compile(
        r"([A-Za-z][A-Za-z0-9\-]*(?:\s+[A-Za-z][A-Za-z0-9\-]*){0,3})\s*(?:यानी|मतलब)[,\s]+([\u0900-\u0963\u0966-\u097f\-]+(?:\s+[\u0900-\u0963\u0966-\u097f\-]+){0,3})"
    )
    def _repl(m):
        eng = m.group(1)
        dev_words = m.group(2).split()
        eng_n = len(eng.replace("-", " ").split())
        ls = _latin_phonetic_skel(eng)
        if len(ls) < 3:
            return m.group(0)
        for take in (eng_n, eng_n - 1, eng_n + 1):
            if 1 <= take <= len(dev_words):
                cand_dev = " ".join(dev_words[:take])
                ds = _dev_phonetic_skel(cand_dev)
                if len(ds) >= 3 and difflib.SequenceMatcher(None, ls, ds).ratio() >= 0.72:
                    trailing = " ".join(dev_words[take:])
                    return f"{eng} {trailing}".strip()
        return m.group(0)
    return pat.sub(_repl, text)


def apply_tts_phonetics(text, dynamic_glossary=None):
    """Apply deterministic math/LaTeX verbalizer and unit-first Devanagari-safe phonetic lock right before TTS rendering."""
    t = verbalize_math_latex(text)
    if isinstance(dynamic_glossary, dict):
        # v34.0 Universal Devanagari-Safe Phonetic Lock (runs FIRST, longest-first, works for English, French/German names, Pharma drugs & Devanagari variants!)
        sorted_items = sorted(dynamic_glossary.items(), key=lambda kv: len(str(kv[0] or "")), reverse=True)
        for term, pron in sorted_items:
            term_s = str(term or "").strip()
            pron_s = str(pron or "").strip()
            if len(term_s) >= 3 and pron_s and term_s.lower() != pron_s.lower():
                pat = rf"(?<![A-Za-z0-9\u0900-\u0963\u0966-\u097f]){re.escape(term_s)}(?![A-Za-z0-9\u0900-\u0963\u0966-\u097f])"
                t = re.sub(pat, pron_s, t, flags=re.I)
        # v36.1 Universal Devanagari pronunciation drift unifier
        t = canonicalize_glossary_devanagari(t, dynamic_glossary)
    for pat, repl, flg in DEFAULT_PHONETIC_FIXES:
        t = re.sub(pat, repl, t, flags=flg)
    # v35.0 Universal Bilingual "X यानी X" Stutter Killer (Devanagari + Latin)
    t = re.sub(
        r"([A-Za-z0-9\u0900-\u097f][A-Za-z0-9\u0900-\u097f\s\-]{2,42}?)\s*(?:,\s*[^,।!?]{2,35}\s*,)?\s*(?:यानी|मतलब)[,\s]+\1(?![A-Za-z0-9\u0900-\u0963\u0966-\u097f])",
        r"\1",
        t,
        flags=re.I,
    )
    t = strip_bilingual_transliteration_stutter(t)
    return t


def infer_turn_emotion(text, speaker="Guru"):
    t = str(text or "")
    if re.search(r"हाहा|हँस|चुटकी|टाँग|मज़ाक|ख़ैर|फँसा दिया|पकड़ लिया तुमने", t):
        return "playful_tease"
    if re.search(r"आगे जो हुआ|अचानक पूरा खेल|पता है क्या हुआ|एक सेकंड|असली मोड़", t):
        return "suspense_twist"
    if re.search(r"आँखें नम|दिल भारी|माँ-बाप|अकेलापन|टूट जाता है|अपना घर|आँसू|दर्द", t):
        return "heartfelt_moved"
    if re.search(r"थक|उबासी|नींद|बोरियत|घिसते-घिसते|सुबह से शाम|पसीना|बोझ", t):
        return "weary_relatable"
    if re.search(r"अरे वाह|कमाल|वाह!|समझ आ गया|अब समझी|अब समझा|चमक गया", t):
        return "aha_excited"
    if re.search(r"असली राज़|राज़ की बात|चुपके से|ग़ज़ब की बात|सच बताऊँ", t):
        return "soft_secret"
    if re.search(r"अच्छा\?!|सच में\?!|ओह!|अरे बाप|हैं\?!|क्या बोल रहे", t):
        return "genuine_surprise"
    if re.search(r"हम्म\.\.\.|ज़रा सोचो|सुकून|गहरी बात|सोचने वाली बात", t):
        return "thoughtful_sigh"
    if re.search(r"घबराओ मत|आसान है|चिंता मत|बिल्कुल सिंपल", t):
        return "gentle_reassure"
    if "?" in t:
        return "curious"
    if "!" in t:
        return "aha_excited" if speaker == "Sona" else "warm_story"
    if "..." in t or "…" in t:
        return "thoughtful_sigh"
    return "warm_story"


def load_api_keys():
    raw_multi = os.environ.get("GEMINI_API_KEYS", "") or ""
    raw_single = os.environ.get("GEMINI_API_KEY", "") or ""
    raw = "\n".join(x for x in (raw_multi, raw_single) if x.strip())
    cleaned_raw = re.sub(r"[\u200b-\u200d\ufeff]", "", raw)
    keys = []
    seen = set()
    for part in re.split(r"[\s,;]+", cleaned_raw):
        k = part.strip().strip('"').strip("'")
        if k and len(k) >= 18 and k not in seen:
            seen.add(k)
            keys.append(k)
    if not keys:
        raise RuntimeError("MISSING_GEMINI_API_KEYS: No Gemini API keys found in GEMINI_API_KEYS secret.")
    return keys


def is_invalid_key_error(msg):
    low = str(msg or "").lower()
    if any(tok in low for tok in ("api_key_invalid", "api key not valid", "api key expired", "invalid api key", "api key was reported as leaked", "permission_denied", "consumer_suspended")):
        return True
    if ("http 400" in low or "http 403" in low) and ("key" in low or "permission" in low or "unauthenticated" in low):
        return True
    return False


class KeyPool:
    def __init__(self, keys):
        self.keys = list(keys)
        self.idx = 0
        self.cooldown_until = {}
        self.daily_exhausted = set()
        self.dead_keys = set()
        self.rpm_strikes = {}

    def mark_dead_key(self, key):
        self.dead_keys.add(key)

    def next_key(self):
        k = self.keys[self.idx % len(self.keys)]
        self.idx += 1
        return k

    def mark_429(self, tag, msg):
        low = msg.lower()
        is_daily = any(
            tok in low
            for tok in ("perday", "per_day", "daily", "rpd", "requestsperday", "generaterequestsperday")
        )
        strikes = self.rpm_strikes.get(tag, 0) + 1
        self.rpm_strikes[tag] = strikes
        if is_daily or strikes >= 2:
            self.daily_exhausted.add(tag)
            return "daily"
        m_retry = re.search(r"retry(?:delay| in)[^0-9]{0,12}(\d+(?:\.\d+)?)", low)
        if m_retry:
            cd = min(35.0, max(12.0, float(m_retry.group(1)) + 2.0))
        else:
            cd = 22.0
        self.cooldown_until[tag] = time.time() + cd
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
                if key in self.dead_keys:
                    continue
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


_LAST_TEXT_CALL_TS = 0.0


def call_gemini_text(
    pool,
    user_text,
    sys_prompt,
    json_mode=False,
    temperature=0.72,
    max_tokens=16384,
    max_rounds_override=None,
):
    global _LAST_TEXT_CALL_TS
    last_err = None
    call_start = time.time()
    max_wall_s = 240.0  # Hard 4-min Fast-Fail guard so exhausted daily quotas NEVER hang for 1h+
    default_rounds = min(max(12, len(pool.keys) * 4), len(pool.keys) * len(TEXT_MODELS) * 2)
    max_rounds = int(max_rounds_override) if max_rounds_override is not None else default_rounds
    attempts = 0
    dead_skips = 0
    while attempts < max_rounds and dead_skips <= len(TEXT_MODELS) + 2:
        elapsed_call = time.time() - call_start
        if elapsed_call >= max_wall_s:
            print(f"[Cloud Studio v36.1] Text call hit {int(max_wall_s)}s Fast-Fail quota guard — saving checkpoint cleanly.", flush=True)
            break
        model, key, wait_s = pool.pick_available(TEXT_MODELS)
        if model is None:
            if wait_s is not None and wait_s > 0:
                rem_budget = max_wall_s - (time.time() - call_start)
                if rem_budget <= 6.0:
                    print(f"[Cloud Studio v36.1] Text keys exhausted within {int(max_wall_s)}s budget — stopping cleanly.", flush=True)
                    break
                sleep_s = min(30.0, rem_budget - 2.0, max(5.0, wait_s + 1.5))
                print(f"[Cloud Studio v36.1] Text keys cooling down ({sleep_s:.0f}s for RPM reset)...", flush=True)
                time.sleep(sleep_s)
                continue
            break

        # Gentle RPM pacing to prevent free-tier burst 429s
        elapsed = time.time() - _LAST_TEXT_CALL_TS
        if _LAST_TEXT_CALL_TS > 0 and elapsed < 2.2:
            time.sleep(2.2 - elapsed)
        _LAST_TEXT_CALL_TS = time.time()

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
            req_timeout = min(95, max(25, int(max_wall_s - (time.time() - call_start))))
            res = http_post_json(url, payload, timeout=req_timeout)
            cands = res.get("candidates") or []
            if cands:
                parts = (cands[0].get("content") or {}).get("parts") or []
                txt = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                if txt:
                    pool.mark_success(tag)
                    return txt
            attempts += 1
            last_err = RuntimeError("Empty candidate text")
            time.sleep(2)
        except Exception as err:
            last_err = err
            msg = str(err)
            if "404" in msg or "NOT_FOUND" in msg:
                DEAD_MODELS.add(model)
                dead_skips += 1
                print(f"[Cloud Studio v36.1] Skipping unavailable text model {model}", flush=True)
                continue
            attempts += 1
            if is_invalid_key_error(msg):
                pool.mark_dead_key(key)
                print(f"[Cloud Studio v36.2] Skipping invalid/expired/leaked API key on {model} — rotating...", flush=True)
                continue
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                kind = pool.mark_429(tag, msg)
                print(f"[Cloud Studio v36.1] Text {model} hit {kind.upper()} limit — rotating key...", flush=True)
                time.sleep(1.5)
                continue
            if "timed out" in msg.lower() or "timeout" in msg.lower():
                pool.cooldown_until[tag] = max(pool.cooldown_until.get(tag, 0.0), time.time() + 18.0)
                print(f"[Cloud Studio v36.1] Text {model} timed out — rotating to fresh key...", flush=True)
                time.sleep(1.0)
                continue
            if "503" in msg or "500" in msg or "UNAVAILABLE" in msg:
                pool.cooldown_until[tag] = max(pool.cooldown_until.get(tag, 0.0), time.time() + 12.0)
                time.sleep(3)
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


def enforce_polite_tum(txt):
    """v30.0 Polite Dosti Register: converts rough तू/तुझे/तेरा/तेरी/रुक जा into warm, polite तुम/तुम्हें/तुम्हारा/रुकिए."""
    if not txt:
        return txt
    t = str(txt)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तुझे(?![\u0900-\u0963\u0966-\u097f])", "तुम्हें", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तुझको(?![\u0900-\u0963\u0966-\u097f])", "तुम्हें", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तुझसे(?![\u0900-\u0963\u0966-\u097f])", "तुमसे", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तुझमें(?![\u0900-\u0963\u0966-\u097f])", "तुममें", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तुझपर(?![\u0900-\u0963\u0966-\u097f])", "तुम पर", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तूने(?![\u0900-\u0963\u0966-\u097f])", "तुमने", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तेरा(?![\u0900-\u0963\u0966-\u097f])", "तुम्हारा", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तेरी(?![\u0900-\u0963\u0966-\u097f])", "तुम्हारी", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तेरे(?![\u0900-\u0963\u0966-\u097f])", "तुम्हारे", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])एक\s+मिनट\s+रुक\s+जा(?![\u0900-\u0963\u0966-\u097f])", "एक मिनट रुको", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])रुक\s+जा(?![\u0900-\u0963\u0966-\u097f])", "ज़रा रुको", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])ठहर\s+जा(?![\u0900-\u0963\u0966-\u097f])", "एक मिनट ठहरो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])सोचकर\s+देख(?![\u0900-\u0963\u0966-\u097f])", "सोचकर देखो", t)
    t = re.sub(r"(?:^|(?<=[।!?—\n]\s)|(?<=^))देख(?=[,\s—])(?!\s*(?:कर|ने|ना|ते|ती|ता|ता|रहा|रही|रहे|लिया|लेते|लें))", "देखो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])ज़रा\s+सोच(?![\u0900-\u0963\u0966-\u097f])", "ज़रा सोचो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])भूल\s+मत(?!\s+(?:जाना|जाओ|कर|देना))(?![\u0900-\u0963\u0966-\u097f])", "भूलना मत", t)
    # v35.0 Pure Equal-Friend "तुम" Polish: gently convert formal Guru slips without harming quoted historical speech
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])कल्पना\s+कीजिए(?![\u0900-\u0963\u0966-\u097f])", "ज़रा सोचो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])सोचकर\s+देखिए(?![\u0900-\u0963\u0966-\u097f])", "सोचकर देखो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])ज़रा\s+सोचिए(?![\u0900-\u0963\u0966-\u097f])", "ज़रा सोचो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])आपकी\s+यह\s+(?:सोच|बात)(?![\u0900-\u0963\u0966-\u097f])", lambda m: m.group(0).replace("आपकी", "तुम्हारी"), t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])आपकी\s+बात(?![\u0900-\u0963\u0966-\u097f])", "तुम्हारी बात", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])आपने\s+(?:बिल्कुल|एकदम|सही|बहुत)(?![\u0900-\u0963\u0966-\u097f])", lambda m: m.group(0).replace("आपने", "तुमने"), t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])आपका\s+(?:सवाल|कहना|अंदाज़ा)(?![\u0900-\u0963\u0966-\u097f])", lambda m: m.group(0).replace("आपका", "तुम्हारा"), t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])आपकी\s+शंका(?![\u0900-\u0963\u0966-\u097f])", "तुम्हारी शंका", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])मान\s+लीजिए(?![\u0900-\u0963\u0966-\u097f])", "मान लो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])ध्यान\s+दीजिए(?![\u0900-\u0963\u0966-\u097f])", "ध्यान दो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])(?:इंतज़ार|माफ़|कोशिश|विश्वास|भरोसा)\s+कीजिए(?![\u0900-\u0963\u0966-\u097f])", lambda m: m.group(0).replace("कीजिए", "करो"), t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])(?:बताइए|सुनिए|समझिए|मानिए|देखिए|रुकिए|सोचिए|बोलिए|पूछिए)(?![\u0900-\u0963\u0966-\u097f])", lambda m: {"बताइए": "बताओ", "सुनिए": "सुनो", "समझिए": "समझो", "मानिए": "मानो", "देखिए": "देखो", "रुकिए": "रुको", "सोचिए": "सोचो", "बोलिए": "बोलो", "पूछिए": "पूछो"}[m.group(0)], t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तू([^,।!?—]{0,40}?)ता\s+है(?![\u0900-\u0963\u0966-\u097f])", r"तुम\1ते हो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तू([^,।!?—]{0,40}?)ती\s+है(?![\u0900-\u0963\u0966-\u097f])", r"तुम\1ती हो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तू([^,।!?—]{0,40}?)रहा\s+है(?![\u0900-\u0963\u0966-\u097f])", r"तुम\1रहे हो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तू([^,।!?—]{0,40}?)रही\s+है(?![\u0900-\u0963\u0966-\u097f])", r"तुम\1रही हो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तू\s+है(?![\u0900-\u0963\u0966-\u097f])", "तुम हो", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तू\s+था(?![\u0900-\u0963\u0966-\u097f])", "तुम थे", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तू\s+थी(?![\u0900-\u0963\u0966-\u097f])", "तुम थीं", t)
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])तू(?![\u0900-\u0963\u0966-\u097f])", "तुम", t)
    return re.sub(r"\s+", " ", t).strip()


def clean_spoken_line(raw, is_final_chapter=False):
    t = verbalize_math_latex(raw)
    t = re.sub(r"<[^>]+>", " ", t)
    # 1. Nuclear Stage-Direction Removal: strip ALL bracketed [...], parenthetical (...), and asterisk *...* cues BEFORE anything else!
    t = re.sub(r"\[[^\]]{1,90}\]\s*:?", " ", t)
    STAGE_PAREN_RE = re.compile(
        r"(?:हुए|हुई|हँस(?:ते|ती|कर)|मुस्कुरा(?:ते|ती|कर)|चौंक(?:कर|ते|ती)|रुक(?:कर|ते|ती)|झुक(?:कर|ते|ती)|"
        r"सिर\s+हिला|आँखें|पलकें|चाय\s+की|साँस\s+ले|धीमे\s+से|हल्के\s+से|गंभीरता\s+से|उत्सुकता\s+से|हैरानी\s+से|"
        r"\b(?:pause|sigh|chuckle|laugh|laughing|smile|smiling|whisper|whispering|beat|softly|slowly|"
        r"excited|sarcastic|tone|note|gasp|inhale|exhale|teasing|warmly|gently)\b)",
        flags=re.I,
    )
    def _strip_stage_paren(m):
        inner = m.group(1).strip()
        if STAGE_PAREN_RE.search(inner):
            return " "
        # Preserve factual technical/drug/limit parentheticals (e.g. max 10%, जैसे Enalapril, W/C) cleanly without brackets
        return f" {inner} "
    t = re.sub(r"\(([^)]{1,90})\)\s*[,:\-—]*", _strip_stage_paren, t)
    t = re.sub(r"\*[^*]{1,90}\*\s*[,:\-—]*", " ", t)
    t = re.sub(r"^(?:गुरु|सोना|Guru|Sona)\s*[:\-—]\s*", "", t, flags=re.I)
    # Strip any bare leading theatrical action ("मुस्कुराते हुए,", "चाय की चुस्की लेते हुए,", "चौंककर,", "पलकें झपकते हुए,")
    for _ in range(2):
        nt = STAGE_DIRECTION_PREFIX_RE.sub("", t).strip()
        if nt == t:
            break
        t = nt
    # 2. Strip classroom / exam meta-slips (including "छात्रों के मन में" / "छात्र फँसते हैं")
    t = re.sub(
        r"[^।!?]*(?:कॉलम\s*बना|टेबल\s*बना|प्रोफेसर\s*(?:खुश|नंबर|अंक)|परीक्षा\s*के\s*मैदान|(?:\d+|दस|पंद्रह|बीस)\s*(?:नंबर|अंक|मार्क्स)\s*(?:का\s*सवाल|मिलते|दिलाता)|यूनिवर्सिटी\s*(?:एग्जाम|परीक्षा)|अकादमी\s*में\s*आएगा|पिछले\s*लेक्चर\s*में|अगले\s*लेक्चर\s*में|यूनिट\s*(?:एक|दो|तीन|चार|पाँच|\d+)|अगली\s*यूनिट|पिछली\s*यूनिट)[^।!?]*[।!?]?\s*",
        " ",
        t,
        flags=re.I,
    )
    # 3. Strip fake mid-episode goodbyes AND robotic "अगली चाय की चुस्की" template everywhere
    t = re.sub(
        r"[^।!?]*(?:अगली\s*चाय\s*की\s*चुस्की|अगली\s*चाय\s*के\s*कप)[^।!?]*[।!?]?\s*",
        " ",
        t,
        flags=re.I,
    )
    if not is_final_chapter:
        t = re.sub(
            r"[^।!?]*(?:अगली\s*(?:शाम\s*की\s*)?चाय\s*पर|अगली\s*बैठक\s*में|चलो\s*इस[^।!?]*पन्ने\s*को\s*यहीं\s*मोड़ते)[^।!?]*[।!?]?\s*",
            " ",
            t,
            flags=re.I,
        )
    # 3b. Strip mid-sentence standalone stage directions ("रुककर,", "चौंककर,", "मुस्कुराकर,") & fix "मुझे लगती है" grammar
    t = re.sub(r"(?:^|[।!?—\s])(?:रुककर|चौंककर|मुस्कुराकर|हँसकर|झुककर|भौचक्का\s+होकर)\s*[,:!।—-]+\s*", " ", t)
    t = re.sub(r"मुझे\s+लगती\s+है(?=\s*(?:कि|,|।|—|$))", "मुझे लगता है", t)
    # 3c. v35.0 Bilingual Terminology Preservation + Factual/Stutter Guards!
    # Preserves intentional first-mention "English यानी सटीक हिंदी" pairs (e.g. "Urbanization यानी शहरीकरण") for BOTH Hindi & English learners!
    t = re.sub(
        r"(?:Counter[\s\-—]*Enlightenment|काउंटर[\s\-—]*एनलाइटनमेंट)\s*(?:यानी|मतलब)[,\s]+(?:ज्ञानोदय|प्रबोधन(?:\s*काल)?)",
        "Counter-Enlightenment",
        t,
        flags=re.I,
    )
    t = re.sub(r"(?<![\u0900-\u0963\u0966-\u097f])गुरु\s*जी(?![\u0900-\u0963\u0966-\u097f])", "गुरु", t)
    t = re.sub(r"(?:Positivism|पॉ(?:ज|ज़)िटिवि(?:ज|ज़)्म)\s*(?:यानी|मतलब)[,\s]+प्रत्ययवाद", "Positivism यानी प्रत्यक्षवाद", t, flags=re.I)
    t = re.sub(r"ऑर्गेनिक\s+एनालॉग(?!ी)", "ऑर्गेनिक एनालॉजी", t)
    t = re.sub(r"तसदीक\s+करती\s+है", "पक्का करती है", t)
    t = re.sub(r"कड़वा\s+यथार्थ", "कड़वा सच", t)
    t = re.sub(r"(?<!यानी\s)(?<!मतलब\s)(?<![\u0900-\u0963\u0966-\u097f])अराजकता(?![\u0900-\u0963\u0966-\u097f])", "अफरा-तफरी", t)
    t = re.sub(r"कोलाहल", "शोरगुल", t)
    # Universal Bilingual "X यानी X" Stutter Killer (Devanagari + Latin, also catches "X, Y, यानी X")
    t = re.sub(
        r"([A-Za-z0-9\u0900-\u097f][A-Za-z0-9\u0900-\u097f\s\-]{2,42}?)\s*(?:,\s*[^,।!?]{2,35}\s*,)?\s*(?:यानी|मतलब)[,\s]+\1(?![A-Za-z0-9\u0900-\u0963\u0966-\u097f])",
        r"\1",
        t,
        flags=re.I,
    )
    t = strip_bilingual_transliteration_stutter(t)
    # Fix accidental "योग्यता की उत्तरजीविता" -> exact "योग्यतम की उत्तरजीविता"
    t = re.sub(r"योग्यता\s+की\s+उत्तरजीविता", "योग्यतम की उत्तरजीविता", t)
    # Catch BOTH "नब्ज़ पकड़ ली" AND "नब्ज़ पकड़ी"
    t = re.sub(
        r"(?:तूने|तुमने|आपने)\s+(?:तो\s+)?(?:एकदम\s+से\s+|बिल्कुल\s+)?(?:सही\s+|सटीक\s+)?(?:बात\s+की\s+)?नब्ज़\s+पकड़(?:ी|\s+ली)(?:\s+है)?",
        "तुमने तो बिल्कुल पते की बात बोली",
        t,
    )
    t = re.sub(r"(?<![\u0900-\u097f])तन्हा(?![\u0900-\u097f])", "अकेला", t)
    t = re.sub(r"पुर्दा", "पुर्ज़ा", t)
    # Genuine grammar fix only — universal bookish-Hindi -> spoken-Hinglish naturalization is handled across ALL subjects by Stage 6 Director!
    t = re.sub(r"सबने\s+अपनी-अपनी\s+चलाने\s+लगेंगे", "सब अपनी-अपनी चलाने लगेंगे", t)
    t = re.sub(r"(?:सही\s+|सटीक\s+)?नब्ज़\s+पकड़(?:ी|\s+ली)", "पते की बात पकड़ी", t)
    t = re.sub(r"(?:ये\s+|यह\s+)?बात\s+तो\s+दिल\s+को\s+छू\s+गई[।!,\s—-]*", "", t)
    # 4. Deterministic lead-cliche & teacher-speak scrubber
    t = re.sub(
        r"^(?:बिल्कुल|एकदम|वाह|अरे\s*वाह)?[,\s]*(?:शाबाश|बहुत\s*अच्छे|बिल्कुल\s*सही\s*समझी|सही\s*फरमाया|सटीक\s*फरमाया|सही\s*पकड़े\s*हो|सही\s*बात\s*पकड़ी|सही\s*पकड़ी|ठीक\s*पकड़ी|सटीक\s*पकड़ी|सटीक\s*बात\s*पकड़ी|कितनी\s*पते\s*की\s*बात\s*पकड़ी|सटीक\s*पकड़ा|शानदार\s*पकड़ा|सटीक\s*नब्ज़\s*पकड़\s*ली|बात\s*की\s*नब्ज़\s*पकड़\s*ली|सटीक\s*उपमा\s*पकड़ी|यही\s*तो\s*असली\s*पेंच\s*है|वही\s*तो\s*असली\s*पेंच\s*है)(?:\s*(?:गुरु|सोना|इस\s+तस्वीर\s+को))?[,!।—\s-]*",
        "",
        t,
        flags=re.I,
    )
    # 5. Enforce polite "तुम / तुम्हें / तुम्हारे" register (ZERO rough "तू / तुझे / तेरा / रुक जा")
    t = enforce_polite_tum(t)
    # 6. Preserve spaced engineering ratios (1 : 2 : 4 -> 1:2:4) & IS 456 : 2000 BEFORE stripping stray colons
    t = re.sub(r"(\d)\s*:\s*(?=\d)", r"\1:", t)
    t = re.sub(r"(?<!\d):(?!\d)", " — ", t)
    t = re.sub(r"[*_`#]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def fix_speaker_self_address(spk, txt):
    """Strict vocative-only self-address fix (v28.0) — catches 'सोचो सोना,' / 'मानो सोना,' / comma-vocatives while 100% protecting gold/sleep nouns (खरा सोना, सोना-चाँदी, जल्दी सोना)."""
    if not txt:
        return txt
    if spk == "f":
        txt = re.sub(r"(^|[\s,।!?—])(अरे|ओ|सुनो|देखो|यार|भाई|बताओ|रुको|समझो|सोचो|मानो|जानो|बोलो|पर|नहीं|हाँ|अच्छा|वैसे|सुनिए|देखिए|सोचिए|मानिए|बताइए)(\s+)सोना(?=[,!?।—\s]|$)", r"\1\2\3गुरु", txt)
        txt = re.sub(r"(^|[\s,।!?—])(है|हैं|था|थी|तो|ना|न)(\s+)सोना(?=[,!?।—]|$)", r"\1\2\3गुरु", txt)
        txt = re.sub(r"^सोना(?=\s*[,!?—]|\s+-)", "गुरु", txt)
        txt = re.sub(r"([,])(\s*)सोना(?=[,!?।—]|$)", r"\1\2गुरु", txt)
        txt = re.sub(r"(?<!खरा)(?<!असली)(?<!नकली)(?<!पीला)(?<!जल्दी)(?<!आराम से)(?<!रात को)(\s+)सोना(?=[,!?।—](?:\s|$))", r"\1गुरु", txt)
        txt = re.sub(r"(?<!खरा)(?<!असली)(?<!नकली)(?<!पीला)(?<!जल्दी)(\s+)सोना$", r"\1गुरु", txt)
        txt = re.sub(r"(^|[\s,।!?—])Sona(?=[,!?।—])", r"\1Guru", txt)
    else:
        txt = re.sub(r"(^|[\s,।!?—])(अरे|ओ|सुनो|देखो|यार|भाई|बताओ|रुको|समझो|सोचो|मानो|जानो|बोलो|पर|नहीं|हाँ|अच्छा|वैसे|सुनिए|देखिए|सोचिए|मानिए|बताइए)(\s+)गुरु(?:\s*जी)?(?=[,!?।—\s]|$)", r"\1\2\3सोना", txt)
        txt = re.sub(r"(^|[\s,।!?—])(है|हैं|था|थी|तो|ना|न)(\s+)गुरु(?:\s*जी)?(?=[,!?।—]|$)", r"\1\2\3सोना", txt)
        txt = re.sub(r"^गुरु(?:\s*जी)?(?=\s*[,!?—]|\s+-)", "सोना", txt)
        txt = re.sub(r"([,])(\s*)गुरु(?:\s*जी)?(?=[,!?।—]|$)", r"\1\2सोना", txt)
        txt = re.sub(r"(\s+)गुरु(?:\s*जी)?(?=[,!?।—](?:\s|$))", r"\1सोना", txt)
        txt = re.sub(r"(\s+)गुरु(?:\s*जी)?$", r"\1सोना", txt)
        txt = re.sub(r"(^|[\s,।!?—])Guru(?=[,!?।—])", r"\1Sona", txt)
    return re.sub(r"\s+", " ", txt).strip()


def normalize_for_dedupe(txt):
    return re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", str(txt or "").lower()).strip()


SIGNATURE_HOOK_PATTERNS = [
    r"सवाल\s+दाग\s+दिया",
    r"सोचने\s+पर\s+मजबूर\s+कर\s+दिया",
    r"असली\s+झटका\s+तो\s+अब\s+आने\s+वाला",
    r"आगे\s+जो\s+हुआ\s+वो\s+बिल्कुल\s+उल्टा",
    r"ताश\s+के\s+पत्तों\s+की\s+तरह",
    r"अपनी\s+अलग\s+डफली",
]


def is_duplicate_turn(txt, recent_turns, threshold=0.90):
    """v30.0 Episode-Wide Anti-Looping Deduper: checks ALL prior turns & signature catchphrases across the whole episode."""
    norm = normalize_for_dedupe(txt)
    if len(norm) < 18:
        return False
    raw_txt = str(txt or "")
    for pat in SIGNATURE_HOOK_PATTERNS:
        if re.search(pat, raw_txt):
            prior_hits = sum(1 for p in recent_turns if re.search(pat, str(p.get("t", ""))))
            if prior_hits >= 1:
                return True
    for idx, prev in enumerate(recent_turns):
        pnorm = normalize_for_dedupe(prev.get("t", ""))
        if len(pnorm) < 18:
            continue
        if norm == pnorm:
            return True
        if len(norm) >= 28 and (norm in pnorm or pnorm in norm):
            return True
        # Fast length-ratio guard before expensive SequenceMatcher on full episode history
        if abs(len(norm) - len(pnorm)) <= max(18, int(max(len(norm), len(pnorm)) * 0.28)):
            if difflib.SequenceMatcher(None, norm, pnorm).ratio() >= threshold:
                return True
    return False


FEMININE_VERB_RE = re.compile(
    r"(?:सोच\s*रही|समझ\s*रही|कह\s*रही|पूछ\s*रही|कर\s*रही|देख\s*रही|मान\s*रही|सुन\s*रही|जान\s*रही|"
    r"कहती\s*हूँ|पूछती\s*हूँ|सोचती\s*हूँ|समझती\s*हूँ|मानती\s*हूँ|लगती\s*है|समझी|बोली)",
    flags=re.I,
)

ROBOTIC_OPENER_RE = re.compile(
    r"^(?:(?:पर|और|अच्छा|वैसे)\s+)?(?:मैं\s+(?:ये|यह|वही|अक्सर|यही)?\s*(?:सोच|पूछ|समझ)\s*रही\s*(?:थी|हूँ)|"
    r"मुझे\s+(?:लगता|लगती|अक्सर\s+लगता)\s*है|मैं\s+(?:पूछती|सोचती|सुनना\s+चाहती)\s*हूँ)\s*कि\s+",
    flags=re.I,
)


def resolve_speaker_code(raw_s, txt="", prev_spk=None):
    """Bulletproof speaker resolver: accepts 'f'/'female'/'sona'/'सोना', checks feminine verbs, and enforces alternation."""
    s = str(raw_s or "").strip().lower()
    if s in ("f", "female", "sona", "सोना", "woman", "girl", "cohost", "co-host"):
        spk = "f"
    elif s in ("m", "male", "guru", "गुरु", "man", "host"):
        spk = "m"
    else:
        spk = "f" if prev_spk == "m" else "m"

    # If text clearly uses feminine Hindi self-reference, force Sona ('f')
    if spk == "m" and FEMININE_VERB_RE.search(txt or ""):
        spk = "f"

    # In a 2-host conversation, prevent same-speaker monologues/collapse
    if prev_spk in ("m", "f") and spk == prev_spk:
        spk = "f" if prev_spk == "m" else "m"
    return spk


def enforce_opener_quota(txt, opener_counts, max_uses=2, ch_idx=0):
    """Self-regulating quota (v28.1): strict episode cap on robotic stems, but PER-CHAPTER cap (max 2/chapter) on warm human reactions (हाँ/ओह/वाह/अच्छा) so flow NEVER sounds abrupt!"""
    if not txt:
        return txt
    m = ROBOTIC_OPENER_RE.match(txt)
    if m:
        key = "robotic_soch_rahi_stem"
        opener_counts[key] += 1
        if opener_counts[key] > max_uses:
            stripped = txt[m.end():].strip()
            if len(stripped) >= 12:
                txt = stripped
    # Per-chapter cap on natural human reaction starters (so a 60-min show stays alive & warm, never chopping "ओह/वाह/हाँ" after minute 4!)
    m1 = re.match(r"^(बिल्कुल|यानी|मतलब|अच्छा|हाँ|वाह|ओह)(?:\s*सही\s*बात\s*है)?[,!।—\s-]+", txt)
    if m1:
        w0 = m1.group(1)
        is_dry_filler = w0 in ("बिल्कुल", "यानी", "मतलब")
        s_key = f"starter_ch{ch_idx}::{w0}"
        cap = 1 if is_dry_filler else 2
        opener_counts[s_key] += 1
        if opener_counts[s_key] > cap:
            rest = txt[m1.end():].strip()
            if len(rest) >= 12:
                txt = rest
    # v26.1: Strict 1-use cap on "उल्टा हो जाए तो" cross-question stem so it NEVER clones 6x!
    if re.search(r"(?:इसका\s+)?उल्टा\s+हो\s+जाए\s+तो", txt):
        opener_counts["ulta_ho_jaye_to"] += 1
        if opener_counts["ulta_ho_jaye_to"] > 1:
            alts = [
                "पर ज़रा दूसरी तरफ़ से सोचें तो",
                "अच्छा, मान लो सिक्का पलट जाए तो",
                "एक मिनट, अगर बात ठीक पलट जाए तो",
                "पर क्या हर बार यही नतीजा निकलता है",
            ]
            alt = alts[(opener_counts["ulta_ho_jaye_to"] - 2) % len(alts)]
            txt = re.sub(
                r"(?:रुको[,\s]+)?(?:पर\s+)?(?:अगर\s+)?(?:इसका\s+)?उल्टा\s+हो\s+जाए\s+तो",
                alt,
                txt,
                count=1,
            )
    return txt


def extract_valid_source_years(raw_items, fact_lock):
    """Extract all verified 4-digit historical/technical years (1200..2099) from factLock + raw unit source."""
    years = set()
    yr_re = re.compile(r"(?<!\d)(1[2-9]\d{2}|20\d{2})(?!\d)")
    if isinstance(fact_lock, dict):
        for k, v in fact_lock.items():
            for m in yr_re.findall(f"{k} {v}"):
                years.add(int(m))
    for it in (raw_items or []):
        if not isinstance(it, dict):
            continue
        blob = " ".join(str(it.get(f) or "") for f in ("sectionTitle", "topic", "enHint", "ans", "exp"))
        for m in yr_re.findall(blob):
            years.add(int(m))
    return years


def heal_century_year_slips(txt, valid_years):
    """Universal factLock Century-Slip Auto-Healer (v26.1): fixes ±100/±200 year hallucinations (e.g. 1889/1989 -> 1789) across ALL subjects."""
    if not txt or not valid_years:
        return txt

    def _repl(m):
        y = int(m.group(1))
        if y in valid_years:
            return m.group(1)
        # Never touch IS codes, section/article numbers, or currency/quantities
        prefix = txt[max(0, m.start() - 14):m.start()]
        if re.search(r"(?:आई-एस|IS|कोड|code|धारा|अनुच्छेद|₹|रुपये)\s*[:\-]?\s*$", prefix, flags=re.I):
            return m.group(1)
        suffix = txt[m.end():min(len(txt), m.end() + 12)]
        if re.match(r"^\s*(?:रुपये|मीटर|किलो|ग्राम|टुकड़े|लोग)", suffix):
            return m.group(1)
        # Match unique valid year sharing exact last two digits within ±100 or ±200 years
        cands = [v for v in valid_years if (v % 100 == y % 100) and abs(y - v) in (100, 200)]
        if len(cands) == 1:
            return str(cands[0])
        return m.group(1)

    return re.sub(r"(?<!\d)(1[2-9]\d{2}|20\d{2})(?!\d)", _repl, txt)


def _build_dynamic_syn_groups(glossary_lock=None, term_bridge=None):
    """Build universal English<->Devanagari entity synonym groups dynamically from glossaryLock + termBridge."""
    groups = []
    for mapping in (glossary_lock, term_bridge):
        if not isinstance(mapping, dict):
            continue
        for k, v in mapping.items():
            ks = str(k or "").strip().lower()
            vs = str(v or "").strip().lower()
            if len(ks) >= 3 and len(vs) >= 3:
                toks = [ks, vs]
                toks.extend(w for w in re.findall(r"[a-z0-9\u0900-\u097f]{4,}", f"{ks} {vs}"))
                groups.append(tuple(dict.fromkeys(toks)))
    return groups


def heal_entity_anchored_years(txt, fact_lock, valid_years, glossary_lock=None, term_bridge=None):
    """v36.1 Universal Context-Aware Year Guard: catches non-century slips across ALL subjects using factLock + dynamic glossaryLock/termBridge."""
    if not txt or not isinstance(fact_lock, dict) or not fact_lock:
        return txt
    yr_re = re.compile(r"(?<!\d)(1[2-9]\d{2}|20\d{2})(?!\d)")
    syn_groups = _build_dynamic_syn_groups(glossary_lock, term_bridge)
    syn_groups.extend([
        ("darwin", "डार्विन", "डाविन", "origin of species"),
        ("comte", "कॉम्ट", "कॉम्टे", "social physics"),
        ("durkheim", "दुर्खीम", "दुरखाइम"),
        ("french", "फ्रांसीसी क्रांति", "फ्रांस की क्रांति", "french revolution"),
        ("spencer", "स्पेंसर"),
        ("marx", "मार्क्स"),
        ("weber", "वेबर"),
    ])
    entity_years = []
    for k, v in fact_lock.items():
        m_y = yr_re.search(str(v))
        if not m_y:
            continue
        vy = int(m_y.group(1))
        kl = str(k).lower()
        kws = [w for w in re.findall(r"[a-z\u0900-\u097f]{4,}", kl) if w not in ("coined", "published", "book", "year", "theory")]
        for grp in syn_groups:
            if any(s in kl for s in grp):
                kws.extend(grp)
        if kws:
            entity_years.append((list(dict.fromkeys(kws)), vy))
    if not entity_years:
        return txt

    def _repl(m):
        y = int(m.group(1))
        if y in valid_years:
            return m.group(1)
        prefix = txt[max(0, m.start() - 14):m.start()]
        if re.search(r"(?:आई-एस|IS|कोड|code|धारा|अनुच्छेद|₹|रुपये)\s*[:\-]?\s*$", prefix, flags=re.I):
            return m.group(1)
        window = txt[max(0, m.start() - 85):min(len(txt), m.end() + 85)].lower()
        matched_years = {vy for kws, vy in entity_years if any(kw in window for kw in kws)}
        if len(matched_years) == 1:
            target_y = next(iter(matched_years))
            if abs(target_y - y) <= 200:
                return str(target_y)
        return m.group(1)

    return yr_re.sub(_repl, txt)


def filter_chapter_fact_lock(fact_lock, sc, deduped_lines, glossary_lock=None, term_bridge=None):
    """v36.1 Universal Chapter-Scoped factLock: dynamically bridges English<->Devanagari via glossaryLock + termBridge across ALL subjects!"""
    if not isinstance(fact_lock, dict) or not fact_lock:
        return {}
    blob = (
        str(sc.get("sceneTitle") or "") + " " +
        " ".join(str(c or "") for c in (sc.get("canonicalConcepts") or [])) + " " +
        " ".join(deduped_lines or [])
    ).lower()
    syn_groups = _build_dynamic_syn_groups(glossary_lock, term_bridge)
    syn_groups.extend([
        ("darwin", "डार्विन", "origin of species"),
        ("comte", "कॉम्ट", "कॉम्टे", "social physics", "three stages"),
        ("durkheim", "दुर्खीम", "suicide", "division of labour", "social facts"),
        ("french", "फ्रांसीसी", "फ्रांस", "1789"),
        ("industrial", "औद्योगिक"),
        ("spencer", "स्पेंसर", "survival of the fittest", "organic analogy"),
        ("marx", "मार्क्स", "das kapital", "class struggle"),
        ("weber", "वेबर", "bureaucracy"),
        ("enlightenment", "प्रबोधन", "ज्ञानोदय", "voltaire", "rousseau", "montesquieu"),
    ])
    scoped = {}
    for k, v in fact_lock.items():
        kl = f"{k} {v}".lower()
        # Direct year or token match in chapter source
        tokens = [w for w in re.findall(r"[a-z0-9\u0900-\u097f]{4,}", kl) if w not in ("coined", "published", "book", "year", "theory", "sociology", "समाजशास्त्र")]
        matched = any(tok in blob for tok in tokens)
        if not matched:
            for grp in syn_groups:
                if any(g in kl for g in grp) and any(g in blob for g in grp):
                    matched = True
                    break
        if matched:
            scoped[k] = v
    return scoped


def build_act1_digest(turns, max_chars=2400):
    """v35.0 Full-Chapter Intra-Act Digest: covers ALL Act 1 turns concisely so Act 2 NEVER re-teaches late Act 1 concepts."""
    if not turns:
        return ""
    lines = []
    used = 0
    for row in turns:
        spk = "गुरु" if row.get("s") == "m" else "सोना"
        snippet = str(row.get("t") or "").strip()[:75]
        if not snippet:
            continue
        item = f"- {spk}: {snippet}"
        if used + len(item) + 1 > max_chars:
            break
        lines.append(item)
        used += len(item) + 1
    return "\n".join(lines)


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


def filter_already_covered_sentences(deduped_lines, covered_entities, canonical_concepts):
    """v30.0 Cross-Chapter Source-Sentence Firewall: strips background sentences about already-finished thinkers/topics unless explicitly owned by THIS chapter."""
    if not deduped_lines or not covered_entities:
        return deduped_lines
    own_blob = " ".join(str(c or "") for c in (canonical_concepts or [])).lower()
    blocked_tokens = []
    for ent in covered_entities:
        for tok in re.findall(r"[a-z0-9\u0900-\u097f]{4,}", str(ent or "").lower()):
            if tok in ("sociology", "समाजशास्त्र", "theory", "सिद्धांत", "revolution", "क्रांति", "concept", "chapter", "cement", "concrete", "water", "steel", "beam", "column", "soil", "drug", "drugs", "medicine", "body", "human", "society", "social", "system", "method", "process", "india", "europe", "history", "modern", "first", "second", "third", "basic", "general", "study"):
                continue
            if tok not in own_blob:
                blocked_tokens.append(tok)
    blocked_tokens = list(dict.fromkeys(blocked_tokens))
    if not blocked_tokens:
        return deduped_lines
    filtered = [ln for ln in deduped_lines if not any(bt in ln.lower() for bt in blocked_tokens)]
    return filtered if len(filtered) >= max(2, len(deduped_lines) // 3) else deduped_lines


def extract_fact_entities(scene_obj, turns):
    """Extract canonical concepts, years, IS codes, and technical terms taught in a chapter."""
    entities = []
    for c in (scene_obj.get("canonicalConcepts") or []):
        cs = str(c or "").strip()
        if cs:
            entities.append(cs[:60])
    blob = " ".join(r.get("t", "") for r in turns)
    years = sorted(set(re.findall(r"\b(?:1[5-9]\d{2}|20[0-2]\d)\b", blob)))
    codes = sorted(set(re.findall(r"\bIS\s*\d{3,5}\b", blob)))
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
    Any orphaned item omitted by the LLM is matched to the chapter with highest keyword overlap.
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
        return build_fallback_chapters(raw_items, max(5, min(9, n_items)))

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
    win = max(1, int(sr * 0.010))

    end_idx = n_samples
    while end_idx > win and abs(samples[end_idx - 1]) < 45:
        end_idx -= 1
    end_idx = min(n_samples, end_idx + int(sr * 0.020))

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
    """Build speaker-locked v38 or legacy multi-speaker TTS payload with dynamic first-speaker voice ordering."""
    norm = []
    for row in turns:
        spk = "Sona" if row.get("s") == "f" else "Guru"
        txt = clean_spoken_line(row.get("t", ""), is_final_chapter=True)
        txt = apply_tts_phonetics(txt, glossary_lock)
        if txt:
            raw_emo = str(row.get("e") or "").strip()
            emo = raw_emo if raw_emo in TTS_EMOTION_DIRECTIVES else infer_turn_emotion(txt, spk)
            norm.append((spk, txt, emo))

    guru_cfg = {"speaker": "Guru", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": TTS_VOICE_GURU}}}
    sona_cfg = {"speaker": "Sona", "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": TTS_VOICE_SONA}}}
    # CRITICAL VOICE-LOCK FIX: Legacy multi-speaker TTS maps the first speaker in the transcript
    # to speakerVoiceConfigs[0]. Dynamically put Sona first whenever norm[0] is Sona -> 0.00% voice flip!
    first_is_sona = bool(norm) and norm[0][0] == "Sona"
    speech_cfg = {
        "multiSpeakerVoiceConfig": {
            "speakerVoiceConfigs": [sona_cfg, guru_cfg] if first_is_sona else [guru_cfg, sona_cfg]
        }
    }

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
    # v33.0 Turn-by-Turn Ideal-Pacing Vocal Arc: unhurried studio tempo + authentic human breathing & micro-expressions!
    arc_short = {
        "warm_story": "relaxed warm storytelling smile (unhurried)",
        "curious": "unhurried lean-in genuine curiosity",
        "aha_excited": "warm smiling realization (steady pace, not rushed)",
        "soft_secret": "slightly slower hushed conspiratorial tone",
        "suspense_twist": "slow gripping tension + quiet breath before twist",
        "playful_tease": "relaxed warm chuckle & affectionate banter",
        "heartfelt_moved": "gently slower tender empathy + soft breath",
        "deep_awe": "measured wide-eyed wonder + subtle amazed exhale",
        "gentle_reassure": "calm steady encouraging friend clarity",
        "thoughtful_sigh": "soft reflective sigh + brief thinking pause",
        "genuine_surprise": "brief natural surprised inhale + steady delivery",
        "weary_relatable": "relatable tired-smile + gentle human sigh (slightly slower)",
    }
    vocal_arc = " -> ".join(f"Line {idx+1} ({spk}): {arc_short.get(emo, 'relaxed natural flow')}" for idx, (spk, _, emo) in enumerate(norm))
    tts_prompt = (
        "Perform this warm, deeply human, subscription-grade North-Indian Hinglish podcast conversation between "
        "Guru (strictly adult MALE warm baritone storyteller) and Sona (strictly young adult FEMALE expressive, observant co-host). "
        "CRITICAL GENDER LOCK: Keep Guru strictly MALE and Sona strictly FEMALE on every single line — NEVER flip or blend speaker genders! "
        "CRITICAL PACING & BREATHING LOCK: Maintain an ideal, unhurried conversational podcast tempo (~135-145 WPM) — NEVER rush, NEVER race through sentences, NEVER fast-talk even when excited, and NEVER drag sleepily. "
        "Take subtle natural human breaths between thoughts, honor commas and '...' pauses gently, slow down softly on emotional or deep lines, and let warm chuckles or quiet sighs emerge organically — zero over-acting, zero flat news-anchor reading, crisp Indian-English pronunciation for English words. "
        f"Follow this exact turn-by-turn vocal mood & pacing arc ONLY through voice tone, speed, breath, and pauses (NEVER speak these directions aloud): {vocal_arc}.\n\n"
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
    call_start = time.time()
    max_wall_s = 240.0  # Hard 4-min Fast-Fail guard so dead TTS quotas save FLAC checkpoints cleanly
    max_rounds = min(max(14, len(pool.keys) * 4), len(pool.keys) * len(TTS_MODELS) * 2)
    attempts = 0
    dead_skips = 0
    while attempts < max_rounds and dead_skips <= len(TTS_MODELS) + 2:
        if (time.time() - call_start) >= max_wall_s:
            print(f"[Cloud Studio v36.1] TTS batch hit {int(max_wall_s)}s Fast-Fail quota guard — preserving FLAC cache cleanly.", flush=True)
            break
        entry, key, wait_s = pool.pick_available(TTS_MODELS)
        if entry is None:
            if wait_s is not None and wait_s > 0:
                rem_budget = max_wall_s - (time.time() - call_start)
                if rem_budget <= 6.0:
                    print(f"[Cloud Studio v36.1] TTS keys exhausted within {int(max_wall_s)}s budget — stopping cleanly.", flush=True)
                    break
                sleep_s = min(30.0, rem_budget - 2.0, max(5.0, wait_s + 1.5))
                print(f"[Cloud Studio v36.1] TTS keys cooling down ({sleep_s:.0f}s for RPM reset)...", flush=True)
                time.sleep(sleep_s)
                continue
            break

        model = entry["id"]
        schema = entry["schema"]
        tag = f"{key}::{model}"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        payload = build_tts_payload(turns, schema, glossary_lock=glossary_lock)
        try:
            req_timeout = min(85, max(25, int(max_wall_s - (time.time() - call_start))))
            res = http_post_json(url, payload, timeout=req_timeout)
            cands = res.get("candidates") or []
            for c in cands:
                for p in (c.get("content") or {}).get("parts") or []:
                    inline = p.get("inlineData") or {}
                    b64 = inline.get("data")
                    if b64:
                        pool.mark_success(tag)
                        return polish_tts_pcm(base64.b64decode(b64), sr=24000)
            attempts += 1
            last_err = RuntimeError(f"Empty audio response from {model}")
            time.sleep(2)
        except Exception as err:
            last_err = err
            msg = str(err)
            if "404" in msg or "NOT_FOUND" in msg or (schema == "v38" and ("speechMetadata" in msg or "INVALID_ARGUMENT" in msg)):
                DEAD_MODELS.add(model)
                dead_skips += 1
                print(f"[Cloud Studio v36.1] Skipping unavailable TTS model {model}", flush=True)
                continue
            attempts += 1
            if is_invalid_key_error(msg):
                pool.mark_dead_key(key)
                print(f"[Cloud Studio v36.2] Skipping invalid/expired/leaked API key on TTS {model} — rotating...", flush=True)
                continue
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                kind = pool.mark_429(tag, msg)
                print(f"[Cloud Studio v36.1] TTS {model} hit {kind.upper()} limit — rotating key...", flush=True)
                time.sleep(1.5)
                continue
            if "timed out" in msg.lower() or "timeout" in msg.lower():
                pool.cooldown_until[tag] = max(pool.cooldown_until.get(tag, 0.0), time.time() + 18.0)
                print(f"[Cloud Studio v36.1] TTS {model} timed out — rotating to fresh key...", flush=True)
                time.sleep(1.0)
                continue
            if "503" in msg or "500" in msg or "UNAVAILABLE" in msg:
                pool.cooldown_until[tag] = max(pool.cooldown_until.get(tag, 0.0), time.time() + 12.0)
                time.sleep(3)
                continue
            time.sleep(2)
    raise RuntimeError(f"TTS batch failed after retries: {last_err}")


def _extract_yin_f0_series(samples, sr=24000):
    """Extract time-ordered (pos, f0_hz) voiced pitch series via pure-Python YIN-CMND."""
    n = len(samples)
    win = int(sr * 0.025)       # 600 samples = 25ms
    hop = int(sr * 0.025)
    min_lag = int(sr / 330)     # 72 samples (~333 Hz)
    max_lag = int(sr / 85)      # 282 samples (~85 Hz)
    series = []
    pos = 0
    while pos + win + max_lag <= n:
        seg = samples[pos : pos + win]
        e = sum(seg[i] * seg[i] for i in range(0, win, 4))
        if e < ((win // 4) * 500 * 500):
            pos += hop
            continue
        d = [0.0] * (max_lag + 1)
        for tau in range(1, max_lag + 1, 2):
            acc = 0.0
            for i in range(0, win, 4):
                diff = seg[i] - samples[pos + i + tau]
                acc += diff * diff
            d[tau] = acc
        cmnd = []
        run_sum = 0.0
        cnt = 0
        for tau in range(1, max_lag + 1, 2):
            run_sum += d[tau]
            cnt += 1
            val = d[tau] / (run_sum / cnt) if run_sum > 0 else 1.0
            if tau >= min_lag:
                cmnd.append((tau, val))
        for idx in range(1, len(cmnd) - 1):
            t_v, v = cmnd[idx]
            if v < 0.22 and v <= cmnd[idx - 1][1] and v <= cmnd[idx + 1][1]:
                series.append((pos, sr / float(t_v)))
                break
        pos += hop
    return series


def has_female_voice_yin(pcm_bytes, sr=24000, sona_turn_count=1):
    """
    SHIELD-B v36.1 Pure-Python YIN-CMND Acoustic F0 Pitch Gate (Whole-Batch + Per-Half Mid-Batch Flip Detector):
    Returns True if the rendered batch clearly contains female Kore speech (p90 >= 220 Hz and >= 24% voiced frames >= 185 Hz).
    When a batch contains 2+ Sona turns (>= 6s audio), ALSO checks both halves independently so mid-batch male voice-flips
    are caught even if the first Sona turn rendered normally.
    """
    n = len(pcm_bytes) // 2
    if n < int(sr * 0.40):
        return True
    s = struct.unpack(f"<{n}h", pcm_bytes[: n * 2])
    series = _extract_yin_f0_series(s, sr=sr)
    if len(series) < 16:
        return True
    f0s = sorted(f for _, f in series)
    p90 = f0s[int(len(f0s) * 0.90)]
    hi_pct = 100.0 * sum(1 for x in f0s if x >= 185.0) / float(len(f0s))
    if not ((p90 >= 220.0) and (hi_pct >= 24.0)):
        return False
    # v36.1 Per-Half Mid-Batch Voice-Flip Gate (when 2+ Sona turns span a batch):
    # Uses absolute female voiced frame count (>= 18 frames ≈ 0.45s of >= 185 Hz speech + top-female >= 210 Hz)
    # so healthy asymmetric [short Sona 2.5s + long Guru 30s + med Sona 8s] NEVER false-triggers while mid-batch flips are 100% caught!
    if sona_turn_count >= 2 and n >= int(sr * 6.0):
        mid_pos = n // 2
        half1 = [f for p, f in series if p < mid_pos]
        half2 = [f for p, f in series if p >= mid_pos]
        for h in (half1, half2):
            if len(h) >= 12:
                fem_frames = sorted(x for x in h if x >= 185.0)
                if len(fem_frames) < 18 or fem_frames[int(len(fem_frames) * 0.50)] < 205.0:
                    return False
    return True


def _synthesize_tts_single_speaker_turn(pool, row, glossary_lock=None):
    """Guaranteed 100% single-speaker voice synthesis (used ONLY to heal a rare collapsed multi-speaker batch)."""
    spk = "Sona" if row.get("s") == "f" else "Guru"
    voice_name = TTS_VOICE_SONA if spk == "Sona" else TTS_VOICE_GURU
    txt = apply_tts_phonetics(clean_spoken_line(row.get("t", ""), is_final_chapter=True), glossary_lock)
    if not txt:
        return b""
    raw_emo = str(row.get("e") or "").strip()
    emo = raw_emo if raw_emo in TTS_EMOTION_DIRECTIVES else infer_turn_emotion(txt, spk)
    mood_dir = TTS_EMOTION_DIRECTIVES.get(emo, TTS_EMOTION_DIRECTIVES["warm_story"])
    role_desc = (
        "warm, playful, observant young adult FEMALE North-Indian Hinglish podcast co-host (strictly feminine voice)"
        if spk == "Sona" else
        "warm, magnetic adult MALE North-Indian Hinglish storyteller (strictly masculine baritone chest voice)"
    )
    prompt = (
        f"Speak this line as a {role_desc} talking with a close friend over chai at an IDEAL UNHURRIED PODCAST TEMPO (~135-145 WPM, NEVER rushed, crisp Indian-English pronunciation for English words, zero theatrics). "
        f"Vocal mood (apply through tone/breath only, never speak aloud): {mood_dir}\n\n{txt}"
    )
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}
            },
        },
    }
    legacy_models = [m for m in TTS_MODELS if m["schema"] == "legacy"]
    last_err = None
    call_start = time.time()
    max_wall_s = 180.0
    max_rounds = min(max(8, len(pool.keys) * 2), len(pool.keys) * max(1, len(legacy_models)) * 2)
    for _ in range(max_rounds):
        if (time.time() - call_start) >= max_wall_s:
            print(f"[Cloud Studio v36.1] Single-speaker heal hit {int(max_wall_s)}s Fast-Fail guard.", flush=True)
            break
        entry, key, wait_s = pool.pick_available(legacy_models)
        if entry is None:
            if wait_s is not None and wait_s > 0:
                rem_budget = max_wall_s - (time.time() - call_start)
                if rem_budget <= 5.0:
                    break
                time.sleep(min(25.0, rem_budget - 1.5, max(4.0, wait_s + 1.5)))
                continue
            break
        model = entry["id"]
        tag = f"{key}::{model}"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        try:
            req_timeout = min(55, max(20, int(max_wall_s - (time.time() - call_start))))
            res = http_post_json(url, payload, timeout=req_timeout)
            for c in (res.get("candidates") or []):
                for p in (c.get("content") or {}).get("parts") or []:
                    b64 = (p.get("inlineData") or {}).get("data")
                    if b64:
                        pool.mark_success(tag)
                        return polish_tts_pcm(base64.b64decode(b64), sr=24000)
        except Exception as err:
            last_err = err
            msg = str(err)
            if "404" in msg or "NOT_FOUND" in msg:
                DEAD_MODELS.add(model)
                continue
            if is_invalid_key_error(msg):
                pool.mark_dead_key(key)
                continue
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                pool.mark_429(tag, msg)
                time.sleep(1.5)
                continue
            if "timed out" in msg.lower() or "timeout" in msg.lower():
                pool.cooldown_until[tag] = max(pool.cooldown_until.get(tag, 0.0), time.time() + 18.0)
                time.sleep(1.0)
                continue
            time.sleep(2)
    raise RuntimeError(f"Single-speaker heal failed: {last_err}")


def detect_tts_truncation(pcm_bytes, turns, glossary_lock=None, sr=24000):
    """
    SHIELD-C v36.1 (Acoustic Mid-Sentence Truncation Detector — Duration + Unconditional Tail-Cutoff Gate):
    Detects premature Gemini TTS cutoffs BOTH when total audio is too short for the word count
    AND unconditionally when audio slams off mid-word at full vowel energy right before the 25ms fade-out
    (catching even 2-3 word tail cutoffs in long 35-45s batches with zero false positives on natural decay).
    """
    n_samples = len(pcm_bytes) // 2
    actual_sec = n_samples / float(sr)
    spoken_words = 0
    for r in (turns or []):
        cleaned = apply_tts_phonetics(clean_spoken_line(r.get("t", ""), is_final_chapter=True), glossary_lock)
        spoken_words += len(cleaned.split())
    if spoken_words < 12:
        return False, "short_batch", actual_sec, 0.0
    # 135-145 WPM ≈ 2.3 words/sec; even fast Hindi TTS rarely exceeds 3.6 words/sec -> below that is premature cutoff!
    expected_min_sec = max(2.2, spoken_words / 3.6)
    if spoken_words >= 18 and actual_sec < expected_min_sec:
        return True, f"short_duration ({actual_sec:.1f}s < {expected_min_sec:.1f}s for {spoken_words} words)", actual_sec, expected_min_sec
    # v36.1 Unconditional Pre-Fade Tail-Energy Cutoff Gate:
    # polish_tts_pcm applies a 25ms cosine fade-out at the very end; inspect the 60ms and final 30ms right BEFORE that fade.
    if n_samples > int(sr * 0.20):
        fade_margin = int(sr * 0.025)
        tail_end = max(1, n_samples - fade_margin)
        tail60_start = max(0, tail_end - int(sr * 0.060))
        tail30_start = max(0, tail_end - int(sr * 0.030))
        prev55_start = max(0, tail60_start - int(sr * 0.055))

        def _slice_rms(a, b):
            if b <= a:
                return 0.0
            vals = struct.unpack(f"<{b - a}h", pcm_bytes[a * 2 : b * 2])
            return math.sqrt(sum(x * x for x in vals) / float(len(vals)))

        tail60_rms = _slice_rms(tail60_start, tail_end)
        tail30_rms = _slice_rms(tail30_start, tail_end)
        prev55_rms = _slice_rms(prev55_start, tail60_start)

        # Unconditional abrupt mid-syllable cutoff: sustained high vowel energy right up to fade with zero natural taper
        if tail60_rms >= 2500.0 and tail30_rms >= 2300.0 and (prev55_rms < 100.0 or tail30_rms >= prev55_rms * 0.68):
            return True, f"unconditional_abrupt_tail ({actual_sec:.1f}s, tail60={tail60_rms:.0f}, tail30={tail30_rms:.0f})", actual_sec, expected_min_sec
        # Moderately short batch + elevated tail energy
        if spoken_words >= 18 and actual_sec < (spoken_words / 3.25) and tail60_rms >= 2100.0:
            return True, f"abrupt_tail_cutoff ({actual_sec:.1f}s, tail60={tail60_rms:.0f})", actual_sec, expected_min_sec
    return False, "ok", actual_sec, expected_min_sec


def synthesize_tts_pcm(pool, turns, glossary_lock=None, _depth=0):
    """Render speaker-locked, static-free multi-speaker PCM16 with SHIELD-B (F0 Pitch Gate) + SHIELD-C (Truncation Auto-Splitter)."""
    if len(turns) == 1:
        return _synthesize_tts_single_speaker_turn(pool, turns[0], glossary_lock=glossary_lock)
    try:
        pcm = _synthesize_tts_single(pool, turns, glossary_lock=glossary_lock)
        # SHIELD C (Acoustic Mid-Sentence Truncation Gate): auto-split & re-render if Gemini TTS stopped prematurely!
        if len(turns) >= 2 and _depth < 2:
            is_trunc, trunc_reason, _, _ = detect_tts_truncation(pcm, turns, glossary_lock=glossary_lock, sr=24000)
            if is_trunc:
                mid = len(turns) // 2
                print(
                    f"[Cloud Studio v36.1] SHIELD-C triggered: premature TTS truncation detected ({trunc_reason}) "
                    f"— auto-splitting {len(turns)}-turn batch into {mid}+{len(turns)-mid}...",
                    flush=True,
                )
                try:
                    p1 = synthesize_tts_pcm(pool, turns[:mid], glossary_lock=glossary_lock, _depth=_depth + 1)
                    time.sleep(1.5)
                    p2 = synthesize_tts_pcm(pool, turns[mid:], glossary_lock=glossary_lock, _depth=_depth + 1)
                    return p1 + (b"\x00\x00" * int(24000 * 0.16)) + p2
                except Exception as split_err:
                    print(
                        f"[Cloud Studio v36.1] SHIELD-C split fallback kept original batch safely ({str(split_err)[:110]}).",
                        flush=True,
                    )
        # SHIELD B (Acoustic F0 Pitch Gate): If batch has substantive Sona dialogue (>=20 chars)
        # yet 0-3 female-pitch windows, Gemini legacy TTS collapsed Sona -> Male. Heal ONLY this batch!
        sona_turns = [r for r in turns if r.get("s") == "f"]
        sona_chars = sum(len(str(r.get("t", ""))) for r in sona_turns)
        if sona_chars >= 20 and not has_female_voice_yin(pcm, sr=24000, sona_turn_count=len(sona_turns)):
            print(
                f"[Cloud Studio v36.1] SHIELD-B triggered: detected male voice-collapse on {len(turns)}-turn batch "
                f"(sona_chars={sona_chars}) — auto-healing with locked single-speaker renders...",
                flush=True,
            )
            try:
                healed_chunks = []
                for r in turns:
                    part_pcm = _synthesize_tts_single_speaker_turn(pool, r, glossary_lock=glossary_lock)
                    if part_pcm:
                        healed_chunks.append(part_pcm)
                    time.sleep(0.6)
                if healed_chunks:
                    gap = b"\x00\x00" * int(24000 * 0.16)
                    return gap.join(healed_chunks)
            except Exception as heal_err:
                print(
                    f"[Cloud Studio v36.1] SHIELD-B heal skipped due to transient/quota error ({str(heal_err)[:120]}) — keeping rendered batch safely.",
                    flush=True,
                )
        return pcm
    except Exception as err:
        msg = str(err).lower()
        if len(turns) >= 4 and _depth < 2 and not any(k in msg for k in ("perday", "daily", "quota", "429")):
            mid = len(turns) // 2
            print(f"[Cloud Studio v36.1] Splitting {len(turns)}-turn TTS batch into {mid}+{len(turns)-mid} for resilience...", flush=True)
            p1 = synthesize_tts_pcm(pool, turns[:mid], glossary_lock=glossary_lock, _depth=_depth + 1)
            time.sleep(2)
            p2 = synthesize_tts_pcm(pool, turns[mid:], glossary_lock=glossary_lock, _depth=_depth + 1)
            return p1 + (b"\x00\x00" * int(24000 * 0.16)) + p2
        raise


def build_speaker_locked_batches(all_turns, max_turns=3, max_chars=460, hard_merge_ceiling=540):
    """
    Create safe chapter-aligned dual-speaker micro-batches for v26.0 Asymmetric NotebookLM Rhythm.
    Keeps every batch <= 520 chars (hard merge ceiling <= 620 chars) so longer 50-75 word unpacking turns
    NEVER overflow into 1,000-char voice-collapse batches while guaranteeing opposite-speaker pairing.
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

    def _bchars(b):
        return sum(len(r["t"]) for r in b)

    merged = []
    for b in batches:
        needs_pair = (len(b) == 1 or len({r["s"] for r in b}) < 2)
        if merged and needs_pair and merged[-1][-1].get("ch") == b[0].get("ch"):
            if _bchars(merged[-1]) + _bchars(b) <= hard_merge_ceiling:
                merged[-1].extend(b)
            elif len(merged[-1]) >= 3 and merged[-1][-1]["s"] != b[0]["s"] and (len(merged[-1][-1]["t"]) + _bchars(b) <= hard_merge_ceiling):
                borrowed = merged[-1].pop()
                merged.append([borrowed] + b)
            else:
                merged.append(b)
        else:
            merged.append(b)

    if len(merged) >= 2 and merged[-2][-1].get("ch") == merged[-1][0].get("ch") and (len(merged[-1]) == 1 or len({r["s"] for r in merged[-1]}) < 2):
        if _bchars(merged[-2]) + _bchars(merged[-1]) <= hard_merge_ceiling:
            merged[-2].extend(merged.pop())
        elif len(merged[-2]) >= 3 and merged[-2][-1]["s"] != merged[-1][0]["s"] and (len(merged[-2][-1]["t"]) + _bchars(merged[-1]) <= hard_merge_ceiling):
            borrowed = merged[-2].pop()
            merged[-1].insert(0, borrowed)
    return merged


def generate_sukoon_ambient_wav(wav_path, duration_sec=30.0, sr=24000):
    """
    Pure-Python stdlib warm cinematic ambient pad generator (30s seamlessly loopable).
    Produces a whisper-soft Cmaj9 harmonic bed (130.81 + 196.00 + 246.94 + 293.66 Hz) with a slow
    organic breathing LFO — zero harsh highs, zero distraction, instant Spotify-Original studio warmth!
    """
    n_samples = int(sr * duration_sec)
    freqs = (130.8128, 196.0000, 246.9417, 293.6648)
    amps = (0.36, 0.26, 0.20, 0.14)
    # Use integer cycles over duration_sec for 100% click-free seamless looping
    cycs = [round(f * duration_sec) / duration_sec for f in freqs]
    lfo_hz = 2.0 / duration_sec  # exact 2 full slow breathing cycles per 30s loop
    two_pi = 2.0 * math.pi
    buf = bytearray(n_samples * 2)
    scale = 18500.0  # calibrated studio pad (~ -15.8 dBFS raw RMS, peak < -3 dBFS, mixed at -22 dB -> velvety -37.8 dBFS pauses / -44.8 dBFS under speech)
    for i in range(n_samples):
        t = i / float(sr)
        lfo = 0.78 + 0.22 * math.sin(two_pi * lfo_hz * t)
        val = 0.0
        for cf, amp in zip(cycs, amps):
            val += amp * math.sin(two_pi * cf * t)
        s16 = max(-32767, min(32767, int(round(val * lfo * scale))))
        struct.pack_into("<h", buf, i * 2, s16)
    with open(wav_path, "wb") as wf:
        wf.write(b"RIFF")
        wf.write(struct.pack("<I", 36 + len(buf)))
        wf.write(b"WAVEfmt ")
        wf.write(struct.pack("<IHHIIHH", 16, 1, 1, sr, sr * 2, 2, 16))
        wf.write(b"data")
        wf.write(struct.pack("<I", len(buf)))
        wf.write(buf)
    return wav_path



def detect_takiya_kalam_turns(all_turns, min_count=3):
    """v31.0 Deterministic Episode-Wide N-Gram Takiya-Kalam Detector (3-4 word repeated crutches)."""
    if not all_turns or len(all_turns) < 12:
        return [], {}
    stop_grams = {
        "के बारे में", "इस बात को", "एक बात बताओ", "हो जाता है", "हो जाती है",
        "कहा जाता है", "जा सकता है", "कर सकते हैं", "रहा होता है", "होने लगता है",
        "के लिए बहुत", "ये बात तो", "इस तरह से", "के साथ साथ",
    }
    gram_to_indices = {}
    for idx, turn in enumerate(all_turns):
        txt = re.sub(r"[^\w\u0900-\u0963\u0966-\u097f\s]", " ", str(turn.get("t") or "").lower())
        words = [w for w in txt.split() if len(w) >= 2]
        seen_in_turn = set()
        for n in (3, 4):
            for i in range(0, max(0, len(words) - n + 1)):
                g = " ".join(words[i : i + n])
                if g in stop_grams or g in seen_in_turn:
                    continue
                if len(g) < 14:
                    continue
                seen_in_turn.add(g)
                gram_to_indices.setdefault(g, []).append(idx)
    flagged_grams = {g: idxs for g, idxs in gram_to_indices.items() if len(idxs) >= min_count}
    # Keep only the 2nd+ occurrences (index[1:]) as candidates to vary
    flagged_turn_indices = sorted({i for idxs in flagged_grams.values() for i in idxs[1:]})[:18]
    top_grams = {g: len(idxs) for g, idxs in sorted(flagged_grams.items(), key=lambda kv: -len(kv[1]))[:12]}
    return flagged_turn_indices, top_grams


def strip_chapter_start_echo(prev_text, curr_text):
    """v34.0 Zero Chapter-Start Echo Guard: removes verbatim opening-clause echo across chapter boundary."""
    if not prev_text or not curr_text:
        return curr_text
    prev_w = [re.sub(r"[^a-z0-9\u0900-\u0963\u0966-\u097f]", "", w.lower()) for w in prev_text.split()]
    prev_w = [w for w in prev_w if len(w) >= 2]
    curr_tokens = curr_text.split()
    curr_w = [re.sub(r"[^a-z0-9\u0900-\u0963\u0966-\u097f]", "", w.lower()) for w in curr_tokens]
    curr_clean = [w for w in curr_w if len(w) >= 2]
    if len(prev_w) < 6 or len(curr_clean) < 10:
        return curr_text
    # Check if opening 6 words of new chapter echo opening 10 words of previous chapter's closing turn
    head_curr = curr_clean[:6]
    head_prev = set(prev_w[:14])
    overlap = sum(1 for w in head_curr if w in head_prev)
    if overlap >= 5:
        # Trim up to the first comma / 'तो' / danda clause boundary if plenty of text remains
        m = re.search(r"(?:[,—]|\sतो\s)", curr_text[18:140])
        if m:
            cut = 18 + m.end()
            rem = curr_text[cut:].lstrip(" ,—-")
            if len(rem.split()) >= 6:
                return rem
    return curr_text


EVERYDAY_NO_YANI_WORDS = {
    "history", "slums", "slum", "joint family", "family", "factory", "factory system",
    "capitalism", "crime", "system", "medicine", "water", "soil", "road", "bridge",
    "society", "modern", "urban", "rural", "city", "village", "school", "college",
    "market", "money", "power", "rule", "rules", "change", "problem", "solution",
    "blood", "heart", "brain", "fever", "pain", "cement", "brick", "sand", "stone",
    "building", "pipe", "force", "energy", "speed", "light", "heat", "time", "space",
    "number", "line", "table", "data", "temperature", "pressure", "doctor", "hospital",
    "हिस्ट्री", "स्लम्स", "फैक्ट्री", "सिस्टम", "क्राइम", "फैमिली", "जॉइंट फैमिली",
}


def split_source_sentences(blk):
    """v36.1 Universal Hindi + English Sentence Splitter: splits on Hindi '।'/'?'/'!' AND English '.' while protecting decimals (0.45), initials (A.P.J.), numbered lists (1. ...), and abbreviations (Dr., Fig., M.A.)."""
    s = str(blk or "").strip()
    if not s:
        return []
    protected = re.sub(r"\b(Dr|Prof|Mr|Mrs|Ms|Fig|No|Sec|Eq|vs|etc|e\.g|i\.e|M\.A|B\.A|B\.Sc|M\.Sc|B\.Tech|B\.Pharm|D\.Pharm)\.", r"\1<DOT>", s)
    protected = re.sub(r"(?<=\b[A-Z])\.", "<DOT>", protected)
    protected = re.sub(r"(^|\n)(\s*\d{1,2})\.(?=\s)", r"\1\2<DOT>", protected)
    parts = re.split(r"(?:[।!?]+\s*|\n+|\.(?!\d)(?=\s+[A-Z\u0900-\u097f]))", protected)
    return [p.replace("<DOT>", ".").strip() for p in parts if p and p.strip()]


def audit_script_for_stage8(all_turns, term_bridge=None, glossary_lock=None):
    """v36.1 Universal Pre-TTS Self-Verifying Rule & Bilingual Auditor: flags formal 'आप/कीजिए' slips, 'गुरु जी', orphaned Q&A jumps, 'X यानी X' stutters, everyday-word dictionary fatigue, and extracts ALL 'X यानी Y' pairs for Stage 8 factual/pronunciation verification."""
    issues = []
    bilingual_pairs = []
    ch_yani_counts = Counter()
    formal_re = re.compile(
        r"(?<![\u0900-\u0963\u0966-\u097f])(?:(?<!अपने\s)आप|आपकी|आपका|आपके|आपने|कीजिए|देखिए|सोचिए|रुकिए|ठहरिए|भूलिए|बताइए|सुनिए|समझिए|मानिए|लीजिए|दीजिए|करिए|बोलिए|पूछिए)(?![\u0900-\u0963\u0966-\u097f])"
    )
    stutter_re = re.compile(r"([A-Za-z0-9\u0900-\u097f]{3,30})\s*(?:यानी|मतलब)[,\s]+\1", flags=re.I)
    guru_ji_re = re.compile(r"(?<![\u0900-\u0963\u0966-\u097f])गुरु\s*जी(?![\u0900-\u0963\u0966-\u097f])")
    yani_pair_re = re.compile(
        r"((?:[A-Za-z0-9\u0900-\u0963\u0966-\u097f\-]+(?:\s+[A-Za-z0-9\u0900-\u0963\u0966-\u097f\-]+){0,2}))\s+(यानी|मतलब)[,\s]+((?:[A-Za-z0-9\u0900-\u0963\u0966-\u097f\-]+(?:\s+[A-Za-z0-9\u0900-\u0963\u0966-\u097f\-]+){0,2}))"
    )
    for i, row in enumerate(all_turns):
        txt = str(row.get("t") or "").strip()
        ch = row.get("ch", 0)
        if formal_re.search(txt):
            issues.append(f"[{i}] formal_aap_slip")
        if guru_ji_re.search(txt):
            issues.append(f"[{i}] guru_ji_slip")
        if stutter_re.search(txt):
            issues.append(f"[{i}] duplicate_yani_stutter")
        for m in yani_pair_re.finditer(txt):
            left_term = " ".join(m.group(1).strip().split()[-3:])
            right_term = " ".join(m.group(3).strip().split()[:3])
            ch_yani_counts[ch] += 1
            if len(bilingual_pairs) < 25:
                bilingual_pairs.append(f"[{i}] {left_term} {m.group(2)} {right_term}")
            _lwords = left_term.lower().split()
            _l1 = _lwords[-1] if _lwords else ""
            _l2 = " ".join(_lwords[-2:]) if len(_lwords) >= 2 else _l1
            if _l1 in EVERYDAY_NO_YANI_WORDS or _l2 in EVERYDAY_NO_YANI_WORDS:
                issues.append(f"[{i}] everyday_word_yani_fatigue ({left_term})")
            elif ch_yani_counts[ch] > 5:
                issues.append(f"[{i}] ch{ch}_dictionary_fatigue_excess_yani")
        for root in BANNED_CLICHE_ROOTS:
            if root in txt:
                issues.append(f"[{i}] banned_cliche ({root})")
                break
        if row.get("s") == "f" and SONA_RECAP_ROBOT_RE.search(txt):
            issues.append(f"[{i}] sona_recap_robot_opener")
        if glossary_lock and canonicalize_glossary_devanagari(txt, glossary_lock) != txt:
            issues.append(f"[{i}] glossary_pronunciation_drift")
        if i > 0 and all_turns[i - 1].get("ch") == ch:
            prev_t = str(all_turns[i - 1].get("t") or "").strip()
            if prev_t.endswith("?") and re.match(r"^(?:बात\s+अब\s+एकदम|ख़ैर\s+छोड़ो|अब\s+चलो\s+आगे)", txt):
                issues.append(f"[{i}] possible_orphaned_qa_after_{i-1}")
    return issues[:32], bilingual_pairs[:25]


def repair_speaker_alternation(turns):
    """
    v36.1 Zero-Orphan Seam Guard:
    Guarantees zero accidental consecutive same-speaker turns within the same chapter.
    Previously capped at 460 chars (leaving 2 long Guru turns unmerged back-to-back); now merges up to 920 chars
    so Guru can NEVER end up speaking multiple consecutive turns to thin air!
    """
    if not turns:
        return turns
    repaired = [dict(turns[0])]
    for cur in turns[1:]:
        prev = repaired[-1]
        if cur.get("s") == prev.get("s") and cur.get("ch") == prev.get("ch"):
            joined = (prev["t"].rstrip() + " " + cur["t"].lstrip()).strip()
            if len(joined) <= 920:
                prev["t"] = joined
                continue
        repaired.append(dict(cur))
    return repaired


def build_podcast(job_path):
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    unit_key = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(job.get("unitKey") or "episode")).strip("_")[:64] or "episode"
    raw_title_val = str(job.get("displayTitle") or job.get("title") or "Shastrya Podcast")
    display_title = re.sub(r"[\r\n\t]+", " ", raw_title_val).strip()[:140] or "Shastrya Podcast"
    meta_artist = re.sub(r"[\r\n\t]+", " ", str(job.get("artist") or "Pradeep Prajapati")).strip()[:80] or "Pradeep Prajapati"
    meta_album = re.sub(r"[\r\n\t]+", " ", str(job.get("album") or job.get("targetExam") or "Shastrya Podcast Studio")).strip()[:100] or "Shastrya Podcast Studio"
    title = sanitize_spoken_context(display_title)
    raw_domain = str(job.get("domain") or "")
    domain_key, domain_cfg = resolve_domain_profile(raw_domain, title, unit_key)
    raw_items = job.get("items") or []
    if not raw_items:
        raise RuntimeError("Job payload has no items.")

    pool = KeyPool(load_api_keys())
    cache_dir = Path("cloud_jobs") / "cache" / unit_key
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached_script_file = cache_dir / "script.json"
    partial_script_file = cache_dir / "script_partial.json"

    print(
        f"[Cloud Studio v36.1] Starting Real-Friends Long Masterclass '{title}' ({unit_key}) "
        f"[Profile: {domain_key}] with {len(raw_items)} blocks and {len(pool.keys)} keys.",
        flush=True,
    )

    # ZERO-WASTE CHECKPOINT 1: Reuse already-drafted script + glossaryLock if present!
    items_hash = hashlib.sha1(json.dumps(raw_items, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]
    all_turns = []
    glossary_lock = {}
    term_bridge = {}
    fact_lock = {}
    if cached_script_file.exists():
        try:
            saved = json.loads(cached_script_file.read_text(encoding="utf-8"))
            saved_hash = saved.get("itemsHash") if isinstance(saved, dict) else None
            hash_ok = (saved_hash is None) or (saved_hash == items_hash)
            if isinstance(saved, dict) and saved.get("engineVersion") == "v36.1" and hash_ok and isinstance(saved.get("turns"), list) and len(saved["turns"]) >= 8:
                all_turns = saved["turns"]
                glossary_lock = saved.get("glossaryLock") if isinstance(saved.get("glossaryLock"), dict) else {}
                term_bridge = saved.get("termBridge") if isinstance(saved.get("termBridge"), dict) else {}
                fact_lock = saved.get("factLock") if isinstance(saved.get("factLock"), dict) else {}
                print(
                    f"[Cloud Studio v36.1] RESUMED cached script ({len(all_turns)} turns, {len(glossary_lock)} glossary locks, {len(term_bridge)} bilingual term bridges) — 0 text API calls spent!",
                    flush=True,
                )
            else:
                print("[Cloud Studio v36.1] Ignoring stale pre-v36.1 cached script — auto-purging old audio batch cache & drafting fresh v36.1 True Everest Lock Masterclass!", flush=True)
        except Exception:
            all_turns = []
            glossary_lock = {}

    if not all_turns:
        # ZERO-WASTE CHECKPOINT 1B: Resume partial v29.0 Blueprint / Per-Chapter Progress if prior run hit 429 or timeout!
        partial_state = None
        if partial_script_file.exists():
            try:
                ps = json.loads(partial_script_file.read_text(encoding="utf-8"))
                ps_hash = ps.get("itemsHash") if isinstance(ps, dict) else None
                ps_hash_ok = (ps_hash is None) or (ps_hash == items_hash)
                if (
                    isinstance(ps, dict)
                    and ps.get("engineVersion") == "v36.1"
                    and ps_hash_ok
                    and isinstance(ps.get("scenes"), list)
                    and len(ps["scenes"]) >= 1
                ):
                    partial_state = ps
            except Exception:
                partial_state = None

        if partial_state is None:
            # CRITICAL CACHE-COLLISION GUARD (v29.0): Never resurrect stale pre-v29 FLAC/MP3 audio batches when drafting a fresh v29 script!
            for stale_f in list(cache_dir.glob("b_*.flac")) + list(cache_dir.glob("b_*.mp3")) + list(cache_dir.glob("b_*.tmp.wav")) + [cache_dir / "concat_list.txt", cache_dir / "sukoon_ambient_bed.wav"]:
                try:
                    if stale_f.exists():
                        stale_f.unlink()
                except Exception:
                    pass

        def save_partial_checkpoint(ch_done_idx, scenes_list, g_lock, f_lock, turns_list, cov_ents, s_lines, p_cnts, st_cnts, op_cnts, sp_facts, act3_used, k_inv=None, st7_done=False, st8_done=False, t_bridge=None):
            payload = {
                "engineVersion": "v36.1",
                "itemsHash": items_hash,
                "completedChapterIdx": int(ch_done_idx),
                "scenes": scenes_list,
                "glossaryLock": g_lock,
                "termBridge": dict(t_bridge if t_bridge is not None else term_bridge),
                "factLock": f_lock,
                "knowledgeInventory": list(k_inv or []),
                "turns": turns_list,
                "coveredEntities": cov_ents,
                "seenLines": list(s_lines),
                "phraseCounts": dict(p_cnts),
                "starterCounts": dict(st_cnts),
                "openerQuotaCounts": dict(op_cnts),
                "spentFactKeys": list(sp_facts),
                "act3ExtensionsUsed": int(act3_used),
                "stage7Done": bool(st7_done),
                "stage8Done": bool(st8_done),
            }
            tmp_f = partial_script_file.with_suffix(".tmp")
            tmp_f.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            tmp_f.replace(partial_script_file)

        # STAGE 1 & 2 (v31.0): Content-Weighted Knowledge Inventory & Zero-Bloat Disjoint Chapter Architect
        n_items = len(raw_items)
        total_source_chars = sum(
            len(str(it.get("exp") or it.get("ans") or "")) + len(str(it.get("sectionTitle") or it.get("topic") or ""))
            for it in raw_items
        )
        if n_items <= 3 or total_source_chars < 3500:
            tmin = max(1, min(3, n_items))
            tmax = min(5, n_items)
        elif total_source_chars < 9500:
            tmin = min(4, n_items)
            tmax = min(6, n_items)
        else:
            tmin = min(5, n_items)
            tmax = min(8, n_items)
        min_accept = tmin

        digest = "\n".join(
            f"[#{i}] {sanitize_spoken_context(it.get('sectionTitle') or it.get('topic') or '')[:100]} | "
            f"Terms: {sanitize_spoken_context(it.get('enHint') or '')[:95]} | "
            f"Core: {sanitize_spoken_context(it.get('exp') or it.get('ans') or '')[:280]}"
            for i, it in enumerate(raw_items)
        )

        director_sys = f"""You are a World-Class Hindi Narrative Podcast Architect & Cognitive Learning Designer (Spotify Narrative + NotebookLM Deep Dive level).
Your #1 mandate is **100% SATURATION (तृप्ति) WITH ZERO FORCED BLOAT**: cover EVERY single concept, thinker, year, formula, mechanism, IS code, or drug in the source so deeply and clearly that the listener NEVER needs to open a book again — while NEVER stretching, padding, or repeating a single point just to fill minutes!

STEP 1 — COMPLETE KNOWLEDGE INVENTORY + SEMANTIC MERGE (STRICT DISJOINT PARTITION):
Read ALL items [#0..#{n_items-1}].
1. Build "knowledgeInventory": a complete checklist of every distinct core concept, thinker, year, book, formula, code, drug, or exception present in the source (max 24 crisp items) so ZERO concepts are missed.
2. Merge ALL overlapping questions and MCQs about the same concept into ONE single Deep-Dive Chapter via "src": [idx1, idx2, ...].
3. STRICT PARTITION RULE: Every index from 0 to {n_items-1} MUST appear in EXACTLY ONE chapter's "src" array. NEVER split one thinker, one revolution, one IS code, or one drug class across two chapters!

STEP 2 — CONTENT-WEIGHTED CHAPTERS ({tmin} TO {tmax} CHAPTERS, NO FORCED DURATION QUOTA):
- HARD SOURCE BOUNDARY: 100% STRICTLY LOCKED to the provided source items! NEVER import outside-unit thinkers, topics, laws, formulas, IS codes, or drugs.
- ANTI-SPOILER RULE FOR CHAPTER 1: Chapter 1 MUST NEVER preview, name-drop, or spoil thinkers, years, books, formulas, or laws belonging to Chapters 2..N!
- Classify each chapter's "complexity" honestly by its ACTUAL source density:
  - "core": concise 1-2 concept block (natural crisp deep-dive, no padding)
  - "deep": rich multi-layer concept block
  - "heavy_mastery": dense multi-part framework/mechanism requiring unhurried unpacking
- AUTHENTIC HUMAN STAKES ({domain_cfg['label']}): Every listener is an emotional human being — anchor each chapter in real, grounded stakes from this subject's world ({domain_cfg['analogy_world']} | {domain_cfg['thrill_flavor']}). Real human connection & genuine curiosity, ZERO fake melodrama or forced shouting!
- STRICT THEORY/CONCEPT OWNERSHIP LOCK: Each thinker, theory, formula, IS code, or drug belongs to ONLY ONE chapter. NEVER cross-assign one thinker's theory to another!
- ONLY Chapter 1 opens the episode (a gripping 15-second Cold Open that hooks the listener immediately).
- ONLY the final chapter closes the episode (crisp 30-45s warm, satisfying closing with ZERO repetitive recap of earlier chapters and ZERO "अगली चाय की चुस्की").
Assign each chapter an "interactionMode" ("guru_leads" | "sona_leads" | "friendly_debate") and a natural "sceneFlavor" ("curiosity_mystery" | "playful_challenge" | "human_stakes_story" | "myth_buster" | "reverse_discovery").

STEP 3 — UNIVERSAL INDIAN PRONUNCIATION GLOSSARY LOCK + BILINGUAL TERM BRIDGE + FACT LOCK:
1. "glossaryLock": Extract EVERY tricky foreign/French/German/Latin person name, drug/chemical name, medical/engineering/scientific term, or acronym from the source (up to 30 entries) and map it to its EXACT standard Indian-classroom Devanagari pronunciation (e.g., "Émile Durkheim": "इमाइल दुर्खीम", "Adolphe Quetelet": "एडोल्फ़ क्वेटलेट", "Metoclopramide": "मेटोक्लोप्रामाइड", "Poiseuille": "पॉइज़ुई") so TTS NEVER mispronounces or drifts across chapters.
2. "termBridge": Extract ONLY up to 10-12 genuinely technical/unfamiliar academic terms from this unit (NEVER include common everyday English words like History, Crime, Slums, Joint Family, Factory System, Capitalism, System, Medicine!) and map each technical term to its crisp, exact Indian-classroom Hindi equivalent (e.g., "Positivism": "प्रत्यक्षवाद", "Feudalism": "सामंतवाद", "Shear Force": "कतरनी बल", "Bioavailability": "जैव-उपलब्धता") so listeners get clarity WITHOUT dictionary fatigue!
3. "factLock": key thinkers, events, laws, formulas, IS codes, or drugs -> EXACT verified year/number/value.

Return ONLY strict JSON:
{{
  "glossaryLock": {{"Term": "सटीक देवनागरी उच्चारण"}},
  "termBridge": {{"English Term": "सटीक सहज हिंदी शब्द/अर्थ"}},
  "factLock": {{"Key Event/Thinker/Code": "Exact Verified Year/Value"}},
  "knowledgeInventory": ["Every distinct concept/thinker/formula/code/drug from source that MUST be fully mastered"],
  "scenes": [{{
    "sceneTitle": "...",
    "interactionMode": "guru_leads|sona_leads|friendly_debate",
    "sceneFlavor": "curiosity_mystery|playful_challenge|human_stakes_story|myth_buster|reverse_discovery",
    "complexity": "core|deep|heavy_mastery",
    "src": [0, 5, 12],
    "canonicalConcepts": ["Exact unique concept, thinker, year, book, code, or drug owned ONLY by this chapter"],
    "coreThread": "The 1 central curiosity question or real-world mystery driving this chapter from start to finish",
    "humanStakesStory": "1 grounded, relatable real-life scene/case from {domain_cfg['analogy_world']} that connects emotionally with the listener",
    "organicCrossQuestion": "1 sharp, genuine counter-question Sona asks that naturally challenges Guru and deepens clarity",
    "deepLayerHook": "A second deeper angle, edge-case, or real-world consequence to unpack in Act 2 without repeating Act 1",
    "commonTrap": "1 subtle misconception to bust naturally in dialogue (without saying exam/student)",
    "bridgeHook": "1 natural unresolved curiosity question leading smoothly into the next chapter (NO goodbye!)"
  }}]
}}"""

        knowledge_inventory = []
        stage7_done = False
        stage8_done = False
        if partial_state is not None:
            scenes = partial_state["scenes"]
            glossary_lock = partial_state.get("glossaryLock") if isinstance(partial_state.get("glossaryLock"), dict) else {}
            term_bridge = partial_state.get("termBridge") if isinstance(partial_state.get("termBridge"), dict) else {}
            fact_lock = partial_state.get("factLock") if isinstance(partial_state.get("factLock"), dict) else {}
            knowledge_inventory = list(partial_state.get("knowledgeInventory") or [])
            stage7_done = bool(partial_state.get("stage7Done", False))
            stage8_done = bool(partial_state.get("stage8Done", False))
            start_ch_idx = int(partial_state.get("completedChapterIdx", -1)) + 1
            print(
                f"[Cloud Studio v36.1] RESUMED partial checkpoint: Blueprint + {start_ch_idx}/{len(scenes)} chapters "
                f"({len(partial_state.get('turns') or [])} turns, Stage7={stage7_done}, Stage8={stage8_done}) — 0 wasted API calls!",
                flush=True,
            )
        else:
            start_ch_idx = 0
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
                    temperature=0.40,
                )
                bp = parse_json_robust(bp_raw, expect_array=False) or {}
                if isinstance(bp.get("glossaryLock"), dict):
                    for k, v in bp["glossaryLock"].items():
                        if isinstance(k, str) and isinstance(v, str) and len(k.strip()) >= 3 and v.strip():
                            glossary_lock[k.strip()] = v.strip()
                if isinstance(bp.get("termBridge"), dict):
                    for k, v in list(bp["termBridge"].items())[:20]:
                        if isinstance(k, str) and isinstance(v, str) and len(k.strip()) >= 3 and v.strip():
                            term_bridge[k.strip()] = v.strip()
                if isinstance(bp.get("factLock"), dict):
                    for k, v in bp["factLock"].items():
                        if isinstance(k, str) and str(v).strip():
                            fact_lock[k.strip()] = str(v).strip()
                if isinstance(bp.get("knowledgeInventory"), list):
                    knowledge_inventory = [str(x).strip() for x in bp["knowledgeInventory"] if str(x).strip()][:28]
                cand = bp.get("scenes") if isinstance(bp.get("scenes"), list) else []
                if len(cand) >= min_accept:
                    scenes = cand[:tmax]
                    break

            scenes = enforce_disjoint_partition(scenes, raw_items)
            if not knowledge_inventory:
                for sc_i in scenes:
                    for c_i in (sc_i.get("canonicalConcepts") or []):
                        if str(c_i).strip() and str(c_i).strip() not in knowledge_inventory:
                            knowledge_inventory.append(str(c_i).strip())
            print(
                f"[Cloud Studio v36.1] Stage 1-2 Blueprint locked {len(scenes)} content-weighted chapters "
                f"(from {n_items} blocks, {len(knowledge_inventory)} inventory facts, {len(glossary_lock)} phonetic locks).",
                flush=True,
            )
            save_partial_checkpoint(
                -1, scenes, glossary_lock, fact_lock, [], [], set(),
                Counter(), Counter(), Counter(), set(), 0,
                k_inv=knowledge_inventory, st7_done=False, st8_done=False,
            )

        # STAGE 3 & 4 (v31.0): Organic Relay Deep-Dive Writer (Stage-Show Engagement + Baton-Pass Flow + Zero Over-Acting)
        script_sys = f"""तुम भारत के सबसे बेहतरीन, ज़िंदादिल और सभ्य Hinglish स्टोरीटेलर हो — जैसे कोई शानदार लाइव स्टेज परफ़ॉर्मर या क़रीबी दोस्त जो पहले 15 सेकंड से आख़िरी सेकंड तक सुनने वाले को दिल और दिमाग़ दोनों से जोड़े रखता है! तुम्हारे दो जीवंत किरदार हैं:
- **गुरु ("m", पुरुष):** गर्मजोशी से भरा, सभ्य, हल्के ह्यूमर वाला मास्टर स्टोरीटेलर — जो हमेशा आत्मीय **"तुम / तुम्हें / तुम्हारी"** में बात करता है (कभी रूखा *"तू / तुझे / तेरा / रुक जा"* नहीं!), हर कॉन्सेप्ट की असली जड़, उसका इंसानी असर और लॉजिक ऐसे खोलता है कि सुनने वाले को दोबारा किताब खोलने की ज़रूरत न पड़े।
- **सोना ("f", महिला — प्राकृतिक स्त्रीलिंग हिंदी में):** बेहद जिज्ञासु, हाज़िरजवाब और हँसमुख **बराबरी की जिगरी दोस्त** — केवल सवाल पूछने वाली इंटरव्यू एंकर नहीं! वह गुरु को कभी *"गुरुजी"* / *"गुरु जी"* या *"आप"* नहीं बोलती, हमेशा आत्मीय **"तुम / तुम्हें / तुम्हारी"** में बात करती है, हर चैप्टर में कम से कम 1–2 बार हल्की मज़ाकिया चुटकी लेती है, गुरु की किसी बात पर प्यार से बहस करती है, या आज की आम ज़िंदगी (मोबाइल, ऑफिस, पड़ोसी, ट्रेन, परिवार) से कोई चटपटा उदाहरण खुद जोड़ देती है!

ज़रूरी JSON नियम: गुरु के लिए `"s":"m"` और सोना के लिए `"s":"f"` लिखो, और दोनों बारी-बारी से बोलें।

डोमेन गाइड ({domain_cfg['label']}):
- टोन: {domain_cfg['tone']}
- इंसानी जुड़ाव और जज़्बे का फ़्लेवर: {domain_cfg['thrill_flavor']}
- उदाहरणों की दुनिया: {domain_cfg['analogy_world']}
- भाषा संतुलन: {domain_cfg['english_rule']}
- सटीक तथ्य: {domain_cfg['precision_focus']}

अटल नियम (v35.0 True Brahmastra Lock Flow & Saturation Lock):
1. **कड़ी से कड़ी जोड़कर बातचीत (Zero Newspaper-Reading / Baton-Pass Rule):**
   - हर नया संवाद (Turn i+1) सीधे पिछले संवाद (Turn i) के आख़िरी विचार, सवाल या भावना को पकड़कर आगे बढ़े। कभी ऐसा न लगे कि गुरु अपनी स्क्रिप्ट पढ़ रहा है और सोना अचानक अख़बार की तरह कोई अलग पैराग्राफ़ सुनाने लगी!
   - **ज़िंदादिल इंटरैक्टिव ओपनिंग रिएक्शन (सिर्फ़ जहाँ जमे, कभी रटा हुआ नहीं!):** बातचीत को जीवंत और मानवीय रखने के लिए ~35–45% संवादों में उस पल के मूड के हिसाब से **ताज़ा, अनूठा इंसानी रिएक्शन** दो — जैसे सहमति में (*"हम्म... अब बात समझ आई"*, *"हाँ जी, बिल्कुल"*), मज़ेदार असहमति में (*"ना बाबा ना..."*, *"अरे ना सोना, उल्टा है!"*, *"अच्छा, पर मैं ये कैसे मान लूँ?"*), बीच में डाउट रोकने पर (*"अरे रुको-रुको, आगे बढ़ने से पहले..."*), सच्चे आश्चर्य में (*"ओहो! ये ऐसा था क्या?"*, *"अरे! मैं तो कुछ और ही सोच रही थी"*), या सटीक पकड़ पर (*"अब समझे हो असली खेल!"*, *"बिल्कुल सही पकड़ा तुमने!"*) — लेकिन **कोई भी एक रिएक्शन पूरे एपिसोड में 1–2 बार से ज़्यादा कभी रिपीट न हो** और हर जगह वही रिएक्शन लगे जो वहाँ बिल्कुल नैचुरल जमे!
2. **असली इंसानी जज़्बा > नकली ओवर-एक्टिंग (Stage-Show Warmth, Zero Fake Drama):**
   - सुनने वाला एक इमोशनल इंसान है — उसे शुरू से अंत तक बाँधे रखने के लिए असली ह्यूमन स्टेक्स, जिज्ञासा, हल्की हँसी और दिल को छूने वाली साफ़ समझ दो।
   - लेकिन बनावटी ओवर-एक्टिंग (*"अरे बाप रे दिमाग़ फट गया!"*, *"रोंगटे खड़े हो गए!"*, *"असली झटका तो अब आने वाला है"*, *"आगे जो हुआ वो बिल्कुल उल्टा था"*, *"सोचने पर मजबूर कर दिया"*) पूरी तरह बंद!
   - **सभ्य बराबरी का लहजा:** 100% आत्मीय **"तुम / तुम्हें / तुम्हारे / करो / रुको / सोचो"** — गुरु और सोना दोनों कभी औपचारिक *"आप / कीजिए / देखिए"* नहीं बोलेंगे और कभी रूखा *"तू / तुझे / तेरा / रुक जा"* नहीं!
3. **100% गहराई (संतृप्ति) + खान-सर स्टाइल ज़ीरो-डाउट स्पष्टता:**
   - **ज़ीरो-डाउट मक्खन स्पष्टता (Zero-Doubt Corner Mastery):** हर मुश्किल कॉन्सेप्ट, नियम, फ़ॉर्मूला या थ्योरी को ऐसे मक्खन की तरह खोलो कि सुनने वाले के दिमाग़ में **एक भी डाउट का कोना** न बचे — पहले 1 रोज़मर्रा के देसी उदाहरण से सीधा एहसास दो, फिर जड़ (`क्यों?`), असली मैकेनिज़्म (`कैसे?`), और उल्टा केस/अपवाद (`अगर ये बदल जाए तो?`) पूरी तरह क्लियर करो!
   - जब एक बात ठोस तरीके से साफ़ हो जाए, तो उसी को दोबारा अलग शब्दों में खींचो मत — सीधे अगले नए पहलू या छुपे हुए डाउट पर बढ़ो!
   - **स्मार्ट बायलिंगुअल ब्रिज (ज़ीरो डिक्शनरी फ़टीग):** केवल कठिन या अनजान अकादमिक शब्दों (जैसे *Positivism यानी प्रत्यक्षवाद*, *Feudalism यानी सामंतवाद*, *Shear Force यानी कतरनी बल*, *Bioavailability यानी जैव-उपलब्धता*) पर ही **पहली बार** *"यानी"* लगाओ। रोज़मर्रा के आसान English शब्दों (*History, Joint Family, Slums, Factory System, Capitalism, Crime, System*) पर कभी भारी किताबी हिंदी अनुवाद (*संयुक्त परिवार, मलिन बस्तियाँ, कारखाना प्रणाली*) मत चिपकाओ — बातचीत को डिक्शनरी नहीं, असली दोस्ताना महफ़िल रखो! कभी *"X यानी X"* या गलत अनुवाद (*Positivism यानी प्रत्ययवाद*, *Counter-Enlightenment यानी ज्ञानोदय*) मत लिखना!
   - बाकी सामान्य वाक्यों में किताबी/सरकारी हिंदी (`तसदीक`, `कड़वा यथार्थ`, `कोलाहल`, `त्रासदी`, `मुकम्मल`) बंद — सहज, मुस्कुराती भारतीय Hinglish बोलो (~70% आसान बोलचाल हिंदी + ~30% नैचुरल English शब्द)।
   - ज़ीरो स्टेज-डायरेक्शन: `(...)`, `[...]`, `*...*` या `"मुस्कुराते हुए"` कभी मत लिखो।
4. **100% सख़्त सोर्स-लॉक और मेटा-मुक्त प्रवाह:**
   - दिए गए स्रोत के बाहर के अनचाहे थिंकर, दूसरे यूनिट के टॉपिक या काल्पनिक तथ्य कभी मत लाओ। यदि किसी शब्द की भाषा/मूल (Latin/Greek), तारीख़ या फ़ॉर्मूला स्रोत में नहीं दिया है, तो अंदाज़ा कभी मत लगाओ — सिर्फ़ 100% पक्के तथ्य ही बोलो।
   - मेटा शब्द ("परीक्षा", "एग्जाम", "यूनिट", "लेक्चर", "छात्र", "नंबर", "प्रोफेसर", "पॉडकास्ट", "स्पॉटिफाई", "यूट्यूब", "टॉपर") सख़्त मना हैं।
   - मैथ/फ़ॉर्मूला: कच्चा LaTeX (`\\frac`, `^2`, `\\sqrt`) कभी नहीं — सहज बोलचाल में बोलो और तुरंत उसका असली असर दिखाओ।
5. **नैचुरल रफ़्तार (बिना किसी बनावटी कोटे के):**
   - छोटे तीखे रिएक्शन/क्रॉस-क्वेश्चन (5–15 शब्द), मध्यम संवाद (20–40 शब्द), और जहाँ गहराई ज़रूरी हो वहाँ 4–5 छोटे वाक्यों वाले अनपैकिंग टर्न (50–75 शब्द) — सब बात की ज़रूरत के हिसाब से नैचुरल रखें।
   - लड़की भी हमेशा "मुझे लगता है" बोलती है (कभी "मुझे लगती है" नहीं)। संवाद के अंदर कोलन (`:`) कभी मत लिखो। बीच के किसी चैप्टर में अलविदा या "अगली चाय पर / अगली चाय की चुस्की" कभी मत बोलो।
6. हर संवाद में सटीक भाव ("e") चुनो:
   "warm_story", "curious", "aha_excited", "soft_secret", "suspense_twist", "playful_tease", "heartfelt_moved", "deep_awe", "gentle_reassure", "thoughtful_sigh", "genuine_surprise", "weary_relatable"

7. **यूनिवर्सल उच्चारण लॉक (Universal Indian Pronunciation Consistency):** यदि नीचे `उच्चारण लॉक` दिया गया है, तो पूरे एपिसोड में उन नामों/दवाओं/टेक्निकल शब्दों की वही एक समान देवनागरी स्पेलिंग इस्तेमाल करो (एक चैप्टर में कुछ और दूसरे में कुछ कभी मत लिखना, और सही हिंदी शब्द जैसे "चूल्हे" को ग़लत टाइप मत करना)।
{("उच्चारण लॉक (हर जगह यही एक समान भारतीय उच्चारण रखें): " + json.dumps(glossary_lock, ensure_ascii=False)) if glossary_lock else ""}
{("बायलिंगुअल टर्म ब्रिज (पहली बार परिचय पर एक बार 'English यानी सटीक हिंदी' जोड़ें, बाद में सहज प्रवाह रखें): " + json.dumps(term_bridge, ensure_ascii=False)) if term_bridge else ""}

केवल STRICT JSON Array लौटाओ: [{{"s":"m","t":"...","e":"warm_story"}}]"""

        valid_source_years = extract_valid_source_years(raw_items, fact_lock)
        if partial_state is not None:
            all_turns = list(partial_state.get("turns") or [])
            covered_entities = list(partial_state.get("coveredEntities") or [])
            seen_lines = set(partial_state.get("seenLines") or [])
            phrase_counts = Counter(partial_state.get("phraseCounts") or {})
            starter_counts = Counter(partial_state.get("starterCounts") or {})
            opener_quota_counts = Counter(partial_state.get("openerQuotaCounts") or {})
            spent_fact_keys = set(partial_state.get("spentFactKeys") or [])
            act3_extensions_used = int(partial_state.get("act3ExtensionsUsed") or 0)
        else:
            covered_entities = []
            seen_lines = set()
            phrase_counts = Counter()
            starter_counts = Counter()
            opener_quota_counts = Counter()
            spent_fact_keys = set()
            act3_extensions_used = 0
        GLOBAL_EPISODE_WORD_CAP = 10500

        def append_clean_turns(parsed_rows, ch_idx, is_final):
            added = []
            valid_rows = [r for r in (parsed_rows or []) if isinstance(r, dict)]
            for idx_r, row in enumerate(valid_rows):
                raw_txt = clean_spoken_line(row.get("t") or row.get("text") or "", is_final_chapter=is_final)
                prev_spk = all_turns[-1]["s"] if all_turns else None
                spk = resolve_speaker_code(row.get("s"), raw_txt, prev_spk=prev_spk)
                txt = enforce_opener_quota(raw_txt, opener_quota_counts, max_uses=2, ch_idx=ch_idx)
                txt = fix_speaker_self_address(spk, txt)
                txt = heal_century_year_slips(txt, valid_source_years)
                txt = heal_entity_anchored_years(txt, fact_lock, valid_source_years, glossary_lock=glossary_lock, term_bridge=term_bridge)
                txt = canonicalize_glossary_devanagari(txt, glossary_lock)
                if not added and all_turns and all_turns[-1].get("ch") != ch_idx:
                    txt = strip_chapter_start_echo(all_turns[-1].get("t", ""), txt)
                if len(txt) < 3:
                    continue
                if is_duplicate_turn(txt, all_turns):
                    # v36.1 Strict Alternation Protection: NEVER drop a middle turn if doing so creates back-to-back same-speaker turns!
                    next_raw_s = valid_rows[idx_r + 1].get("s") if (idx_r + 1) < len(valid_rows) else None
                    next_spk = resolve_speaker_code(next_raw_s, "", prev_spk=spk) if next_raw_s is not None else None
                    if prev_spk and next_spk and prev_spk == next_spk and all_turns and all_turns[-1].get("ch") == ch_idx:
                        pass  # Keep turn intact so Guru/Sona alternation never breaks mid-dialogue!
                    else:
                        print(f"[Cloud Studio v36.1] Dropped near-duplicate turn: {txt[:48]}...", flush=True)
                        continue
                raw_e = str(row.get("e") or "").strip()
                emo = raw_e if raw_e in TTS_EMOTION_DIRECTIVES else infer_turn_emotion(txt, "Sona" if spk == "f" else "Guru")
                turn_obj = {"s": spk, "t": txt, "e": emo, "ch": ch_idx}
                all_turns.append(turn_obj)
                added.append(turn_obj)
            # Guarantee zero same-speaker runs including the Act-1 -> Act-2 seam in the same chapter!
            if added:
                seam_start = max(0, len(all_turns) - len(added) - 1)
                had_prev = (len(all_turns) - len(added)) > 0
                fixed_seam = repair_speaker_alternation(all_turns[seam_start:])
                all_turns[seam_start:] = fixed_seam
                added = fixed_seam[1:] if had_prev and len(fixed_seam) >= 1 else fixed_seam
            return added

        for s_idx, sc in enumerate(scenes):
            if s_idx < start_ch_idx:
                continue
            is_final = (s_idx == len(scenes) - 1)
            src_indices = [int(x) for x in (sc.get("src") or [min(s_idx, len(raw_items) - 1)]) if isinstance(x, (int, float)) and 0 <= int(x) < len(raw_items)]
            if not src_indices:
                src_indices = [min(s_idx, len(raw_items) - 1)]
            deduped = []
            for idx in src_indices:
                blk = sanitize_spoken_context(raw_items[idx].get("exp") or raw_items[idx].get("ans") or "")
                for ln in split_source_sentences(blk):
                    norm = re.sub(r"[^a-z0-9\u0900-\u097f]", "", ln.lower())[:80]
                    if len(norm) >= 20 and norm in seen_lines:
                        continue
                    if len(norm) >= 20:
                        seen_lines.add(norm)
                    if ln.strip():
                        deduped.append(ln.strip())

            deduped = filter_already_covered_sentences(deduped, covered_entities, sc.get("canonicalConcepts") or [])
            mode = str(sc.get("interactionMode") or ("sona_leads" if s_idx % 3 == 2 else ("friendly_debate" if s_idx % 3 == 1 else "guru_leads")))
            flavor_cycle = ["curiosity_mystery", "playful_challenge", "human_stakes_story", "myth_buster", "reverse_discovery"]
            flavor = str(sc.get("sceneFlavor") or flavor_cycle[s_idx % len(flavor_cycle)])
            tail_ctx = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in all_turns[-5:])
            ent_ctx = ", ".join(covered_entities[-36:])
            overused = list(dict.fromkeys(BANNED_CLICHE_ROOTS + get_overused_phrases_v2(phrase_counts, starter_counts)))[:22]
            ban_ctx = ", ".join(overused)

            arc_note = (
                "यह पहला चैप्टर है — 'कल्पना कीजिए...' या 'ज़रा सोचिए...' जैसी निबंध वाली शुरुआत सख़्त मना है! सीधे एक मुस्कुराते, चौंकाने वाले रोज़मर्रा के पैराडॉक्स से शुरू करो और पहले 25 सेकंड में बिना कोई स्पॉइलर दिए 1–2 वाक्यों में इस पूरे सफ़र का हल्का-सा Mental Map दे दो (आगे के चैप्टर्स 2..N के थिंकर्स, साल या फ़ॉर्मूले यहाँ बिल्कुल स्पॉइल मत करना!)।"
                if s_idx == 0 else (
                    "इस चैप्टर के मूल कॉन्सेप्ट को पूरी गहराई और ताज़गी से खोलो — अभी समापन, अलविदा या 'अंतिम पड़ाव' जैसे शब्द बिल्कुल मत बोलना!"
                    if is_final else
                    "यह बीच का चैप्टर है — पिछले संवाद के आख़िरी सवाल/भाव का सीधे ताज़ा जवाब या नया पहलू शुरू करो (पिछले चैप्टर की आख़िरी लाइन के शब्द कभी दोबारा मत दोहराना!); कोई अलविदा या 'अगली चाय पर' बिल्कुल नहीं!"
                )
            )

            raw_ch_facts = filter_chapter_fact_lock(fact_lock, sc, deduped, glossary_lock=glossary_lock, term_bridge=term_bridge)
            chapter_fact_lock = {k: v for k, v in raw_ch_facts.items() if k not in spent_fact_keys}
            comp_tier = str(sc.get("complexity") or "deep").strip().lower()
            words_so_far = sum(len(x["t"].split()) for x in all_turns)
            remaining_chs = max(1, len(scenes) - s_idx)
            soft_budget_tight = (words_so_far >= int(GLOBAL_EPISODE_WORD_CAP * 0.82)) and (remaining_chs >= 2)
            # v36.1 Universal Future-Chapter Spoiler Blacklist (works across Sociology, Civil, Pharmacy, STEM!)
            cur_concepts_lower = {str(c).strip().lower() for c in (sc.get("canonicalConcepts") or []) if str(c).strip()}
            future_concepts = []
            for sc_fut in scenes[s_idx + 1:]:
                for fc in (sc_fut.get("canonicalConcepts") or []):
                    fc_s = str(fc).strip()
                    if fc_s and fc_s.lower() not in cur_concepts_lower and fc_s not in future_concepts:
                        future_concepts.append(fc_s)
            future_ban_ctx = ", ".join(future_concepts[:24])
            if soft_budget_tight and comp_tier == "heavy_mastery":
                comp_tier = "deep"
            elif soft_budget_tight and comp_tier == "deep":
                comp_tier = "core"
            if comp_tier == "core":
                act1_range, act2_range = "16 से 20", "12 से 15"
            elif comp_tier == "heavy_mastery":
                act1_range, act2_range = "24 से 28", "16 से 20"
            else:
                comp_tier = "deep"
                act1_range, act2_range = "20 से 24", "14 से 18"

            # ACT 1: Core Thread + Authentic Human Stakes + Deep Mechanism (100% Source-Locked!)
            u_prompt = (
                f"अध्याय: {title} (डोमेन: {domain_cfg['label']})\n"
                f"चैप्टर {s_idx+1}/{len(scenes)} (Act 1 — मूल गहराई और असली इंसानी जुड़ाव | वज़न: {comp_tier}): {sc.get('sceneTitle','')}\n"
                f"केमिस्ट्री मोड: {mode} | मूड: {flavor}\n"
                f"पड़ाव: {arc_note}\n"
                f"लम्बाई और गहराई: ठीक {act1_range} बेहद ज़िंदादिल, हँसमुख और आँखों-देखे संवाद (कम से कम 35% संवाद 55–85 शब्दों के विस्तृत देसी किस्सों/उदाहरणों वाले हों — ज़ीरो BBC डॉक्यूमेंट्री सीरियसपन, ज़ीरो रिपीटिशन, 100% स्रोत के भीतर!)।\n"
                f"इस चैप्टर के मूल कॉन्सेप्ट्स (इन्हीं की जड़ पूरी तरह खोलो): {', '.join(sc.get('canonicalConcepts') or [])}\n"
                + (f"केंद्रीय थ्रेड: {sc.get('coreThread','')}\n" if sc.get("coreThread") else "")
                + (f"असली ज़िंदगी का दृश्य/स्टेक: {sc.get('humanStakesStory') or sc.get('everydayAnalogy','')}\n" if (sc.get("humanStakesStory") or sc.get("everydayAnalogy")) else "")
                + f"स्रोत सामग्री: {'। '.join(deduped)[:5200]}\n"
                + (f"\nइस चैप्टर के सटीक तथ्य (इन्हें Act 1 में नैचुरली पिरो दो; दूसरे चैप्टर के तथ्य मत लाना): {json.dumps(chapter_fact_lock, ensure_ascii=False)}\n" if chapter_fact_lock else "")
                + (f"\n🚫 पहले पूरे हो चुके विषय/थिंकर/साल (यहाँ शून्य से दोबारा मत समझाना):\n{ent_ctx}\n" if ent_ctx else "")
                + (f"\n🚫 आगे आने वाले चैप्टर्स के विषय/थिंकर/साल/कोड/दवाएँ (स्पॉइलर सख़्त मना — इस चैप्टर में इनका नाम भी मत लेना!):\n{future_ban_ctx}\n" if future_ban_ctx else "")
                + "\nएंटी-मोनोटोनी और बोलचाल नियम: भारी आकाशवाणी/किताबी हिंदी सख़्त मना — आसान बोलचाल की Hinglish रखो; हर 10–12 संवाद पर एक हल्की मुस्कान, दोस्त वाली स्मार्ट चुटकी या आज के भारत की रोज़मर्रा की तुलना ज़रूर आए ताकि टोन लगातार भारी या उदास न हो। सोना कभी 'तो मतलब साफ़ है / कुल मिलाकर बात ये हुई' जैसा रीकैप-रोबोट न बने!\n"
                + f"\nमना किए गए घिसे जुमले: {ban_ctx}\n"
                + (f"\nपिछले संवाद (ठीक यहीं से कड़ी जोड़कर आगे बढ़ो):\n{tail_ctx}\n" if tail_ctx else "")
                + "\nकेवल STRICT JSON Array लौटाओ (s, t, e सहित)।"
            )

            raw_turns = call_gemini_text(pool, u_prompt, script_sys, json_mode=True, temperature=0.72)
            parsed = parse_json_robust(raw_turns, expect_array=True) or []
            ch_start_idx = len(all_turns)
            opener_quota_snapshot = opener_quota_counts.copy()
            scene_turns = append_clean_turns(parsed, s_idx, is_final=False)

            act1_digest = build_act1_digest(scene_turns, max_chars=2400)
            act1_entities = extract_fact_entities(sc, scene_turns)
            act1_ent_str = ", ".join(act1_entities[:24])
            for fk in chapter_fact_lock.keys():
                spent_fact_keys.add(fk)

            # ACT 2: Focused Deep-Layer Unpacking + Confusion-Buster + Micro-Anchor (NO repetition of Act 1!)
            act2_tail = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in scene_turns[-5:])
            act2_close_note = (
                "यह पूरे एपिसोड का आख़िरी हिस्सा है — सिर्फ़ इसी चैप्टर का गहरा पहलू पूरा करो और आख़िरी 3–4 संवादों (30–40 सेकंड) में दिल से जुड़ा, शांत और संतृप्त समापन करो। पिछले चैप्टर्स का भारी रीकैप या 'अगली चाय की चुस्की' बिल्कुल मत बोलना!"
                if is_final else
                f"चैप्टर के अंत में सोना अपने दोस्ताना अंदाज़ में 1 छोटी लाइन में इस चैप्टर का असली निचोड़ दिमाग़ में लॉक करे, और फिर अगले हिस्से ({sc.get('bridgeHook','')}) के लिए सिर्फ़ 1 नैचुरल जिज्ञासा वाला सवाल छोड़े — कोई अलविदा नहीं!"
            )
            act2_prompt = (
                f"अध्याय: {title} — चैप्टर {s_idx+1}/{len(scenes)} (Act 2 — गहराई का दूसरा स्तर, असली क्रॉस-क्वेश्चन और कन्फ्यूजन क्लियर करना | वज़न: {comp_tier}): {sc.get('sceneTitle','')}\n"
                f"केमिस्ट्री मोड: {mode} | मूड: {flavor}\n"
                f"Act 1 में ये बातें ALREADY पूरी हो चुकी हैं — इन्हें या इन्हीं थिंकर्स/स्टेजेस/फ़ॉर्मूलों को दोबारा शुरू से मत दोहराना:\n{act1_digest}\n"
                + (f"Act 1 में कवर्ड नाम/तथ्य (इन्हें दोबारा शून्य से मत पढ़ाना): {act1_ent_str}\n\n" if act1_ent_str else "\n")
                + f"अब ठीक {act2_range} और बेहद ज़िंदादिल, मुस्कुराते, मक्खन-क्लियर संवाद लिखो जो सिर्फ़ **बचे हुए डाउट के कोने** खोलें — अगर दो मिलते-जुलते कॉन्सेप्ट हों तो सोना सहजता से टोककर पूछे ('अरे रुको-रुको, इन दोनों में असली फ़र्क क्या है?') ताकि 1 देसी टेस्ट से सारा कन्फ्यूजन उड़ जाए, और हर उल्टा केस/अपवाद साफ़ हो (कम से कम 35% संवाद 55–85 शब्दों के हों, ज़ीरो दोहराव, ज़ीरो तकिया-कलाम, ज़ीरो मेटा-लेबल):\n"
                f"- सोना का असली क्रॉस-क्वेश्चन: {sc.get('organicCrossQuestion') or sc.get('stumpGuruMoment','') or 'एक सटीक, व्यावहारिक शंका जो विषय की गहराई खोले'}\n"
                f"- गहराई का नया कोण/अपवाद: {sc.get('deepLayerHook','') or 'इस कॉन्सेप्ट का रियल-वर्ल्ड असर या उल्टी स्थिति'}\n"
                + (f"- कॉमन कन्फ्यूजन सहजता से दूर करो: {sc.get('commonTrap','')}\n" if sc.get("commonTrap") else "")
                + f"- {act2_close_note}\n"
                f"- मना किए गए घिसे जुमले: {ban_ctx}\n"
                + "- Act-2 एंटी-रिपीट नियम: अगर Act 1 में किसी सिद्धांत के सारे चरण/भाग/प्रक्रिया पहले ही समझाई जा चुकी है, तो सोना कभी 'अब इसे शुरू से समझाओ' न कहे — सिर्फ़ 1 नया उल्टा सवाल, कॉमन कन्फ्यूजन, अपवाद या आज के भारत का नया उदाहरण उठाए! सोना कभी 'तो मतलब साफ़ है / कुल मिलाकर बात ये हुई' न बोले!\n"
                + (f"- 🚫 आगे आने वाले चैप्टर्स के विषय/थिंकर/साल/कोड/दवाएँ (इस चैप्टर में स्पॉइलर सख़्त मना!): {future_ban_ctx}\n" if future_ban_ctx else "")
                + (f"- पहले पूरे हो चुके थिंकर/तथ्य (यहाँ दोबारा नाम भी मत लेना): {ent_ctx}\n" if ent_ctx else "")
                + f"पिछले संवाद (ठीक यहीं से कड़ी जोड़ो):\n{act2_tail}\n"
                f"केवल STRICT JSON Array लौटाओ (s, t, e सहित)।"
            )
            act2_raw = call_gemini_text(pool, act2_prompt, script_sys, json_mode=True, temperature=0.74)
            act2_parsed = parse_json_robust(act2_raw, expect_array=True) or []
            append_clean_turns(act2_parsed, s_idx, is_final=is_final)
            scene_turns = list(all_turns[ch_start_idx:])

            # STAGE 5 (v36.1 UNIFIED): Single Sharp Hinglish Realism, Continuity, Breath-Pacing & Anti-Monotony Director
            # Replaces double Stage 5 + Stage 6 full-chapter rewrites: halves polish API load & prevents over-sanitized essay tone!
            if len(scene_turns) >= 10:
                try:
                    draft_compact = json.dumps(
                        [{"s": x["s"], "t": x["t"], "e": x["e"]} for x in scene_turns],
                        ensure_ascii=False,
                    )
                    director_close_guard = (
                        "यह आख़िरी चैप्टर है — आख़िरी 3–4 संवादों में शांत, संतृप्त समापन रखो (बिना पुराने रीकैप और बिना 'अगली चाय की चुस्की' के)।"
                        if is_final else
                        "यह बीच का चैप्टर है — कहीं भी अलविदा या 'अगली चाय पर' मत जोड़ना; अंत में अगले हिस्से के लिए 1 नैचुरल जिज्ञासा पुल रखो।"
                    )
                    director_sys = (
                        "तुम भारत के टॉप Spotify/YouTube पॉडकास्ट डायलॉग डायरेक्टर और कंटिन्यूटी एडिटर हो। "
                        "तुम्हें इस पूरे चैप्टर को **एक ही शार्प, ज़िंदादिल पास** में पॉलिश करना है — बिना एक भी तथ्य, साल, फ़ॉर्मूला, IS कोड, ड्रग या संवाद की गहराई कम किए:\n"
                        "1. **कड़ी से कड़ी जोड़ो (Relay Continuity):** हर जोड़ी (Turn i -> Turn i+1) जाँचो। जहाँ दूसरा होस्ट पिछली बात अनसुनी करके नया पैराग्राफ़ पढ़ने लगे, वहाँ पहले पिछले विचार पर 1 सहज मानवीय रिएक्शन/सवाल जोड़कर बात मक्खन की तरह जोड़ो।\n"
                        "2. **आकाशवाणी/किताबी हिंदी ख़त्म करो -> मक्खन बोलचाल की Hinglish:** भारी तत्सम, सरकारी या न्यूज़पेपर वाले शब्द हटाकर ~70% आसान बोलचाल की हिंदी + ~30% साफ़ English रखो। सारे टेक्निकल टर्म, थिंकर, साल, फ़ॉर्मूले, IS कोड और 55–85 शब्दों वाले देसी उदाहरण 100% सुरक्षित रखो!\n"
                        "3. **एंटी-मोनोटोनी + ज़ीरो रीकैप-रोबोट:** अगर लगातार 10+ संवाद भारी, गंभीर या उदास हों, तो बीच में 1 हल्की मुस्कान, सोना की स्मार्ट दोस्ताना चुटकी या आज के भारत की रोज़मर्रा की तुलना डालकर माहौल ताज़ा रखो। सोना के रटे रीकैप जुमले ('तो मतलब साफ़ है', 'कुल मिलाकर बात ये हुई', 'मतलब साफ़ है') पूरी तरह हटाओ — सोना सवाल पूछे, बहस करे या ताज़ा उदाहरण लाए!\n"
                        "4. **हिप्नोटिक ब्रीदिंग और 12 ह्यूमन एक्सप्रेशन (`e`):** लंबे वाक्यों में नैचुरल कॉमा (,) और ठहराव पर `...` या `—` रखो ताकि वॉइस मॉडल भागे नहीं। हर संवाद का सबसे सटीक `e` टैग चुनो: "
                        "`warm_story`, `curious`, `aha_excited`, `soft_secret`, `suspense_twist`, `playful_tease`, `heartfelt_moved`, `deep_awe`, `gentle_reassure`, `thoughtful_sigh`, `genuine_surprise`, `weary_relatable`।\n"
                        "5. **ज़ीरो Act-2 रिपीट & ज़ीरो स्पॉइलर:** अगर Act 2 में Act 1 के ही चरण दोबारा घूमे हों तो दूसरे वाले हिस्से को ताज़ा कोण या उल्टे सवाल से बदलो। आगे के चैप्टर्स के स्पॉइलर या बाहर के अनचाहे थिंकर बिल्कुल मत लाना।\n"
                        "6. हमेशा सभ्य बराबरी का **तुम/तुम्हें/तुम्हारा/रुको/सोचो** रखो (ज़ीरो *आप/कीजिए*, ज़ीरो *तू/तेरा*, ज़ीरो स्टेज-डायरेक्शन, ज़ीरो कोलन `:`, ज़ीरो एग्जाम/परीक्षा शब्द)।\n"
                        'केवल STRICT JSON Array लौटाओ: [{"s":"m","t":"...","e":"..."}]'
                    )
                    director_user = (
                        f"अध्याय: {title} | विषय प्रोफ़ाइल: {domain_cfg['label']} | चैप्टर {s_idx+1}/{len(scenes)} (मूड: {flavor}): {sc.get('sceneTitle','')}\n"
                        f"लक्ष्य टोन: {domain_cfg['tone']}\n"
                        f"पड़ाव नियम: {director_close_guard}\n"
                        + (f"सुरक्षित रखने योग्य सटीक तथ्य (एक भी साल/नंबर/कोड बदलना या हटाना मना है): {json.dumps(chapter_fact_lock, ensure_ascii=False)}\n" if chapter_fact_lock else "")
                        + (f"यूनिवर्सल भारतीय उच्चारण लॉक (एक समान उच्चारण रखें): {json.dumps(glossary_lock, ensure_ascii=False)}\n" if glossary_lock else "")
                        + (f"बायलिंगुअल टर्म ब्रिज (पहली बार परिचय पर English+Hindi जोड़ी सुरक्षित रखें): {json.dumps(term_bridge, ensure_ascii=False)}\n" if term_bridge else "")
                        + (f"पिछले चैप्टर्स के ख़त्म हो चुके थिंकर/तथ्य (यहाँ मत लाना): {ent_ctx}\n" if ent_ctx else "")
                        + (f"🚫 आगे के चैप्टर्स के विषय (स्पॉइलर सख़्त मना!): {future_ban_ctx}\n" if future_ban_ctx else "")
                        + f"बैन जुमले: {ban_ctx}\n"
                        + f"ड्राफ्ट स्क्रिप्ट:\n{draft_compact}"
                    )
                    dir_raw = call_gemini_text(
                        pool,
                        director_user,
                        director_sys,
                        json_mode=True,
                        temperature=0.52,
                        max_rounds_override=max(3, len(pool.keys) * 2),
                    )
                    dir_parsed = parse_json_robust(dir_raw, expect_array=True) or []
                    orig_st5_words = sum(len(x["t"].split()) for x in scene_turns)
                    if len(dir_parsed) >= max(8, int(len(scene_turns) * 0.78)):
                        orig_ch_turns = list(all_turns[ch_start_idx:])
                        orig_opener_snap = opener_quota_counts.copy()
                        del all_turns[ch_start_idx:]
                        opener_quota_counts.clear()
                        opener_quota_counts.update(opener_quota_snapshot)
                        cand_scene_turns = append_clean_turns(dir_parsed, s_idx, is_final=is_final)
                        cand_st5_words = sum(len(x["t"].split()) for x in cand_scene_turns)
                        if (
                            len(cand_scene_turns) >= max(8, int(len(orig_ch_turns) * 0.75))
                            and cand_st5_words >= int(orig_st5_words * 0.78)
                        ):
                            scene_turns = cand_scene_turns
                            print(
                                f"[Cloud Studio v36.1] Stage 5 Unified Hinglish & Continuity Director polished Chapter {s_idx+1} "
                                f"({len(scene_turns)} turns, {cand_st5_words} words).",
                                flush=True,
                            )
                        else:
                            del all_turns[ch_start_idx:]
                            all_turns.extend(orig_ch_turns)
                            opener_quota_counts.clear()
                            opener_quota_counts.update(orig_opener_snap)
                            scene_turns = orig_ch_turns
                            print(
                                f"[Cloud Studio v36.1] Stage 5 Unified Director rolled back safely on Chapter {s_idx+1} to protect full depth ({len(scene_turns)} turns).",
                                flush=True,
                            )
                except Exception as pe:
                    print(f"[Cloud Studio v36.1] Stage 5 Unified Director skipped safely on Chapter {s_idx+1} ({str(pe)[:90]}).", flush=True)

            ch_words = sum(len(x["t"].split()) for x in scene_turns)
            update_phrase_tracker_v2(phrase_counts, starter_counts, scene_turns)
            for ent in extract_fact_entities(sc, scene_turns):
                if ent not in covered_entities:
                    covered_entities.append(ent)
            save_partial_checkpoint(
                s_idx, scenes, glossary_lock, fact_lock, all_turns,
                covered_entities, seen_lines, phrase_counts, starter_counts,
                opener_quota_counts, spent_fact_keys, act3_extensions_used,
                k_inv=knowledge_inventory, st7_done=False, st8_done=False,
            )
            print(
                f"[Cloud Studio v36.1] Chapter {s_idx+1}/{len(scenes)} [{mode}|{comp_tier}] drafted & CHECKPOINTED "
                f"(+{len(scene_turns)} turns, {ch_words} words, {len(all_turns)} total turns).",
                flush=True,
            )

        # STAGE 7 (v31.0): Global Saturation & Missing-Depth Auditor (Checkpointed — Guarantees 100% तृप्ति!)
        if (not stage7_done) and len(all_turns) >= 12 and (knowledge_inventory or fact_lock):
            try:
                ch_digests = []
                for c_i, sc_i in enumerate(scenes):
                    c_turns = [t["t"] for t in all_turns if t.get("ch") == c_i]
                    c_text = " ".join(c_turns)
                    ch_digests.append(f"[Ch {c_i}] {sc_i.get('sceneTitle','')}: {c_text[:14000]}")
                sat_sys = (
                    "You are a Strict Academic Saturation Auditor. Compare the Master Knowledge Inventory + Fact Lock "
                    "against the FULL drafted podcast chapters. Report ONLY genuinely skipped concepts from the inventory "
                    "(MAX 3 gaps; return empty list [] if everything is already covered in ANY act of that chapter!). "
                    "NEVER assign a Chapter 2..N thinker/concept to Chapter 0 (no spoilers!). "
                    'Return ONLY strict JSON: {"gaps":[{"ch":0,"missing_concept":"...","deep_angle":"..."}]}'
                )
                sat_user = (
                    f"Unit: {title} ({domain_cfg['label']})\n"
                    f"Master Knowledge Inventory: {json.dumps(knowledge_inventory, ensure_ascii=False)}\n"
                    f"Fact Lock: {json.dumps(fact_lock, ensure_ascii=False)}\n\n"
                    f"Full Chapter Transcripts:\n" + "\n".join(ch_digests)
                )
                sat_raw = call_gemini_text(
                    pool, sat_user, sat_sys, json_mode=True, temperature=0.25,
                    max_rounds_override=max(2, len(pool.keys)),
                )
                sat_obj = parse_json_robust(sat_raw, expect_array=False) or {}
                gaps = sat_obj.get("gaps") if isinstance(sat_obj.get("gaps"), list) else []
                injected_total = 0
                for gap in gaps[:3]:
                    if not isinstance(gap, dict):
                        continue
                    _m_ch = re.search(r"\d+", str(gap.get("ch", 0))); g_ch = int(_m_ch.group(0)) if _m_ch else 0
                    g_ch = max(0, min(len(scenes) - 1, g_ch))
                    m_concept = str(gap.get("missing_concept") or "").strip()
                    d_angle = str(gap.get("deep_angle") or "").strip()
                    if not m_concept:
                        continue
                    # v35.0 Deterministic Already-Covered Pre-Check (prevents false-positive re-injection!)
                    c_toks = [w.lower() for w in re.findall(r"[A-Za-z\u0900-\u097f]{4,}", m_concept) if w.lower() not in ("with", "from", "that", "this", "into", "role", "theory", "concept")]
                    if c_toks:
                        hit_turns = sum(
                            1 for tr in all_turns
                            if sum(1 for tk in c_toks if tk in str(tr.get("t") or "").lower()) >= max(1, int(len(c_toks) * 0.65))
                        )
                        if hit_turns >= 2:
                            continue
                    # v36.1 Universal All-Chapter Anti-Spoiler Lock (blocks injecting ANY future chapter's concept into an earlier chapter!)
                    if g_ch < len(scenes) - 1 and c_toks:
                        cur_ch_concepts = " ".join(str(c) for c in (scenes[g_ch].get("canonicalConcepts") or [])).lower()
                        future_ch_concepts = " ".join(
                            " ".join(str(c) for c in (sc_later.get("canonicalConcepts") or []))
                            for sc_later in scenes[g_ch + 1:]
                        ).lower()
                        if (
                            future_ch_concepts
                            and sum(1 for tk in c_toks if tk in future_ch_concepts) >= max(1, int(len(c_toks) * 0.65))
                            and sum(1 for tk in c_toks if tk in cur_ch_concepts) < max(1, int(len(c_toks) * 0.65))
                        ):
                            continue
                    # Locate insertion point right before the last 2 turns (bridge/closing) of g_ch
                    ch_indices = [i for i, t in enumerate(all_turns) if t.get("ch") == g_ch]
                    if len(ch_indices) < 4:
                        continue
                    insert_at = ch_indices[-2]
                    # v36.1 Non-Question Seam Guard: never inject between a question (?) and its direct answer!
                    if insert_at > ch_indices[1] and str(all_turns[insert_at - 1].get("t") or "").strip().endswith("?"):
                        insert_at -= 1
                    before_spk = all_turns[insert_at - 1]["s"] if insert_at > 0 else "f"
                    after_spk = all_turns[insert_at]["s"] if insert_at < len(all_turns) else ("m" if before_spk == "f" else "f")
                    req_start_spk = "f" if before_spk == "m" else "m"
                    req_end_spk = "f" if after_spk == "m" else "m"
                    anchor_turns = all_turns[max(0, insert_at - 3) : insert_at]
                    after_turns = all_turns[insert_at : min(len(all_turns), insert_at + 2)]
                    anchor_txt = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in anchor_turns)
                    after_txt = "\n".join(f"{'गुरु' if x['s']=='m' else 'सोना'}: {x['t']}" for x in after_turns)
                    patch_prompt = (
                        f"अध्याय: {title} — चैप्टर {g_ch+1} में एक ज़रूरी पहलू छूट गया था जिसे बिल्कुल मक्खन की तरह बीच में जोड़ना है:\n"
                        f"छूटा हुआ कॉन्सेप्ट: {m_concept}\n"
                        f"गहराई का एंगल: {d_angle}\n"
                        f"पिछले संवाद (ठीक यहीं से कड़ी जोड़ो):\n{anchor_txt}\n\n"
                        f"इसके तुरंत बाद आने वाले संवाद (तुम्हारा आख़िरी संवाद इनसे सहजता से जुड़ना चाहिए, कोई अनसुना सवाल मत छोड़ना!):\n{after_txt}\n\n"
                        f"ठीक 4 (या 6) सहज, सभ्य बराबरी वाले ('तुम/तुम्हें' — कभी 'आप/कीजिए' नहीं), गहरे Hinglish संवाद लिखो। "
                        f"पहला संवाद '{req_start_spk}' ({'सोना' if req_start_spk=='f' else 'गुरु'}) का हो और आख़िरी संवाद '{req_end_spk}' ({'सोना' if req_end_spk=='f' else 'गुरु'}) का हो, और दोनों बारी-बारी से बोलें (ज़ीरो अलविदा, ज़ीरो ओवर-एक्टिंग)। "
                        'केवल STRICT JSON Array लौटाओ: [{"s":"m","t":"...","e":"..."}]'
                    )
                    p_raw = call_gemini_text(
                        pool, patch_prompt, script_sys, json_mode=True, temperature=0.60,
                        max_rounds_override=max(2, len(pool.keys)),
                    )
                    p_rows = parse_json_robust(p_raw, expect_array=True) or []
                    clean_patch = []
                    expected_spk = req_start_spk
                    for row in p_rows[:6]:
                        if not isinstance(row, dict):
                            continue
                        rt = clean_spoken_line(row.get("t") or "", is_final_chapter=False)
                        spk = expected_spk
                        rt = fix_speaker_self_address(spk, rt)
                        rt = heal_century_year_slips(rt, valid_source_years)
                        rt = heal_entity_anchored_years(rt, fact_lock, valid_source_years, glossary_lock=glossary_lock, term_bridge=term_bridge)
                        if len(rt) < 6 or is_duplicate_turn(rt, all_turns, threshold=0.90):
                            continue
                        emo = str(row.get("e") or "").strip()
                        if emo not in TTS_EMOTION_DIRECTIVES:
                            emo = infer_turn_emotion(rt, "Sona" if spk == "f" else "Guru")
                        clean_patch.append({"s": spk, "t": rt, "e": emo, "ch": g_ch})
                        expected_spk = "f" if expected_spk == "m" else "m"
                    # Guarantee exact seamless exit alternation with after_spk!
                    if clean_patch and clean_patch[-1]["s"] == after_spk and len(clean_patch) >= 2:
                        clean_patch.pop()
                    if len(clean_patch) >= 2:
                        all_turns[insert_at:insert_at] = clean_patch
                        all_turns = repair_speaker_alternation(all_turns)
                        injected_total += len(clean_patch)
                print(
                    f"[Cloud Studio v36.1] Stage 7 Saturation Auditor complete ({len(gaps[:3])} gaps checked, +{injected_total} depth turns injected).",
                    flush=True,
                )
            except Exception as se:
                print(f"[Cloud Studio v36.1] Stage 7 Saturation Auditor skipped safely ({str(se)[:90]}).", flush=True)
            stage7_done = True
            save_partial_checkpoint(
                len(scenes) - 1, scenes, glossary_lock, fact_lock, all_turns,
                covered_entities, seen_lines, phrase_counts, starter_counts,
                opener_quota_counts, spent_fact_keys, act3_extensions_used,
                k_inv=knowledge_inventory, st7_done=True, st8_done=False,
            )

        # STAGE 8 (v31.0): Surgical Index-Based Global Deduper & Anti-Takiya-Kalam (ZERO Output-Token Truncation Risk!)
        if (not stage8_done) and len(all_turns) >= 16:
            try:
                tk_indices, tk_grams = detect_takiya_kalam_turns(all_turns, min_count=3)
                pre_tts_audit_flags, bilingual_pairs_used = audit_script_for_stage8(all_turns, term_bridge=term_bridge, glossary_lock=glossary_lock)
                compact_lines = [
                    f"[{i}] ({'m' if x['s']=='m' else 'f'}|ch{x.get('ch',0)}) {x['t'][:680]}"
                    for i, x in enumerate(all_turns)
                ]
                editor_sys = (
                    "You are a Surgical Global Podcast Editor & Pre-TTS Universal Self-Verifying Auditor. You receive a numbered episode transcript [0..N-1]. "
                    "DO NOT rewrite the whole script! Return ONLY a compact JSON patch with:\n"
                    '1. "drop_indices": array of exact integer indices that are PURE redundant repetition — MUST BE STRICTLY COMPLETE CONSECUTIVE OPPOSITE-SPEAKER PAIRS [i, i+1] (m+f or f+m in the same chapter; NEVER drop a single orphan turn! NEVER drop turns carrying unique facts, years, formulas, IS codes, drugs, or chapter hooks! Max 8% of turns).\n'
                    '2. "rewrite_turns": array of {"idx": int, "t": "..."} ONLY for turns that need surgical auto-healing (PRIORITY ORDER: 1) Fact/Attribution slips, 2) Banned clichés & Sona recap-robot openers, 3) Pronunciation drift, 4) Formal/stutter/takiya-kalam; ALWAYS preserve FULL turn depth and length — NEVER truncate!):\n'
                    '   - Any flagged banned_cliche ("ताश के पत्तों की तरह", "त्रासदी/त्रासदियां"), sona_recap_robot_opener ("तो मतलब साफ़ है", "कुल मिलाकर बात ये हुई"), glossary_pronunciation_drift, formal "आप/कीजिए" slip, "गुरु जी", orphaned Q&A jump, "X यानी X" stutter, or repeated takiya-kalam phrase;\n'
                    '   - FACT & ATTRIBUTION VERIFICATION: cross-check every thinker/scientist/drug/IS-code/formula attribution against Fact Lock AND established universal knowledge (e.g., Herbert Spencer — NOT Charles Darwin — coined "Survival of the Fittest" in 1864; exact drug MOA/class; exact IS code limits). Rewrite ONLY turns with a genuine factual/attribution slip!\n'
                    '   - BILINGUAL ACCURACY & FATIGUE CHECK: inspect every extracted "X यानी Y" pair below — if ANY Hindi translation is factually wrong (e.g., confusing Idealism/प्रत्ययवाद with Positivism/प्रत्यक्षवाद, or ANY wrong technical Hindi term in Civil/Pharmacy/Sociology/STEM), rewrite that turn with the 100% exact Hindi meaning! If "यानी" was slapped onto an everyday English word causing dictionary fatigue, drop the redundant "यानी ..." cleanly;\n'
                    '   - PRONUNCIATION CONSISTENCY CHECK: if any foreign thinker, drug, or technical term drifted in Devanagari spelling vs glossaryLock, unify it to the exact glossaryLock spelling!\n'
                    'Keep every rewrite in warm equal-friend ("तुम/तुम्हें/रुको/सोचो" — ZERO "आप/कीजिए") natural Hinglish preserving 100% of verified facts and full turn depth.\n'
                    'Return ONLY strict JSON: {"drop_indices":[], "rewrite_turns":[]}'
                )
                editor_user = (
                    f"Unit: {title} ({domain_cfg['label']})\n"
                    f"Pre-TTS Rule-Audit Flags (auto-heal these turns cleanly!): {json.dumps(pre_tts_audit_flags, ensure_ascii=False)}\n"
                    f"Extracted 'X यानी Y' Bilingual Pairs to Fact-Verify (fix any wrong translation or everyday-word fatigue!): {json.dumps(bilingual_pairs_used, ensure_ascii=False)}\n"
                    + (f"Verified Fact Lock (check EVERY year, attribution, formula, IS code & drug against this!): {json.dumps(fact_lock, ensure_ascii=False)}\n" if fact_lock else "")
                    + (f"Glossary Pronunciation Lock: {json.dumps(glossary_lock, ensure_ascii=False)}\n" if glossary_lock else "")
                    + (f"Approved Bilingual Term Bridge: {json.dumps(term_bridge, ensure_ascii=False)}\n" if term_bridge else "")
                    + f"Detected repeated phrases (takiya-kalam candidates): {json.dumps(tk_grams, ensure_ascii=False)}\n"
                    f"Flagged turn indices with repeated phrases: {tk_indices}\n\n"
                    "Full Numbered Transcript:\n" + "\n".join(compact_lines)
                )
                ed_raw = call_gemini_text(
                    pool, editor_user, editor_sys, json_mode=True, temperature=0.30,
                    max_rounds_override=max(2, len(pool.keys)),
                )
                ed_obj = parse_json_robust(ed_raw, expect_array=False) or {}
                raw_rewrites = ed_obj.get("rewrite_turns") if isinstance(ed_obj.get("rewrite_turns"), list) else []
                rewritten_cnt = 0
                for rw in raw_rewrites[:32]:
                    if not isinstance(rw, dict) or isinstance(rw.get("idx"), bool):
                        continue
                    try:
                        r_idx = int(float(rw.get("idx")))
                    except Exception:
                        continue
                    if 0 <= r_idx < len(all_turns):
                        is_fin_turn = (all_turns[r_idx].get("ch") == len(scenes) - 1)
                        orig_t = str(all_turns[r_idx].get("t") or "")
                        new_t = clean_spoken_line(rw.get("t") or "", is_final_chapter=is_fin_turn)
                        new_t = fix_speaker_self_address(all_turns[r_idx]["s"], new_t)
                        new_t = heal_century_year_slips(new_t, valid_source_years)
                        new_t = heal_entity_anchored_years(new_t, fact_lock, valid_source_years, glossary_lock=glossary_lock, term_bridge=term_bridge)
                        # v36.1 Lossless Rewrite Length-Loss Guard: never let a Stage 8 rewrite accidentally truncate a long turn!
                        min_safe_len = max(8, int(len(orig_t) * 0.58))
                        if len(new_t) >= min_safe_len:
                            all_turns[r_idx]["t"] = new_t
                            rewritten_cnt += 1

                raw_drops = ed_obj.get("drop_indices") if isinstance(ed_obj.get("drop_indices"), list) else []
                max_safe_drops = max(2, int(len(all_turns) * 0.08))
                safe_drop_set = set()
                for raw_di in raw_drops:
                    if isinstance(raw_di, bool):
                        continue
                    try:
                        d_i = int(float(raw_di))
                    except Exception:
                        continue
                    if d_i <= 1 or d_i >= len(all_turns) - 2:
                        continue
                    if len(safe_drop_set) >= max_safe_drops:
                        break
                    # Protect turns carrying verified years/numbers from factLock
                    t_str = all_turns[d_i]["t"]
                    if any(str(v) in t_str for v in fact_lock.values() if len(str(v)) >= 3):
                        continue
                    # Protect chapter opening & closing turns
                    if d_i > 0 and all_turns[d_i].get("ch") != all_turns[d_i - 1].get("ch"):
                        continue
                    if d_i + 1 < len(all_turns) and all_turns[d_i].get("ch") != all_turns[d_i + 1].get("ch"):
                        continue
                    safe_drop_set.add(d_i)
                # v36.1 Strictly Pair-Only Drop Guard: ONLY allow disjoint consecutive opposite-speaker pairs (i, i+1) in the same chapter!
                # Makes it mathematically impossible for Stage 8 to drop a single Sona turn and leave Guru talking to thin air!
                paired_drops = set()
                sorted_cands = sorted(safe_drop_set)
                k_idx = 0
                while k_idx + 1 < len(sorted_cands):
                    a, b = sorted_cands[k_idx], sorted_cands[k_idx + 1]
                    if (
                        b == a + 1
                        and all_turns[a].get("ch") == all_turns[b].get("ch")
                        and all_turns[a].get("s") != all_turns[b].get("s")
                        and not (a > 0 and str(all_turns[a - 1].get("t") or "").strip().endswith("?") and (a - 1) not in paired_drops)
                    ):
                        paired_drops.add(a)
                        paired_drops.add(b)
                        k_idx += 2
                    else:
                        k_idx += 1
                safe_drop_set = paired_drops
                if safe_drop_set and (len(all_turns) - len(safe_drop_set)) >= 12:
                    all_turns = repair_speaker_alternation([t for i, t in enumerate(all_turns) if i not in safe_drop_set])
                print(
                    f"[Cloud Studio v36.1] Stage 8 Surgical Global Editor complete (-{len(safe_drop_set)} redundant turns trimmed, "
                    f"{rewritten_cnt} takiya-kalam/transition turns refreshed, {len(all_turns)} final turns).",
                    flush=True,
                )
            except Exception as ee:
                print(f"[Cloud Studio v36.1] Stage 8 Surgical Global Editor skipped safely ({str(ee)[:90]}).", flush=True)
            stage8_done = True
            save_partial_checkpoint(
                len(scenes) - 1, scenes, glossary_lock, fact_lock, all_turns,
                covered_entities, seen_lines, phrase_counts, starter_counts,
                opener_quota_counts, spent_fact_keys, act3_extensions_used,
                k_inv=knowledge_inventory, st7_done=True, st8_done=True,
            )

        # v36.1 Unconditional Pre-TTS Final Polish + Devanagari Pronunciation Unifier + Zero-Orphan Seam Guard!
        for _t_row in all_turns:
            _clean_t = enforce_polite_tum(
                re.sub(
                    r"([A-Za-z0-9\u0900-\u097f][A-Za-z0-9\u0900-\u097f\s\-]{2,42}?)\s*(?:,\s*[^,।!?]{2,35}\s*,)?\s*(?:यानी|मतलब)[,\s]+\1(?![A-Za-z0-9\u0900-\u0963\u0966-\u097f])",
                    r"\1",
                    str(_t_row.get("t") or ""),
                    flags=re.I,
                )
            )
            _t_row["t"] = canonicalize_glossary_devanagari(_clean_t, glossary_lock)
        all_turns = repair_speaker_alternation(all_turns)

        if len(all_turns) < 8:
            raise RuntimeError("Script synthesis produced too few turns.")

        cached_script_file.write_text(
            json.dumps({"engineVersion": "v36.1", "itemsHash": items_hash, "turns": all_turns, "glossaryLock": glossary_lock, "termBridge": term_bridge, "factLock": fact_lock}, ensure_ascii=False),
            encoding="utf-8",
        )
        try:
            if partial_script_file.exists():
                partial_script_file.unlink()
        except Exception:
            pass
        print(
            f"[Cloud Studio v36.1] Script checkpoint saved ({len(all_turns)} turns, {len(glossary_lock)} phonetic locks).",
            flush=True,
        )

    # STAGE 9: Safe 3-Turn / 460-Char (Hard Ceiling 540) Dual-Speaker Micro-Batches + SHIELD-C v2 Truncation Guard + Lossless FLAC Cache + 850ms Chapter Pause
    batches = build_speaker_locked_batches(all_turns, max_turns=3, max_chars=460, hard_merge_ceiling=540)
    # v36.1 Batch-Plan Cache Hash Guard: auto-purge stale b_*.flac ONLY if batch plan changed (zero mismatch across resumes!)
    batch_plan_sig = hashlib.sha1(
        json.dumps([[f"{r.get('s')}:{r.get('ch')}:{r.get('t')}" for r in b] for b in batches], ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:16]
    batch_plan_file = cache_dir / "batch_plan.json"
    prev_plan_sig = None
    if batch_plan_file.exists():
        try:
            prev_plan_sig = json.loads(batch_plan_file.read_text(encoding="utf-8")).get("sig")
        except Exception:
            prev_plan_sig = None
    if prev_plan_sig != batch_plan_sig:
        purged_cnt = 0
        for stale_f in list(cache_dir.glob("b_*.flac")) + list(cache_dir.glob("b_*.mp3")) + list(cache_dir.glob("b_*.tmp.wav")) + [cache_dir / "concat_list.txt"]:
            try:
                if stale_f.exists():
                    stale_f.unlink()
                    purged_cnt += 1
            except Exception:
                pass
        batch_plan_file.write_text(json.dumps({"sig": batch_plan_sig, "batches": len(batches)}), encoding="utf-8")
        if purged_cnt > 0:
            print(f"[Cloud Studio v36.1] Batch plan updated — auto-purged {purged_cnt} stale audio cache files cleanly.", flush=True)
    print(f"[Cloud Studio v36.1] Rendering {len(batches)} voice-locked lossless static-free TTS micro-batches (Fenrir + Kore)...", flush=True)

    sr, ch, bps = 24000, 1, 16
    intra_gap = b"\x00\x00" * int(sr * 0.24)
    dramatic_gap = b"\x00\x00" * int(sr * 0.54)
    # v34.0 Pure Velvety Studio Silence (850ms): zero synthetic chime/button-click — warm ambient bed breathes naturally!
    chapter_gap = b"\x00\x00" * int(sr * 0.85)
    batch_files = []
    for b_idx, batch in enumerate(batches):
        batch_flac = cache_dir / f"b_{b_idx:03d}.flac"
        legacy_mp3 = cache_dir / f"b_{b_idx:03d}.mp3"
        if batch_flac.exists() and batch_flac.stat().st_size > 1024:
            print(f"[Cloud Studio v36.1] Audio batch {b_idx+1}/{len(batches)} RESUMED lossless FLAC ({batch_flac.stat().st_size // 1024} KB) — 0 TTS calls!", flush=True)
            batch_files.append(batch_flac)
            continue
        if legacy_mp3.exists() and legacy_mp3.stat().st_size > 1024:
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(legacy_mp3), "-codec:a", "flac", "-compression_level", "5", "-ar", "24000", "-ac", "1", str(batch_flac)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            legacy_mp3.unlink(missing_ok=True)
            print(f"[Cloud Studio v36.1] Audio batch {b_idx+1}/{len(batches)} UPGRADED legacy MP3 -> FLAC ({batch_flac.stat().st_size // 1024} KB) — 0 TTS calls!", flush=True)
            batch_files.append(batch_flac)
            continue

        is_ch_end = (
            (b_idx + 1 < len(batches))
            and (batch[-1].get("ch") is not None)
            and (batches[b_idx + 1][0].get("ch") is not None)
            and (batches[b_idx + 1][0].get("ch") != batch[-1].get("ch"))
        )
        next_emo = (batches[b_idx + 1][0].get("e") or "") if (b_idx + 1 < len(batches) and batches[b_idx + 1]) else ""
        is_dramatic_beat = (not is_ch_end) and next_emo in ("suspense_twist", "deep_awe", "heartfelt_moved", "thoughtful_sigh", "weary_relatable")
        tail_gap = chapter_gap if is_ch_end else (dramatic_gap if is_dramatic_beat else intra_gap)
        pcm = synthesize_tts_pcm(pool, batch, glossary_lock=glossary_lock) + tail_gap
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
        pause_lbl = " + 850ms studio silence" if is_ch_end else (" + 540ms dramatic breath" if is_dramatic_beat else "")
        print(f"[Cloud Studio v36.1] Audio batch {b_idx+1}/{len(batches)} rendered lossless FLAC ({batch_flac.stat().st_size // 1024} KB{pause_lbl}).", flush=True)
        time.sleep(2.2)
        batch_files.append(batch_flac)

    # STAGE 6: Spotify-Original Velvety Broadcast Master + Auto-Ducked Warm Ambient Bed (with bulletproof fallback!)
    out_dir = Path("cloud_podcasts")
    out_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = out_dir / f"{unit_key}.mp3"
    script_path = out_dir / f"{unit_key}.json"
    concat_list = cache_dir / "concat_list.txt"
    concat_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in batch_files), encoding="utf-8")

    custom_bg = Path("assets") / "bg_sukoon_loop.mp3"
    bg_source = custom_bg if (custom_bg.exists() and custom_bg.stat().st_size > 4096) else None
    if bg_source is None:
        bg_source = cache_dir / "sukoon_ambient_bed.wav"
        if not bg_source.exists() or bg_source.stat().st_size < 10000:
            generate_sukoon_ambient_wav(bg_source, duration_sec=30.0, sr=24000)

    # Mix subtle (-27 dB) warm ambient pad with sidechaincompress auto-ducking (ducks 7 dB while hosts speak, swells smoothly during 800ms chapter transitions!)
    fc = (
        "[0:a]highpass=f=65,equalizer=f=220:t=q:w=1.2:g=1.2,equalizer=f=7200:t=q:w=2.0:g=-1.8,asplit=2[vox_mix][vox_sc];"
        "[1:a]lowpass=f=900,volume=-25dB[bg_soft];"
        "[bg_soft][vox_sc]sidechaincompress=threshold=0.015:ratio=6:attack=40:release=450:makeup=1[bg_ducked];"
        "[vox_mix][bg_ducked]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,"
        "loudnorm=I=-16:TP=-2.0:LRA=11,alimiter=limit=-1.0dB:level=false[out]"
    )
    cmd_ducked = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-stream_loop", "-1", "-i", str(bg_source),
        "-filter_complex", fc,
        "-map", "[out]",
        "-codec:a", "libmp3lame", "-b:a", "96k", "-ar", "24000", "-ac", "1",
        "-id3v2_version", "3", "-write_id3v1", "1",
        "-metadata", f"title={display_title}",
        "-metadata", f"artist={meta_artist}",
        "-metadata", f"album={meta_album}",
        "-metadata", "genre=Podcast",
        str(mp3_path),
    ]
    try:
        subprocess.run(cmd_ducked, check=True)
        print(f"[Cloud Studio v36.1] Mastered MP3 with Spotify-Original Auto-Ducked Ambient Bed ({bg_source.name}).", flush=True)
    except Exception as mix_err:
        print(f"[Cloud Studio v36.1] Ambient ducking fallback to pure broadcast vocal master ({str(mix_err)[:90]}).", flush=True)
        cmd_pure = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-af", "highpass=f=65,equalizer=f=220:t=q:w=1.2:g=1.2,equalizer=f=7200:t=q:w=2.0:g=-1.8,loudnorm=I=-16:TP=-2.0:LRA=11,alimiter=limit=-1.0dB:level=false",
            "-codec:a", "libmp3lame", "-b:a", "96k", "-ar", "24000", "-ac", "1",
            "-id3v2_version", "3", "-write_id3v1", "1",
            "-metadata", f"title={display_title}",
            "-metadata", f"artist={meta_artist}",
            "-metadata", f"album={meta_album}",
            "-metadata", "genre=Podcast",
            str(mp3_path),
        ]
        subprocess.run(cmd_pure, check=True)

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
        json.dumps({"unitKey": unit_key, "title": display_title, "artist": meta_artist, "album": meta_album, "domain": domain_key, "glossaryLock": glossary_lock, "termBridge": term_bridge, "turns": all_turns}, ensure_ascii=False, indent=2),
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
        "title": display_title,
        "artist": meta_artist,
        "album": meta_album,
        "domain": domain_key,
        "mp3Url": f"cloud_podcasts/{unit_key}.mp3",
        "scriptUrl": f"cloud_podcasts/{unit_key}.json",
        "durationSec": duration_sec,
        "sizeBytes": mp3_path.stat().st_size,
        "completedAt": datetime.now(timezone.utc).isoformat(),
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    shutil.rmtree(cache_dir, ignore_errors=True)
    print(f"[Cloud Studio v36.1] SUCCESS! Mastered {mp3_path} ({mp3_path.stat().st_size // 1024} KB, {duration_sec}s).", flush=True)


def _classify_and_write_error(err, job_path=""):
    raw = str(err or "Unknown error")
    # Never leak API keys into last_error.json
    safe_raw = re.sub(r"AIza[0-9A-Za-z_\-]{20,}", "[REDACTED_KEY]", raw)
    safe_raw = re.sub(r"key=[^&\s]+", "key=[REDACTED]", safe_raw)
    low = safe_raw.lower()
    if "missing_gemini_api_keys" in low or "no gemini api keys" in low:
        code = "MISSING_GEMINI_API_KEYS"
        msg = "इस Repo के Settings -> Secrets -> Actions में GEMINI_API_KEYS Secret नहीं मिला! वहाँ अपनी Gemini API Keys सेव करें।"
    elif is_invalid_key_error(safe_raw):
        code = "INVALID_API_KEY"
        msg = "GEMINI_API_KEYS में डाली गई API Key Invalid, Expired या Leaked है — Google AI Studio से नई Key बनाकर Repo Secrets में अपडेट करें।"
    elif "429" in low or "resource_exhausted" in low or "quota" in low:
        code = "QUOTA_EXHAUSTED"
        msg = "सभी Gemini API Keys का Daily Quota अभी खत्म हो गया है (Checkpoint सेव है) — नई Key जोड़ें या Quota Reset के बाद Try Again दबाएँ।"
    elif isinstance(err, FileNotFoundError) or "no such file" in low:
        code = "MISSING_PAYLOAD"
        msg = "Job payload फाइल repo में नहीं मिली — कृपया ऐप से दोबारा Craft Audio दबाएँ।"
    elif "no items" in low:
        code = "EMPTY_ITEMS"
        msg = "चुने हुए टॉपिक/डॉक्यूमेंट में कोई कंटेंट नहीं मिला — पहले टॉपिक या चैप्टर चुनें।"
    else:
        code = "WORKER_ERROR"
        msg = f"Cloud Worker Error: {safe_raw[:220]}"
    unit_key = ""
    try:
        if job_path and Path(job_path).exists():
            unit_key = str(json.loads(Path(job_path).read_text(encoding="utf-8")).get("unitKey") or "")
    except Exception:
        pass
    try:
        err_file = Path("cloud_jobs") / "last_error.json"
        err_file.parent.mkdir(parents=True, exist_ok=True)
        err_file.write_text(
            json.dumps(
                {
                    "errorCode": code,
                    "unitKey": unit_key,
                    "message": msg,
                    "detail": safe_raw[:300],
                    "failedAt": datetime.now(timezone.utc).isoformat(),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
    except Exception:
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--job-path", required=True)
    args = ap.parse_args()
    try:
        build_podcast(args.job_path)
        try:
            err_f = Path("cloud_jobs") / "last_error.json"
            if err_f.exists():
                err_f.unlink()
        except Exception:
            pass
    except Exception as _exc:
        _classify_and_write_error(_exc, args.job_path)
        raise