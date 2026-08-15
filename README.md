# TaskFlow

**Author:** Deep Chaudhary ([@DeepChaudhary0](https://github.com/DeepChaudhary0))
**© 2026 Deep Chaudhary. All Rights Reserved.** See [LICENSE](./LICENSE).

An AI-assisted task and project management platform for a small dark-store
engineering pod: a vanilla HTML/CSS/JS dashboard backed by a FastAPI +
SQLAlchemy + Pydantic service, a hand-rolled sorting/search engine, and a
deterministic natural-language "Quick Add" parser — all one running app,
one repository.

## 1. Architecture

```
Browser (frontend/, static, served on :5500)
        │  fetch() — JSON over HTTP, CORS-enabled
        ▼
FastAPI app (backend/, served on :8000)
        │  SQLAlchemy ORM session (single shared get_db dependency)
        ▼
SQLite (backend/taskflow.db)
```

- The frontend is static HTML/CSS/JS — no build step, no framework.
- The backend is one FastAPI app split into small modules (routing, models,
  schemas, CRUD, algorithms, AI parsing) — Sections 1, 2, and 3 of the brief
  all live inside this single service and share the same `tasks` table.
- Sorting/searching used by the graded endpoints is entirely hand-rolled
  (`insertion_sort`, `binary_search`, `linear_search`) — no `sorted()`, no
  `list.sort()`, no SQL `ORDER BY` for those operations.
- The Quick Add parser is 100% deterministic string logic — zero network
  calls, zero API keys, works fully offline.

## 2. Folder structure

```
anti/
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── script.js
├── backend/
│   ├── main.py              FastAPI app: every route
│   ├── database.py          engine / session / declarative base
│   ├── dependencies.py      get_db() — the one shared DB dependency
│   ├── models.py            SQLAlchemy models: User, Project, Task
│   ├── schemas.py           Pydantic v2 request/response schemas
│   ├── crud.py               DB access + SQL-aggregated statistics
│   ├── algorithms.py         insertion_sort / binary_search / linear_search
│   ├── ai_parser.py          deterministic Quick Add parser
│   ├── middleware.py         custom request-logging middleware
│   ├── seed.py               idempotent demo-data seeding script
│   ├── check_algorithms.py   if/else algorithm check script
│   ├── benchmark.py          counting wrappers + timing benchmark
│   ├── benchmark_results.txt saved raw comparison-count output (Section 2)
│   ├── requirements.txt
│   └── taskflow.db           created automatically on first run
└── README.md
```

## 3. Installation

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

Requires Python 3.10+.

## 4. Running the app

**Two-process run** (what this project uses):

```bash
# terminal 1 — backend
cd backend
uvicorn main:app --reload --port 8000
```

```bash
# terminal 2 — frontend
python -m http.server 5500 --directory frontend
```

Open `http://127.0.0.1:5500`. The frontend's `API_BASE_URL` is hardcoded to
`http://127.0.0.1:8000`, and the backend's CORS config (`main.py`) allows
exactly `http://127.0.0.1:5500` / `http://localhost:5500` — the backend
must be started before the frontend is loaded.

Tables and `taskflow.db` are created automatically on startup if missing,
and the database is auto-seeded with demo data the first time it's empty
(same effect as running `python seed.py` — see §14), so the app has
something to show immediately from a clean checkout.

## 5. Database schema & relationships

```
users            projects              tasks
------           --------              -----
id PK            id PK                 id PK
name  NOT NULL   name  NOT NULL        title  NOT NULL
email NOT NULL,  owner_id FK -> users, priority NOT NULL, one of
      UNIQUE          NOT NULL           "low" | "medium" | "high"
                                       due_date  TEXT, nullable — a manual
                                                 date ("2026-08-25") and an
                                                 AI-parsed hint ("next
                                                 friday") are both valid, so
                                                 this is intentionally raw
                                                 text, not a strict date type
                                       project_id FK -> projects, NOT NULL
```

- `User 1 ── many Project` via `relationship(..., back_populates=...)` on
  both sides: `user.projects` / `project.owner`.
- `Project 1 ── many Task`, same pattern: `project.tasks` / `task.project`.
- Primary keys on every table; `NOT NULL` on required fields; `UNIQUE` on
  `users.email`. Declared in `backend/models.py`.

## 6. Validation

Pydantic v2 schemas (`backend/schemas.py`) validate every request:

- `priority` is typed `Literal["low", "medium", "high"]` — a Field-level
  constraint; any other value is rejected with 422.
- `title` carries both a declarative `Field(..., min_length=1)` constraint
  and a custom `@field_validator` that additionally rejects whitespace-only
  titles (`min_length` alone would let `"   "` through) — trimming and
  rejecting happens before the value ever reaches the database.
- `POST /tasks` and `PUT /tasks/{id}` 404 if `project_id` doesn't reference
  a real project (a *path*-addressed resource pattern — see §7).
- `POST /tasks/quick-add` 422s (not 404) on a dangling `project_id`,
  matching this project's specific acceptance criteria for that endpoint.
- `POST /users` 409s on a duplicate email instead of a raw 500.

## 7. Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/tasks` | list all tasks |
| GET | `/tasks?sort=priority` | list tasks, sorted low→high via hand-rolled `insertion_sort` |
| GET | `/tasks/{id}` | get one task |
| POST | `/tasks` | create a task (201) |
| PUT | `/tasks/{id}` | update a task (200) |
| DELETE | `/tasks/{id}` | delete a task (200) |
| GET | `/tasks/search?title=&algo=binary\|linear` | exact-title search (default `binary`) |
| POST | `/tasks/quick-add` | AI Quick Add (deterministic parser) (201) |
| GET | `/projects` | list all projects |
| POST | `/projects` | create a project (201) |
| GET | `/projects/stats` | overall + per-project statistics (SQL aggregation) |
| GET | `/users` | list all users |
| POST | `/users` | create a user (201; 409 on duplicate email) |

Status codes throughout: **201** on creation, **200** on successful
read/update/delete, **404** when an id doesn't exist, **422** when the
request body fails Pydantic validation.

### Example request/response per category

**Create** — `POST /tasks`
```json
// request
{ "title": "Implement OAuth authentication", "priority": "high", "due_date": "2026-08-25", "project_id": 1 }
```
```json
// response 201
{ "id": 12, "title": "Implement OAuth authentication", "priority": "high", "due_date": "2026-08-25", "project_id": 1, "project_name": "Website Redesign" }
```

**List** — `GET /tasks`
```json
// response 200
[
  { "id": 1, "title": "Design homepage mockup", "priority": "high", "due_date": "2026-08-20", "project_id": 1, "project_name": "Website Redesign" },
  { "id": 2, "title": "Set up CI/CD pipeline", "priority": "medium", "due_date": "next friday", "project_id": 1, "project_name": "Website Redesign" }
]
```

**Get-by-id** — `GET /tasks/1`
```json
// response 200
{ "id": 1, "title": "Design homepage mockup", "priority": "high", "due_date": "2026-08-20", "project_id": 1, "project_name": "Website Redesign" }
```
```json
// GET /tasks/999 -> response 404
{ "detail": "Task not found" }
```

**Update** — `PUT /tasks/1`
```json
// request
{ "title": "Design homepage mockup v2", "priority": "low", "due_date": "2026-09-01", "project_id": 2 }
```
```json
// response 200
{ "id": 1, "title": "Design homepage mockup v2", "priority": "low", "due_date": "2026-09-01", "project_id": 2, "project_name": "Mobile App Launch" }
```

**Delete** — `DELETE /tasks/1`
```json
// response 200
{ "detail": "Task 1 deleted successfully", "id": 1 }
```

**Statistics** — `GET /projects/stats`
```json
// response 200
{
  "total_tasks": 7, "high_priority": 2, "medium_priority": 3, "low_priority": 2,
  "projects": [
    { "project_id": 1, "project_name": "Website Redesign", "total_tasks": 3, "high_priority": 1, "medium_priority": 1, "low_priority": 1 },
    { "project_id": 2, "project_name": "Mobile App Launch", "total_tasks": 4, "high_priority": 1, "medium_priority": 2, "low_priority": 1 }
  ]
}
```

**Sorted list** — `GET /tasks?sort=priority`
```json
// response 200 — low, low, medium, medium, medium, high, high
[
  { "id": 3, "title": "Write landing page copy", "priority": "low", "due_date": "whenever", "project_id": 1, "project_name": "Website Redesign" },
  { "id": 6, "title": "Prepare App Store screenshots", "priority": "low", "due_date": "2026-09-01", "project_id": 2, "project_name": "Mobile App Launch" },
  { "id": 1, "title": "Design homepage mockup", "priority": "high", "due_date": "2026-08-20", "project_id": 1, "project_name": "Website Redesign" }
]
```

**Search** — `GET /tasks/search?title=Design%20homepage%20mockup&algo=binary`
```json
// response 200
{ "id": 1, "title": "Design homepage mockup", "priority": "high", "due_date": "2026-08-20", "project_id": 1, "project_name": "Website Redesign" }
```
```json
// GET /tasks/search?title=Nonexistent&algo=linear -> response 404
{ "detail": "No task found with title 'Nonexistent'" }
```

**Quick-add** — `POST /tasks/quick-add`
```json
// request
{ "description": "Finish the report next Friday, it's urgent", "project_id": 1 }
```
```json
// response 201
{ "id": 9, "title": "Finish the report , it's", "priority": "high", "due_date": "next friday", "project_id": 1, "project_name": "Website Redesign" }
```

## 8. Middleware

`middleware.py` defines `RequestLoggingMiddleware`, added via
`app.add_middleware(...)` in `main.py`. It times every request and logs:

```
GET /tasks - 12.45 ms
POST /tasks - 8.31 ms
GET /projects/stats - 5.92 ms
```

This runs independently of (and in addition to) Uvicorn's own access log.

## 9. CORS

Configured explicitly in `main.py` — no bare wildcard:

```python
allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"]
allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"]
allow_headers=["Content-Type", "Accept"]
```

## 10. Shared dependency

`dependencies.py` defines a single `get_db()` generator (yields a
SQLAlchemy session, always closes it). It's injected via `Depends(get_db)`
into every route in `main.py` — tasks CRUD, projects, users, stats, sort,
search, and quick-add all reuse the exact same function; the session logic
is written once.

## 11. Algorithms (Section 2)

All three live in `algorithms.py` and operate on `list[dict]` records via a
`key` parameter — no `sorted()`, `list.sort()`, or SQL `ORDER BY`.

- **`insertion_sort(records, key)`** — sorts `records` ascending by `key`,
  **in place** (no return value), starting from the second element and
  shifting larger predecessors right until the current element's slot is
  found.
- **`binary_search(sorted_records, target_value, key)`** — classic
  low/high/mid search over already-sorted records; returns the index or
  `-1` if absent.
- **`linear_search(records, target_value, key)`** — sequential scan;
  returns the first matching index or `-1`.

`GET /tasks?sort=priority` maps `low=1, medium=2, high=3` onto each task
fetched from the database, then calls `insertion_sort(records,
"priority_rank")` directly on that list before returning it as JSON.
`GET /tasks/search` builds an in-memory `{id, title}` index from real DB
rows; `algo=binary` sorts that index with `insertion_sort` first, then
`binary_search`s it; `algo=linear` runs `linear_search` over the unsorted
index. Matching is exact-title, not fuzzy.

### Complexity

| Algorithm | Best case | Average / worst case |
|---|---|---|
| Insertion sort | O(n) — already sorted | O(n²) |
| Binary search | O(1) — target at midpoint | O(log n) |
| Linear search | O(1) — target at index 0 | O(n) |

### Is sorting on every request worth it?

Our benchmark's comparison counts (`benchmark_results.txt`) grow from 32
(N=10) to 62,630 (N=500) to 2,296,414 (N=3000) — a ~71,700× increase for a
300× growth in N, exactly the O(n²) signature. TaskFlow's actual usage
pattern is read-heavy: a pod lists/sorts its tasks repeatedly through the
day but adds or renames tasks comparatively rarely, so `GET
/tasks?sort=priority` re-pays that quadratic cost on every single read even
though the underlying data barely changed between requests. At the sizes a
small dark-store pod realistically has (tens to low hundreds of tasks per
project), that cost is negligible — even a full 500-task resort finishes in
under 6ms — so paying it on every request is fine in practice. It stops
being fine once a project's task list grows into the low thousands (the
3,000-task run alone took ~260ms of comparisons); at that scale the
read-heavy access pattern argues for caching the sorted order and only
re-sorting the single changed record on write, rather than re-sorting the
whole list on every read.

### Running the algorithm scripts

```bash
cd backend
python check_algorithms.py   # if/else checks, no pytest/unittest/assert
python benchmark.py          # counted comparisons + timings, 3 sizes
```

Latest `check_algorithms.py` output (13/13 pass):

```
PASS: insertion_sort empty list
PASS: insertion_sort single-element list
PASS: insertion_sort orders ascending
PASS: binary_search first element
PASS: binary_search middle element
PASS: binary_search last element
PASS: binary_search missing value
PASS: linear_search finds existing value
PASS: linear_search missing value
PASS: insertion_sort_count
PASS: binary_search_count
PASS: linear_search_count finds existing value
PASS: linear_search_count on absent value

13/13 checks passed.
```

Latest `benchmark.py` output (also saved to `benchmark_results.txt`):

```
N = 10 records
  Insertion sort : 32 comparisons, 0.009 ms
  Binary search  : 3 comparisons, 0.003 ms (found index 5)
  Linear search  : 8 comparisons, 0.002 ms (found index 7)

N = 500 records
  Insertion sort : 62630 comparisons, 5.815 ms
  Binary search  : 8 comparisons, 0.008 ms (found index 250)
  Linear search  : 360 comparisons, 0.019 ms (found index 359)

N = 3000 records
  Insertion sort : 2296414 comparisons, 259.294 ms
  Binary search  : 11 comparisons, 0.011 ms (found index 1500)
  Linear search  : 2479 comparisons, 0.229 ms (found index 2478)
```

## 12. AI Quick Add (Section 3)

`POST /tasks/quick-add` runs `ai_parser.parse_task_description()` — pure
string logic, zero network calls, zero API keys, fully deterministic and
offline-capable. The optional real-LLM path described in the brief was not
built; it isn't required, and the deterministic parser already satisfies
every acceptance criterion offline.

**Priority** (checked in order): contains `urgent` or `asap` → `high`;
else contains `whenever` or `low priority` → `low`; else `medium`. If both
groups are present, `high` wins.

**Title-stripping**: every occurrence of *every* group (i)/(ii) keyword
found anywhere in the text is removed — not just the one that decided
priority — plus every occurrence of the matched date phrase, if any.

**Due-date hint**: scans a fixed, ordered list of phrases (`today`,
`tomorrow`, `next week`, `next <weekday>` ×7 in Monday–Sunday order, then
bare `<weekday>` ×7 in Monday–Sunday order) and returns the **first phrase
in that list order** found anywhere in the text — list order, not text
position.

**Title**: start from the original-cased description, strip the matched
keyword/date spans, collapse to `.strip()`, and fall back to the literal
string `"Untitled task"` if nothing is left.

### Prompting technique rationale (< 300 words)

The system message in `ai_parser.build_prompt_messages()` states the exact
input→output contract — free text in, `{title, priority, due_date_hint}`
out — with no worked examples embedded in the prompt itself. That makes it
**zero-shot**, not few-shot or chain-of-thought.

Zero-shot fits here because the "reasoning" isn't actually delegated to a
model: `parse_task_description()` is a fully deterministic, rule-based
function that must produce byte-identical output for byte-identical input
(the brief requires this so any two correct implementations agree). A
few-shot prompt would spend tokens on example pairs that add no information
the deterministic function doesn't already encode as literal `if` branches,
and chain-of-thought would spend tokens asking a hypothetical model to
"reason" about a task that has no ambiguity to reason through — the keyword
groups and their priority order are exhaustively specified, so there's
nothing left to infer.

This choice would flip if the parser were replaced by a real model call
(the optional §3.4 enhancement, not implemented here): a real LLM handling
genuinely ambiguous free text ("clean up the deploy thing whenever, no huge
rush though") benefits from a few worked examples to pin down edge cases
like conflicting priority signals or partial dates, at the cost of more
input tokens per request and slightly higher latency. Chain-of-thought
would mostly help if the model had to combine multiple weak signals (tone,
implied urgency, relative dates) rather than matching an explicit keyword
list — not the case for the keyword/phrase rules specified here, and mostly
useful for reliability on harder inputs, not this one.

For this deterministic baseline, zero-shot minimizes prompt tokens and
matches how the function actually behaves: a fixed rule table, not
model-mediated judgment.

### Five worked examples

```json
// "This is urgent, mark it ASAP please"
{ "title": "This is , mark it please", "priority": "high", "due_date_hint": null }
```
```json
// " " (whitespace only)
{ "title": "Untitled task", "priority": "medium", "due_date_hint": null }
```
```json
// "Finish the report next Friday, it's urgent"
{ "title": "Finish the report , it's", "priority": "high", "due_date_hint": "next friday" }
```
```json
// "tomorrow review tomorrow"
{ "title": "review", "priority": "medium", "due_date_hint": "tomorrow" }
```
```json
// "Ship the demo whenever, no rush"
{ "title": "Ship the demo , no rush", "priority": "low", "due_date_hint": null }
```

## 13. Testing commands

```bash
cd backend
python check_algorithms.py   # 13/13 PASS
python benchmark.py          # writes benchmark_results.txt
python seed.py                # idempotent demo data
```

Manual API smoke test (with the server running):

```bash
curl http://127.0.0.1:8000/projects
curl http://127.0.0.1:8000/tasks
curl "http://127.0.0.1:8000/tasks?sort=priority"
curl "http://127.0.0.1:8000/tasks/search?title=Design%20homepage%20mockup&algo=binary"
curl http://127.0.0.1:8000/projects/stats
curl -X POST http://127.0.0.1:8000/tasks/quick-add \
  -H "Content-Type: application/json" \
  -d "{\"description\": \"Finish the report next Friday, it's urgent\", \"project_id\": 1}"
```

## 14. Seed data

```bash
cd backend
python seed.py
```

Creates one user, two projects, and seven tasks covering all three
priorities and a mix of due-date formats (real dates and AI-style phrases
like `"next friday"`). Safe to re-run — it checks for an existing user
first and no-ops if the database is already seeded.

## 15. Git workflow

This repository's history includes a feature branch
(`feature/algorithms-and-ai`) created off `main`, committed to across the
Section 2 (algorithms) and Section 3 (AI Quick Add) work, and merged back
into `main` — visible via `git log --graph --all`.

## 16. Frontend notes

`script.js` was originally a byte-for-byte copy of `styles.css` (no actual
JavaScript existed), so the page had zero working logic before this backend
and frontend script were built. It was rewritten from scratch to match
every element ID already present in `index.html`, calling the API contract
documented above; `index.html` and `styles.css` were not changed. The
frontend:

- renders tasks via `document.createElement()`/`appendChild()`, using
  `textContent` (never `innerHTML`) for any value that came from the API or
  the user;
- caches the current task list to `localStorage` on every successful load
  and renders that cached copy immediately on page load, before the live
  `fetch()` resolves, so the list is never blank while data is loading;
- validates the add/edit title fields client-side, showing an inline error
  on an empty/whitespace title and clearing it live as soon as the field
  becomes non-empty;
- uses `addEventListener` throughout (no inline `onclick`), and intercepts
  every form submit with `event.preventDefault()`.
