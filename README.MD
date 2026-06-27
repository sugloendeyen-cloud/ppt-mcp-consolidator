# PPT Consolidator

A FastAPI server that consolidates multiple `.pptx` presentations into one merged deck, preserving all original slide content and deduplicating identical slides.

## How it works

1. **Parse** — Extracts all slide content from each input `.pptx` (titles, bullet points, notes, visuals)
2. **Merge** — Combines all slides sequentially, deduplicates identical content via content hashing
3. **Render** — Builds the output `.pptx` with cover slide, all unique slides, and conclusion

## Setup

```bash
# 1. Clone and install
git clone <repo>
cd ppt-consolidator-mcp
pip install -e .

# Or with uv (recommended)
uv pip install -e .
```

## Running the FastAPI server

Start the server:

```bash
ppt-consolidator
# or
uvicorn ppt_consolidator.app:app --reload
```

The API will be available at `http://localhost:8000` with interactive docs at `http://localhost:8000/docs`.

## API Endpoints

The FastAPI server exposes three main endpoints for consolidating presentations:

### `POST /api/analyze`

Analyze and parse multiple PowerPoint files.

**Request:**

- `files` (multipart): Upload one or more `.pptx` files
- `goal` (form): Consolidation goal or context

**Response:**

```json
{
  "total_decks": 2,
  "total_slides": 25,
  "decks": [
    {
      "filename": "deck1.pptx",
      "slide_count": 12,
      "titles": ["Slide 1", "Slide 2", ...]
    }
  ]
}
```

**Example (curl):**

```bash
curl -X POST http://localhost:8000/api/analyze \
  -F "files=@deck1.pptx" \
  -F "files=@deck2.pptx" \
  -F "goal=Merge these presentations"
```

### `POST /api/preview`

Preview merge structure and deduplication analysis.

**Request:**

- `files` (multipart): Upload one or more `.pptx` files
- `goal` (form): Consolidation goal or context

**Response:**

```json
{
  "total_slides": 25,
  "unique_slides": 22,
  "duplicate_slides": 3,
  "source_decks": ["deck1.pptx", "deck2.pptx"],
  "slide_order": [
    {
      "index": 0,
      "title": "Cover",
      "source_deck": "N/A",
      "is_duplicate": false
    },
    {
      "index": 1,
      "title": "Slide 1",
      "source_deck": "deck1.pptx",
      "is_duplicate": false
    }
  ]
}
```

**Example (curl):**

```bash
curl -X POST http://localhost:8000/api/preview \
  -F "files=@deck1.pptx" \
  -F "files=@deck2.pptx" \
  -F "goal=Merge"
```

### `POST /api/consolidate`

Consolidate presentations and get merge summary.

**Request:**

- `files` (multipart): Upload one or more `.pptx` files
- `goal` (form): Consolidation goal or context
- `filename` (form, optional): Output filename (default: `consolidated.pptx`)

**Response:**

```json
{
  "success": true,
  "total_slides_in_output": 24,
  "duplicate_slides_removed": 3,
  "source_decks": ["deck1.pptx", "deck2.pptx"],
  "message": "Successfully consolidated 2 decks with 3 duplicates removed"
}
```

### `POST /api/consolidate/download`

Consolidate presentations and download the merged PPTX file.

**Request:** Same as `/api/consolidate`

**Response:** Binary PPTX file (streamed as attachment)

**Example (curl):**

```bash
curl -X POST http://localhost:8000/api/consolidate/download \
  -F "files=@deck1.pptx" \
  -F "files=@deck2.pptx" \
  -F "goal=Merge" \
  -o merged_output.pptx
```

### `GET /docs`

Interactive Swagger UI documentation (auto-generated).

### `GET /redoc`

ReDoc documentation (auto-generated).

### `GET /health`

Health check endpoint.

**Response:**

```json
{
  "status": "ok"
}
```

## Running tests

```bash
pytest tests/ -v
```

## Output structure

The consolidated deck always follows this structure:

```
Cover Slide (with consolidation goal)
├─ All unique slides from source deck 1 (in order)
├─ All unique slides from source deck 2 (in order)
└─ ... (additional source decks)
Conclusion Slide (with source deck list)
```

Duplicate slides (identified by content hash) are skipped in the output.

## Features

- **FastAPI web server** — RESTful API with multipart file uploads, Swagger/ReDoc docs
- **No external APIs** — Pure parsing, merging, and rendering (no LLM required)
- **Deduplication** — Identifies and removes duplicate slides via content hashing
- **Source tracking** — Preserves information about which source deck each slide came from
- **Content preservation** — Original slide text is preserved verbatim
- **Simple architecture** — Parse → Merge → Render (no complex multi-stage pipeline)
- **Multiple endpoints** — `/api/analyze`, `/api/preview`, `/api/consolidate`, `/api/consolidate/download`

## Architecture

```
Input: Multiple .pptx files
  ↓
[Parser] Extract slide content (titles, bullets, notes, visuals)
  ↓
[Merger] Combine all slides, detect duplicates via content hash
  ↓
[Renderer] Build output PPTX with cover, all unique slides, conclusion
  ↓
Output: Consolidated .pptx file
```

## Testing

All tests are unit-based with no external dependencies:

```bash
# Run all tests
pytest tests/ -v

# Run specific test class
pytest tests/test_pipeline.py::TestSimpleMerger -v

# Run with coverage
pytest tests/ --cov=src/ppt_consolidator
```
