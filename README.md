# LLM Streaming Responses (FastAPI + SSE)

A backend server that streams an LLM response to the client **in real time** using
**Server-Sent Events (SSE)**. Instead of waiting for the full answer, the client
receives the text in chunks and can display it progressively (like ChatGPT typing).

The LLM is **simulated** (text produced word by word with small delays) so the
project runs anywhere with no API key or model download. See *Using a real LLM* below
to swap in a real provider.

## Requirements

- Python 3
- FastAPI and Uvicorn (see `requirements.txt`)

## Setup

```
python -m pip install -r requirements.txt
```

## Run the server

```
python -m uvicorn main:app --reload --port 8000
```

The server starts at `http://localhost:8000`.

## Test the streaming

**Option 1 — curl** (the `-N` flag disables buffering so you see chunks arrive live):
```
curl -N "http://localhost:8000/stream?prompt=hello world"
```
You will see a sequence of SSE events arriving one by one.

**Option 2 — browser client:** open `http://localhost:8000/` in a browser, type a
prompt, and click *Send*. The text appears progressively on the page.

## API endpoint

`GET /stream?prompt=<text>` — returns an SSE stream (`text/event-stream`).

### Chunk format
Each event is a JSON object sent on an SSE `data:` line:

| Field | Values | Meaning |
|---|---|---|
| `type` | `chunk` | A piece of the response; text is in `content` |
| `type` | `done` | The stream finished successfully |
| `type` | `error` | Something went wrong; details in `message` |

Example chunk: `data: {"type": "chunk", "content": "Here "}`

## Stream termination

- On success, the server sends a final `{"type": "done"}` event and the generator
  ends, which closes the connection.
- The server also checks `request.is_disconnected()` and stops generating if the
  client closes the connection early, so resources are released.

## Error handling

LLM generation runs inside a `try/except`. If it fails, the server sends a
`{"type": "error", "message": ...}` event and ends the stream instead of crashing.

To see this in action (the prompt `error` triggers a simulated failure):
```
curl -N "http://localhost:8000/stream?prompt=error"
```

## Using a real LLM

Replace the `fake_llm_stream` function in `main.py` with a streaming call to a real
provider. For example, with an OpenAI-compatible client (including a local Ollama):
create the client with `stream=True` and `yield` each delta's text as it arrives.
The rest of the streaming/SSE logic stays the same.
