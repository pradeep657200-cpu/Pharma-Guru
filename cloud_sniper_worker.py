#!/usr/bin/env python3
"""
Shastrya Cloud Topic Sniper & Academic Notes Worker (v1.0)
==========================================================
Zero-dependency Python 3 worker for GitHub Actions.
Reads a queued job JSON from cloud_jobs/<jobId>.json (jobType == "sniper"),
generates either:
  - mode == "competitive": Full Topic Blueprint -> One-Liner Notes -> PYQ MCQs -> 5x5 Interactive LearnCards
  - mode == "academic":    Full Multi-Unit University Textbook Notes + Unit Objective MCQs
Publishes output to cloud_packs/<jobId>.json and updates cloud_packs/manifest.json.
"""

import argparse
import datetime
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request

DEFAULT_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-2.0-flash",
]


def utc_now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def write_error_diag(code, msg):
    os.makedirs("cloud_jobs", exist_ok=True)
    with open("cloud_jobs/last_error.json", "w", encoding="utf-8") as f:
        json.dump(
            {"errorCode": code, "message": msg, "failedAt": utc_now_iso()},
            f,
            ensure_ascii=False,
            indent=2,
        )


def load_api_keys():
    raw = os.environ.get("GEMINI_API_KEYS") or os.environ.get("GEMINI_API_KEY") or ""
    keys = [k.strip() for k in re.split(r"[\s,;]+", raw) if k.strip()]
    if not keys:
        write_error_diag(
            "MISSING_GEMINI_API_KEYS",
            "GEMINI_API_KEYS Secret खाली है — Repo Settings -> Secrets -> Actions में API Key सेव करें।",
        )
        raise RuntimeError("No GEMINI_API_KEYS found in environment.")
    return keys


