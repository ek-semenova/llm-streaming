"""
main.py
A FastAPI server that streams an LLM response to the client in real time using
Server-Sent Events (SSE). The LLM is simulated: text is produced word by word with
small delays, so the response appears progressively instead of all at once.

To use a real LLM, replace `fake_llm_stream` with a streaming call to your provider
(e.g. the OpenAI/Ollama client with stream=True) and yield each text chunk.
"""

import asyncio
import json

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, HTMLResponse

app = FastAPI()


async def fake_llm_stream(prompt: str):
    """Simulate an LLM producing its answer in small pieces, with delays.

    Yields one chunk (a word) at a time. Raises an error if the prompt is the
    word 'error', to demonstrate error handling.
    """
    if prompt.strip().lower() == "error":
        raise RuntimeError("Simulated LLM failure")

    response_text = (
        f"Here is a streamed response to your prompt: '{prompt}'. "
        "This text is sent word by word to demonstrate server-side streaming, "
        "so it appears progressively on the client instead of all at once."
    )
    for word in response_text.split(" "):
        await asyncio.sleep(0.1)   # mimic the model's per-token generation time
        yield word + " "


def sse_event(data: dict) -> str:
    """Format a dictionary as a Server-Sent Events 'data:' line."""
    return f"data: {json.dumps(data)}\n\n"


async def event_generator(prompt: str, request: Request):
    """Drive the stream: emit each chunk, then a 'done' event, or an 'error'."""
    try:
        async for chunk in fake_llm_stream(prompt):
            # Stop early if the client closed the connection
            if await request.is_disconnected():
                break
            yield sse_event({"type": "chunk", "content": chunk})
        # Signal normal completion so the client knows the stream is finished
        yield sse_event({"type": "done"})
    except Exception as e:
        # Communicate the error to the client over the stream, then end it
        yield sse_event({"type": "error", "message": str(e)})


@app.get("/stream")
async def stream(prompt: str, request: Request):
    """Streaming endpoint. Returns the response as SSE chunks."""
    return StreamingResponse(
        event_generator(prompt, request),
        media_type="text/event-stream",
    )


@app.get("/")
async def client():
    """A minimal browser client that displays the streamed text progressively."""
    return HTMLResponse(
        """
<!doctype html>
<html>
<head><meta charset="utf-8"><title>LLM Streaming Demo</title></head>
<body style="font-family: sans-serif; max-width: 600px; margin: 40px auto;">
  <h2>LLM Streaming Demo</h2>
  <input id="prompt" placeholder="Type a prompt" style="width:70%" value="Tell me about streaming">
  <button onclick="start()">Send</button>
  <p id="output" style="white-space: pre-wrap; margin-top: 20px;"></p>
  <script>
    function start() {
      const prompt = document.getElementById('prompt').value;
      const output = document.getElementById('output');
      output.textContent = '';
      const es = new EventSource('/stream?prompt=' + encodeURIComponent(prompt));
      es.onmessage = (e) => {
        const data = JSON.parse(e.data);
        if (data.type === 'chunk') output.textContent += data.content;
        else if (data.type === 'done') es.close();
        else if (data.type === 'error') { output.textContent += '[error: ' + data.message + ']'; es.close(); }
      };
      es.onerror = () => es.close();
    }
  </script>
</body>
</html>
        """
    )
