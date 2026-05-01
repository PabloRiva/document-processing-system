# Document Processing System

A REST API for asynchronous text file analysis.
---

## Approach & Design Decisions

### Architecture
The project follows a **layered architecture** with clear separation of concerns:

```
core/          → domain models, interfaces, business logic (no framework deps)
infrastructure/→ concrete implementations (file I/O, storage)
api/           → HTTP layer (FastAPI routes + Pydantic schemas)
config/        → centralized constants
main.py        → composition root, wires everything together
```

### Key decisions

**SOLID principles throughout.** Each class has one responsibility. The `AnalysisService` depends on abstract interfaces (`TextAnalyzer`, `FileDiscovery`, `ProcessRepository`), not concrete implementations — swapping storage or the analysis algorithm requires changing only `main.py`.

**Real async with `asyncio` + `aiofiles`.** File reads use `aiofiles` so the event loop is never blocked. Background jobs run as `asyncio.Task` via `create_task()`, not threads, so thousands of concurrent processes share a single thread with no GIL contention.

**JSON file storage over SQLite.** Each process is persisted as `storage/<process_id>.json`, updated after every file processed. No database engine needed, survives server restarts, and files are human-readable for debugging.

**Typed domain exceptions.** Instead of generic `ValueError` or bare `Exception`, every failure path raises a specific exception (`ProcessNotFoundError`, `StorageReadError`, etc.) that maps to a precise HTTP status code at the route layer.

**Batch processing + PAUSED state.** Files are processed in configurable batches. A `pause/resume` mechanism uses `asyncio.Event` to suspend execution between batches without killing the task.

---

## Installation & Usage

### Requirements
- Python 3.10+

### Setup

```bash
# 1. Create and activate virtual environment
python -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create __init__.py files so Python recognizes the packages
touch config/__init__.py core/__init__.py infrastructure/__init__.py api/__init__.py

# 4. Start the server
uvicorn main:app --reload
```

The API is available at `http://localhost:8000`.
Interactive docs (Swagger UI) at `http://localhost:8000/docs`.

### Quick test with sample files

```bash
# Start a process
curl -X POST http://localhost:8000/process/start \
  -H "Content-Type: application/json" \
  -d '{"folder_path": "test-files", "top_n": 10}'

# Poll status (replace with your process_id)
curl http://localhost:8000/process/status/<process_id>

# Get results
curl http://localhost:8000/process/results/<process_id>

# Stop
curl -X POST http://localhost:8000/process/stop/<process_id>

# List all (optional filter: ?status=running)
curl http://localhost:8000/process/list
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/process/start` | Start a new analysis job |
| `POST` | `/process/stop/{id}` | Stop a running process |
| `GET` | `/process/status/{id}` | Current status + timestamps |
| `GET` | `/process/list` | All processes (filterable by status) |
| `GET` | `/process/results/{id}` | Full results (partial if still running) |

### Process states

```
PENDING → RUNNING → COMPLETED
                 ↘ PAUSED → RUNNING
                 ↘ STOPPED
                 ↘ FAILED
```

### Results format

```json
{
  "process_id": "uuid-string",
  "status": "RUNNING",
  "progress": {
    "total_files": 10,
    "processed_files": 3,
    "percentage": 30.0
  },
  "started_at": "2024-01-15T10:30:00Z",
  "estimated_completion": "2024-01-15T10:32:00Z",
  "results": {
    "total_words": 1500,
    "total_lines": 75,
    "total_chars": 8900,
    "most_frequent_words": ["mundo", "tiempo", "vida"],
    "summary": "3 files analyzed. Top topic: mundo.",
    "files_processed": ["doc1.txt", "doc2.txt", "doc3.txt"],
    "files_failed": []
  }
}