class GeminiClient:
    def __init__(self, keys):
        self.keys = keys
        self.key_idx = 0

    def _next_key(self):
        k = self.keys[self.key_idx % len(self.keys)]
        self.key_idx += 1
        return k

    def call_json(self, prompt, sys_inst="", max_tokens=8192, temperature=0.35):
        last_err = None
        for model in DEFAULT_MODELS:
            for attempt in range(max(3, len(self.keys) + 1)):
                api_key = self._next_key()
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model}:generateContent?key={api_key}"
                )
                body = {
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": temperature,
                        "maxOutputTokens": max_tokens,
                        "responseMimeType": "application/json",
                    },
                }
                if sys_inst:
                    body["systemInstruction"] = {"parts": [{"text": sys_inst}]}
                req = urllib.request.Request(
                    url,
                    data=json.dumps(body).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(req, timeout=150) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                    cands = data.get("candidates") or []
                    if not cands:
                        raise RuntimeError("Empty candidates from Gemini")
                    parts = (cands[0].get("content") or {}).get("parts") or []
                    text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                    if not text:
                        raise RuntimeError("Empty text response from Gemini")
                    return parse_json_robust(text)
                except urllib.error.HTTPError as e:
                    err_body = ""
                    try:
                        err_body = e.read().decode("utf-8", errors="ignore")[:240]
                    except Exception:
                        pass
                    last_err = f"HTTP {e.code} ({model}): {err_body}"
                    print(f"[WARN] {last_err}", flush=True)
                    if e.code in (429, 500, 502, 503, 504):
                        time.sleep(min(12, 2 + attempt * 2))
                        continue
                    break
                except Exception as e:
                    last_err = f"{type(e).__name__} ({model}): {e}"
                    print(f"[WARN] {last_err}", flush=True)
                    time.sleep(2)
        raise RuntimeError(f"All Gemini attempts failed: {last_err}")


def parse_json_robust(raw):
    s = str(raw or "").strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    try:
        return json.loads(s)
    except Exception:
        pass
    # Extract outermost {...} or [...]
    m_arr = re.search(r"\[[\s\S]*\]", s)
    m_obj = re.search(r"\{[\s\S]*\}", s)
    for m in (m_obj, m_arr):
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                pass
    raise ValueError(f"Could not parse JSON from model output: {s[:220]}")


def rebalance_mcq_answers(questions):
    """Ensure balanced A/B/C/D answer distribution and zero streaks >= 4."""
    rng = random.Random(42)
    prev_ans = []
    for idx, q in enumerate(questions):
        opts = q.get("opts")
        if not isinstance(opts, list) or len(opts) != 4:
            continue
        cur = int(q.get("ans", 0))
        cur = max(0, min(3, cur))
        # Target balanced index avoiding 3+ streak
        desired = idx % 4
        if len(prev_ans) >= 2 and prev_ans[-1] == prev_ans[-2] == desired:
            desired = (desired + 1) % 4
        if desired != cur:
            opts[cur], opts[desired] = opts[desired], opts[cur]
            q["opts"] = opts
            q["ans"] = desired
        prev_ans.append(q["ans"])
    return questions


def run_competitive_sniper(client, job):
    subject = str(job.get("subject") or "General Studies").strip()
    topic = str(job.get("topic") or subject).strip()
    exam = str(job.get("exam") or "Competitive Exam").strip()
    category = str(job.get("category") or "Recruitment Competitive Exam").strip()
    domain = str(job.get("domain") or "civil").strip().lower()
    learn_lang = str(job.get("learnLang") or "Hindi+Eng").strip()
    is_hi = learn_lang != "English"

    is_pharma = "pharma" in domain
    domain_hint = (
        "GPAT / NIPER / AKTU B.Pharm / Pharmacist / Drug Inspector (IP/BP standards, MOA, Drug Schedules, SAR, Antidotes)"
        if is_pharma
        else "SSC JE / RRB JE / State AE-JE / UPSC / One-Day Exams (IS Codes, Formulas, Limits, Exceptions, Sister Traps)"
    )

    print(f"[SNIPER] Competitive Mode | Subject={subject} | Topic={topic} | Exam={exam}", flush=True)

    # 1. Blueprint (4 high-yield micro-topics => 20 PYQs + 20 One-Liners + 20 LearnCards)
    bp_prompt = f"""Design a crisp, high-yield exam study blueprint for:
- Subject: {subject}
- Chapter/Topic: {topic}
- Target Exam: {exam} ({category})
- Domain Focus: {domain_hint}

Return STRICT JSON object:
{{
  "chapterTitle": "Clean concise pack title",
  "topics": [
    {{ "title": "Micro-Topic 1 Title", "focus": "Key formulas, codes, traps & PYQ angles" }},
    {{ "title": "Micro-Topic 2 Title", "focus": "..." }},
    {{ "title": "Micro-Topic 3 Title", "focus": "..." }},
    {{ "title": "Micro-Topic 4 Title", "focus": "..." }}
  ]
}}
Generate exactly 4 distinct, non-overlapping high-yield micro-topics."""

    bp = client.call_json(
        bp_prompt,
        sys_inst="Return ONLY valid RFC 8259 JSON object. Zero prose, zero markdown fences.",
        max_tokens=2048,
        temperature=0.3,
    )
    chapter_title = str(bp.get("chapterTitle") or f"{subject} — {topic}").strip()
    topics = bp.get("topics") or [{"title": topic, "focus": domain_hint}]
    topics = topics[:4]

    all_questions = []
    all_learn_cards = []
    all_one_liners = []

    lang_rule = (
        'Write all Hindi text in pure, natural Devanagari Hindi and keep ALL English technical terms, formulas, codes, and drug/material names strictly in English Latin script (ZERO Roman Hinglish!).'
        if is_hi
        else 'Write all fields in crisp, scholarly exam-hall English.'
    )

    for t_idx, tp in enumerate(topics, 1):
        tp_title = str(tp.get("title") or f"Part {t_idx}").strip()
        tp_focus = str(tp.get("focus") or domain_hint).strip()
        print(f"  [{t_idx}/{len(topics)}] Crafting One-Liners + PYQs + LearnCards for: {tp_title}", flush=True)

        # 2A. One-Liners + 5 PYQ MCQs in one rich call per micro-topic (fast & cohesive!)
        mcq_prompt = f"""You are India's #1 Competitive Exam PYQ Architect ({domain_hint}).
For Chapter "{chapter_title}" -> Micro-Topic "{tp_title}" (Focus: {tp_focus}, Exam: {exam}):

Generate:
1. "oneLiners": 6 ultra-crisp, high-yield exam-hall Q&A one-liner objects, each with {"q": "crisp question/prompt", "a": "exact direct answer with values/codes", "trap": "common exam-hall trap to avoid"} (in {"Devanagari Hindi + English technical terms" if is_hi else "English"}).
2. "questions": EXACTLY 5 authentic exam-hall PYQ MCQs based directly on those verified facts.

Each question object MUST have:
- "topic": "{tp_title}"
- "exam": realistic tag like "{exam} PYQ" or "Expected PYQ"
- "en": clear English question stem (use $...$ for math formulas)
- "hi": clear Devanagari Hindi translation with English technical terms in Latin script
- "opts": array of EXACTLY 4 distinct concise options
- "ans": integer 0..3 (correct option index)
- "flowHtml": compact visual chain using <span class="fc-node">...</span> <span class="fc-arrow">➔</span> <span class="fc-ans">🎯 ...</span> <span class="fc-sub">⚡ Trap Diff: ...</span>
- "ankiFact": 1-line ultra-crisp recall fact
- "cloze": 1-line cloze sentence with {{{{c1::exact answer}}}}
- "hook": 1-line sharp memory trick
- "exp": crisp English explanation
- "expHi": crisp Devanagari Hindi explanation

LANGUAGE RULE: {lang_rule}
Return STRICT JSON object: {{ "oneLiners": [...], "questions": [...] }}"""

        res_q = client.call_json(
            mcq_prompt,
            sys_inst="Return ONLY valid RFC 8259 JSON with oneLiners and questions arrays.",
            max_tokens=8192,
            temperature=0.35,
        )
        ols = res_q.get("oneLiners") or []
        for ol in ols:
            if isinstance(ol, dict) and (ol.get("q") or ol.get("question")) and (ol.get("a") or ol.get("answer")):
                all_one_liners.append({
                    "topic": tp_title,
                    "q": str(ol.get("q") or ol.get("question")).strip(),
                    "a": str(ol.get("a") or ol.get("answer")).strip(),
                    "trap": str(ol.get("trap") or "").strip(),
                })
            elif isinstance(ol, str) and ol.strip():
                all_one_liners.append({"topic": tp_title, "q": tp_title, "a": ol.strip(), "trap": ""})

        qs_batch = []
        for q in (res_q.get("questions") or [])[:5]:
            opts = q.get("opts") or q.get("options") or []
            if not isinstance(opts, list) or len(opts) != 4 or not q.get("en"):
                continue
            q_clean = {
                "id": len(all_questions) + 1,
                "topic": str(q.get("topic") or tp_title).strip(),
                "exam": str(q.get("exam") or f"{exam} PYQ").strip(),
                "en": str(q.get("en")).strip(),
                "hi": str(q.get("hi") or "").strip(),
                "opts": [str(o).strip() for o in opts[:4]],
                "ans": max(0, min(3, int(q.get("ans", 0)))),
                "flowHtml": str(q.get("flowHtml") or "").strip(),
                "ankiFact": str(q.get("ankiFact") or "").strip(),
                "cloze": str(q.get("cloze") or "").strip(),
                "hook": str(q.get("hook") or "").strip(),
                "exp": str(q.get("exp") or "").strip(),
                "expHi": str(q.get("expHi") or "").strip(),
            }
            all_questions.append(q_clean)
            qs_batch.append(q_clean)

        # 2B. 5x5 Interactive LearnCards for Level t_idx
        if qs_batch:
            compact_qs = [
                {"en": q["en"], "ans": q["opts"][q["ans"]], "opts": q["opts"]}
                for q in qs_batch
            ]
            lc_prompt = f"""Generate EXACTLY 5 interactive LearnCards (Level {t_idx}, Chapter "{chapter_title}", Topic "{tp_title}") from these 5 MCQs:
{json.dumps(compact_qs, ensure_ascii=False)}

Card mix:
- 2 "blank" cards (fields: level, chapter, type, title, title_hi, formula, body, body_hi, insight, insight_hi, prompt, prompt_hi, answer, options [4 strings containing answer])
- 1 "tf" card (fields: level, chapter, type, title, title_hi, formula, body, body_hi, insight, insight_hi, statement, statement_hi, answer [boolean true/false])
- 1 "match" card (fields: level, chapter, type, title, title_hi, prompt, prompt_hi, insight, insight_hi, pairs [4 {{left,right}}], pairs_hi [4 {{left,right}}])
- 1 "order" card (fields: level, chapter, type, title, title_hi, body, body_hi, insight, insight_hi, steps [4 strings], steps_hi [4 strings])

Use **bold** for key terms and ==exact value== inside body/body_hi.
LANGUAGE RULE: {lang_rule}
Return STRICT JSON array of 5 objects ONLY."""

            try:
                lcs = client.call_json(
                    lc_prompt,
                    sys_inst="Return ONLY a valid RFC 8259 JSON array of 5 LearnCard objects.",
                    max_tokens=8192,
                    temperature=0.3,
                )
                if isinstance(lcs, list):
                    for lc in lcs:
                        if isinstance(lc, dict) and lc.get("type") in ("blank", "tf", "match", "order"):
                            lc["level"] = t_idx
                            lc["chapter"] = chapter_title
                            if lc["type"] == "blank" and lc.get("answer") not in (lc.get("options") or []):
                                continue
                            all_learn_cards.append(lc)
            except Exception as e:
                print(f"  [WARN] LearnCards skipped for {tp_title}: {e}", flush=True)

    rebalance_mcq_answers(all_questions)

    return {
        "jobId": job["jobId"],
        "mode": "competitive",
        "domain": domain,
        "title": chapter_title,
        "subtitle": f"{exam} · {len(all_questions)} PYQs · {len(all_learn_cards)} LearnCards · {len(all_one_liners)} One-Liners",
        "subject": subject,
        "topic": topic,
        "targetExam": exam,
        "vaultId": str(job.get("vaultId") or "default"),
        "vaultName": str(job.get("vaultName") or subject),
        "packTitle": chapter_title,
        "questions": all_questions,
        "learnCards": all_learn_cards,
        "oneLiners": all_one_liners,
        "createdAt": utc_now_iso(),
    }


def run_academic_notes(client, job):
    subject = str(job.get("subject") or "University Paper").strip()
    paper_code = str(job.get("paperCode") or "").strip()
    university = str(job.get("university") or "Indian University").strip()
    degree = str(job.get("degree") or "B.Pharm").strip()
    semester = str(job.get("semester") or "Semester 1").strip()
    pattern = str(job.get("pattern") or "Descriptive + Objective").strip()
    lang = str(job.get("lang") or "Hindi").strip()
    raw_units = job.get("units") or []

    print(f"[SNIPER] Academic Mode | {degree} {semester} | {subject} ({paper_code}) | {university}", flush=True)

    # Auto-fetch syllabus units if user left Unit boxes blank
    units_spec = []
    for idx, u in enumerate(raw_units, 1):
        t = str(u).strip()
        if t:
            units_spec.append({"unitNo": idx, "syllabus": t})

    if not units_spec:
        syl_prompt = f"""Provide the authentic 4-unit Indian university syllabus breakdown for:
- Degree: {degree} ({semester})
- University: {university}
- Subject: {subject} {f'({paper_code})' if paper_code else ''}

Return STRICT JSON array of 4 objects:
[{{ "unitNo": 1, "title": "Unit 1 Title", "syllabus": "Key topics in Unit 1" }}, ...]"""
        syl = client.call_json(syl_prompt, sys_inst="Return ONLY valid JSON array.", max_tokens=2048)
        if isinstance(syl, list) and syl:
            for idx, u in enumerate(syl[:5], 1):
                units_spec.append({
                    "unitNo": idx,
                    "title": str(u.get("title") or f"Unit {idx}").strip(),
                    "syllabus": str(u.get("syllabus") or u.get("title") or subject).strip(),
                })
        else:
            units_spec = [{"unitNo": 1, "title": subject, "syllabus": subject}]

    is_hi = lang.lower().startswith("hindi") or "bilingual" in lang.lower()
    lang_directive = (
        "Write clear, exam-winning Devanagari Hindi explanations while keeping ALL technical terms, formulas, drug/code names, and standard headings in crisp English Latin script."
        if is_hi
        else "Write crisp, scholarly university exam-hall English."
    )

    built_units = []
    for u in units_spec:
        u_no = u["unitNo"]
        u_syl = u["syllabus"]
        u_title_hint = u.get("title") or u_syl[:65]
        print(f"  [Unit {u_no}/{len(units_spec)}] Crafting Textbook Notes + MCQs: {u_title_hint}", flush=True)

        u_prompt = f"""You are a Gold-Medalist Indian University Textbook Author ({university} · {degree} {semester}).
Craft complete exam-winning study notes + objective MCQs for:
- Subject: {subject} {f'({paper_code})' if paper_code else ''}
- Unit {u_no}: {u_syl}
- Exam Pattern: {pattern}

Return STRICT JSON object matching this EXACT schema:
{{
  "unitNo": {u_no},
  "title": "Clean Unit {u_no} Title",
  "topics": ["Topic 1", "Topic 2", "Topic 3"],
  "notes": [
    {{
      "topic": "Exact University Exam Long/Short Question Prompt #1",
      "weight": "10–15 Marks · Long",
      "frequency": "🔥 Most Expected PYQ",
      "keywords": ["Keyword 1", "Keyword 2", "Keyword 3", "Keyword 4"],
      "intro": "Crisp high-impact opening definition & exam context (2–3 sentences).",
      "points": [
        {{ "head": "Sub-heading 1", "body": "Rich exam-ready explanation with exact values/mechanisms/examples." }},
        {{ "head": "Sub-heading 2", "body": "..." }},
        {{ "head": "Sub-heading 3", "body": "..." }}
      ],
      "diagram": "Concise step-by-step flowchart text (A ➔ B ➔ C ➔ D)",
      "conclusion": "Sharp 2-sentence exam conclusion.",
      "miniMcqs": [
        {{ "q": "Quick mastery check question?", "opts": ["Opt A", "Opt B", "Opt C", "Opt D"], "ans": 0, "exp": "Crisp explanation." }}
      ]
    }}
  ],
  "mcqs": [
    {{ "sourceQ": "U{u_no}·Q1", "q": "Unit objective MCQ?", "opts": ["A", "B", "C", "D"], "ans": 1, "exp": "Crisp explanation." }}
  ]
}}

Generate 3 thorough high-yield questions in "notes" and 5 objective questions in "mcqs".
LANGUAGE RULE: {lang_directive}"""

        unit_data = client.call_json(
            u_prompt,
            sys_inst="Return ONLY valid RFC 8259 JSON object matching the exact textbook unit schema.",
            max_tokens=8192,
            temperature=0.35,
        )
        unit_data["unitNo"] = u_no
        unit_data["title"] = str(unit_data.get("title") or u_title_hint).strip()
        unit_data["topics"] = unit_data.get("topics") or [unit_data["title"]]
        unit_data["notes"] = unit_data.get("notes") or []
        unit_data["mcqs"] = unit_data.get("mcqs") or []
        built_units.append(unit_data)

    now_ms = int(time.time() * 1000)
    book_id = f"acad_cloud_{job['jobId']}"
    book = {
        "id": book_id,
        "isDemo": False,
        "subject": subject,
        "university": university,
        "paperCode": paper_code,
        "degree": degree,
        "semester": semester,
        "pattern": pattern,
        "lang": lang,
        "createdAt": now_ms,
        "lastUpgradedAt": now_ms,
        "newShownOnce": False,
        "units": built_units,
    }
    total_notes = sum(len(u.get("notes") or []) for u in built_units)
    total_mcqs = sum(len(u.get("mcqs") or []) for u in built_units)

    return {
        "jobId": job["jobId"],
        "mode": "academic",
        "domain": str(job.get("domain") or "civil"),
        "title": f"{subject}" + (f" ({paper_code})" if paper_code else ""),
        "subtitle": f"{degree} · {semester} · {len(built_units)} Units · {total_notes} Q&A · {total_mcqs} MCQs",
        "book": book,
        "createdAt": utc_now_iso(),
    }


def update_manifest(pack_obj, rel_file):
    os.makedirs("cloud_packs", exist_ok=True)
    man_path = "cloud_packs/manifest.json"
    manifest = {}
    if os.path.exists(man_path):
        try:
            manifest = json.load(open(man_path, "r", encoding="utf-8"))
            if not isinstance(manifest, dict):
                manifest = {}
        except Exception:
            manifest = {}

    entry = {
        "jobId": pack_obj["jobId"],
        "mode": pack_obj["mode"],
        "domain": pack_obj.get("domain", ""),
        "title": pack_obj.get("title", "Cloud Pack"),
        "subtitle": pack_obj.get("subtitle", ""),
        "file": rel_file,
        "createdAt": pack_obj.get("createdAt", utc_now_iso()),
    }
    manifest[pack_obj["jobId"]] = entry
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)


