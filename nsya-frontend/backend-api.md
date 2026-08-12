# NSYA.AI backend contract

The frontend contains **no mock data**. Every screen is driven by your Python
backend. Point the app at it with:

```
VITE_NSYA_API_URL=http://127.0.0.1:8000
```

All responses are JSON. `snake_case` is accepted only where noted.

---

## 1. `POST /syllabus/upload`

Multipart form with a single field `file`.
Upload progress is streamed to the progress bar by the browser (XHR), so no
extra endpoint is needed for it.

**Response**

```json
{ "jobId": "job_123" }
```

`job_id` is also accepted.

---

## 2. `GET /jobs/{jobId}`

Polled every ~1.2s while the app is open — from the extracting screen *and*
in the background on the graph, unit, pipeline and lesson screens. Anything
you change here (subject names, unit names, topic names, topic status) shows
up live in the UI without a reload.

```json
{
  "status": "running",
  "phase": "extract",
  "progress": 42,
  "subjects": [
    {
      "id": "sub_1",
      "name": "Thermodynamics",
      "units": [
        {
          "id": "u_1",
          "number": 1,
          "name": "Laws of Thermodynamics",
          "topics": [
            { "id": "t_1", "name": "Zeroth law", "status": "generating" }
          ]
        }
      ]
    }
  ],
  "error": null
}
```

- `status`: `pending | running | done | error`
- `phase`: `extract | distribute | generate | done`
- `progress`: 0–100 for the **current** phase
- `subjects`: partial results are welcome — send them as soon as you have
  them. The client **merges** by `id`, so renaming a subject/unit/topic in a
  later poll updates the label in place and keeps the learner's local
  progress (completed flag, accuracy).
- `topic.status` (optional): `pending | generating | ready`. Topics that are
  not `ready` show a spinner in the pipeline.

Keep `id` values stable across polls — they are the merge key.

---

## 3. `GET /topics/{topicId}?seed=<int>`

Returns everything the lesson canvas needs. `seed` is optional; when the
learner presses **New** on any game, the client sends a fresh random seed and
expects a **different randomly drawn set** of exercises for the same topic,
selected from your database. Theory content should stay stable.

```json
{
  "status": "ready",
  "blocks": [
    {
      "id": "b_1",
      "title": "Definition",
      "body": "The zeroth law of thermodynamics states that if two systems are each in thermal equilibrium with a third system, they are in thermal equilibrium with each other.",
      "source": "Zemansky & Dittman, Heat and Thermodynamics, ch. 1"
    }
  ],
  "quiz": [
    { "q": "The zeroth law defines…", "options": ["Entropy", "Temperature", "Work"], "answer": 1 }
  ],
  "arrange": [
    {
      "term": "Thermal equilibrium",
      "keywords": ["two", "systems", "no", "net", "heat", "flow"],
      "distractors": ["entropy", "adiabatic"],
      "definition": "Two systems are in thermal equilibrium when there is no net heat flow between them."
    }
  ],
  "fill": [
    {
      "text": "Temperature is the property that is equal for systems in ___ ___.",
      "answers": ["thermal", "equilibrium"],
      "bank": ["thermal", "equilibrium", "entropy", "adiabatic"]
    }
  ],
  "catch": [
    { "term": "Thermal equilibrium", "ok": true },
    { "term": "Photosynthesis", "ok": false }
  ],
  "notes": ["Zeroth law is what makes thermometers meaningful."]
}
```

Field notes:

- `blocks[]` — the readable theory. `body` must be exact, technically correct
  prose taken from the book source; `source` is the citation shown under the
  paragraph.
- `quiz[]` — `answer` is the 0-based index into `options`.
- `arrange[]` — `keywords` is the **correct order**; the client shuffles them
  into floating chips. `distractors` are extra wrong chips.
- `fill[]` — one `___` placeholder per entry in `answers`, in order. `bank`
  must contain every answer plus decoys.
- `catch[]` — tap-the-right-terms game. `recall` is accepted as an alias.
- `status` (optional) — `pending | generating | ready`. If it is not `ready`,
  the lesson page keeps re-fetching every 2.5s and shows a live banner, so you
  can return theory first and stream games in later.

Any of `quiz`, `arrange`, `fill`, `catch` may be omitted — the lesson pipeline
skips the stages you don't send.

---

## 4. `POST /topics/{topicId}/complete`

```json
{ "accuracy": 82 }
```

Fire-and-forget: failures are ignored by the client, which also stores
progress locally.

---

## 5. `GET /topics/{topicId}/image`

Real, freely-licensed image lookup for the topic (backend hits the
Openverse API — no key required). Shown at the top of the topic page,
replacing the old decorative "emulation" placeholder.

```json
{
  "available": true,
  "url": "https://...",
  "thumbnail_url": "https://...",
  "title": "...",
  "creator": "...",
  "license": "cc0",
  "source_url": "https://..."
}
```

When nothing relevant is found (or the lookup fails/times out), respond
with `{ "available": false }` — never a 404/500, since the client just
shows an empty state rather than erroring the whole lesson page.

---

## CORS

Allow the preview origin, `GET`/`POST`, and the `Content-Type` header.
