# OpenChat

A free, open-source chatbot that runs 100% on your own computer. No API keys, no subscriptions, no data sent anywhere.

It's a single Python file (standard library only) that talks to [Ollama](https://ollama.com), which runs open models like Llama, Mistral, Gemma and Qwen.

## Setup

1. **Install Ollama** from https://ollama.com
2. **Download a model** (about 2 GB for the default):
   ```
   ollama pull llama3.2
   ```
3. **Run the chatbot** (Python 3.8+ required, nothing else to install):
   ```
   python chatbot.py          # terminal chat
   python chatbot.py --web    # browser chat at http://localhost:8000
   ```

## Web version (works on phones, no install)

`index.html` is a single-file chatbot that runs the model **inside your browser** using WebGPU (via [WebLLM](https://github.com/mlc-ai/web-llm)). No Python and no Ollama needed.

1. Host the file for free: drag it onto [Netlify Drop](https://app.netlify.com/drop), or put it in a GitHub repo and turn on GitHub Pages.
2. Open the link in Chrome 121+ (Android 12+ or desktop).
3. Pick a model, tap **Load**, and chat. The model downloads once and is cached.

Smaller models load faster and run on more phones; bigger ones answer better.

## Options

| Flag | Meaning |
|------|---------|
| `--model NAME` | Use any model you've pulled, e.g. `--model mistral` |
| `--web` | Serve the browser UI instead of the terminal chat |
| `--port N` | Port for the web UI (default 8000) |
| `--host URL` | Ollama server address (default `http://localhost:11434`) |

In terminal mode, type `/reset` to clear the conversation and `exit` to quit.

## Customize

- **Personality:** edit `SYSTEM_PROMPT` at the top of `chatbot.py`.
- **Look and feel:** the web UI is the `PAGE` string in the same file.
- **Smaller/faster model:** try `ollama pull llama3.2:1b` and `--model llama3.2:1b`.

## Troubleshooting

- *"Can't reach Ollama"*: start the Ollama app, or run `ollama serve`.
- *"Model not found"*: run `ollama pull <model>` first.

## License

MIT. Use it, change it, share it.
