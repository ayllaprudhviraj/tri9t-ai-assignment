# Approach Document: Document Versioning & QA Generation System

This document details the engineering design, architectural decisions, core algorithms, and implementation strategies chosen to build the AI Document Engineering System.

---

## 1. Parser Design & Hierarchy Reconstruction

### PDF Text & Table Ingestion
We chose `pdfplumber` for PDF parsing because it offers excellent structural layout extraction, particularly for tables.
- **Table Detection and Conversion**: If a page contains a table, `pdfplumber.extract_tables()` captures the rows and cells. We translate these arrays into standard Markdown tables (`| Cell 1 | Cell 2 |`). We then locate the coordinates (line index range) of the table within the raw page text and swap the raw lines out for the Markdown table. This prevents table content from being misidentified as heading lines and keeps the body text highly structured.
- **Text Cleaning**: A custom normalization step converts ligatures and replacements (like `\ufffd` or custom symbols) to standard en-dashes/em-dashes and strips leading/trailing whitespaces.

### Heading Detection Algorithm
To reconstruct the parent-child node tree, we implement a custom heading-detection state machine:
- **Heading Pattern**: A regular expression `^\s*(\d+(?:\.\d+)*)\.?\s+(.+)$` matches lines starting with hierarchical numbers (e.g. `1.`, `1.1`, `2.1.1.1`).
- **Strict Sequential Level-1 Filter**: Numbered lists inside text (e.g., `1. Normal`, `2. Elevated`) match the regex but are NOT section headings. To filter them out:
  - We keep track of the current Level 1 section number (e.g. `X`).
  - A candidate Level-1 heading `N.` is only valid if `N == X + 1`. This strict check ensures that lists like `1. Normal` (evaluated when we are in section 3) are rejected and kept as section body.
- **Active Stack for Nested Levels**:
  - We maintain a dictionary of active headings at each level: `active_nodes = { heading_level -> node }`.
  - For nested headings (Level 2+), the prefix of the heading number must start with the parent heading's number (e.g. `2.1.1.1` must start with parent `2.1.`).
  - When a heading at Level `L` is matched, it is assigned a parent ID from the active node at the highest level less than `L`. All active nodes at levels greater than `L` are evicted from the active stack.
  - A materialized `path` string (e.g. `/1. Device Overview/1.1 Intended Use`) is computed and stored on the node.

---

## 2. Database Schema (SQLite + SQLAlchemy)

We use SQLite for local database persistence and define declarative mappings:

```mermaid
erDiagram
    Document ||--o{ DocumentVersion : has
    Document ||--o{ DocumentNode : contains
    Document ||--o{ Selection : has
    DocumentVersion ||--o{ DocumentNode : groups
    Selection ||--|{ SelectionNode : links
    DocumentNode ||--|{ SelectionNode : selects
    
    Document {
        string id PK
        string name UK
        string description
        datetime created_at
    }
    DocumentVersion {
        string id PK
        string document_id FK
        string version_str
        string file_name
        datetime parsed_at
    }
    DocumentNode {
        string id PK
        string document_id FK
        string version_id FK
        string version
        string heading
        integer heading_level
        string parent_id FK
        string body
        string content_hash
        string change_status
        string path
        datetime created_at
    }
    Selection {
        string id PK
        string name
        string document_id FK
        string version_str
        datetime created_at
    }
    SelectionNode {
        string selection_id PK, FK
        string node_id PK, FK
    }
    HashHistory {
        integer id PK
        string node_path
        string version_str
        string content_hash
        datetime created_at
    }
```

- **Materialized Path**: The `path` column in `DocumentNode` allows rapid hierarchical prefix queries (e.g., getting all children or subheadings of a node) without expensive recursive CTE queries in SQLite.
- **Hash History**: Stored in a flat table to track how a section's hash changes over versions, keeping a clean timeline of modifications.

---

## 3. Version Matching Strategy

When Version 2 is uploaded, it is compared against the most recent preceding version (Version 1) of the same document using a 5-step matching cascade:

1. **Path + Heading Match**:
   - Compare nodes by their complete materialized path and heading.
   - If matched:
     - If `hash(V2) == hash(V1)`: status is `same`.
     - If `hash(V2) != hash(V1)`: status is `changed`.
