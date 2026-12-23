CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id uuid PRIMARY KEY,
    filename text NOT NULL,
    embedding_model text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
    document_id uuid NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_id integer NOT NULL,
    content text NOT NULL,
    section text,
    page_start integer NOT NULL,
    page_end integer NOT NULL,
    embedding vector(768) NOT NULL,
    PRIMARY KEY (document_id, chunk_id)
);

CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw
ON chunks USING hnsw (embedding vector_cosine_ops);