def main():
    ap = argparse.ArgumentParser(description="Shastrya Cloud Topic Sniper & Academic Notes Worker")
    ap.add_argument("--job-path", required=True, help="Path to queued job JSON")
    args = ap.parse_args()

    if not os.path.exists(args.job_path):
        write_error_diag("MISSING_PAYLOAD", f"Job payload नहीं मिला: {args.job_path}")
        sys.exit(1)

    job = json.load(open(args.job_path, "r", encoding="utf-8"))
    keys = load_api_keys()
    client = GeminiClient(keys)

    mode = str(job.get("mode") or "competitive").strip().lower()
    try:
        if mode == "academic":
            result = run_academic_notes(client, job)
        else:
            result = run_competitive_sniper(client, job)
    except Exception as e:
        write_error_diag("SNIPER_GENERATION_FAILED", f"Cloud Notes बनाने में त्रुटि: {e}")
        raise

    os.makedirs("cloud_packs", exist_ok=True)
    safe_id = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(job.get("jobId") or f"pack_{int(time.time())}"))
    rel_file = f"cloud_packs/{safe_id}.json"
    with open(rel_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    update_manifest(result, rel_file)
    print(f"[SUCCESS] Published {rel_file} & updated cloud_packs/manifest.json!", flush=True)


if __name__ == "__main__":
    main()