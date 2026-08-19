# Document AI Backend

A Django REST Framework API that accepts a document (PDF / DOCX / TXT), extracts its
text, sends it to an LLM (OpenAI), and stores a structured summary (title, summary,
keywords, language, word count) alongside the original file.

Built as a technical assessment project. Authentication is intentionally disabled -
every endpoint is open.

---

## 1. How it works (in plain English)

1. You `POST` a file to `/api/documents/`.
2. Django saves the file under `media/documents/<random-id>/<filename>` and creates a
   `Document` row in the database with `status = pending`.
3. The backend reads the text out of the file:
   - `.txt` → read directly
   - `.docx` → [`python-docx`](https://python-docx.readthedocs.io/)
   - `.pdf` → [`pypdf`](https://pypdf.readthedocs.io/)
4. The extracted text is sent to an OpenAI chat model with a prompt (see
   [`documents/services/prompts.py`](documents/services/prompts.py)) that asks for a
   **JSON object** containing `title`, `summary`, `keywords`, and `language`.
   `word_count` is **computed by the backend itself** (`len(text.split())`) rather than
   trusted from the LLM, because counting words is a deterministic task a computer
   should do exactly, not something worth spending LLM tokens/guesswork on.
5. The result is saved back onto the `Document` row and `status` becomes `completed`
   (or `failed`, with an `error_message`, if anything went wrong at any step).
6. The full document - file link, extracted text, LLM output, status - is returned in
   the response, and can be fetched again later from `/api/documents/{id}/`.

Everything in step 3-5 happens **synchronously**, inside the request. That's a
deliberate simplification for this assessment (see "Design decisions" below).

---

## 2. Tech stack (and why each piece is here)

| Piece | What it is | Why it's used here |
|---|---|---|
| **Django** | Python web framework | Handles URL routing, the ORM (database layer), admin panel |
| **Django REST Framework (DRF)** | Toolkit on top of Django | Serializers, generic API views, pagination, consistent error handling |
| **SQLite** | File-based database | Zero-setup database for dev/demo; swappable for Postgres in production by changing `DATABASES` |
| **pypdf** | PDF parsing library | Extracts text from PDF files |
| **python-docx** | DOCX parsing library | Extracts text from Word documents |
| **openai** (Python SDK) | Official OpenAI client | Calls the LLM (chat completion, JSON mode) to get the summary |
| **python-dotenv** | Loads `.env` files | Keeps secrets (API keys) out of source code |
| **gunicorn** | Production WSGI server | Runs the Django app inside Docker (Django's own dev server isn't meant for production) |
| **Docker / docker-compose** | Containerization | Packages the app + dependencies so it runs identically anywhere |
| **Django's built-in test framework** | Testing | Unit + API tests for models, text extraction, and endpoints |

---

## 3. Project structure

```
document-ai-backend/
├── manage.py                     # Django's command-line entry point
├── requirements.txt              # Python dependencies
├── .env.example                  # Template for environment variables
├── Dockerfile / docker-compose.yml
├── config/                       # Project-level settings (the "engine room")
│   ├── settings.py
│   ├── urls.py                   # Top-level URL routing
│   ├── wsgi.py / asgi.py
├── documents/                    # The one app that does everything
│   ├── models.py                 # Document model (see schema below)
│   ├── serializers.py            # Request/response shaping for the API
│   ├── views.py                  # Thin views - HTTP in, HTTP out
│   ├── urls.py                   # /api/documents/... routes
│   ├── exceptions.py             # Custom exceptions + global error handler
│   ├── middleware.py             # Request logging
│   ├── admin.py                  # Django admin registration
│   ├── services/                 # The actual business logic
│   │   ├── text_extraction.py    # File → plain text
│   │   ├── prompts.py            # LLM prompt templates (kept separate from logic)
│   │   ├── llm_service.py        # Talks to OpenAI, parses/validates its JSON
│   │   └── document_processor.py # Orchestrates extraction + LLM + saving
│   └── tests/                    # Unit + API tests
└── media/documents/              # Uploaded files land here (gitignored)
```

**Why this structure?** Views should only translate HTTP ↔ Python. All the real work
(reading files, calling the LLM, deciding what "success" means) lives in `services/` -
so it can be unit-tested without spinning up a web server, and so it could be dropped
straight into a Celery task later with no changes to the API layer.

---

## 4. Database schema

One model, `Document` (`documents/models.py`):

| Field | Type | Purpose |
|---|---|---|
| `file` | FileField | The stored file itself |
| `original_filename` | CharField | Name as uploaded |
| `file_type` | CharField (`pdf`/`docx`/`txt`) | Drives which extractor runs |
| `file_size_bytes` | PositiveIntegerField | For display/validation |
| `status` | CharField (`pending`/`processing`/`completed`/`failed`) | Where this document is in the pipeline |
| `error_message` | TextField | Human-readable reason if `status = failed` |
| `extracted_text` | TextField | Raw text pulled from the file |
| `title`, `summary`, `keywords`, `language` | LLM output fields |
| `word_count` | PositiveIntegerField | Computed by the backend, not the LLM |
| `llm_raw_response` | JSONField | The full raw JSON the LLM returned (for debugging/audit) |
| `created_at`, `updated_at` | DateTimeField | Timestamps |

---

## 5. Setup instructions

### Prerequisites
- Python 3.11+
- An OpenAI API key ([platform.openai.com/api-keys](https://platform.openai.com/api-keys))
- (Optional) Docker + Docker Compose

### Local setup (without Docker)

```bash
# 1. Clone and enter the project
cd document-ai-backend

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# then edit .env and paste in your real OPENAI_API_KEY

# 5. Run database migrations
python manage.py migrate

# 6. (Optional) create an admin user to browse data at /admin/
python manage.py createsuperuser

# 7. Run the server
python manage.py runserver
```

The API is now available at `http://127.0.0.1:8000/api/`.

### With Docker

```bash
cp .env.example .env   # edit in your real OPENAI_API_KEY
docker compose up --build
```

The API is available at `http://localhost:8000/api/`.

### Running tests

```bash
python manage.py test
```

Tests mock the actual OpenAI call, so they run instantly and don't need a real API key
or network access.

---

## 6. Environment variables

See [`.env.example`](.env.example) for the full list with defaults. Key ones:

| Variable | Meaning |
|---|---|
| `SECRET_KEY` | Django's cryptographic signing key |
| `DEBUG` | `True` for local dev, `False` in production |
| `ALLOWED_HOSTS` | Comma-separated hostnames Django will serve |
| `OPENAI_API_KEY` | Your OpenAI API key (**required** for LLM calls to work) |
| `OPENAI_MODEL` | Which chat model to use (default `gpt-4o-mini`) |
| `OPENAI_TIMEOUT_SECONDS` | How long to wait before giving up on the LLM |
| `MAX_UPLOAD_SIZE_MB` | Reject uploads larger than this |

---

## 7. API reference

Base URL: `/api/`

### Upload a document
```
POST /api/documents/
Content-Type: multipart/form-data
Body: file=<your file>
```

**Sample response (201 Created, success):**
```json
{
  "id": 1,
  "file_url": "http://127.0.0.1:8000/media/documents/ab12.../report.pdf",
  "original_filename": "report.pdf",
  "file_type": "pdf",
  "file_size_bytes": 48213,
  "status": "completed",
  "error_message": "",
  "extracted_text": "Quarterly results show ...",
  "title": "Q3 Financial Results Summary",
  "summary": "The document reports a 12% increase in revenue ...",
  "keywords": ["revenue", "quarterly report", "growth"],
  "language": "English",
  "word_count": 812,
  "llm_raw_response": { "title": "...", "summary": "...", "keywords": [...], "language": "English" },
  "created_at": "2026-08-18T10:15:00Z",
  "updated_at": "2026-08-18T10:15:04Z"
}
```

**Sample response (201 Created, processing failed - e.g. LLM API down):**
```json
{
  "id": 2,
  "status": "failed",
  "error_message": "OpenAI API was unreachable after 2 attempts: ...",
  "...": "..."
}
```
Note: the HTTP status is still `201` because the *upload* succeeded - the file was
validated and stored. The *processing* outcome is reported inside the body via
`status`/`error_message`. A `4xx` is only returned when the request itself was invalid
(bad file type, empty file, etc.) - see below.

**Sample response (400 Bad Request - unsupported file type):**
```json
{
  "error": {
    "code": "invalid",
    "message": { "file": ["Unsupported file type '.png'. Allowed types: pdf, docx, txt."] }
  }
}
```

### List documents
```
GET /api/documents/
GET /api/documents/?page=2
```
Returns a paginated list (10 per page) with `count`, `next`, `previous`, `results`.

### Retrieve one document
```
GET /api/documents/{id}/
```
Returns the same full shape as the upload response above.
Returns `404` with the standard error envelope if the ID doesn't exist.

A ready-to-import Postman collection is in [`postman_collection.json`](postman_collection.json).

---

## 8. Error handling

Every error response - whether it's a validation error, a 404, or an unexpected bug -
comes back in the same shape:
```json
{ "error": { "code": "...", "message": "..." } }
```
See `documents/exceptions.py` for the full list of handled failure cases:
unsupported file type, file too large, empty file, text extraction failure (corrupt
file), empty document (no text found), LLM API failure, and invalid/malformed LLM JSON
response. None of these ever produce an unhandled 500 with a Python traceback.

---

## 9. Design decisions worth knowing (for interview discussion)

- **Synchronous processing, not async/Celery.** For a single-file assessment, running
  extraction + the LLM call inline keeps the code easy to read and test. The
  `services/` layer is already split out so adding Celery later means wrapping
  `process_document()` in a `@shared_task` - no API changes needed.
- **`word_count` is computed in Python, not asked from the LLM.** Counting words is
  exact and free; asking an LLM to count is slower, costs tokens, and can be wrong.
- **Upload always returns 201, even on processing failure.** The resource (the
  Document row + stored file) really was created; whether the *pipeline* succeeded is
  a separate concern reported via `status`.
- **Prompts live in their own file** (`services/prompts.py`), separate from
  `llm_service.py`'s API-calling logic - so prompt wording can be tuned without
  touching request/retry code.
- **A small built-in retry** (2 attempts) covers transient network/rate-limit errors
  from OpenAI without adding a whole extra dependency for a single retry loop.

## 10. Bonus features implemented

- ✅ **Docker Support** - `Dockerfile` + `docker-compose.yml`, runs migrations then
  serves via `gunicorn`.
- ✅ **Unit Tests** - `documents/tests/` covers the model, text extraction (including
  failure cases), and all three API endpoints (success, validation error, LLM
  failure), with the OpenAI call mocked out.
