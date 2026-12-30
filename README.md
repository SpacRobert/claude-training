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
python -m app.web_chat
```

Open http://127.0.0.1:8000 in your browser.

## MCP math server

Install the SDK with `python -m pip install -r requirements-mcp.txt`.
The app starts `app-be-mcp/server.py` as a subprocess and communicates over
stdio. The server provides `multiply_numbers` and `divide_numbers`.
Addition remains a local tool in `app/arithmetic_tools.py`.

The client in `app/mcp_client/` lists the MCP tools for Ollama and forwards
tool calls to the server. No separate server startup is needed when running
`python -m app.web_chat`.

## Model thinking

Chat requests enable Ollama's `think` option by default. When the model supplies
thinking text, the chat shows it under `Gândire model`.

Set `OLLAMA_THINK=false` to disable it or `OLLAMA_THINK=default` to use the
model's default. Models supporting named levels also accept `low`, `medium`
or `high`. The chat request timeout defaults to 180 seconds and can be changed
with `OLLAMA_TIMEOUT_SECONDS`.

## PDF chunking

Install the chunking dependency with `python -m pip install -r requirements-chunking.txt`.

- **Size based** splits extracted text by character count with configurable overlap.
- **Structure based** groups text under headings detected from font sizes, then
  splits long sections to fit the size limit.

```bash
python -m app.chunking document.pdf --method size --size 1000 --overlap 150
python -m app.chunking document.pdf --method structure --output chunks.json
```

Running `python -m app.chunking` uses `ecuatii_si_inecuatii_matematica.pdf`
from test/ by default.

Each chunk includes text, page numbers and an optional section heading.
Scanned PDFs need OCR before chunking. Heading detection is heuristic.

## Embeddings

Pull an embedding model in Ollama with `ollama pull nomic-embed-text`.
Generate size based chunks with `python -m app.chunking --method size`, then run
`python -m app.embeddings`. Vectors are saved to `app/embeddings/result/embeddings.json`.

Use `--input app/chunking/result/chunks-structure.json` for structure based chunks.
The `--model`, `--output` and `--batch-size` options can also be changed.

## PDF ingestion

Start Ollama with `nomic-embed-text` available, then run `python -m app.ingestion`.
Open http://127.0.0.1:8001 and upload a PDF (up to 20 MB).
The service performs structure based chunking and generates embeddings.
Chunk text and vectors are printed in the terminal and saved under
`app/ingestion/result/` as JSON.

The Python entry point is `IngestionService.ingest_pdf(pdf_bytes, filename)`.
The HTTP endpoint accepts PDF bytes at `POST /ingest?filename=document.pdf`.

## PostgreSQL vector store

Start the local pgvector database and initialize the schema:

```bash
docker compose up -d
python -m pip install -r requirements-vector-store.txt
python -m app.vector_store
```

Then start `python -m app.web_chat` and upload a PDF. Ingestion saves the document
and its 768-dimensional vectors in PostgreSQL and keeps a JSON copy.
The default connection is `postgresql://rag:local_rag@localhost:5433/rag`.
Set `DATABASE_URL` to use another database. The schema expects
`nomic-embed-text` vectors of dimension 768.

The `VectorStore` service also exposes `search` for cosine similarity and
`delete_document` for removing a document and its chunks.

Starting `python -m app.web_chat` clears the documents and their chunks from
the configured database. Uploads remain available until the next web app start.
JSON copies under `app/ingestion/result/` are retained.

## RAG chat

The chat uses `app/rag/` to embed each question, retrieve up to five chunks
from PostgreSQL and pass them to the LLM as context. Retrieved document names
and pages appear under the response in the web chat.

Retrieval considers up to five chunks and filters by cosine distance. The
default maximum distance is 0.41. Set `RAG_MAX_DISTANCE` to adjust it.
The chat shows each candidate's distance and whether it was included.

## Project layout

- app/controllers/ handles HTTP routes for chat and ingestion.
- app/dtos/ defines request, response and chat models.
- app/repositories/ contains PostgreSQL queries and persistence.
- app/chunking/, app/embeddings/, app/ingestion/ and app/vector_store/ contain services.
- app/web/ contains the browser interface.
- test/ contains the sample PDF.
- Root files contain Docker and dependency configuration.
