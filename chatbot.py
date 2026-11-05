#!/usr/bin/env python3
"""
OpenChat - a free, open-source chatbot that runs entirely on your machine.

It talks to a local Ollama server (https://ollama.com), which runs open-source
models such as Llama, Mistral, Gemma or Qwen. No API keys, no fees, no data
leaves your computer. Uses only the Python standard library.

Usage:
    python chatbot.py                 # chat in the terminal
    python chatbot.py --web           # chat in your browser at http://localhost:8000
    python chatbot.py --model mistral # pick a different model

License: MIT
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3.2"
SYSTEM_PROMPT = "You are a helpful, friendly assistant. Keep answers clear and concise."


# --------------------------------------------------------------------------
# Talking to Ollama
# --------------------------------------------------------------------------
def stream_chat(messages, model, host=OLLAMA_URL):
    """Yield text chunks from Ollama's /api/chat endpoint as they arrive."""
    payload = json.dumps({"model": model, "messages": messages, "stream": True}).encode()
    req = urllib.request.Request(
        f"{host}/api/chat", data=payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        for line in resp:
            if not line.strip():
                continue
            data = json.loads(line)
            if "error" in data:
                raise RuntimeError(data["error"])
            chunk = data.get("message", {}).get("content", "")
            if chunk:
                yield chunk
            if data.get("done"):
                break


def friendly_error(exc, model):
    if isinstance(exc, urllib.error.HTTPError) and exc.code == 404:
        return f"Model '{model}' not found. Download it with:  ollama pull {model}"
    if isinstance(exc, urllib.error.URLError):
        return "Can't reach Ollama. Install it from https://ollama.com and make sure it's running."
    return str(exc)


# --------------------------------------------------------------------------
# Terminal mode
# --------------------------------------------------------------------------
def run_cli(model, host):
    print(f"OpenChat ({model}) - type 'exit' to quit, '/reset' to clear the conversation.\n")
    history = [{"role": "system", "content": SYSTEM_PROMPT}]
    while True:
        try:
            user = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user:
            continue
        if user.lower() in {"exit", "quit", "/exit"}:
            break
        if user == "/reset":
            history = history[:1]
            print("(conversation cleared)\n")
            continue

        history.append({"role": "user", "content": user})
        print("Bot: ", end="", flush=True)
        reply = ""
        try:
            for chunk in stream_chat(history, model, host):
                reply += chunk
                print(chunk, end="", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"\n[error] {friendly_error(exc, model)}\n")
            history.pop()
            continue
        print("\n")
        history.append({"role": "assistant", "content": reply})


# --------------------------------------------------------------------------
# Web mode
# --------------------------------------------------------------------------
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>OpenChat</title>
<style>
  :root { --bg:#f6f6f4; --fg:#1d1d1b; --card:#fff; --me:#2f6fed; --border:#e2e2dd; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#161615; --fg:#ececea; --card:#222221; --me:#3d7bff; --border:#33332f; }
  }
  * { box-sizing: border-box; }
  body { margin:0; font:16px/1.5 system-ui, sans-serif; background:var(--bg); color:var(--fg);
         display:flex; flex-direction:column; height:100dvh; }
  header { padding:12px 16px; border-bottom:1px solid var(--border); font-weight:600;
           display:flex; justify-content:space-between; align-items:center; }
  header button { font:inherit; font-size:14px; background:none; color:inherit;
                  border:1px solid var(--border); border-radius:8px; padding:4px 10px; cursor:pointer; }
  #log { flex:1; overflow-y:auto; padding:16px; display:flex; flex-direction:column; gap:10px; }
  .msg { max-width:85%; padding:10px 14px; border-radius:14px; white-space:pre-wrap;
         word-wrap:break-word; background:var(--card); border:1px solid var(--border); }
  .me { align-self:flex-end; background:var(--me); color:#fff; border-color:var(--me); }
  form { display:flex; gap:8px; padding:12px 16px; border-top:1px solid var(--border); }
  textarea { flex:1; resize:none; font:inherit; padding:10px 12px; border-radius:12px;
             border:1px solid var(--border); background:var(--card); color:var(--fg); }
  form button { font:inherit; padding:0 18px; border:0; border-radius:12px;
                background:var(--me); color:#fff; cursor:pointer; }
  form button:disabled { opacity:.5; }
</style>
</head>
<body>
<header><span>OpenChat <small style="font-weight:400;opacity:.6">__MODEL__</small></span>
  <button id="reset" type="button">New chat</button></header>
<div id="log"></div>
<form id="form">
  <textarea id="input" rows="1" placeholder="Type a message..." autofocus></textarea>
  <button id="send">Send</button>
</form>
<script>
const log = document.getElementById('log');
const input = document.getElementById('input');
const send = document.getElementById('send');
let history = [];

function add(role, text) {
  const d = document.createElement('div');
  d.className = 'msg ' + (role === 'user' ? 'me' : 'bot');
  d.textContent = text;
  log.appendChild(d);
  log.scrollTop = log.scrollHeight;
  return d;
}

document.getElementById('reset').onclick = () => { history = []; log.innerHTML = ''; };
input.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); }
});

document.getElementById('form').onsubmit = async e => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = '';
  send.disabled = true;
  history.push({role: 'user', content: text});
  add('user', text);
  const bubble = add('assistant', '...');
  let reply = '';
  try {
    const res = await fetch('/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({messages: history})
    });
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    bubble.textContent = '';
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      reply += dec.decode(value, {stream: true});
      bubble.textContent = reply;
      log.scrollTop = log.scrollHeight;
    }
    history.push({role: 'assistant', content: reply});
  } catch (err) {
    bubble.textContent = 'Error: ' + err;
    history.pop();
  }
  send.disabled = false;
  input.focus();
};
</script>
</body>
</html>
"""


def make_handler(model, host):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # keep the console quiet
            pass

        def do_GET(self):
            body = PAGE.replace("__MODEL__", model).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if self.path != "/chat":
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length", 0))
            try:
                messages = json.loads(self.rfile.read(length))["messages"]
            except (ValueError, KeyError):
                self.send_error(400, "Bad request")
                return

            history = [{"role": "system", "content": SYSTEM_PROMPT}] + messages
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            try:
                for chunk in stream_chat(history, model, host):
                    self.wfile.write(chunk.encode())
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as exc:  # noqa: BLE001
                self.wfile.write(f"[error] {friendly_error(exc, model)}".encode())

    return Handler


def run_web(model, host, port):
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(model, host))
    print(f"OpenChat ({model}) running at http://localhost:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBye!")


# --------------------------------------------------------------------------
def main():
    p = argparse.ArgumentParser(description="Free, open-source local chatbot.")
    p.add_argument("--model", default=DEFAULT_MODEL, help=f"Ollama model (default: {DEFAULT_MODEL})")
    p.add_argument("--host", default=OLLAMA_URL, help="Ollama server URL")
    p.add_argument("--web", action="store_true", help="serve a browser chat UI instead of the terminal")
    p.add_argument("--port", type=int, default=8000, help="port for --web (default: 8000)")
    args = p.parse_args()

    if args.web:
        run_web(args.model, args.host, args.port)
    else:
        run_cli(args.model, args.host)


if __name__ == "__main__":
    sys.exit(main())
