# CineShelf — Personal Movie & Book Library REST API

> **Course:** ITP 133 – Systems Integration and Architecture 1 (Section IT 3A)  
> **Author:** Noel Mico Regulada (Davao Oriental State University)  
> **Tech Stack:** Python 3.13 · FastAPI · Pydantic v2 · SQLite · OpenAPI 3.1 (Swagger) · Pytest  
> **Live Deployment:** https://cineshelf-movie-book-api.vercel.app/

### Live Production Links (Vercel)
- **Web App (Minimalist UI):** https://cineshelf-movie-book-api.vercel.app/
- **Interactive Swagger UI:** https://cineshelf-movie-book-api.vercel.app/docs
- **ReDoc API Reference:** https://cineshelf-movie-book-api.vercel.app/redoc
- **OpenAPI 3.1 JSON Spec:** https://cineshelf-movie-book-api.vercel.app/openapi.json
- **Live Catalog Endpoint:** https://cineshelf-movie-book-api.vercel.app/api/v1/items

---

## 1. Project Overview (The Problem It Solves)

Avid readers and movie watchers often keep scattered watchlists and reading logs across mobile notes, spreadsheets, and separate apps—making it difficult to track what they plan to watch or read next, record ratings, filter by genre, or review personal notes in one unified place.

**CineShelf API** solves this by providing a clean, lightweight, standards-compliant RESTful backend for managing a personal catalog of **movies and books** through a single versioned primary resource (`/api/v1/items`). Any frontend (web app, mobile client, or CLI) can create, query, filter, update, and delete items with strict input validation, predictable HTTP status codes (`200`, `201`, `400`, `404`), persistent SQLite storage, and interactive OpenAPI/Swagger documentation.

---

## 2. System Architecture

![CineShelf Architecture Diagram](docs/architecture.png)

**Request Flow (`Client → API Server → Database`):**
1. **Client Layer** (Swagger UI, Postman, cURL, or Web/Mobile Frontend) sends standard HTTP requests (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) carrying JSON payloads to `/api/v1/items`.
2. **FastAPI Server Layer**:
   - **Router (`app/routers/items.py`)** maps HTTP methods and plural URL paths to controller functions.
   - **Pydantic Schemas (`app/schemas.py`)** validate data types, enums, year bounds (`1888–2030`), and rating ranges (`1.0–5.0`), automatically returning structured `400 Bad Request` errors on invalid input.
   - **Repository (`app/repository.py`)** executes parameterized SQL queries so business logic stays cleanly separated from HTTP routing.
3. **Database Layer (`cineshelf.db`)**: Embedded **SQLite** database stores all records durably in a local file with zero external database setup required.

---

## 3. Directory Structure

```text
movie-book-api/
├── app/
│   ├── __init__.py
│   ├── main.py                # FastAPI entrypoint, CORS, lifespan init, custom 400 error handler
│   ├── database.py            # SQLite connection helper, table creation & starter seed data
│   ├── schemas.py             # Pydantic models, validation rules & OpenAPI examples
│   ├── repository.py          # Parameterized SQLite CRUD & statistics queries
│   ├── routers/
│   │   ├── __init__.py
│   │   └── items.py           # REST endpoints under /api/v1/items and /api/v1/stats
│   └── static/
│       └── index.html         # Minimalist light/dark web client served at /
├── tests/
│   ├── __init__.py
│   └── test_items_api.py      # 9 automated pytest unit & CRUD integration tests
├── docs/
│   ├── architecture.png       # Client -> API Server -> Database diagram
│   ├── openapi.json           # Exported OpenAPI 3.1 contract (JSON)
│   ├── openapi.yaml           # Exported OpenAPI 3.1 contract (YAML)
│   └── CineShelf_API_Project_Documentation.docx
├── postman/
│   └── CineShelf_API.postman_collection.json
├── vercel.json                # Vercel Python serverless deployment config
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 4. Setup Instructions (Clone & Run Locally)

### Prerequisites
- Python **3.10+** installed on your machine.

### Step 1: Create and Activate a Virtual Environment
**Windows (PowerShell):**
```powershell
cd movie-book-api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
cd movie-book-api
python3 -m venv .venv
source .venv/bin/activate
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Run the API Server
```bash
uvicorn app.main:app --reload
```
On first launch, `cineshelf.db` is created automatically and seeded with 4 starter items (2 movies and 2 books).

### Step 4: Open Interactive API Documentation (Swagger / OpenAPI)
- **Swagger UI (Interactive):** `http://127.0.0.1:8000/docs`
- **ReDoc Reference:** `http://127.0.0.1:8000/redoc`
- **Raw OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`

### Step 5: Run Automated Unit Tests
```bash
pytest -v
```

---

## 5. Endpoint Overview (Quick Reference)

| Method | Endpoint | Purpose | Success Code | Error Codes |
| :--- | :--- | :--- | :---: | :---: |
| `GET` | `/api/v1/health` | API server health check | `200 OK` | — |
| `GET` | `/api/v1/items` | List/filter movies & books (`media_type`, `status`, `genre`, `min_rating`, `search`) | `200 OK` | `400` |
| `POST` | `/api/v1/items` | Create a new movie or book | `201 Created` | `400` |
| `GET` | `/api/v1/items/{item_id}` | Retrieve a single item by ID | `200 OK` | `400`, `404` |
| `PUT` | `/api/v1/items/{item_id}` | Full replacement update of an item | `200 OK` | `400`, `404` |
| `PATCH` | `/api/v1/items/{item_id}` | Partial update (e.g., `status` or `rating` only) | `200 OK` | `400`, `404` |
| `DELETE` | `/api/v1/items/{item_id}` | Delete an item by ID | `200 OK` | `400`, `404` |
| `GET` | `/api/v1/stats` | Library totals & average personal rating | `200 OK` | — |

### Sample Request (`POST /api/v1/items`)
```bash
curl -X POST http://127.0.0.1:8000/api/v1/items \
  -H "Content-Type: application/json" \
  -d '{
    "title": "The Pragmatic Programmer",
    "media_type": "book",
    "creator": "David Thomas & Andrew Hunt",
    "genre": "Software Engineering",
    "release_year": 2019,
    "status": "in_progress",
    "rating": 4.8,
    "notes": "Essential handbook on clean software design."
  }'
