# AI Document Versioning & QA Generation System

This is a production-quality backend engineering system that parses technical manuals from PDFs into structured, version-controlled document trees, generates QA test cases using Gemini, and detects stale test cases when document versions change.

---

## Features

- **Hierarchical PDF Parsing**: Extracts text and tables page-by-page using `pdfplumber`. Reconstructs tables as Markdown and extracts sections/subsections/nested headings to construct a hierarchical tree of nodes.
- **Tree Versioning & Matching**: Ingests multiple versions of a document. Compares versions to label each node as `same`, `changed`, `new`, or `deleted` relative to the previous version.
- **Node Selection & Immutability**: Allows users to group document nodes into named, immutable selections.
- **AI-Powered QA Generation**: Uses the Google Gemini API to generate structured QA test cases. Outputs are validated using Pydantic V2 schemas with self-correcting retry loops.
- **Staleness & Diff Check**: Detects if generated test cases are outdated when a new document version is uploaded. Generates lightweight textual unified diffs using `difflib`.

---

## Technology Stack

- **Framework**: FastAPI (Python 3.12+)
- **Database**: SQLite (SQLAlchemy ORM)
- **NoSQL Storage**: File-based JSON Database (fallback for QA test cases)
- **LLM Integrations**: Google Gemini API (`google-generativeai` SDK)
- **PDF Parser**: `pdfplumber`
- **Validation**: Pydantic V2
- **Testing**: `pytest`
- **Diffing**: `difflib`

---

## Directory Structure

```
doc_versioning_qa/
├── pdf_data/               # Source manuals
├── backend/
│   ├── app/
│   │   ├── api/            # Route controllers
│   │   ├── core/           # Configuration & exceptions
│   │   ├── database/       # DB session & initialization
│   │   ├── models/         # SQLAlchemy ORM models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── repositories/   # Base & concrete repositories
│   │   ├── services/       # Core business logic services
│   │   ├── parser/         # pdfplumber hierarchy parsing
│   │   ├── prompts/        # Gemini instruction templates
│   │   ├── utils/          # Hashing & diff helpers
│   │   └── main.py         # Application entry point
│   └── tests/              # Pytest unit tests
├── .env                    # Configuration variables
├── README.md               # Setup instructions
├── APPROACH.md             # Architecture & design document
└── verify_ingestion.py     # E2E integration test script
```

---

## Installation & Setup

### 1. Prerequisites
- Python 3.12+ installed
- Pip installed

### 2. Configure Environment Variables
Create a `.env` file in the root of the project directory `doc_versioning_qa/` (or use the existing one):
```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-1.5-flash
DATABASE_URL=sqlite:///./doc_versioning_qa.db
DATA_DIR=backend/data
QA_STORAGE_DIR=backend/data/qa_selections
```

---

## Running the Application

### 1. Database Initialization
Database tables are initialized automatically on application startup. To initialize manually, run:
```bash
python -m backend.app.database.init_db
```

### 2. Start the FastAPI Dev Server
From the project root `doc_versioning_qa/`, run:
```bash
$env:PYTHONPATH="."  # For PowerShell (Windows)
python -m uvicorn backend.app.main:app --reload
```
The server will start at `http://localhost:8000`. You can access the interactive Swagger OpenAPI docs at `http://localhost:8000/docs`.

---

## Testing

### 1. Run Unit Tests (`pytest`)
To run all unit tests (PDF parsing, version comparison, Pydantic validation, LLM retries, and staleness diffs):
```bash
python -m pytest
```

### 3. Run Integration Verification
To run the end-to-end flow showing ingestion of Version 1, creating a selection, generating QA cases, ingesting Version 2, and checking staleness:
```bash
$env:PYTHONPATH="."
python verify_ingestion.py
```

---

## Core API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/documents/upload` | Form-data: `document_name`, `version`, and `file` (PDF). Ingests, parses, and versions the document. |
| `GET` | `/documents` | Lists all ingested documents. |
| `GET` | `/documents/{id}` | Retrieves document metadata and its versions. |
| `GET` | `/versions` | Lists all document versions in the system. |
| `GET` | `/nodes` | Query params: `heading`, `body`, `version`. Searches active nodes. |
| `GET` | `/nodes/{id}` | Retrieves node details and list of child nodes. |
| `POST` | `/selection` | Creates an immutable selection. Body: `name`, `document_id`, `version_str`, `node_ids`. |
| `GET` | `/selection/{id}` | Retrieves selection details. |
| `POST` | `/generate-testcases` | Body: `{"selection_id": "uuid"}`. Generates and stores QA test cases. |
| `GET` | `/testcases/{selection_id}`| Retrieves generated test cases. |
| `GET` | `/staleness/{selection_id}`| Checks selection staleness and outputs unified diff summaries. |
