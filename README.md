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

## PDF chunking

Install the chunking dependency with `python -m pip install -r requirements-chunking.txt`.

- **Size based** splits extracted text by character count with configurable overlap.
- **Structure based** groups text under headings detected from font sizes, then
  splits long sections to fit the size limit.

```bash
python -m chunking document.pdf --method size --size 1000 --overlap 150
python -m chunking document.pdf --method structure --output chunks.json
```

Running `python -m chunking` uses `ecuatii_si_inecuatii_matematica.pdf`
from the project root by default.

Each chunk includes text, page numbers and an optional section heading.
Scanned PDFs need OCR before chunking. Heading detection is heuristic.

## Embeddings

Pull an embedding model in Ollama with `ollama pull nomic-embed-text`.
Generate size based chunks with `python -m chunking --method size`, then run
`python -m embeddings`. Vectors are saved to `embeddings/result/embeddings.json`.

Use `--input chunking/result/chunks-structure.json` for structure based chunks.
The `--model`, `--output` and `--batch-size` options can also be changed.

## PDF ingestion

Start Ollama with `nomic-embed-text` available, then run `python -m ingestion`.
Open http://127.0.0.1:8001 and upload a PDF (up to 20 MB).
The service performs structure based chunking and generates embeddings.
Chunk text and vectors are printed in the terminal and saved under
`ingestion/result/` as JSON.

The Python entry point is `IngestionService.ingest_pdf(pdf_bytes, filename)`.
The HTTP endpoint accepts PDF bytes at `POST /ingest?filename=document.pdf`.

## PostgreSQL vector store

Start the local pgvector database and initialize the schema:

```bash
docker compose up -d
python -m pip install -r requirements-vector-store.txt
python -m vector_store
```

Then start `python web_chat.py` and upload a PDF. Ingestion saves the document
and its 768-dimensional vectors in PostgreSQL and keeps a JSON copy.
The default connection is `postgresql://rag:local_rag@localhost:5433/rag`.
Set `DATABASE_URL` to use another database. The schema expects
`nomic-embed-text` vectors of dimension 768.

The `VectorStore` service also exposes `search` for cosine similarity and
`delete_document` for removing a document and its chunks.