```

### Sample Error Response (`400 Bad Request`)
```json
{
  "error": "Bad Request",
  "status_code": 400,
  "message": "Request validation failed. Check the field errors below.",
  "details": [
    { "field": "rating", "issue": "Input should be less than or equal to 5" }
  ]
}
```

### Sample Error Response (`404 Not Found`)
```json
{
  "error": "Not Found",
  "status_code": 404,
  "message": "Media item with id 999 was not found."
}
```

---

## 6. API Design Choices (REST Conventions Explained)

1. **URI Versioning (`/api/v1/`):** Prefixing all resource routes with `/api/v1/` allows future breaking schema updates (`/api/v2/`) without disrupting existing clients.
2. **Plural Nouns, Never Action Verbs:** Resources are named `/items` and `/items/{item_id}` instead of RPC-style URLs like `/deleteItem` or `/getBooks`. HTTP methods (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) express the intended action cleanly.
3. **Unified Resource with Type Filtering (`media_type=movie|book`):** Movies and books share the exact same personal-tracking attributes (title, creator, genre, release year, status, rating, notes). Modeling them as one cohesive resource avoids duplicating identical endpoints while query filtering (`?media_type=book`) makes category views effortless.
4. **Distinguishing `PUT` vs. `PATCH`:** `PUT` enforces full-resource replacement (requiring all mandatory fields), while `PATCH` supports ergonomic partial updates—such as marking a book `completed` and adding a `5.0` rating without resending the full record.
5. **Consistent `400 Bad Request` & `404 Not Found` Contracts:** Rather than exposing raw framework exceptions, a custom validation handler translates Pydantic errors into a single predictable `ErrorResponse` JSON envelope (`error`, `status_code`, `message`, `details`) so client developers always know how to parse failures.
6. **Layered Separation of Concerns:** Isolating `schemas.py` (validation), `routers/items.py` (HTTP), and `repository.py` (SQLite SQL) enables easy swapping of SQLite for PostgreSQL in the future without touching a single endpoint contract.

---

## 7. CI/CD Pipeline — Automating the API Lifecycle

![CineShelf CI/CD Pipeline](docs/cicd_pipeline.png)

### Chosen Tools
- **Source Control & CI/CD Platform:** **GitHub Actions** (`.github/workflows/ci-cd.yml`) — chosen because it integrates natively with our GitHub repository (`Micwho-dev/cineshelf-movie-book-api`) with zero external runner maintenance.
- **Automated Testing:** **Pytest** — separated into pure business-logic unit tests (`tests/test_unit_logic.py`) and HTTP CRUD integration tests (`tests/test_items_api.py`).
- **Deployment Target & Container Support:** **Vercel Production** (`https://cineshelf-movie-book-api.vercel.app`) via `vercel.json`, plus a production-ready `Dockerfile` for portable container deployments.

### How to Manually Trigger the Pipeline
The workflow includes the `workflow_dispatch` trigger so instructors or developers can run the full CI/CD pipeline on demand without pushing a dummy commit:
1. Open https://github.com/Micwho-dev/cineshelf-movie-book-api/actions in your browser.
2. Select **CineShelf API CI/CD Pipeline** from the left workflows sidebar.
3. Click the **Run workflow** dropdown on the right, keep branch **`main`**, optionally type a reason, and click **Run workflow**.

### Step-by-Step Pipeline Walkthrough
```text
Push to feature/* or main (or Manual Trigger)
  └─► Phase 2 — CI Job (ci-build-and-test)
        1. Checkout code & set up Python 3.12 with pip cache
        2. Install dependencies (requirements.txt)
        3. Build check: compile Python bytecode (compileall) & verify OpenAPI 3.1 schema
        4. Run Unit Tests (pytest tests/test_unit_logic.py -v) — stops immediately on failure
        5. Run Integration Tests (pytest tests/test_items_api.py -v) — stops immediately on failure
        6. Package deployable distribution (dist/cineshelf-api-dist.zip) & upload CI Artifact
  └─► Phase 3 — CD Job (cd-deploy-and-verify) [GATE: main branch ONLY + CI must pass]
        7. Download the verified CI artifact (cineshelf-api-distribution)
        8. Trigger/confirm Vercel Production deployment (Git-linked + optional Deploy Hook)
        9. Post-Deployment Health Check: poll GET /api/v1/health & GET /api/v1/items on
           https://cineshelf-movie-book-api.vercel.app expecting HTTP 200 & {"status":"ok"}
```