2. **Hash Match**:
   - If no path match exists, search for an unmatched V1 node with the exact same `content_hash`.
   - If found: status is `changed`. (This represents a node that was renamed or moved, but whose content remained identical).
3. **Fuzzy Match**:
   - For remaining unmatched nodes, compute a similarity score against unmatched V1 nodes using `difflib.SequenceMatcher` (weighted 30% heading similarity and 70% body similarity).
   - If the similarity exceeds `0.7`: status is `changed`. (Matches nodes that had minor edits to heading and body).
4. **New Nodes**:
   - Any V2 node not matched in steps 1–3 is labeled `new`.
5. **Deleted Node Placeholders**:
   - Any V1 node left unmatched represents a deleted section.
   - We insert a placeholder node in the V2 tree with the same heading, path, and `change_status = 'deleted'`. Its parent ID is updated to point to the corresponding V2 parent if the parent node survived, maintaining tree integrity.

---

## 4. LLM Prompt Design & Validation Retry Flow

### Prompt Architecture
The system prompt directs Gemini to behave as a senior QA engineer. It provides the reconstructed text flow from the selection and instructs the LLM to output a JSON list of 3–5 test cases conforming strictly to a specified JSON schema.
To enforce structured output, we pass `{"response_mime_type": "application/json"}` to the Gemini API generation config.

### Self-Correcting Retry Loop
1. The LLM response text is parsed as JSON and validated against the Pydantic V2 schema `QAList` (containing fields: `Title`, `Purpose`, `Steps`, `ExpectedResult`, `Priority`, and `RequirementTraceability`).
2. If validation succeeds, the test cases are stored in the NoSQL database.
3. If parsing or validation fails (e.g. invalid priority enum, missing steps, or malformed JSON):
   - We catch the exception (JSONDecodeError or ValidationError).
   - We generate a correction prompt containing the original prompt, the malformed LLM response, and the exact error traceback.
   - We submit this correction prompt back to Gemini (up to 3 times) to allow self-correction.
   - If it still fails, we raise an `LLMGenerationException`.

---

## 5. Staleness & Diff Detection

### Staleness Trigger
A Selection is defined by a name, a version (e.g., `1.0`), and a list of node IDs. It is immutable.
When a user queries `/staleness/{selection_id}`:
1. We load the selection nodes.
2. We identify the latest version parsed for that document (e.g., `2.0`).
3. If the selection is from `1.0` and the latest version is `2.0`, we scan each node in the selection:
   - We look up the counterpart node in `2.0` by path.
   - If the counterpart does not exist or has `change_status == 'deleted'`: the node is marked **stale** (deleted).
   - If the counterpart exists but has a different `content_hash` (or `change_status == 'changed'`): the node is marked **stale** (modified).
   - If the counterpart matches exactly by hash: the node is up-to-date.
4. If any node in the selection is stale, the selection's test cases are marked **stale**.

### Diff Generation
For every stale node, we compute a lightweight line-by-line diff between the old body text and the new body text using `difflib.unified_diff`. The output displays additions (`+`) and deletions (`-`), explaining exactly what was modified in the latest manual version.

---

## 6. Known Limitations & Future Improvements

- **Cross-Document References**: If a section references headings of another document, we do not resolve these references.
- **SQLite Single‑Writer**: SQLite does not support high concurrency write operations. In a real-world multi-user environment, we should migrate to PostgreSQL.
- **Large PDF Scaling**: For PDFs with hundreds of pages, parsing in-process in a single request can block the thread. In production, parsing should be run as an asynchronous background worker using Celery or Redis Queue, reporting status via WebSockets or polling.

---

## 7. Decision Log

1. **Choice of `pdfplumber` over `PyMuPDF`**: PyMuPDF failed on Windows with a DLL load error due to runtime dependencies. Switching to `pdfplumber` resolved this, offering robust layout extraction and excellent table cell parsing.
2. **File-Based NoSQL JSON Storage**: Implemented JSON file storage for the NoSQL layer. This fulfills the fallback database requirement, operates out-of-the-box with zero configuration, and operates with standard Python libraries.
3. **Pydantic V2 model_config**: Refactored all schemas to use Pydantic V2 standard `model_config = ConfigDict(from_attributes=True)` and removed deprecated `class Config` parameters to avoid warnings and ensure future compatibility.
