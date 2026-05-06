# Strawpoll API

Strawpoll API is a small Boot.dev capstone project inspired by the `strawpoll-api` idea from the project list.

The goal is to build a focused HTTP API for creating polls, voting on options, and reading results. The first version uses only the Python standard library and SQLite so it is easy to run locally and simple to extend.

## Why This Project

This is intentionally small and concrete:

- the domain is easy to understand
- the API has clear inputs and outputs
- SQLite gives the project real persistence
- tests can cover the core behavior without extra services
- later features can be added in clean vertical slices

## Current MVP

The first working slice includes:

- `GET /health`
- `POST /polls`
- `GET /polls/{poll_id}`
- `POST /polls/{poll_id}/vote`
- `GET /polls/{poll_id}/results`
- SQLite-backed poll and vote storage
- input validation for poll creation and voting
- unit tests for the store and HTTP API

## Requirements

- Python 3.11 or newer

No third-party packages are required for the current version.

## Run The API

```bash
python3 -m strawpoll_api
```

By default the server listens on `127.0.0.1:8000` and stores data in `data/polls.sqlite3`.

Custom options:

```bash
python3 -m strawpoll_api --host 127.0.0.1 --port 8080 --database data/dev.sqlite3
```

## Example Requests

Create a poll:

```bash
curl -X POST http://127.0.0.1:8000/polls \
  -H "Content-Type: application/json" \
  -d '{"question":"Tabs or spaces?","options":["Tabs","Spaces"]}'
```

Vote:

```bash
curl -X POST http://127.0.0.1:8000/polls/POLL_ID/vote \
  -H "Content-Type: application/json" \
  -d '{"option_id":"OPTION_ID"}'
```

Fetch results:

```bash
curl http://127.0.0.1:8000/polls/POLL_ID/results
```

## Run Tests

```bash
python3 -m unittest discover -s tests
```

## Project Structure

```text
strawpoll_api/
  __main__.py   # CLI entrypoint
  api.py        # HTTP routes and JSON responses
  store.py      # SQLite-backed poll storage
tests/
  test_api.py
  test_store.py
```

## Next Steps

1. Add `GET /polls` to list recent polls.
2. Add optional poll closing dates.
3. Add API error response tests for malformed JSON and missing routes.
4. Add a small web UI or CLI client after the API is stable.
5. Prepare deployment instructions once the runtime target is chosen.
