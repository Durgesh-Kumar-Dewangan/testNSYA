# tries a few LLM providers in order until one works. LLM_PROVIDER_ORDER
# in .env controls which and in what order.
#
#   ollama  - runs on your own pc, free, needs ollama installed + running
#   mistral - cloud, has free tier, get key at console.mistral.ai
#   groq    - cloud, free tier, super fast, get key at console.groq.com
#   gemini  - cloud, free tier, get key at aistudio.google.com/apikey
#
# if nobody's configured (or they all fail) generate_topic_lesson() just
# returns None and syllabus.py falls back to the plain template generator.
# so the app still works with zero setup, this is just a bonus on top.
#
# only using urllib here, didn't want to add a new pip dep just for this.
import json
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

from app.core.config import get_settings

REQUEST_TIMEOUT_SECONDS = 30


def _prompt_for(
    topic_title: str,
    unit_title: str,
    subject_title: str,
    prerequisite_title: Optional[str],
    sequence_order: Optional[int],
    source_excerpt: str,
) -> str:
    prereq_line = (
        f'This topic\'s prerequisite (per the syllabus\'s knowledge graph) is "{prerequisite_title}" — '
        f"you can briefly reference it, but don't re-teach it."
        if prerequisite_title
        else "This topic has no prerequisite — it's an entry point into the subject."
    )
    seq_line = f"It is step {sequence_order} in the subject's learning path." if sequence_order else ""

    return f"""You are writing one short lesson for a self-study app. Subject: "{subject_title}". Unit: "{unit_title}". Topic: "{topic_title}". {prereq_line} {seq_line}

Original syllabus excerpt for grounding (may be sparse — use your own subject knowledge to fill gaps, but stay on-topic):
\"\"\"{source_excerpt[:1500]}\"\"\"

Respond with ONLY a single JSON object (no markdown fences, no commentary) with EXACTLY this shape:
{{
  "blocks": [
    {{"title": "string, short heading", "body": "2-4 sentences of clear, accurate teaching prose", "source": "string, e.g. 'Generated explanation'"}}
  ],
  "quiz": [
    {{"q": "string question", "options": ["opt1", "opt2", "opt3"], "answer": 0}}
  ],
  "arrange": [
    {{"term": "string", "keywords": ["word1","word2","word3"], "distractors": ["wrong1","wrong2"], "definition": "one sentence definition"}}
  ],
  "fill": [
    {{"text": "sentence with one or more ___ blanks", "answers": ["answer1"], "bank": ["answer1","decoy1","decoy2"]}}
  ],
  "catch": [
    {{"term": "string related to the topic", "ok": true}},
    {{"term": "string unrelated to the topic", "ok": false}}
  ],
  "notes": ["one short study tip string"]
}}
Exactly 1 block, 1 quiz question, 1 arrange item, 1 fill item, 2 catch items, 1 note. "answer" in quiz is a 0-based index into "options". Keep everything factually correct and specific to "{topic_title}", not generic filler."""


def _extract_json(text: str) -> Optional[Dict[str, Any]]:
    # models like to wrap json in ```json fences or add "sure, here's the lesson:" before it
    # even when told not to, so just grab whatever's between the first { and last }
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        return json.loads(text[start : end + 1])
    except (json.JSONDecodeError, ValueError):
        return None


def _validate_shape(data: Dict[str, Any]) -> bool:
    required_keys = {"blocks", "quiz", "arrange", "fill", "catch", "notes"}
    if not isinstance(data, dict) or not required_keys.issubset(data.keys()):
        return False
    if not data["blocks"] or not isinstance(data["blocks"], list):
        return False
    if not all("title" in b and "body" in b for b in data["blocks"]):
        return False
    return True


def _post_json(url: str, headers: Dict[str, str], payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={**headers, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
            if resp.status != 200:
                return None
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, ValueError):
        return None


def _call_ollama(prompt: str) -> Optional[str]:
    # local ollama server, no key needed
    settings = get_settings()
    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate"
    result = _post_json(
        url,
        headers={},
        payload={"model": settings.OLLAMA_MODEL, "prompt": prompt, "stream": False},
    )
    if not result:
        return None
    return result.get("response")


def _call_mistral(prompt: str) -> Optional[str]:
    settings = get_settings()
    if not settings.MISTRAL_API_KEY:
        return None
    result = _post_json(
        "https://api.mistral.ai/v1/chat/completions",
        headers={"Authorization": f"Bearer {settings.MISTRAL_API_KEY}"},
        payload={
            "model": settings.MISTRAL_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
        },
    )
    if not result:
        return None
    try:
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return None


def _call_groq(prompt: str) -> Optional[str]:
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        return None
    result = _post_json(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
        payload={
            "model": settings.GROQ_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
        },
    )
    if not result:
        return None
    try:
        return result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return None


def _call_gemini(prompt: str) -> Optional[str]:
    settings = get_settings()
    if not settings.GEMINI_API_KEY:
        return None
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
    )
    result = _post_json(
        url,
        headers={},
        payload={"contents": [{"parts": [{"text": prompt}]}]},
    )
    if not result:
        return None
    try:
        return result["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError):
        return None


_PROVIDERS = {
    "ollama": _call_ollama,
    "mistral": _call_mistral,
    "groq": _call_groq,
    "gemini": _call_gemini,
}


def generate_topic_lesson(
    topic_title: str,
    unit_title: str,
    subject_title: str,
    prerequisite_title: Optional[str],
    sequence_order: Optional[int],
    source_excerpt: str = "",
    subject_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    # goes through the provider list one by one, returns first valid result.
    # None means everybody failed / nobody's configured, caller should use the template instead.
    #
    # if subject_id is passed in we try real RAG first (search that subject's faiss index for
    # relevant chunks) before falling back to just chopping source_excerpt to 1500 chars.
    # also grabs the chunk metadata (source, score) so we can show an explainability
    # panel later - which document a lesson actually pulled from
    settings = get_settings()

    context_text = source_excerpt[:1500]
    retrieval_used = False
    retrieved_chunks_meta = []
    if subject_id:
        try:
            from app.services.embeddings import retrieve_context_with_meta
            chunks_meta = retrieve_context_with_meta(subject_id, f"{topic_title} {unit_title}", top_k=4)
            if chunks_meta:
                context_text = "\n---\n".join(c["text"] for c in chunks_meta)
                retrieval_used = True
                retrieved_chunks_meta = [
                    {
                        "snippet": c["text"][:200],
                        "source": c.get("source") or "syllabus",
                        "score": round(c.get("score", 0), 3),
                    }
                    for c in chunks_meta
                ]
        except Exception:
            # faiss/sentence-transformers missing, index doesn't exist yet, whatever - just use the raw excerpt
            pass

    prompt = _prompt_for(topic_title, unit_title, subject_title, prerequisite_title, sequence_order, context_text)

    for provider_name in settings.llm_provider_order_list:
        call = _PROVIDERS.get(provider_name)
        if not call:
            continue
        raw_text = call(prompt)
        if not raw_text:
            continue
        data = _extract_json(raw_text)
        if not data or not _validate_shape(data):
            continue
        data["_generated_by"] = provider_name
        data["_retrieval_used"] = retrieval_used
        data["_retrieved_chunks"] = retrieved_chunks_meta
        return data

    return None
