# Copilot instructions — Feed Converter

Summary
- This repository provides a small service to convert feeds between XML/YML/CSV/TSV formats. The canonical API is in `api.py` (FastAPI); there is a simple Flask upload UI in `app.py`.
- Key idea: XML -> internal model (see `convert.Car`) -> formatter function (`formats/*.py`), registered in `formats/factory.py`.

Quick start (dev)
- Python: target Python 3.12.3
- Run API locally: uvicorn api:app --reload --host 0.0.0.0 --port 8000
- Environment vars: `API_KEY` (default in code), `REDIS_URL` for rate-limiter

What to know about the code
- Parsing: `formats/parser.py::parse_cars(xml_bytes) -> List[Car]` reads `<car>` elements and returns `convert.Car` dataclass instances.
- Model: `convert.Car` contains fields used by formatters; `condition` is derived via property logic.
- Formatters: each output format is a function like `format_yml(cars: List[Car]) -> str`. Register new formatters in `formats/factory.py::get_formatter` and return a `Formatter(fn)`.
- Output: API endpoints return either a downloadable file (`content` + `Content-Disposition`) or JSON (see `/api/v1/convert/json`).
- Rate limiting: `slowapi` with Redis; keying behavior uses IP or `X-API-Key` header (`api_key_or_ip`).
- Security: API checks `X-API-Key` header for `/api/v1/*` endpoints. Keep this header when testing.

Conventions & patterns
- Minimal side effects: parsing returns model objects; formatting returns string content. Keep this separation.
- Backwards compatibility: `get_formatter` supports legacy names (e.g. `avito_auto`). Follow that when adding aliases.
- Tests: add unit tests for parser + formatters and integration tests for API endpoints (FastAPI TestClient or httpx).
- Samples: add example input/output to `tests/fixtures/` or `samples/` to use in tests.

How to add a new format (step-by-step)
1. Create `formats/<your_format>.py` with `format_<your_format>(cars: List[Car]) -> str`.
2. Add small tests in `tests/test_<your_format>.py` using `tests/fixtures/sample.xml` and expected string or file.
3. Register in `formats/factory.py::get_formatter` with a normalized name.
4. Add example request in `README.md` and a sample input/output file in `samples/`.

Testing & CI
- Use pytest. Tests should include:
  - Parser tests (invalid elements ignored, required fields enforced)
  - Formatter tests (output structure & escaping)
  - API tests (auth, happy path, error handling, rate limit behavior)
- Add GitHub Actions workflow to run `pytest` on push/PR.

Developer tasks for next iteration (most valuable)
- Add unified JSON error format and FastAPI exception handlers.
- Add structured logging and request logging. Place config in `logging_config.py` or `api.py` startup.
- Add Dockerfile + docker-compose for running API + Redis for rate-limiter.
- Add OpenAPI descriptions and examples for `/api/v1/convert` endpoints.
- Create `samples/` with example XML/YML files for manual testing.

Helpful AI prompts (templates)
- "Add a new formatter `format_xyz` that outputs CSV with columns A,B,C. Add tests and register in factory." — include sample input and expected columns.
- "Make API error responses consistent JSON: {status:'error', message:'', code:''}. Add tests for HTTP 400/403/429 responses." 

Important gotchas
- Repo contains both Flask (`app.py`) and FastAPI (`api.py`). Prefer changing FastAPI for API features; keep `app.py` UI minimal and non-breaking.
- `parse_cars` silently skips malformed or incomplete `<car>` elements — tests should assert that behavior instead of changing it silently.

Recent changes
- Added `logging_config.py` and standardized error handling in `api.py`.
- Added `tests/` with fixtures and basic tests (`test_parser.py`, `test_formatters.py`, `test_api.py`).
- Added `Dockerfile` and `docker-compose.yml` for local development (includes Redis).
- Added GitHub Actions workflow `.github/workflows/ci.yml` to run tests on push/PR.

Running tests locally
- Install dev deps (pytest, httpx) from `requirements.txt` and run `pytest -q`.

If anything is missing or you'd like a different style (shorter, more examples, or additional AI task templates), say which sections to expand and I will update the file.

