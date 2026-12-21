# Claude Training

A local math tutor built with Python and Ollama.

- Runs a local LLM using Ollama.
- Uses system prompting to guide the tutor's responses.
- Supports tool calling for addition and multiplication.
- Keeps conversation history during a chat session.
- Streams responses and shows model activity when available.
- Includes a web chat with Markdown and MathJax rendering.

## Run locally

Start Ollama with a tool-capable model such as `qwen3`, then run:

```bash
python web_chat.py
```

Open http://127.0.0.1:8000 in your browser.
